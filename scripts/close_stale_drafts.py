"""Close each draft pull request that has had no activity for 14 days, with a note to its author.

Activity is GitHub's `updated_at`: a push, a comment, a review, a label or an edit. A closed pull
request keeps its branch, so its author reopens it to carry on.
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from datetime import datetime, timedelta, timezone
from typing import Any

import pr_floor

INACTIVE_DAYS_BEFORE_CLOSE = 14
PULLS_PER_PAGE = 100


def open_pulls(repo: str) -> list[dict[str, Any]]:
    pulls: list[dict[str, Any]] = []
    page = 1
    while True:
        batch = gh_json(["api", f"repos/{repo}/pulls?state=open&per_page={PULLS_PER_PAGE}&page={page}"])
        pulls.extend(batch)
        if len(batch) < PULLS_PER_PAGE:
            return pulls
        page += 1


def gh_json(arguments: list[str]) -> Any:
    return json.loads(gh(arguments))


def gh(arguments: list[str]) -> str:
    return pr_floor.run(["gh"] + arguments, check=True).stdout


def stale_drafts(pulls: list[dict[str, Any]], now: datetime) -> list[dict[str, Any]]:
    cutoff = now - timedelta(days=INACTIVE_DAYS_BEFORE_CLOSE)
    return [pull for pull in pulls if pull["draft"] and last_activity(pull) <= cutoff]


def last_activity(pull: dict[str, Any]) -> datetime:
    return datetime.fromisoformat(pull["updated_at"].replace("Z", "+00:00"))


def closing_note(pull: dict[str, Any]) -> str:
    return (
        f"@{pull['user']['login']}, this draft pull request has had no activity for "
        f"{INACTIVE_DAYS_BEFORE_CLOSE} days, so it was closed automatically. "
        f"The branch `{pull['head']['ref']}` is kept. "
        "Reopen the pull request when you pick the work up again."
    )


def close_with_note(repo: str, pull: dict[str, Any]) -> None:
    number = pull["number"]
    gh(["api", "-X", "POST", f"repos/{repo}/issues/{number}/comments", "-f", f"body={closing_note(pull)}"])
    gh(["api", "-X", "PATCH", f"repos/{repo}/pulls/{number}", "-f", "state=closed"])


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", required=True, help="owner/name")
    parser.add_argument("--dry-run", action="store_true", help="list the drafts that would close; change nothing")
    arguments = parser.parse_args()

    try:
        for pull in stale_drafts(open_pulls(arguments.repo), datetime.now(timezone.utc)):
            print(f"{'would close' if arguments.dry_run else 'closing'} #{pull['number']} "
                  f"by {pull['user']['login']}, last activity {pull['updated_at']}")
            if not arguments.dry_run:
                close_with_note(arguments.repo, pull)
    except subprocess.CalledProcessError as error:
        print(f"gh failed: {' '.join(error.cmd)}\n{error.stderr}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
