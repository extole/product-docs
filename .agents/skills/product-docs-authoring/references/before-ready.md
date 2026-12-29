# Before you mark a docs pull request ready

The author's check, the pull request body lines, the replay on the preview, and the rounds that
prove a conversation fix. The [authoring workflow](../SKILL.md#authoring-workflow) sends you here
at steps 7 and 8.

- [The author's check](#the-authors-check)
- [The pull request body](#the-pull-request-body)
- [Replaying the question on the preview](#replaying-the-question-on-the-preview)
- [Proving a conversation fix before you mark it ready](#proving-a-conversation-fix-before-you-mark-it-ready)

## The author's check

The docs judge reads a PR when it opens ready or is marked ready, and it skips a draft. It
sends back a PR that fails these checks. This is the rubric's
[The author's check before opening](../../../../.agents/pr-judge/RUBRIC.md#the-authors-check-before-opening)
with this repository's commands. The rubric is canonical: when the two differ, follow the
rubric and correct this list.

Do steps 1 to 6 before you open the PR as a draft. Do steps 7 and 8 after its preview builds.

1. Write the reader's question first, on the `Question:` line. If you can state only the
   conversation that prompted the change, you have a record, not a page change.
2. `git grep -i` the corpus for the fact, its synonyms, its heading, and each rule, setting or
   event it names. If another page states the fact, edit that page, or correct both. Write each
   name and the pages it found on the `Placement:` line.
3. Find the sentence that is wrong and edit it. Do not add a correct section beside it. Name
   each sentence you narrow or reverse on the `Changes live text:` line.
4. Settle every claim from source, as the skill's
   [Checking claims before you push](../SKILL.md#checking-claims-before-you-push) says, and
   name the repository on the `Claims:` line. The sentence covers every case the evidence
   covers, and no more.
5. Read the other open PRs that change the same page. If one changes the same section, fold
   your change into it.

   ```bash
   gh pr list --repo extole/product-docs --state open --limit 200 --json number,files \
     --jq '.[] | select(any(.files[]; .path == "<path/to/page.mdx>")) | .number'
   ```

6. Keep versions, repositories, tickets, clients and people out of the page.
7. Merge `main` into the branch (`git fetch origin && git merge origin/main`), push, and run
   `validate` and `check_navigation.py` again.
8. Run the replay in [Replaying the question on the preview](#replaying-the-question-on-the-preview)
   below, and write the result on the `Replay:` line. Then mark the PR ready with
   `gh pr ready`. A PR whose body carries a `## Hypothesis` block is a conversation fix: do
   [Proving a conversation fix before you mark it ready](#proving-a-conversation-fix-before-you-mark-it-ready)
   first.

## The pull request body

The body opens with these lines, above the **Preview** section. They are copied from the
rubric's [The body](../../../../.agents/pr-judge/RUBRIC.md#the-body), which is canonical, and
the judge reads them by these exact names:

```text
Question: <the question a reader or the assistant asked, verbatim when it came from a conversation>
Claims:
- <claim>: <repository name> <status>, or "account read on a test account"
Changes live text: <each sentence this narrows or reverses, with its page>, or "none"
Replay: <F12 and F13 on the preview and on docs.extole.com>, or why they did not run
Placement: <tab and group, the placement test's answer, and each name searched with the pages it found, or "none">
```

- Start each line at the beginning of a line, with nothing before the label.
- Put text after `Question:` on the same line. A PR that answers no reader question writes
  `Question: none` and says why, for example a restructure or a caption fix. Repeat the line
  once for each reader question.
- Leave `Claims:` alone on its line, with one `- ` item for each claim below it. For a change
  with no product claim, write `- none` below it.
- Name a repository on a claim, never a path, a symbol or a quote, because this body is public.

## Replaying the question on the preview

[`scripts/replay_probe.py`](../../../../scripts/replay_probe.py) asks the preview and
docs.extole.com the same things through their `/mcp`, with no credentials. It needs a preview
that exists and whose search answers. See
[`mintlify-branch-preview`](../../mintlify-branch-preview/SKILL.md#what-merging-does-and-does-not-publish)
» **What merging does and does not publish**.

```bash
python3 scripts/replay_probe.py --branch <preview name> \
  --query "<the Question: line>" --query "<paraphrase>" --query "<paraphrase>" \
  --present "<each heading the change adds>" \
  --absent "<each sentence the change deletes, and each sentence on Changes live text:>"
```

- `--branch` is the preview name: the branch lowercased, with each `/` as `-`.
- Each `--query` prints the ranked section titles on both hosts, and the rank of each section
  that carries a `--present` or `--absent` string. This is the search reach (F13).
- Each string prints the pages that carry it on both hosts. This is the exact reach (F12). On
  the preview, each `--present` string is on the page you changed, and each `--absent` string
  is on no page.
- The probe exits 0 whatever it finds, so read the output.
- An HTTP `404` means the preview is not built yet. If the search does not return a section
  you added, the index can still be catching up: wait a few minutes and run the probe again
  before you change the page.

On the `Replay:` line, write the F12 page counts and the F13 ranks on each host, or why the
probe did not run.

## Proving a conversation fix before you mark it ready

The judge skips a draft. Once the PR is ready, an agent author acts on a send-back at most twice,
and then the PR waits for a person. So run the judge's checks yourself while the PR is a draft,
and mark the PR ready only when the body states their results.

Tech's [`testing-a-conversation-fix`](../../../../../../.agents/skills/testing-a-conversation-fix/SKILL.md)
skill owns the baseline and the rounds: run its baseline before you write the page, put the fact on
the page that owns it and make the pages its failing replays open state or link it, and follow it on how many rounds, what a round may change, and what to do
when they run out. One round in this repository is steps 7 and 8 of the author's check, and then
these three, on the draft's head commit. If a step makes you change a file, push and start the
round again. The A/B costs the most, so it runs last. It also grades one commit: an edit to a page after the A/B makes the
result stale, and the judge then asks for another run. So make every edit the judge or the source
check would ask for before the A/B, not after it.

1. Run the judge's floor from a checkout that holds the head commit. It calls no model, and it
   labels and posts nothing:

   ```bash
   python3 scripts/pr_judge.py --pr <number> --floor-only
   ```

   Clear every finding it prints, except F17 while no A/B result is posted. With
   `ANTHROPIC_API_KEY` set and the `anthropic` package installed, `--dry-run` in place of
   `--floor-only` also prints the model's verdict on the claims and the rubric.
2. Run the source check again on the head commit, as step 4 of the author's check says, until
   it exits 0. A round's edits add sentences that step 4 did not read, and the judge sends back
   a PR whose claim is `contradicted` or `partly`. Without the key that check needs,
   start tech's `docs-claim-verify` workflow for the draft with `pull_request=<number>` and
   `dry_run=true`, and read the claims table in the `verify` job's log. A dry run reads a draft
   and posts nothing.
3. Run the blind A/B on the draft without `--post`, as the tech skill says. It builds its own
   previews, so it needs `MINTLIFY_API_KEY` and `MINTLIFY_PROJECT_ID`.

When a round ends with the floor clear, no claim `contradicted` or `partly`, and the A/B at
`improved`, start tech's `docs-claim-verify` workflow for the draft with `pull_request=<number>` and
`dry_run=false`. It posts the source check of that head on the PR, and the judge reads that result
once the PR is ready; the judge run the workflow starts skips the draft. Then post the A/B run's
result with `bin/e-reason-ab report <output directory> --post` from tech. Write the number of rounds
and each round's outcome in the body's **Proof** section. Then mark the PR ready, and push nothing
after it. A fix that is not proven is never marked ready: close
the draft as the tech skill says.

A merge of `main` that changes none of the PR's files keeps the posted result current.
