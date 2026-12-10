#!/usr/bin/env python3
"""Tests for the check that pages name only endpoints the API reference publishes."""

from __future__ import annotations

import io
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import check_unpublished_endpoints
from check_unpublished_endpoints import (CheckDidNotRun, Operations, extole_endpoints, pages, segments,
                                         unpublished)

OPERATIONS = Operations({
    segments("/v2/rewards/{reward_id}"): {"GET"},
    segments("/v6/webhooks/{webhook_id}"): {"GET"},
    segments("/v6/webhooks/events"): {"GET"},
    segments("/api/v5/token"): {"POST"},
})


class ExtoleEndpointsTest(unittest.TestCase):
    def test_reads_method_and_path_from_a_code_span(self):
        self.assertEqual(extole_endpoints("Call `GET /v2/settings/core` with a token."), ["GET /v2/settings/core"])

    def test_reads_a_path_on_an_extole_host(self):
        self.assertEqual(extole_endpoints("curl https://api.extole.io/v2/settings/core"), ["/v2/settings/core"])
        self.assertEqual(extole_endpoints("https://api.extole.io:443/v2/me"), ["/v2/me"])

    def test_reads_a_path_on_a_placeholder_host(self):
        self.assertEqual(extole_endpoints('curl "$EXTOLE_API_HOST/v1/component-subscriptions"'),
                         ["/v1/component-subscriptions"])
        self.assertEqual(extole_endpoints("`{{base_url}}/v2/me`"), ["/v2/me"])
        self.assertEqual(extole_endpoints("POST <your program domain>/api/v6/events"), ["POST /api/v6/events"])

    def test_reads_the_consumer_api_on_a_client_domain(self):
        self.assertEqual(extole_endpoints("https://refer.yourcompany.com/api/v6/events"), ["/api/v6/events"])

    def test_reads_a_path_after_a_tag_or_a_table_bar(self):
        self.assertEqual(extole_endpoints("<code>/v2/me</code> | /v2/emails |"), ["/v2/me", "/v2/emails"])

    def test_keeps_the_method_before_a_quoted_url(self):
        self.assertEqual(extole_endpoints('curl -X DELETE "https://api.extole.io/v2/rewards/123"'),
                         ["DELETE /v2/rewards/123"])

    def test_skips_a_path_on_another_host(self):
        self.assertEqual(extole_endpoints("POST https://api.hubapi.com/crm/v3/objects/contacts"), [])
        self.assertEqual(extole_endpoints("See https://git-scm.com/book/en/v2/Git-on-the-Server"), [])
        self.assertEqual(extole_endpoints("GET https://api.stripe.com/v1/coupons"), [])

    def test_skips_a_bare_version(self):
        self.assertEqual(extole_endpoints("Use the `/v1` prefix."), [])

    def test_reports_a_repeated_endpoint_once_per_line(self):
        self.assertEqual(extole_endpoints("[https://api.extole.io/v5/events](https://api.extole.io/v5/events)"),
                         ["/v5/events"])


class PublishesTest(unittest.TestCase):
    def test_parameter_names_need_not_match(self):
        self.assertTrue(OPERATIONS.publishes("GET", "/v2/rewards/{id}"))
        self.assertTrue(OPERATIONS.publishes(None, "/v2/rewards/123"))

    def test_method_must_be_published_for_the_path(self):
        self.assertFalse(OPERATIONS.publishes("DELETE", "/v2/rewards/{id}"))

    def test_a_literal_does_not_match_a_parameter_where_a_sibling_is_literal(self):
        self.assertTrue(OPERATIONS.publishes(None, "/v6/webhooks/events"))
        self.assertFalse(OPERATIONS.publishes(None, "/v6/webhooks/events/send"))
        self.assertTrue(OPERATIONS.publishes(None, "/v6/webhooks/123"))
        self.assertFalse(OPERATIONS.publishes("POST", "/v6/webhooks/events"))

    def test_unknown_path_is_unpublished(self):
        self.assertFalse(OPERATIONS.publishes("GET", "/v2/settings/core"))
        self.assertFalse(OPERATIONS.publishes(None, "/api/v4/token"))

    def test_trailing_punctuation_is_ignored(self):
        self.assertTrue(OPERATIONS.publishes("POST", "/api/v5/token."))


class UnpublishedTest(unittest.TestCase):
    def test_reports_line_numbers(self):
        text = "Intro.\n\nCall `GET /v2/settings/core`, then `POST /api/v5/token`.\n"
        self.assertEqual(unpublished(text, OPERATIONS), [(3, "GET /v2/settings/core")])


class PagesTest(unittest.TestCase):
    def test_a_directory_is_walked(self):
        found = pages([str(check_unpublished_endpoints.ROOT / "technical")])
        self.assertTrue(found)
        self.assertTrue(all(page.suffix == ".mdx" for page in found))

    def test_a_file_that_is_not_a_page_does_not_run(self):
        with self.assertRaises(CheckDidNotRun):
            pages([str(check_unpublished_endpoints.ROOT / "docs.json")])

    def test_a_page_outside_the_checkout_does_not_run(self):
        with tempfile.NamedTemporaryFile(suffix=".mdx") as page, self.assertRaises(CheckDidNotRun):
            pages([page.name])

    def test_no_operations_exits_two(self):
        with tempfile.TemporaryDirectory() as root:
            original = check_unpublished_endpoints.ROOT
            check_unpublished_endpoints.ROOT = Path(root)
            try:
                with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
                    self.assertEqual(check_unpublished_endpoints.main([]), 2)
            finally:
                check_unpublished_endpoints.ROOT = original


if __name__ == "__main__":
    unittest.main()
