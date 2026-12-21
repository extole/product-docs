#!/usr/bin/env python3
"""Report pages that name an Extole API endpoint the published API reference does not hold.

A reader cannot open a reference page for an operation that no bundle under
`api-reference/*.json` publishes, so a page that tells them to call one leaves them with
no schema, no scopes and no errors. This lists every versioned API path a page names,
`/v<n>/...` or `/api/v<n>/...`, with its HTTP method when the page gives one, and reports
each one that no bundle publishes, once per line:

  UNPUBLISHED  <page>:<line>  <method and path as the page writes it>

A path counts as Extole's when it is bare, on an `extole.io` or `extole.com` host, on a
placeholder host whose name says it is Extole's (`$EXTOLE_API_HOST`, `<your program
domain>`, `{{base_url}}`), or starts with `/api/v<n>/`, the consumer API that runs on a
client's own domain. A path on any other host is a partner's and is skipped.

A path matches a bundle path when both have the same number of segments and each
segment is equal, or one side is a `{parameter}`. A literal segment on the page does not
match a parameter where a bundle publishes a literal at that position, so
`/v6/webhooks/events` is not read as `/v6/webhooks/{id}`; a literal at that position in a
published path of any length counts. A method the page gives must
be one the bundle publishes for that path.

It reads the customer tabs, and skips `runbooks/`, which are Extole's own, under any
directory it walks. With `--base`, it reports only endpoints that the page at that ref did
not already name; a page new since that ref reports every endpoint.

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
PLACEHOLDER_HOST = re.compile(r"^(\$\{?|<|\{\{).*(extole|base_url|program domain)", re.IGNORECASE)
CONSUMER_PATH = re.compile(r"^/api/v\d+/")
HTML_TAG = re.compile(r"^<[A-Za-z][A-Za-z0-9]*(\s[^<>]*)?>$")


class CheckDidNotRun(RuntimeError):
    pass


Endpoint = tuple[str | None, str]


class Operations:
    def __init__(self, paths: dict[tuple[str, ...], set[str]]):
        self.paths = paths
        self.literals = {
            (shape(published[:index]), segment)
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
            if not is_parameter(published_segment) or (shape(published[:index]), page_segment) in self.literals:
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


def shape(path: tuple[str, ...]) -> tuple[str, ...]:
    return tuple("{}" if is_parameter(segment) else segment for segment in path)


def is_parameter(segment: str) -> bool:
    return segment.startswith("{") and segment.endswith("}")


def is_extole(host: str | None, path: str) -> bool:
    return (host is None or HTML_TAG.match(host) is not None or EXTOLE_HOST.search(host) is not None
            or PLACEHOLDER_HOST.match(host) is not None or CONSUMER_PATH.match(path) is not None)


def extole_endpoints(line: str) -> list[Endpoint]:
    endpoints: list[Endpoint] = []
    for match in ENDPOINT.finditer(line):
        method, host, path = match.group("method", "host", "path")
        if is_extole(host, path) and (method, path) not in endpoints:
            endpoints.append((method, path))
    return endpoints


def written(endpoint: Endpoint) -> str:
    method, path = endpoint
    return f"{method} {path}" if method else path


def unpublished(text: str, operations: Operations) -> list[tuple[int, Endpoint]]:
    return [
        (number, endpoint)
        for number, line in enumerate(text.splitlines(), start=1)
        for endpoint in extole_endpoints(line)
        if not operations.publishes(*endpoint)
    ]


def git(*arguments: str) -> subprocess.CompletedProcess:
    return subprocess.run(["git", "-C", str(ROOT), *arguments], capture_output=True, text=True, check=False)


def verify_base(base: str) -> None:
    if git("rev-parse", "--verify", "--quiet", f"{base}^{{commit}}").returncode != 0:
        raise CheckDidNotRun(f"--base {base} is not a commit in {ROOT}")


def base_text(base: str, page: Path) -> str:
    blob = f"{base}:{page.relative_to(ROOT)}"
    if git("cat-file", "-e", blob).returncode != 0:
        return ""
    result = git("show", blob)
    if result.returncode != 0:
        raise CheckDidNotRun(f"git show {blob} failed: {result.stderr.strip()}")
    return result.stdout


def pages(arguments: list[str]) -> list[Path]:
    found: list[Path] = []
    defaults = [str(ROOT / directory) for directory in CONTENT_DIRECTORIES if (ROOT / directory).is_dir()]
    if not arguments and not defaults:
        raise CheckDidNotRun(f"none of {', '.join(CONTENT_DIRECTORIES)} is a directory in {ROOT}")
    for argument in arguments or defaults:
        path = Path(argument).resolve()
        if ROOT not in path.parents and path != ROOT:
            raise CheckDidNotRun(f"{argument} is outside {ROOT}")
        if path.is_dir():
            found.extend(sorted(page for page in path.rglob("*.mdx") if not is_runbook(page)))
        elif path.is_file() and path.suffix == ".mdx":
            found.append(path)
        else:
            raise CheckDidNotRun(f"{argument} is not an .mdx page or a directory")
    return found


def is_runbook(page: Path) -> bool:
    return (ROOT / "runbooks") in page.parents


def main(arguments: list[str]) -> int:
    parser = argparse.ArgumentParser(description="Report endpoints the API reference does not publish.")
    parser.add_argument("--base", help="report only endpoints the page at this ref did not already name")
    parser.add_argument("pages", nargs="*")
    options = parser.parse_args(arguments)
    try:
        operations = published_operations(ROOT)
        if options.base:
            verify_base(options.base)
        reported = []
        for page in pages(options.pages):
            already = ({endpoint for _, endpoint in unpublished(base_text(options.base, page), operations)}
                       if options.base else set())
            reported.extend(
                f"UNPUBLISHED  {page.relative_to(ROOT)}:{number}  {written(endpoint)}"
                for number, endpoint in unpublished(page.read_text(), operations)
                if endpoint not in already
            )
    except CheckDidNotRun as error:
        print(f"check did not run: {error}", file=sys.stderr)
        return 2
    print("\n".join(reported) if reported else "No page names an unpublished endpoint.")
    return 1 if reported else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
