---
name: reviewing-a-docs-pull-request
description: Must be read before reviewing a pull request in this repo, before approving or merging one, and before folding two pull requests that change the same page into one.
---

# Reviewing a docs pull request

A merge to `main` publishes to customers and to the AI assistants, so a review here decides what both will read as true. `tech`'s [`review-pr`](../../../../../.agents/skills/review-pr/SKILL.md) owns how a review is run and posted. This skill adds what a docs review reads, in the order that finds the most.

## Read what the automation already found

1. Read the **`docs judge verdict`** status and the judge's comment. [`RUBRIC.md`](../../pr-judge/RUBRIC.md) defines the verdicts, the floor checks and the judgment questions. Do not repeat a finding the judge already posted. Check that the author acted on it.
2. Read the source check's comment. It gives each product claim a status. A claim it marks `verified` can still be wider than its evidence. Checking each claim's scope is still yours.
3. Read `validate` and `new findings`, as [`AGENTS.md`](../../../AGENTS.md) » Merging says.
4. A draft has no judge comment. Review it on request, and say in the review that the judge has not read it.

## Read the change as the reader

Open each changed page on the preview, not only the diff. [`mintlify-branch-preview`](../mintlify-branch-preview/SKILL.md) says how to reach it. On `merge-floor`, read the claims for scope. On `needs-human`, answer the judge's question. Answer the full list below, in this order, when a person asks for a full review or the judge did not run.

1. **Is each claim true at the scope the sentence states?** A claim can be true for one case and written for all cases. For each sentence that says what the product does, ask which programs, versions, settings and inputs it covers, and whether the evidence covers the same ones. Look for the default setup, the empty value, and the second item when the sentence describes one.
2. **Does the reader's account have this today?** Check that the feature is released. Check whether an account that installed the component earlier has the setting or behavior, or only a new install does. A page about a feature that is not live waits for the release: say so in the review.
3. **Does another page already say this?** Search the corpus for each rule, setting and event the change names. The rubric's question on a second home for a fact says what to ask for.
4. **Did the change edit the sentence that was wrong?** Read the whole page at the head, not only the added lines, and include text carried over from the page's older version.
5. **Is it in the right tab and group?** Run the tests in [`product-docs-placement`](../product-docs-placement/SKILL.md).
6. **Does it meet [`.mintlify/AGENTS.md`](../../../.mintlify/AGENTS.md)?** This includes how deep the page goes and whether each step states the condition it needs. Suggest the exact wording for a terminology or style fix. Do not only name the rule.

## Check a claim against source, and keep the source private

Settle a claim from the platform's source or from a read of a test account, as [`product-docs-authoring`](../product-docs-authoring/SKILL.md) » Checking claims before you push says.

This repository is public, and so is every comment on it. In a review comment:

- Say what the product does, and give the wording the page can use.
- Name the repository that settles it, such as "checked against pluribus".
- Do not write a source path, a class, method or file name, or a quote from source. Put those in your report to the person you review for.
- If you could not settle a claim, say so, and say what would settle it.

## Write the comment so the author can act once

- Comment on the line. Use a GitHub suggestion block when you can give the replacement text.
- Start with the defect in two or three words when it helps, such as "Too wide." or "Not live yet.", then the fact, then the suggested wording.
- Ask for one thing in each comment.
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

An agent does not approve or merge. It reports to the person who merges that:

- [`AGENTS.md`](../../../AGENTS.md) » Merging holds.
- `tech`'s `pr-comment-merge-policy` » When the PR looks ready for a human holds.
- Every link in the **Preview** section answers `200`.
