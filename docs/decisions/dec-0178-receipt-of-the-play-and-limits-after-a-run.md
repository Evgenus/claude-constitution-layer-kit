---
id: dec-0178-receipt-of-the-play-and-limits-after-a-run
type: task-record
title: A free check holds a receipt of the macOS play, and a known limit written after a reader run leaves its receipt fresh
status: inactive
stakes: process
decider: Eugene Chernyshov
---

# A free check holds a receipt of the macOS play, and a known limit written after a reader run leaves its receipt fresh

Both questions are about proofs that CI cannot make by itself. A person makes the proof on a Mac, a file in the repository says so, and a free check holds that the file is current. The decider picked the release that brings both, in chat on 2026-12-28: "B, release now". The session's plan of that day, which they had read, listed both. It said that the second needs their decision. How each is made is the session's proposal, and the yes on this change covers it.

## 1. The play on macOS

R31 of [dec-0164-module-diagnosis-by-checks-and-scenarios](dec-0164-module-diagnosis-by-checks-and-scenarios.md#r31) names the changes that owe a play of the made-up runs on macOS. It ends with "Review holds this". R7 of [dec-0168-a-clean-reader-and-shared-parts-of-the-diagnoses](dec-0168-a-clean-reader-and-shared-parts-of-the-diagnoses.md#r7) put a receipt off until that change had landed. It landed on 2026-12-26.

- **A. Leave it to review.**
  - **Pros:** no code.
  - **Cons:** twelve modules owe a play after each change of the runner, and nobody can see which was played.
- **B. A receipt, and a check that is red where it is missing or stale.**
  - **Pros:** a forgotten play is seen in CI.
  - **Cons:** a change of the runner makes the receipts of all twelve modules stale at once.

The session recommended B, since a play costs time on a Mac and no money.

<a id="r1"></a>**R1.** A play that held, made whole and with the pinned Claude Code, writes a receipt that is committed. There is one for the machine part and one for each module that ships a diagnosis. The receipt holds a hash of what was played. A free check is red where a receipt is missing or stale, or where something did not hold in that play. It holds that a play was declared, never that it was made. This replaces the last sentence of R31 of [dec-0164-module-diagnosis-by-checks-and-scenarios](dec-0164-module-diagnosis-by-checks-and-scenarios.md#r31). The rest of that ruling stands. The check asks for a play on each change of a hashed file, so on more changes than that ruling names. A change of a scenario that the hash leaves out still owes a play, and review holds that.

## 2. A known limit written after a run

R12 of [dec-0168-a-clean-reader-and-shared-parts-of-the-diagnoses](dec-0168-a-clean-reader-and-shared-parts-of-the-diagnoses.md#r12) rules on the receipts of the reader's cases. Such a receipt goes stale with the cases. A made-up case may carry a `limit`, one line which says that the reader is known to get it wrong. Such a line is mostly written after the run that showed the miss. The line was part of the hash, so writing it asked for the same paid run once more. The reader never gets the line, so that run could show nothing new.

- **A. Leave it.**
  - **Pros:** every change of the cases file asks for a run.
  - **Cons:** a paid run that shows nothing.
- **B. Take the line out of the hash.**
  - **Pros:** the smallest change. The check reads the limits as they stand, so a miss with no limit stays red.
  - **Cons:** the hashes of all receipts change once. A line can accept a miss with no new run. A line on a case that did not miss asks for none either.
- **C. Keep it in the hash, and let a new line pass only where the case missed in that run.**
  - **Pros:** a line on a case that did not miss still asks for a run.
  - **Cons:** more code. The run it asks for would show no more than under B.

The session recommended B. The plan had named C, and B came out simpler while the change was made.

<a id="r2"></a>**R2.** A case's `limit` is no part of the hash of a receipt of the reader's cases. So one written, changed or taken out after a run leaves the receipt fresh. A case that missed in that run and has no limit is red, as before. A real message can have no limit, as before. This narrows the words "the cases" in R12 of [dec-0168-a-clean-reader-and-shared-parts-of-the-diagnoses](dec-0168-a-clean-reader-and-shared-parts-of-the-diagnoses.md#r12).

## Applied

The change of this record applies both. The ten receipts of the reader's cases got their new hashes in the same commit. No run was made for it. Each receipt was first shown to be fresh under the old hash, and nothing in it changed but the hash. The first receipts of the play are written before the merge of this change.

## Carry list

1. R1 — [the gate-list page](../guide/gate-list-and-ci.md#g1). History only: that it replaces a sentence of R31 of dec-0164.
2. R2 — [the template's page on scenarios](../../module-template/diagnosis.md#d2); [the gate-list page](../guide/gate-list-and-ci.md#g4); [the form of a case](../../scripts/kit_reader_cases.py). History only: that it narrows R12 of dec-0168.
