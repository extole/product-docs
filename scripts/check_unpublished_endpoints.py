#!/usr/bin/env python3
"""Report pages that name an Extole API endpoint the published API reference does not hold.

A reader cannot open a reference page for an operation that no bundle under
`api-reference/*.json` publishes, so a page that tells them to call one leaves them with
no schema, no scopes and no errors. This lists every versioned API path a page names,
`/v<n>/...` or `/api/v<n>/...`, bare or on an Extole host, with its HTTP method when the
page gives one, and reports each one that no bundle publishes. It reads the customer tabs,
not `runbooks/`, which are Extole's own:

  UNPUBLISHED  <page>:<line>  <method and path as the page writes it>

A path matches a bundle path when both have the same number of segments and each
segment is equal or a `{parameter}` on either side. A method the page gives must be one
the bundle publishes for that path.

Exit status: 0 when no page names an unpublished endpoint, 1 when one does.

Usage:
  python3 scripts/check_unpublished_endpoints.py                  # every page in this checkout
  python3 scripts/check_unpublished_endpoints.py <page.mdx> ...   # only these pages
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CONTENT_DIRECTORIES = ("guides", "product", "technical", "news")
METHODS = ("GET", "POST", "PUT", "PATCH", "DELETE")
ENDPOINT = re.compile(
    r"(?:\b(?P<method>GET|POST|PUT|PATCH|DELETE)\s+)?"
    r"(?:https?://(?P<host>[A-Za-z0-9{}.-]+)|(?<![^\s`'\"(\[]))"
    r"(?P<path>/(?:api/)?v\d+(?:/[A-Za-z0-9_{}.:-]+)+)"
)
EXTOLE_HOST = re.compile(r"(^|\.)extole\.(io|com)$")


def published_operations(root: Path) -> dict[tuple[str, ...], set[str]]:
    operations: dict[tuple[str, ...], set[str]] = {}
    for bundle in sorted((root / "api-reference").glob("*.json")):
        for path, item in json.loads(bundle.read_text()).get("paths", {}).items():
            methods = {key.upper() for key in item if key.upper() in METHODS}
            operations.setdefault(segments(path), set()).update(methods)
    return operations


def segments(path: str) -> tuple[str, ...]:
    return tuple(part for part in path.split("/") if part)


def is_parameter(segment: str) -> bool:
    return segment.startswith("{") and segment.endswith("}")


def same_path(named: tuple[str, ...], published: tuple[str, ...]) -> bool:
    return len(named) == len(published) and all(
        a == b or is_parameter(a) or is_parameter(b) for a, b in zip(named, published)
    )


def is_published(method: str | None, path: str, operations: dict[tuple[str, ...], set[str]]) -> bool:
    named = segments(path.rstrip(".:"))
    return any(
        same_path(named, published) and (method is None or method in methods)
        for published, methods in operations.items()
    )


def extole_endpoints(line: str) -> list[tuple[str | None, str]]:
    endpoints = []
    for match in ENDPOINT.finditer(line):
        method, host, path = match.group("method", "host", "path")
        if host is None or EXTOLE_HOST.search(host):
            endpoints.append((method, path))
    return endpoints


def findings(page: Path, operations: dict[tuple[str, ...], set[str]]) -> list[str]:
    reported = []
    for number, line in enumerate(page.read_text().splitlines(), start=1):
        for method, path in extole_endpoints(line):
            if not is_published(method, path, operations):
                named = f"{method} {path}" if method else path
                reported.append(f"UNPUBLISHED  {page.relative_to(ROOT)}:{number}  {named}")
    return reported


def pages(arguments: list[str]) -> list[Path]:
    if arguments:
        return [Path(argument).resolve() for argument in arguments if argument.endswith(".mdx")]
    return sorted(page for directory in CONTENT_DIRECTORIES for page in (ROOT / directory).rglob("*.mdx"))


def main(arguments: list[str]) -> int:
    operations = published_operations(ROOT)
    if not operations:
        print("No operations found in api-reference/*.json", file=sys.stderr)
        return 2
    reported = [finding for page in pages(arguments) for finding in findings(page, operations)]
    print("\n".join(reported) if reported else "No page names an unpublished endpoint.")
    return 1 if reported else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
