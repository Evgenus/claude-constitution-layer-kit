---
id: dec-0173-one-frame-for-the-checks-of-the-kit
type: task-record
title: The checks of the kit stand on one frame
status: inactive
stakes: process
decider: Eugene Chernyshov
---

# The checks of the kit stand on one frame

## Context

The kit has 25 checks of its own, the scripts `scripts/check-*.py`. Each prints its findings in one form and ends with the exits 0, 1 or 2. Yet each held its own copy of the code that does so. The two newest shared a frame in `scripts/kit_code_health.py`, made for those two alone.

On 2026-12-26 the agent `code-health-reader` compared the other 23 with that frame. The exits had the same text in all 21 that define them, and the error class in 14 of 17. Five held one same function that reads a file, and seven the same command line. The functions that print the report differed in every check, and so did all the classes of a finding but one. The difference was mostly the place of a finding and the words of the green line.

The gate of [dec-0171-unused-code-and-new-copies-held-by-two-gates](dec-0171-unused-code-and-new-copies-held-by-two-gates.md) is red for new copies alone. So the old ones would have stayed.

## Options

- **A. Share only the code that is exactly the same.**
  - **Pros:** fewer copies, and no message changes.
  - **Cons:** one more pull request over most of the checks; the report and the finding still stand in each.
- **B. Make all the checks work the same way.** The older ones move onto the frame of the two newest.
  - **Pros:** every check looks alike, and a new one has one pattern to follow.
  - **Cons:** much work; the session expected many messages and tests to change.
- **C. Do nothing more.**
  - **Pros:** no work and no risk.
  - **Cons:** a fix in one copy is repeated by hand in the others.

## Recommendation

The session recommended A. It removes the real copies and changes nothing a person sees.

## Choice

The decider chose B in chat on 2026-12-27. The first reading of all 23 checks then showed the cost to be smaller than the session had said. A frame that takes the place, the words and the counts from the check lets almost every message stay as it was.

## Ruling

<a id="r1"></a>**R1.** Every check of the kit, `scripts/check-*.py`, stands on one frame, `scripts/kit_check.py`. The frame holds the exits, the error that means a check could not run, and the finding. It also holds the report, the two BROKEN lines, the command line and the count of a self-test's cases. A check takes these parts from it and writes none of them itself, save as R2 says. A new check is written on it.

<a id="r2"></a>**R2.** A check keeps what it alone knows: how it judges, and its words. It may write code of its own for a part where it needs another form, or facts that the frame's finding does not hold. The docstring of that code, or a comment at it, says what it needs. What a failed case of a self-test prints under its line is the check's own.

<a id="r3"></a>**R3.** Review holds R1 and R2, and no check does. The gate for new copies of code is red for a part of the frame that a change copies in ten lines or more. It is not red where the change declares the copy.

<a id="r4"></a>**R4.** The move changes no message, save these:

- `check-reader-receipts` prints both BROKEN lines at a wrong command line, as every other check. It printed the first alone.
- `check-yaml-style` prints its BROKEN lines on standard output, and always both.
- `check-schema-mirror` counts its reds as findings, no longer as disagreements.
- `argparse` of Python adds its usage text on standard error at a wrong command line. No check lets it through now.
- `check-rollout-status` has the frame's words for a plan that is not UTF-8. A plan that cannot be opened is BROKEN there, where it ended in a traceback.
- `check-dials-schema` has one case more in its self-test. It proves that a failed case makes a self-test red, since every self-test now rests on one count.
- `[FAIL]` is the line of a failed case in a self-test. What some checks print under it has another layout.

## Applied

The commits of the branch `work/one-check-frame` move the checks, and the commit that creates this record states the rulings in the documents below. The output of each self-test was compared with its output before the move, line by line. The one new case is the only difference.

A verifier and the agent `code-health-reader` read the branch on 2026-12-27. The verifier made the shared count always green on a copy, and no self-test turned red. The new case of `check-dials-schema` closes that hole. The reader named two more groups of copies, and this change leaves both. One is the throwaway git repository that many self-tests make, each in its own way. The other is the error of `scripts/kit_module_doc.py`, which many checks turn into their own by hand.

The record is born `inactive`.

## Carry list

1. R1 — [kit-gate-list-and-ci](../guide/gate-list-and-ci.md#g1), the paragraph on the frame. Also [`scripts/kit_check.py`](../../scripts/kit_check.py), its docstring.
2. R3 — [kit-gate-list-and-ci](../guide/gate-list-and-ci.md#g1), the paragraph on the frame. Also [kit-gate-list-and-ci](../guide/gate-list-and-ci.md#g5), the paragraph on copies.
3. R2 — [`scripts/kit_check.py`](../../scripts/kit_check.py), its docstring. Also [kit-gate-list-and-ci](../guide/gate-list-and-ci.md#g1), the paragraph on the frame.
4. R4 — history only: what one change did to the lines that some checks print.
