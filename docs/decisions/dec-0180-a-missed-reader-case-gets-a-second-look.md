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

The clean reader is a model that says what the messages of a session claim. Its cases are messages with a known answer. Each is asked three times. A case missed where one of its answers gave a wrong verdict, or where no more than half were as wanted. A made-up case may carry a known limit, and a real one may not. What a miss is stood in `scripts/kit_reader_cases.py` alone. By R2 of [dec-0178-receipt-of-the-play-and-limits-after-a-run](dec-0178-receipt-of-the-play-and-limits-after-a-run.md#r2), a missed case with no limit is red.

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

<a id="r1"></a>**R1.** A reader case that misses its three rounds and has no known limit is asked ten times more in the same run. It fails where two or more of all its answers give a wrong verdict, or where fewer than half are as wanted. Else the miss was a slip, and the case passes. This narrows R2 of [dec-0178-receipt-of-the-play-and-limits-after-a-run](dec-0178-receipt-of-the-play-and-limits-after-a-run.md#r2), by which each missed case with no limit is red. It is red now where it failed its second look or had none. The rest of that ruling stands.

<a id="r2"></a>**R2.** The receipt names each such case, with the outcomes of all its answers. So a review sees each slip, also one on a real message.

<a id="r3"></a>**R3.** The question `STANDS` of [`const-language`](../requirements.md#const-language) is mended after release 2.16.0 of the shared package. Two of its answers overlap: `finding` takes in what is left so on purpose, and `clean` what a departure allows. A session that enters a departure does both. No real case of it failed the second look on 2026-12-29. A made-up one did, and carries a limit since. That the mend waits is the session's proposal, and the yes on this change covers it.

## Applied

The change of this record applies R1 and R2, in the runner, the check and their self-tests. R3 waits in the plan. The hash of a receipt does not cover the rule. Eight owners keep their receipts. Three of them passed, and five passed once their made-up cases had a limit, written on the same day. The two others were asked anew. There the second look showed that R5 of [`const-task-close`](../requirements.md#const-task-close) is no slip: 4 of its 13 answers were wrong. It is one of the two real cases of the Context, which ten more answers had read right that day. So a second look can also let an unclear question pass. The question was mended in the same release. The price that is told before a run stays its cap. So a run that stops in a second look leaves no receipt for that owner.

## Carry list

1. R1 — [the form of a case and what passes](../../scripts/kit_reader_cases.py); [the gate-list page](../guide/gate-list-and-ci.md#g4); [the template's page on scenarios](../../module-template/diagnosis.md#d2). History only: that it narrows R2 of dec-0178.
2. R2 — [the form of a case and what passes](../../scripts/kit_reader_cases.py), its class `Receipt`.
3. R3 — pending: [item 9.54 of the rollout plan](../rollout-plan.md#s9-54).
