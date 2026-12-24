---
name: documenting-a-feature-gap
description: Must be read before a page tells the reader to change a campaign, component or account setting to get an effect that setting is not for, such as a rate's denominator, a metric's grouping or a report's order, and before fixing a rated conversation or ticket that asks for something no setting does. Also read when reviewing a docs pull request that does either.
---

# Documenting a feature gap

The rule is in [`.mintlify/AGENTS.md`](../../../.mintlify/AGENTS.md) » Write how it works: a
missing feature is not a procedure. This skill is how to apply it. It covers how to tell a gap
from a procedure, how to show a reviewer what the setting also changes, and what to file. A
setting changed for its side effect changes everything else that reads it, in every campaign
whose owner follows the page, and a page cannot list those changes completely or keep the list
current.

## Decide what the draft is

1. Write the reader's goal as an outcome: "the *Paid Rate* divides by `signed_up`", not "set the
   sequence".
2. Check that the outcome is not already true. Read the built value: the rate expression, the
   report's definition, the event the controller handles. If the reader's premise is false, the
   page corrects it and shows where to read the value. It teaches no change, and the rest of this
   skill does not apply.
3. For each step the draft teaches that changes a setting, find what the setting is for: its
   `display_name` and `description` in the component's `component.json` in `extole/creative`, or
   the field's description in `api-reference/`. Many settings have neither, and then the
   setting is for what its name says.
4. If a setting's purpose names the outcome itself, the draft is a procedure. Document it under
   the normal standards. A purpose that names a mechanism the outcome depends on does not count.
   **sequence** orders flow steps. It does not name a rate's denominator.
5. If no setting's purpose names the outcome, it is a gap, even when a combination of other
   settings produces the outcome in a test. The page says what the standard asks for.

When the surrounding pages give no route for a missing capability, the page gives none. A new
contact route is a commitment (rubric R5), so do not write one.

## Show the reviewer what the setting also changes

The pull request body lists what the setting also changes, under the Why section from tech's
[`writing-pull-requests`](../../../../../.agents/skills/writing-pull-requests/SKILL.md). From the
root of the `extole/creative` checkout, list the files that read the setting:

```bash
rg -l -w "<settingName>" --glob '*.json' --glob '*.js' --glob '!node_modules' .
```

That covers the build-time expressions, handlebars templates, evaluatables and component types, in
`v10/` and the partner libraries. No output, with exit status 1, means nothing reads it. In each
file, skip the lines that declare the setting (`"name": "<settingName>"`) and read each other match
up to what it decides. Name each effect the way a reader would notice it: "changes which referral
the event is attributed to", not "changes `selectors`".

The docs judge files the gap ticket for a pull request and hands it to Garry or Ada
([`.agents/pr-judge/RUBRIC.md`](../../pr-judge/RUBRIC.md) » Product gaps). Its comment on the pull
request names the ticket, so add the list above to the ticket rather than opening a second one.
For a gap found outside a pull request, open the ticket with tech's
[`opening-tickets`](../../../../../.agents/skills/opening-tickets/SKILL.md). It holds the
reader's goal, the setting that would have to exist, and the list above.

A fix for a rated conversation follows tech's
[`testing-a-conversation-fix`](../../../../../.agents/skills/testing-a-conversation-fix/SKILL.md).
There, a good answer states the gap and where to read the value. A criterion in the hypothesis
that an answer passes only by giving the workaround is a defect. Rewrite it before you replay, or
the replay rewards the workaround.

## Example

The goal is "the `subscribed` and `paid` rates divide by `signed_up`". No setting's purpose is a
rate's denominator. The draft teaches setting the same **journeyName** on all three business
events and giving `signed_up` the lowest **sequence**.

The trace shows what else **journeyName** decides on a business event:

- **Attribution.** The controller's `selectors` is `BEST_REFERRAL` for `FRIEND` and `TARGET` for
  anything else, so the event is credited to a different referral.
- **Paused campaigns.** It sets the default of the event's enabled states. A `FRIEND` event runs
  while the campaign is paused, and other events do not.
- **Rewards.** A reward checks at runtime that its cause event is in the journey it expects, and
  the relationship role check reads a `friend` journey as the friend side.
- **Journey grouping.** It sets the controller's `journey_names`, which moves the event into
  another group for every rate that divides by a journey's start event.

**sequence** also sets the order of the steps in the flow. So the draft changes attribution,
rewards and paused-campaign behavior to make a percentage read differently.

The page instead explains how a rate's start event is chosen and where to read it in the built
campaign. It says that a rate's denominator is not a setting. The ticket asks for one.

## Verification

Before you open the pull request, or approve one as a reviewer, write the purpose of each setting
the page tells the reader to change next to the reader's goal. Every pair must match. If one does
not, apply the standard to that step and check again.
