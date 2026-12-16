---
id: dec-0155-unread-command-asked-about-whole
type: task-record
title: A command that the shell gate cannot read within its bounds is asked about as a whole
status: inactive
stakes: process
decider: Eugene Chernyshov
---

# A command that the shell gate cannot read within its bounds is asked about as a whole

## Context

The shell gate of module [`const-interaction`](../requirements.md#const-interaction) runs in a hook with a limit of 30 seconds. The platform cancels a hook past its limit, and the command then goes on with no question from the gate ([the hooks page](https://code.claude.com/docs/en/hooks#timeouts)). The deadline of R3 of [dec-0084-one-deadline-per-hook-run](dec-0084-one-deadline-per-hook-run.md#r3) bounds the waits of a hook run, not the gate's own reading.

The gate reads a command, and then each text inside it, such as a `$(…)` or the string of `bash -c`. That reading could grow in three ways:

- **A text was read more than once.** Two ways could lead to one text, and each text inside it was then read twice too.
- **A text grew.** The gate quotes the string of `env -S` again. In one nest a command of 386 characters became a text of 1.3 million.
- **A line was walked again for each heredoc operator in it.** One quoted word with 24,000 times `<<a`, 72,030 characters, was enough.

A review of the kit in December 2026 found it. A script fed the gate's hook made-up commands, each with `git push --force` on its first line, and stopped it at 30 seconds. On four of them, of 467 to 72,030 characters, it was stopped with no question. A nest that ends in Python's recursion error passed too, with exit 1.

No real command came near it. The reader was run over about 130,000 different shell commands of the kit's own sessions. The slowest took 0.03 seconds.

## 1. A command that outlasts the hook

- **A. Bound the reading and ask.** The gate remembers each text it read, stops at a bound, and asks about a command it did not read to its end.
  - **Pros:** the gate asks for every nest that was tried; no real command that was tried meets the bound.
  - **Cons:** a new question and a new message, for a case that no real command was seen to meet.
- **B. The memory alone.** The gate reads no text twice.
  - **Pros:** a small change; no new question; one command is no longer reported twice.
  - **Cons:** the growing nest and the line of heredoc operators still pass.
- **C. Declare a limit.** The module's document names the cases, and the code stays.
  - **Pros:** the least work; nobody writes such a command by accident, and whoever wants to pass the gate has easier ways.
  - **Cons:** a command of 467 characters still takes a forced push past the gate.
- **D. The platform's `onFailure`.** With `"block"`, the platform stops the action when a hook fails or times out ([the hooks page](https://code.claude.com/docs/en/hooks#block-the-action-when-a-hook-fails)).
  - **Pros:** one line in the hooks file covers every command that outlasts the hook.
  - **Cons:** it refuses and does not ask. It acts on each other failure too: with no shared package or a broken `constitution.yaml`, each shell command is refused, the one that mends it too. It needs Claude Code 2.1.295, and the kit pins 2.1.282. It was read and not tried.

The session recommended A, since the gate then asks for every nest that was tried, at no cost to a real command. The decider picked A in chat on 2026-12-16, with the words "A, bound and ask". D is a question for all the gates of the kit, and this record does not rule on it.

<a id="r1"></a>**R1.** The readings of one command go through 500,000 characters at most, beside five times its length. A walk over a line to a heredoc operator counts for a fiftieth of its characters and the later lines together, each line as one.

The number rests on a run of the bounded reader over 130,830 different commands of the same sessions. The most that one took is 22,200.

<a id="r2"></a>**R2.** A command past that bound, or past Python's recursion limit, is not read to its end. The gate asks about it as a whole, with a message of its own, and the scan is red on it. At `severity: warn` the gate reports it and lets it run. Where the list `destructive` is empty, the gate asks nothing and the scan is not red.

<a id="r3"></a>**R3.** Each way of reading, the one as written too, reads no text twice. So two equal findings may become one, and the gate still asks.

## 2. A long command that still outlasts the hook

A check of the fix built a command of 62,097 characters on which the hook was still stopped, in three runs of three. The reader joins a word again at each redirection in it, and the bound does not count that. The module's document had said 100,000 characters and more.

- **A. Mend the slow step.** The reader keeps a flag in place of the join.
  - **Pros:** about four lines; on a scratch copy that command took 4.4 seconds.
  - **Cons:** one more change in the reader, its most fragile part; a command of 400,097 characters is still stopped, so the limit stays.
- **B. Correct the text.** The module's document says it with no number.
  - **Pros:** no code; the text is true on a slower machine too.
  - **Cons:** such a command still runs with no question.

The session first recommended A. It then recommended B, since the decider had by then picked another change to this hook. That change is a clock that asks when the hook is late, and such a clock would cover each slow form. The clock is a change of its own, and this record rules nothing on it. The decider picked B in chat on 2026-12-16, with the words "B, correct the text".

<a id="r4"></a>**R4.** A long crafted command can still outlast the hook, and then no question is asked. The module's document says so as a limit and gives no length.

## 3. The older rulings on this gate

<a id="r5"></a>**R5.** This record changes two rulings of [dec-0151-shell-comment-read-both-ways](dec-0151-shell-comment-read-both-ways.md). It widens R4 of [dec-0151-shell-comment-read-both-ways](dec-0151-shell-comment-read-both-ways.md#r4), on the readings without comments, to the reading as written. It narrows R1 of [dec-0151-shell-comment-read-both-ways](dec-0151-shell-comment-read-both-ways.md#r1), by which nothing that the first reading found is taken away. For a command not read to its end, the one question on the whole stands in place of what was found.

<a id="r6"></a>**R6.** R7 of [dec-0042-interaction-module-rulings](dec-0042-interaction-module-rulings.md#r7) gives a matching command the teaching text of its entry and lets an unlisted one pass. Under R6 of [dec-0042-interaction-module-rulings](dec-0042-interaction-module-rulings.md#r6) the gate matches every subcommand, and the scan explains a command. All of this now holds for a command read to its end. For another, R2 stands in its place.

These other rulings on the reading were checked against the new code, and they stand for a command read to its end:

- **matching and shells:** R3, R8, R10 and R11 of [dec-0066-interaction-reader-dials-and-entry-matching](dec-0066-interaction-reader-dials-and-entry-matching.md#r3);
- **the string of `flock -c`:** R3 and R4 of [dec-0136-flock-string-read-as-shell-text](dec-0136-flock-string-read-as-shell-text.md#r3);
- **comments:** R2, R3, R5, R6 and R7 of [dec-0151-shell-comment-read-both-ways](dec-0151-shell-comment-read-both-ways.md#r2).

## Applied

The commits of this record's branch apply every item, so the record is born `inactive`. The module takes a new version, and the shared package does not change.

<a id="r7"></a>**R7.** No new survey is made. The change rests on the runs named here and on the platform's hooks page, read again on 2026-12-16. How the gate splits a command stays as [res-0012-const-interaction](../research/res-0012-const-interaction.md) surveyed it, so no mechanism is reopened.

## Carry list

1. R1 — [the module's invariant](../../modules/const-interaction/MODULE.md#t5); [the reader](../../modules/const-interaction/plugin/scripts/interaction_gate/tokens.py), `MOST_READ`, `split` and `_drop_heredocs`.
2. R2 — [the module's invariant](../../modules/const-interaction/MODULE.md#t5); [the module's message table](../../modules/const-interaction/MODULE.md#t6), its row D2; [the module's rows E1 and E2](../../modules/const-interaction/MODULE.md#t9); [the two modes](../../modules/const-interaction/plugin/scripts/interaction_gate/modes.py), `_read`.
3. R3 — [the module's invariant](../../modules/const-interaction/MODULE.md#t5); [the reader](../../modules/const-interaction/plugin/scripts/interaction_gate/tokens.py), `_Reading` and `_collect`.
4. R4 — [the module's limit 8](../../modules/const-interaction/MODULE.md#t9).
5. R5, R6 — history only: what R2 and R3 change in older rulings.
6. R7 — history only: why this change made no survey.
