"""Tests for closing draft pull requests that have had no activity for 14 days."""

from __future__ import annotations

import sys
import unittest
from datetime import datetime, timezone
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))

import close_stale_drafts

NOW = datetime(2026, 12, 15, 12, 0, tzinfo=timezone.utc)


def pull(number, updated_at, draft=True):
    return {
        "number": number,
        "draft": draft,
        "updated_at": updated_at,
        "user": {"login": "docs-author"},
        "head": {"ref": "new-guide"},
    }


class StaleDrafts(unittest.TestCase):
    def numbers(self, pulls):
        return [stale["number"] for stale in close_stale_drafts.stale_drafts(pulls, NOW)]

    def test_a_draft_inactive_for_14_days_is_stale(self):
        self.assertEqual(self.numbers([pull(1, "2026-12-01T12:00:00Z")]), [1])

    def test_a_draft_active_within_14_days_is_kept(self):
        self.assertEqual(self.numbers([pull(1, "2026-12-01T12:00:01Z")]), [])

    def test_a_ready_pull_request_is_kept_however_old(self):
        self.assertEqual(self.numbers([pull(1, "2026-01-01T00:00:00Z", draft=False)]), [])


class CloseWithNote(unittest.TestCase):
    def test_the_note_names_the_author_and_is_posted_before_the_close(self):
        with mock.patch.object(close_stale_drafts, "gh") as gh:
            close_stale_drafts.close_with_note("extole/product-docs", pull(7, "2026-12-01T00:00:00Z"))
        comment, close = [call.args[0] for call in gh.call_args_list]
        self.assertIn("repos/extole/product-docs/issues/7/comments", comment)
        self.assertTrue(comment[-1].startswith("body=@docs-author, this draft pull request"))
        self.assertIn("`new-guide`", comment[-1])
        self.assertEqual(close[-3:], ["repos/extole/product-docs/pulls/7", "-f", "state=closed"])


class OpenPulls(unittest.TestCase):
    def test_every_page_is_read(self):
        full_page = [pull(number, "2026-12-01T00:00:00Z") for number in range(close_stale_drafts.PULLS_PER_PAGE)]
        with mock.patch.object(close_stale_drafts, "gh_json", side_effect=[full_page, [pull(999, "2026-12-01T00:00:00Z")]]):
            pulls = close_stale_drafts.open_pulls("extole/product-docs")
        self.assertEqual(len(pulls), close_stale_drafts.PULLS_PER_PAGE + 1)


if __name__ == "__main__":
    unittest.main()
