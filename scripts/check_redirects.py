#!/usr/bin/env python3
"""Check that the redirects for moved and removed pages agree and lead somewhere.

A redirect lives in two files. `docs.json` holds the list Mintlify serves, and `url-map.json`
holds the same list as the record of old URLs. `mint validate` reads neither destination nor
agreement, so this reports:

  DRIFT     a redirect that one of the two files has and the other does not
  CHAIN     a redirect whose destination is the source of another redirect
  SHADOW    a redirect whose source is a page that exists, so the page is never served
  MISSING   a destination outside the API Reference that is not a page in this checkout
  DUPLICATE a source that has more than one destination

A destination in the API Reference tab that is not a file is a page Mintlify generates from an
OpenAPI bundle. This checkout cannot resolve it, so the last line counts those: request each one
you added on the preview.

Usage:
  python3 scripts/check_redirects.py            # this checkout
  python3 scripts/check_redirects.py <root>     # another checkout, such as one at `main`
"""
from __future__ import annotations

import json
import sys
from collections import Counter
from pathlib import Path

URL_MAP_LISTS = ("redirects", "readme_redirects")
GENERATED_TAB = "/api-reference"


def pairs(redirects: list[dict]) -> list[tuple[str, str]]:
    return [(redirect["source"], redirect["destination"]) for redirect in redirects]


def is_pattern(source: str) -> bool:
    return "*" in source or ":" in source


def page_path(destination: str) -> str:
    return destination.split("#", 1)[0].split("?", 1)[0].rstrip("/")


def findings(served: list[tuple[str, str]], recorded: list[tuple[str, str]], pages: set[str]) -> list[str]:
    found: list[str] = []
    for source, destination in sorted(set(served) - set(recorded)):
        found.append(f"DRIFT     {source} -> {destination}  (docs.json only)")
    for source, destination in sorted(set(recorded) - set(served)):
        found.append(f"DRIFT     {source} -> {destination}  (url-map.json only)")

    sources = {source for source, _ in served}
    for source, count in sorted(Counter(source for source, _ in set(served)).items()):
        if count > 1:
            found.append(f"DUPLICATE {source}  ({count} destinations)")
    for source, destination in sorted(set(served)):
        if not is_pattern(source) and source.rstrip("/") in pages:
            found.append(f"SHADOW    {source}")
        if page_path(destination) in sources:
            found.append(f"CHAIN     {source} -> {destination}")
        elif not is_external(destination) and not is_generated(destination, pages) and page_path(destination) not in pages:
            found.append(f"MISSING   {source} -> {destination}")
    return found


def is_external(destination: str) -> bool:
    return destination.startswith(("http://", "https://"))


def is_generated(destination: str, pages: set[str]) -> bool:
    path = page_path(destination)
    return (path == GENERATED_TAB or path.startswith(GENERATED_TAB + "/")) and path not in pages


def pages_on_disk(root: Path) -> set[str]:
    pages: set[str] = set()
    for path in root.rglob("*.mdx"):
        relative = path.relative_to(root)
        if relative.parts[0].startswith(".") or relative.parts[0] == "node_modules":
            continue
        page = "/" + str(relative)[: -len(".mdx")]
        pages.add(page)
        if page.endswith("/index"):
            pages.add(page[: -len("/index")])
    return pages


def main() -> int:
    root = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent.parent
    served = pairs(json.loads((root / "docs.json").read_text())["redirects"])
    url_map = json.loads((root / "url-map.json").read_text())
    recorded = [pair for name in URL_MAP_LISTS for pair in pairs(url_map[name])]
    pages = pages_on_disk(root)

    found = findings(served, recorded, pages)
    for finding in found:
        print(finding)
    generated = sum(1 for _, destination in set(served) if is_generated(destination, pages))
    print(f"{len(set(served))} redirects, {len(found)} findings, {generated} generated destinations not checked")
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main())
