"""Read whether a pull request's author agent has stopped working automated reviews (RUBRIC v2, step 7).

Ada and Garry each record every review round that no person started in a comment of their own, with
the number of asks the review had. Each stops after two rounds that the next review met with no
fewer asks, or after four rounds. An agent says that it paused only once it has read the review, and
nothing runs the judge again at that point. So the judge counts the recorded rounds the same way,
the review it is about to post included. An agent counts again at each new review, so a pause holds
only for the commit it was posted on.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

import earlier_asks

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

    def why_stopped(self, items: list[str]) -> str | None:
        """Why the agent works no further round when the judge asks for `items` now, or None when it does."""
        if self.paused:
            return "it posted that it paused, and no person has restarted it since"
        if len(self.asked) >= MAXIMUM_ROUNDS:
            return f"it has worked {len(self.asked)} rounds since a person last restarted it"
        stalled = rounds_without_progress(self.asked, asks_counted_by(self.agent, items))
        if stalled >= MAXIMUM_ROUNDS_WITHOUT_PROGRESS:
            return f"{stalled} of its rounds since a person last restarted it left no fewer asks"
        return None

    def how_to_restart(self) -> str:
        return "name `@extole-ada` in a comment" if self.agent == ADA else "comment on the pull request"


def from_comments(comments: list[dict], person_posts: list[PersonPost], login: str, head_reviewed_at: str) -> AgentRounds | None:
    """The author agent's rounds since a person last restarted it, or None when no agent is the author.

    `head_reviewed_at` is when the judge first sent the head commit back, or "". A round after it works
    that same review, so the review now being written does not follow it.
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
        on_the_head_review = bool(head_reviewed_at) and at > head_reviewed_at
        if says_it_paused(agent, body):
            rounds.paused = on_the_head_review
        elif starts_with_a_person(agent, body):
            rounds = AgentRounds(agent=agent)
        elif is_automated_round(agent, body):
            rounds.paused = False
            if not on_the_head_review:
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


def asks_counted_by(agent: str, items: list[str]) -> int | None:
    """How many asks the agent counts in a review of `items`: Garry adds each claim line, Ada only when no ask has a label."""
    labelled = sum(earlier_asks.is_ask(item) for item in items)
    if agent == GARRY:
        return labelled + sum(bool(earlier_asks.SOURCE_CHECK_ITEM.match(item)) for item in items)
    return labelled or len(items) or None


def rounds_without_progress(asked: list[int | None], asked_now: int | None) -> int:
    """How many rounds the next review met with no fewer asks. An unknown count is no progress."""
    return sum(
        before is None or after is None or after >= before
        for before, after in zip(asked, [*asked[1:], asked_now])
    )
