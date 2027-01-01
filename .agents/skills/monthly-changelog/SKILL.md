---
name: monthly-changelog
description: Must be read before drafting, reviewing or approving a month's changelog, release notes, or product or technical updates under News > Recent Releases, for the current month or an earlier one.
---

# Monthly changelog

Each year has two pages under **News** > **Recent Releases**: **Product Updates**, for marketers, and
**Technical Updates**, for developers. Each month gets one entry on each page. They cover only changes
that matter to a client. If one entry has nothing to report, leave it out.

Read the newest entry on each page first. They are the model for shape and voice.

## Keep private material out

This repository is public, and so are its pull requests. Client names, tickets, private repository
names, people, incidents, security detail, scores, evidence and open questions stay out of the page,
the commits and the pull request. Send the notes and the questions to the person who asked for the
run, in the private thread or session they asked in.

## What gets in

An item passes every gate:

- **Live.** It belongs to the month it became available to clients, not the month it was merged. Check
  that it was deployed, and that no flag or account setting still hides it.
- **General.** It is not built for one client.
- **Visible.** A client can see it, use it, or must act on it.
- **Safe.** It can be said without private material.

A beta goes in, under **In Beta**, only when its own docs page labels it beta. When the docs drop the
label, list it as a new release. A feature still in development stays out, even when it was announced.

Then score it:

| Signal | Points |
|---|---|
| A new way to complete an action | 3 |
| A new, changed or deprecated endpoint | 3 |
| A major My Extole change (a small one gets 1) | 3 |
| The pull request that made the change says to include it: a `changelog:` block with `audience: customer` | 3 |
| A new docs page | 2 |
| Several docs pages updated (one page gets 1) | 2 |
| A user story | 2 |
| The product team announced or discussed it | 2 |

- 5 or more, from at least two kinds of source: a full item.
- 3 or 4: one line.
- Under 3: leave it out.
- Always in: a breaking change that affects more than one client. Score every other removal and
  deprecation like any change.
- A breaking change that affects one client stays out. Name it in the notes, so that someone can tell
  that client. If you cannot tell how many clients use what changed, score it and ask the approver.
- A fix that changes numbers clients have already seen goes in with at least one line. Say which
  numbers changed and whether they were too high or too low. Do not hold it.

The score is a guide. When you move an item against it, say why in the notes.

## Run the month

Collecting, verifying and reviewing each go to agents of their own, so that nobody checks their own
work. You do the rest. If you cannot start agents, make the same passes yourself, one at a time, and
say so in the notes.

Write an agent's brief before you start it. Give it the month, its one source or its list of items,
**What gets in**, **Keep private material out**, and the entries already written for the months
around it. Tell each agent to only read, never to post, edit or publish, and to make one GitHub
call at a time, because they share one limit.

1. **Collect.** Start six agents in parallel, one for each source: this repository, My Extole, the
   platform and the API, tickets and stories, team meetings and announcements, and AI and
   integrations. Each searches the whole month. It returns one item for each change a client would
   notice, not one for each pull request, with a link to the evidence, and lists what it held back and
   what it could not read. The API agent also compares the published API bundles at the start and the
   end of the month.
2. **Merge and score.** Join duplicates, then apply the gates and the score.
3. **Verify.** Split the items that are left between four agents. Each tries to prove its items wrong.
   Was it live? Who gets it: which roles and plans, and existing campaigns or only new ones? Is it
   new, or did an older screen already do it? What are the exact labels today? Do the docs agree? A
   difference in the API bundles can be a docs correction rather than a product change, so read the
   change behind it. For each item that holds, the agent returns wording that the evidence supports.
4. **Write** both entries as the next sections say, and claim no more than that wording does.
5. **Review.** Start three agents that did not write the entries: one reads Product Updates as a
   marketer, one reads Technical Updates as a developer, and one checks both for accuracy and private
   material. Correct what they find.
6. **Open a draft pull request**, as **Get approval** says.

When a docs page contradicts the product, do not repeat the page's claim. Leave the item out, or
state what the product does, and report the page in the notes.

### An earlier month

- Use the labels that a client sees today, not the ones from that month.
- Compare with the entries for the months around it. Leave out what a later month replaced, and
  anything already listed.
- Place each entry so that its page stays newest first.

## Write the entries

Write to [`.mintlify/AGENTS.md`](../../../.mintlify/AGENTS.md). In addition:

- Say what the reader can do now, then where to find it. Leave out how Extole built or fixed it, and
  any release date the reader does not need to act on. When existing accounts, campaigns or rules do
  not get a change, say so in one plain sentence with no date, such as "Existing accounts can request
  an upgrade."
- Put each "Learn more" link on its own line. Link to a page that describes the feature as it is today.
- List each change once. A change with both a My Extole side and an API side can appear in both
  entries, written for each reader.

**Product Updates** order: **Extole AI Updates**, under that same heading in any month that has one,
then updates that most marketers can use, then updates for clients of one product, then
**Partner Integrations**, then **Also New** for the one-line items, then **In Beta**. When two are equally useful, the higher score
goes first.

**Technical Updates** sections, in order, leaving out an empty one: **New**, **Deprecated**,
**Changed Behavior**, **Partner Integrations**, **New in the Docs**, **In Beta**. Under
**Deprecated**, say what is deprecated, whether it still works, and what to use in its place, and
nothing more.

A removal or a breaking change goes first in **Changed Behavior**, with what to use in its place. Most
affect few clients, so lead the `rss` text with one only when most integrations must change.

**Partner Integrations**, in either entry, holds every change to an integration with one partner,
such as Salesforce or Tango, one-line items and removals included. Start each item with a bold phrase
that names the partner. Leave the section out when the month has none. A beta stays under
**In Beta**, and a change that only adds a guide stays under **New in the Docs**.

### The shape of an entry

```mdx
<Update
  label="September"
  rss={{
    title: "September 2026 Product Updates",
    description: "One or two plain sentences that name the main updates, in page order."
  }}
>
  ## September 2026 Product Updates

  **In this update**

  * [Name of the Update](#september-2026-name-of-the-update)

  ### Name of the Update {#september-2026-name-of-the-update}
</Update>
```

- `label` is the month. The entry does not show it, because the heading says the same. The
  **On this page** list is built from it. Do not add `tags`: in this theme, their filters replace that
  list.
- Every `###` heading has its own ID, with the month and year in it, because headings such as **New**
  repeat every month. **In this update** links to every one.
- **In this update** comes straight after the heading, with no summary between them.
- `rss.description` is plain text. The feed leaves out inline code. It shows only in the feed.

### Screenshots

A section in Product Updates gets a screenshot when all of these are true:

- It has its own heading. A line under **Also New** gets none.
- The screen is new, or looks clearly different.
- The picture helps the reader find the update, or shows what they get, better than the text does.

A single setting or menu item gets none, and neither does a partner's own screen, a screen that needs
client data, or anything in Technical Updates.

Use one for each section and at most three for each entry. When more qualify, Extole AI goes first,
then the page order. When there is no good picture, leave it out and say so in the notes.

To take one:

- Use My Extole as it is today, in Extole's demo account, never a client's. Look only: do not run,
  apply or publish anything.
- Crop to what the text describes. Leave out people's names and menus that only Extole staff see.
- Make the type on every picture about the size of the page's own text. A picture shows at most
  about 620 pixels wide, so a capture much wider than its text needs shrinks to unreadable type:
  crop it narrower, or narrow the window or panel and take it again. Give a small capture a `width`
  on its `<img>`, so its type does not show larger than the page's.
- Save it in `images/extole/` under a descriptive name, in a `<Frame>` with a caption and alt text.
- If you cannot sign in, ask the person who requested the run for one, or reuse a current picture from
  the docs. Do not draw a screen, and do not reuse an announcement's picture without checking that the
  screen still looks that way.

### A new year

An entry goes on the pages for the month it covers, so December goes on that year's pages. For the
first entry of a year, add `news/recent-releases/<year>-product-updates.mdx` and
`news/recent-releases/<year>-technical-updates.mdx`. Copy the frontmatter and the opening note from the
year before, and list both pages first in their group in `docs.json`, product before technical. Then
point the `/news/recent-releases` and `/changelog` redirects at the new Product Updates page, as
[`moving-or-removing-a-page`](../moving-or-removing-a-page/SKILL.md) says.

## Get approval

The approver is the person who asked for the run, unless they name someone else.

1. Follow [`before-ready.md`](../product-docs-authoring/references/before-ready.md) and open the pull
   request **as a draft**.
2. Send the approver the preview link, what is in each entry, what was held back and why, and each
   open question with what happens if nobody answers it. By default, hold the item.
3. Make their edits on the same branch.
4. Mark the pull request ready only after the approver says, for the current version, that it can be
   published. Silence is not approval, and neither is another agent's review. A ready pull request can
   be approved and merged with no other person reading it, and a merge publishes the page.
5. If a later commit changes what an entry says, ask again.

A draft with no activity for 14 days is closed. Remind the approver before then.

## Check the result

- `mint validate`, `check_navigation.py` and `check_redirects.py` report nothing.
- On the preview of each page, **On this page** lists each month once, every **In this update** link
  lands on its section, and every screenshot loads.
- The `rss` text names only updates that are still in the entry.
