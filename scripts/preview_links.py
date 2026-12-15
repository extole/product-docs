#!/usr/bin/env python3
"""Print the Preview section of a pull request body, and check that each link loads.

Mintlify serves a branch at https://extole-<branch>.mintlify.site once it has built a preview of
it. This lists the pages the branch adds or changes against a base, builds the preview URL of each
one, and prints them as the Markdown list the pull request body carries:

    python3 scripts/preview_links.py
    python3 scripts/preview_links.py --check

`--check` requests each URL and prints its status. It exits 1 when a page does not answer 200, and
the output names that page, so run it after the preview build is ready. It exits 2 when the branch
name cannot make a preview host, or when a request gets no answer.

`--branch` and `--base` default to the current branch and `origin/main`. The pages and their titles
are read from the branch, not from the working tree.
"""
from __future__ import annotations

import argparse
import re
import subprocess
import sys
import urllib.error
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from pr_floor import preview_host  # noqa: E402

CONTENT_DIRECTORIES = ("guides", "product", "technical", "news", "runbooks")
HOME_PAGE = "index.mdx"
LONGEST_DNS_LABEL = 63
DETACHED = "HEAD"


class PreviewHostUnavailable(Exception):
    pass


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *arguments, **keywords):
        return None


def host_of(branch: str) -> str:
    if branch == DETACHED:
        raise PreviewHostUnavailable("no branch is checked out, so pass --branch")
    host = preview_host(branch)
    if host is None:
        raise PreviewHostUnavailable(f"branch {branch!r} has a character a preview host cannot carry")
    label = host.split(".", 1)[0]
    if len(label) > LONGEST_DNS_LABEL:
        raise PreviewHostUnavailable(f"branch {branch!r} makes a host label longer than {LONGEST_DNS_LABEL} characters")
    return host


def is_page(path: str) -> bool:
    return path == HOME_PAGE or (path.endswith(".mdx") and path.split("/", 1)[0] in CONTENT_DIRECTORIES)


def preview_url(host: str, page: str) -> str:
    path = "" if page == HOME_PAGE else page[: -len(".mdx")]
    return f"https://{host}/{path}"


def title_of(page_text: str, fallback: str) -> str:
    frontmatter = re.match(r"---\n(.*?)\n---", page_text, re.DOTALL)
    title = re.search(r"^title:\s*(.+)$", frontmatter.group(1), re.MULTILINE) if frontmatter else None
    return title.group(1).strip().strip("\"'") if title else fallback


def added_and_changed(name_status: str) -> list[tuple[str, bool]]:
    pages = []
    for line in name_status.splitlines():
        status, *paths = line.split("\t")
        if paths and is_page(paths[-1]):
            pages.append((paths[-1], status == "A"))
    return pages


def link_text(title: str) -> str:
    return title.replace("[", "\\[").replace("]", "\\]")


def preview_section(host: str, pages: list[tuple[str, str, bool]]) -> str:
    lines = ["## Preview", ""]
    for page, title, is_new in pages:
        lines.append(f"- [{link_text(title)}]({preview_url(host, page)})" + (" (new)" if is_new else ""))
    return "\n".join(lines)


def git(root: Path, *arguments: str) -> str:
    return subprocess.run(["git", "-C", str(root), *arguments], check=True, capture_output=True, text=True).stdout


def changed_pages(root: Path, base: str, branch: str) -> list[tuple[str, str, bool]]:
    name_status = git(root, "-c", "core.quotePath=false", "diff", "--name-status", "--diff-filter=AMR", f"{base}...{branch}")
    return [
        (page, title_of(git(root, "show", f"{branch}:{page}"), page), is_new)
        for page, is_new in added_and_changed(name_status)
    ]


def status_of(url: str) -> int:
    try:
        return urllib.request.build_opener(NoRedirect).open(url, timeout=30).status
    except urllib.error.HTTPError as error:
        return error.code


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--branch")
    parser.add_argument("--base", default="origin/main")
    parser.add_argument("--check", action="store_true")
    arguments = parser.parse_args()

    root = Path(__file__).resolve().parent.parent
    branch = arguments.branch or git(root, "rev-parse", "--abbrev-ref", "HEAD").strip()
    try:
        host = host_of(branch)
    except PreviewHostUnavailable as unavailable:
        print(f"No preview host: {unavailable}.", file=sys.stderr)
        return 2
    pages = changed_pages(root, arguments.base, branch)
    if not pages:
        print(f"No page on {branch} differs from {arguments.base}.", file=sys.stderr)
        return 0
    print(preview_section(host, pages))
    if not arguments.check:
        return 0

    print()
    all_loaded = True
    for page, _, _ in pages:
        url = preview_url(host, page)
        try:
            status = status_of(url)
        except urllib.error.URLError as no_answer:
            print(f"No answer from {url}: {no_answer.reason}.", file=sys.stderr)
            return 2
        print(f"{status} {url}")
        all_loaded = all_loaded and status == 200
    return 0 if all_loaded else 1


if __name__ == "__main__":
    sys.exit(main())
