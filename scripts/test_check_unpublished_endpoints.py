#!/usr/bin/env python3
"""Tests for the check that pages name only endpoints the API reference publishes."""

from __future__ import annotations

import io
import os
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import check_unpublished_endpoints

BUNDLE = '{"paths": {"/api/v5/token": {"post": {}}}}'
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
        self.assertEqual(extole_endpoints("Call `GET /v2/settings/core` with a token."), [("GET", "/v2/settings/core")])

    def test_reads_a_path_on_an_extole_host(self):
        self.assertEqual(extole_endpoints("curl https://api.extole.io/v2/settings/core"), [(None, "/v2/settings/core")])
        self.assertEqual(extole_endpoints("https://api.extole.io:443/v2/me"), [(None, "/v2/me")])

    def test_reads_a_path_on_a_placeholder_host(self):
        self.assertEqual(extole_endpoints('curl "$EXTOLE_API_HOST/v1/component-subscriptions"'),
                         [(None, "/v1/component-subscriptions")])
        self.assertEqual(extole_endpoints("`{{base_url}}/v2/me`"), [(None, "/v2/me")])
        self.assertEqual(extole_endpoints("POST <your program domain>/api/v6/events"), [("POST", "/api/v6/events")])

    def test_reads_the_consumer_api_on_a_client_domain(self):
        self.assertEqual(extole_endpoints("https://refer.yourcompany.com/api/v6/events"), [(None, "/api/v6/events")])

    def test_reads_a_path_after_a_tag_or_a_table_bar(self):
        self.assertEqual(extole_endpoints("<code>/v2/me</code> | /v2/emails |"), [(None, "/v2/me"), (None, "/v2/emails")])

    def test_keeps_the_method_before_a_quoted_url(self):
        self.assertEqual(extole_endpoints('curl -X DELETE "https://api.extole.io/v2/rewards/123"'),
                         [("DELETE", "/v2/rewards/123")])

    def test_skips_a_path_on_another_host(self):
        self.assertEqual(extole_endpoints("POST https://api.hubapi.com/crm/v3/objects/contacts"), [])
        self.assertEqual(extole_endpoints("See https://git-scm.com/book/en/v2/Git-on-the-Server"), [])
        self.assertEqual(extole_endpoints("GET https://api.stripe.com/v1/coupons"), [])

    def test_skips_a_placeholder_host_that_is_not_extoles(self):
        self.assertEqual(extole_endpoints("$SHOPIFY_STORE_URL/v1/orders"), [])
        self.assertEqual(extole_endpoints("{{hubspot_base}}/v3/objects"), [])

    def test_skips_a_bare_version(self):
        self.assertEqual(extole_endpoints("Use the `/v1` prefix."), [])

    def test_reports_a_repeated_endpoint_once_per_line(self):
        self.assertEqual(extole_endpoints("[https://api.extole.io/v5/events](https://api.extole.io/v5/events)"),
                         [(None, "/v5/events")])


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
        self.assertEqual(unpublished(text, OPERATIONS), [(3, ("GET", "/v2/settings/core"))])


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


def git(repository, *arguments):
    return subprocess.run(["git", "-C", repository, "-c", "user.name=test", "-c", "user.email=test@example.com",
                           *arguments], capture_output=True, text=True, check=True).stdout.strip()


class MainTest(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.root = Path(self.directory.name).resolve()
        (self.root / "api-reference").mkdir()
        (self.root / "api-reference" / "bundle.json").write_text(BUNDLE)
        (self.root / "technical").mkdir()
        (self.root / "runbooks").mkdir()
        (self.root / "runbooks" / "internal.mdx").write_text("`GET /v2/fixups`\n")
        self.page = self.root / "technical" / "page.mdx"
        self.page.write_text("`GET /v2/me`\n")
        git(str(self.root), "init", "-q", "-b", "main")
        git(str(self.root), "add", "-A")
        git(str(self.root), "commit", "-q", "-m", "base")
        self.original = check_unpublished_endpoints.ROOT
        check_unpublished_endpoints.ROOT = self.root

    def tearDown(self):
        check_unpublished_endpoints.ROOT = self.original
        self.directory.cleanup()

    def run_main(self, *arguments):
        output = io.StringIO()
        with redirect_stdout(output), redirect_stderr(io.StringIO()):
            status = check_unpublished_endpoints.main(list(arguments))
        return status, output.getvalue()

    def test_no_arguments_reads_the_customer_tabs_from_any_directory(self):
        with tempfile.TemporaryDirectory() as elsewhere:
            original_directory = os.getcwd()
            os.chdir(elsewhere)
            try:
                status, output = self.run_main()
            finally:
                os.chdir(original_directory)
        self.assertEqual(status, 1)
        self.assertIn("technical/page.mdx:1  GET /v2/me", output)
        self.assertNotIn("runbooks", output)

    def test_base_reports_only_endpoints_the_change_added(self):
        self.page.write_text("`GET /v2/me`\n`GET /v2/settings/core`\n")
        status, output = self.run_main("--base", "main", str(self.page))
        self.assertEqual(status, 1)
        self.assertNotIn("/v2/me", output)
        self.assertIn("page.mdx:2  GET /v2/settings/core", output)

    def test_base_reports_every_endpoint_on_a_new_page(self):
        new_page = self.root / "technical" / "new.mdx"
        new_page.write_text("`GET /v2/me`\n")
        status, output = self.run_main("--base", "main", str(new_page))
        self.assertEqual(status, 1)
        self.assertIn("new.mdx:1  GET /v2/me", output)

    def test_unchanged_page_passes_against_its_base(self):
        self.assertEqual(self.run_main("--base", "main", str(self.page))[0], 0)

    def test_a_base_that_is_not_a_commit_exits_two(self):
        self.assertEqual(self.run_main("--base", "no-such-ref", str(self.page))[0], 2)


if __name__ == "__main__":
    unittest.main()
