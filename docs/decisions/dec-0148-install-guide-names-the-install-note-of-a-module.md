---
id: dec-0148-install-guide-names-the-install-note-of-a-module
type: task-record
title: The install guide names the install note of a module and links the module table of the README
status: inactive
stakes: process
decider: Eugene Chernyshov
---

# The install guide names the install note of a module and links the module table of the README

## Context

[Rule 2 of plc-0011-install-guide](../policies/plc-0011-install-guide.md#r2) said that the install guide leaves each module's dials, findings and calibration to the module's `INSTALL.md`, "which it links". The guide linked no module's install note. The blind reader of the carry audit of [dec-0147-install-pages-give-dial-guidance-under-headings](dec-0147-install-pages-give-dial-guidance-under-headings.md) found this on 2026-12-15. That audit left it as it found it, since the disagreement was older than its change.

The history gave four facts.

1. The words "which it links" stood in the policy from its first day, 2026-10-01.
2. No commit of the guide ever held a link to a module's install note.
3. R7 of [dec-0062-install-guide-governed-kind](dec-0062-install-guide-governed-kind.md#r7) rules that the guide leaves those things "to the module's own `INSTALL.md`". It says nothing of a link.
4. Since the change of dec-0147, the step "Calibrate" of the guide links the module table of the root README. That table links each module's install note at its anchor `dials`.

The record of fact 3 makes an edit of the guide routine, and a change to a rule of its policy `process`. So the two ways to end the disagreement differ in ceremony and in result, and the session put them to the decider.

## Options

- **A. Amend the rule.** Rule 2 says what the guide does: it names the module's install note, and it links the README's module table, which links each module's note.
  - **Pros:** the rule becomes true of the guide as it is. It agrees with R9 of [dec-0147-install-pages-give-dial-guidance-under-headings](dec-0147-install-pages-give-dial-guidance-under-headings.md#r9), which made the README's table the place to start from. The guide gains no second list of modules.
  - **Cons:** amending a rule is `process` stakes. It takes a record, a yes and a carry audit, for a change of one sentence.
- **B. Make the guide link every module's note.** The step "Calibrate" gains one link to each module's install note.
  - **Pros:** the rule stays as written and becomes true. The edit is routine. A reader of the guide reaches a module's note in one step.
  - **Cons:** it is a second index beside the README's column, which the third question of dec-0147 chose not to have. It is one more list that a new module joins, and review alone holds it.

## Recommendation

A, by the session. The words "which it links" were the policy's own and were never ruled. The guide cannot link a module's note in general without a list of every module. The decider had picked one index with no copy.

## Choice

A, by the decider, in chat on 2026-12-15: "A, amend the rule".

## Ruling

<a id="r1"></a>**R1.** The install guide leaves each module's dials, its findings and its own calibration to the module's `INSTALL.md`. The guide names that page. It links the module table of the root README, which links each module's page.

## Applied

The commit that creates this record amends rule 2 of the policy to say R1. Nothing else changes, since the guide already does what the rule now says. So the record is born `inactive`.

## Carry list

1. R1 — [plc-0011-install-guide](../policies/plc-0011-install-guide.md#r2), rule 2.
