---
name: reviewing-a-docs-pull-request
description: Must be read before reviewing a pull request in this repo, before approving or merging one, and before folding two pull requests that change the same page into one.
---

# Reviewing a docs pull request

A merge to `main` publishes to customers and to the AI assistants, so a review here decides what both will read as true. `tech`'s [`review-pr`](../../../../../.agents/skills/review-pr/SKILL.md) owns how a review is run and posted. [`elza-bot.md`](../../pr-review/elza-bot.md) owns the review rules for this repo: it is what the automated reviewer applies after the judge. This skill is for an agent that reviews in a session, for a person.

## Read what the automation already found

1. Read the **`docs judge verdict`** status and the judge's comment. [`RUBRIC.md`](../../pr-judge/RUBRIC.md) defines the verdicts, the floor checks and the judgment questions.
2. Read the source check's comment. A claim it marks `verified` can still be wider than its evidence. Checking each claim's scope is still yours.
3. Read elza-bot's comment and its review threads, when it ran. [`README.md`](../../pr-review/README.md) says when it runs and what it posts.
4. Read `validate` and `new findings`, as [`AGENTS.md`](../../../AGENTS.md) » Merging says.
5. Do not repeat a finding that one of these already posted. Check that the author acted on it.
6. A draft has no judge comment and no elza-bot review. Review it on request, and say in the review that neither has read it.

## Review the change

Open each changed page on the preview, not only the diff. [`mintlify-branch-preview`](../mintlify-branch-preview/SKILL.md) says how to reach it. Read each changed page whole at the head, and include text carried over from the page's older version.

Apply `elza-bot.md` » Review rules, and name a finding by its rule there. Then run the tests in [`product-docs-placement`](../product-docs-placement/SKILL.md), and check the page against [`.mintlify/AGENTS.md`](../../../.mintlify/AGENTS.md).

On `merge-floor`, read the claims for scope. On `needs-human`, answer the judge's question. Do the full review when a person asks for one, or when the judge did not run.

## Write the comment

- This repository is public. `elza-bot.md` » Write says what a comment may say about a private repository. Put a source path, a symbol or a quote in your report to the person you review for, and not in a comment.
- If you could not settle a claim, say so, and say what would settle it.
- Comment on the line, and ask for one thing in each comment. Use a GitHub suggestion block only for wording that `elza-bot.md` » Write allows as a suggestion.
- Give the reason a reader would care about, and name the section of `.mintlify/AGENTS.md` it comes from. Leave out the rubric's check ids.

## When two pull requests change the same page

The judge marks this `consolidate`. To fold them:

1. Pick the pull request that stays: the one that already holds most of the final text.
2. Push only to a branch that is yours or that the person you work for owns. Otherwise ask its author to fold, and stop here.
3. Bring the other one's change into that branch as a commit, and rewrite the two additions as one. Do not stack one section on the other.
4. Check the merged text against both sets of review comments. A fix made on one branch must survive.
5. On the pull request that closes, comment with a link to the one that stays. Write `Folded into <link>`, with no closing keyword before the link. Open the comment with the attribution line that `tech`'s [`pr-comment-merge-policy`](../../../../../.agents/skills/pr-comment-merge-policy/SKILL.md) defines.
6. The author of the closed pull request, or the person you work for, closes it. Do not close another author's pull request without their word.

## Before a merge

An agent in a session does not approve or merge. It reports to the person who merges that:

- [`AGENTS.md`](../../../AGENTS.md) » Merging holds.
- `tech`'s `pr-comment-merge-policy` » When the PR looks ready for a human holds.
- Every link in the **Preview** section answers `200`.
