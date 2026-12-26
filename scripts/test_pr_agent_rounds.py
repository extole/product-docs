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
    return [f"Fix step {number}." for number in range(count)]


class StoppedByRoundsTests(unittest.TestCase):
    def test_an_agent_stops_when_two_rounds_leave_no_fewer_asks_the_review_being_written_included(self):
        for login, history in ((GARRY, [garry_round(1, 3), garry_round(2, 3)]), (ADA, [ada_round(1, 3), ada_round(2, 3)])):
            with self.subTest(login):
                self.assertIn("2 of its rounds", rounds(history, login).why_stopped(asks(3)))
                self.assertIsNone(rounds(history, login).why_stopped(asks(2)))

    def test_one_round_without_progress_does_not_stop_an_agent(self):
        self.assertIsNone(rounds([garry_round(1, 2), garry_round(2, 4)]).why_stopped(asks(3)))

    def test_four_rounds_stop_an_agent_that_shrinks_every_time(self):
        history = [garry_round(hour, 9 - hour) for hour in range(1, 5)]
        self.assertIsNone(rounds(history[:3]).why_stopped(asks(1)))
        self.assertIn("4 rounds", rounds(history).why_stopped(asks(1)))

    def test_a_round_with_no_recorded_count_is_no_progress(self):
        self.assertIsNone(rounds([ada_round(1, None), ada_round(2, 3)], ADA).why_stopped(asks(2)))
        self.assertIsNotNone(rounds([ada_round(1, None), ada_round(2, 3)], ADA).why_stopped(asks(3)))

    def test_garry_counts_claim_lines_and_ada_counts_them_only_when_no_ask_has_a_label(self):
        items = [RUN_THE_AB, CLAIM, *asks(2)]
        self.assertEqual(agent_rounds.asks_counted_by(agent_rounds.GARRY, items), 3)
        self.assertEqual(agent_rounds.asks_counted_by(agent_rounds.ADA, items), 2)
        self.assertEqual(agent_rounds.asks_counted_by(agent_rounds.ADA, [RUN_THE_AB, CLAIM]), 2)
        self.assertEqual(agent_rounds.asks_counted_by(agent_rounds.GARRY, [RUN_THE_AB]), 0)

    def test_a_round_that_works_the_review_of_this_commit_is_not_counted_against_it(self):
        history = [garry_round(1, 3), garry_round(3, 3)]
        self.assertIsNone(rounds(history, head_reviewed_at=at(2)).why_stopped(asks(3)))
        self.assertIsNotNone(rounds(history, head_reviewed_at=at(4)).why_stopped(asks(3)))

    def test_only_an_agent_author_has_rounds_and_only_its_own_comments_count(self):
        self.assertIsNone(rounds([garry_round(1, 3)], "josmolets"))
        self.assertEqual(rounds([garry_round(1, 3), garry_round(2, 3)], ADA).asked, [])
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


class PausedTests(unittest.TestCase):
    PAUSES = (
        (GARRY, comment(GARRY, 3, "I am not starting another round.\n<!-- garry:pr-review-paused -->\n<!-- garry -->")),
        (GARRY, comment(GARRY, 3, "Pausing automated rounds.\n<!-- garry:automated-stalled -->\n<!-- garry -->")),
        (ADA_APP, comment(ADA, 3, "I'm stopping here.\n\n<!-- ada-automated-review-paused -->")),
    )

    def test_a_pause_on_the_review_of_this_commit_stops_the_agent(self):
        for login, pause in self.PAUSES:
            with self.subTest(pause["body"]):
                self.assertIn("it paused", rounds([pause], login, head_reviewed_at=at(2)).why_stopped(asks(1)))

    def test_a_pause_on_an_earlier_commit_leaves_the_decision_to_the_count(self):
        for login, pause in self.PAUSES:
            with self.subTest(pause["body"]):
                self.assertIsNone(rounds([pause], login).why_stopped(asks(1)))
                self.assertIsNone(rounds([pause], login, head_reviewed_at=at(4)).why_stopped(asks(1)))

    def test_a_round_or_a_person_after_the_pause_ends_it(self):
        pause = self.PAUSES[0][1]
        person = PersonPost(at(4), "Go on.", is_review=False)
        self.assertFalse(rounds([pause, garry_round(4, 2)], head_reviewed_at=at(2)).paused)
        self.assertFalse(rounds([pause], posts=[person], head_reviewed_at=at(2)).paused)


if __name__ == "__main__":
    unittest.main()
