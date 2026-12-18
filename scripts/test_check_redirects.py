#!/usr/bin/env python3
"""Tests for the check that redirects agree between docs.json and url-map.json and lead to a page."""

from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from check_redirects import findings, operation_pages, file_pages

PAGES = {
    "/guides/rewards/reward-rules", "/technical/webhooks", "/api-reference/getting-started/api-overview",
    "/api-reference/rewards/get-reward", "/api-reference",
}
MOVED = ("/guides/old/reward-rules", "/guides/rewards/reward-rules")


class FindingsTest(unittest.TestCase):
    def test_a_redirect_in_both_files_to_a_page_is_clean(self):
        self.assertEqual(findings([MOVED], [MOVED], PAGES), [])

    def test_reports_a_redirect_only_docs_json_has(self):
        self.assertEqual(findings([MOVED], [], PAGES), [f"DRIFT     {MOVED[0]} -> {MOVED[1]}  (docs.json only)"])

    def test_reports_a_redirect_only_url_map_has(self):
        self.assertEqual(findings([], [MOVED], PAGES), [f"DRIFT     {MOVED[0]} -> {MOVED[1]}  (url-map.json only)"])

    def test_reports_a_destination_that_is_another_source(self):
        first = ("/docs/reward-rules", "/guides/old/reward-rules")
        self.assertEqual(findings([first, MOVED], [first, MOVED], PAGES), [f"CHAIN     {first[0]} -> {first[1]}"])

    def test_reports_a_source_that_is_a_page(self):
        shadow = ("/technical/webhooks", "/guides/rewards/reward-rules")
        self.assertEqual(findings([shadow], [shadow], PAGES), ["SHADOW    /technical/webhooks"])

    def test_reports_a_destination_with_no_page(self):
        lost = ("/guides/old/a", "/guides/new/a")
        self.assertEqual(findings([lost], [lost], PAGES), ["MISSING   /guides/old/a -> /guides/new/a"])

    def test_reads_a_destination_with_an_anchor_as_its_page(self):
        anchored = ("/guides/old/a", "/guides/rewards/reward-rules#limits")
        self.assertEqual(findings([anchored], [anchored], PAGES), [])

    def test_an_operation_page_and_the_tab_root_are_pages(self):
        generated = ("/reference/getreward", "/api-reference/rewards/get-reward")
        tab = ("/reference", "/api-reference")
        self.assertEqual(findings([generated, tab], [generated, tab], PAGES), [])

    def test_reports_an_api_destination_that_no_bundle_has(self):
        removed = ("/reference/getblock", "/api-reference/blocks/get-a-block")
        typo = ("/old", "/api-reference/getting-started/api-overveiw")
        self.assertEqual(findings([removed, typo], [removed, typo], PAGES), [
            "MISSING   /old -> /api-reference/getting-started/api-overveiw",
            "MISSING   /reference/getblock -> /api-reference/blocks/get-a-block",
        ])

    def test_reports_a_destination_that_a_pattern_source_covers(self):
        pattern = ("/api-reference/expert/:slug*", "/api-reference/getting-started/api-overview")
        into = ("/old", "/api-reference/expert/rewards/get-reward")
        self.assertEqual(findings([pattern, into], [pattern, into], PAGES), [f"CHAIN     {into[0]} -> {into[1]}"])

    def test_reports_a_pattern_source_that_covers_a_page(self):
        pattern = ("/guides/rewards/:slug*", "/technical/webhooks")
        self.assertEqual(findings([pattern], [pattern], PAGES), ["SHADOW    /guides/rewards/:slug*"])

    def test_does_not_read_a_pattern_destination(self):
        pattern = ("/docs/:slug*", "/guides/:slug*")
        self.assertEqual(findings([pattern], [pattern], PAGES), [])

    def test_reports_a_source_that_is_not_a_site_path(self):
        for source in ("guides/old/a", "/guides/old/a.mdx", "/guides/old/a/"):
            with self.subTest(source=source):
                redirect = (source, "/technical/webhooks")
                self.assertEqual(findings([redirect], [redirect], PAGES), [f"SOURCE    {source}"])

    def test_leaves_an_external_destination_unchecked(self):
        external = ("/status", "https://status.extole.com")
        self.assertEqual(findings([external], [external], PAGES), [])

    def test_a_pattern_source_is_not_a_shadow(self):
        pattern = ("/api-reference/expert/:slug*", "/api-reference/getting-started/api-overview")
        self.assertEqual(findings([pattern], [pattern], PAGES), [])

    def test_reports_a_source_with_two_destinations(self):
        other = (MOVED[0], "/technical/webhooks")
        self.assertEqual(findings([MOVED, other], [MOVED, other], PAGES), [f"DUPLICATE {MOVED[0]}  (2 destinations)"])


class PagesTest(unittest.TestCase):
    def test_reads_pages_from_files_and_bundles(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "guides" / "rewards").mkdir(parents=True)
            (root / "guides" / "rewards" / "index.mdx").write_text("")
            (root / "guides" / "rewards" / "old.draft.mdx").write_text("")
            (root / "api-reference").mkdir()
            (root / "api-reference" / "management.json").write_text(json.dumps({"paths": {"/v2/rewards/{id}": {
                "get": {"tags": ["Rewards"], "summary": "Get a person's reward"},
                "parameters": [],
            }}}))
            self.assertEqual(file_pages(root), {"/guides/rewards/index", "/guides/rewards"})
            self.assertEqual(operation_pages(root), {
                "/api-reference",
                "/api-reference/rewards/get-a-persons-reward",
                "/api-reference/management/rewards/get-a-persons-reward",
            })


if __name__ == "__main__":
    unittest.main()
