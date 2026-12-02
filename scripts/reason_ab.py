"""Read the blind reason A/B result on a pull request (RUBRIC v2, F17).

The pull request's author runs the A/B and posts one comment, updated in place on a rerun, that
carries the marker below. It replays the rated conversation without and with the change and grades
each answer against criteria written before the change. The judge reads it as a test the author
ran: it informs the verdict and never decides it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import datetime

MARKER = "<!-- garry-reason-ab -->"
OUTCOME = re.compile(r"^reason-ab: (?P<outcome>[a-z-]+)[ \t]*$", re.MULTILINE)
MISMATCH_LINE = re.compile(r"^reason-mismatch:", re.MULTILINE)
OLDER_MISMATCH_OUTCOME = "reason-mismatch"
DIRECTION = re.compile(
    r"Criteria met across runs: A (?P<a_met>\d+)/(?P<a_checked>\d+), B (?P<b_met>\d+)/(?P<b_checked>\d+)\. "
    r"Pairs agreed in both orders: B (?P<b_wins>\d+), A (?P<a_wins>\d+), tie (?P<ties>\d+), of (?P<pairs>\d+)\."
)
EXTENDED = re.compile(r"^Extended from \d+ to \d+ runs per arm", re.MULTILINE)
GITHUB_APP_AUTHOR_PREFIX = "app/"
FACT_LABEL = "REASON A/B (F17, informs only, never decides the verdict)"
COMMENT_LABEL = "**Reason A/B** (F17, informs only)"


@dataclass
class ReasonAb:
    outcome: str | None
    reason_mismatch: bool
    criteria: dict[str, tuple[int, int]] | None
    agreed_pairs: dict[str, int] | None
    extended: bool
    posted_by: str
    updated_at: str
    posted_by_author: bool
    head_committed_at: str


def _time(iso_time: str) -> datetime:
    return datetime.fromisoformat(iso_time.replace("Z", "+00:00"))


def _minute(iso_time: str) -> str:
    return _time(iso_time).strftime("%Y-%m-%dT%H:%MZ")


def github_login(author_login: str) -> str:
    if author_login.startswith(GITHUB_APP_AUTHOR_PREFIX):
        return f"{author_login.removeprefix(GITHUB_APP_AUTHOR_PREFIX)}[bot]"
    return author_login


def newest_comment(comments: list[dict]) -> dict | None:
    marked = [comment for comment in comments if MARKER in (comment.get("body") or "")]
    return max(marked, key=lambda comment: _time(comment["updated_at"]), default=None)


def from_comments(comments: list[dict], author_login: str, head_committed_at: str) -> ReasonAb | None:
    comment = newest_comment(comments)
    if comment is None:
        return None
    body = comment.get("body") or ""
    outcome = OUTCOME.search(body)
    outcome_name = outcome.group("outcome") if outcome else None
    direction = DIRECTION.search(body)
    tally = {key: int(value) for key, value in direction.groupdict().items()} if direction else None
    posted_by = (comment.get("user") or {}).get("login", "unknown")
    return ReasonAb(
        outcome=outcome_name,
        reason_mismatch=bool(MISMATCH_LINE.search(body)) or outcome_name == OLDER_MISMATCH_OUTCOME,
        criteria={"A": (tally["a_met"], tally["a_checked"]), "B": (tally["b_met"], tally["b_checked"])} if tally else None,
        agreed_pairs={"B": tally["b_wins"], "A": tally["a_wins"], "tie": tally["ties"], "of": tally["pairs"]} if tally else None,
        extended=bool(EXTENDED.search(body)),
        posted_by=posted_by,
        updated_at=comment["updated_at"],
        posted_by_author=posted_by == github_login(author_login),
        head_committed_at=head_committed_at,
    )


def freshness(result: ReasonAb) -> str:
    if _time(result.updated_at) >= _time(result.head_committed_at):
        return "after the head commit"
    return f"STALE: posted before the head commit ({_minute(result.head_committed_at)}), so it graded other code"


def describe(result: ReasonAb | None) -> str:
    if result is None:
        return "none posted"
    parts = [result.outcome or "no reason-ab: line"]
    if result.reason_mismatch:
        parts.append("reason-mismatch: the criteria test the transcript's defect, not the rater's stated reason")
    if result.criteria and result.agreed_pairs:
        (a_met, a_checked), (b_met, b_checked) = result.criteria["A"], result.criteria["B"]
        pairs = result.agreed_pairs
        parts.append(f"criteria A {a_met}/{a_checked}, B {b_met}/{b_checked}")
        parts.append(f"agreed pairs B {pairs['B']}, A {pairs['A']}, tie {pairs['tie']} of {pairs['of']}")
    if result.extended:
        parts.append("extended to more runs per arm")
    poster = "the pull request's author" if result.posted_by_author else "not the pull request's author"
    parts.append(f"posted by {result.posted_by} ({poster}) {_minute(result.updated_at)}, {freshness(result)}")
    return "; ".join(parts)


def render_context(result: ReasonAb | None) -> str:
    return f"{FACT_LABEL}: {describe(result)}"


def comment_line(result: ReasonAb | None) -> str | None:
    return f"{COMMENT_LABEL}: {describe(result)}" if result else None
