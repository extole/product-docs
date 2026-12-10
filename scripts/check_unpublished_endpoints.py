#!/usr/bin/env python3
"""Report pages that name an Extole API endpoint the published API reference does not hold.

A reader cannot open a reference page for an operation that no bundle under
`api-reference/*.json` publishes, so a page that tells them to call one leaves them with
no schema, no scopes and no errors. This lists every versioned API path a page names,
`/v<n>/...` or `/api/v<n>/...`, with its HTTP method when the page gives one, and reports
each one that no bundle publishes, once per line:

  UNPUBLISHED  <page>:<line>  <method and path as the page writes it>

A path counts as Extole's when it is bare, on an `extole.io` or `extole.com` host, on a
placeholder host such as `$EXTOLE_API_HOST`, `<your program domain>` or `{{base_url}}`, or
starts with `/api/v<n>/`, the consumer API that runs on a client's own domain. A path on
any other host is a partner's and is skipped.

A path matches a bundle path when both have the same number of segments and each
segment is equal, or one side is a `{parameter}`. A literal segment on the page does not
match a parameter where a bundle publishes a literal at that position, so
`/v6/webhooks/events` is not read as `/v6/webhooks/{id}`. A method the page gives must
be one the bundle publishes for that path.

It reads the customer tabs, not `runbooks/`, which are Extole's own. With `--base`, it
reports only endpoints that the page at that ref did not already name.

Exit status: 0 when no page names an unpublished endpoint, 1 when one does, 2 when the
check could not run.

Usage:
  python3 scripts/check_unpublished_endpoints.py                         # every page
  python3 scripts/check_unpublished_endpoints.py <page.mdx|directory> ...
  python3 scripts/check_unpublished_endpoints.py --base origin/main <page.mdx> ...
"""
from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CONTENT_DIRECTORIES = ("guides", "product", "technical", "news")
HTTP_METHODS = ("GET", "POST", "PUT", "PATCH", "DELETE")
ENDPOINT = re.compile(
    r"(?:\b(?P<method>GET|POST|PUT|PATCH|DELETE)\s+[\"']?)?"
    r"(?:(?:https?://)?(?P<host>"
    r"[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)*\.[A-Za-z]{2,}(?::\d+)?"
    r"|\$\{?[A-Za-z_][A-Za-z0-9_]*\}?"
    r"|<[^<>]+>"
    r"|\{\{[^{}]+\}\})"
    r"|(?<![^\s`'\"(\[>|:]))"
    r"(?P<path>/(?:api/)?v\d+(?:/[A-Za-z0-9_{}.:-]+)+)"
)
EXTOLE_HOST = re.compile(r"(^|\.)extole\.(io|com)(:\d+)?$")
PLACEHOLDER_HOST = re.compile(r"^(\$|<|\{\{)")
CONSUMER_PATH = re.compile(r"^/api/v\d+/")


class CheckDidNotRun(RuntimeError):
    pass


class Operations:
    def __init__(self, paths: dict[tuple[str, ...], set[str]]):
        self.paths = paths
        self.literals = {
            (published[:index], segment)
            for published in paths
            for index, segment in enumerate(published)
            if not is_parameter(segment)
        }

    def matches(self, named: tuple[str, ...], published: tuple[str, ...]) -> bool:
        if len(named) != len(published):
            return False
        for index, (page_segment, published_segment) in enumerate(zip(named, published)):
            if page_segment == published_segment or is_parameter(page_segment):
                continue
            if not is_parameter(published_segment) or (published[:index], page_segment) in self.literals:
                return False
        return True

    def publishes(self, method: str | None, path: str) -> bool:
        named = segments(path.rstrip(".:"))
        return any(
            self.matches(named, published) and (method is None or method in methods)
            for published, methods in self.paths.items()
        )


def published_operations(root: Path) -> Operations:
    paths: dict[tuple[str, ...], set[str]] = {}
    for bundle in sorted((root / "api-reference").glob("*.json")):
        for path, item in json.loads(bundle.read_text()).get("paths", {}).items():
            methods = {key.upper() for key in item if key.upper() in HTTP_METHODS}
            paths.setdefault(segments(path), set()).update(methods)
    if not paths:
        raise CheckDidNotRun(f"no operations found in {root / 'api-reference'}/*.json")
    return Operations(paths)


def segments(path: str) -> tuple[str, ...]:
    return tuple(part for part in path.split("/") if part)


def is_parameter(segment: str) -> bool:
    return segment.startswith("{") and segment.endswith("}")


def is_extole(host: str | None, path: str) -> bool:
    return (host is None or EXTOLE_HOST.search(host) is not None
            or PLACEHOLDER_HOST.match(host) is not None or CONSUMER_PATH.match(path) is not None)


def extole_endpoints(line: str) -> list[str]:
    endpoints: list[str] = []
    for match in ENDPOINT.finditer(line):
        method, host, path = match.group("method", "host", "path")
        named = f"{method} {path}" if method else path
        if is_extole(host, path) and named not in endpoints:
            endpoints.append(named)
    return endpoints


def split_method(named: str) -> tuple[str | None, str]:
    method, _, path = named.rpartition(" ")
    return (method or None, path)


def unpublished(text: str, operations: Operations) -> list[tuple[int, str]]:
    return [
        (number, named)
        for number, line in enumerate(text.splitlines(), start=1)
        for named in extole_endpoints(line)
        if not operations.publishes(*split_method(named))
    ]


def base_text(base: str, page: Path) -> str:
    if subprocess.run(["git", "-C", str(ROOT), "rev-parse", "--verify", "--quiet", f"{base}^{{commit}}"],
                      capture_output=True, check=False).returncode != 0:
        raise CheckDidNotRun(f"--base {base} is not a commit in {ROOT}")
    result = subprocess.run(["git", "-C", str(ROOT), "show", f"{base}:{page.relative_to(ROOT)}"],
                            capture_output=True, text=True, check=False)
    return result.stdout if result.returncode == 0 else ""


def pages(arguments: list[str]) -> list[Path]:
    found: list[Path] = []
    for argument in arguments or CONTENT_DIRECTORIES:
        path = Path(argument).resolve() if Path(argument).is_absolute() else (Path.cwd() / argument).resolve()
        if ROOT not in path.parents and path != ROOT:
            raise CheckDidNotRun(f"{argument} is outside {ROOT}")
        if path.is_dir():
            found.extend(sorted(path.rglob("*.mdx")))
        elif path.is_file() and path.suffix == ".mdx":
            found.append(path)
        else:
            raise CheckDidNotRun(f"{argument} is not an .mdx page or a directory")
    return found


def main(arguments: list[str]) -> int:
    parser = argparse.ArgumentParser(description="Report endpoints the API reference does not publish.")
    parser.add_argument("--base", help="report only endpoints the page at this ref did not already name")
    parser.add_argument("pages", nargs="*")
    options = parser.parse_args(arguments)
    try:
        operations = published_operations(ROOT)
        reported = []
        for page in pages(options.pages):
            already = ({named for _, named in unpublished(base_text(options.base, page), operations)}
                       if options.base else set())
            reported.extend(
                f"UNPUBLISHED  {page.relative_to(ROOT)}:{number}  {named}"
                for number, named in unpublished(page.read_text(), operations)
                if named not in already
            )
    except CheckDidNotRun as error:
        print(f"check did not run: {error}", file=sys.stderr)
        return 2
    print("\n".join(reported) if reported else "No page names an unpublished endpoint.")
    return 1 if reported else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
