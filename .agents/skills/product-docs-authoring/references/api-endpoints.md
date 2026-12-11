# Naming an API endpoint

The [self-review checklist](../SKILL.md#self-review-checklist) sends you here for each page your
change touches that names an Extole API endpoint.

A page that names an endpoint sends the reader to the API Reference for its scopes, fields and
errors. Only operations in `api-reference/*.json` have a reference page. Check each page you
changed against `main`, so that only the endpoints your change added are reported:

```bash
python3 scripts/check_unpublished_endpoints.py --base origin/main <page.mdx or directory> ...
```

It prints `UNPUBLISHED <page>:<line> <endpoint>` for each one, and exits 1. Exit 2 means it did
not run, and its message says why. Handle each line:

- **The reference publishes a newer version or another operation that does the same job**, such
  as `POST /v6/events` for `/v5/events`: name that one and link its reference page.
- **The path is published, but not with the method the page gives**: correct the method if the
  page has it wrong. Otherwise treat it as unpublished.
- **It is not an Extole API** (a partner's path written without its host): leave it.
- **The page names it to describe behavior**, not to have the reader call it, such as which
  responses a setting governs: keep it, and flag it in the PR body under Risks as unpublished.
- **Otherwise**: keep it only if the reader cannot do the task without it, and flag it in the PR
  body under Risks. Name the endpoint and ask the docs owner whether to publish it before the page
  merges. Publishing it is a change in [pluribus](https://github.com/extole/pluribus), which
  [openapi](https://github.com/extole/openapi) syncs into the bundles here. Pluribus leaves out an
  operation with no API spec category, and a deprecated or hidden one, on purpose, so the owner may
  answer no.
