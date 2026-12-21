---
name: mintlify-branch-preview
description: Must be read before opening a branch or pull request in this repo, and whenever someone needs to see how a page will render.
---

# Mintlify preview & validation

This repo builds with **Mintlify** and `main` publishes the live customer site, so a change is reviewed before it is published. There are two ways to see it rendered first, and one gate that must pass either way.

## The gate: the MDX build must be clean

Mintlify pages are **MDX**, which is JSX-strict. A bare `<`, an unclosed tag, a stray `{`, or a nav entry pointing at a file that doesn't exist fails the whole build, not one page. Run this before you open a PR:

```bash
npx mint@latest validate    # target: 0 errors, 0 warnings
```

`main` is at 0/0, so anything else is something you introduced. `validate` fails on **warnings** as well as errors.

The nav failure it catches is a `docs.json` entry pointing at a file that does not exist, most often a path with the `.mdx` extension left on:

```
warning - "guides/.../understanding-participation-rate.mdx" is referenced in the
docs.json navigation but the file does not exist.
error Build validation failed with 1 warning(s).
```

Two defects pass `validate`:

- **A page that no `docs.json` group lists.** It serves at its URL and appears in no sidebar or search. `python3 scripts/check_navigation.py` reports it, along with paths that do not mirror their navigation group. Run it alongside `validate`.
- **A page the hosted build drops.** The hosted build is stricter than `validate` and `mint dev`, and it fails one page, not the run. The **Mintlify Deployment** check is green and the page you edited answers `404`. So request the preview path of every page you touched, as **Put a preview link to every changed page in the PR body** below says. The known causes are in [`references/preview-failures.md`](references/preview-failures.md).

## Local preview

```bash
npx mint@latest dev        # http://localhost:3000
```

It renders the whole site from the working tree. Use it to check heading structure, the on-page table of contents, callout components, image paths, and where a page landed in the sidebar.

`validate` proves that the MDX parses, not that the page renders what you meant, and nothing in CI reads the rendered HTML. To count a rendering defect across every page, drive the dev server as [`references/preview-failures.md`](references/preview-failures.md) » **Count a rendering defect across the site** says.

## CI runs the gate on every PR

[`.github/workflows/validate.yml`](../../../.github/workflows/validate.yml) runs `mint validate` at the version pinned in `package.json` on every pull request, on pushes to `main`, and on manual dispatch. The **`validate`** check is a required status check on `main`, alongside one approving review.

On a pull request, the **`new findings`** job runs [`scripts/check_new_findings.py`](../../../scripts/check_new_findings.py) for navigation and for broken links. It fails on a page left out of `docs.json` or a broken link that `main` does not have, and reports separately when the check could not run. It is not a required check, so a red `new findings` does not block a merge: fix what it names before you ask for review.

`mint@latest` on your machine can be newer than the pinned version. When the two disagree, CI decides.

The workflow carries no `paths:` filter on purpose. A required check that is skipped never reports a conclusion, so a path filter would leave any PR outside those paths pending with no end.

## Shared preview: open the PR, or ask the API

Mintlify serves a branch of this repo at `https://extole-<branch>.mintlify.site` once it has built a preview of that branch. That is the rendered preview to send a reviewer.

**The host comes from the branch name.** The name becomes a DNS label, so Mintlify lowercases it and turns each `/` into a `-`: `docs/loyalty-content-gaps` is served at `extole-docs-loyalty-content-gaps.mintlify.site`. The name must otherwise be `[a-z0-9-]`, and the whole `extole-<branch>` label must fit in a DNS label, which is 63 characters. Nothing else about the branch name affects the preview.

**Normal path: open the PR.** The Mintlify GitHub App deploys each branch that has a pull request. It posts a `Preview deployment for your docs` comment on the pull request within seconds, and then edits that comment in place to 🟢 Ready when the build ends, usually two to four minutes later. The link works only after that edit, so read the comment again before you rely on it. A build that ends 🔴 Failed also posts a comment, with no link.

**The View Preview link opens the first changed page in path order**, which is often not the page the PR is for. When the PR changes only `docs.json` or the API bundles, it opens the site root. Build the link to the page you mean: the host, then the page's file path with `.mdx` dropped. **Put a preview link to every changed page in the PR body** below prints them.

**When there is no PR, ask for the preview directly.** A branch with no pull request has no preview, and its host answers `404` until you request a build. The OpenAPI preview pipeline does this for its `openapi-preview-*` branches:

```bash
curl -X POST \
  -H "Authorization: Bearer $MINTLIFY_API_KEY" \
  -H "Content-Type: application/json" \
  --data '{"branch":"YOUR_BRANCH"}' \
  "https://api.mintlify.com/v1/project/preview/$MINTLIFY_PROJECT_ID"
```

It returns `{"statusId":"…","previewUrl":"https://extole-YOUR_BRANCH.mintlify.site"}`. Read `GET https://api.mintlify.com/v1/project/update-status/{statusId}` until `status` is `success`, which takes about 90 seconds for this site, and only then share the link. `POST /v1/project/update/{projectId}` does the same for `main`, and publishes docs.extole.com.

`MINTLIFY_API_KEY` and `MINTLIFY_PROJECT_ID` come from the API keys page of the Mintlify dashboard. `extole/openapi` holds them as repository secrets for its preview pipeline.

### Put a preview link to every changed page in the PR body

Every PR body has a **Preview** section with one link for each page the PR adds or changes. A reviewer opens the page they need from the description.

1. Print the section:

   ```bash
   python3 scripts/preview_links.py
   ```

   [`scripts/preview_links.py`](../../../scripts/preview_links.py) lists the pages that differ from `origin/main`, builds each URL, and uses the page title as the link text:

   ```markdown
   ## Preview

   - [Find Components Over REST](https://extole-find-components-over-rest.mintlify.site/technical/platform-integrations/rest-apis/find-components-over-rest) (new)
   - [Configuration Concepts](https://extole-find-components-over-rest.mintlify.site/technical/configuring-extole/configuration-concepts)
   ```

   It reads the pages and titles from the branch, and leaves out `api-reference/` and agent files. If only `docs.json` changed, it prints nothing: link the pages whose navigation moved by hand.
2. Put the section in the body and open the PR.
3. Wait for the bot comment to show 🟢 Ready. Then check each link:

   ```bash
   python3 scripts/preview_links.py --check
   ```

   Every link must print `200`. The script exits 1 when one does not.
4. If a link prints `404`, follow [`references/preview-failures.md`](references/preview-failures.md) » **A page answers 404 on a green preview**. Until the link returns `200`, say in the Preview section that the page does not load yet. Do not remove the link.
5. If a later push adds or removes a changed page, update the Preview section.

### A preview URL in a request names a branch that already exists

Review feedback often arrives as the preview link the reviewer was reading ("here are some updates to make to this doc: `extole-docs-…mintlify.site/…`"). That link is somebody's open branch, not a page on the live site. The edits belong as a commit on that branch. A second PR off `main` for the same pages splits the review, and it cannot be previewed at the URL the request came from.

1. Map the host to its branch. Strip the `extole-` prefix. What is left is the branch with its slashes turned to hyphens, so more than one branch name can produce it. Resolve it against the branches that exist:

   ```bash
   git ls-remote --heads origin | grep -i loyalty-content-gaps
   gh pr list --repo extole/product-docs --state open --head docs/loyalty-content-gaps
   ```

2. Read the page at the branch tip, not on `main` and not in the preview HTML. A preview host serves pages that `main` does not have yet, and the deployed copy is behind the branch. Another round of feedback can already have changed the sentence you were sent:

   ```bash
   git log --format='%h %ad %s' --date=iso -5 origin/<branch>
   git show origin/<branch>:<path/to/page.mdx>
   ```

3. Fetch the branch, commit on its tip, and fetch it again before you push. If the branch moved, merge its tip into your commit and read the page again. Then say on the PR what you changed. The preview host does not change, so the reviewer's own link shows the edits once **Mintlify Deployment** is green.

## What merging does and does not publish

- Merging to `main` makes the Mintlify GitHub App deploy the default branch.
- **It publishes docs.extole.com.** This repo serves the live customer site, so a merge to `main` is a publish. Review it as one.
- **It does not gate the AI assistants.** They can read an unmerged branch, but only through its preview. `extole_docs_search` / `extole_docs_get` with a `docsBranch` read the preview's `https://extole-<branch>.mintlify.site/mcp`, with no fallback to GitHub and none to `main`. So a branch is readable only when:
  - it has a preview. A branch with a pull request gets one from the GitHub App. A branch with no pull request needs the `POST /v1/project/preview` call above.
  - the preview's search answers. The search index is several minutes behind the finished build. Run [`scripts/replay_probe.py`](../../../scripts/replay_probe.py) against the preview, and rely on the branch only when its search returns the text you changed.
  - `docsBranch` names it in a form the assistants accept: the branch lowercased, `[a-z0-9-]+`. They do not accept a `/`, so for a branch whose name has one, pass the full preview URL.

## Scope

- Applies to the customer-visible content directories (`guides/`, `product/`, `technical/`, `news/`, `runbooks/`) and `docs.json`.
- The **API Reference** tab is generated by Mintlify from the OpenAPI bundles in `api-reference/`, which are **written by CI and must not be hand-edited**. `sync-to-mintlify.yml` in [extole/openapi](https://github.com/extole/openapi) copies them here after pluribus `master` changes the REST layer, opens a PR, waits for `validate`, merges it, and publishes the site.
- Branches named **`openapi-preview-*`** belong to that same pipeline: a pluribus pull request that changes the REST layer gets one, so its API reference can be previewed before it merges. Do not push to, rename, or merge those branches by hand. The pipeline deletes them when their pluribus PR closes.
- Applies no matter what opens the branch or PR: a person, Cursor, Codex, Claude Code, or an automated agent. Any tool that changes a page here owes a clean `validate`.
