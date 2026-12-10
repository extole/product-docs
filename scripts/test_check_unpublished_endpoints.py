#!/usr/bin/env python3
"""Tests for the check that pages name only endpoints the API reference publishes."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from check_unpublished_endpoints import extole_endpoints, is_published, segments

OPERATIONS = {
    segments("/v2/rewards/{reward_id}"): {"GET"},
    segments("/api/v5/token"): {"POST"},
}


class ExtoleEndpointsTest(unittest.TestCase):
    def test_reads_method_and_path_from_a_code_span(self):
        self.assertEqual(extole_endpoints("Call `GET /v2/settings/core` with a token."),
                         [("GET", "/v2/settings/core")])

    def test_reads_a_path_on_an_extole_host(self):
        self.assertEqual(extole_endpoints("curl https://api.extole.io/v2/settings/core"),
                         [(None, "/v2/settings/core")])
        self.assertEqual(extole_endpoints("https://{brand}.extole.io/api/v4/token"),
                         [(None, "/api/v4/token")])

    def test_skips_a_path_on_another_host(self):
        self.assertEqual(extole_endpoints("POST https://api.hubapi.com/crm/v3/objects/contacts"), [])
        self.assertEqual(extole_endpoints("See https://git-scm.com/book/en/v2/Git-on-the-Server"), [])

    def test_skips_a_bare_version(self):
        self.assertEqual(extole_endpoints("Use the `/v1` prefix."), [])


class IsPublishedTest(unittest.TestCase):
    def test_parameter_names_need_not_match(self):
        self.assertTrue(is_published("GET", "/v2/rewards/{id}", OPERATIONS))
        self.assertTrue(is_published(None, "/v2/rewards/123", OPERATIONS))

    def test_method_must_be_published_for_the_path(self):
        self.assertFalse(is_published("DELETE", "/v2/rewards/{id}", OPERATIONS))

    def test_unknown_path_is_unpublished(self):
        self.assertFalse(is_published("GET", "/v2/settings/core", OPERATIONS))
        self.assertFalse(is_published(None, "/api/v4/token", OPERATIONS))

    def test_trailing_punctuation_is_ignored(self):
        self.assertTrue(is_published("POST", "/api/v5/token.", OPERATIONS))


if __name__ == "__main__":
    unittest.main()
