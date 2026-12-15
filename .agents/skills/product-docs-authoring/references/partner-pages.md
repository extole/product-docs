# Writing a partner page

A partner page lives under `technical/partners/<category>/`, one page per partner product. [`.mintlify/AGENTS.md`](../../../../.mintlify/AGENTS.md) » Where a page lives says who it is for and what stays off it. This file adds the shape, and what to read before you write.

## Read the integration before you write

The integration's component in `extole/creative` decides what the page can say. Read it first, and read the partner app's own install guide when there is one.

- **Settings.** **Accuracy** in the standards says where a setting's label comes from. For a setting with no `display_name`, check in My Extole what the reader sees before you name it.
- **Which settings to cover.** Cover each setting the reader must fill in. Name a setting tagged `importance:expert` only when the task needs it, as **Expert settings** in the standards says.
- **Defaults.** State a default only as the component declares it.
- **What a description promises.** If a setting's description says that the page or the partner's documentation shows how to do something, the page covers that path or links to it.
- **Events.** The integration's child components say which events it sends. List those, and no others.
- **The tile's link.** The integration's tile in My Extole links to this page, and can link to an anchor. Search the component for the page's URL before you rename a heading or move the page.
- **Whether it is live.** Check that the integration, and the partner's app if it has one, are released. When one is not, say in the pull request what the page waits for, and leave the pull request a draft until it is released.
- **An older integration.** If accounts still have an earlier integration for the same partner, and its tile links to this page, keep its setup on the page or on a page the tile can reach.

Check every claim about the partner's own product against the partner's documentation, and link to it. Extole's source does not settle what the partner's product does.

## Shape

Use this order for a new page. The Snowflake, HubSpot and Stripe pages are the closest examples. On an older page, change the shape only when rewriting the page is the task.

1. **Frontmatter.** `title` is the partner's name alone. `description` says what moves between the two systems.
2. **`## Overview`.** What moves in which direction, and what stays in the partner's product. One or two paragraphs.
3. **`## Prerequisites`.** A `Requirement | Description` table: the partner plan or role, the Extole access token or key, and who must approve a permission.
4. **Setup.** Numbered steps. When setup has parts in both products, give each product its own heading, or use `### Step N: <verb phrase>`.
5. **One `##` section for each thing the integration does**, with a verb heading such as "Sync Audiences" or "Send Events".
6. **A section that shows how to check the result.** Point at where the reader sees the result arrive.
7. **Reference, when the page needs it.** What data the integration reads and writes, an event or field mapping, and limits.
8. **`## Troubleshooting` or `## FAQs`, when there is something specific to say.** Name each entry by what the reader sees.

## Conventions

**Formatting** in the standards covers a path in My Extole and tables. For a partner page, add these.

- **The partner's screens.** Start the step with the product: "In Snowflake, open **Marketplace**." Bold the partner's labels as the partner spells them. Put a partner property, column or field in backticks.
- **A mapping.** One row for each field or event. For events in both directions, one table with a direction column serves both.
- **Who the reader asks.** A value from the partner's console goes to the partner's own team. The standards' **Who a page sends the reader to** has the rule.

## What stays off the page

- A sentence carried over from the page's earlier version that you did not check against the current integration.
- A claim about the partner's product that the partner's documentation does not state.
