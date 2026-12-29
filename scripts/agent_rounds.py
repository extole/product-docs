"""Read whether a pull request's author agent has stopped working automated reviews (RUBRIC v2, step 7).

Ada and Garry each stop after two rounds that the next review met with no fewer asks, or after four
rounds, and post a pause marker. pr-judge.yml runs the judge again on that comment, so a pause on the
commit being judged settles it.

An agent decides again at each new review, and it does not post its marker a second time. So after a
pause on an earlier commit, the judge counts the rounds that the agent recorded, the way the agent
does, with the review it is about to post as the last one.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

GARRY = "Garry"
ADA = "Ada"
AGENT_OF_ACCOUNT = {
    "extole-garry[bot]": GARRY,
    "extole-ada": ADA,
    "extole-ada-lovelace[bot]": ADA,
}
MAXIMUM_ROUNDS_WITHOUT_PROGRESS = 2
MAXIMUM_ROUNDS = 4

GARRY_ROUND = re.compile(r"<!--\s*garry:handled-through=")
GARRY_AUTOMATED_ROUND = "<!-- garry:pr-review-round -->"
GARRY_ASKED = re.compile(r"<!--\s*garry:pr-review-items=(\d+)\s*-->")
GARRY_PAUSED = "<!-- garry:pr-review-paused -->"
GARRY_STALLED = "<!-- garry:automated-stalled -->"
ADA_PERSON_ROUND = "<!-- ada-human-review -->"
ADA_AUTOMATED_ROUND = "<!-- ada-automated-review -->"
ADA_ASKED = re.compile(r"<!--\s*ada-review-asks=(\d+)\s*-->")
ADA_PAUSED = "<!-- ada-automated-review-paused -->"
LABELLED_ASK = re.compile(r"^- (E\d+):", re.MULTILINE)
CLAIM_LINE = re.compile(r"^- Claim `", re.MULTILINE)
LIST_LINE = re.compile(r"^- ", re.MULTILINE)
NAMES_ADA = re.compile(r"@extole-ada(?![A-Za-z0-9-])", re.IGNORECASE)


@dataclass
class PersonPost:
    at: str
    body: str
    is_review: bool


@dataclass
class AgentRounds:
    agent: str
    asked: list[int | None] = field(default_factory=list)
    paused: bool = False
    paused_on_this_commit: bool = False

    def why_stopped(self, review_body: str) -> str | None:
        """Why the agent works no further round after the send-back review `review_body`, or None when it does."""
        if self.paused_on_this_commit or (self.paused and self.would_pause_again(review_body)):
            return "it posted that it paused, and no person has restarted it since"
        return None

    def would_pause_again(self, review_body: str) -> bool:
        stalled = rounds_without_progress(self.asked, asks_counted_by(self.agent, review_body))
        return stalled >= MAXIMUM_ROUNDS_WITHOUT_PROGRESS or len(self.asked) >= MAXIMUM_ROUNDS

    def how_to_restart(self) -> str:
        return "name `@extole-ada` in a comment" if self.agent == ADA else "comment on the pull request"


def from_comments(comments: list[dict], person_posts: list[PersonPost], login: str, head_reviewed_at: str) -> AgentRounds | None:
    """The author agent's rounds since a person last restarted it, or None when no agent is the author.

    `head_reviewed_at` is when the judge first sent the head commit back, or "" when it has not.
    """
    agent = AGENT_OF_ACCOUNT.get(login)
    if agent is None:
        return None
    restarted_at = max((post.at for post in person_posts if restarts(agent, post)), default="")
    rounds = AgentRounds(agent=agent)
    for comment in sorted(comments, key=lambda comment: comment.get("created_at") or ""):
        at, body = comment.get("created_at") or "", comment.get("body") or ""
        if at <= restarted_at or AGENT_OF_ACCOUNT.get((comment.get("user") or {}).get("login")) != agent:
            continue
        if says_it_paused(agent, body):
            rounds.paused = True
            rounds.paused_on_this_commit = bool(head_reviewed_at) and at > head_reviewed_at
        elif starts_with_a_person(agent, body):
            rounds = AgentRounds(agent=agent)
        elif is_automated_round(agent, body):
            rounds.paused = rounds.paused_on_this_commit = False
            rounds.asked.append(recorded_asks(agent, body))
    return rounds


def restarts(agent: str, post: PersonPost) -> bool:
    return agent == GARRY or post.is_review or bool(NAMES_ADA.search(post.body))


def says_it_paused(agent: str, body: str) -> bool:
    if agent == ADA:
        return ADA_PAUSED in body
    return GARRY_PAUSED in body or GARRY_STALLED in body


def starts_with_a_person(agent: str, body: str) -> bool:
    if agent == ADA:
        return ADA_PERSON_ROUND in body
    return bool(GARRY_ROUND.search(body)) and GARRY_AUTOMATED_ROUND not in body


def is_automated_round(agent: str, body: str) -> bool:
    if agent == ADA:
        return ADA_AUTOMATED_ROUND in body
    return bool(GARRY_ROUND.search(body)) and GARRY_AUTOMATED_ROUND in body


def recorded_asks(agent: str, body: str) -> int | None:
    recorded = (ADA_ASKED if agent == ADA else GARRY_ASKED).search(body)
    return int(recorded.group(1)) if recorded else None


def asks_counted_by(agent: str, review_body: str) -> int | None:
    """How many asks the agent counts in a send-back review: Garry adds each claim line, Ada takes every line when no ask has a label."""
    labelled = len(set(LABELLED_ASK.findall(review_body)))
    if agent == GARRY:
        return labelled + len(CLAIM_LINE.findall(review_body))
    return labelled or len(LIST_LINE.findall(review_body)) or None


def rounds_without_progress(asked: list[int | None], asked_now: int | None) -> int:
    """How many rounds the next review met with no fewer asks. An unknown count is no progress."""
    return sum(
        before is None or after is None or after >= before
        for before, after in zip(asked, [*asked[1:], asked_now])
    )
