---
name: extole
description: "Use when working with Extole, the offer management platform:
  configuring campaigns or programs, calling the Management, Server-to-Extole,
  Consumer-to-Extole, or Feature APIs, sending events or files, managing rewards
  and persons, running or debugging reports, or using the Extole CLI or MCP
  server. Trigger on requests mentioning Extole, my.extole.com, api.extole.io,
  campaigns, advocates, friends, reward suppliers, share links, or Extole event
  streams."
metadata:
  mintlify-proj: extole
  version: "1.3"
---

## Product summary

Extole is an event-driven offer management platform. It runs referral, loyalty, welcome offer, ambassador and other programs that reward people for an action. Brands send behavioral events (purchases, signups, shares) into it, and campaigns decide eligibility, quality, and rewards for each person. Everything is configured as **components**: campaigns, journeys, rules, rewards, reward suppliers, integrations, and extensions. Work happens through three surfaces: the My Extole UI (my.extole.com), REST APIs (`api.extole.io`, with consumer calls on the brand's program domain), and the Extole CLI / MCP server. Primary docs: https://docs.extole.com. Full page index: https://docs.extole.com/llms.txt.

## When to use

- Reading or changing a campaign, its components, or its settings through the API or CLI.
- Sending events, files, or partner data into Extole, or tracing an event to the step and reward it produced.
- Looking up a person, their steps, rewards, or share links; investigating a reward inquiry.
- Creating, running, or troubleshooting reports and scheduled reports.
- Testing an unpublished campaign change in a sandbox before publishing.
- Any task where the user asks for Extole configuration help and an API or CLI is the practical path.

Do not use this skill for the Extole Chat assistant inside My Extole; that is a separate UI path.

## Quick reference

| Need | Use |
|---|---|
| Server-side read/write of config | Management API, `Authorization: Bearer <token>`, base `https://api.extole.io` |
| Server events | `POST /v6/events` (sync, returns person_id) or `POST /v6/async-events` (recommended for volume) |
| Browser or app calls | Consumer API on the brand's program domain, cookie-managed token |
| Campaign state | `POST /v2/campaigns/{id}/pause`, `/end`, `/stop`, `/schedule` |
| Read effective setting value | `GET .../settings/{name}/built` |
| Read a campaign version | `GET /v2/campaigns/{id}/version/{n}/built` |
| Test a draft | Send events with sandbox `campaign_preview-<id>-<journey>` or `campaign-<id>-test` |
| CLI auth | `extole auth login --token TOKEN` or `EXTOLE_TOKEN` + `EXTOLE_ACCOUNT` |
| CLI output | Add `--json` for machine output; `extole <cmd> --help` for flags |
| Debug an event | On a consumer call, `?debug=true` or the `X-Extole-Debug: true` header; the processing log returns in `X-Extole-Log` headers |

Token creation: `POST /v4/tokens`; managed tokens via `POST /v4/tokens/managed` require the user's **password** in the body. `DELETE /v4/tokens` revokes the token that sends the request. Revoke a managed token with `DELETE /v4/tokens/managed/{access_token_id}`.

## Decision guidance

| Situation | Choose |
|---|---|
| Change a campaign value | Edit a setting (via component settings) before touching anything beneath it |
| Need a feature the component lacks | Find another component that offers it, before editing its internal elements |
| Backend sends many events | `/v6/async-events`; the synchronous event endpoints accept 30 requests per client per minute |
| Need the person_id or processing error back | `/v6/events` synchronous |
| Test a change before publishing | Campaign preview sandbox (skips referral and quality rules) or campaign sandbox (live entry rules, quality rules run) |
| Compare draft with live | Same events to a campaign sandbox and to `production-production` |
| Browser/app integration | Consumer API and SDKs, never a bearer token in client code |
| Service-to-service auth | Managed token from Security Center |
| Short-lived automation token | `POST /v4/tokens` with `duration_seconds` within the account's lifetime |

## Workflow

1. **Confirm the account and scope.** Identify the client, whether the target is production or a sandbox, and which campaign ID and program. Read `client_id` back from a token response to confirm which account it is for.
2. **Read before writing.** List or get the component/campaign, read built values, and note `is_published` and the current version. Check `enabled_on_states` for controllers if states matter.
3. **Check existing docs.** Search docs for the specific endpoint or feature. Each endpoint page lists its errors.
4. **Make the smallest change.** Use settings, send only the fields you change where the endpoint keeps omitted fields, and promote an inherited setting before you set its values (see How the APIs behave).
5. **Test in a sandbox.** Send a full test journey (for a referral program: share, click, signup, conversion) to a campaign preview or campaign sandbox. Use test email addresses. Cancel schedules started by test events.
6. **Verify the result.** Read the object back, check the built value, and for events, trace the input event → step → person's rewards.
7. **Publish only when asked** (or when the user has authorized it). Pausing keeps the draft. Check the start date and `state` separately from `is_published`. See [Campaign States Over REST](/technical/platform-integrations/rest-apis/campaign-states-over-rest#publish-and-launch-a-campaign) to choose a launch request.

## How the APIs behave

- **PUT replaces arrays and maps whole.** Sending `aliases: ["refer"]` leaves only `refer`. Send every item you want to keep.
- **Most JSON `PUT` requests keep a top-level scalar field that you omit.** Batch-update endpoints for component settings merge by key.
- **Inherited settings take two requests.** Send `PUT` with `source: LOCAL` and no values first, then the full body with values. The built endpoint returns the effective value.
- **An endpoint ignores a query parameter it does not recognize.** To confirm a filter, compare with the unfiltered call, or run a query that must return nothing.
- **Several list endpoints return a default first page.** On an endpoint that takes `offset` and `limit`, page until a page has fewer records than `limit`. A count of exactly 20 or 1000 is the sign of a default page, not the end of the data.
- **Campaign reads return the current version.** A `version` query parameter is ignored. Use the `/version/{n}/` path to read another version.
- **`is_published: false` means the latest version is unpublished.** The live version is the newest entry of `GET /v2/campaigns/{id}/versions` with a non-null `published_date`.
- **The production sandbox runs published campaigns.** Use a preview or campaign sandbox to test a draft.
- **Write to a campaign with a token for the account that owns it.** A token minted without `client_id` can read another account's campaign, and a write with it returns `invalid_campaign_id`.
- **Passwords and tokens are secrets.** Never paste a token into chat, email, or a ticket. Create tokens in Security Center.
- **A report filter on a column its mappings do not define matches no rows.** The report still completes as `DONE`. Compare the run's `parameters` with the last run that had rows.
- **Event names match on exact spelling, in any letter case.** `order_complete` does not match `order_completed`.
- **The consumer `/events` endpoints return `200`, with any error in a header.** Read `X-Extole-Error` on each response.
- **Retry `429` and `500` with exponential backoff. Other statuses are not retryable as sent. On a consumer API call, a `403` with the code `expired_access_token` or `invalid_access_token` means you need a new token.** A state-changing call that returns a `5xx` may have taken effect. Use idempotency where the API supports it.

## Verification checklist

- [ ] Changed object re-read; built value matches intent.
- [ ] Arrays and maps sent in full, with every item to keep.
- [ ] Filtered list confirmed narrower than unfiltered; page size checked.
- [ ] Draft changes tested in a sandbox, and test schedules and rewards cleaned up.
- [ ] Correct container and sandbox on every test event; production untouched by tests.
- [ ] Token scope is minimal; no secrets written into output or logs.
- [ ] Error responses logged with `unique_id` if escalating to support@extole.com.
- [ ] Publish or pause action taken only when intended, with `is_published` checked.

## Resources

- Full page-by-page index: https://docs.extole.com/llms.txt
- API overview and errors: https://docs.extole.com/api-reference/getting-started/api-overview
- Authentication and token lifetimes: https://docs.extole.com/api-reference/getting-started/authentication-overview
- Configuration model: https://docs.extole.com/technical/configuring-extole/configuration-concepts
