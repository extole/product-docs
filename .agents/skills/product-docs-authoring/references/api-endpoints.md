# Naming an API endpoint

The [self-review checklist](../SKILL.md#self-review-checklist) sends you here when
`scripts/check_unpublished_endpoints.py` reports an endpoint.

A page that tells the reader to call an endpoint sends them to the API Reference for its
scopes, fields and errors. Only operations in `api-reference/*.json` have a reference page.
Run the check on each page you changed:

```bash
python3 scripts/check_unpublished_endpoints.py <page.mdx> ...
```

It prints `UNPUBLISHED <page>:<line> <endpoint>` for each Extole API path that no bundle
publishes, and exits 1. For each line your change added:

- **The reference publishes an operation that does the same job:** name that one and link
  its reference page.
- **It is not an Extole API** (a partner's path written without its host): leave it.
- **Otherwise:** keep it on the page only if the reader cannot do the task without it, and
  flag it in the PR body under Risks. Name the endpoint and ask the docs owner whether to
  publish it before the page merges. Publishing is a pluribus change: the endpoint needs an
  API spec category, and `extole/openapi` syncs the bundle here.

An unpublished endpoint that was already on a page you edited is not yours to flag unless
fixing it is the task.
