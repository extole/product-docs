"""Tests for elza-bot: when it reviews, where a finding goes, and when it may approve and merge."""

from __future__ import annotations

import argparse
import json
import sys
import tempfile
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


CURATOR_BODY = f"Question: none\r\n\r\n{elza_bot.PERSON_MERGES_LINE}\r\n"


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
        fixes = [commit("elza-bot: scope in a.mdx")] * 2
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


class PersonMergesLineTests(unittest.TestCase):
    def test_the_line_is_found_in_the_ways_an_author_writes_it(self):
        for line in ("Found by: catalog-curator", "  found BY:   Catalog-Curator  ", "Found by:catalog-curator", "Found by : catalog-curator.",
                     "**Found by:** catalog-curator", "**Found by**: `catalog-curator`", "_Found by: catalog-curator_", "__Found by:__ catalog-curator",
                     "- Found by: catalog-curator", "1. Found by: catalog-curator", "- [x] Found by: catalog-curator",
                     "> Found by: catalog-curator", "### Found by: catalog-curator", "| Found by: | catalog-curator |",
                     "Found by: [catalog-curator](https://example.com/run)", "Found by: catalog-curator (weekly run)", "Found\u00a0by:\u00a0catalog-curator",
                     "Found by: catalog\u2011curator", "Found by: catalog-curator-citations", "Found by catalog-curator", "Found by:\n- catalog-curator",
                     "<sub>Found by: catalog-curator</sub>", '<p>Found by: <a href="https://example.com/run">catalog-curator</a></p>',
                     "<!-- Found by: catalog-curator -->", "Placement: none. Found by: catalog-curator"):
            for body in (line, f"Adds a page.\n{line}\nMore.", f"Adds a page.\r\n{line}\r\nMore."):
                with self.subTest(body=body):
                    self.assertTrue(elza_bot.leaves_the_merge_to_a_person(body))

    def test_a_body_that_does_not_say_it_was_found_by_the_curator_is_not_held(self):
        for body in ("", "Adds a page.", "catalog-curator found this page.", "Found by: a reader, not catalog-curator", "Found by: docs-curator",
                     "Found by:", "The catalog-curator job has an open ticket for this page.", "Found by: a reader\n\nRelated: catalog-curator"):
            with self.subTest(body=body):
                self.assertFalse(elza_bot.leaves_the_merge_to_a_person(body))


class MergeTests(unittest.TestCase):
    def merge(self, *states, updates=0, refusals=0, last_person="", body="", body_before_merging=None):
        """What merge_or_update returns, and the commands it ran that change something."""
        states, commands = list(states), []

        def fake_run(arguments, input_text=None):
            if arguments[:3] == ["gh", "pr", "view"] and arguments[-1] == "body":
                return json.dumps({"body": body if body_before_merging is None or states else body_before_merging})
            if arguments[:3] == ["gh", "pr", "view"]:
                state = states.pop(0)
                if state == "UNREADABLE":
                    raise RuntimeError("no answer")
                return json.dumps({"state": "MERGED" if state == "MERGED" else "OPEN", "mergeStateStatus": "UNKNOWN" if state == "MERGED" else state})
            commands.append(arguments)
            if len(commands) <= refusals:
                raise RuntimeError("refused")
            return ""

        with mock.patch.object(elza_bot, "run", fake_run), mock.patch.object(elza_bot.time, "sleep"), mock.patch("sys.stderr"), \
                mock.patch.object(elza_bot, "last_person_on", side_effect=lambda *_: last_person if not states else ""):
            return *elza_bot.merge_or_update("extole/product-docs", pull(login="app/extole-garry", is_bot=True, body=body), updates), commands

    MERGE = ["gh", "pr", "merge", "7", "--repo", "extole/product-docs", "--squash", "--match-head-commit", HEAD]
    UPDATE = ["gh", "api", "-X", "PUT", "repos/extole/product-docs/pulls/7/update-branch", "-f", f"expected_head_sha={HEAD}"]

    def test_only_an_agents_pull_request_that_no_person_spoke_on_is_merged(self):
        for login in ("app/extole-garry", "app/extole-ada-lovelace"):
            agent = pull(login=login, is_bot=True)
            self.assertIsNone(elza_bot.why_a_person_merges(agent, "", ""))
            self.assertIn("a person has commented", elza_bot.why_a_person_merges(agent, "", "2026-12-23T10:00:00Z"))
        for login in ("ekthayer", "app/mintlify"):
            self.assertIn("not Ada or Garry", elza_bot.why_a_person_merges(pull(login=login), "", ""))

    def test_the_line_in_the_body_keeps_the_merge_and_the_update_at_any_merge_state(self):
        for state in ("CLEAN", "BEHIND", "UNSTABLE"):
            with self.subTest(state):
                self.assertEqual(self.merge(state, body=CURATOR_BODY),
                                 ("A person merges it, because its body has the line `Found by: catalog-curator`.", True, []))

    def test_the_line_added_during_the_wait_or_the_retry_keeps_the_merge(self):
        self.assertEqual(self.merge("UNKNOWN", "CLEAN", body_before_merging=CURATOR_BODY)[2], [])
        self.assertEqual(self.merge("BEHIND", body_before_merging=CURATOR_BODY)[2], [])
        outcome, settled, commands = self.merge("CLEAN", "CLEAN", refusals=1, body_before_merging=CURATOR_BODY)
        self.assertIn("its body has the line `Found by: catalog-curator`", outcome)
        self.assertTrue(settled)
        self.assertEqual(commands, [self.MERGE])

    def test_a_body_that_cannot_be_read_again_stops_the_merge(self):
        for state in ("CLEAN", "BEHIND"):
            with self.subTest(state), mock.patch.object(elza_bot, "body_of", side_effect=RuntimeError("no answer")), self.assertRaises(RuntimeError):
                self.merge(state)

    def test_a_clean_pull_request_merges_at_the_reviewed_commit(self):
        for before_the_approval_counts in ("UNKNOWN", "BLOCKED", "UNREADABLE"):
            self.assertEqual(self.merge(before_the_approval_counts, "CLEAN"), ("Merged.", True, [self.MERGE]))

    def test_a_pull_request_behind_main_is_updated_and_not_merged(self):
        outcome, settled, commands = self.merge("BEHIND")
        self.assertIn("Updated from `main`", outcome)
        self.assertTrue(settled)
        self.assertEqual(commands, [self.UPDATE])

    def test_a_comment_during_the_wait_or_the_retry_keeps_the_merge(self):
        said = "2026-12-23T10:00:00Z"
        outcome, _, commands = self.merge("UNKNOWN", "CLEAN", last_person=said)
        self.assertIn("a person has commented", outcome)
        self.assertEqual(commands, [])
        self.assertEqual(self.merge("CLEAN", "CLEAN", refusals=1, last_person=said)[2], [self.MERGE])
        self.assertEqual(self.merge("BEHIND", last_person=said)[2], [])

    def test_updates_stop_at_the_limit(self):
        outcome, settled, commands = self.merge("BEHIND", updates=elza_bot.MAXIMUM_BRANCH_UPDATES)
        self.assertIn("a person merges it", outcome)
        self.assertTrue(settled)
        self.assertEqual(commands, [])

    def test_only_the_posting_accounts_merge_commits_count_as_updates(self):
        def merged(login, parents):
            return {"author": {"login": login}, "parents": [{}] * parents}
        commits = [merged("extole-github-actions", 2), merged("extole-github-actions", 1), merged("garry-spearman", 2), {"author": None, "parents": [{}, {}]}]
        self.assertEqual(elza_bot.branch_updates(commits, "extole-github-actions"), 1)

    def test_a_pull_request_that_falls_behind_during_the_merge_is_updated(self):
        outcome, settled, commands = self.merge("CLEAN", "BEHIND", refusals=1)
        self.assertIn("Updated from `main`", outcome)
        self.assertEqual(commands, [self.MERGE, self.UPDATE])

    def test_a_merge_that_reported_an_error_but_happened_counts_as_merged(self):
        self.assertEqual(self.merge("CLEAN", "MERGED", refusals=1), ("Merged.", True, [self.MERGE]))

    def test_a_merge_refused_twice_is_reported_and_not_settled(self):
        outcome, settled, _ = self.merge("CLEAN", "CLEAN", refusals=2)
        self.assertIn("refused twice", outcome)
        self.assertFalse(settled)

    def test_any_other_merge_state_is_left_to_a_person_and_not_settled(self):
        for state in ("BLOCKED", "DIRTY", "UNSTABLE", "UNKNOWN"):
            outcome, settled, commands = self.merge(*[state] * elza_bot.MERGE_STATE_READS)
            self.assertIn(f"`{state}`", outcome)
            self.assertFalse(settled)
            self.assertEqual(commands, [])


class ReviewOneTests(unittest.TestCase):
    """The whole path from a judge's result to what GitHub is told, with GitHub and the model faked."""

    PULLS = "repos/extole/product-docs/pulls/7"
    PERSON_COMMENT = {"id": 1, "user": {"login": "ekthayer", "type": "User"}, "body": "Wait.", "created_at": "2026-12-23T10:00:00Z"}

    OWN_RUN = {"event": "pull_request", "head_sha": HEAD, "head_branch": "ENG-1", "pull_requests": [{"number": 7}]}
    APPROVAL = {"id": 5, "state": "APPROVED", "commit_id": HEAD, "user": {"login": "extole-github-actions"}, "body": elza_bot.MARKER}
    OUTDATED_APPROVAL = {**APPROVAL, "commit_id": "b" * 40}

    def review(self, verdict="merge-floor", judge_run=None, comments=(), comments_after_review=None, reviews=(), review_result=None,
               validate="success", dry_run=False, login="app/extole-garry", merge_state="CLEAN", result=None, head_after_review=HEAD,
               body="", body_after_review=None):
        """The calls that changed something, and the text of the last comment posted."""
        changes, comment_reads = [], []
        judge_run = judge_run or self.OWN_RUN
        after = comments if comments_after_review is None else comments_after_review

        def fake_run(arguments, input_text=None):
            joined = " ".join(arguments)
            if arguments[0] == "git":
                return DIFF if "-U0" in arguments else PAGE if "--name-only" in arguments else "base"
            if arguments[0] == "runner":
                return ""
            if arguments[:3] == ["gh", "pr", "view"]:
                read = {**pull(login=login, is_bot=True, headRefName="ENG-1", body=body), "mergeStateStatus": merge_state}
                if arguments[-1] == "body":
                    return json.dumps({"body": body if body_after_review is None else body_after_review})
                return json.dumps({**read, "headRefOid": head_after_review} if arguments[-1] == "headRefOid" else read)
            if "graphql" in arguments:
                return json.dumps([{"data": {"repository": {"pullRequest": {"reviewThreads": {"nodes": []}}}}}])
            if arguments[:3] == ["gh", "pr", "merge"] or "PUT" in arguments or "PATCH" in arguments or "--input" in arguments or "-f" in arguments:
                changes.append(joined + (input_text or ""))
                return ""
            if "/actions/runs/" in joined:
                return json.dumps(judge_run)
            if "/statuses" in joined:
                return json.dumps([{"context": elza_bot.JUDGE_STATUS_CONTEXT, "state": "success"}])
            if "/check-runs" in joined:
                return json.dumps({"check_runs": [{"conclusion": validate}]})
            if "/comments" in joined:
                comment_reads.append(joined)
                return json.dumps(list(comments if len(comment_reads) == 1 else after))
            if "/reviews" in joined:
                return json.dumps(list(reviews))
            if "/commits" in joined:
                return json.dumps([])
            raise AssertionError(f"unexpected call: {joined}")

        arguments = argparse.Namespace(repo="extole/product-docs", judge_run="99", again=False, dry_run=dry_run, runner="runner")
        with tempfile.TemporaryDirectory() as directory, mock.patch.object(elza_bot, "run", fake_run), \
                mock.patch.object(elza_bot, "WORK_DIRECTORY", directory), mock.patch.object(elza_bot, "fetch_source", return_value=[]), \
                mock.patch.object(elza_bot, "read_review", return_value=review_result or review()), \
                mock.patch.object(elza_bot.time, "sleep"), mock.patch("builtins.print") as self.printed:
            elza_bot.review_one(arguments, {"number": 7, "head": HEAD, "verdict": verdict, **(result or {})}, "extole-github-actions")
        return changes

    def merges(self, changes):
        return [change for change in changes if change.startswith("gh pr merge")]

    def test_a_clean_merge_floor_pull_request_from_an_agent_is_approved_then_merged(self):
        changes = self.review()
        self.assertIn('"event": "APPROVE"', changes[0])
        self.assertTrue(changes[1].startswith("gh pr merge 7"))
        self.assertIn("**Approved.** Each claim is verified at its scope. Merged.", changes[2])
        self.assertEqual(len(changes), 3)

    def test_a_finding_or_a_red_check_merges_nothing(self):
        for blocked in ({"review_result": review(findings=[finding()])}, {"validate": "failure"}, {"review_result": review(approve=False)}):
            changes = self.review(**blocked)
            self.assertEqual(self.merges(changes), [])
            self.assertNotIn('"event": "APPROVE"', " ".join(changes))

    def test_a_person_who_comments_during_the_review_keeps_the_merge(self):
        changes = self.review(comments_after_review=[self.PERSON_COMMENT])
        self.assertEqual(self.merges(changes), [])
        self.assertIn("A person merges it, because a person has commented", changes[-1])

    def test_a_pull_request_with_the_line_is_approved_and_left_to_a_person(self):
        for bodies in ({"body": CURATOR_BODY}, {"body_after_review": CURATOR_BODY}, {"body": CURATOR_BODY, "body_after_review": ""}):
            with self.subTest(bodies):
                changes = self.review(**bodies)
                self.assertIn('"event": "APPROVE"', changes[0])
                self.assertEqual(self.merges(changes), [])
                self.assertIn("A person merges it, because its body has the line `Found by: catalog-curator`.", changes[-1])
                self.assertEqual(len(changes), 2)

    def test_a_dry_run_says_that_the_line_leaves_the_merge_to_a_person(self):
        for body, outcome in ((CURATOR_BODY, "A person merges it, because its body has the line"), ("", "elza-bot would merge it")):
            self.assertEqual(self.review(dry_run=True, body=body), [])
            self.assertIn(outcome, " ".join(str(call) for call in self.printed.call_args_list))

    def test_a_persons_pull_request_is_approved_and_not_merged(self):
        changes = self.review(login="app/mintlify")
        self.assertIn('"event": "APPROVE"', changes[0])
        self.assertEqual(self.merges(changes), [])

    def test_a_dry_run_changes_nothing(self):
        for verdict in ("merge-floor", "send-back"):
            self.assertEqual(self.review(verdict=verdict, dry_run=True, reviews=[self.APPROVAL]), [])

    def test_a_dry_run_of_the_judge_changes_nothing(self):
        for verdict in ("merge-floor", "send-back"):
            self.assertEqual(self.review(verdict=verdict, result={"dry_run": True}, reviews=[self.APPROVAL]), [])

    def test_a_commit_pushed_during_the_review_changes_nothing(self):
        self.assertEqual(self.review(head_after_review="b" * 40), [])

    def test_a_verdict_from_a_run_that_did_not_judge_this_commit_changes_nothing(self):
        for judge_run in ({**self.OWN_RUN, "head_sha": "b" * 40}, {**self.OWN_RUN, "pull_requests": []},
                          {**self.OWN_RUN, "pull_requests": [{"number": 7}, {"number": 8}]},
                          {"event": "workflow_dispatch", "head_sha": HEAD, "head_branch": "ENG-1"},
                          {"event": "push", "head_sha": HEAD, "head_branch": "main"}):
            self.assertEqual(self.review(judge_run=judge_run), [])

    def test_a_judge_run_started_on_main_counts_for_the_commit_it_names(self):
        for event in ("workflow_dispatch", "issue_comment"):
            with self.subTest(event):
                started_on_main = {"event": event, "head_sha": "b" * 40, "head_branch": "main"}
                self.assertEqual(len(self.merges(self.review(judge_run=started_on_main))), 1)
                self.assertIsNotNone(elza_bot.why_the_run_does_not_count(started_on_main, {"head": "c" * 40}, HEAD))
                self.assertIsNotNone(elza_bot.why_the_run_does_not_count(started_on_main, {}, HEAD))

    def test_a_pull_request_sent_back_after_an_approval_loses_it(self):
        changes = self.review(verdict="send-back", reviews=[self.APPROVAL])
        self.assertIn("/reviews/5/dismissals", changes[0])
        self.assertIn("no longer approves: the judge's verdict is now `send-back`", changes[1])
        self.assertIsNone(elza_bot.REVIEWED.search(changes[1]))
        self.assertEqual(self.review(verdict="send-back"), [])

    def test_an_approval_of_an_older_commit_goes_before_the_judge_finishes(self):
        waiting = {"source_check_pending": True}
        changes = self.review(result=waiting, reviews=[self.OUTDATED_APPROVAL])
        self.assertEqual(len(changes), 1)
        self.assertIn("/reviews/5/dismissals", changes[0])
        self.assertEqual(self.review(result=waiting, reviews=[self.APPROVAL]), [])

    def test_a_finding_dismisses_the_earlier_approval(self):
        changes = self.review(review_result=review(findings=[finding()]), reviews=[self.APPROVAL])
        self.assertTrue(any("/reviews/5/dismissals" in change for change in changes))

    def test_a_fix_is_pushed_to_an_agents_branch_only_after_the_agent_stopped(self):
        fixable = review(findings=[finding(suggestion="one\ntwo")])
        with mock.patch.object(elza_bot, "push_fixes", return_value="c" * 40) as push:
            self.review(review_result=fixable)
            push.assert_not_called()
            self.review(verdict="needs-human", result={"send_back_held_for_a_person": True}, review_result=fixable)
            push.assert_called_once()

    def test_a_second_look_at_an_approved_commit_merges_without_approving_again(self):
        changes = self.review(reviews=[self.APPROVAL])
        self.assertNotIn('"event": "APPROVE"', " ".join(changes))
        self.assertEqual(len(self.merges(changes)), 1)

    def test_adas_own_comment_does_not_count_as_a_persons(self):
        from_ada = {**self.PERSON_COMMENT, "user": {"login": "extole-ada", "type": "User"}}
        self.assertEqual(len(self.merges(self.review(login="app/extole-ada-lovelace", comments=[from_ada]))), 1)

    def test_only_a_settled_outcome_stops_the_next_look_at_the_commit(self):
        self.assertIsNotNone(elza_bot.REVIEWED.search(self.review()[-1]))
        self.assertIsNone(elza_bot.REVIEWED.search(self.review(merge_state="UNSTABLE")[-1]))
        self.assertIsNone(elza_bot.REVIEWED.search(self.review(validate=None)[-1]))


class CommentTests(unittest.TestCase):
    def render(self, review_result, result, blocked, fixes=(), fix_commit="", merge_outcome="", settled=True):
        return elza_bot.render_comment(review_result, result, pull(), ATTRIBUTION, "extole/product-docs", [], [], blocked, list(fixes), fix_commit, merge_outcome, settled)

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
