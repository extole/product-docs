"""Tests for the judge's handling of a reply that is not JSON."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parent))

from pr_judge import verdict_status, unparsed_reply


def response(stop_reason, output_tokens):
    usage = SimpleNamespace(input_tokens=1200, output_tokens=output_tokens,
                            cache_read_input_tokens=900, cache_creation_input_tokens=None)
    return SimpleNamespace(stop_reason=stop_reason, usage=usage)


class UnparsedReplyTest(unittest.TestCase):

    def test_names_the_stop_reason_and_the_output_tokens(self):
        verdict = unparsed_reply(response("max_tokens", 6000), '{"verdict":"merge-floor","claims":[{"sentence":"cut')

        self.assertEqual(verdict["verdict"], "needs-human")
        self.assertTrue(verdict["failed_closed"])
        self.assertEqual(verdict["reasons"][0],
                         "The reply stopped with stop_reason `max_tokens` after 6000 output tokens, 51 characters.")
        self.assertEqual(verdict["reasons"][1], '{"verdict":"merge-floor","claims":[{"sentence":"cut')

    def test_counts_the_tokens_the_failed_reply_spent(self):
        verdict = unparsed_reply(response("end_turn", 40), "not json")

        self.assertEqual(verdict["usage"], {
            "input_tokens": 1200,
            "output_tokens": 40,
            "cache_read_input_tokens": 900,
            "cache_creation_input_tokens": 0,
        })

    def test_says_when_the_reply_is_empty(self):
        verdict = unparsed_reply(response("refusal", 0), "")

        self.assertEqual(verdict["reasons"][1], "(empty response)")


class VerdictStatusTests(unittest.TestCase):
    def test_send_back_is_a_failure(self):
        self.assertEqual(verdict_status({"verdict": "send-back"})[0], "failure")

    def test_every_holding_verdict_is_a_failure(self):
        for label in ("consolidate", "close", "route-elsewhere"):
            self.assertEqual(verdict_status({"verdict": label})[0], "failure", label)

    def test_merge_floor_and_needs_human_are_success(self):
        self.assertEqual(verdict_status({"verdict": "merge-floor"})[0], "success")
        self.assertEqual(verdict_status({"verdict": "needs-human"})[0], "success")

    def test_waiting_for_the_source_check_stays_pending_whatever_the_verdict(self):
        state, description = verdict_status({"verdict": "send-back", "source_check_pending": True})
        self.assertEqual(state, "pending")
        self.assertIn("source check", description)

    def test_a_judge_that_could_not_run_is_an_error(self):
        self.assertEqual(verdict_status({"verdict": "needs-human", "failed_closed": True})[0], "error")

    def test_every_description_fits_a_commit_status(self):
        for verdict in ({"verdict": label} for label in
                        ("merge-floor", "send-back", "needs-human", "consolidate", "close", "route-elsewhere")):
            self.assertLessEqual(len(verdict_status(verdict)[1]), 140)


if __name__ == "__main__":
    unittest.main()
