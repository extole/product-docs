"""Tests for reading whether the author's agent has stopped."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import agent_rounds
from agent_rounds import PersonPost

GARRY = "extole-garry[bot]"
ADA = "extole-ada"
ADA_APP = "extole-ada-lovelace[bot]"
CLAIM = "Claim `Rewards arrive in a day.`: partly (rewards)"
RUN_THE_AB = "F17: Run the reason A/B on the head commit `24af4ed6f66c` and post the result."


def at(hour):
    return f"2026-12-01T{hour:02d}:00:00Z"


def comment(login, hour, body):
    return {"user": {"login": login}, "created_at": at(hour), "body": body}


def garry_round(hour, asked):
    return comment(GARRY, hour, f"Done.\n<!-- garry:handled-through={at(hour)} -->\n<!-- garry:pr-review-round -->\n"
                                f"<!-- garry:pr-review-items={asked} -->\n<!-- garry -->")


def ada_round(hour, asked, login=ADA_APP):
    recorded = "" if asked is None else f"<!-- ada-review-asks={asked} -->"
    return comment(login, hour, f"On it.\n<!-- ada-automated-review -->\n{recorded}")


def rounds(comments, login=GARRY, posts=(), head_reviewed_at=""):
    return agent_rounds.from_comments(comments, list(posts), login, head_reviewed_at)


def asks(count):
    return "\n".join(f"- E{number}: Fix step {number}." for number in range(1, count + 1))


PAUSES = {
    GARRY: comment(GARRY, 9, "I am not starting another round.\n<!-- garry:pr-review-paused -->\n<!-- garry -->"),
    ADA: comment(ADA, 9, "I'm stopping here.\n\n<!-- ada-automated-review-paused -->"),
}
STALLED = comment(GARRY, 9, "Pausing automated rounds.\n<!-- garry:automated-stalled -->\n<!-- garry -->")


class PausedTests(unittest.TestCase):
    def test_a_pause_on_the_review_of_this_commit_stops_the_agent(self):
        for login, pause in (*PAUSES.items(), (GARRY, STALLED)):
            with self.subTest(pause["body"]):
                self.assertIn("it paused", rounds([pause], login, head_reviewed_at=at(8)).why_stopped(asks(1)))

    def test_an_agent_that_has_not_paused_is_working_whatever_its_rounds_say(self):
        self.assertIsNone(rounds([garry_round(hour, 3) for hour in range(1, 6)]).why_stopped(asks(3)))

    def test_after_a_pause_on_an_earlier_commit_the_asks_of_the_new_review_decide(self):
        for login, history in ((GARRY, [garry_round(1, 3), garry_round(2, 3)]), (ADA, [ada_round(1, 3), ada_round(2, 3)])):
            for head_reviewed_at in ("", at(10)):
                with self.subTest(login=login, head_reviewed_at=head_reviewed_at):
                    paused = rounds([*history, PAUSES[login]], login, head_reviewed_at=head_reviewed_at)
                    self.assertIsNotNone(paused.why_stopped(asks(3)))
                    self.assertIsNone(paused.why_stopped(asks(2)))

    def test_after_four_rounds_a_paused_agent_stays_stopped_however_few_asks_are_left(self):
        history = [garry_round(hour, 9 - hour) for hour in range(1, 5)]
        self.assertIsNone(rounds([*history[:3], PAUSES[GARRY]]).why_stopped(asks(1)))
        self.assertIsNotNone(rounds([*history, PAUSES[GARRY]]).why_stopped(asks(1)))

    def test_a_round_with_no_recorded_count_is_no_progress(self):
        paused = rounds([ada_round(1, None), ada_round(2, 3), PAUSES[ADA]], ADA)
        self.assertIsNone(paused.why_stopped(asks(2)))
        self.assertIsNotNone(paused.why_stopped(asks(3)))

    def test_a_round_or_a_person_after_the_pause_ends_it(self):
        person = PersonPost(at(10), "Go on.", is_review=False)
        self.assertIsNone(rounds([PAUSES[GARRY], garry_round(10, 2)], head_reviewed_at=at(8)).why_stopped(asks(2)))
        self.assertIsNone(rounds([PAUSES[GARRY]], posts=[person], head_reviewed_at=at(8)).why_stopped(asks(2)))

    def test_garry_counts_claim_lines_and_ada_counts_them_only_when_no_ask_has_a_label(self):
        unlabelled = f"- {RUN_THE_AB}\n- {CLAIM}"
        wording = "Wording the source check verified for this commit:\n\n- use \"Rewards arrive within a day.\" (verified in pluribus)"
        self.assertEqual(agent_rounds.asks_counted_by(agent_rounds.GARRY, f"{unlabelled}\n{asks(2)}\n\n{wording}"), 3)
        self.assertEqual(agent_rounds.asks_counted_by(agent_rounds.ADA, f"{unlabelled}\n{asks(2)}\n\n{wording}"), 2)
        self.assertEqual(agent_rounds.asks_counted_by(agent_rounds.ADA, f"{unlabelled}\n\n{wording}"), 3)
        self.assertEqual(agent_rounds.asks_counted_by(agent_rounds.GARRY, f"- {RUN_THE_AB}"), 0)

    def test_only_an_agent_author_has_rounds_and_only_its_own_comments_count(self):
        self.assertIsNone(rounds([garry_round(1, 3)], "josmolets"))
        self.assertEqual(rounds([garry_round(1, 3), PAUSES[GARRY]], ADA), agent_rounds.AgentRounds(agent=agent_rounds.ADA))
        self.assertEqual(rounds([ada_round(1, 3, ADA), ada_round(2, 3, ADA_APP)], ADA_APP).asked, [3, 3])


class RestartTests(unittest.TestCase):
    def test_a_round_that_a_person_started_clears_the_count(self):
        ada_for_a_person = comment(ADA_APP, 3, "Heard.\n<!-- ada-human-review -->")
        garry_for_a_person = comment(GARRY, 3, f"Done.\n<!-- garry:handled-through={at(3)} -->\n<!-- garry -->")
        self.assertEqual(rounds([ada_round(1, 3), ada_round(2, 3), ada_for_a_person, ada_round(4, 2)], ADA).asked, [2])
        self.assertEqual(rounds([garry_round(1, 3), garry_round(2, 3), garry_for_a_person]).asked, [])

    def test_any_comment_restarts_garry_and_ada_needs_her_name_or_a_review(self):
        plain = PersonPost(at(3), "Drop the second step.", is_review=False)
        named = PersonPost(at(3), "@extole-ada drop the second step.", is_review=False)
        another_login = PersonPost(at(3), "@extole-adam drop the second step.", is_review=False)
        reviewed = PersonPost(at(3), "Drop the second step.", is_review=True)
        garry = [garry_round(1, 3), garry_round(2, 3)]
        ada = [ada_round(1, 3), ada_round(2, 3)]
        self.assertEqual(rounds(garry, posts=[plain]).asked, [])
        self.assertEqual(rounds(ada, ADA, [named]).asked, [])
        self.assertEqual(rounds(ada, ADA, [reviewed]).asked, [])
        self.assertEqual(rounds(ada, ADA, [plain, another_login]).asked, [3, 3])
        self.assertIn("`@extole-ada`", rounds(ada, ADA).how_to_restart())


class JudgeRunsAgainOnAPauseTests(unittest.TestCase):
    WORKFLOW = " ".join((Path(__file__).resolve().parent.parent / ".github/workflows/pr-judge.yml").read_text().split())
    IS_A_PAUSE = (
        "(github.event.issue.pull_request && contains(fromJSON('["
        + ", ".join(f'"{account}"' for account in agent_rounds.AGENT_OF_ACCOUNT)
        + "]'), github.event.comment.user.login) && ("
        + " || ".join(f"contains(github.event.comment.body, '{marker}')"
                      for marker in (agent_rounds.GARRY_PAUSED, agent_rounds.GARRY_STALLED, agent_rounds.ADA_PAUSED))
        + "))"
    )

    def test_a_new_comment_starts_the_workflow(self):
        self.assertIn("issue_comment: types: [created]", self.WORKFLOW)

    def test_the_judge_runs_only_on_a_pause_comment_of_an_agent(self):
        self.assertIn(f"|| (github.event_name == 'issue_comment' && {self.IS_A_PAUSE}) || (github.event_name == 'pull_request' &&", self.WORKFLOW)

    def test_every_other_comment_has_a_concurrency_group_of_its_own(self):
        self.assertIn(f"github.event_name == 'issue_comment' && !{self.IS_A_PAUSE} && '-other-comment' || ''", self.WORKFLOW)

    def test_the_judge_reads_the_pull_request_that_the_comment_is_on(self):
        self.assertIn("PR: ${{ github.event.pull_request.number || github.event.issue.number || inputs.pull_request }}", self.WORKFLOW)
        self.assertIn('run-name: "judge ${{ github.event.pull_request.number || github.event.issue.number || inputs.pull_request }}"', self.WORKFLOW)
        self.assertIn("name: pr-judge-${{ github.event.pull_request.number || github.event.issue.number || inputs.pull_request }}", self.WORKFLOW)
        self.assertIn("group: >- pr-judge-${{ github.event.pull_request.number || github.event.issue.number || inputs.pull_request }}", self.WORKFLOW)


if __name__ == "__main__":
    unittest.main()
