#!/usr/bin/env python3
"""Check that the Extole API paths the pages call are the versions the API reference publishes.

Every `/vN/` path a page names on an Extole host, or with no host, is compared with the
operations in `api-reference/*.json`, which are the published, approved API. It reports:

  SUPERSEDED   a path the API reference does not publish at that version, and does publish at
               another, such as `/v5/events` when only `/v6/events` is published
  UNPUBLISHED  a path the API reference does not publish at any version
  DEPRECATED   a path whose operation the API reference marks deprecated
  MIXED        a page that names one endpoint at two versions, so its samples and its prose
               disagree about which version they show

A path on a program's own host, such as `acme.extole.io/v6/zones`, is also compared with the
`/api` form the consumer API reference publishes, `/api/v6/zones`.

A path on another company's host, such as `https://api.segment.io/v1/track`, is not checked, and
nor is a path with no host whose first resource the API reference does not publish under any
version, such as Stripe's `POST /v1/coupons`.

Exit status: 0 when there are no findings, 1 when there are, 2 when the check could not run.

Usage:
  python3 scripts/check_api_versions.py            # this checkout
  python3 scripts/check_api_versions.py <root>     # another checkout, such as one at `main`
"""
from __future__ import annotations

import json
import re
import sys
import traceback
from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path

FINDINGS, DID_NOT_RUN = 1, 2
HTTP_METHODS = ("get", "post", "put", "patch", "delete")
VERSIONED_PATH = re.compile(
    r"(?:\b(?P<method>GET|POST|PUT|PATCH|DELETE)\s+)?"
    r"(?:(?:https?://)?(?P<host>[\w\-{}$<>]+(?:\.[\w\-{}$<>]+)+)|(?<![\w.\-/:]))"
    r"(?P<path>(?:/api)?/v\d+/[^\s`'\"<>()\[\]|,;?#*\\]*)"
)
TRAILING_PUNCTUATION = ".:"
VERSION_SEGMENT = re.compile(r"/v(\d+)(?=/)")
PARAMETER_SEGMENT = re.compile(r"^(\{\{?[^/]*\}?\}|<[^/]*>|:\w+|\d+|\$\{?\w+\}?)$")


@dataclass(frozen=True)
class Operation:
    template: str
    pattern: re.Pattern[str]
    deprecated_methods: frozenset[str]
    methods: frozenset[str]


@dataclass(frozen=True)
class Mention:
    page: str
    method: str | None
    path: str
    host: str | None


def load_operations(root: Path) -> list[Operation]:
    specs = sorted((root / "api-reference").glob("*.json"))
    if not specs:
        raise FileNotFoundError(f"no OpenAPI bundles under {root / 'api-reference'}")
    operations = []
    for spec in specs:
        for template, item in json.loads(spec.read_text())["paths"].items():
            methods = {method for method in HTTP_METHODS if method in item}
            deprecated = {method for method in methods if item[method].get("deprecated")}
            operations.append(Operation(template, template_pattern(template), frozenset(deprecated),
                                        frozenset(methods)))
    return operations


def template_pattern(template: str) -> re.Pattern[str]:
    segments = (r"[^/]+" if re.fullmatch(r"\{[^/]+\}", segment) else re.escape(segment)
                for segment in template.split("/"))
    return re.compile("/".join(segments))


def is_extole_host(host: str | None) -> bool:
    return host is None or "extole" in host.lower() or bool(re.search(r"[{}<>$]", host))


def mentions_in(page: str, text: str) -> list[Mention]:
    mentions = []
    for match in VERSIONED_PATH.finditer(text):
        if not is_extole_host(match.group("host")):
            continue
        path = match.group("path").rstrip(TRAILING_PUNCTUATION).rstrip("/")
        method = match.group("method")
        mentions.append(Mention(page, method.lower() if method else None, path, match.group("host")))
    return mentions


SERVER_HOSTS = {"api.extole.io", "my.extole.com"}


def is_brand_host(host: str | None) -> bool:
    """A program's own host, such as `acme.extole.io`, rather than api.extole.io or my.extole.com."""
    return host is not None and host.lower() not in SERVER_HOSTS


def candidate_paths(path: str, host: str | None = None) -> list[str]:
    """The forms of a path the API reference may publish it under.

    A path on my.extole.com carries `/api` before the version that api.extole.io does not. The
    consumer bundle publishes a brand host's API endpoints with `/api` before the version, such as
    `/api/v6/zones`, and pages often write them without it, such as `acme.extole.io/v6/zones`.
    """
    if path.startswith("/api/"):
        return [path, path.removeprefix("/api")]
    return [path, "/api" + path] if is_brand_host(host) else [path]


def matching_operation(path: str, host: str | None, operations: list[Operation]) -> Operation | None:
    for candidate in candidate_paths(path, host):
        exact = [operation for operation in operations if operation.template == candidate]
        matched = exact or [operation for operation in operations if operation.pattern.fullmatch(candidate)]
        if matched:
            return min(matched, key=lambda operation: operation.template.count("{"))
    return None


def endpoint_key(path: str) -> str:
    unversioned = VERSION_SEGMENT.sub("", path.removeprefix("/api"), count=1)
    return "/".join("{}" if PARAMETER_SEGMENT.match(segment) else segment for segment in unversioned.split("/"))


def resource_root(path: str) -> str:
    return endpoint_key(path).split("/")[1]


def version_of(path: str) -> int:
    return int(VERSION_SEGMENT.search(path).group(1))


def published_elsewhere(path: str, host: str | None, operations: list[Operation]) -> list[str]:
    version = version_of(path)
    templates = set()
    for operation in operations:
        if not VERSION_SEGMENT.search(operation.template) or version_of(operation.template) == version:
            continue
        retargeted = VERSION_SEGMENT.sub(f"/v{version_of(operation.template)}", path, count=1)
        if any(operation.pattern.fullmatch(candidate) for candidate in candidate_paths(retargeted, host)):
            templates.add(operation.template)
    return sorted(templates, key=lambda template: (-version_of(template), template))


def findings_for(mentions: list[Mention], operations: list[Operation]) -> set[str]:
    findings = set()
    versions_by_page_endpoint: dict[tuple[str, str], set[int]] = defaultdict(set)
    for mention in mentions:
        operation = matching_operation(mention.path, mention.host, operations)
        key = endpoint_key(operation.template if operation else mention.path)
        versions_by_page_endpoint[(mention.page, key)].add(version_of(mention.path))
        if operation is None:
            elsewhere = published_elsewhere(mention.path, mention.host, operations)
            if elsewhere:
                findings.add(f"SUPERSEDED   {mention.page}  {mention.path}  (published: {', '.join(elsewhere)})")
            else:
                findings.add(f"UNPUBLISHED  {mention.page}  {mention.path}")
        elif is_deprecated(mention, operation):
            findings.add(f"DEPRECATED   {mention.page}  {mention.path}  ({operation.template})")
    for (page, key), versions in versions_by_page_endpoint.items():
        if len(versions) > 1:
            findings.add(f"MIXED        {page}  {key}  (versions: {', '.join(f'v{v}' for v in sorted(versions))})")
    return findings


def is_deprecated(mention: Mention, operation: Operation) -> bool:
    if mention.method:
        return mention.method in operation.deprecated_methods
    return bool(operation.methods) and operation.deprecated_methods == operation.methods


def pages(root: Path) -> list[Path]:
    return sorted(path for path in root.rglob("*.mdx")
                  if not any(part.startswith(".") or part == "node_modules"
                             for part in path.relative_to(root).parts))


def api_version_findings(root: Path) -> set[str]:
    operations = load_operations(root)
    published_roots = {resource_root(operation.template) for operation in operations
                       if VERSION_SEGMENT.search(operation.template)}
    mentions = [mention for path in pages(root)
                for mention in mentions_in(str(path.relative_to(root)), path.read_text())
                if mention.host is not None or resource_root(mention.path) in published_roots]
    return findings_for(mentions, operations)


def main() -> int:
    root = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent.parent
    findings = sorted(api_version_findings(root))
    for finding in findings:
        print(finding)
    pages_affected = {finding.split()[1] for finding in findings}
    print(f"api-versions: {len(findings)} findings on {len(pages_affected)} pages")
    return FINDINGS if findings else 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception:
        traceback.print_exc()
        sys.exit(DID_NOT_RUN)
