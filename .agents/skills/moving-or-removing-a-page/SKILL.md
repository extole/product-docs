---
name: moving-or-removing-a-page
description: Must be read before moving, renaming or deleting a page, renaming a navigation group, merging two pages into one, or adding or changing a redirect in docs.json or url-map.json.
---

# Moving or removing a page

A published page has a URL that customers saved, that other pages link to, and that search engines and AI assistants hold. A move or a removal keeps every one of those working. A page that has never been on `main` has no such URL, so it needs no redirect.

Where the page goes is a placement decision: [`product-docs-placement`](../product-docs-placement/SKILL.md) owns it. This skill starts once the new path is chosen.

## The redirect lives in two files

- [`docs.json`](../../../docs.json) » `redirects` is the list Mintlify serves.
- [`url-map.json`](../../../url-map.json) » `redirects` is the record of the same list. Its `readme_redirects` list holds the URLs of the site before Mintlify, and `docs.json` carries those too.

Add, change and remove an entry in both files in the same commit. [`scripts/check_redirects.py`](../../../scripts/check_redirects.py) reports an entry that only one file has.

## Move or rename a page

1. Move the file with `git mv`, so the history follows it. The new path mirrors the navigation group chain.
2. In `docs.json` navigation, replace the old path with the new one.
3. Add a redirect from the old URL to the new one, in both files. A URL is the path with a leading `/` and no `.mdx`.
4. Point existing redirects at the new URL. Search both files for the old URL as a `destination`, and change each one. A redirect that leads to another redirect is a chain, and the check reports it.
5. Change each link to the old URL in the pages:

   ```bash
   git grep -n '<old path without .mdx>' -- '*.mdx' docs.json
   ```

   Include links with an anchor. Do not change a literal, such as a URL inside a code sample that shows a response.
6. Run the checks in **Check the result** below.

## Rename a navigation group

A group rename changes the URL of every page in the group. Do the directory move, the navigation change, and one redirect for each published page in one pull request, with the steps above for each page. Do not rename the group in `docs.json` alone.

An API Reference group is different. The sync from `extole/openapi` writes those groups, and a page URL there comes from the OpenAPI tag of the operation. [`product-docs-authoring`](../product-docs-authoring/SKILL.md) » Repo layout and pipeline says where to change them.

## Remove a page, or merge it into another

1. Choose where a reader of the old URL goes now. It is the page that answers the same question, with the anchor of the section when the content moved into one. Do not send every removed URL to a tab root or to the home page: a reader who wanted one answer then lands on an index.
2. Move the content that still holds into that page before you delete the file. Check each fact you move against the destination, so that the page does not say one thing twice or two different things.
3. Delete the file, and remove its path from `docs.json` navigation.
4. Add the redirect, point existing redirects at the new destination, and change the links, as in steps 3 to 5 of **Move or rename a page**.
5. If nothing replaces the page, say so in the pull request, and name the redirect destination you chose and why. That choice is the docs owner's to confirm.

An API operation that the sync removes is the same case. Its old URL needs a redirect to the page that replaces it, one redirect for each operation, or to the overview of its section when nothing replaces it.

## Check the result

```bash
python3 scripts/check_redirects.py
python3 scripts/check_navigation.py
npx mint@latest validate
```

- `check_redirects.py` reports `DRIFT`, `CHAIN`, `SHADOW`, `MISSING` and `DUPLICATE`, and exits 1 on any of them. `SHADOW` is a redirect whose source is a page that exists: remove the redirect, or the page is never served.
- `check_navigation.py` reports a moved page that the navigation does not list, and a path that does not mirror its group.
- `validate` does not read redirect destinations.

`check_redirects.py` cannot resolve a destination that Mintlify generates in the API Reference tab. Its last line counts them. For each such destination you added, and for each destination with an anchor, request the URL on the preview once it is ready:

```bash
curl -s -o /dev/null -w '%{http_code} %{url_effective}\n' -L https://extole-<branch>.mintlify.site<old url>
```

The request must end at `200` on the page you meant. [`mintlify-branch-preview`](../mintlify-branch-preview/SKILL.md) says how the preview host is named.

## In the pull request

- List each old URL with its new one, in the body.
- A moved page is a changed page: give it a line in the **Preview** section.
- If another open pull request edits a page you move, say which one. The second of the two to merge must carry the edit to the new path.

## Scenarios

- **A guide moves from Guides to Technical Docs.** `git mv`, new navigation entry, one redirect in both files, two older redirects repointed, five links changed. All three checks pass.
- **Two pages that answer the same question become one.** The content moves into the page that stays, under a new heading. The removed page redirects to that heading's anchor, and the anchor is requested on the preview.
- **A page is deleted and nothing replaces it.** The pull request names the destination chosen for its URL and asks the docs owner to confirm it.
- **A draft page that is only on a branch is renamed.** No redirect: the old URL was never on `main`.
