"""Tests for reading the reason A/B result that the pull request's author posts."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import pr_safe
import reason_ab
from pr_floor import FloorResult
from pr_judge import apply_verdict_steps, render

GARRY = "extole-garry[bot]"
GARRY_AS_AUTHOR = "app/extole-garry"
HEAD_COMMITTED_AT = "2026-12-01T23:15:28Z"

IMPROVED = """<!-- garry-reason-ab -->
reason-ab: improved

Blind A/B of extole/product-docs#612 against the rater's reason, replaying `cnv-00000000-0000-0000-0000-000000000000` through turn 1 on agent `extole_assistant_cli`, 3 runs per arm, read-only (`ask` mode, toolsets with every writing tool removed). Hypothesis source: pull request body.

Criteria met across runs: A 6/15, B 15/15. Pairs agreed in both orders: B 3, A 0, tie 0, of 3.

- Arms: the test merge and its base
- Arm A (without the change): `e8955b585c`
- Arm B (with the change): `edc3a938f8`

| Run | Replay | Passed | C1 | C2 | C3 | C4 |
|---|---|---|---|---|---|---|
| A1 | `cnv-00000000-0000-0000-0000-000000000001` | no | fail | fail | fail | pass |"""

PARTIAL_GAIN_MISMATCHED_EXTENDED = """Automated agent (acting for @someone):

<!-- garry-reason-ab -->
reason-ab: partial-gain
reason-mismatch: the hypothesis block says the rater's reason does not match the transcript, so the criteria test the defect the transcript shows, and a reviewer decides whether that is the fix.

Blind A/B of extole/product-docs#7 against the rater's reason, 5 runs per arm.

Criteria met across runs: A 4/20, B 15/20. Pairs agreed in both orders: B 2, A 0, tie 1, of 5.

Extended from 3 to 5 runs per arm: after 3, A passed at most 1, B passed 2, and no agreed pair went to A."""

OLDER_REASON_MISMATCH = """<!-- garry-reason-ab -->
reason-ab: reason-mismatch

Blind A/B of extole/product-docs#8 against the rater's reason, 3 runs per arm.

Criteria met across runs: A 3/9, B 3/9. Pairs agreed in both orders: B 0, A 0, tie 2, of 3."""

COULD_NOT_RUN = """<!-- garry-reason-ab -->
reason-ab: could-not-run

Blind A/B of extole/product-docs#9 against the rater's reason, 3 runs per arm.

Could not run: fewer than 3 answered runs in arm B"""


def comment(body, updated_at="2026-12-01T17:54:10Z", login=GARRY):
    return {"user": {"login": login}, "body": body, "created_at": "2026-12-01T06:26:17Z", "updated_at": updated_at}


def read(*comments, author=GARRY_AS_AUTHOR, head_committed_at="2026-12-01T06:00:00Z"):
    return reason_ab.from_comments(list(comments), author, head_committed_at)


class FromCommentsTests(unittest.TestCase):
    def test_reads_outcome_tallies_pairs_poster_and_time(self):
        result = read(comment(IMPROVED))
        self.assertEqual(
            (result.outcome, result.reason_mismatch, result.criteria, result.agreed_pairs, result.extended),
            ("improved", False, {"A": (6, 15), "B": (15, 15)}, {"B": 3, "A": 0, "tie": 0, "of": 3}, False),
        )
        self.assertEqual((result.posted_by, result.updated_at), (GARRY, "2026-12-01T17:54:10Z"))

    def test_reads_a_mismatch_line_and_an_extension_beside_the_outcome(self):
        result = read(comment(PARTIAL_GAIN_MISMATCHED_EXTENDED))
        self.assertEqual((result.outcome, result.reason_mismatch, result.extended), ("partial-gain", True, True))
        self.assertEqual(result.agreed_pairs, {"B": 2, "A": 0, "tie": 1, "of": 5})

    def test_the_older_reason_mismatch_outcome_sets_the_mismatch_flag(self):
        result = read(comment(OLDER_REASON_MISMATCH))
        self.assertEqual((result.outcome, result.reason_mismatch), ("reason-mismatch", True))

    def test_a_result_that_could_not_run_has_no_tallies(self):
        result = read(comment(COULD_NOT_RUN))
        self.assertEqual((result.outcome, result.criteria, result.agreed_pairs), ("could-not-run", None, None))

    def test_the_newest_edit_wins_and_an_unmarked_comment_is_ignored(self):
        rerun = comment(IMPROVED, updated_at="2026-12-01T17:54:10Z")
        first = comment(COULD_NOT_RUN, updated_at="2026-12-01T06:26:17Z")
        unmarked = comment("reason-ab: no-gain", updated_at="2026-12-02T00:00:00Z")
        self.assertEqual(read(first, rerun, unmarked).outcome, "improved")
        self.assertIsNone(read(unmarked))

    def test_a_github_app_author_is_the_same_account_as_its_bot_commenter(self):
        self.assertTrue(read(comment(IMPROVED)).posted_by_author)
        self.assertFalse(read(comment(IMPROVED, login="someone")).posted_by_author)


class FactLineTests(unittest.TestCase):
    def test_a_current_result_from_the_author(self):
        self.assertEqual(
            reason_ab.render_context(read(comment(IMPROVED))),
            "REASON A/B (F17, informs only, never decides the verdict): improved; criteria A 6/15, B 15/15; "
            "agreed pairs B 3, A 0, tie 0 of 3; posted by extole-garry[bot] (the pull request's author) "
            "2026-12-01T17:54Z, after the head commit",
        )

    def test_a_result_posted_before_the_head_commit_is_stale(self):
        stale = read(comment(IMPROVED), head_committed_at=HEAD_COMMITTED_AT)
        self.assertTrue(reason_ab.render_context(stale).endswith(
            "STALE: posted before the head commit (2026-12-01T23:15Z), so it graded other code"))

    def test_none_posted(self):
        self.assertEqual(reason_ab.render_context(None), "REASON A/B (F17, informs only, never decides the verdict): none posted")


class CommentTests(unittest.TestCase):
    def rendered(self, result):
        verdict = apply_verdict_steps({"verdict": "merge-floor", "claims": [], "reasons": []}, FloorResult())
        pull = {"number": 1, "reason_ab": result}
        return render(pull, verdict, FloorResult(), pr_safe.SafeClass(would_merge=False, reasons=["too long"]))

    def test_the_judge_comment_carries_the_result(self):
        body = self.rendered(read(comment(OLDER_REASON_MISMATCH, login="someone")))
        self.assertIn(
            "**Reason A/B** (F17, informs only): reason-mismatch; reason-mismatch: the criteria test the transcript's "
            "defect, not the rater's stated reason; criteria A 3/9, B 3/9; agreed pairs B 0, A 0, tie 2 of 3; "
            "posted by someone (not the pull request's author)", body)

    def test_the_judge_comment_leaves_the_line_out_when_none_was_posted(self):
        self.assertNotIn("Reason A/B", self.rendered(None))


if __name__ == "__main__":
    unittest.main()
