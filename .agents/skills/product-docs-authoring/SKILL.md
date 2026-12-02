---
name: product-docs-authoring
description: Author or edit Extole customer-facing documentation in this repo (product-docs on Mintlify). Use when creating a new page, editing an existing one, converting a draft/.docx into a page, replacing a live page with a supplied draft, or addressing reviewer comments on a PR. Covers the authoring workflow, the pre-PR self-review, and the PR flow. Decide the tab with the product-docs-placement skill before writing a new page — do not default to guides/. Writing standards themselves live in .mintlify/AGENTS.md.
---

# Product-docs authoring

This repo is Extole's customer-facing documentation, built on **Mintlify**. This skill is
the **process**: how a change gets written, placed in navigation, checked, and merged.

**The writing standards are not in this skill.** Voice, terminology, structure, formatting,
links, images, frontmatter, and accuracy all live in one self-contained file:
[`.mintlify/AGENTS.md`](../../../.mintlify/AGENTS.md). Read it before your first edit. It is
canonical because Mintlify's own agent reads it directly and cannot follow links — so a
standard stated anywhere else is one that some editing surface silently ignores.

**Where content goes is not decided here.** Tab and group follow the three-tab model
(Product Docs answers what and why, Guides answers how in My Extole, Technical Docs answers
how it works and how to implement or diagnose it), not "put it next to a similar title in
Guides". Load [`product-docs-placement`](../product-docs-placement/SKILL.md) **before
writing a new page or a new section**, and before adding a path to `docs.json`.

Preview and validation mechanics: [`mintlify-branch-preview`](../mintlify-branch-preview/SKILL.md).

## When to use

- Creating a new page, or converting a supplied draft or `.docx` into a page.
- Editing an existing page — wording, restructure, correction.
- Replacing a live page's copy with a supplied draft — see **Replacing a live page with a
  supplied draft** below, because that is a merge and not a paste.
- Addressing reviewer comments on a PR (see **Reviewer comments** below).

## Read this before your first edit: this repo is docs.extole.com

**This repo is the source of truth for the live customer documentation.** `main` publishes
docs.extole.com through Mintlify, so an edit here reaches customers on merge. Edit pages
directly and normally.

The pages were originally produced by
[`scripts/convert_from_product_docs.py`](../../../scripts/convert_from_product_docs.py)
from the ReadMe corpus that used to publish the site. That converter is history, not a pipeline: it is
kept for provenance and must not be re-run over hand-edited pages, because it would
overwrite them. `extole/product-docs-readme` is the ReadMe-based predecessor; it no longer
publishes docs.extole.com.

## Repo layout and pipeline

- Pages: `<tab>/<group>/…/<slug>.mdx`. Customer-visible content lives in **`guides/`**,
  **`product/`**, **`technical/`**, **`news/`**, and **`runbooks/`**; **`api-reference/`**
  holds the OpenAPI bundles. Which of those tabs a *new* page belongs in is the
  [`product-docs-placement`](../product-docs-placement/SKILL.md) decision — Guides is
  not the default.
- **Navigation** lives in [`docs.json`](../../../docs.json) under
  `navigation.tabs[] → groups[] → pages[]`. A page entry is its path **without** the `.mdx`
  extension (`guides/audiences-and-segmentation/advocate-tiers`). Groups nest, and a group
  whose landing page is a page of its own carries `"root": "<path>/index"`. **A new page is
  invisible until its path is added to `docs.json`** — add it to the group the placement
  skill chose. Nothing enforces this: a page missing from `docs.json` passes
  `mint validate`, passes CI, and ships unreachable. It is a review responsibility.
- **API reference is generated.** Mintlify renders the entire reference from
  `api-reference/*.json`, and `docs.json` lists endpoints as `METHOD /path` strings. Those
  bundles are written by CI from [`extole/openapi`](https://github.com/extole/openapi)
  (`sync-to-mintlify.yml`), which extracts them from pluribus. Leave them and the API
  Reference tab alone unless that is the task.
- **An API-reference page's URL comes from the operation's OpenAPI `tags` value, not from the
  `docs.json` group it is listed under.** The group name sets only the sidebar heading and the
  page eyebrow. Give a group a name that no operation inside it is tagged with and the page
  reads as one section while living at the URL of another — five operations tagged `Rewards`
  grouped as `"Reward Suppliers"` serve at `/api-reference/rewards/…` under a **Reward
  Suppliers** heading. Worse, any redirect written against the group name — in `docs.json` or
  `url-map.json` — points at a path that exists nowhere and 404s, and nothing catches it:
  `mint validate` does not resolve redirect destinations. Name an API group after the tag the
  bundle already carries, and `curl -L` any redirect destination you typed by hand.
- **The API navigation is generated too.** Every bundle sync from
  [`extole/openapi`](https://github.com/extole/openapi) rewrites the API Reference groups in
  `docs.json` with its `scripts/generate-navigation.py`, so a hand edit to those groups is
  overwritten by the next sync. To rename a group, move a bundle, or tag a group, change
  [`specs/navigation.json`](https://github.com/extole/openapi/blob/main/specs/navigation.json)
  in that repository. Getting Started is the one API Reference group the sync leaves alone.
- **Published vs. not:** the content directories are customer-visible. `.agents/` and
  `.claude/` are excluded by Mintlify's built-in ignores, `.mintlify/` is never served, and
  `.cursor/` plus the repo-root agent files are excluded by
  [`.mintignore`](../../../.mintignore). Note that Mintlify's built-in ignores do **not**
  cover repo-root Markdown: an un-ignored `AGENTS.md` at the root is served publicly at
  `/agents.md`.
- **Deployment:** merging to `main` deploys **docs.extole.com** — the live customer site,
  so treat a merge as a publish. The Mintlify GitHub App also builds a preview deployment
  per PR and comments the link; see `mintlify-branch-preview` for what to do when it
  doesn't.
- **Agent reads:** the AI assistants read this documentation through `extole_docs_search` /
  `extole_docs_get` — the published site for `main`, and for any other branch that branch's
  Mintlify preview, with no fallback to GitHub or to `main`. A branch is queryable only
  after its preview builds and the preview's search catches up, a few minutes later. A
  branch with no pull request has no preview until one is requested. See
  `mintlify-branch-preview` » **What merging does and does not publish**. A page missing
  from `docs.json` navigation is fetchable by exact path but never appears in search.

## Authoring workflow

1. **Place first** (new pages). Load
   [`product-docs-placement`](../product-docs-placement/SKILL.md), run the actor
   test, and choose the filesystem path **before** drafting. Do not start from
   `guides/` and look for a neighbouring title.
2. **Ground.** Read [`.mintlify/AGENTS.md`](../../../.mintlify/AGENTS.md). If the
   topic is unfamiliar, research prior framing and the correct product terms in parallel
   with reading neighbouring pages in the **chosen** group, and match their structure.
3. **Write to the standard as you go.** Everything in `.mintlify/AGENTS.md` applies while
   you write — terminology, imperative how-to, Title Case, de-hedging, navigation bolding,
   number rules, callout components, expert settings. Do not leave these for the reviewer.
4. **Place in nav.** Add the chosen path to that group in `docs.json`, then run
   `python3 scripts/check_navigation.py` — it reports a page absent from the navigation
   and a path that does not mirror its group chain, neither of which `validate` catches.
5. **Validate.** `npx mint@latest validate` must report **0 errors, 0 warnings**. MDX is
   JSX-strict: a broken tag fails the whole build, not just the page, and `validate` treats
   a warning as a failure. `npx mint@latest dev` renders it locally at
   http://localhost:3000. CI runs the same command on every PR as the required
   **`validate`** check, so this is a gate you clear before review, not after.
6. **Check the claims against source before you push**, when your session can run the
   check (see **Checking claims before you push** below).
7. **Self-review** against the checklist below, then open the PR as a draft, with the body
   that **The pull request body** below gives.
8. **Run the author's check** in **Before you mark the pull request ready** below, then mark
   the PR ready.

## Checking claims before you push

After the push, the source check in `extole/tech` reads each product claim on a page from
pluribus, showtime, creative and consumed, and comments a status for each one. The wording the
source supports, and where the source settles it, stay in a private run record, because this
repository is public. A session that runs from a tech checkout, with
`DOCS_CLAIM_VERIFIER_ANTHROPIC_API_KEY` set and read access to those four repositories, runs the
same check on the committed branch before it pushes:

```bash
$E_HOME/bin/lib/e-docs-claim-verify clone --source-root <scratch>/sources
$E_HOME/bin/lib/e-docs-claim-verify check --source-root <scratch>/sources --docs-checkout . --base origin/main
```

It prints each claim with its `status`, its `supported_sentence` and its `receipt`, and posts
nothing. Exit 3 means a claim is `contradicted` or `partly`: rewrite that sentence from its
`supported_sentence` to the standard in `.mintlify/AGENTS.md`, commit, and run `check` again
until it exits 0. A `not-in-source` claim is about data, configuration or process, so confirm it
another way or say in the PR body that no source settles it.

When the source check has already commented on a PR, read its private record instead of guessing
why a claim was flagged:

```bash
$E_HOME/bin/lib/e-docs-claim-verify record <pull request number>
```

`record` needs read access to the Actions artifacts of `extole/tech`. The tool is
[`bin/lib/e-docs-claim-verify`](../../../../../bin/lib/e-docs-claim-verify) in tech.

Use the `supported_sentence` as page text. Keep the `receipt` out of everything this repository
shows: a source path, a class or method name, or a quote from source in a page, a commit
message, the PR body or a comment publishes private code.

## Before you mark the pull request ready

The docs judge reads a PR when it opens ready or is marked ready, and it skips a draft. It
sends back a PR that fails these checks. This is the rubric's
[The author's check before opening](../../../.agents/pr-judge/RUBRIC.md#the-authors-check-before-opening)
with this repository's commands. The rubric is canonical: when the two differ, follow the
rubric and correct this list.

Do steps 1 to 6 before you open the PR as a draft. Do steps 7 and 8 after its preview builds.

1. Write the reader's question first, on the `Question:` line. If you can state only the
   conversation that prompted the change, you have a record, not a page change.
2. `git grep -i` the corpus for the fact, its synonyms, its heading, and each rule, setting or
   event it names. If another page states the fact, edit that page, or correct both. Write each
   name and the pages it found on the `Placement:` line.
3. Find the sentence that is wrong and edit it. Do not add a correct section beside it. Name
   each sentence you narrow or reverse on the `Changes live text:` line.
4. Settle every claim from source, as **Checking claims before you push** says, and name the
   repository on the `Claims:` line. The sentence covers every case the evidence covers, and
   no more.
5. Read the other open PRs that change the same page. If one changes the same section, fold
   your change into it.

   ```bash
   gh pr list --repo extole/product-docs --state open --limit 200 --json number,files \
     --jq '.[] | select(any(.files[]; .path == "<path/to/page.mdx>")) | .number'
   ```

6. Keep versions, repositories, tickets, clients and people out of the page.
7. Merge `main` into the branch (`git fetch origin && git merge origin/main`), push, and run
   `validate` and `check_navigation.py` again.
8. Run the replay in **Replaying the question on the preview** below, and write the result on
   the `Replay:` line. Then mark the PR ready with `gh pr ready`.

## The pull request body

The body opens with these lines, above the **Preview** section. They are copied from the
rubric's [The body](../../../.agents/pr-judge/RUBRIC.md#the-body), which is canonical, and the
judge reads them by these exact names:

```text
Question: <the question a reader or the assistant asked, verbatim when it came from a conversation>
Claims:
- <claim>: <repository name> <status>, or "account read on a test account"
Changes live text: <each sentence this narrows or reverses, with its page>, or "none"
Replay: <F12 and F13 on the preview and on docs.extole.com>, or why they did not run
Placement: <tab and group, the placement test's answer, and each name searched with the pages it found, or "none">
```

- Start each line at the beginning of a line, with nothing before the label.
- Put text after `Question:` on the same line. A PR that answers no reader question writes
  `Question: none` and says why, for example a restructure or a caption fix. Repeat the line
  once for each reader question.
- Leave `Claims:` alone on its line, with one `- ` item for each claim below it. For a change
  with no product claim, write `- none` below it.
- Name a repository on a claim, never a path, a symbol or a quote, because this body is public.

## Replaying the question on the preview

[`scripts/replay_probe.py`](../../../scripts/replay_probe.py) asks the preview and
docs.extole.com the same things through their `/mcp`, with no credentials. It needs a preview
that exists and whose search answers. See `mintlify-branch-preview` » **What merging does and
does not publish**.

```bash
python3 scripts/replay_probe.py --branch <preview name> \
  --query "<the Question: line>" --query "<paraphrase>" --query "<paraphrase>" \
  --present "<each heading the change adds>" \
  --absent "<each sentence the change deletes, and each sentence on Changes live text:>"
```

- `--branch` is the preview name: the branch lowercased, with each `/` as `-`.
- Each `--query` prints the ranked section titles on both hosts, and the rank of each section
  that carries a `--present` or `--absent` string. This is the search reach (F13).
- Each string prints the pages that carry it on both hosts. This is the exact reach (F12). On
  the preview, each `--present` string is on the page you changed, and each `--absent` string
  is on no page.
- The probe exits 0 whatever it finds, so read the output.
- An HTTP `404` means the preview is not built yet. If the search does not return a section
  you added, the index can still be catching up: wait a few minutes and run the probe again
  before you change the page.
- The probe matches each string as a pattern, and the judge matches it as fixed text. Check a
  string that carries `.`, `(` or `$` by eye.

On the `Replay:` line, write the F12 page counts and the F13 ranks on each host, or why the
probe did not run.

## Replacing a live page with a supplied draft

"Here is the new copy for this page" is a **merge**, not a paste. A draft that has been
through an editor, a Google Doc, or a chat attachment arrives stripped of things the live
page has, and the loss is silent — the new file is valid MDX and `validate` passes at 0/0
either way. Diff the two before you write anything:

```bash
# which images the draft dropped
git show origin/main:<page>.mdx | grep -o 'images/[^")]*' | sort > /tmp/old
grep -o 'images/[^")]*' <draft> | sort > /tmp/new
diff /tmp/old /tmp/new
```

Three things a draft routinely loses, all seen on one page:

- **Images, while keeping their captions.** A `<Frame>` that arrives holding only its caption
  text had an `<img>` in it on the live page. Bare `<img>` tags and `![]()` images vanish
  with no trace at all — the image diff above is the only thing that finds those.
- **A heading level.** Dropping a `##` re-parents every `###` under it into the previous
  section, which silently moves the whole sequence under an unrelated heading in the
  on-page TOC.
- **Link form.** Drafts written outside the repo use absolute `https://docs.extole.com/…`
  links where the standard is a site path, and guess at My Extole routes. Check any
  `my.extole.com/…` path against how the rest of the corpus writes it
  (`grep -rno "my\.extole\.com/[a-z-]*" --include=*.mdx .`) — `/security` is not a route and
  all 39 other links to that page use `/security-center`.

**Some dropped images are not losses — they are orphans**, because the rewrite deleted the
step they illustrated. That is the author's call, not yours: leave those out rather than
placing a screenshot next to an instruction it does not show, and name each one in the PR
body with what it depicts, so the author can say in one line where it should go. Never
invent a caption or re-home a screenshot to keep a count whole.

Everything else comes from the draft verbatim. Apply the unambiguous fixes above and flag
them; do not rewrite the author's prose to the terminology table on a page they just wrote.

## Self-review checklist

Derived from repeated reviewer feedback — clearing these is the point of this skill. Each
item checks conformance to `.mintlify/AGENTS.md` rather than restating it.

- [ ] **Terminology** matches the glossary, and is consistent throughout — the same concept
      is never spelled or cased two ways on one page.
- [ ] **No hedging or filler** — swept against the de-hedge list.
- [ ] **Written from the behavior, not the failure** — no pitfall framing ("confident wrong
      answer", "unless you know", "nothing tells you", "silently", "answers `200` and"), per
      **Write how it works, never how it fails** in `.mintlify/AGENTS.md`. Text promoted from an
      internal source is rewritten sentence by sentence before placement.
- [ ] **Title and headings** in Title Case; real `##` headings, not bold lines.
- [ ] **Imperative** how-to steps; reader addressed as "you".
- [ ] **Navigation paths and UI elements** bolded, not quoted.
- [ ] **Numbers, units, spelling** follow the standard.
- [ ] **Accuracy** — wording matches actual product behavior and current UI labels and
      status text; no invented values. Setting names come from the component's
      `display_name`, not from memory — see **Naming a My Extole setting** above.
- [ ] **Placement** — a new page sits in the tab the actor test chose, not in
      Guides by default. Mechanism, diagnosis, tags, domains, and request
      parameters belong in Technical Docs even when the symptom is a campaign. Each
      rule, setting, and event the change names was searched in the corpus, and a
      name another page already covers links there instead of being described again.
      See **Do not duplicate across tabs** in `product-docs-placement`.
- [ ] **Frontmatter** present (`title`, `description`); **page path added to `docs.json`**.
- [ ] **Links and images resolve** — internal links are site paths, images are
      root-relative repo assets, no `doc:slug` and no remote `expires=` URL.
- [ ] **Literals** — event names, schema fields, and API identifiers left verbatim.
- [ ] **Expert settings** — an expert setting is named only where the page's task needs it,
      and there the page tells the reader to turn on **Show Expert**. See **Expert
      settings** in `.mintlify/AGENTS.md`.
- [ ] **Open decisions** matched to the surrounding page, not silently standardized.
- [ ] **`npx mint@latest validate` is clean** (0 errors, 0 warnings).

## Describing a My Extole behaviour: read the screen's own code

A page that tells a reader to click something in My Extole is describing
[`extole/showtime`](https://github.com/extole/showtime). Its components carry two things worth
reading before you write: the exact label on the control, and the condition around it — which
tells you **which paths already warn the reader and which leave them on their own**. That
difference is usually the most useful sentence on the page, and no screenshot shows it.

[#163](https://github.com/extole/product-docs/pull/163) is the worked example. The subject was
publishing a campaign that is not live yet, and the flat version — "remember to publish" — is
what the page already implied. Three components said something better:

- `GoLiveModal.vue` checks `is_published` before it launches and, when the campaign has a draft,
  offers **Publish Changes and Go Live** or **Go Live with Last Published Version**. The
  **Go Live** path guards the reader.
- `CampaignScheduleModal.vue` has no such check, so a scheduled go-live does not. The page can
  now say which path asks you and which does not, instead of asking every reader to remember.
- `CampaignListItem.vue` renders **Unpublished changes** only when the campaign has a draft, and
  the **Last Published** date only when it has ever been published — so "no **Last Published**
  date" is a check the reader can actually perform.

The labels came out of the same files: the editor's button reads **Apply**, and the page had
said "the blue Apply Changes button" three times.

Where the behaviour is the platform's rather than the screen's, the same rule points at
[`extole/pluribus`](https://github.com/extole/pluribus). Here `CampaignPojo.getState()` derives
a campaign's state from its dates on every read and returns `NOT_LAUNCHED` before it ever tests
the start date, which is why a start date on a never-published campaign never takes effect —
a sentence worth writing only because it was read, not assumed.

## Reviewer comments

To read and resolve inline PR comments — the common "apply the reviewer's suggestions" task:

- List them: `gh api repos/extole/product-docs/pulls/<n>/comments --jq '.[] | {path,line:(.line//.original_line),body,id}'`.
- Apply straightforward suggestions directly, correcting obvious typos in the suggestion
  text; **surface genuinely ambiguous ones to the user** instead of guessing.
- Reply on each thread with the commit and what changed, then **leave it open for the
  reviewer to resolve**. Whether a reply addresses a comment is the commenter's judgement, and
  resolving hides the thread before they have read the answer. `tech`'s
  [`pr-comment-merge-policy`](../../../../../.agents/skills/pr-comment-merge-policy/SKILL.md)
  is canonical here and applies to every repository.

## PR workflow

- The default branch is **`main`**. Branch from and target it. There is **no branch-name
  constraint** in this repo — the `v4.0.0_<slug>` prefix that `extole/product-docs-readme`
  requires for ReadMe mirroring means nothing here. Use a bare ticket id (`ENG-12345`) or a
  short kebab-case slug, matching the convention the tech repo uses.
- Doc changes end with an **open PR** (`gh pr create`), which is what produces the
  reviewable Mintlify preview. A docs-standards or terminology PR is a good candidate for
  **draft**, so the docs team can ratify wording before merge.
- The PR body opens with the lines in **The pull request body** above. It also carries a
  **Preview** section with a working Mintlify link to every page the PR adds or changes. Build and check the links as
  [`mintlify-branch-preview`](../mintlify-branch-preview/SKILL.md) » **Put a preview link
  to every changed page in the PR body** says.
- Keep the PR scoped to docs. Don't touch `api-reference/` specs, `scripts/`, or
  `url-map.json` unless that is the task.

## Changing the standards themselves

Edit [`.mintlify/AGENTS.md`](../../../.mintlify/AGENTS.md). Do not add the rule to this
skill or to `product-docs-style.mdc` as well — a second copy is a copy that drifts, and
every surface except Claude Code and Cursor will only ever see the canonical file.
