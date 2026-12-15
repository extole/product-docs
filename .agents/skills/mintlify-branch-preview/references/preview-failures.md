# When a preview does not behave

Each case below starts from what you see.

## Contents

- [A page answers 404 on a green preview](#a-page-answers-404-on-a-green-preview)
- [The whole preview host answers 404](#the-whole-preview-host-answers-404)
- [Show a reviewer a page whose link is dead](#show-a-reviewer-a-page-whose-link-is-dead)
- [No bot comment arrives](#no-bot-comment-arrives)
- [Count a rendering defect across the site](#count-a-rendering-defect-across-the-site)

## A page answers 404 on a green preview

The bot comment is 🟢 Ready, the **Mintlify Deployment** check is green, `validate` passes, and one page you changed answers `404` while its unchanged siblings answer `200`.

1. Render the page locally with `npx mint@latest dev`. If it fails there, repair the MDX.
2. Request the same preview path with `.md` appended. `200` with your new text means the deployment has your edit and only the HTML route is missing.
3. Look for a construct the hosted build drops a page for, and rewrite it:

   | In the page | Write instead |
   |---|---|
   | An angle-bracket placeholder inside a code span, such as `` `<reward name>_reward_earned` `` | A concrete example value |
   | A callout such as `<Warning>` that holds an indented Markdown list and a `×` (U+00D7) | Plain paragraphs inside the callout, and an ASCII `x` |

4. If the page has none of these, push one commit that changes the file, and request the page about 90 seconds after that deployment finishes. This has served the page before, and why is not known. An empty commit makes no new deployment.
5. Request the same path on the preview host of another open pull request. If it answers `404` there too, the fault is not in your branch.
6. If the page still answers `404`, the cause is not known. Say so in the Preview section of the PR body, and show the page another way, as below.

## The whole preview host answers 404

The host answers `404` at `/` and on the changed page, while `/llms.txt` and the changed path with `.md` appended answer `200`. The deployment is real and holds your edit. To confirm it, list the newest deployments with the command in [No bot comment arrives](#no-bot-comment-arrives): the branch is among them, at the time the bot reported. The cause is not known, and a retry of the same commit changes nothing. Say in the PR that the link does not load, and show the page another way.

## Show a reviewer a page whose link is dead

A reviewer reads a `404` as a broken page, so say in the PR that the link is wrong and the page is not.

- The preview URL with `.md` appended returns the built copy of the page. That confirms the deployment holds your edit.
- `npx mint@latest dev` renders the branch locally.
- When the reviewer needs to see the page, take a screenshot of the local render and put it in the pull request:
  - `nix-shell -p chromium` supplies a browser.
  - `liberation_ttf` and a `fonts.conf` under `FONTCONFIG_FILE` supply fonts on a machine that has none.
  - Drive the dev server with puppeteer. Chromium's own `--screenshot --virtual-time-budget` never settles, because the dev server holds a live-reload socket open.

## No bot comment arrives

The `mintlify[bot]` comment normally appears within seconds of the pull request. If none arrives within a few minutes, check whether the GitHub App is deploying at all:

```bash
gh api repos/extole/product-docs/deployments --jq '.[0:3][]|"\(.created_at) \(.ref)"'
```

If the newest deployment is hours old, the App has stopped. While it is stopped:

- No branch gets a preview. Request one with the `POST /v1/project/preview` call in the skill.
- **A merge to `main` does not publish.** `POST /v1/project/update/{projectId}` publishes docs.extole.com by hand.
- Tell the reviewer and the person who merges, because a merged change that is not live looks like a lost change.

The cause of a stop is not known. When the App starts again, it deploys the pushes it missed.

## Count a rendering defect across the site

A defect that is legal MDX passes `validate` and shows only on the rendered page. To find every page that has it, request each page from the dev server and search the HTML for the marker of the defect:

```bash
npx mint@latest dev &                     # wait for / to answer 200
find guides product technical news runbooks -name '*.mdx' | sed 's/\.mdx$//' \
  | xargs -P 4 -I{} sh -c 'echo "$(curl -s --max-time 180 http://localhost:3000/{} | grep -c "katex-mathml") {}"'
```

`katex-mathml` is the marker of a dollar amount that rendered as math. Replace it with the marker of the defect you count.

- Count the output rows against the file count, and check that every page returned `200`. A sweep against a dead server reports zero for every page, which reads as a clean result.
- Do not wrap `mint dev` in `timeout`. It stops in the middle of the sweep.
- Request each page with a retry or two, because the server compiles a page on its first request. A sweep of the whole site takes about six minutes.
- Run the sweep again after the repair. The count must be zero.
