"""Tests for holding the judge's suggested wording until the source check reads it."""

from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import pr_safe
import source_check
import suggested_wording
from pr_floor import FloorResult
from pr_judge import posts_send_back_review, render, send_back_review_body, settle_wording

HEAD = "a" * 40
PAGE = "technical/reward-bank/reward-bank-configuration-guide.mdx"
LIVE = "A program whose microsite shows a Reward Bank embeds it with the panel block."
WORDING = "To show a Reward Bank on a program's landing page, add the panel block."
PULL = {
    "number": 1,
    "headRefOid": HEAD,
    "author": {"login": "extole-ada-lovelace[bot]"},
    "files": [{"filename": PAGE, "status": "modified", "patch": f"@@ -1,1 +1,1 @@\n-Old text.\n+{LIVE}"}],
}
ITEM = f"{PAGE}: \"{LIVE}\" is `partly` against creative. Narrow it, for example \"{WORDING}\""


def verifier_comment(payload):
    body = f"<!-- docs-claim-verifier head={HEAD} -->\n<!-- docs-claim-verifier-claims\n{json.dumps(payload)}\n-->"
    return {"user": {"login": source_check.VERIFIER_AUTHOR}, "body": body}


def check(suggestions=None, failed=False):
    payload = {"head": HEAD, "claims": [], **({"failed": True} if failed else {})}
    if suggestions is not None:
        payload["suggestions"] = suggestions
    return source_check.from_comments([verifier_comment(payload)], HEAD)


def send_back(model_suggestions=None):
    return {"verdict": "send-back", "send_back": [ITEM], "send_back_findings": [ITEM], "send_back_claims": [], "reasons": [], "suggestions": model_suggestions or []}


class CollectTests(unittest.TestCase):
    def test_a_quote_of_the_diff_is_not_a_suggestion(self):
        found = suggested_wording.collect([], [ITEM], suggested_wording.diff_text(PULL))
        self.assertEqual([entry["wording"] for entry in found], [WORDING])
        self.assertEqual(found[0]["page"], PAGE)

    def test_a_listed_suggestion_and_the_same_quote_count_once(self):
        found = suggested_wording.collect([{"page": PAGE, "replaces": LIVE, "wording": WORDING}], [ITEM], suggested_wording.diff_text(PULL))
        self.assertEqual(len(found), 1)
        self.assertEqual(found[0]["replaces"], LIVE)


class SettleTests(unittest.TestCase):
    def test_wording_waits_for_the_source_check_and_the_review_waits_with_it(self):
        verdict = send_back()
        settle_wording(verdict, PULL, check())
        self.assertEqual([entry["wording"] for entry in verdict["wording_pending"]], [WORDING])
        self.assertFalse(posts_send_back_review(verdict, HEAD, ""))

    def test_the_comment_carries_the_wording_for_the_source_check(self):
        verdict = send_back()
        settle_wording(verdict, PULL, check())
        body = render(PULL, verdict, FloorResult(), pr_safe.SafeClass(would_merge=False, reasons=["too long"]))
        payload = body.split("<!-- docs-judge-suggestions\n", 1)[1].rsplit("\n-->", 1)[0]
        self.assertEqual(json.loads(payload), {"head": HEAD, "suggestions": [{"page": PAGE, "replaces": "", "wording": WORDING}]})

    def test_verified_wording_reaches_the_review(self):
        verdict = send_back()
        settle_wording(verdict, PULL, check([{"wording": WORDING, "status": "verified", "repository": "creative"}]))
        review = send_back_review_body(PULL, verdict)
        self.assertTrue(posts_send_back_review(verdict, HEAD, ""))
        self.assertIn(f"\"{WORDING}\"", verdict["send_back"][0])
        self.assertIn(f"use \"{WORDING}\" (verified in creative)", review)

    def test_wording_the_source_check_did_not_verify_is_withheld(self):
        verdict = send_back()
        settle_wording(verdict, PULL, check([{"wording": WORDING, "status": "partly", "repository": "creative"}]))
        review = send_back_review_body(PULL, verdict)
        self.assertTrue(posts_send_back_review(verdict, HEAD, ""))
        self.assertNotIn(WORDING, review)
        self.assertIn(LIVE, review)
        self.assertIn(suggested_wording.WITHHELD, verdict["send_back_findings"][0])
        self.assertIn("Suggested wording withheld: 1.", " ".join(verdict["reasons"]))

    def test_new_wording_after_the_check_read_this_commit_is_withheld_not_sent_again(self):
        verdict = send_back()
        settle_wording(verdict, PULL, check([{"wording": "Another sentence entirely, already read.", "status": "verified", "repository": "creative"}]))
        self.assertEqual(verdict["wording_pending"], [])
        self.assertNotIn(WORDING, send_back_review_body(PULL, verdict))

    def test_a_check_that_failed_withholds_the_wording(self):
        verdict = send_back()
        settle_wording(verdict, PULL, check([], failed=True))
        self.assertEqual(verdict["wording_pending"], [])
        self.assertNotIn(WORDING, send_back_review_body(PULL, verdict))

    def test_no_wording_leaves_the_review_alone(self):
        verdict = {**send_back(), "send_back": ["Body: add the `Replay:` line."], "send_back_findings": ["Body: add the `Replay:` line."]}
        settle_wording(verdict, PULL, check())
        self.assertEqual(verdict["wording_pending"], [])
        self.assertTrue(posts_send_back_review(verdict, HEAD, ""))


class EarlierSentenceTests(unittest.TestCase):
    REMOVED = "Do not listen for input events such as `signed_up` and test them for consent."
    CARRIED = f"Still open from `bbbbbbbbbbbb`: {PAGE}: delete the closing sentence, \"{REMOVED}\" It is written from one conversation."

    def settled(self, item, source_check_result=(), **known):
        verdict = {"verdict": "send-back", "send_back": [item], "send_back_findings": [item], "send_back_claims": [],
                   "reasons": [], "suggestions": [], **known}
        settle_wording(verdict, PULL, check(None if source_check_result is None else list(source_check_result)))
        return verdict

    def test_a_carried_ask_keeps_the_sentence_it_quoted_after_the_author_removed_it(self):
        verdict = self.settled(self.CARRIED, carried_send_back=[self.CARRIED])
        self.assertIn(self.REMOVED, send_back_review_body(PULL, verdict))
        self.assertNotIn(suggested_wording.WITHHELD, verdict["send_back"][0])
        self.assertEqual(verdict["wording_pending"], [])

    def test_a_carried_ask_does_not_wait_for_the_source_check_to_read_its_quotes(self):
        verdict = self.settled(self.CARRIED, source_check_result=None, carried_send_back=[self.CARRIED])
        self.assertEqual(verdict["wording_pending"], [])
        self.assertTrue(posts_send_back_review(verdict, HEAD, ""))

    def test_a_new_ask_that_quotes_a_sentence_an_earlier_ask_recorded_keeps_it(self):
        item = f"{PAGE}: the deletion of \"{self.REMOVED}\" left the paragraph without an ending."
        verdict = self.settled(item, known_sentences=[self.REMOVED])
        self.assertIn(self.REMOVED, verdict["send_back"][0])
        self.assertNotIn("Suggested wording withheld", " ".join(verdict["reasons"]))

    def test_wording_the_judge_proposes_is_still_withheld(self):
        item = f"{PAGE}: replace it with \"{WORDING}\""
        verdict = self.settled(item, known_sentences=[self.REMOVED])
        self.assertIn(suggested_wording.WITHHELD, verdict["send_back"][0])


class AuthoredTextTests(unittest.TestCase):
    REPLAY = "not run yet; the preview is not built. This PR is a draft."
    EARLIER = "A profile moves to the new key the next time Extole reads it."
    HISTORY = (
        f"diff --git a/{PAGE} b/{PAGE}\n--- a/{PAGE}\n+++ b/{PAGE}\n@@ -1,1 +1,1 @@\n-Old text.\n+{EARLIER}\n"
    )

    def settled(self, item, pull):
        verdict = {"verdict": "send-back", "send_back": [item], "send_back_findings": [item], "send_back_claims": [],
                   "reasons": [], "suggestions": []}
        settle_wording(verdict, pull, check([]))
        return verdict

    def test_a_quote_of_the_pull_request_body_is_kept(self):
        item = f"Body, `Replay:` line: it reads \"{self.REPLAY}\" The preview answered for this commit."
        verdict = self.settled(item, {**PULL, "body": f"Question: none.\nReplay: {self.REPLAY}"})
        self.assertIn(self.REPLAY, verdict["send_back"][0])
        self.assertNotIn("Suggested wording withheld", " ".join(verdict["reasons"]))

    def test_a_quote_of_a_sentence_an_earlier_commit_added_is_kept(self):
        item = f"{PAGE}: the sentence \"{self.EARLIER}\" is `partly` against pluribus. Narrow it."
        verdict = self.settled(item, {**PULL, "commit_history_patch": self.HISTORY})
        self.assertIn(self.EARLIER, verdict["send_back"][0])
        self.assertNotIn(suggested_wording.WITHHELD, verdict["send_back"][0])

    def test_a_line_an_earlier_commit_removed_is_not_the_authors_text(self):
        removed_only = f"--- a/{PAGE}\n+++ b/{PAGE}\n@@ -1,1 +0,0 @@\n-{self.EARLIER}\n"
        item = f"{PAGE}: replace it with \"{self.EARLIER}\""
        verdict = self.settled(item, {**PULL, "commit_history_patch": removed_only})
        self.assertIn(suggested_wording.WITHHELD, verdict["send_back"][0])

    def test_wording_the_judge_proposes_is_withheld_beside_a_body_and_history(self):
        item = f"{PAGE}: replace it with \"{WORDING}\""
        verdict = self.settled(item, {**PULL, "body": f"Replay: {self.REPLAY}", "commit_history_patch": self.HISTORY})
        self.assertIn(suggested_wording.WITHHELD, verdict["send_back"][0])


class SourceCheckPayloadTests(unittest.TestCase):
    def test_a_check_with_no_wording_result_has_not_read_wording(self):
        self.assertIsNone(check().suggestions)

    def test_a_result_with_an_unknown_status_is_dropped(self):
        self.assertEqual(check([{"wording": WORDING, "status": "approved", "repository": "creative"}]).suggestions, [])

    def test_wording_cannot_close_the_block_early(self):
        block = suggested_wording.block(HEAD, [{"page": PAGE, "replaces": "", "wording": "Use --> to continue the example."}])
        section = block.split("<!-- docs-judge-suggestions\n", 1)[1]
        self.assertEqual(section.count("--"), 1)


if __name__ == "__main__":
    unittest.main()
