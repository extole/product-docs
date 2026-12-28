"""Tests for the judge's handling of a reply that is not JSON."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parent))

import io
from contextlib import redirect_stdout
from unittest import mock

import agent_rounds
import pr_floor
import pr_judge
import pr_safe
import reason_ab
from agent_rounds import AgentRounds
from pr_floor import FloorResult
from pr_judge import apply_verdict_steps, floor_only_report, verdict_status, unparsed_reply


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



PULL = {"number": 7, "title": "A change"}


class ContradictedNeedsHumanStatusTests(unittest.TestCase):
    def needs_human(self, *claims):
        return {"verdict": "needs-human", "claims": [{"sentence": sentence, "status": status} for sentence, status in claims]}

    def test_a_contradicted_sentence_turns_needs_human_red(self):
        state, description = verdict_status(self.needs_human(("Go to Partners > HubSpot.", "contradicted")))

        self.assertEqual(state, "failure")
        self.assertLessEqual(len(description), 140)

    def test_partly_alone_stays_green(self):
        self.assertEqual(verdict_status(self.needs_human(("A sentence.", "partly")))[0], "success")

    def test_a_withheld_contradicted_claim_stays_green(self):
        verdict = self.needs_human((pr_judge.source_check.WITHHELD, "contradicted"))

        self.assertEqual(verdict_status(verdict)[0], "success")

    def test_a_judge_that_could_not_run_is_still_an_error(self):
        verdict = self.needs_human(("A sentence.", "contradicted"))
        verdict["failed_closed"] = True

        self.assertEqual(verdict_status(verdict)[0], "error")

    def test_a_pending_source_check_is_still_pending(self):
        verdict = self.needs_human(("A sentence.", "contradicted"))
        verdict["source_check_pending"] = True

        self.assertEqual(verdict_status(verdict)[0], "pending")


class SkippedVerdictTests(unittest.TestCase):
    def pull(self, login, *paths):
        return {"author": {"login": login}, "files": [{"filename": path} for path in paths]}

    def test_a_dependabot_cli_bump_is_not_judged(self):
        verdict = pr_judge.skipped_verdict(self.pull("app/dependabot", "package.json"))

        self.assertTrue(verdict["skipped"])
        self.assertEqual(verdict_status(verdict),
                         ("success", "Not judged: Mintlify CLI version bump only — "
                                     "`validate` builds the site at the new version."))

    def test_a_person_changing_package_json_is_judged(self):
        self.assertIsNone(pr_judge.skipped_verdict(self.pull("ekthayer", "package.json")))

    def test_dependabot_touching_anything_else_is_judged(self):
        self.assertIsNone(pr_judge.skipped_verdict(
            self.pull("app/dependabot", "package.json", ".github/workflows/validate.yml")))

    def test_generated_bundles_are_still_not_judged(self):
        verdict = pr_judge.skipped_verdict(self.pull("extole-github-ci", "api-reference/management.json"))

        self.assertTrue(verdict["skipped"])

    def test_a_pull_request_with_no_files_is_judged(self):
        self.assertIsNone(pr_judge.skipped_verdict(self.pull("app/dependabot")))


class FloorOnlyReportTest(unittest.TestCase):
    def test_says_when_no_floor_check_blocks_merge_floor(self):
        report = floor_only_report(PULL, FloorResult())
        self.assertTrue(report.startswith("#7 A change"))
        self.assertIn("No floor check blocks `merge-floor`", report)

    def test_lists_each_floor_finding_that_sends_the_change_back(self):
        report = floor_only_report(PULL, FloorResult(internal_terms=["ticket-key ENG-1 in guides/a.mdx"]))
        self.assertIn("The floor forces `send-back`", report)
        self.assertIn("- F4: ticket-key ENG-1 in guides/a.mdx", report)

    def test_a_floor_finding_waits_for_a_person_when_the_author_stopped(self):
        report = floor_only_report(PULL, FloorResult(internal_terms=["ticket-key ENG-1 in guides/a.mdx"], agent_rounds=STOPPED))
        self.assertIn("The floor forces `needs-human`", report)
        self.assertIn("- F4: ticket-key ENG-1 in guides/a.mdx", report)

    def test_names_the_reason_ab_question_once_when_a_person_must_decide(self):
        floor = FloorResult(reason_ab_decision=reason_ab.HOLD, reason_ab_reason="F17: The result is `no-gain`.")
        report = floor_only_report(PULL, floor)
        self.assertIn("The floor forces `needs-human`", report)
        self.assertEqual(report.count("The result is `no-gain`."), 2)
        self.assertEqual(report.count("- "), 1)

    def test_the_flag_calls_no_model_and_changes_nothing_on_the_pull_request(self):
        refuse = mock.Mock(side_effect=AssertionError("--floor-only must not reach the model, a label or a status"))
        output = io.StringIO()
        with mock.patch.object(sys, "argv", ["pr_judge.py", "--pr", "7", "--floor-only"]), \
                mock.patch.object(pr_judge, "pull_request", return_value=PULL), \
                mock.patch.object(pr_judge, "compute_floor", return_value=FloorResult()), \
                mock.patch.object(pr_judge, "classify", refuse), \
                mock.patch.object(pr_judge, "apply", refuse), \
                mock.patch.object(pr_judge, "post_status", refuse), \
                mock.patch.object(pr_judge, "ensure_labels", refuse), \
                redirect_stdout(output):
            pr_judge.main()
        self.assertIn("No floor check blocks `merge-floor`", output.getvalue())


GARRY_LOGIN = "app/extole-garry"
STOPPED = AgentRounds(agent=agent_rounds.GARRY, paused=True, paused_on_this_commit=True)
CARRIED = "Still open from `4fcc32560b3f`: salesforce-marketing-cloud-opt-ins.mdx: narrow the SFMC sentence."
R5_QUESTION = "R5: Can the page state that Extole Support will set the integration to listen for `opted_in`?"


def rendered(verdict, floor=None):
    pull = {"number": 309, "author": {"login": GARRY_LOGIN}}
    return pr_judge.render(pull, verdict, floor or FloorResult(), pr_safe.SafeClass(would_merge=False, reasons=["too long"]))


class AuthorStoppedTests(unittest.TestCase):
    PULL = {"number": 309, "headRefOid": "a" * 40, "files": []}

    def proposed(self, **extra):
        return {"verdict": "needs-human", "reserved": "R5", "human_question": R5_QUESTION, "claims": [], "reasons": [],
                "send_back": [], "carried_send_back": [CARRIED], **extra}

    def judged(self, rounds, **extra):
        verdict = apply_verdict_steps(self.proposed(**extra), FloorResult(agent_rounds=rounds))
        pr_judge.settle_wording(verdict, self.PULL, None)
        pr_judge.hold_when_the_author_stopped(verdict, self.PULL, FloorResult(agent_rounds=rounds))
        return verdict

    def test_a_send_back_to_an_author_that_paused_is_a_question_for_a_person(self):
        verdict = self.judged(STOPPED)
        self.assertEqual(verdict["verdict"], "needs-human")
        self.assertIn("The author's agent has stopped: it posted that it paused", verdict["human_question"])
        self.assertIn(f"Reserved question R5 also applies: {R5_QUESTION}", verdict["reasons"])
        self.assertNotIn("No person needs to read this yet", rendered(verdict))

    def test_the_asks_stay_in_the_comment_and_the_review_for_when_a_person_restarts_the_author(self):
        verdict = self.judged(STOPPED)
        self.assertIn(f"\n**Send back**\n\n- E1: {CARRIED}\n", rendered(verdict))
        self.assertTrue(pr_judge.posts_send_back_review(verdict, "a" * 40, ""))
        self.assertIn(f"- E1: {CARRIED}", pr_judge.send_back_review_body(self.PULL, verdict))

    def test_the_ask_count_of_this_verdict_decides_whether_a_paused_author_starts_again(self):
        ada = AgentRounds(agent=agent_rounds.ADA, asked=[1, 1], paused=True)
        verdict = self.judged(ada)
        self.assertEqual(verdict["verdict"], "needs-human")
        self.assertIn("name `@extole-ada` in a comment", verdict["human_question"])
        ada.asked = [3, 2]
        self.assertEqual(self.judged(ada)["verdict"], "send-back")

    def test_a_person_who_authors_the_pull_request_never_counts_as_stopped(self):
        self.assertEqual(self.judged(None)["verdict"], "send-back")

    def test_a_stopped_author_with_nothing_left_to_fix_is_judged_as_usual(self):
        verdict = self.judged(STOPPED, verdict="merge-floor", reserved="", human_question="", carried_send_back=[])
        self.assertEqual(verdict["verdict"], "merge-floor")

    def test_the_floor_carries_the_rounds_that_the_author_recorded_on_the_pull_request(self):
        head = "c" * 40
        ada = {"login": "extole-ada-lovelace[bot]", "type": "Bot"}
        comments = [
            {"user": ada, "created_at": f"2026-12-01T0{hour}:00:00Z", "body": f"<!-- ada-automated-review -->\n<!-- ada-review-asks={hour} -->"}
            for hour in (1, 3)
        ] + [{"user": ada, "created_at": "2026-12-01T05:00:00Z", "body": "<!-- ada-automated-review-paused -->"}]
        reviews = [
            {"user": {"login": "ekthayer", "type": "User"}, "submitted_at": "2026-12-01T02:00:00Z", "body": "Link the setup page."},
            {"user": {"login": "github-actions[bot]", "type": "Bot"}, "submitted_at": "2026-12-01T04:00:00Z",
             "body": f"<!-- pr-review:docs-judge head={head} -->"},
        ]

        def gh_json(arguments):
            if arguments[:2] == ["pr", "view"]:
                return {"number": 1, "author": {"login": "app/extole-ada-lovelace"}, "headRefOid": head, "body": "", "labels": [],
                        "headRepository": {"nameWithOwner": "extole/product-docs"}, "createdAt": ""}
            if "/issues/1/comments" in arguments[-1]:
                return comments
            return reviews if "/pulls/1/reviews" in arguments[-1] else []

        with mock.patch.object(pr_judge, "gh_json", side_effect=gh_json), \
             mock.patch.object(pr_judge, "head_commit_time", return_value="2026-12-01T00:00:00Z"):
            pull = pr_judge.pull_request("extole/product-docs", 1)
        with mock.patch.object(pr_floor, "validate_check", return_value=("success", [])), \
             mock.patch.object(pr_floor, "navigation_delta", return_value=[]), \
             mock.patch.object(pr_floor, "published_on", return_value=set()), \
             mock.patch.object(pr_floor, "scan_closing_keywords", return_value=[]), \
             mock.patch.object(pr_floor, "gh_json", return_value={"createdAt": ""}), \
             mock.patch.object(pr_floor, "changed_files_identical_on_main", return_value=False), \
             mock.patch.object(pr_floor, "paths_changed_on_main_since_branch", return_value=(0, [])):
            floor = pr_floor.compute_floor(pull, repo="extole/product-docs", root=Path("."), base_sha="a" * 40,
                                           head_sha=head, diff_truncated=False, skip_preview=True)
        self.assertEqual(floor.agent_rounds, AgentRounds(agent=agent_rounds.ADA, asked=[3], paused=True, paused_on_this_commit=True))


class ReservedQuestionOnSendBackTests(unittest.TestCase):
    def test_a_send_back_that_also_carries_a_reserved_question_names_it(self):
        verdict = apply_verdict_steps({"verdict": "needs-human", "reserved": "R5", "human_question": R5_QUESTION, "claims": [],
                                       "reasons": [], "send_back": [], "carried_send_back": [CARRIED]}, FloorResult())
        top = rendered(verdict).split("<details>", 1)[0]
        self.assertEqual(verdict["verdict"], "send-back")
        self.assertIn(f"**A person needs to:** Answer this: {R5_QUESTION}", top)
        self.assertIn("The docs owner also answers one question.", top)
        self.assertNotIn("No person needs to read this yet", top)

    def test_a_send_back_with_no_reserved_question_needs_nobody_yet(self):
        verdict = apply_verdict_steps({"verdict": "send-back", "claims": [], "reasons": [], "send_back": ["Fix the link."]}, FloorResult())
        self.assertIn("**A person needs to:** Nothing yet.", rendered(verdict))


class WaitingForInputsTests(unittest.TestCase):
    PREVIEW_500 = FloorResult(preview_unreachable=True, tool_failures=["F12 preview extole-eng-35837.mintlify.site: HTTP Error 500"])
    SAFE = pr_safe.SafeClass(would_merge=False, reasons=["too long"])

    def test_a_preview_failure_before_the_source_check_posts_waits_instead_of_deciding(self):
        verdict = apply_verdict_steps({"verdict": "merge-floor", "claims": [], "reasons": []}, self.PREVIEW_500)
        verdict["source_check_pending"] = True
        body = pr_judge.render({"number": 309, "headRefOid": "839e66f192ea343eebfd15937250a12bfdb1cae6"}, verdict, self.PREVIEW_500, self.SAFE)
        self.assertIn("### Docs PR judge (v2): waiting for the source check", body)
        self.assertIn("The source check has not posted for `839e66f192ea` yet, so the judge has not decided.", body)
        self.assertNotIn("needs-human", body)
        self.assertEqual(pr_judge.wanted_labels(verdict, self.SAFE), set())
        self.assertEqual(verdict_status(verdict)[0], "pending")

    def test_once_the_source_check_has_posted_the_judge_decides(self):
        verdict = apply_verdict_steps({"verdict": "merge-floor", "claims": [], "reasons": []}, self.PREVIEW_500)
        verdict["source_check_pending"] = False
        body = pr_judge.render({"number": 309}, verdict, self.PREVIEW_500, self.SAFE)
        self.assertIn("### Docs PR judge (v2): `needs-human`", body)
        self.assertEqual(pr_judge.wanted_labels(verdict, self.SAFE), {"needs-human"})

    def test_a_body_edit_runs_the_judge_again(self):
        workflow = (Path(__file__).resolve().parent.parent / ".github/workflows/pr-judge.yml").read_text()
        self.assertIn("types: [opened, reopened, synchronize, ready_for_review, edited, labeled, unlabeled]", workflow)



class LabelTests(unittest.TestCase):
    def test_the_label_an_author_adds_for_an_unproven_conversation_fix_exists(self):
        with mock.patch.object(pr_judge, "run") as call:
            pr_judge.ensure_labels("extole/product-docs")
        created = [arguments.args[0][3] for arguments in call.call_args_list]
        self.assertIn("conversation-unproven", created)
        self.assertNotIn("conversation-unproven", pr_judge.LABELS)

    def test_the_judge_never_removes_the_conversation_unproven_label(self):
        removed = []
        pull = {"number": 7, "labels": [{"name": "conversation-unproven"}], "headRefOid": ""}
        verdict = {"verdict": "merge-floor", "reasons": []}

        def record(arguments, check=True):
            if "--remove-label" in arguments:
                removed.append(arguments[arguments.index("--remove-label") + 1])
            return SimpleNamespace(returncode=0, stdout="")

        with mock.patch.object(pr_judge, "run", side_effect=record), \
             mock.patch.object(pr_judge, "gh_json", return_value=[]), \
             mock.patch.object(pr_judge, "post_status"):
            pr_judge.apply("extole/product-docs", pull, verdict, "body", pr_safe.SafeClass(would_merge=False, reasons=[]))
        self.assertIn("send-back", removed)
        self.assertNotIn("conversation-unproven", removed)


class DraftTests(unittest.TestCase):
    """A dispatch can name a draft; the judge leaves it until it is marked ready."""

    def judged(self, draft, dry_run):
        args = SimpleNamespace(repo="extole/product-docs", dry_run=dry_run, root=".", skip_preview=True)
        pull = {"number": 7, "isDraft": draft, "headRefOid": "a" * 40, "files": []}
        floor = FloorResult()
        with mock.patch.object(pr_judge, "pull_request", return_value=pull), \
             mock.patch.object(pr_judge, "post_status") as status, \
             mock.patch.object(pr_judge, "floor_of", return_value=floor), \
             mock.patch.object(pr_judge, "render_context", return_value=("", False)), \
             mock.patch.object(pr_judge, "classify", return_value={"verdict": "merge-floor"}), \
             mock.patch.object(pr_judge, "run", return_value=SimpleNamespace(stdout="")), \
             mock.patch.object(pr_safe, "classify", return_value="safe"), \
             redirect_stdout(io.StringIO()):
            return pr_judge.judge_one(args, "rubric", "standards", 7), status

    def test_a_dispatch_on_a_draft_judges_nothing_and_posts_no_status(self):
        judged, status = self.judged(draft=True, dry_run=False)
        self.assertIsNone(judged)
        status.assert_not_called()

    def test_a_dry_run_still_judges_a_draft(self):
        judged, _ = self.judged(draft=True, dry_run=True)
        self.assertEqual(judged[2], {"verdict": "merge-floor"})

    def test_a_ready_pull_request_is_judged(self):
        judged, status = self.judged(draft=False, dry_run=False)
        self.assertEqual(judged[2], {"verdict": "merge-floor"})
        status.assert_called_once()

    def test_a_skipped_draft_records_no_result(self):
        results = []
        pr_judge._record_judged(SimpleNamespace(dry_run=False), None, results, {})
        self.assertEqual(results, [])


if __name__ == "__main__":
    unittest.main()
