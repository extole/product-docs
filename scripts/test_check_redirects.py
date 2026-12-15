#!/usr/bin/env python3
"""Tests for the check that redirects agree between docs.json and url-map.json and lead to a page."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from check_redirects import findings

PAGES = {"/guides/rewards/reward-rules", "/technical/webhooks", "/api-reference/getting-started/api-overview"}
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

    def test_leaves_a_generated_api_destination_unchecked(self):
        generated = ("/reference/getreward", "/api-reference/rewards/get-reward")
        tab = ("/reference", "/api-reference")
        self.assertEqual(findings([generated, tab], [generated, tab], PAGES), [])

    def test_leaves_an_external_destination_unchecked(self):
        external = ("/status", "https://status.extole.com")
        self.assertEqual(findings([external], [external], PAGES), [])

    def test_a_pattern_source_is_not_a_shadow(self):
        pattern = ("/api-reference/expert/:slug*", "/api-reference/getting-started/api-overview")
        self.assertEqual(findings([pattern], [pattern], PAGES), [])

    def test_reports_a_source_with_two_destinations(self):
        other = (MOVED[0], "/technical/webhooks")
        self.assertEqual(findings([MOVED, other], [MOVED, other], PAGES), [f"DUPLICATE {MOVED[0]}  (2 destinations)"])


if __name__ == "__main__":
    unittest.main()
