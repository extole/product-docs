---
name: sweeping-the-corpus
description: Must be read before making one change on many pages, such as a term, a spelling, a contact line, a component or a rendering repair, and before correcting a fact that more than one page states.
---

# Sweeping the corpus

A sweep applies one rule to every page it holds for. Its two failures are a page it missed and a line it changed that the rule does not cover. Both come from a search that was read as a list of edits. This skill keeps the search, the exceptions and the edits apart.

[`.mintlify/AGENTS.md`](../../../.mintlify/AGENTS.md) scopes most standards to "the text you write or rewrite". A sweep is the one task that changes older text, so do one only when the sweep is the task.

## State the rule first

Write one sentence that says what changes to what, and why. "Every `Javascript` in prose becomes `JavaScript`" is a rule. "Clean up the SDK pages" is not.

If the rule is one of the **Open decisions** in `.mintlify/AGENTS.md`, stop. The docs owner decides those, and a sweep would pick a side.

## List every hit before you edit one

1. Search for the pattern, and for each other form it takes: another case, a plural, a hyphen, a line break in the middle, the same words inside a component attribute.

   ```bash
   git grep -n -i -E '<pattern>' -- guides product technical news runbooks index.mdx
   ```

2. Count the hits and the pages. Keep both numbers for the pull request.
3. Search for the same thing outside prose: frontmatter `title` and `description`, `docs.json` group names, image `alt` text and captions, and `.mintlify/skills/`.
4. For a defect that shows only on the rendered page, count it on the rendered site. [`mintlify-branch-preview`](../mintlify-branch-preview/SKILL.md) gives the sweep over the dev server and the three ways it reports a false zero.

## Sort the hits

Put each hit in one of three groups before you change anything.

- **Change.** The rule covers it.
- **Leave: a literal.** An event name, a schema field, an API identifier, a code sample, a URL, a file name, or a UI label that the product spells this way. A page quotes the product as it is. When the product's own label breaks the rule, leave the label, and say in the pull request that the product and the docs now differ and where the label comes from.
- **Leave: another meaning.** The same word used for another thing.

Also leave `api-reference/*.json`, which CI writes, and any page that an open pull request rewrites. List those pages in the pull request, so that the other author makes the same change.

## Edit

- Edit by hand, or with a script that prints each line it changes. Read every changed line. Do not run a blind replace over the tree.
- Change nothing else on the page. A sweep whose diff holds a second kind of edit cannot be reviewed as a sweep.
- When a replacement changes a heading, the anchor changes. Search for links to the old anchor.
- When it changes a page title or a group name, [`moving-or-removing-a-page`](../moving-or-removing-a-page/SKILL.md) applies if the path changes too.
- Keep one sweep to a size a person can read. Above about 25 pages, split it by tab, and give each pull request the full count and its own share.

## Prove it is complete

1. Run the first search again. Every hit that remains is in a **Leave** group.
2. For a rendering defect, run the rendered sweep again. The count is zero.
3. Run `npx mint@latest validate` and `python3 scripts/check_navigation.py`.
4. Open three changed pages on the preview: the one with the most changes, one table or component, and one chosen at random.

## Correct a fact that more than one page states

A correction is a sweep with one more step, because the wrong sentence rarely uses the same words twice.

1. Search for the subject of the fact, not for the wrong sentence: the setting, the rule, the event, the number.
2. Read each page that names the subject. Decide for each one whether it states the fact, a narrower form of it, or something else.
3. Correct the page that owns the fact. On every other page, replace the statement with a link to the owner, or correct it to the same wording.
4. Name every sentence you changed on the `Changes live text:` line of the pull request body.
5. If the correction is a pull request that was already merged, search the other open pull requests for the same sentence, and tell their authors.

## Keep it from coming back

If the pattern can return, the sweep is half the work.

- If no standard states the rule, propose the rule in `.mintlify/AGENTS.md`, in its own pull request.
- If a script can find the pattern with no false hits, say so in the pull request. A check in `scripts/` is the docs owner's decision.

## In the pull request

- The rule, in one sentence.
- The search, the count of hits and pages before, and the count after.
- Each **Leave** group, with its count and one example.
- Pages left for another open pull request.
- `Question: none`, with the reason that a sweep answers no reader question.

## Scenarios

- **A spelling.** 76 lines on 24 pages change. The extension's label in My Extole keeps the old spelling, because the label comes from the component. The pull request says so in its first lines.
- **A closing help line.** The search finds the line in five wordings. Each deleted line is listed with the contact route it had, because removing a route is a commitment the docs owner reads.
- **A rendering defect.** The source search finds 40 candidate lines, and the rendered sweep finds 22 pages that show the defect. The rendered count is the one that goes to zero.
- **A fact corrected on one page.** The same fact, in other words, is on two more pages. One becomes a link to the owner, and the other is narrower and correct, and stays.
