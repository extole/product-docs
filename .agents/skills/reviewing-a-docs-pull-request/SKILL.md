---
name: reviewing-a-docs-pull-request
description: Must be read before reviewing a pull request in this repo for a person, before approving or merging one, and before folding two pull requests that change the same page into one.
---

# Reviewing a docs pull request

A merge to `main` publishes to customers and to the AI assistants, so a review here decides what both will read as true. `tech`'s [`review-pr`](../../../../../.agents/skills/review-pr/SKILL.md) owns how a review is run and posted. This skill adds what a docs review reads, in the order that finds the most.

## Read what the automation already found

1. Read the **`docs judge verdict`** status and the judge's comment. [`RUBRIC.md`](../../pr-judge/RUBRIC.md) defines the verdicts, the floor checks F1 to F17 and the judgment questions J1 to J9. Do not repeat a finding the judge already posted. Check that the author acted on it.
2. Read the source check's comment. It gives each product claim a status. A claim it marks `verified` is checked for truth, not for scope: step 3 below is still yours.
3. Read `validate` and `new findings`. A red `new findings` with "New ... finding" annotations is a defect in the change.
4. A draft has no judge comment. Review it on request, and say in the review that the judge has not read it.

## Read the change as the reader

Open each changed page on the preview, not only the diff. [`mintlify-branch-preview`](../mintlify-branch-preview/SKILL.md) says how to reach it. Then answer these, in this order. The first three find most of what reviewers send back.

1. **Is each claim true at the scope the sentence states?** A claim can be true for one case and written for all cases. For each sentence that says what the product does, ask which programs, versions, settings and inputs it covers, and whether the evidence covers the same ones. Look for the default setup, the empty value, and the second item when the sentence describes one.
2. **Does the reader's account have this today?** Check that the feature is released. Check whether an account that installed the component earlier has the setting or behavior, or only a new install does. A page about a feature that is not live waits for the release: say so in the review.
3. **Does another page already say this?** Search the corpus for each rule, setting and event the change names. A fact has one home. If the change states it a second time, ask for an edit to the first page and a link.
4. **Did the change edit the sentence that was wrong?** A new section beside a wrong sentence leaves the wrong sentence live. Read the whole page at the head, not only the added lines, and include text carried over from the page's older version.
5. **Is the page as deep as its reader needs?** Flag an internal mechanism, a stored name the reader never sees, a copy of the API Reference parameter list, and a concept page that opens with requests.
6. **Does each step say what it needs and all that it does?** Flag a step that works only under a condition the page does not state, and a step that sends something to real people or cannot be undone and does not say so.
7. **Is it in the right tab and group?** Run the tests in [`product-docs-placement`](../product-docs-placement/SKILL.md).
8. **Does it meet [`.mintlify/AGENTS.md`](../../../.mintlify/AGENTS.md)?** Suggest the exact wording for a terminology or style fix. Do not only name the rule.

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
- Give the reason a reader would care about, not the rule number.
- The person you review for submits the verdict. Leave the review pending for them, as `review-pr` says.

## When two pull requests change the same page

The judge marks this `consolidate`. To fold them:

1. Pick the pull request that stays: the older one, unless the newer one already holds most of the final text.
2. Bring the other one's change into that branch as a commit, and rewrite the two additions as one. Do not stack one section on the other.
3. Check the merged text against both sets of review comments. A fix made on one branch must survive.
4. On the pull request that closes, comment with a link to the one that stays. Write `Folded into <link>`, with no closing keyword before the link.
5. The author of the closed pull request, or the person you work for, closes it. Do not close another author's pull request without their word.

## Before a merge

- `validate` is green, and the branch is up to date with `main`.
- **`docs judge verdict`** is green on the latest commit. On `needs-human`, the question in the judge's comment has an answer on the pull request.
- Every link in the **Preview** section answers `200`.
- Each review thread has a reply.

An agent does not approve or merge. It reports these four to the person who does.

## Scenarios

- **A one-fact addition from an automated agent.** The judge says `merge-floor`. The reviewer checks the scope of the one claim, finds it true only when a setting keeps its default, and suggests the narrower sentence.
- **A new partner page for an integration that is in review.** Each claim matches the source of the unmerged integration. The review says to hold the page until the integration is released, and lists the three claims to check again then.
- **Two agents add a section on the same rule to two pages.** The reviewer folds both into the page that owns the rule, and the other page links to it.
- **A claim the reviewer cannot settle.** The comment says which claim, that no source read settles it, and that a read of a test account would.
