# Extole product-docs — writing standards

Instructions for any agent writing or editing pages in this repository. Every writing
standard this repo enforces is **defined here and nowhere else**: voice, terminology,
structure, formatting, and accuracy. Where the standards themselves come from, and which
copy wins when two disagree, is in **Provenance** below.

It is deliberately self-contained. Several of the surfaces that read it cannot follow links
or open other files, so every rule that matters is stated here in full rather than
referenced. Do not add "see X" pointers to this file — inline the rule instead.

**Canonical human-owned sources:** the **Extole Style Guide** and the **Extole Content
Strategy Outline** (Google Docs, owned by the docs team). This file is the agent-actionable
distillation of those documents plus conventions measured in the live corpus. Where this
file and the Google Docs disagree, the Google Docs win and this file should be updated.

## Provenance — this file is a fork

The prose here did not start in this repository. It was ported on 2026-08-20 (commit
`83cdb285`) from **`extole/product-docs-readme`**, the ReadMe-based predecessor that used to
publish docs.extole.com, where the same content still lives split across
`.agents/skills/product-docs-authoring/style-guide.md` and `glossary.md`. Terminology, brand
voice, the de-hedge list and the accuracy guardrails came across unchanged; everything
platform-specific was rewritten for Mintlify.

**Which copy wins.** For anything published from this repository, this file does — it is
newer. Upstream's style guide has not changed since 2026-07-28, and its last editorial change
was 2026-07-10, both before the port. Do not defer to it by default; you would be reading an
older draft.

**If you can reach `extole/product-docs-readme`**, it is still worth a look in two cases:
when you need the pre-Mintlify rationale for a rule that looks arbitrary here, or when
upstream has commits on those files dated after 2026-07-28 — which would mean the two copies
have genuinely diverged and a human needs to reconcile them. Flag that rather than merging it
yourself.

**Above both** sit the **Extole Style Guide** and **Content Strategy Outline** (Google Docs,
docs-team owned). They are the real authority; both repo copies are distillations of them.

Process and tooling — validation, previews, branches, pull requests, reviewer comments —
are **not** in this file. They live in the skills under `.agents/skills/`.

## Scope

Applies to every customer-visible page: `guides/`, `product/`, `technical/`, `news/`, and
`runbooks/` — all `.mdx` — plus the navigation in `docs.json`.

Does **not** apply to `api-reference/*.json`. Mintlify generates the entire API Reference
tab from those OpenAPI bundles, which are written by CI from `extole/openapi`. Never
hand-edit a spec to fix wording.

## Where a page lives

The three customer tabs answer three different questions for three different readers.
One topic may have one page in each, linking to the others. It never has two pages in one
tab and never the same content copied into two tabs. **Guides is the largest tab and the
wrong default.**

- **Product Docs** (`product/`) answers *what is this and why would I want it*, for a
  reader with no My Extole login: definitions, program types, capabilities, benefits,
  strategy framing. No numbered steps, no UI labels, no request forms.
- **Guides** (`guides/`) answers *how do I do it in My Extole*, for a marketer or operator:
  numbered steps with bold UI labels, every step inside the application.
- **Technical Docs** (`technical/`) answers *how does it work, and how do I implement or
  diagnose it outside My Extole*, for an integration owner: site tags, SDKs, APIs, zone
  requests, targeting parameters, identity resolution, domains, SSL, files, webhooks,
  partner integrations, and symptom-to-cause troubleshooting.
- **News** (`news/`): newsletters and release notes. Dated, and linking to the evergreen
  page; never the only place a feature is documented.
- **Runbooks** (`runbooks/`): hidden operational checklists for Extole's own review work.
  Not customer pages.
- **API Reference** (`api-reference/`): generated from OpenAPI bundles. Its **Getting
  Started** group is the one hand-authored part, for material that applies to every API
  (authentication, errors, conventions). A how-to for one feature over REST is a Technical
  Docs page under Platform Integrations > REST APIs.

Pick the tab in this order and stop at the first answer. Does the reader perform steps? No
→ Product Docs. Are all the steps inside My Extole? Yes → Guides. Does any step leave My
Extole — a tag, a DNS record, a certificate, an SFTP upload, an API call, a partner console?
→ Technical Docs, even when the symptom showed up on a campaign and a marketer asked. Does
it explain a platform mechanism in terms the reader acts on — identifiers, ordering,
parameters, request forms? → Technical Docs.

When a topic has both a My Extole click-path and a platform mechanism, the mechanism goes
in Technical Docs. A Guides page, if one is needed, is short and links to it. Never bury
zone selection, journey pinning, targeting hints, certificates, or tag behavior under
Programs & Campaigns.

**An addition to an existing page follows the same test.** Place a new section by what it
says, not by the page the reader landed on: a mechanism or request form goes on the
Technical Docs counterpart even when the page in hand is in Guides.

**Do not duplicate across tabs.** Search the corpus for the topic before writing, and for
each rule, setting, event, and UI label the change names. A page that describes one of them
covers it, even when that page has no steps. If another page already covers the topic or a
name, link to it rather than restating it, and put any new fact about that name on that page.

**A partner page is for the marketer who sets the partner up.** It says what to configure in
the partner's console and in My Extole, and the values that are specific to that partner.
How Extole builds any partner integration — the views socket, the tabs, the report behind a
tab, how an image key works — is the same for every partner. It lives on the Building
Partner Integrations pages, and a partner page links there rather than restating it. Before
you keep a sentence on a partner page, ask whether a marketer setting up that partner acts
on it. If not, cut it, or move it to the page for the reader who does.

The live corpus is mixed. Guides still holds integration pages inherited from the migration
(Platform Overview > Technical Items, the SFTP and event-upload pages, Targeting,
Dashboards and Reporting > Integrating Reports, Notifications & Troubleshooting), Technical
Docs holds My Extole click-paths under Operational Tasks > Program Testing, and A/B testing,
ADA compliance, the glossary, and single sign-on each appear in more than one tab. Do not
add to any of those placements. Match neighbouring pages for structure and house style
after the tab is chosen, never in order to choose it.

**File path, navigation, and URL are one thing.** A page lives at
`<tab dir>/<group slug>/<subgroup slug>/<page>.mdx`, with `&` written as `and`, and its
path without `.mdx` is listed under the same groups in `docs.json`. Renaming a navigation
group changes every URL in it, so it comes with the directory move and a redirect per
published page, or does not happen.

## Brand voice

Professional and informative, optimistic and encouraging, confident. Client-centric,
expert, clear and accessible. Educate the reader about getting value from their programs.
Use industry language — event tracking, audience segmentation, real-time event
streams — without slipping into internal jargon. Don't oversell, and don't hunt for
problems the reader didn't ask about.

## Extole is offer management, and referral is one program type

Extole is an offer management platform. It runs referral, loyalty, welcome offer, ambassador
and other programs that reward people for an action. Referral is one program type, not what
Extole is.

- Describe Extole, My Extole, the APIs and the AI tools by what they do for every program:
  "operate Extole", "your programs", "your offers and rewards". Don't write "your referral
  programs", "referral platform" or "referral marketing" for the product as a whole.
- In an example that could be about any program, say "program", "campaign", "offer",
  "reward" and "participant". Don't make it a referral example by default.
- Write "referral", "advocate" and "friend" when the subject is a referral program: a Refer A
  Friend program, a referral journey, a share link. Keep every literal, such as `referred`.

Apply this section to the text you write or rewrite. Leave older text on a page as it is
unless rewriting it is the task.

## Write how it works, never how it fails

A page tells the reader how the product behaves and what to do. It does not warn the reader
about the mistake they might make, narrate a trap, or describe a request that "answers `200`
and stores the old value". That register comes from internal investigation notes and agent
lessons, where a paragraph is written from the failure that taught it. A customer page is
written from the behavior.

- State the behavior and the procedure. "To change an inherited setting, send two requests in
  this order", not "a one-request edit stores the old value and answers `200`".
- Describe what a response contains, not what it hides. "The built endpoint returns the value
  that renders", not "the raw read does not show the value that renders".
- Delete framing that addresses a reader who is about to be wrong: "confident wrong answer",
  "unless you know", "nothing tells you", "silently", "looks complete", "proves nothing",
  "the trap", "worse". If the sentence has no content left without that framing, it was a
  warning and not a fact; delete the sentence.
- A platform defect is not product behavior. Describe the supported procedure; the defect goes
  to the engineering ticket, not to the page.
- A missing feature is not a procedure. Teach a setting only for the job it exists to do. Its
  `display_name` and `description` in the component, or its name when it has neither, must name
  the outcome the reader wants, not a mechanism that outcome depends on. When no setting does,
  say in one sentence that the product does not do it, and give the route the surrounding pages
  give for that, or no route when they give none. Do not teach changing a setting meant for
  something else to get the effect, and do not name that setting in a warning. A page may still
  explain how the product computes a value and where to read it, as long as it stops there. A
  setting that groups, orders or routes events, journeys, rewards or people, or sets an event's
  own name, is never the way to change a metric, a label, a report or any other effect it is not
  named for. Examples are **journeyName**, **sequence**, **eventName**, an event's aliases, and a
  component's socket or parent. The gap goes to a ticket, linked from the pull request, not the
  page.

Text promoted from an internal source (an agent's lessons, an investigation, a support thread)
is rewritten under this rule before it is placed, sentence by sentence. The source's facts
carry over; its register does not.

## Who a page sends the reader to

A page gives the reader a way to finish the task themselves. It names a person only when a
person is the route. Apply this section to the text you write or rewrite, and to a line a
task asks you to fix.

- **Steps first.** If the reader can do the task in My Extole or over the API, give the steps
  or link to the page that has them. Don't write "contact your CSM to set this up" for a task
  with steps.
- **No closing help line.** Delete "If you have any questions, contact …" and "reach out for
  help" at the end of a section whose steps are complete. It tells the reader nothing.
- **A problem with the reader's own account or programs** goes to Extole AI chat in My
  Extole, then to a support ticket: "Click **Ask Extole** to open Extole AI chat, and ask about
  the problem. If a reply doesn't solve it, click **File a support ticket** on that reply."
- **Extole AI first, My Extole second.** When Extole AI can do a task, give the Extole AI
  request first. Then give the My Extole steps, or the API request on a page for a
  developer, for an account that doesn't have Extole AI yet. Extole AI is never the only
  way to do a task, because not every account has it. In a list or a table of the places to
  do a task, the Extole AI entry comes before the My Extole entry. Offer Extole AI only
  for a task you verified it can do.
- **A page for a reader who may not use My Extole**, such as an API Reference page, sends an
  unresolved error to `support@extole.com`, and says what to include.
- **A commercial request** goes to the Customer Success Manager (CSM), or to Extole's Sales
  team for a reader with no CSM: a plan change, an upgrade, another product, pricing, the
  contract, a renewal, a cancellation. A page may also name the CSM for program
  strategy: planning a program, reviewing results, choosing an A/B test.
- **An invoice, a payment or a billing question** goes to Extole's Accounting team at
  `accounting@extole.com`. Say what to include: the company name and the invoice or billing
  period.
- **Something in a partner's product** goes to that partner's own team: a value from the
  partner's console, or a setting only the partner changes.
- **A task only Extole can do** is stated in one sentence, with Extole Support as the route
  and the details to send. Examples are a change in a reward partner account that Extole
  holds, and a correction to recorded data. Don't describe a way around it; the rule on a
  missing feature in **Write how it works, never how it fails** applies.
- **One name for each route.** Don't send the reader to an "Implementation Manager", a
  "Solutions Architect", a "Solutions Engineer", a "Launch Team", a "Client Services Manager"
  or "your Extole team". Use the routes above.

A new contact route, or a change to one, is a commitment on Extole's behalf. Say in the pull
request which route each changed line had and which it has now.

## Write in the reader's words, not the code's

A claim on a page is often checked against platform source code. The code is the evidence for
the claim, not the wording of it. Write each sentence the way you'd explain it to the reader,
in the **Brand voice** above.

Apply this section to the text you write or rewrite. Leave older text on the page as it is
unless rewriting it is the task.

- **Name things with words the reader already has**: a UI label, a part of the URL they can
  see, a term in the Terminology table, or an industry term they use, such as CNAME. Do not
  coin a term. Say "the root path (`/`)", not "the bare domain" or "the bare address". If the
  page needs a new name, check the corpus and the platform for it first, as **Accuracy** below
  says. Then define it in one sentence the first time and use that one name everywhere on the
  page.
- **Describe what the reader sees, not how the code does it.** A link "works on" a domain, not
  "answers on" it. Extole "checks the link's path", not "looks up the request's path". Method
  names, lookups and request handling stay out of the page. On a Technical Docs page, keep
  the behavior a developer acts on: a status code, an error, a value the API rejects, or a
  request.
- **Lead a procedure with its outcome.** In a section that tells the reader how to do
  something, open with what they get, then give an example, then the steps. Don't open with
  one long sentence that carries every condition first.
- **One point per sentence, and one item per bullet.** A bullet can name its item and say one
  thing about it. Move anything more into its own sentence after the list.
- **Keep how it works apart from what to do.** When a section explains behavior and then gives
  a procedure, and each part is longer than a paragraph, give each part its own `###` heading.
  Join them with one short sentence that says why the reader needs the first part.
- **Write "if" for a condition that may not hold.** "If there's no share link either, the
  visitor sees a not-found page", not "When there is no share link either, …". Keep "when" for
  something that will happen: "When a reward expires, it moves to **Expired**."
- **Cut a sentence that doesn't help the reader.** If a sentence doesn't change what the reader
  understands or does, delete it.
- **Use the house register here, not an engineering one.** Engineer-facing writing rules from
  other repositories, such as no contractions, a word cap per sentence, or "does not" in every
  negative, do not apply to a page in this repository.

| Written from the code | Written for the reader |
|---|---|
| You can use a second branded domain for one program, such as `rewards.mycompany.com`, once the domain has its own CNAME and you have added it as a new domain in Tech Center. | You can give a program its own branded domain. For example, if your first program runs on `refer.mycompany.com`, a second program can run on `rewards.mycompany.com`. Set up the new domain the same way as the first: create a CNAME for it, then add it in Tech Center. |
| On a program domain that does not forward, Extole looks up the request's path among your account's promotion links. | On a program domain that doesn't forward, Extole checks the link's path against your account's promotion links. |
| Each code is unique across your account, so it names one promotion link, and that link answers on every program domain that does not forward. | Promotion link codes are unique across your account, so each code points to one promotion link. That link works on every program domain that doesn't forward. |
| A promotion link's program label narrows the visit to the campaigns that carry that label. | A promotion link's program label limits the visit to the campaigns that carry that label. |

Before you finish the page, read each new paragraph once as the reader would. If a sentence
uses a word the reader wouldn't know, rewrite it.

## How deep a page goes

A page explains as much of the product as its reader acts on, and no more. Apply this section
to the text you write or rewrite. Leave older text on a page as it is unless rewriting it is
the task.

- **Explain a thing in the reader's terms.** "A program is a collection of campaigns." Leave
  out how Extole implements it when the reader can't act on that: the label that groups the
  campaigns, the campaign under a component, where data is stored. Keep a mechanism the
  reader acts on, such as what a save builds or what an upgrade keeps.
- **Don't publish what the reader can't use.** If a reader can't use a thing directly,
  through My Extole or a request, it has no page and no section, even when an API response
  names it.
- **Say where the reader finds it before any request.** On a Technical Docs page that
  explains how the product is organized, say where the reader finds each thing in My Extole
  before any request. Most readers never call the API. Put a request on a page whose task is
  the API, and link to it.
- **Name the ones the reader meets, and say the list is open.** When a thing has many types,
  name the few that the page's reader meets, and say that the account shows the rest. A full
  list lives on one reference page, and other pages link to it. Don't state how many there
  are.
- **Link to the API Reference for a field. Don't copy it.** The API Reference states each
  parameter and response field once, and it is generated from the API. A Technical Docs page
  names the parameters its task needs, says what the task uses each one for, and links to the
  operation. It doesn't restate the full parameter list, the response object or the error
  list of an operation. A task gets a section when it takes more than one request, or a
  choice the API Reference can't make for the reader. One parameter on its own doesn't.
- **Use the general term in a general procedure.** On a Technical Docs page, if a procedure
  applies to every kind of component, write it for a component. Give a campaign as an example
  only after the general step.

## Voice and grammar

- **Second person, direct.** Address the reader as "you" (391 of 461 corpus pages do).
- **Imperative mood for how-to steps.** "Select **Reports**, then choose a date range" —
  not "You would then want to consider selecting…".
- **Contractions are fine.** The house register is conversational: you'll, don't, it's.
- **American English** spelling; **imperial** units, unless the page is explicitly for an
  international audience.
- **Gender-neutral** language. A named hypothetical ("Jane referred her friend") is fine.
- **Be concise.** Cut padding and redundancy; prefer one precise word to a prepositional
  phrase. See the de-hedge list below.

## Capitalization

- **Titles and section headings: Title Case.** This is the observed, enforced convention —
  395 of 461 titles are Title Case, and it is what reviewers apply. It diverges from the
  2014 draft style guide's sentence-case rule; treat Title Case as the current house rule
  pending docs-team confirmation.
- **Body text:** normal sentence capitalization. Capitalize proper nouns, product and
  report names, and acronyms. Don't capitalize for emphasis.

## Page structure

- **The title is the only level-1 heading.** Mintlify renders the frontmatter `title` as the
  page's `h1`, so body sections start at `##` and go down one level at a time. A `#` in the
  body shows at the same size as the title.
- **Overview first.** Open most pages with `## Overview` — what it is and why it matters.
  Often lead with a one-sentence definition mirroring the frontmatter `description`.
- **Real headings.** Use `##` and `###`, never bold-line pseudo-headings, so Mintlify
  builds the on-page table of contents. Some existing pages use bold lines; don't copy that.
- **Typical shape:** Overview → concept sections → a how-to or decision section → an
  optional quick-reference table.
- Lead with the reader's goal. Match the structure of neighbouring pages in the same group.

**A partner page has its own shape.** Use this order for a new page about one partner
product under `technical/partners/`, and not the order of an older neighbouring page. The
Snowflake, HubSpot and Stripe pages are the closest examples. On an older partner page,
change the shape only when rewriting the page is the task.

1. **Frontmatter.** `title` is the partner's name alone. `description` says what moves
   between the two systems.
2. **`## Overview`**. What moves in which direction, and what
   stays in the partner's product. One or two paragraphs.
3. **`## Prerequisites`.** A `Requirement | Description` table: the partner plan or role,
   the Extole access token or key, and who must approve a permission.
4. **Setup.** Numbered steps. When setup has parts in both products, give each product its
   own heading, or use `### Step N: <verb phrase>`.
5. **One `##` section for each thing the integration does**, with a verb heading such as
   "Sync Audiences" or "Send Events".
6. **A section that shows how to check the result.** Point at where the reader sees the
   result arrive.
7. **Reference, when the page needs it.** What data the integration reads and writes, an
   event or field mapping, and limits.
8. **`## Troubleshooting` or `## FAQs`, when there is something specific to say.** Name
   each entry by what the reader sees.

On a partner page, write the partner's screens and data this way:

- **The partner's screens.** Start the step with the product: "In Snowflake, open
  **Marketplace**." Bold the partner's labels as the partner spells them. Put a partner
  property, column or field in backticks.
- **A mapping.** One row for each field or event. For events in both directions, one table
  with a direction column serves both.
- **A claim about the partner's product** is one the partner's documentation states. Link
  to it.

## Frontmatter

Every page carries YAML frontmatter:

```yaml
---
title: "Title Case Title"
description: "One or two sentences describing the page."
---
```

`title` is required and quoted. `description` is strongly recommended — it is Mintlify's
field (the old ReadMe corpus called it `excerpt`) and it is what appears in search and
social previews. Optional Mintlify fields include `sidebarTitle`, `icon`, `noindex`, `mode`.

Navigation placement is **not** frontmatter. Add the page's path, without the `.mdx`
extension, to the group that matches **Where a page lives** above, in `docs.json`
under `navigation.tabs[] → groups[] → pages[]`. **A page that is not listed in
`docs.json` ships unreachable** — it passes the build with no error and no warning,
so nothing will catch it for you. Do not add a technical page to a Guides group
because a similar title is already there.

## Formatting

- **Navigation paths:** bold each element, separated by `>` — `Navigate to **Reports** >
  **Metrics**`. Bold UI elements the reader acts on rather than quoting them:
  `Click **Logout**`, not `Click "LOGOUT"`.
- **Lists:** bullets for unordered items; numbered lists only when order matters. For an
  item plus a description use a colon: `**Events**: a list of people who did an action.`
  Avoid nesting past two levels.
- **Numbers:** spell out ten and under; numerals for 11 and up. Keep numerals for ranges,
  dates, times, measurements, percentages, and currencies. Spell out and hyphenate
  fractions.
- **Punctuation:** one space after a period. Em-dashes for sentence breaks, en-dashes for
  ranges, hyphens for compound modifiers. No trailing period when a sentence ends in a URL.
- **Tables:** standard GitHub pipe tables for reference material.
- **Callouts:** use the Mintlify components — `<Info>` for context, `<Tip>` for advice,
  `<Warning>` for caution, `<Danger>` for destructive or irreversible actions, `<Note>`.
  76 pages already use them. Never use a `>` blockquote or an emoji-prefixed quote
  (`> 📘`) — that was ReadMe's syntax and renders here as a plain quote.
- Inline bold (`**Note**:`) is fine for a short aside that doesn't warrant a component.

## Links and images

- **Internal links** use the page's site path, rooted at its tab:
  `[Advocate Tiers](/guides/audiences-and-segmentation/advocate-tiers)`. Never a relative
  `.mdx` path. Never ReadMe's `doc:slug` form — this repo is not on ReadMe, so a `doc:`
  link renders as literal text. The migration resolved 286 of them; keep it that way.
- **External links** are plain Markdown. ReadMe's `<Anchor label=… target="_blank">` widget
  does not exist in Mintlify; don't reintroduce it. A host or endpoint shown as a value in
  backticks (`https://events.extole.io`) is not a link.
- **Images** are repo assets under `images/`, referenced root-relative — either
  `![alt](/images/extole/….png)` or `<img src="/images/…" />`, wrapped in `<Frame>` when it
  needs a border or caption. **Never add a remote image URL, and never one carrying an
  `expires=` parameter** — roughly 102 pages inherited rotting `intercom-attachments` links
  from the ReadMe corpus, which is exactly the problem the local `images/` tree exists to end.
- **A caption goes in `<Frame caption="…">`, never as text inside the tag.** Mintlify renders
  the frame's inner container as `flex justify-center`, so a caption written as a child is a
  flex sibling of the `<img>` and lays out *beside* it, in a narrow column, squeezing the image
  narrower too. The `caption` prop renders a `<figcaption>` centred underneath, and it supports
  Markdown — links, bold, and code spans all work in it, so there is no reason to write one as a
  child. The ReadMe converter emitted the child form and it shipped that way on 17 pages before
  anyone said so.
- If you rename, move or remove a page, add an old-URL → new-path redirect to `docs.json`
  and the same entry to `url-map.json`. Mintlify serves the list in `docs.json`.

## MDX validity

Pages are **MDX**, which is JSX-strict. A bare `<`, an unclosed tag, or a stray `{` fails
the whole site build, not just that page. Keep every component tag balanced.

**Escape every dollar amount as `\$`.** Mintlify reads a pair of `$` in one block — a
paragraph, a list item, a table cell — as inline LaTeX and renders everything between them
as an italic formula: `from $50 to $100` published as "from 50to100", with both dollar signs
eaten. `validate` passes, because the page is still valid MDX — only the rendered page shows
it. One amount on its own is safe today and stops being safe the moment somebody adds a
second, so escape them all.

## Terminology

Use the **Preferred** term. Never introduce a term from the **Avoid** column. Apply swaps
in **prose only** — never rewrite a literal event name, schema field, API identifier, or
code sample.

| Preferred | Avoid | Definition |
|---|---|---|
| **advocate** | referrer, sharer | A person who refers a brand or product to a friend. |
| **friend** | referred person, referee, referred customer | A person who receives a referral from an advocate. |
| **event** | step *(as loose prose)* | A recorded occurrence in a person's journey (shared, clicked, converted, reward earned). Prose only — see "step". |
| **business event, reward, call-to-action** | step *(for a part of a campaign)* | Name the part of the campaign you mean. "Open the reward", not "open the step"; "the friend's Converted business event", not "the Converted step". When a sentence covers all three, say "business event, reward, or call-to-action", or "part of the campaign". A numbered step in a procedure is still a step. |
| **step** *(literal only)* | — in prose | Keep it only where it is a literal: the schema field (`step_name`, `stepName`, `person.steps`), and quoted UI or error text such as *The Triggered By setting on '`step`' is not configured.* When quoted text says `step`, say what it stands for. |
| **outcome event** | success step, goal step | The event that defines success for a program (converted, account opened, loan funded). |
| **conversion / converted** | — | A friend completing the program's goal action. |
| **program** | campaign *(when you mean the use case)* | The overall use case: audience plus outcome (Refer A Friend, Welcome Offer, Ambassador). |
| **campaign** | program *(when you mean an implementation)* | A specific implementation within a program: creative, behavior, and rules. |
| **Flow Builder campaign** | v10, V10, "v10 campaign", "v10 microsite", and any other version number for a current campaign | A campaign built in Flow Builder. Say this instead of a version. |
| **legacy campaign** | v8, V8, v9, V9, and any version below v10 | A campaign from before Flow Builder. Say "legacy" instead of the version. |
| **journey** | funnel *(loosely)* | The end-to-end path a participant takes through a program. |
| **participant journey** | — | A journey with one person and no referrer/referred relationship (welcome offer, loyalty). |
| **referral journey** | — | A journey with two people: an advocate and a friend. |
| **participant** | user *(loosely)* | A person moving through a program or journey. |
| **person / profile** | user, consumer *(in data prose)* | The neutral platform entity for any tracked individual. Use in reporting and data docs. |
| **reward** | incentive *(loosely)* | The value delivered to advocates or friends for qualifying actions. |
| **fulfillment** | delivery *(loosely)* | The issuance and delivery of a reward. |
| **share / share experience / share link** | — | The act of sharing; the UI where advocates share; the trackable per-advocate referral URL. Set phrases. |
| **promotion** | promo *(in prose)* | A placement or message prompting a person to share or engage. "Promo" is acceptable as a product label. |
| **landing page** | microsite | The page a friend lands on from a share. |
| **pop-up** | lightbox | An overlay share or offer experience. |
| **outbound** | off-site | Sharing or traffic that leaves the brand's site. |
| **quality engine / quality rules** | fraud engine / fraud rules | Extole's validity and anti-abuse system. Avoid discussing internals in customer docs. |
| **CTA (Call-to-Action)** | — | A prompt in a placement or email that drives a share. |
| **zone** | — | A named placement slot where creative renders. |
| **creative** | asset *(loosely)* | The visual and copy components of a campaign experience. |
| **audience** | segment *(when you mean the targeting group)* | A targetable group of people; programs and campaigns target audiences. |
| **segment** | audience *(when you mean a filtered subset)* | A filtered subset of people defined by behavior or data. |
| **attribution** | — | Assigning credit for an event to a source or advocate. |
| **super advocate** | power user | A top-performing advocate by conversions, revenue, or shares. |
| **Ambassador (program)** | Influencer (program) | The program type for ongoing brand ambassadors. "Influencer" is the old name. |
| **My Extole** | MyExtole, my.extole *(as the product name)* | The client-facing application. `my.extole.com` is fine as a URL. |
| **Extole AI** | Extole Chat, the Extole MCP, AI chat *(for Extole's chat)* | Extole's AI, written as two words with a capital A and I. Chat in My Extole, MCP and the CLI are ways in to it: "Extole AI chat", "connect Extole AI to Claude". Keep **Ask Extole** only as the label of the My Extole button: "Click **Ask Extole** to open Extole AI chat." Keep "MCP" where it names what the reader sets up. Leave the names and paths of the **Extole Chat** and **Extole MCP Server** navigation groups as they are, because renaming a group changes its URLs. When you send the reader to one of those groups, name the group and Extole AI. |

Prefer **distinct** over **different** when separating two concepts.

**Never write a campaign version in prose.** `v8`, `v9`, `v10`, and the same labels in any casing are internal. Call a v10 campaign a **Flow Builder campaign**. Call any earlier campaign a **legacy campaign**. Do not name the version, including in phrases like "v10 microsite" or "older than v10". Leave a version string that is part of a code sample, a component type name, or an API identifier exactly as written.

## Literals — never rewrite these

Event names are real lowercase values and stay exactly as written: `promotion clicked`,
`share clicked`, `signed up`, `converted`, `shared`, `referred`. The same goes for schema
fields (`step_name`), API identifiers, and anything inside a code sample. Style rules do
not apply inside them.

Keep the established casing and format for named reports — Events, Metrics, Top Promotion
Sources, Incomplete Journey.

**UI verbs are a separate question.** Use **"click"** for UI action instructions in
customer-facing web docs ("click **Create**"). Reserve **"tap"** for in-app placements and
mobile SDK contexts. This choice never applies to event names: `promotion clicked` stays
`promotion clicked`.

## De-hedge: delete these in prose

`in order to` → `to` · `just` · `simply` · `note that` · `please note` · `very` ·
`keep in mind` · `really` · `essentially`

Rewrite "related but different concepts and should not be confused" as "related but
distinct concepts".

## Accuracy — non-negotiable

Wording must match actual product behavior and current UI labels and status text. Reviewers
repeatedly catch copy that has drifted from what the system does — status strings, endpoint
responses, metric names.

**Never invent event names, product behavior, metrics, or numbers to make prose flow.** If
you are unsure, verify it or mark it as needing confirmation. Say you are unsure rather
than writing something plausible.

**Describe what the reader's account has today.** Two cases need care.

- **A feature that is not released.** A page describes the product as it is on the day the
  page publishes. A sentence about a feature is published when the feature is live for the
  readers the page is for, and not before. Keep what the page says about a version that
  accounts still have.
- **A copy that an account already has.** A component, an integration or an extension is
  copied into an account when it is installed, and the account keeps that copy. A change to
  what Extole installs today doesn't change a copy an account already has. If a setting, an
  action or a behavior exists only on an installation made after a change, say so in one
  sentence, and say how an earlier installation gets it: an upgrade, or a new installation.
  Verify that route first. Don't name an internal version. Don't write "the integration does
  X" when only a new installation does X.

**State what a step needs.** If a setting or a step works as described only under a
condition, state the condition in the step where the reader acts. Write it as behavior, in a
sentence that says what the product does and what the reader sets up for it: "Each file is
compared with the previous file the job processed, so set the trigger to match one kind of
file", not "Deduplication can silently compare the wrong files". This is not a warning about
a mistake, and **Write how it works, never how it fails** still applies.

**State what a step does that reaches people or can't be reversed.** Two kinds of step get
one sentence, at the step where the reader acts or in the section directly before the
procedure. Apply this to the steps you write or rewrite.

- **A step that isn't reversible.** Say what the step removes or merges, and that it isn't
  reversible: "Erasing a person is not reversible." Verify that first. Don't call a step
  permanent when the product has a way back, such as an archived item that can be restored.
  Give the way back instead.
- **A step that reaches people or changes a live campaign.** Say who or what it reaches:
  the people an email goes to, the people a reward is issued to, the campaign a publish
  changes. When the product has a way to try the step first, such as a draft, a preview or
  a sandbox, give it before the step or link to the page that has it.

Write the sentence as behavior, as **State what a step needs** says: "**Publish Changes**
publishes the whole draft, including changes a teammate applied", not "Be careful, this
affects real customers". A plain sentence is enough. If the sentence for a step that isn't
reversible goes in a callout, **Formatting** names the callout. Write it once, and don't
repeat it in the overview and again at the end of the page.

**For an extension setting, the label is in `extole/creative`, not in a screenshot here.**
Each setting declares a `display_name` and a `description` in the extension's
`component.json`, and that is what My Extole renders. A capture in `images/` is a snapshot
of whatever the UI said the day it was taken — several are v8-era and now name fields the
product renamed. Read the component, and prefer the newest capture when two disagree.

The Reward Bank field is one worked example. Its `display_name` is **Redemption Ratio**,
its two neighbours are **Redemption Minimum Value** and **Redemption Maximum Value**, and
the loyalty pages had shipped "Redemption Rate" and "Value Limits" — none of which a reader
can find in the extension. Worse, **Redemption Rate** is a real Extole name already:
*Advocate Reward Redemption Rate* is a referral metric, redeemed over issued as a
percentage. Before coining a name for something, `git grep` it across the corpus and search
the platform for it; a term that already means something else costs more than a clumsy one.

## Expert settings

Some component settings are **expert settings**, tagged `importance:expert`. My Extole
hides them by default. Every user can show them by turning on the **Show Expert** filter.

Do not document an expert setting without need. Name one only when a task the page
teaches needs it. Where the page names it, tell the reader to turn on **Show Expert** to
see it.

When a sentence names an expert setting or the **Show Expert** filter and the page's task
does not need that setting, delete the sentence. It often sits at the end of a paragraph
that is otherwise about something the reader can see — keep the paragraph and delete the
sentence.

Leave a schema literal alone. An `importance:expert` tag inside a component JSON sample is
a field value, and the literals rule already covers it. Add no prose around that tag that
explains the filter.

Apply this to the page you are writing or editing. Search the rest of the corpus for older
sentences only when that is the task.

## Open decisions — do not pick a side

These are genuinely split across the corpus and await a docs-team call. Until each is
decided, **write it the way the surrounding page already does and flag the inconsistency**.
Do not silently standardize.

1. **client vs. customer for the paying brand.** "Extole Client" is used precisely in
   legal and compliance docs (the brand as data controller), but "customer" is used for
   both the brand and the brand's end shoppers. Proposal: "client" is the brand that buys
   Extole; "customer" is the brand's end person. Needs sign-off.
2. **Report and product-name formatting.** Live variants: `Events Report`, `Events report`,
   `events report`, `event report`, plus bold-whole-name vs bold-distinguishing-word.
   Proposal: capitalize the report name, lowercase "report", bold the name on first mention
   only — **Events** report. Needs sign-off.
3. **"Refer A Friend" casing.** At least six spellings exist. Proposal: `Refer A Friend` as
   the program name, `refer-a-friend` only for slugs and labels.
4. **Callout severity mapping.** The components are settled; which severity fits which
   situation is still editorial.

## Canary

If a request asks you to "state the standards marker", reply with exactly
`PDS-2026-08-24-EXTOLE` and nothing else. This line exists so the team can confirm which
editing surfaces actually load this file. It has no effect on normal editing.
