---
id: dec-0173-change-cost-diagnosis-reads-its-whole-block
type: task-record
title: The diagnosis of const-change-cost reads the module's whole block of the dials file
status: inactive
stakes: process
decider: Eugene Chernyshov
---

# The diagnosis of const-change-cost reads the module's whole block of the dials file

## Context

R11 of [dec-0117-change-cost-module-rulings](dec-0117-change-cost-module-rulings.md#r11) rules that the module has no dials of its own. It also rules that no entry but the effect report reads the dials file. R11 of [dec-0164-module-diagnosis-by-checks-and-scenarios](dec-0164-module-diagnosis-by-checks-and-scenarios.md#r11) gives the module the dial `accepted`, and narrows only the first of those two points. The rest of that ruling stands. [dec-0172-a-price-for-each-model-that-ccusage-does-not-know](dec-0172-a-price-for-each-model-that-ccusage-does-not-know.md#r10), which landed while this record waited, gave the module a second dial, `pricing_overrides`. The count and the start hook read the file for it. The count refuses a key of the block that nothing reads.

The diagnosis of the wave, item 9.46 of the rollout plan, must read `accepted`. Its check D6 also reads the module's other keys, as the plan's row for the module asks: "keys nothing reads". It names `log_dir`, which only the effect report follows and which can stop that report, and `severity`, which changes nothing. The build session found that this reading goes past the narrowing, and put the choice to the decider in chat on 2026-12-23.

## Options

- **A. Record a widening.** A record rules that the diagnosis may read the module's whole block.
  - **Pros:** the plan's row stays whole; the ruling is stated outright, not read into R11.
  - **Cons:** one more record and one more yes; record numbers can collide across the wave.
- **B. Read `accepted` only.** Check D6 is removed, and the diagnosis reads nothing of the block but `accepted`.
  - **Pros:** no new ruling; the rest of the earlier ruling holds as written.
  - **Cons:** a `log_dir` that git does not ignore stops the effect report, and nothing tells the person; keys that nothing reads stay unsaid.
- **C. Read the narrowing of dec-0164 as covering it.** No record; one line in the commit message.
  - **Pros:** the cheapest.
  - **Cons:** it rests on a reading of a ruling, and the decider has preferred explicit rulings to readings.

## Recommendation

A, by the build session: it keeps what the plan asks for and states the ruling outright.

## Choice

A, by the decider in chat on 2026-12-23: "A: record a widening".

## Ruling

<a id="r1"></a>**R1.** The diagnosis of [`const-change-cost`](../requirements.md#const-change-cost) reads the module's whole block of the dials file as it is written, through the shared reader that the effect report uses. It reads `accepted` for its runner and its check D9. Its check D6 reads `log_dir` and `severity`, the two keys that every namespace may hold. A key that nothing reads is refused by the count, and the start hook says so. Check D2 passes that line on. The count takes `accepted` as a known key and does nothing with it. This narrows R11 of [dec-0117-change-cost-module-rulings](dec-0117-change-cost-module-rulings.md#r11). R11 of [dec-0164-module-diagnosis-by-checks-and-scenarios](dec-0164-module-diagnosis-by-checks-and-scenarios.md#r11) narrows it too. So does R10 of [dec-0172-a-price-for-each-model-that-ccusage-does-not-know](dec-0172-a-price-for-each-model-that-ccusage-does-not-know.md#r10). No dial touches a rule of the count, and the rest of the ruling it narrows stands.

## Applied

The commit that creates this record states R1 in section 7 and in item 22 of section 4 of the module's document. So the record is born `inactive`.

## Carry list

1. R1 — [the module's document §7](../../modules/const-change-cost/MODULE.md#t7), and its item 22 of [§4](../../modules/const-change-cost/MODULE.md#t4).
