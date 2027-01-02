# elza-bot

elza-bot answers the docs judge on a pull request, the way the docs owner would. It is separate
from the [judge](../pr-judge/RUBRIC.md), which sorts the pull request and gives the verdict.

| File | What it is |
|------|------------|
| [`elza-bot.md`](elza-bot.md) | The rules: how to answer each reserved question, decide open asks, review, and approve |
| [`elza-bot.schema.json`](elza-bot.schema.json) | The shape of one review |
| [`scripts/elza_bot.py`](../../scripts/elza_bot.py) | Decides when to review, runs the review, and posts it |
| [`scripts/elza-bot-runner`](../../scripts/elza-bot-runner) | Runs the Claude Code CLI with read-only tools |
| [`.github/workflows/elza-bot.yml`](../../.github/workflows/elza-bot.yml) | Runs after each `pr-judge` run, from `main` |

## When it runs

- **A person's pull request:** after every verdict, once per commit and verdict. A pull request
  that Mintlify's agent opens for a person counts as a person's.
- **Ada's or Garry's pull request:** when the verdict is `merge-floor`, or when the judge reports that the
  agent has stopped.
- **Never:** a draft, a fork, another bot's pull request, a pull request the judge does not judge,
  or a commit the judge or the source check has not finished with.

## What it posts

- One comment, which each run replaces. It holds the answer to the judge, a decision for each open
  ask, and one line for the docs owner when elza-bot hands a question over.
- A commit on the pull request's branch for each page with a finding it can fix: a rewrite that
  cuts or narrows a claim, a link to a page on `main`, wording the source check verified, or a
  deletion. The commit message starts with `elza-bot: `. It pushes at most 2 such rounds after a
  person last commented, and only to `.mdx` pages.
  An agent that is still working gets a review thread instead, so that two of them do not push to one
  branch.
- A review thread for each other finding, at most 15 on one pull request, the most severe first. Each run
  is shown the earlier threads and their replies, and raises none of them again.
- An approving review, only when the verdict is `merge-floor`, the `docs judge verdict` status and
  `validate` are green, no review thread is open, and the review has no finding and hands nothing
  over. It never approves a pull request that holds one of its own fixes, or a change to `.github/`, `scripts/`, `.agents/` or the standards. When a
  later commit fails one of these, the run dismisses the approval.

## What it merges

After it approves Ada's or Garry's pull request, it reads GitHub's merge state and does one thing:

- **`CLEAN`:** it squash-merges the commit it reviewed. The merge publishes docs.extole.com.
- **`BEHIND`:** it updates the branch from `main`. The judge and elza-bot read the new commit, and it
  merges on that run. After 5 updates it leaves the merge to a person.
- **Any other state:** it merges nothing, and its comment names the state. A red check that is not
  required, such as `new findings`, makes the state `UNSTABLE`.

When GitHub refuses the merge or the state is not ready, a person merges it. If the judge runs again on
that commit first, elza-bot tries again. elza-bot withdraws its approval of an agent's pull request when
the judge finishes a run on a newer commit, or sends it back.

It leaves the merge to a person when a person has commented on the pull request or reviewed it. It looks
again just before it merges. A commit that a person pushes does not stop the merge, and neither does a
comment from Ada's or elza-bot's account. To keep one pull request from merging, comment on it. To stop
every merge, disable the **elza-bot** workflow in Actions.

It also leaves the merge to a person when the body has the line `Found by: catalog-curator`. It still reviews
such a pull request and can approve it, and its comment gives the line as the reason.

It reads pluribus, creative and showtime, cloned with the same token, and never quotes them, because this
repository is public. A fix is pushed with the same token, so that account needs write access.

It posts as the account of the `EXTOLE_GITHUB_PAT` secret. The judge does not count its posts as
a person's comment.

## Run it by hand

Run **elza-bot** from Actions with the id of a `pr-judge` run. Tick **dry_run** to print the
comment and the threads in the log. It posts and merges nothing.

Locally, with `gh`, `claude` and the judge's `pr-judge-results.json` artifact:

```bash
python3 scripts/elza_bot.py --repo extole/product-docs --results pr-judge-results.json --judge-run <run id> --dry-run
```
