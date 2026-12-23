"""Tests for elza-bot: when it reviews, where a finding goes, and when it may approve and merge."""

from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))

import elza_bot
import pr_judge

HEAD = "a" * 40
ATTRIBUTION = "🤖 _Posted by an AI agent, on behalf of @extole-github-actions._"
PAGE = "guides/rewards/gift-cards.mdx"
DIFF = f"""diff --git a/{PAGE} b/{PAGE}
--- a/{PAGE}
+++ b/{PAGE}
@@ -10,0 +11,3 @@
+one
+two
+three
@@ -20 +24 @@
-old
+new
"""


HYPOTHESIS_BODY = """## Hypothesis

```json
{"criteria": [{"id": "c1", "text": "Names journey priority as the decision"}]}
```
"""


def pull(login="josmolets", is_bot=False, **extra):
    return {"number": 7, "state": "OPEN", "isDraft": False, "isCrossRepository": False, "headRefOid": HEAD,
            "baseRefName": "main", "author": {"login": login, "is_bot": is_bot}, **extra}


def finding(start_line=11, line=12, severity="should-fix", suggestion="", delete_lines=False, path=PAGE):
    return {"path": path, "start_line": start_line, "line": line, "rule": "one-home", "severity": severity,
            "comment": "Link to the page that has it.", "suggestion": suggestion, "delete_lines": delete_lines}


def commit(message, date="2026-12-15T12:00:00Z"):
    return {"commit": {"message": message, "committer": {"date": date}}}


def review(**extra):
    return {"summary": "The change holds.", "judge_answer": {"status": "no-question", "text": ""}, "owner_note": "",
            "asks": [], "findings": [], "directions": [], "approve": True, "approve_reason": "Each claim is verified at its scope.",
            **extra}


def blockers(review_result=None, verdict="merge-floor", pull_request=None, judge_status="success", validate="success", unresolved=0,
             changed_paths=(PAGE,), holds_a_fix=False):
    return elza_bot.approval_blockers(review_result or review(), {"verdict": verdict}, pull_request or pull(), judge_status,
                                      validate, unresolved, "extole-github-actions", list(changed_paths), holds_a_fix)


class WhenElzaBotReviewsTests(unittest.TestCase):
    def skipped(self, result, pull_request=None, judge_status="success", last_review=None):
        return elza_bot.why_not_reviewed(result, pull_request or pull(), judge_status, last_review)

    def test_a_persons_pull_request_is_reviewed_on_every_verdict(self):
        for verdict in ("merge-floor", "send-back", "needs-human", "consolidate", "route-elsewhere", "close"):
            self.assertIsNone(self.skipped({"verdict": verdict}, judge_status="failure"))

    def test_an_agents_pull_request_waits_until_the_agent_has_stopped(self):
        for login in ("app/extole-garry", "app/extole-ada-lovelace", "extole-ada"):
            agent = pull(login=login, is_bot=login.startswith("app/"))
            self.assertIn("has not stopped", self.skipped({"verdict": "send-back"}, agent))
            self.assertIn("has not stopped", self.skipped({"verdict": "needs-human", "reserved": "R2"}, agent))
            self.assertIsNone(self.skipped({"verdict": "needs-human", "send_back_held_for_a_person": True}, agent))

    def test_an_agents_pull_request_is_reviewed_at_merge_floor(self):
        for login in ("app/extole-garry", "app/extole-ada-lovelace"):
            self.assertIsNone(self.skipped({"verdict": "merge-floor"}, pull(login=login, is_bot=True)))

    def test_a_pull_request_from_mintlifys_agent_is_reviewed_like_a_persons(self):
        self.assertIsNone(self.skipped({"verdict": "send-back"}, pull(login="app/mintlify", is_bot=True), judge_status="failure"))

    def test_another_bots_pull_request_is_not_reviewed(self):
        self.assertIn("a bot", self.skipped({"verdict": "merge-floor"}, pull(login="app/dependabot", is_bot=True)))

    def test_it_waits_for_the_judge_to_finish_with_the_head(self):
        self.assertIn("not finished", self.skipped({"verdict": "needs-human", "source_check_pending": True}))
        self.assertIn("not finished", self.skipped({"verdict": "merge-floor"}, judge_status="pending"))
        self.assertIn("not finished", self.skipped({"verdict": "merge-floor"}, judge_status=""))

    def test_a_fork_a_draft_and_an_unjudged_change_are_not_reviewed(self):
        self.assertIn("fork", self.skipped({"verdict": "merge-floor"}, pull(isCrossRepository=True)))
        self.assertIn("draft", self.skipped({"verdict": "merge-floor"}, pull(isDraft=True)))
        self.assertIn("does not judge", self.skipped({"verdict": "needs-human", "skipped": True}))

    def test_one_verdict_on_one_commit_is_answered_once(self):
        self.assertIn("already answered", self.skipped({"verdict": "send-back"}, last_review=(HEAD, "send-back")))
        self.assertIsNone(self.skipped({"verdict": "merge-floor"}, last_review=(HEAD, "send-back")))
        self.assertIsNone(self.skipped({"verdict": "send-back"}, last_review=("b" * 40, "send-back")))

    def test_the_last_review_is_read_from_elza_bots_own_comment(self):
        body = f"{elza_bot.MARKER}\n<!-- pr-review:reviewed:{HEAD} verdict=needs-human -->\n{ATTRIBUTION}"
        comment, last_review = elza_bot.last_review_of([{"id": 1, "body": "<!-- pr-judge -->"}, {"id": 2, "body": body}])
        self.assertEqual((comment["id"], last_review), (2, (HEAD, "needs-human")))


class FindingPlacementTests(unittest.TestCase):
    def test_added_lines_are_read_from_the_diff(self):
        self.assertEqual(elza_bot.added_lines(DIFF), {(PAGE, 11), (PAGE, 12), (PAGE, 13), (PAGE, 24)})
        self.assertEqual(elza_bot.line_ranges(elza_bot.added_lines(DIFF)), [f"{PAGE}: 11-13", f"{PAGE}: 24-24"])

    def test_a_finding_off_the_added_lines_is_listed_in_the_comment_instead(self):
        on_lines, off_lines = finding(), finding(start_line=13, line=14)
        fixes, posted, unposted = elza_bot.sort_findings(review(findings=[off_lines, on_lines]), elza_bot.added_lines(DIFF), 15, True)
        self.assertEqual((fixes, posted, unposted), ([], [on_lines], [off_lines]))

    def test_the_most_severe_findings_take_the_thread_slots_that_are_left(self):
        consider, blocking = finding(severity="consider"), finding(start_line=24, line=24, severity="blocking")
        fixes, posted, unposted = elza_bot.sort_findings(review(findings=[consider, blocking]), elza_bot.added_lines(DIFF), 1, True)
        self.assertEqual((fixes, posted, unposted), ([], [blocking], [consider]))

    def test_a_thread_carries_the_marker_the_attribution_and_the_suggestion(self):
        thread = elza_bot.thread_of(finding(suggestion="See [Gift Cards](/guides/rewards/gift-cards)."), ATTRIBUTION)
        self.assertTrue(thread["body"].startswith(f"{elza_bot.MARKER}\n{ATTRIBUTION}\n\n**Should-fix. One home.**"))
        self.assertIn("```suggestion\nSee [Gift Cards](/guides/rewards/gift-cards).\n```", thread["body"])
        self.assertEqual((thread["start_line"], thread["line"]), (11, 12))
        self.assertNotIn("suggestion", elza_bot.thread_of(finding(), ATTRIBUTION)["body"])


class FixTests(unittest.TestCase):
    def sort(self, findings, may_fix=True):
        return elza_bot.sort_findings(review(findings=findings), elza_bot.added_lines(DIFF), 15, may_fix)

    def test_a_finding_with_a_rewrite_or_a_deletion_is_fixed_and_gets_no_thread(self):
        rewrite, deletion, described = finding(suggestion="See [Gift Cards](/guides/gift-cards)."), finding(24, 24, delete_lines=True), finding(13, 13)
        self.assertEqual(self.sort([rewrite, deletion, described]), ([rewrite, deletion], [described], []))

    def test_past_the_bound_a_fixable_finding_is_a_thread_for_the_author(self):
        rewrite = finding(suggestion="Shorter.")
        self.assertEqual(self.sort([rewrite], may_fix=False), ([], [rewrite], []))

    def test_only_a_page_is_fixed_and_two_fixes_never_share_a_line(self):
        first, second = finding(11, 12, suggestion="One."), finding(12, 13, suggestion="Two.")
        self.assertEqual(self.sort([first, second]), ([first], [second], []))
        self.assertFalse(elza_bot.is_fixable(finding(suggestion="{}", path="docs.json")))
        self.assertFalse(elza_bot.is_fixable(finding(suggestion="x", path="scripts/elza_bot.py")))

    def test_fixes_replace_and_remove_whole_lines_from_the_bottom_up(self):
        text = "one\ntwo\nthree\nfour\nfive\n"
        fixes = [finding(1, 2, suggestion="first\nsecond\nextra"), finding(4, 4, delete_lines=True)]
        self.assertEqual(elza_bot.apply_fixes(text, fixes), "first\nsecond\nextra\nthree\nfive\n")

    def test_fix_rounds_are_counted_since_a_person_last_commented(self):
        commits = [commit("Add the page"), commit("elza-bot: scope in a.mdx", "2026-12-14T08:00:00Z"), commit("elza-bot: one-home in a.mdx")]
        self.assertEqual(len(elza_bot.fix_commits(commits)), 2)
        self.assertEqual(elza_bot.fix_commits_since(commits, ""), 2)
        self.assertEqual(elza_bot.fix_commits_since(commits, "2026-12-15T09:00:00Z"), 1)

    def test_nothing_is_pushed_on_a_pull_request_whose_hypothesis_a_push_would_leave_untested(self):
        self.assertTrue(elza_bot.may_push_fixes("Adds a page.", [], ""))
        self.assertFalse(elza_bot.may_push_fixes(HYPOTHESIS_BODY, [], ""))

    def test_the_fix_rounds_are_bounded(self):
        fixes = [commit("elza-bot: scope in a.mdx")] * elza_bot.MAXIMUM_FIX_COMMITS_SINCE_A_PERSON
        self.assertTrue(elza_bot.may_push_fixes("", fixes[1:], ""))
        self.assertFalse(elza_bot.may_push_fixes("", fixes, ""))

    def test_a_pull_request_that_holds_a_fix_is_not_approved(self):
        self.assertIn("holds a fix", blockers(holds_a_fix=True)[0])


class PromptTests(unittest.TestCase):
    def test_the_prompt_names_the_source_checkouts_and_forbids_quoting_them(self):
        prompt = elza_bot.build_prompt("extole/product-docs", pull(), "b" * 40, ".elza-bot/judge-7.json",
                                       elza_bot.added_lines(DIFF), [], [".elza-bot/source/pluribus", ".elza-bot/source/creative"])
        self.assertIn(".elza-bot/source/pluribus\n.elza-bot/source/creative", prompt)
        self.assertEqual(elza_bot.SOURCE_REPOSITORIES, ("pluribus", "creative", "showtime"))
        self.assertIn("Never give a path, a symbol, a line or a quote", prompt)
        self.assertIn(f"{PAGE}: 11-13", prompt)


    def test_the_prompt_carries_the_criteria_that_a_fix_must_keep(self):
        prompt = elza_bot.build_prompt("extole/product-docs", pull(body=HYPOTHESIS_BODY), "b" * 40, "judge.json",
                                       elza_bot.added_lines(DIFF), [], [])
        self.assertIn("- c1: Names journey priority as the decision", prompt)


class ApprovalTests(unittest.TestCase):
    def test_a_clean_merge_floor_change_is_approved(self):
        self.assertEqual(blockers(), [])

    def test_only_merge_floor_is_approved(self):
        for verdict in ("send-back", "needs-human", "consolidate", "route-elsewhere", "close"):
            self.assertIn("not `merge-floor`", blockers(verdict=verdict)[0])

    def test_a_change_to_the_judge_or_to_elza_bot_is_never_approved(self):
        for path in (".github/workflows/pr-judge.yml", "scripts/elza_bot.py", ".agents/pr-review/elza-bot.md", ".mintlify/AGENTS.md"):
            self.assertIn(f"touches `{path}`", blockers(changed_paths=(PAGE, path))[0])

    def test_each_gate_blocks_an_approval_by_itself(self):
        self.assertIn("status is pending", blockers(judge_status="pending")[0])
        self.assertIn("`validate` check is failure", blockers(validate="failure")[0])
        self.assertIn("`validate` check is missing", blockers(validate="")[0])
        self.assertIn("findings", blockers(review(findings=[finding()]))[0])
        self.assertIn("findings", blockers(review(directions=["Add a redirect."]))[0])
        self.assertIn("handed", blockers(review(judge_answer={"status": "handed-to-owner", "text": "Unsure."}))[0])
        self.assertIn("2 review threads are open", blockers(unresolved=2)[0])
        self.assertIn("opened this pull request", blockers(pull_request=pull(login="extole-github-actions"))[0])
        self.assertIn("did not ask", blockers(review(approve=False))[0])


class MergeTests(unittest.TestCase):
    def merge(self, *states):
        """What merge_or_update says, and the commands it ran that change something."""
        states, commands = list(states), []

        def fake_run(arguments, input_text=None):
            if arguments[:3] == ["gh", "pr", "view"]:
                return json.dumps({"mergeStateStatus": states.pop(0)})
            commands.append(arguments)
            return ""

        with mock.patch.object(elza_bot, "run", fake_run), mock.patch.object(elza_bot.time, "sleep"):
            return elza_bot.merge_or_update("extole/product-docs", pull(login="app/extole-garry", is_bot=True)), commands

    def test_only_an_agents_pull_request_that_no_person_spoke_on_is_merged(self):
        for login in ("app/extole-garry", "app/extole-ada-lovelace"):
            agent = pull(login=login, is_bot=True)
            self.assertIsNone(elza_bot.why_a_person_merges(agent, ""))
            self.assertIn("a person has commented", elza_bot.why_a_person_merges(agent, "2026-12-23T10:00:00Z"))
        for login in ("ekthayer", "app/mintlify"):
            self.assertIn("not Ada or Garry", elza_bot.why_a_person_merges(pull(login=login), ""))

    def test_a_clean_pull_request_merges_at_the_reviewed_commit_without_bypassing_protection(self):
        outcome, commands = self.merge("UNKNOWN", "CLEAN")
        self.assertEqual(outcome, "Merged.")
        self.assertEqual(commands, [["gh", "pr", "merge", "7", "--repo", "extole/product-docs", "--squash", "--match-head-commit", HEAD]])

    def test_a_pull_request_behind_main_is_updated_and_not_merged(self):
        outcome, commands = self.merge("BEHIND")
        self.assertIn("Updated from `main`", outcome)
        self.assertEqual(commands, [["gh", "api", "-X", "PUT", "repos/extole/product-docs/pulls/7/update-branch",
                                     "-f", f"expected_head_sha={HEAD}"]])

    def test_any_other_merge_state_is_left_to_a_person(self):
        for state in ("BLOCKED", "DIRTY", "UNSTABLE"):
            outcome, commands = self.merge(state)
            self.assertIn(f"`{state}`", outcome)
            self.assertEqual(commands, [])
        self.assertIn("`UNKNOWN`", self.merge(*["UNKNOWN"] * elza_bot.MERGE_STATE_READS)[0])


class CommentTests(unittest.TestCase):
    def render(self, review_result, result, blocked, fixes=(), fix_commit="", merge_outcome=""):
        return elza_bot.render_comment(review_result, result, pull(), ATTRIBUTION, "extole/product-docs", [], [], blocked, list(fixes), fix_commit, merge_outcome)

    def test_the_comment_lists_the_fixes_and_their_commit(self):
        body = self.render(review(findings=[finding()]), {"verdict": "send-back"}, ["elza-bot has findings on this commit"],
                           fixes=[finding(suggestion="Shorter.")], fix_commit="c" * 40)
        self.assertIn(f"**Fixes pushed in {'c' * 40}:**", body)
        self.assertIn(f"- `{PAGE}` lines 11-12: **Should-fix. One home.** Link to the page that has it.", body)

    def test_the_comment_answers_the_judge_and_names_the_docs_owner(self):
        answered = review(judge_answer={"status": "answered", "text": "Guides > Compliance & Policies."},
                          asks=[{"ask": "E1", "decision": "withdraw", "reason": "The author made the edit."}],
                          owner_note="Decide whether the promise stays.", approve=False)
        body = self.render(answered, {"verdict": "needs-human", "reserved": "R2"}, ["a question is handed to the docs owner"])
        self.assertTrue(body.startswith(f"{elza_bot.MARKER}\n<!-- pr-review:reviewed:{HEAD} verdict=needs-human -->\n{ATTRIBUTION}"))
        self.assertIn("**Answer to the judge (R2):** Guides > Compliance & Policies.", body)
        self.assertIn("- E1: withdraw. The author made the edit.", body)
        self.assertIn("**For @ekthayer:** Decide whether the promise stays.", body)
        self.assertIn("Not approved: a question is handed to the docs owner.", body)

    def test_an_approval_says_why(self):
        body = self.render(review(), {"verdict": "merge-floor"}, [], merge_outcome="Merged.")
        self.assertIn("**Approved.** Each claim is verified at its scope. Merged.", body)
        self.assertNotIn("Answer to the judge", body)


class JudgeReadsElzaBotTests(unittest.TestCase):
    def test_elza_bots_posts_do_not_count_as_a_person_speaking(self):
        account = {"login": "extole-github-actions", "type": "User"}
        elza_comment = {"user": account, "created_at": "2026-12-15T10:00:00Z", "body": f"{elza_bot.MARKER}\n{ATTRIBUTION}"}
        elza_review = {"user": account, "submitted_at": "2026-12-15T10:00:01Z", "body": elza_bot.MARKER}
        person = {"user": {"login": "ekthayer", "type": "User"}, "created_at": "2026-12-14T09:00:00Z", "body": "Looks right."}
        self.assertEqual(pr_judge.last_person_spoke_at([elza_review], [elza_comment, person]), "2026-12-14T09:00:00Z")
        self.assertEqual(pr_judge.ELZA_BOT_MARKER, elza_bot.MARKER)


if __name__ == "__main__":
    unittest.main()
