---
id: dec-0174-change-cost-diagnosis-reads-its-whole-block
type: task-record
title: The diagnosis of const-change-cost reads its whole block, and a stand-in departs from six script rules
status: inactive
stakes: process
decider: Eugene Chernyshov
---

# The diagnosis of const-change-cost reads its whole block, and a stand-in departs from six script rules

This record answers two questions of the change that gives the module its diagnosis. The second came up in the audit of that change, before this record was accepted.

## 1. What the diagnosis may read of the dials file

### Context

R11 of [dec-0117-change-cost-module-rulings](dec-0117-change-cost-module-rulings.md#r11) rules that the module has no dials of its own. It also rules that no entry but the effect report reads the dials file. R11 of [dec-0164-module-diagnosis-by-checks-and-scenarios](dec-0164-module-diagnosis-by-checks-and-scenarios.md#r11) gives the module the dial `accepted`, and narrows only the first of those two points. The rest of that ruling stands. [dec-0172-a-price-for-each-model-that-ccusage-does-not-know](dec-0172-a-price-for-each-model-that-ccusage-does-not-know.md#r10), which landed while this record waited, gave the module a second dial, `pricing_overrides`. The count and the start hook read the file for it. The count refuses a key of the block that nothing reads.

The diagnosis of the wave, item 9.46 of the rollout plan, must read `accepted`. As the build session planned it, its check D6 also reads the other keys of the block. It tells `log_dir`, which only the effect report follows and which can stop that report. It also tells `severity`, which changes nothing, and each key that nothing reads. The build session found that this reading goes past the narrowing, and put the choice to the decider in chat on 2026-12-23.

### Options

- **A. Record a widening.** A record rules that the diagnosis may read the module's whole block.
  - **Pros:** check D6 stays whole; the ruling is stated outright, not read into R11.
  - **Cons:** one more record and one more yes; record numbers can collide across the wave.
- **B. Read `accepted` only.** Check D6 is removed, and the diagnosis reads nothing of the block but `accepted`.
  - **Pros:** no new ruling; the rest of the earlier ruling holds as written.
  - **Cons:** a `log_dir` that git does not ignore stops the effect report, and nothing tells the person; keys that nothing reads stay unsaid.
- **C. Read the narrowing of dec-0164 as covering it.** No record; one line in the commit message.
  - **Pros:** the cheapest.
  - **Cons:** it rests on a reading of a ruling, and the decider has preferred explicit rulings to readings.

### Recommendation

A, by the build session: it keeps the whole check and states the ruling outright.

### Choice

A, by the decider in chat on 2026-12-23: "A: record a widening".

### Ruling

<a id="r1"></a>**R1.** The diagnosis of [`const-change-cost`](../requirements.md#const-change-cost) reads the module's whole block of the dials file as it is written, through the shared reader that the effect report uses. It reads `accepted` for its runner and its check D9. Its check D6 reads `log_dir` and `severity`, the two keys that every namespace may hold. A key that nothing reads is refused by the count, and the start hook says so. Check D2 passes that line on. The count takes `accepted` as a known key and does nothing with it. This narrows R11 of [dec-0117-change-cost-module-rulings](dec-0117-change-cost-module-rulings.md#r11). R11 of [dec-0164-module-diagnosis-by-checks-and-scenarios](dec-0164-module-diagnosis-by-checks-and-scenarios.md#r11) narrows it too. So does R10 of [dec-0172-a-price-for-each-model-that-ccusage-does-not-know](dec-0172-a-price-for-each-model-that-ccusage-does-not-know.md#r10). No dial touches a rule of the count, and the rest of the ruling it narrows stands.

## 2. How the false forge meets the gate-script rules

### Context

Two scenarios of the diagnosis need a pull request, and must not reach a real forge. So they copy `forge.py`, which the plugin ships, into the run as its `gh`. The gate-script rules say that every Python script a module ships follows all sixteen, with a clock as the one exception. The file departed from eight of them. The module's document said that it is no script of the module, which is not so.

### Options

- **A. A narrow exception.** The rules page lets such a stand-in depart from rules 1, 2, 3, 4, 6 and 12 alone. The file is made to follow rules 9 and 10.
  - **Pros:** the file stays simple and close to the real `gh`; the departure is written down; another module can use the same exception.
  - **Cons:** the rules page gets a second exception; the kit keeps one more ruling.
- **B. Follow all sixteen rules.** The file is written again as a full script of the kit.
  - **Pros:** no new exception.
  - **Cons:** more code; the stand-in must load the shared package and write a log in the run.
- **C. Keep it as text inside another file.** The scenario writes that text out as a program.
  - **Pros:** no separate script is shipped.
  - **Cons:** it hides the question; the lint and the type check no longer see the code.

### Recommendation

A, by the build session: the six excused rules are made for gates, and this file is not one. The two rules that help here are followed.

### Choice

A, by the decider in chat on 2026-12-27: "A: narrow exception".

### Ruling

<a id="r2"></a>**R2.** A scenario of a diagnosis may copy a stand-in into its run, in the place of a program from outside the kit. The stand-in may depart from six of the gate-script rules: 1, 2, 3, 4, 6 and 12. With rule 1 goes item 6 of [kit-shared-gate-code §2](../../shared/GATE.md#g2). The clauses of rule 1 on `sys.path` and on `__file__` hold for it all the same. The reasons are three. A session starts the copy by itself, with nothing of the plugin beside it. It answers with the words, the flags and the exit codes of the program it stands for. And it is no gate, so no log of the kit needs its output. The other ten rules hold for it. The module's document names the file and the rules. R7 of [dec-0158-a-late-shell-gate-asks-by-a-clock-of-its-own](dec-0158-a-late-shell-gate-asks-by-a-clock-of-its-own.md#r7) made the exception for a clock. That one stands, so the rules' page now names two.

## Applied

The branch that brings this record states R1 in section 7 and in item 22 of section 4 of the module's document. So the record is born `inactive`. R2 was added before the record was accepted. The same branch states it in the rules' page and in section 6 of the module's document. [Rule 14 of kit-gate-script-rules](../../module-template/gate-script-rules.md#r14) asks that each text be typed in a test. The audit's next readings found some that were not, and the tests now type them.

## Carry list

1. R1 — [the module's document §7](../../modules/const-change-cost/MODULE.md#t7), and its item 22 of [§4](../../modules/const-change-cost/MODULE.md#t4).
2. R2 — [the gate-script rules](../../module-template/gate-script-rules.md), the opening; [the module's document §6](../../modules/const-change-cost/MODULE.md#t6), the paragraph on the gate-script rules.
