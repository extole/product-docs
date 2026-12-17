---
name: docs-site-design
description: Must be read before changing how docs.extole.com looks -- the theme in docs.json, style.css, public/style.css, the homepage -- and before reviewing how a page looks rather than what it says.
---

# Docs site design

How a page reads is [`.mintlify/AGENTS.md`](../../../.mintlify/AGENTS.md): callouts, `<Frame>`,
images, code and headings are standards there, and this skill does not restate them. This skill
covers the layer under the words, the theme and the two stylesheets, and the test a page has to pass
by eye: [`references/rubric.md`](references/rubric.md).

## Know which file styles what

| Area | Styled by | Its variables |
| --- | --- | --- |
| Mintlify's own chrome: nav, sidebar, links, buttons | `theme` and `colors` in [`docs.json`](../../../docs.json) | `colors.primary` |
| The homepage, the Developer Hub in [`index.mdx`](../../../index.mdx) | [`public/style.css`](../../../public/style.css) | `--extole-*` in `:root`, overridden for dark on `.extole-home` |
| API reference, the sandbox request dialog, the evaluatable widgets, and article headings under the page title | [`style.css`](../../../style.css) | `--api-*` in `:root`, overridden on `html.dark` |

Change the file that owns the area, through its variables. Give every new color a dark-theme value
beside it in the same file. Never put a color, a font or an inline `style` in a page.

**Fonts.** `fonts` in `docs.json` sets body text to Poppins and every `h1` to `h6` to Space Mono,
which Mintlify exposes as `--font-family-body-custom` and `--font-family-headings-custom`. In
article content, `style.css` sets `h2` to `h6` back to the body family in bold, so only the page
title keeps Space Mono; that rule uses `:where()` and skips `.extole-home`, so the homepage's own
heading rules still win. The homepage's `--extole-heading-font` and its code panel are Space Mono.
The `@import` at the top of `public/style.css` loads Poppins and Space Mono at every weight the
stylesheets use. A font a stylesheet names must also be loaded there, or the browser falls back to
another font without any error.

## Steps

1. **Read the page's words against `.mintlify/AGENTS.md` first.** Most "it looks wrong" on a content
   page is a callout, frame or heading standard broken there.
2. **Make a style change in the owning file**, from the table above, and nowhere else.
3. **Look at the result on a rendered preview**, light and dark, per
   [`mintlify-branch-preview`](../mintlify-branch-preview/SKILL.md). Read the computed font and
   colors in the browser rather than trusting the stylesheet: until product-docs#479, the
   homepage headings named Space Mono and rendered in Menlo, because nothing loaded it.
4. **Score it against [`references/rubric.md`](references/rubric.md).** Say the score and the
   weakest criterion when you hand it over.

## Observed, not yet decided

Open for the owner. Do not spread these into new work, and do not settle them in passing:

- **Two palettes.** The homepage is navy and coral; the API pages are warm stone with `#b3003a`.
- **The brand red `#ee0049` is below 4.5:1 as text**: 4.44:1 on white, 4.22:1 on the page
  background `#faf9f7`. Do not set body-size text in it. `--extole-slate` text is 3.12:1.
- **Montserrat is named but never loaded**, so that name falls through to the next font in its
  stack.
