#!/usr/bin/env python3
"""Print the Preview section of a pull request body, and check that each link loads.

Mintlify serves a branch at https://extole-<branch>.mintlify.site once it has built a preview of
it. This lists the pages the branch adds or changes against a base, builds the preview URL of each
one, and prints them as the Markdown list the pull request body carries:

    python3 scripts/preview_links.py
    python3 scripts/preview_links.py --check

`--check` requests each URL and prints its status. It exits 1 when a page does not answer 200, and
the output names that page, so run it after the preview build is ready. It exits 2 when the branch
name cannot make a preview host.

`--branch` and `--base` default to the current branch and `origin/main`.
"""
from __future__ import annotations

import argparse
import re
import subprocess
import sys
import urllib.error
import urllib.request
from pathlib import Path

CONTENT_DIRECTORIES = ("guides", "product", "technical", "news", "runbooks")
LONGEST_DNS_LABEL = 63


class PreviewHostUnavailable(Exception):
    pass


def preview_host(branch: str) -> str:
    label = "extole-" + branch.lower().replace("/", "-")
    if not re.fullmatch(r"[a-z0-9-]+", label):
        raise PreviewHostUnavailable(f"branch {branch!r} has a character a preview host cannot carry")
    if len(label) > LONGEST_DNS_LABEL:
        raise PreviewHostUnavailable(f"branch {branch!r} makes a host label longer than {LONGEST_DNS_LABEL} characters")
    return f"{label}.mintlify.site"


def is_page(path: str) -> bool:
    return path.endswith(".mdx") and path.split("/", 1)[0] in CONTENT_DIRECTORIES


def preview_url(host: str, page: str) -> str:
    return f"https://{host}/{page[: -len('.mdx')]}"


def title_of(page_text: str, fallback: str) -> str:
    frontmatter = re.match(r"---\n(.*?)\n---", page_text, re.DOTALL)
    title = re.search(r"^title:\s*(.+)$", frontmatter.group(1), re.MULTILINE) if frontmatter else None
    return title.group(1).strip().strip("\"'") if title else fallback


def preview_section(host: str, pages: list[tuple[str, str, bool]]) -> str:
    lines = ["## Preview", ""]
    for page, title, is_new in pages:
        lines.append(f"- [{title}]({preview_url(host, page)})" + (" (new)" if is_new else ""))
    return "\n".join(lines)


def changed_pages(root: Path, base: str) -> list[tuple[str, str, bool]]:
    diff = subprocess.run(
        ["git", "-C", str(root), "diff", "--name-status", "--diff-filter=AMR", f"{base}...HEAD"],
        check=True, capture_output=True, text=True,
    ).stdout
    pages = []
    for line in diff.splitlines():
        status, *paths = line.split("\t")
        page = paths[-1]
        if is_page(page):
            pages.append((page, title_of((root / page).read_text(encoding="utf-8"), page), status == "A"))
    return pages


def current_branch(root: Path) -> str:
    return subprocess.run(
        ["git", "-C", str(root), "rev-parse", "--abbrev-ref", "HEAD"], check=True, capture_output=True, text=True,
    ).stdout.strip()


def status_of(url: str) -> int:
    try:
        return urllib.request.urlopen(urllib.request.Request(url, method="GET"), timeout=30).status
    except urllib.error.HTTPError as error:
        return error.code


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--branch")
    parser.add_argument("--base", default="origin/main")
    parser.add_argument("--check", action="store_true")
    arguments = parser.parse_args()

    root = Path(__file__).resolve().parent.parent
    try:
        host = preview_host(arguments.branch or current_branch(root))
    except PreviewHostUnavailable as unavailable:
        print(f"No preview host: {unavailable}.", file=sys.stderr)
        return 2
    pages = changed_pages(root, arguments.base)
    if not pages:
        print(f"No page under {', '.join(CONTENT_DIRECTORIES)} differs from {arguments.base}.", file=sys.stderr)
        return 0
    print(preview_section(host, pages))
    if not arguments.check:
        return 0

    print()
    statuses = [(status_of(preview_url(host, page)), page) for page, _, _ in pages]
    for status, page in statuses:
        print(f"{status} {preview_url(host, page)}")
    return 0 if all(status == 200 for status, _ in statuses) else 1


if __name__ == "__main__":
    sys.exit(main())
