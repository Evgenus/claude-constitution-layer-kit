---
id: dec-0163-three-more-shell-forms-the-gate-reads
type: task-record
title: Three more shell forms the gate reads
status: inactive
stakes: process
decider: Eugene Chernyshov
---

# Three more shell forms the gate reads

## Context

The shell gate of module [`const-interaction`](../requirements.md#const-interaction) reads each `Bash` command before it runs. Since [dec-0162-a-second-walk-reads-a-command-the-readings-miss](dec-0162-a-second-walk-reads-a-command-the-readings-miss.md), a second walk reads a command in which the readings find nothing. A review of the kit in December 2026 found three forms in which a listed command still passed, though a shell runs it:

- **A heredoc in a `$(…)` that closes on its line.** In `x=$(cat <<EOF)` the shell gives the heredoc no body, so the lines after it run as commands. The walk took them as the body. A slip of the commit form, `git commit -m "$(cat <<'EOF')"`, does this. The same held in a `<(…)` or a `>(…)`.
- **A `"` in a heredoc body, then a backtick pair.** In a body whose end word is not quoted, a `"` is a plain character to bash and zsh. The walk opened a quote on it. A later pair that holds `\"` was then read one way only, and a listed command in it passed.
- **An array or `+=` assignment before a command.** The module's document said that a leading assignment is taken off, but the code knew only `name=`. So `arr[0]=1 git push -f` and `FOO+=:/x git push -f` passed.

The review found the three with made-up commands. No real command of the kit's sessions changes its answer under any of the fixes, as the section "Measures" shows. Each fix changes what the gate asks, so each is a ruling. The decider gave the go-ahead for all three on one branch, with one version and this one record. That was in chat on 2026-12-18, with the words "Yes, start the fix".

## 1. A heredoc whose `<<` stands in a `$(…)`, `<(…)` or `>(…)` that closes on its line

These options were put to the decider:

- **A. The walk ends the heredoc with its `$(…)`.** A waiting heredoc operator is dropped when the `$(…)` that holds it closes. Limit 4 names the `<(…)` form.
  - **Pros:** five lines of code close the forms in a `$(…)`, and the `<(…)` form is named.
  - **Cons:** a version and a paid eval run, for a form no real command showed. It leaves `x=(cat <<EOF)`, which bash runs.
- **A+. A, also for a `<(…)` and a `>(…)`, with no new limit.**
  - **Pros:** it closes the forms in a `<(…)` or a `>(…)` too.
  - **Cons:** 21 more lines of code, to teach the walk a form no session wrote. It leaves `x=(cat <<EOF)` and zsh's `<(case a in a) cat <<EOF;; esac)` to the general sentence of limit 4.
- **B. A, and the same in the first reading.**
  - **Pros:** both readings agree.
  - **Cons:** more code and no more questions, since the walk only adds. It was not built.
- **C. Name both forms in limit 4, with no code.**
  - **Pros:** no code and no version.
  - **Cons:** a slip of the commit form still runs a listed command with no question.
- **D. Change nothing,** since the last sentence of R4 of [dec-0162-a-second-walk-reads-a-command-the-readings-miss](dec-0162-a-second-walk-reads-a-command-the-readings-miss.md#r4) covers it.
  - **Pros:** no cost.
  - **Cons:** the walk stays at odds with R1 of that record and with the first sentence of limit 4.

The session recommended A. The rule on growth keeps out new machinery, and A adds none: it mends a mechanism the kit already has. The session told the decider that A+ is 21 more lines than A, for a form no session wrote. It said that two rarer forms stay with the general sentence of limit 4. It also said that any fix needs a version, a paid eval run and a record. The decider picked A+ in chat on 2026-12-18, with the word "B", the letter A+ had in the question.

A check of the fix then found that zsh's `case` form and a backslash-newline before the `(` still pass. So the module's document says "mostly" here, as it does for a `<<` in a `((…))`.

<a id="r1"></a>**R1.** In the walk, a heredoc operator in a `$(…)`, `<(…)` or `>(…)` that closes before its line ends is dropped when it closes. Such a heredoc has no body. The lines after it are read as commands, and a listed command there asks (D1). The walk tells a `<(` or a `>(` from a plain `(` by the `<` or `>` right before it. A body that starts inside the `$(…)`, `<(…)` or `>(…)` stays data, as before. So does the body of an operator that stands outside it.

<a id="r2"></a>**R2.** R1 holds mostly. A form the walk does not know falls to the general sentence of limit 4. Among such forms are `x=(cat <<EOF)`, a `case` pattern's `)` in a `<(…)` under zsh, and a backslash-newline before the `(`. The first reading does not change: it still drops the lines after such an operator, and the walk adds what it finds.

## 2. A backtick pair in a heredoc body

These options were put to the decider:

- **E. A pair is read both ways where a body lies below it.** One way takes `\"` as `"`, the other keeps it as written.
  - **Pros:** two lines close the nine made-up texts of the review.
  - **Cons:** it asks without need on eight made-up texts that no shell runs. Each holds a pair in a `"…"` in a `${…}` of a body, after `#`, `##`, `%`, `%%`, `/`, `?` or `:?`. Limit 4 gains a sentence. A `"` in a body still opens a quote.
- **A. In a body a `"` opens nothing.**
  - **Pros:** one condition, and the walk then sees what bash and zsh see.
  - **Cons:** a pair in a `"…"` in a `${…}` after `-`, `+` or `=`, with or without `:`, still passes, and bash runs it.
- **B. Name the form in limit 4.**
  - **Pros:** no code and no version.
  - **Cons:** nine made-up texts that a shell runs still pass.
- **C. Change nothing.**
  - **Pros:** no cost, and the last clause of limit 4 is broad.
  - **Cons:** the walk does not do what its docstring and the first sentence of limit 4 say.
- **D. A body that ends in a quote marks the walk lost.**
  - **Pros:** bodies are read as before.
  - **Cons:** a pair between two quotes and one in a `${…}` still pass. A body that only names the listed words asks.
- **G. A, and both ways only after `-`, `+` or `=`.**
  - **Pros:** it would close what E closes there, with none of its needless questions.
  - **Cons:** it was not built. The walk keeps no operator of a `${…}`, so G needs more code than E.

The session recommended E. Limit 4 errs toward examining more, so E's needless questions fit it, and A's misses do not. G would ask less, with more code, for texts no consumer wrote. The session told the decider that E asks without need on eight made-up texts that no shell runs. It also said that any fix needs a version, a paid eval run and a record. The decider picked E in chat on 2026-12-18, with the word "A", the letter E had in the question.

<a id="r3"></a>**R3.** In the walk, a backtick pair in a heredoc body is mostly read both ways: with `\"` as `"`, and as written. A form where it is not falls to the general sentence of limit 4. A `"` in a body still opens a quote for the walk.

<a id="r4"></a>**R4.** Limit 4 names the needless questions of R3. A pair in a `"…"` in a `${…}` of a body can ask where the shells read it one way only, as after `#`, `%` or `/`.

## 3. An array or `+=` assignment before a command

These options were put to the decider:

- **A. Widen the pattern of a leading assignment,** and give section 5 its examples.
  - **Pros:** one line of code closes the forms found, after `env` too.
  - **Cons:** a version and an eval receipt. A dials entry that starts with such a word fails to load, and the gate then asks nothing until it is removed. Some subscripts still pass.
- **B. Narrow section 5 to a leading `name=` assignment.**
  - **Pros:** no code.
  - **Cons:** `FOO+=:/x` keeps passing where `FOO=…` asks. B narrows R6 of [dec-0042-interaction-module-rulings](dec-0042-interaction-module-rulings.md#r6), so it needs a record too.
- **C. Change nothing.**
  - **Pros:** no cost, and no real command met it.
  - **Cons:** section 5 and R6 of that record claim a reading the code does not do.

The session recommended A. It mends a pattern the kit already has and adds no machinery. The session told the decider that a `wrappers` or `shells` entry `[a+=1]` then fails to load. The gate then asks nothing until it is removed, and no project is known to hold one. It said that a subscript with a blank or an operator still passes, under the general sentence of limit 4. It said that a version and a paid eval run follow. The decider picked A in chat on 2026-12-18, with the word "A".

A check of the fix then found a third dial that A reaches. A `destructive` entry such as `[FOO+=1, git, push]` now fails to load too, and its message names the entry to write. The decider was not told of this dial before the pick.

<a id="r5"></a>**R5.** A leading assignment that the reader takes off is `name=` or `name+=`, also with a subscript that holds no `]`, such as `a[0]=1` or `a[i]+=x`. The same holds for the settings that `env` takes before its program. So `arr[0]=1 git push -f`, `FOO+=:/x git push -f` and `env FOO+=1 git push -f` ask (D1).

<a id="r6"></a>**R6.** R5 holds mostly. Some subscripts are not taken off, such as one with an unquoted blank or an operator in it. A listed command after one falls to the general sentence of limit 4.

<a id="r7"></a>**R7.** A dials entry whose words start with such an assignment fails to load, at every entry point. In `wrappers` and in `shells` the first word is refused, as R14 of [dec-0066-interaction-reader-dials-and-entry-matching](dec-0066-interaction-reader-dials-and-entry-matching.md#r14) says. In `destructive` the gate reads the entry as the words after the assignment, and R1 of that record refuses it, its fix naming those words. No project is known to hold such an entry.

## 4. The older rulings on this gate

<a id="r8"></a>**R8.** This record widens R1 of [dec-0162-a-second-walk-reads-a-command-the-readings-miss](dec-0162-a-second-walk-reads-a-command-the-readings-miss.md#r1). The walk now mostly ends a heredoc with the `$(…)`, `<(…)` or `>(…)` that holds it, and mostly reads a backtick pair in a heredoc body both ways. R2 and R4 of [dec-0162-a-second-walk-reads-a-command-the-readings-miss](dec-0162-a-second-walk-reads-a-command-the-readings-miss.md#r2) stand. R4 of [dec-0162-a-second-walk-reads-a-command-the-readings-miss](dec-0162-a-second-walk-reads-a-command-the-readings-miss.md#r4) states the general sentence of limit 4. That sentence holds the forms that R2 and R6 of this record leave. R4 of this record adds to the needless questions that limit 4 names. With R5 of this record, the reader does what R6 of [dec-0042-interaction-module-rulings](dec-0042-interaction-module-rulings.md#r6) says of a leading assignment for more forms. R1 and R14 of [dec-0066-interaction-reader-dials-and-entry-matching](dec-0066-interaction-reader-dials-and-entry-matching.md#r1) stand, and by R7 of this record they refuse more entries.

<a id="r9"></a>**R9.** No new survey is made. The change rests on the runs named here. How the gate splits a command stays as [res-0012-const-interaction](../research/res-0012-const-interaction.md) surveyed it, so no mechanism is reopened.

## Measures

A check of each fix measured it alone, before the three were put on one branch. Its judge ran each made-up text in bash, zsh and dash, fenced off from every real program. `/bin/bash` there is version 3.2.

- **A heredoc in a `$(…)`.** Of 4,032 made-up texts, a shell ran the listed command in 2,352. The gate passed 1,260 of those before R1, and none with it. R1 also asks without need on 20 texts, each `$(cat <<-EOF) <<EOF` with a tab before `EOF`.
- **In a `<(…)` or a `>(…)`.** Of 2,016 made-up texts, a shell ran the listed command in 1,344. The gate passed 720 of those before R1, and none with it. R1 also asks without need on 12 texts, each `cat <(cat <<-EOF) <<EOF` with a tab before `EOF`.
- **A backtick pair in a heredoc body.** The gate passed nine made-up texts that bash or zsh runs before R3, and none with it.
- **An array or `+=` assignment.** The gate passed four made-up forms that bash runs before R5, and none with it.
- **Real commands.** These are the different `Bash` commands of the kit's own sessions. Of 19,131 that hold a `<<`, the gate asks about 557 before and with R1. Of 605 that hold a `<(` or `>(`, it asks about 11 before and with R1. Of 141,556 in all, it asks about 1,561 before and with R3. Of 1,850 that hold an array or `+=` assignment word, it asks about 39 before and with R5. In each set no answer differs.
- **Tests.** The module's tests on the branch give 112 passed and 30 skipped.

## Applied

The commits of this record's branch apply every item, so the record is born `inactive`. The module takes the version 0.1.13, and the shared package does not change.

## Carry list

1. R1 — [the module's invariant](../../modules/const-interaction/MODULE.md#t5); [the walk](../../modules/const-interaction/plugin/scripts/interaction_gate/walk.py), `_close`, `_ended` and `_shell`.
2. R2 — [the module's invariant](../../modules/const-interaction/MODULE.md#t5); [the module's limit 4](../../modules/const-interaction/MODULE.md#t9).
3. R3 — [the module's invariant](../../modules/const-interaction/MODULE.md#t5); [the module's limit 4](../../modules/const-interaction/MODULE.md#t9); [the walk](../../modules/const-interaction/plugin/scripts/interaction_gate/walk.py), `_take_whole` and `_step`.
4. R4 — [the module's limit 4](../../modules/const-interaction/MODULE.md#t9).
5. R5 — [the module's invariant](../../modules/const-interaction/MODULE.md#t5); [the reader](../../modules/const-interaction/plugin/scripts/interaction_gate/tokens.py), `ASSIGNMENT`, `_normalise` and `_after_wrapper`.
6. R6 — [the module's invariant](../../modules/const-interaction/MODULE.md#t5); [the module's limit 4](../../modules/const-interaction/MODULE.md#t9).
7. R7 — [the module's message table](../../modules/const-interaction/MODULE.md#t6), its row C5; [the dials](../../modules/const-interaction/plugin/scripts/interaction_gate/dials.py), `_refuse_stripped_first_word` and `_entry`.
8. R8, R9 — history only: what R1 to R7 change in older rulings, and why this change made no survey.
