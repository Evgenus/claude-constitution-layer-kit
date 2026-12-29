---
id: dec-0180-a-missed-reader-case-gets-a-second-look
type: task-record
title: A reader case that misses is asked ten times more, and one slip of thirteen answers passes
status: inactive
stakes: process
decider: Eugene Chernyshov
---

# A reader case that misses is asked ten times more, and one slip of thirteen answers passes

## Context

The clean reader is a model that says what the messages of a session claim. Its cases are messages with a known answer. Each is asked three times. A case missed where one of its answers gave a wrong verdict, or where no more than half were as wanted. A made-up case may carry a known limit, and a real one may not. That rule stood in `scripts/kit_reader_cases.py`. No record ruled on it.

The ten owners of cases were asked on 2026-12-29, on Claude Code 2.1.352. Seven of them missed ten cases with no limit, two of them real. The ten were then asked ten times more. The two real ones were read right each time. Their two owners were run once more. Both real cases were read right again, and three other cases missed, two of them real.

So a miss was often one slip of a model that does not answer twice in the same way. The older version slipped too. On it, the cases of `const-change-cost` were run ten times until they passed, with mends in between. A green run was partly luck.

## Options

- **A. A second look at each case that missed.** The run asks it ten times more. It fails where it was wrong more than once in the thirteen answers, or right in fewer than half.
  - **Pros:** it tells a slip from a question that is unclear. It costs about $0.05 for each such case. No eval and no play runs again.
  - **Cons:** the rule gets softer. One wrong answer of thirteen on a real message passes.
- **B. Keep the rule, and run again until the owners pass.**
  - **Pros:** no change of the kit.
  - **Cons:** about $1.90 for each round of the two owners, with no end in sight. A pass comes from luck.
- **C. Keep the rule, and mend the questions.** One was found unclear, in `const-language`: two of its answers overlap.
  - **Pros:** it removes a real weakness.
  - **Cons:** about $2.50, and a new play and eval of that module. The next slip blocks again.

The session recommended A, since it measures what the kit wants to know: whether the reader understands the message.

## Choice

A, by the decider in chat on 2026-12-29: "A, second look".

## Ruling

<a id="r1"></a>**R1.** A reader case that misses its three rounds and has no known limit is asked ten times more in the same run. It fails where two or more of all its answers give a wrong verdict, or where fewer than half are as wanted. Else the miss was a slip, and the case passes.

<a id="r2"></a>**R2.** The receipt names each such case, with the outcomes of all its answers. So a review sees each slip, also one on a real message.

## Applied

The change of this record applies both, in the runner, the check and their self-tests. The hash of a receipt does not cover the rule. The eight owners whose receipts already passed keep them. The two others are asked anew.

The unclear question of `const-language` stays as it is in this change. It is mended in a change of its own, or before the release where the second look shows that it fails.

## Carry list

1. R1 — [the form of a case and what passes](../../scripts/kit_reader_cases.py); [the gate-list page](../guide/gate-list-and-ci.md#g4); [the template's page on scenarios](../../module-template/diagnosis.md#d2).
2. R2 — [the form of a case and what passes](../../scripts/kit_reader_cases.py), its class `Receipt`.
