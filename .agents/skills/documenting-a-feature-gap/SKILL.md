---
name: documenting-a-feature-gap
description: Must be read before a page tells the reader to change a campaign, component or account setting to get an effect that setting is not for, such as a rate's denominator, a metric's grouping or a report's order, and before fixing a rated conversation or ticket that asks for something no setting does. Also read when reviewing a docs pull request that does either.
---

# Documenting a feature gap

The standard is `.mintlify/AGENTS.md` » Write how it works: a missing feature is not a procedure.
This skill is how to tell a gap from a procedure, and what to write and file instead. A setting
changed for its side effect changes everything else that reads it, in every campaign whose owner
follows the page, and the page cannot list those changes completely or keep the list current.

## Decide: procedure or gap

1. Write the reader's goal as an outcome: "the *Paid Rate* divides by `signed_up`", not "set the
   sequence".
2. For each step the draft would teach that changes a setting, find what the setting is for. For a
   component setting, that is its `display_name` and `description` in the component's
   `component.json` in `extole/creative`. For an API field, it is the field's description in
   `api-reference/`. Many settings have neither, and then the setting is for what its name says.
3. If one setting's purpose names the outcome itself, it is a procedure. A purpose that names a
   mechanism the outcome depends on does not count: **sequence** orders flow steps, and does not
   name a rate's denominator. Document a procedure under the normal standards; this skill no
   longer applies.
4. If no setting's purpose is the outcome, it is a gap, even when a combination of other settings
   produces the outcome in a test. Write the page as **What to write instead** says.

Besides the settings the standard names, **eventName**, aliases, and a component's socket or parent
are never a lever for a metric, a label or a report either. Other parts of the platform read them.

## Show the reviewer what the setting also changes

Step 4 does not need this list, but the pull request body does, so the reviewer can see why the
page does not teach the change. List the places that read the setting:

```bash
cd ../creative   # the extole/creative checkout
rg -n "(get|getVariableValue)\(\\\\?['\"]<settingName>" v10
rg -n '"const": "<settingName>"' v10/component-types
```

The first command finds the build-time expressions and the evaluatables that read the setting. The
second finds the component types that require it. Read each match up to what it decides: a
controller's `selectors`, `enabled_on_states` or `journey_names`, a flow step's `sequence`, a
runtime check in a reward or rule, or a reward, email or targeting socket that requires the
setting. Write that list in the body under Why. Name each effect the way a reader would notice it:
"changes which referral the event is attributed to", not "changes `selectors`".

## What to write instead

- **The mechanism, read-only.** A Technical Docs page may explain how the product computes the
  value, so a reader can diagnose what they see. That includes the rule and where to read it in the
  built campaign. The explanation stops at the behavior. It does not end in steps that change other
  settings to move the value.
- **The gap, in one sentence, as present behavior.** "A rate's denominator is not a setting." Then
  give the route that the surrounding pages already give for a capability the product does not
  have. A new contact route is a commitment (rubric R5), so do not invent one.
- **Nothing about the workaround.** Do not name the other settings as a route, and do not add a
  callout that warns against them. A warning beside a lever still teaches the lever, and
  `.mintlify/AGENTS.md` » Write how it works rules out the warning register.
- **The gap goes to a ticket.** Open it with tech's
  [`opening-tickets`](../../../../../.agents/skills/opening-tickets/SKILL.md): the reader's goal,
  the setting that would have to exist, and the list from the section above. Link the ticket in the
  pull request body, not on the page.

For a fix to a rated conversation, a good answer states the gap and the read-only check. In the
hypothesis, a criterion that the answer passes only by giving the workaround is a defect. Rewrite
the criterion before you replay, or the replay rewards the workaround.

## Example

The goal is "the `subscribed` and `paid` rates divide by `signed_up`". No setting's purpose is a
rate's denominator. The draft teaches setting the same **journeyName** on all three events and
giving `signed_up` the lowest **sequence**.

The setting trace shows what that change also does. On the business event controller,
**journeyName** decides `selectors`: `FRIEND` gives `BEST_REFERRAL`, and anything else gives
`TARGET`. That is which referral the event is attributed to. It also decides `enabled_on_states`:
a `FRIEND` event runs while the campaign is paused, and other events do not. It sets the event's
`journey_names`. Rewards check at runtime that their cause event is in the journey they expect, and
the relationship role check reads a `friend` journey as the friend side. Reward rules, reward
issuers, targeting scenarios and reward emails require it as their journey. **sequence** sets the order of the steps in the flow. Moving the events changes
attribution, rewards and paused-campaign behavior so that a percentage reads differently.

The page explains how a rate's start event is chosen and how to read it in the built campaign. It
says a rate's denominator is not a setting. The ticket asks for one.

## Verification

Before you open the pull request, or approve one as a reviewer: for every step on the page that
changes a setting, write the setting's purpose next to the reader's goal. Every pair must match. If
one does not, remove that step, apply **What to write instead**, and check again.
