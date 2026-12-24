"""Tests for reading the reason A/B result that the pull request's author posts."""

from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))

import pr_judge
import pr_safe
import reason_ab
from pr_floor import FloorResult
from pr_judge import apply_verdict_steps, posts_send_back_review, render, send_back_review_body, send_back_rounds_since_a_person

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


HEAD_SHA = "9e22f55cf89f4f493abc571af52a0f22b14874ce"
HYPOTHESIS = """## Hypothesis

```json
{"conversation": "cnv-00000000-0000-0000-0000-000000000000", "criteria": []}
```
"""
NO_GAIN = OLDER_REASON_MISMATCH.replace("reason-ab: reason-mismatch", "reason-ab: no-gain")
NOT_REPRODUCED = OLDER_REASON_MISMATCH.replace("reason-ab: reason-mismatch", "reason-ab: not-reproduced")
IMPROVED_MISMATCHED = IMPROVED.replace("reason-ab: improved", "reason-ab: improved\nreason-mismatch: the hypothesis block says so.")


def decide(*comments, body=HYPOTHESIS, author=GARRY_AS_AUTHOR, head_committed_at="2026-12-01T06:00:00Z", labels=()):
    return reason_ab.decide(body, read(*comments, author=author, head_committed_at=head_committed_at), list(labels))


def floor_with(decision, **fields):
    return FloorResult(reason_ab_decision=decision.kind, reason_ab_reason=decision.reason, **fields)


def steps(decision, model_verdict="merge-floor", **fields):
    proposed = {"verdict": model_verdict, "claims": [], "reasons": [], "send_back": []}
    return apply_verdict_steps(proposed, floor_with(decision, **fields))


class HypothesisTests(unittest.TestCase):
    def test_a_heading_with_a_fenced_json_block_after_it(self):
        self.assertTrue(reason_ab.has_hypothesis("Question: x\n\n" + HYPOTHESIS))
        self.assertFalse(reason_ab.has_hypothesis("## Hypothesis\n\nThe answer improves."))
        self.assertFalse(reason_ab.has_hypothesis("```json\n{}\n```\n### Hypothesis notes"))


class DecisionTests(unittest.TestCase):
    def test_no_hypothesis_is_untouched_whatever_is_posted(self):
        decision = decide(comment(NO_GAIN), body="Question: none")
        self.assertEqual((decision.kind, decision.reason), ("not-required", "no hypothesis, not required"))
        self.assertEqual(steps(decision)["verdict"], "merge-floor")

    def test_a_current_improved_from_the_agent_author_lets_merge_floor_stand(self):
        decision = decide(comment(IMPROVED))
        self.assertEqual(decision.kind, "satisfied")
        self.assertEqual(steps(decision)["verdict"], "merge-floor")

    def test_the_workflow_account_posts_a_counting_result_on_any_pull_request(self):
        self.assertEqual(decide(comment(IMPROVED, login="extole-github-ci[bot]"), author="someone").kind, "satisfied")

    def test_each_counting_result_short_of_a_clean_improved_holds_for_a_person(self):
        cases = {
            "no-gain": (NO_GAIN, "the change did not move the rated answer"),
            "not-reproduced": (NOT_REPRODUCED, "whether something else already fixed it"),
            "partial-gain": (PARTIAL_GAIN_MISMATCHED_EXTENDED, "whether the remaining failure matters"),
            "improved-with-mismatch": (IMPROVED_MISMATCHED, "whether the transcript's defect is the one the rater meant"),
            "older-reason-mismatch": (OLDER_REASON_MISMATCH, "whether the transcript's defect is the one the rater meant"),
        }
        for name, (body, question) in cases.items():
            with self.subTest(name):
                decision = decide(comment(body))
                verdict = steps(decision)
                self.assertEqual((decision.kind, verdict["verdict"]), ("hold", "needs-human"))
                self.assertIn(question, verdict["human_question"])
                self.assertTrue(verdict["reasons"][0].startswith("F17: the reason A/B counts and says "))

    def test_the_hold_names_the_outcome_and_the_tallies(self):
        self.assertTrue(decide(comment(NO_GAIN)).reason.startswith(
            "F17: the reason A/B counts and says no-gain, criteria A 3/9, B 3/9, agreed pairs B 0, A 0, tie 2 of 3: "))

    def test_no_counting_result_sends_back_the_instruction_to_run_it(self):
        cases = {
            "none-posted": ((), "2026-12-01T06:00:00Z", "No reason A/B result is posted"),
            "stale": ((comment(IMPROVED),), HEAD_COMMITTED_AT, "posted before the head commit"),
            "a-person": ((comment(IMPROVED, login="someone"),), "2026-12-01T06:00:00Z", "posted by someone, whose result informs but does not count"),
            "the-judges-own-account": ((comment(IMPROVED, login="github-actions[bot]"),), "2026-12-01T06:00:00Z", "posted by github-actions[bot], whose result informs but does not count"),
            "another-agent": ((comment(IMPROVED, login="extole-ada-lovelace[bot]"),), "2026-12-01T06:00:00Z", "posted by extole-ada-lovelace[bot], whose"),
            "could-not-run": ((comment(COULD_NOT_RUN),), "2026-12-01T06:00:00Z", "could not run on the head commit"),
        }
        for name, (comments, head_committed_at, why) in cases.items():
            with self.subTest(name):
                decision = decide(*comments, head_committed_at=head_committed_at)
                verdict = steps(decision)
                self.assertEqual((decision.kind, verdict["verdict"]), ("run", "send-back"))
                self.assertIn(why, verdict["send_back"][0])
                self.assertIn("Finish every text edit first, then run the reason A/B on the newest commit, after your edits, and post the result",
                              verdict["send_back"][0])

    def test_after_the_agents_send_back_rounds_a_missing_result_waits_for_a_person(self):
        self.assertEqual(steps(decide(), send_back_rounds=1)["verdict"], "send-back")
        verdict = steps(decide(), send_back_rounds=2)
        self.assertEqual(verdict["verdict"], "needs-human")
        self.assertIn("has had 2 send-back rounds since a person last commented", verdict["human_question"])
        self.assertTrue(any(reason.startswith("To send back after a person decides: F17:") for reason in verdict["reasons"]))


NAMES_A_CONVERSATION = "Question: x\n\nFrom the thumbs-down on cnv-7b456300-d0c8-4522-9458-0bd719148fde."
IMPROVED_AFTER_NO_GAIN = IMPROVED.replace(
    "reason-ab: improved", "reason-ab: improved\nreason-ab earlier on this head and hypothesis: no-gain (2026-12-01T10:00Z)")
IMPROVED_AFTER_IMPROVED = IMPROVED.replace(
    "reason-ab: improved", "reason-ab: improved\nreason-ab earlier on this head and hypothesis: improved (2026-12-01T10:00Z)")


class ConversationWithoutHypothesisTests(unittest.TestCase):
    def test_a_body_naming_a_conversation_with_no_hypothesis_is_held_for_a_person(self):
        decision = decide(body=NAMES_A_CONVERSATION)
        verdict = steps(decision)
        self.assertEqual((decision.kind, verdict["verdict"]), ("hold", "needs-human"))
        self.assertIn("names a rated `cnv-` conversation and the body carries no `## Hypothesis` block", verdict["human_question"])

    def test_a_conversation_named_by_the_pull_requests_own_agent_author_is_held_too(self):
        adoption = comment("Opened working ENG-1.\n\nRated conversation: `cnv-7b456300-d0c8`.", login=GARRY)
        named = reason_ab.conversation_named_by_its_agent([adoption], GARRY_AS_AUTHOR)
        self.assertEqual(named, "cnv-7b456300-d0c8")
        decision = reason_ab.decide("Question: x", None, [], named)
        self.assertEqual((decision.kind, steps(decision)["verdict"]), ("hold", "needs-human"))
        self.assertIn("the agent that works this pull request names the rated conversation `cnv-7b456300-d0c8`", decision.reason)
        unproven = reason_ab.decide("Question: x", None, ["conversation-unproven"], named)
        self.assertEqual(unproven.kind, "unproven")

    def test_a_person_naming_a_conversation_in_a_comment_does_not_hold_the_change(self):
        person = comment("Is this the fix for cnv-7b456300-d0c8?", login="ekthayer")
        self.assertIsNone(reason_ab.conversation_named_by_its_agent([person], GARRY_AS_AUTHOR))
        self.assertIsNone(reason_ab.conversation_named_by_its_agent(
            [comment("Rated conversation: `cnv-7b456300-d0c8`.", login="ekthayer")], "ekthayer"))
        self.assertEqual(reason_ab.decide("Question: x", None, [], None).kind, "not-required")

    def test_garrys_adoption_line_counts_on_a_pull_request_another_account_opened(self):
        adoption = comment("Opened working ENG-1.\n\nRated conversation: `cnv-7b456300-d0c8`.", login=GARRY)
        answer = comment("That is the same gap as cnv-7b456300-d0c8.", login=GARRY)
        self.assertEqual(reason_ab.conversation_named_by_its_agent([adoption], "someone"), "cnv-7b456300-d0c8")
        self.assertIsNone(reason_ab.conversation_named_by_its_agent([answer], "someone"))

    def test_the_judge_reads_the_conversation_from_the_comments_it_already_fetches(self):
        adoption = comment("Opened working ENG-1.\n\nRated conversation: `cnv-7b456300-d0c8`.", login=GARRY)
        view = {"number": 1, "body": "Question: x", "author": {"login": GARRY_AS_AUTHOR}, "headRefOid": "a" * 40}

        def gh_json(arguments):
            if arguments[:2] == ["pr", "view"]:
                return dict(view)
            return [adoption] if "/issues/1/comments" in arguments[-1] else []

        with mock.patch.object(pr_judge, "gh_json", side_effect=gh_json), \
             mock.patch.object(pr_judge, "head_commit_time", return_value="2026-12-01T06:00:00Z"):
            pull = pr_judge.pull_request("extole/product-docs", 1)
        self.assertEqual(pull["agent_conversation"], "cnv-7b456300-d0c8")

    def test_the_floor_holds_a_change_whose_agent_named_a_conversation_and_labelled_it_itself(self):
        import pr_floor
        pull = {"number": 1, "body": "Question: x", "files": [], "labels": [{"name": "conversation-unproven"}],
                "labels_a_person_added": [], "reason_ab": None, "send_back_rounds": 0,
                "headRepository": {"nameWithOwner": "extole/product-docs"}, "agent_conversation": "cnv-7b456300-d0c8"}
        with mock.patch.object(pr_floor, "validate_check", return_value=("success", [])), \
             mock.patch.object(pr_floor, "navigation_delta", return_value=[]), \
             mock.patch.object(pr_floor, "published_on", return_value=set()), \
             mock.patch.object(pr_floor, "scan_closing_keywords", return_value=[]), \
             mock.patch.object(pr_floor, "gh_json", return_value={"createdAt": ""}), \
             mock.patch.object(pr_floor, "changed_files_identical_on_main", return_value=False), \
             mock.patch.object(pr_floor, "paths_changed_on_main_since_branch", return_value=(0, [])), \
             mock.patch.object(pr_floor, "pages_with_same_title", return_value=[]), \
             mock.patch.object(pr_floor, "subjects_on_other_pages", return_value=({}, [])), \
             mock.patch.object(pr_floor, "lines_naming_on", return_value={}):
            floor = pr_floor.compute_floor(pull, repo="extole/product-docs", root=Path("."), base_sha="b" * 40,
                                           head_sha="a" * 40, diff_truncated=False, skip_preview=True)
        self.assertEqual(floor.reason_ab_decision, "hold")

    def test_the_conversation_unproven_label_keeps_the_normal_floor_and_says_the_replay_did_not_prove_it(self):
        decision = decide(body=NAMES_A_CONVERSATION, labels=["conversation-unproven"])
        self.assertEqual((decision.kind, steps(decision)["verdict"]), ("unproven", "merge-floor"))
        line = reason_ab.comment_line(decision.kind, decision.reason, None)
        self.assertIn("the replay did not prove this change fixes the rated conversation", line)


IMPROVED_WITH_COMPANION = IMPROVED.replace(
    "- Arm B (with the change): `edc3a938f8`",
    "- Arm B (with the change): `edc3a938f8`\n- Both arms read catalog `extole/catalog#1334` at `6873660d94`")


def ran(returncode=0, stdout=""):
    return SimpleNamespace(returncode=returncode, stdout=stdout)


class CompanionTests(unittest.TestCase):
    def decided(self, merged):
        result = read(comment(IMPROVED_WITH_COMPANION))
        result.companion.merged = merged
        return reason_ab.decide(HYPOTHESIS, result, [])

    def test_the_companion_both_arms_read_is_read_from_the_report(self):
        companion = read(comment(IMPROVED_WITH_COMPANION)).companion
        self.assertEqual((companion.repository, companion.reference, companion.commit),
                         ("catalog", "extole/catalog#1334", "6873660d94"))
        self.assertEqual((companion.full_repository(), companion.pull_request_number()), ("extole/catalog", 1334))
        self.assertIsNone(read(comment(IMPROVED)).companion)

    def test_an_improved_result_that_read_a_merged_companion_counts(self):
        self.assertEqual(self.decided(True).kind, "satisfied")

    def test_an_improved_result_that_read_an_unmerged_companion_is_held(self):
        decision = self.decided(False)
        self.assertEqual((decision.kind, steps(decision)["verdict"]), ("hold", "needs-human"))
        self.assertIn("read catalog `extole/catalog#1334` at `6873660d94`, which has not merged there", decision.reason)

    def test_a_companion_the_judge_cannot_read_is_one_question_for_a_person(self):
        decision = self.decided(None)
        self.assertEqual(decision.kind, "hold")
        self.assertIn("this judge cannot tell whether that text is what merged there. A person checks it", decision.reason)

    def test_whether_a_companion_pull_request_merged_is_read_with_the_judges_token(self):
        companion = reason_ab.Companion("catalog", "extole/catalog#1334", "6873660d94")
        def pull(merged_at, head="a" * 40, merge_commit="c" * 40):
            return ran(stdout=json.dumps({"merged_at": merged_at, "head": {"sha": head}, "merge_commit_sha": merge_commit}))

        parents = ran(stdout="b" * 40 + "\n" + "a" * 40 + "\n")
        merged_at = "2026-12-20T10:00:00Z"
        for case, answers, merged in (
            ("merged at the replayed head", [pull(merged_at), parents], True),
            ("merged after more commits", [pull(merged_at, head="d" * 40), parents, ran(stdout="diverged\n")], None),
            ("replayed from the default branch after it merged",
             [pull(merged_at, head="d" * 40), parents, ran(stdout="ahead\n")], True),
            ("replayed after it merged", [pull(merged_at, merge_commit="6873660d94" + "0" * 30)], True),
            ("open", [pull(None)], False),
            ("unreadable pull request", [ran(1)], None),
            ("unreadable replayed commit", [pull(merged_at), ran(1)], None),
        ):
            with self.subTest(case), mock.patch.object(pr_judge, "run", side_effect=answers) as call:
                self.assertIs(pr_judge.companion_merged(companion), merged)
                self.assertIn("repos/extole/catalog/pulls/1334", call.call_args_list[0].args[0])

    def test_whether_a_companion_commit_merged_is_read_from_the_default_branch(self):
        companion = reason_ab.Companion("catalog", "my-branch", "6873660d94")
        for compared, merged in (("behind", True), ("identical", True), ("diverged", None)):
            with mock.patch.object(pr_judge, "run", side_effect=[ran(stdout="master\n"), ran(stdout=compared + "\n")]):
                self.assertIs(pr_judge.companion_merged(companion), merged)
        with mock.patch.object(pr_judge, "run", return_value=ran(1)):
            self.assertIsNone(pr_judge.companion_merged(companion))

    def test_the_judge_records_whether_the_companion_merged(self):
        view = {"number": 1, "body": HYPOTHESIS, "author": {"login": GARRY_AS_AUTHOR}, "headRefOid": "a" * 40}

        def gh_json(arguments):
            if arguments[:2] == ["pr", "view"]:
                return dict(view)
            return [comment(IMPROVED_WITH_COMPANION)] if "/issues/1/comments" in arguments[-1] else []

        with mock.patch.object(pr_judge, "gh_json", side_effect=gh_json), \
             mock.patch.object(pr_judge, "head_commit_time", return_value="2026-12-01T06:00:00Z"), \
             mock.patch.object(pr_judge, "companion_merged", return_value=False):
            pull = pr_judge.pull_request("extole/product-docs", 1)
        self.assertIs(pull["reason_ab"].companion.merged, False)
        self.assertIn("which has not merged there", reason_ab.decide(HYPOTHESIS, pull["reason_ab"], []).reason)


class ResultThatDoesNotProveTheChangeTests(unittest.TestCase):
    def test_an_improved_result_the_report_flags_as_unmeasured_is_held(self):
        for flag in ("change-not-reached", "criteria-never-met", "answer-not-visible", "tools-failed"):
            with self.subTest(flag):
                decision = decide(comment(IMPROVED.replace("reason-ab: improved", f"reason-ab: improved\n{flag}: why.")))
                self.assertEqual((decision.kind, steps(decision)["verdict"]), ("hold", "needs-human"))
                self.assertIn(f"the report flags `{flag}`", decision.reason)

    def test_a_result_that_graded_a_file_hypothesis_does_not_count(self):
        decision = decide(comment(IMPROVED.replace(
            "Hypothesis source: pull request body.", "Hypothesis source: file after-the-fix.json.")))
        self.assertEqual(decision.kind, "run")
        self.assertIn("graded the hypothesis in the file after-the-fix.json, not the registered one", decision.reason)


class AsksForTheAbTests(unittest.TestCase):
    def test_every_reason_no_result_counts_is_only_the_ab(self):
        for name, posted in (
            ("none", []), ("could not run", [comment(COULD_NOT_RUN)]), ("a person posted it", [comment(IMPROVED, login="someone")]),
            ("a file", [comment(IMPROVED.replace("source: pull request body.", "source: file after.json."))]),
        ):
            with self.subTest(name):
                self.assertTrue(reason_ab.only_asks_for_the_ab(decide(*posted).reason))

    def test_an_ask_to_replay_the_head_is_only_the_ab_and_a_body_edit_is_not(self):
        self.assertTrue(reason_ab.only_asks_for_the_ab("Rerun the A/B so a replay tests the new head commit, and post it."))
        self.assertTrue(reason_ab.only_asks_for_the_ab("Rerun the A/B on the head commit and post it as proof."))
        for ask in ("State in the Proof section how many A/B rounds ran.",
                    "Update the body's Replay line for the head commit once the A/B has been re-run.",
                    "Update the `Replay:` line after the A/B.",
                    "Add the number of A/B rounds to the proof section of the pull request description.",
                    "Update the replay line after the A/B."):
            with self.subTest(ask):
                self.assertFalse(reason_ab.only_asks_for_the_ab(ask))


class PersonsLabelTests(unittest.TestCase):
    def added(self, *actor_types, present=True):
        pull = {"number": 7, "labels": [{"name": "conversation-unproven"}] if present else []}
        events = [{"event": "labeled", "label": {"name": "conversation-unproven"}, "actor": {"type": kind}} for kind in actor_types]
        with mock.patch.object(pr_judge, "gh_json", return_value=events):
            return pr_judge.labels_a_person_added("extole/product-docs", pull)

    def test_the_unproven_label_counts_only_when_a_person_added_it_last(self):
        self.assertEqual(self.added("User"), ["conversation-unproven"])
        self.assertEqual(self.added("Bot", "User"), ["conversation-unproven"])
        self.assertEqual(self.added("User", "Bot"), [])
        self.assertEqual(self.added("Bot"), [])
        self.assertEqual(self.added("User", present=False), [])


class EarlierResultsTests(unittest.TestCase):
    def test_improved_after_a_run_that_could_not_run_counts(self):
        repaired = IMPROVED_AFTER_NO_GAIN.replace("hypothesis: no-gain", "hypothesis: could-not-run")
        self.assertEqual(decide(comment(repaired)).kind, "satisfied")

    def test_the_comment_carries_the_earlier_outcomes_on_this_head_and_hypothesis(self):
        self.assertEqual(read(comment(IMPROVED_AFTER_NO_GAIN)).earlier, (("no-gain", "2026-12-01T10:00Z"),))
        self.assertEqual(read(comment(IMPROVED)).earlier, ())

    def test_improved_after_another_outcome_on_the_same_head_is_held_naming_both(self):
        decision = decide(comment(IMPROVED_AFTER_NO_GAIN))
        verdict = steps(decision)
        self.assertEqual((decision.kind, verdict["verdict"]), ("hold", "needs-human"))
        self.assertIn("it is `improved` now, but this head and hypothesis also gave no-gain (2026-12-01T10:00Z)",
                      verdict["human_question"])

    def test_improved_every_time_keeps_merge_floor(self):
        self.assertEqual(decide(comment(IMPROVED_AFTER_IMPROVED)).kind, "satisfied")


class PrecedenceTests(unittest.TestCase):
    def test_a_counting_improved_never_raises_a_verdict(self):
        for model_verdict in ("needs-human", "send-back", "close", "route-elsewhere"):
            with self.subTest(model_verdict):
                proposed = {"verdict": model_verdict, "claims": [], "reasons": [], "send_back": ["J3: edit the sentence."],
                            "human_question": "R2?", "reserved": "R2" if model_verdict == "needs-human" else ""}
                self.assertEqual(apply_verdict_steps(proposed, floor_with(decide(comment(IMPROVED))))["verdict"], model_verdict)

    def test_a_forced_close_or_consolidate_stays_ahead_of_a_hold(self):
        hold = decide(comment(NO_GAIN))
        self.assertEqual(steps(hold, already_on_main=True)["verdict"], "close")
        self.assertEqual(steps(hold, contention_same_section={"guides/a.mdx": [5]})["verdict"], "consolidate")
        self.assertEqual(steps(hold, "close")["verdict"], "close")
        self.assertEqual(steps(hold, "route-elsewhere")["verdict"], "route-elsewhere")

    def test_a_hold_outranks_send_back_and_keeps_the_fixable_items_in_the_reasons(self):
        verdict = steps(decide(comment(NO_GAIN)), "send-back", validate_failed=True, validate_conclusion="failure")
        self.assertEqual(verdict["verdict"], "needs-human")
        self.assertTrue(any(reason.startswith("To send back after a person decides: F1:") for reason in verdict["reasons"]))

    def test_the_run_instruction_joins_the_other_send_back_items(self):
        verdict = steps(decide(), "send-back", validate_failed=True, validate_conclusion="failure")
        self.assertEqual(verdict["verdict"], "send-back")
        self.assertEqual([item[:4] for item in verdict["send_back"]], ["F1: ", "F17:"])


def review(body, submitted_at, kind="Bot"):
    return {"user": {"login": "x", "type": kind}, "body": body, "submitted_at": submitted_at}


class SendBackRoundsTests(unittest.TestCase):
    def test_counts_the_judges_send_back_reviews_since_a_person_last_spoke(self):
        reviews = [
            review("<!-- pr-review:docs-judge head=a -->", "2026-12-01T01:00:00Z"),
            review("Looks fine to me", "2026-12-01T02:00:00Z", kind="User"),
            review("<!-- pr-review:docs-judge head=b -->", "2026-12-01T03:00:00Z"),
            review("<!-- pr-review:docs-judge head=c -->", "2026-12-01T04:00:00Z"),
            review("an agent's own review", "2026-12-01T05:00:00Z"),
        ]
        self.assertEqual(send_back_rounds_since_a_person(reviews, [], "d"), 2)
        person_comment = {"user": {"type": "User"}, "created_at": "2026-12-01T03:30:00Z"}
        self.assertEqual(send_back_rounds_since_a_person(reviews, [person_comment], "d"), 1)

    def test_the_review_of_the_commit_being_judged_is_not_a_round_the_author_has_had(self):
        reviews = [
            review("<!-- pr-review:docs-judge head=b -->", "2026-12-01T03:00:00Z"),
            review("<!-- pr-review:docs-judge head=c -->", "2026-12-01T04:00:00Z"),
        ]
        self.assertEqual(send_back_rounds_since_a_person(reviews, [], "c"), 1)


MODEL_AB_ASK = ("Run the reason A/B on the head commit `24af4ed6f66c` and post the result. The posted `partial-gain` result was "
                "posted at 2026-12-22T15:36Z, before the head commit at 16:21Z, so it graded other code and does not count (F17). "
                "`merge-floor` needs a counting `improved`.")
MODEL_AB_AND_BODY_ASK = ("Body, `Replay:` line: it still records that the replay ran on `9df2a3fb` and that F12 and F13 were not "
                         "run by hand. Update it for the head commit once the A/B has been re-run.")


class OneAbAskTests(unittest.TestCase):
    def test_a_model_ask_that_only_repeats_f17_is_dropped_and_the_floor_line_stays(self):
        proposed = {"verdict": "send-back", "claims": [], "reasons": [], "send_back": [MODEL_AB_ASK, MODEL_AB_AND_BODY_ASK]}
        verdict = apply_verdict_steps(proposed, floor_with(decide()))
        self.assertEqual([item[:5] for item in verdict["send_back"]], ["F17: ", "Body,"])

    def test_the_floor_f17_line_has_no_label_and_no_record(self):
        verdict = apply_verdict_steps({"verdict": "send-back", "claims": [], "reasons": [], "send_back": [MODEL_AB_AND_BODY_ASK]},
                                      floor_with(decide()))
        body = send_back_review_body({"number": 1, "headRefOid": HEAD_SHA, "files": []}, verdict)
        self.assertIn("\n- F17: ", body)
        self.assertIn("\n- E1: Body,", body)
        self.assertIn('"asks": [{"label": "E1"', body)
        self.assertNotIn('"label": "E2"', body)

    def test_an_ask_that_quotes_page_text_or_names_a_page_is_not_only_the_ab(self):
        self.assertFalse(reason_ab.only_asks_for_the_ab('Rerun the A/B after you narrow "Extole gives each event to one campaign."'))
        self.assertFalse(reason_ab.only_asks_for_the_ab("guides/a.mdx: run the A/B once the table is fixed."))
        self.assertFalse(reason_ab.only_asks_for_the_ab("Rewrite the second step so it names the button."))


def judge_review(head, items, submitted_at):
    return review(send_back_review_body({"number": 1, "headRefOid": head, "files": []}, {"send_back": items}), submitted_at)


class RepeatedAbRoundTests(unittest.TestCase):
    def setUp(self):
        self.F17 = decide().reason

    def test_a_review_that_only_asks_again_for_the_ab_is_not_a_round(self):
        reviews = [
            judge_review("a" * 40, ["Fix the link in the second step.", self.F17], "2026-12-01T01:00:00Z"),
            judge_review("b" * 40, [self.F17], "2026-12-01T02:00:00Z"),
        ]
        self.assertEqual(send_back_rounds_since_a_person(reviews, [], "c" * 40), 1)

    def test_a_first_ask_for_the_ab_is_a_round(self):
        reviews = [
            judge_review("a" * 40, ["Fix the link in the second step."], "2026-12-01T01:00:00Z"),
            judge_review("b" * 40, [self.F17], "2026-12-01T02:00:00Z"),
        ]
        self.assertEqual(send_back_rounds_since_a_person(reviews, [], "c" * 40), 2)

    def test_the_review_is_still_posted_so_the_author_wakes_after_its_own_edit(self):
        verdict = steps(decide(), "merge-floor")
        verdict.update({"wording_pending": [], "verified_wording": []})
        self.assertEqual(verdict["send_back"], [self.F17])
        self.assertTrue(posts_send_back_review(verdict, HEAD_SHA, ""))


CRITERIA_BODY = """Question: x

## Hypothesis

```json
{"criteria": [{"id": "C1", "text": "The answer recommends journey priority.", "about": "answer"}]}
```
"""


class HypothesisCriteriaTests(unittest.TestCase):
    def test_the_model_gets_each_criterion_and_the_rule_to_narrow_not_remove(self):
        context = reason_ab.render_criteria(CRITERIA_BODY)
        self.assertIn("- C1: The answer recommends journey priority.", context)
        self.assertIn("correct or narrow the sentence, and never to remove it, unless the whole claim is false", context)

    def test_a_body_without_a_hypothesis_has_no_criteria(self):
        self.assertEqual(reason_ab.render_criteria("Question: x"),
                         "HYPOTHESIS CRITERIA: none, because the body carries no `## Hypothesis` block.")

    def test_a_block_that_does_not_parse_says_so(self):
        self.assertIn("does not parse", reason_ab.render_criteria("## Hypothesis\n\n```json\n{not json\n```\n"))


class FactLineTests(unittest.TestCase):
    def test_a_current_result_from_the_author(self):
        decision = decide(comment(IMPROVED))
        self.assertEqual(
            reason_ab.render_context(decision.kind, decision.reason, read(comment(IMPROVED))),
            "REASON A/B (F17, decides for a pull request with a hypothesis): satisfied: counts: improved, criteria A 6/15, "
            "B 15/15, agreed pairs B 3, A 0, tie 0 of 3, on the head commit, so `merge-floor` stays possible; result: "
            "improved; criteria A 6/15, B 15/15; agreed pairs B 3, A 0, tie 0 of 3; posted by extole-garry[bot] "
            "(the pull request's author) 2026-12-01T17:54Z, after the head commit",
        )

    def test_a_result_posted_before_the_head_commit_is_stale(self):
        stale = read(comment(IMPROVED), head_committed_at=HEAD_COMMITTED_AT)
        self.assertTrue(reason_ab.render_context("run", "x", stale).endswith(
            "STALE: posted before the head commit (2026-12-01T23:15Z), so it graded other code"))

    def test_no_hypothesis_and_none_posted(self):
        self.assertEqual(reason_ab.render_context("not-required", "no hypothesis, not required", None),
                         "REASON A/B (F17, decides for a pull request with a hypothesis): not-required: no hypothesis, "
                         "not required; result: none posted")


class CommentTests(unittest.TestCase):
    def rendered(self, decision, result):
        verdict = apply_verdict_steps({"verdict": "merge-floor", "claims": [], "reasons": []}, FloorResult())
        pull = {"number": 1, "reason_ab": result}
        return render(pull, verdict, floor_with(decision), pr_safe.SafeClass(would_merge=False, reasons=["too long"]))

    def test_the_judge_comment_carries_the_decision_and_the_result(self):
        result = read(comment(OLDER_REASON_MISMATCH, login="someone"))
        body = self.rendered(decide(comment(OLDER_REASON_MISMATCH, login="someone")), result)
        self.assertIn("**Reason A/B** (F17, decides for a pull request with a hypothesis): run: The reason A/B result was "
                      "posted by someone, whose result informs but does not count", body)
        self.assertIn("result: reason-mismatch; reason-mismatch: the criteria test the transcript's defect", body)

    def test_the_judge_comment_leaves_the_line_out_when_nothing_applies(self):
        self.assertNotIn("Reason A/B", self.rendered(decide(body="Question: none"), None))


def commit(sha, date):
    return {"sha": sha, "commit": {"committer": {"date": date}}}


PAGE = "technical/platform-integrations/javascript-sdk/advanced-concepts.mdx"
GRADED = "a65ac5eaf1aba525a2a5c6dea4cbbd8502d25f17"
MERGE = "226ec7de110b73e546615547777917dbaeb967cc"
COMMITS = [commit("0ef7946de68f" + "0" * 28, "2026-11-12T21:47:59Z"), commit(GRADED, "2026-12-01T22:13:29Z"),
           commit(MERGE, "2026-12-02T21:04:18Z")]
POSTED_AT = "2026-12-01T22:26:17Z"


class CurrentAcrossAMergeTests(unittest.TestCase):
    def unchanged_since(self, blobs_when_graded, blobs_at_head, paths=frozenset({PAGE}), truncated=()):
        trees = {GRADED: blobs_when_graded, MERGE: blobs_at_head}

        def answer(argv, check=True):
            blobs = trees[argv[-1].removesuffix("?recursive=1").rsplit("/", 1)[-1]]
            if blobs is None:
                return SimpleNamespace(returncode=1, stdout="")
            commit = argv[-1].removesuffix("?recursive=1").rsplit("/", 1)[-1]
            tree = [{"path": path, "sha": sha, "type": "blob"} for path, sha in blobs.items()]
            return SimpleNamespace(returncode=0, stdout=json.dumps({"tree": tree, "truncated": commit in truncated}))

        with mock.patch.object(pr_judge, "run", side_effect=answer) as run:
            graded = pr_judge.files_unchanged_since("extole/product-docs", COMMITS, POSTED_AT, MERGE, set(paths))
        return graded, run

    def test_the_newest_commit_when_the_result_was_posted_is_the_graded_one(self):
        self.assertEqual(reason_ab.commit_when_posted(COMMITS, POSTED_AT), GRADED)
        self.assertIsNone(reason_ab.commit_when_posted(COMMITS, "2026-11-01T00:00:00Z"))

    def test_a_merge_of_main_that_leaves_the_pages_alone_keeps_the_result_current(self):
        other_pages = {f"news/{index}.mdx": f"merged-{index}" for index in range(400)}
        graded, run = self.unchanged_since({PAGE: "page-blob"}, {PAGE: "page-blob", **other_pages})
        self.assertEqual(graded, GRADED)
        self.assertEqual(
            [call.args[0][-1] for call in run.call_args_list],
            [f"repos/extole/product-docs/git/trees/{commit}?recursive=1" for commit in (GRADED, MERGE)],
        )
        result = read(comment(IMPROVED, updated_at=POSTED_AT), head_committed_at="2026-12-02T21:04:18Z")
        result.unchanged_since = graded
        self.assertEqual(reason_ab.decide(HYPOTHESIS, result, []).kind, "satisfied")
        self.assertIn(f"every file this pull request changes is the same at the head as at `{GRADED[:12]}`", reason_ab.describe(result))

    def test_a_change_to_a_page_after_the_result_makes_it_stale(self):
        self.assertIsNone(self.unchanged_since({PAGE: "page-blob"}, {PAGE: "edited-blob"})[0])
        self.assertIsNone(self.unchanged_since({PAGE: "page-blob"}, {"x.mdx": "page-blob"}, paths={PAGE, "x.mdx"})[0])
        self.assertIsNone(self.unchanged_since({}, {PAGE: "added-blob"})[0])
        result = read(comment(IMPROVED, updated_at=POSTED_AT), head_committed_at="2026-12-02T21:04:18Z")
        self.assertEqual(reason_ab.decide(HYPOTHESIS, result, []).kind, "run")

    def test_a_file_the_pull_request_deletes_is_in_neither_tree_and_keeps_the_result_current(self):
        same = {PAGE: "page-blob"}
        self.assertEqual(self.unchanged_since(same, same, paths={PAGE, "guides/deleted.mdx"})[0], GRADED)

    def test_a_tree_that_failed_or_was_truncated_proves_nothing(self):
        same = {PAGE: "page-blob"}
        self.assertIsNone(self.unchanged_since(None, same)[0])
        self.assertIsNone(self.unchanged_since(same, None)[0])
        self.assertIsNone(self.unchanged_since(same, same, truncated={GRADED})[0])
        self.assertIsNone(self.unchanged_since(same, same, truncated={MERGE})[0])


if __name__ == "__main__":
    unittest.main()
