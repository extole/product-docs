#!/usr/bin/env python3
"""Tests for the check of API paths in pages against the published API reference."""

from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from check_api_versions import api_version_findings

SPEC = {
    "paths": {
        "/v6/events": {"post": {}},
        "/v6/events/{event_name}": {"post": {}},
        "/v5/persons": {"get": {}},
        "/v5/persons/{person_id}/steps": {"get": {}},
        "/v4/tokens/{token}": {"get": {}, "delete": {"deprecated": True}},
        "/v1/components/{component_id}/duplicate": {"post": {"deprecated": True}},
    }
}
CONSUMER_SPEC = {"paths": {"/api/v6/zones": {"post": {}}}}


def findings_for_page(text: str) -> set[str]:
    with tempfile.TemporaryDirectory() as directory:
        root = Path(directory)
        (root / "api-reference").mkdir()
        (root / "api-reference" / "server.json").write_text(json.dumps(SPEC))
        (root / "api-reference" / "consumer.json").write_text(json.dumps(CONSUMER_SPEC))
        (root / "technical").mkdir()
        (root / "technical" / "page.mdx").write_text(text)
        return api_version_findings(root)


class ApiVersionTests(unittest.TestCase):
    def test_a_published_path_has_no_finding(self):
        self.assertEqual(findings_for_page("```bash\ncurl -X POST https://api.extole.io/v6/events/purchase\n```\n"),
                         set())

    def test_an_older_version_of_a_published_path_names_the_published_one(self):
        self.assertEqual(findings_for_page("Send it to `https://api.extole.io/v5/events`."),
                         {"SUPERSEDED   technical/page.mdx  /v5/events  (published: /v6/events)"})

    def test_a_host_with_no_scheme_is_still_checked(self):
        self.assertEqual(findings_for_page("posting to the api.extole.io/v5/events endpoint"),
                         {"SUPERSEDED   technical/page.mdx  /v5/events  (published: /v6/events)"})

    def test_an_approve_path_maps_to_the_published_named_event(self):
        self.assertEqual(
            findings_for_page("GET https://api.extole.io/v3/events/approve?event_status=approve"),
            {"SUPERSEDED   technical/page.mdx  /v3/events/approve  (published: /v6/events/{event_name})"})

    def test_a_brand_host_path_is_compared_with_the_consumer_api_prefix(self):
        self.assertEqual(findings_for_page("```text\nhttps://acme.extole.io/v6/zones\n```\n"), set())

    def test_an_api_extole_io_path_is_not_given_the_consumer_api_prefix(self):
        self.assertEqual(findings_for_page("POST https://api.extole.io/v6/zones"),
                         {"UNPUBLISHED  technical/page.mdx  /v6/zones"})

    def test_my_extole_api_prefix_is_compared_without_it(self):
        self.assertEqual(findings_for_page("GET https://my.extole.com/api/v2/persons?email=a%40b.com"),
                         {"SUPERSEDED   technical/page.mdx  /api/v2/persons  (published: /v5/persons)"})

    def test_a_consumer_path_keeps_its_api_prefix(self):
        self.assertEqual(findings_for_page("POST https://yourcompany.extole.io/api/v6/zones"), set())

    def test_a_path_published_at_no_version(self):
        self.assertEqual(findings_for_page("`GET https://api.extole.io/v2/me/clients`"),
                         {"UNPUBLISHED  technical/page.mdx  /v2/me/clients"})

    def test_a_deprecated_method_is_reported_only_for_that_method(self):
        self.assertEqual(findings_for_page("`DELETE /v4/tokens/{token}` and `GET /v4/tokens/{token}`"),
                         {"DEPRECATED   technical/page.mdx  /v4/tokens/{token}  (/v4/tokens/{token})"})

    def test_a_path_with_no_method_is_deprecated_when_every_method_is(self):
        self.assertEqual(
            findings_for_page("curl https://api.extole.io/v1/components/${SOURCE_COMPONENT_ID}/duplicate"),
            {"DEPRECATED   technical/page.mdx  /v1/components/${SOURCE_COMPONENT_ID}/duplicate  "
             "(/v1/components/{component_id}/duplicate)"})

    def test_a_page_naming_one_endpoint_at_two_versions_is_mixed(self):
        findings = findings_for_page("Use `GET /v5/persons/{person_id}/steps`, not `GET /v2/persons/{person_id}/steps`.")
        self.assertIn("MIXED        technical/page.mdx  /persons/{}/steps  (versions: v2, v5)", findings)

    def test_another_companys_host_is_not_checked(self):
        self.assertEqual(findings_for_page("POST https://api.segment.io/v1/track and git-scm.com/book/en/v2/Git"),
                         set())

    def test_a_hostless_path_outside_the_extole_api_is_not_checked(self):
        self.assertEqual(findings_for_page("Extole lists coupons with `GET /v1/coupons`."), set())


if __name__ == "__main__":
    unittest.main()
