#!/usr/bin/env python3
"""Check that the redirects for moved and removed pages agree and lead somewhere.

A redirect lives in two files. `docs.json` holds the list Mintlify serves, and `url-map.json`
holds the same list as the record of old URLs. `mint validate` reads neither destination nor
agreement, so this reports:

  DRIFT     a redirect that one of the two files has and the other does not
  SOURCE    a source that is not a site path: no leading `/`, or a trailing `/` or `.mdx`
  DUPLICATE a source that has more than one destination
  SHADOW    a redirect whose source is, or whose pattern covers, a page that exists
  CHAIN     a redirect whose destination is, or matches, the source of another redirect
  MISSING   a destination that is not a page in this checkout

A page is an `.mdx` file, or an operation in an `api-reference/*.json` bundle. Mintlify serves an
operation at /api-reference/<tag>/<summary>, and under the bundle's name for some bundles, so
either form counts as a page. A destination that is itself a pattern is not read.

Exit 1 on a finding, and 2 when a file this reads is absent or is not what it expects.

Usage:
  python3 scripts/check_redirects.py            # this checkout
  python3 scripts/check_redirects.py <root>     # another checkout, such as one at `main`
"""
from __future__ import annotations

import json
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from build_readme_redirects import mintlify_slug  # noqa: E402

URL_MAP_LISTS = ("redirects", "readme_redirects")
API_TAB = "/api-reference"
IGNORED_DIRECTORIES = ("node_modules", "drafts")


class CheckDidNotRun(Exception):
    pass


def pairs(redirects: list[dict]) -> list[tuple[str, str]]:
    return [(redirect["source"], redirect["destination"]) for redirect in redirects]


def is_pattern(path: str) -> bool:
    return "*" in path or ":" in path


def pattern_prefix(source: str) -> str:
    return source[: min(index for index in (source.find("*"), source.find(":")) if index >= 0)]


def page_path(destination: str) -> str:
    return destination.split("#", 1)[0].split("?", 1)[0].rstrip("/")


def is_external(destination: str) -> bool:
    return destination.startswith(("http://", "https://"))


def has_site_path_shape(source: str) -> bool:
    return source.startswith("/") and not source.endswith(".mdx") and (source == "/" or not source.endswith("/"))


def findings(served: list[tuple[str, str]], recorded: list[tuple[str, str]], pages: set[str]) -> list[str]:
    found: list[str] = []
    for source, destination in sorted(set(served) - set(recorded)):
        found.append(f"DRIFT     {source} -> {destination}  (docs.json only)")
    for source, destination in sorted(set(recorded) - set(served)):
        found.append(f"DRIFT     {source} -> {destination}  (url-map.json only)")

    redirects = sorted(set(served))
    exact_sources = {source for source, _ in redirects if not is_pattern(source)}
    prefixes = [(pattern_prefix(source), source) for source, _ in redirects if is_pattern(source)]

    for source, count in sorted(Counter(source for source, _ in redirects).items()):
        if count > 1:
            found.append(f"DUPLICATE {source}  ({count} destinations)")
    for source, destination in redirects:
        if not has_site_path_shape(source):
            found.append(f"SOURCE    {source}")
        if is_pattern(source):
            if any(page.startswith(pattern_prefix(source)) for page in pages):
                found.append(f"SHADOW    {source}")
        elif source in pages:
            found.append(f"SHADOW    {source}")
        if is_external(destination) or is_pattern(destination):
            continue
        path = page_path(destination)
        covering = [pattern for prefix, pattern in prefixes if path.startswith(prefix) and pattern != source]
        if path in exact_sources or covering:
            found.append(f"CHAIN     {source} -> {destination}")
        elif path not in pages:
            found.append(f"MISSING   {source} -> {destination}")
    return found


def is_ignored(relative: Path) -> bool:
    return relative.parts[0].startswith(".") or relative.parts[0] in IGNORED_DIRECTORIES or relative.name.endswith(".draft.mdx")


def file_pages(root: Path) -> set[str]:
    pages: set[str] = set()
    for path in root.rglob("*.mdx"):
        relative = path.relative_to(root)
        if is_ignored(relative):
            continue
        page = "/" + str(relative)[: -len(".mdx")]
        pages.add(page)
        if page.endswith("/index"):
            pages.add(page[: -len("/index")])
    return pages


def operation_pages(root: Path) -> set[str]:
    pages = {API_TAB}
    for bundle in sorted((root / "api-reference").glob("*.json")):
        operations = [
            operation
            for methods in json.loads(bundle.read_text(encoding="utf-8")).get("paths", {}).values()
            for operation in methods.values()
            if isinstance(operation, dict) and operation.get("tags") and operation.get("summary")
        ]
        for operation in operations:
            page = f"{mintlify_slug(str(operation['tags'][0]))}/{mintlify_slug(str(operation['summary']))}"
            pages.add(f"{API_TAB}/{page}")
            pages.add(f"{API_TAB}/{bundle.stem}/{page}")
    return pages


def redirect_lists(root: Path) -> tuple[list[tuple[str, str]], list[tuple[str, str]]]:
    try:
        served = pairs(json.loads((root / "docs.json").read_text(encoding="utf-8"))["redirects"])
        url_map = json.loads((root / "url-map.json").read_text(encoding="utf-8"))
        recorded = [pair for name in URL_MAP_LISTS for pair in pairs(url_map[name])]
    except (OSError, KeyError, json.JSONDecodeError) as unreadable:
        raise CheckDidNotRun(f"{type(unreadable).__name__}: {unreadable}") from unreadable
    return served, recorded


def main() -> int:
    root = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent.parent
    try:
        served, recorded = redirect_lists(root)
    except CheckDidNotRun as did_not_run:
        print(f"Check did not run: {did_not_run}", file=sys.stderr)
        return 2
    found = findings(served, recorded, file_pages(root) | operation_pages(root))
    for finding in found:
        print(finding)
    print(f"{len(set(served))} redirects, {len(found)} findings")
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main())
