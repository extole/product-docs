# Extole product-docs — Agent Guide

This repo holds **Extole's customer-facing documentation**, built on **[Mintlify](https://mintlify.com)**. Read this before authoring or editing any page — it points to the standards every change must follow.

## Read first

**Writing standards:** [`.mintlify/AGENTS.md`](.mintlify/AGENTS.md) — voice, terminology,
structure, formatting, links, images, frontmatter, accuracy. Every standard this repo
enforces is defined there, each stated in full, so writing to it needs no other file. Its
**Provenance** section covers where the standards come from and which copy wins.

**Process:**

- Skill: [`.agents/skills/product-docs-placement/SKILL.md`](.agents/skills/product-docs-placement/SKILL.md) — **load before writing a new page**: which tab and group the page belongs in. Guides is not the default.
- Skill: [`.agents/skills/product-docs-authoring/SKILL.md`](.agents/skills/product-docs-authoring/SKILL.md) — the authoring workflow, PR flow, and pre-PR self-review.
- Skill: [`.agents/skills/mintlify-branch-preview/SKILL.md`](.agents/skills/mintlify-branch-preview/SKILL.md) — **load before creating any branch/PR**: how to get a rendered preview, and the `npx mint@latest validate` gate every change owes.
- Skill: [`.agents/skills/documenting-a-feature-gap/SKILL.md`](.agents/skills/documenting-a-feature-gap/SKILL.md) — **load before a page tells the reader to change a setting to get an effect that setting is not for**: when that is a feature gap, and what the page says instead.
- Skill: [`.agents/skills/moving-or-removing-a-page/SKILL.md`](.agents/skills/moving-or-removing-a-page/SKILL.md) — **load before moving, renaming or deleting a page, renaming a navigation group, or changing a redirect**: the redirect in both files, the links to repoint, and the checks.
- Skill: [`.agents/skills/reviewing-a-docs-pull-request/SKILL.md`](.agents/skills/reviewing-a-docs-pull-request/SKILL.md) — **load before reviewing, approving or merging a pull request here in a session, or folding two into one**: what to read from the judge and elza-bot first, and how to fold two pull requests.
- Skill: [`.agents/skills/sweeping-the-corpus/SKILL.md`](.agents/skills/sweeping-the-corpus/SKILL.md) — **load before making one change on many pages, or correcting a fact that more than one page states**: list every hit, sort out the literals, and prove the count.
- Skill: [`.agents/skills/docs-site-design/SKILL.md`](.agents/skills/docs-site-design/SKILL.md) — **load before changing how the site looks**: which of `docs.json`, `style.css` and `public/style.css` styles what, and the design rubric a page is scored against.
- Rule (always-on): [`.agents/rules/product-docs-style.mdc`](.agents/rules/product-docs-style.mdc) — a short pointer to the standards file, plus three guardrails.

### Why the standards live in `.mintlify/`

Not every editing surface can follow a link. Mintlify's agent — the one behind the web
editor, the Slack bot, and the dashboard — reads `.mintlify/AGENTS.md` and **nothing else**:
not `CLAUDE.md`, not `.cursorrules`, not a file this one references. Claude Code, Cursor,
and Codex can chase pointers; it cannot.

So the standards are written for the most constrained reader — flat, inlined, no outbound
links — and every other consumer points at that same file. A rule stated anywhere else is a
rule some surface silently ignores. When a standard changes, change it there.

The canonical human-owned sources remain the **Extole Style Guide** and **Content Strategy
Outline** (Google Docs, docs-team owned); `.mintlify/AGENTS.md` is the agent-actionable
distillation and defers to them.

## How agent config is wired (all tools)

- **Codex / Cursor** auto-read this `AGENTS.md`, and both read `.agents/skills/` natively (it is the Agent Skills standard location). Cursor also attaches `.cursor/rules/*`, a symlink to `.agents/rules` — measured on Cursor 3.16.29, whose bundle reads `.agents/skills` but not `.agents/rules`, so the rules symlink is the load-bearing one.
- **Claude Code** reads [`.claude/CLAUDE.md`](.claude/CLAUDE.md), which `@`-imports this file and the always-on rule.
- **Mintlify's agent** reads only `.mintlify/AGENTS.md` — see above.
- Always-on rules live in `.agents/rules/*.mdc` (`alwaysApply: true`); repeatable workflows live in `.agents/skills/<name>/SKILL.md`. Neither restates a writing standard; both point at `.mintlify/AGENTS.md`.
- These standards came over from [`extole/product-docs-readme`](https://github.com/extole/product-docs-readme), the ReadMe-based predecessor that used to publish docs.extole.com. Terminology, voice, and guardrails are unchanged; the platform mechanics (nav, links, callouts, images, frontmatter, branch naming, preview) are Mintlify's, not ReadMe's.

## Repo layout

| Path | Purpose |
|------|---------|
| `guides/` | Customer-visible marketer/operator how-tos in My Extole. Not the default for new pages. |
| `product/` | Customer-visible product and program overviews — what a capability is. |
| `technical/` | Customer-visible integration, diagnosis, and implementation pages. |
| `news/` | Announcements. Not evergreen pages. |
| `runbooks/` | Hidden operational checklists for Extole's own review work. |
| `docs.json` | Site config **and** the entire navigation (`navigation.tabs[] → groups[] → pages[]`). A page is unreachable until its path (no `.mdx`) is listed here. |
| `api-reference/*.json` | OpenAPI bundles synced by CI from [`extole/openapi`](https://github.com/extole/openapi) (`sync-to-mintlify.yml`), which extracts them from pluribus. Mintlify **generates** the API Reference tab from them — don't hand-edit, and leave the `openapi-preview-*` branches that pipeline owns alone. The tab's one hand-authored group is `api-reference/getting-started/` (overview, authentication, errors), for material that applies to every API. |
| `images/` | Page assets, referenced root-relative (`/images/…`). `images/extole-manifest.json` inventories the migrated ones. |
| `url-map.json` | The record of old-URL → new-path redirects. `docs.json` » `redirects` holds the same list, and is the one Mintlify serves. When you rename, move or remove a page, add the entry to both. |
| `scripts/convert_from_product_docs.py` | The deterministic generator that produced these pages from the ReadMe corpus. Kept for provenance — never re-run it over pages that have been hand-edited since. |
| `scripts/check_navigation.py` | Reports pages absent from `docs.json`, navigation entries with no file, and paths that do not mirror their navigation group chain. Run it with `validate` before every PR. |
| `scripts/check_redirects.py` | Reports a redirect that only one of `docs.json` and `url-map.json` has, a redirect that leads to another redirect, a redirect whose source is a page that exists, and a destination that is neither a page nor an operation in an API bundle. The `validate` job runs it, so a finding blocks a merge. The `new findings` job runs its tests. |
| `scripts/preview_links.py` | Prints the **Preview** section of a pull request body: a link to each page the branch adds or changes, on the branch's Mintlify preview. `--check` requests each link. |
| `scripts/check_new_findings.py` | Compares a checkout with a base commit. Exits 1 on navigation, broken-link or API version findings that the base does not have, and 2 when the check could not run. `main` already carries findings of all three kinds, so the plain checks cannot gate. |
| `scripts/check_api_versions.py` | Compares every `/vN/` Extole API path a page names with the operations in `api-reference/*.json`. Reports a version the reference no longer publishes and the one it does (`SUPERSEDED`), a path it publishes at no version (`UNPUBLISHED`), a deprecated operation (`DEPRECATED`), and a page that names one endpoint at two versions (`MIXED`). Exits 1 when there are findings. |
| `scripts/check_unpublished_endpoints.py` | Reports each Extole API endpoint a page names that no `api-reference/*.json` bundle publishes. `--base origin/main` limits it to the endpoints a change adds. The `product-docs-authoring` self-review runs it; CI does not. |
| `scripts/product_gaps.py` | After the docs judge runs on a pull request, `.github/workflows/product-gaps.yml` runs it from `main` (never from the pull request, because it holds the secrets below). It files an ENG ticket for each product gap the judge records, and comments the tickets on the pull request. Garry tickets carry `garry` and `garry-repo-<name>`. For an Ada ticket it asks her in Slack to adopt it. Needs the `JIRA_API_KEY` secret (Ada's `email:token`), the `PRODUCT_GAP_SLACK_BOT_TOKEN` secret and the `PRODUCT_GAP_SLACK_CHANNEL` variable. It files nothing for a fork, for a judge run started by hand, or for a gap that no `verified` or `contradicted` claim settles. It opens at most three tickets for one pull request, and the step fails when it cannot file or hand over a gap. |
| `scripts/elza_bot.py` | After the docs judge runs on a pull request, `.github/workflows/elza-bot.yml` runs it from `main`, because it holds the `EXTOLE_GITHUB_PAT` secret that posts, approves and merges. It answers the judge the way the docs owner would, by the rules in [`.agents/pr-review/elza-bot.md`](.agents/pr-review/elza-bot.md). It reads pluribus, creative and showtime to check a claim, and never quotes them. It reviews a person's pull request after every verdict, and Ada's or Garry's once the verdict is `merge-floor` or the judge reports that the agent has stopped. It pushes a fix to the pull request's branch for a finding it can fix, at most 2 rounds after a person last commented, and posts the rest as review threads. When the body has a `## Hypothesis`, it pushes nothing, because a push voids the reason A/B result, and posts every finding as a thread. It approves only a `merge-floor` change with a green `validate`, no open review thread, no finding of its own and no fix of its own, and it withdraws that approval when a later commit fails one of those. After it approves Ada's or Garry's pull request it merges it, or updates it from `main` when it is behind, unless a person has commented on it or reviewed it. |
| `scripts/close_stale_drafts.py` | `.github/workflows/close-stale-drafts.yml` runs it from `main` each day. It closes each draft pull request that has had no activity for 14 days, and comments a note that mentions the author. Activity is GitHub's `updated_at`: a push, a comment, a review, a label or an edit. The branch is kept, so the author reopens the pull request to carry on. A pull request that is ready for review is never closed. Start the workflow by hand with `dry_run` to list the drafts that would close. |
| `package.json` | Holds only the Mintlify CLI version that CI uses. Dependabot (`.github/dependabot.yml`) opens a PR each week when a version at least three days old is out, and `validate` runs on that PR, so a stricter release fails there and nowhere else. Review it like any PR. |
| `.github/workflows/validate.yml` | CI: the **`validate`** job runs `mint validate` at the version in `package.json`, then `check_redirects.py`, on every PR and on pushes to `main`, and is required to merge. On a PR, the **`new findings`** job runs `check_new_findings.py` for navigation, broken links and API versions. It is not required yet, so a red `new findings` does not block a merge. |
| `.github/workflows/api-versions.yml` | Every Monday, and on demand, lists every `check_api_versions.py` finding on `main` in the run's summary. It fails only when the check could not run. |
| `.mintlify/AGENTS.md` | The writing standards, including where a page lives. Never served publicly — Mintlify does not expose `.mintlify/`. |
| `skill.md` | The agent skill that docs.extole.com serves at `/skill.md`, for a customer's AI agent that works with Extole. A `skill.md` at the repo root replaces the skill Mintlify generates from the pages. It is customer-facing text: write it to `.mintlify/AGENTS.md`, and make every statement in it match a published page. When a page it draws on changes, change the skill in the same pull request and raise `metadata.version`. Mintlify can take up to 24 hours to serve a new version. |
| `AGENTS.md`, `.agents/`, `.claude/`, `.cursor/` | Agent config — not published. `.agents`/`.claude` are Mintlify built-in ignores (Claude Code's `CLAUDE.md` lives in `.claude/`); `.cursor/` and `AGENTS.md` are in `.mintignore`. The built-ins do **not** cover repo-root Markdown, so an un-ignored root `AGENTS.md` is served at `/agents.md`. |

## Tooling

- `npx mint@latest dev` — local preview at http://localhost:3000.
- `npx mint@latest validate` — strict build check; must be **0 errors, 0 warnings** before a PR.
- `python3 scripts/check_navigation.py` — reports pages absent from `docs.json` (they serve but appear in no sidebar or search), navigation entries with no file, and paths that do not mirror their navigation group chain. `validate` catches only the second.
- `python3 scripts/check_redirects.py` — reports redirects that `docs.json` and `url-map.json` disagree on, chains, and destinations with no page. `mint validate` reads none of these, so the `validate` job in CI runs this check too.
- `python3 scripts/check_unpublished_endpoints.py --base origin/main <page.mdx> ...` — reports API endpoints a change names that the API Reference does not publish. What to do with each one is in the `product-docs-authoring` skill's `references/api-endpoints.md`.
- `python3 scripts/preview_links.py` — prints the **Preview** section of a pull request body, with a link to each page the branch adds or changes. `--check` requests each link and exits 1 when one does not answer `200`.
- Mintlify MCP servers: `https://mcp.mintlify.com` to edit content and settings, `https://www.mintlify.com/docs/mcp` to query how to use Mintlify.

## Merging

`main` is protected. A change lands only through a pull request that has:

1. a green **`validate`** check (CI runs `mint validate` at the version in `package.json`, which fails on warnings as well as errors, and then `check_redirects.py`), and
2. **one approving review**, and
3. the branch up to date with `main`.

`mint validate` catches broken MDX and a `docs.json` entry pointing at a missing file. The **`new findings`** check catches the reverse, a page absent from `docs.json`, a link to a page that does not exist, and an API path at a version the API reference does not publish. It is not required, so read it before you approve: a red `new findings` with "New ... finding" annotations is a defect in the change, and "check did not run" says nothing about the change. Placement in the right group stays a reviewer responsibility.

The **`docs judge verdict`** status shows the judge's verdict on the latest commit. It is not required either. Merge only when it is green: yellow means the judge or the source check has not finished with this commit, and red means the judge sent the change back or held it. On a `needs-human` verdict the status is green, and the judge's comment holds the question to answer first. It is red instead when the change adds a sentence the source check contradicts: correct that sentence before merging.

## Critical rules

1. **Write to [`.mintlify/AGENTS.md`](.mintlify/AGENTS.md) for every doc change.** Apply the unambiguous terminology/style fixes automatically; don't leave them for the reviewer. When a standard changes, change it there and nowhere else.
2. **Never invent product behavior, event names, or metrics.** Match the actual system; verify or flag when unsure.
3. **Keep literals verbatim** — event names (`promotion clicked`, `converted`), schema fields (`step_name`), and API identifiers are not style targets.
4. **This repo is docs.extole.com.** Merging to `main` publishes to the live customer site, so treat a merge as a publish. The converter under `scripts/` is provenance for the original migration, not a pipeline — never re-run it over hand-edited pages.
5. **Default branch is `main`, with no branch-name requirement, and a change needs no Jira ticket.** Name the branch after a ticket when the work already has one, and otherwise give it a short kebab-case name. Do not carry over the `v4.0.0_<slug>` prefix the ReadMe repo needed. A rendered preview comes from the **PR** (and is not always produced — see the [`mintlify-branch-preview`](.agents/skills/mintlify-branch-preview/SKILL.md) skill), and the AI assistants read a branch through `docsBranch` only from that **preview**, once its search answers.
6. **MDX is JSX-strict.** A broken tag fails the whole build. Run `npx mint@latest validate` before opening the PR.
7. **Scope PRs to docs.** Don't touch `api-reference/` specs, `scripts/`, or `url-map.json` unless that's the task.
8. **Place content by the question it answers**, not by neighbouring titles in Guides. Product Docs answers what and why, Guides answers how in My Extole, Technical Docs answers how it works and how to implement or diagnose it. This applies to a new section on an existing page as much as to a new page, and a topic is never covered twice in one tab or copied across two. Load [`product-docs-placement`](.agents/skills/product-docs-placement/SKILL.md) before writing; Guides is not the default tab.
9. **A navigation group rename is a URL change.** File paths mirror navigation, so renaming a group in `docs.json` comes with the directory move and a redirect per published page in the same PR, or does not happen. `python3 scripts/check_navigation.py` reports pages the navigation does not list and paths that do not mirror it.

## Open decisions

Several house-style choices are still split across the corpus and awaiting docs-team ratification — see **Open decisions** at the end of [`.mintlify/AGENTS.md`](.mintlify/AGENTS.md) (client vs. customer, report-name formatting, "Refer A Friend" casing, callout severity). Until decided, match the surrounding page and flag the inconsistency — don't pick a side.
