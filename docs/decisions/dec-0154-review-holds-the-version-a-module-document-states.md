---
id: dec-0154-review-holds-the-version-a-module-document-states
type: task-record
title: Review holds the version sentence of a module document, and whatever else no check holds in five rules of its policy
status: inactive
stakes: process
decider: Eugene Chernyshov
---

# Review holds the version sentence of a module document, and whatever else no check holds in five rules of its policy

## Context

[Rule 8 of plc-0001-root-policy](../policies/plc-0001-root-policy.md#r8) asks each policy for a rule named "Enforcement". That rule states which module guards which field of its kind, and what stays judgment, held by review. In the policy for module documents it is [rule 12 of plc-0006-module-documents](../policies/plc-0006-module-documents.md#r12).

Every module document states the version of its module in its preamble. Rules 5 and 6 of that policy ask for this sentence. Rule 12 did not say who holds it. Read literally, rule 12 named a wrong holder. The version sentence is part of rule 5, "Envelope", and rule 12 gives the envelope to module [`const-meta-types`](../requirements.md#const-meta-types), which does not read the version.

Four facts were found on 2026-12-15, by runs on copies of the kit and in its history.

1. With the version changed in the manifest alone, or in the module document alone, no check named the difference. With the manifest alone changed, the check of the eval receipts was red, but it named no document and no version.
2. Rule 12 was silent on more than the version. No check was red for another form of the id or the title, or for a shared acceptance item copied in. None was red for a live proof without its date, or for a file left out of the artifacts section. Rules 5, 9, 10 and 11 of that policy ask for these points.
3. Parts of these rules do have a check. The check of module [`const-questions`](../requirements.md#const-questions) was red for an open-slot marker. Another was red for a wrong type or status. A third was red for a message key of the shared table in a module's own table. These points are of rules 4, 5 and 9 of that policy.
4. The history held one slip, early drafts aside. On 2026-11-19 two module documents named the version before the current one, in a row of their artifacts table. The carry audit of that change found it, and it was mended before the merge. The version sentence itself was not wrong there.

## Options

- **A. Rule 12 names review.** It gains two sentences. One names the module that holds the markers of rule 4 of that policy. The other gives to review what rules 4, 5, 9, 10 and 11 of that policy ask and no check holds. The version sentence is among it.
  - **Pros:** it is the cheapest way to meet rule 8 of the root policy. It speaks for all five rules, and a sentence on the version alone would cost the same. There is no code to keep.
  - **Cons:** amending a rule takes a record, a yes and a carry audit. A wrong version still passes every check.
- **B. A kit check compares the versions, and rule 12 names it.** `scripts/check-aspects.py` gains the comparison.
  - **Pros:** a wrong version is red in CI, with its line and both versions.
  - **Cons:** it takes the same record and yes, and a wider audit. It is about 40 lines of code to keep, with their cases, for a slip met once. It speaks for the version alone.
- **C. Do nothing.**
  - **Pros:** no record, no yes and no audit. The slip was met once and reached no project.
  - **Cons:** rule 12 goes on breaking rule 8 of the root policy, and it names a wrong holder when read literally.

## Recommendation

A, by the session. The reason is the text alone: A is the cheapest way to meet rule 8 of the root policy. Safety is no reason, since A changes no behaviour.

## Choice

A, by the decider, in chat on 2026-12-16: "A, name review".

## Ruling

<a id="r1"></a>**R1.** In the policy for module documents, the enforcement rule names module [`const-questions`](../requirements.md#const-questions) as the holder of one point of rule 4. That point is that no marker of that rule stands in a published module document. The module holds it at write time and in its scan.

<a id="r2"></a>**R2.** Review holds what rules 4, 5, 9, 10 and 11 of that policy ask and no check holds. The version sentence of a module document is among it.

## Applied

The commit that creates this record adds the two sentences to rule 12 of the policy. No module, no script and no check changes. So the record is born `inactive`.

## Carry list

1. R1, R2 — [plc-0006-module-documents](../policies/plc-0006-module-documents.md#r12), rule 12.
