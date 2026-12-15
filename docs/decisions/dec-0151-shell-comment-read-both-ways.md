---
id: dec-0151-shell-comment-read-both-ways
type: task-record
title: A shell command is read with its comments and without them
status: inactive
stakes: process
decider: Eugene Chernyshov
---

# A shell command is read with its comments and without them

## Context

The shell gate of module [`const-interaction`](../requirements.md#const-interaction) asks before a listed command, such as `rm -rf` or `git push --force`. It cuts the text at each line break that stands outside quotes. It did not know shell comments. So the apostrophe of a comment opened a quote for the gate, and none for the shell.

```bash
# the trial's outputs
rm -rf scratch/runs
```

The gate read these two lines as one command that starts with `#`, and it passed. The shell ran the second line. A lone `"`, a backtick, a `$(`, a backslash at the comment's end and a heredoc operator in the comment did the same.

Scenario runs of the kit's skills showed it on 2026-12-15. A count over the sessions of this repository found four such commands in about 103,700, one of them above an `rm -rf`. Each passed with no question.

R11 of [dec-0066-interaction-reader-dials-and-entry-matching](dec-0066-interaction-reader-dials-and-entry-matching.md#r11) rules that a comment is read as text. So one that holds a separator and a listed command prompts. That record accepted a question too many. It did not see that a comment can also hide a command.

## Options

- **A. Add a reading.** The gate reads the command as before, and again without its comments. It adds what the second reading finds.
  - **Pros:** the gate can only ask more; the ruling of R11 stands; a mistake in the new reading hides nothing that the gate sees today.
  - **Cons:** more code in the reader, its most fragile part; a few more needless questions.
- **B. Leave comments out.** The gate reads the command without its comments alone.
  - **Pros:** the needless question of R11 ends too.
  - **Cons:** it replaces R11; a mistake in reading a comment then hides a real command. The comparison [res-0012-const-interaction](../research/res-0012-const-interaction.md) advised against it for that reason.
- **C. Declare a limit.** The module's document names the case, and the code stays.
  - **Pros:** no new code and no new risk.
  - **Cons:** a force push below an ordinary comment still runs with no question.

## Recommendation

The session recommended A. Reading a shell comment right took several rounds of review. Under B each mistake found on the way could have hidden a command that the gate catches today.

## Choice

The decider picked A in chat on 2026-12-15, with the words "A, add a reading".

## Ruling

<a id="r1"></a>**R1.** A command that holds a `#` is read as before, and again without its shell comments. What the second reading finds is added. Nothing that the first reading found is taken away.

<a id="r2"></a>**R2.** A comment is an unquoted `#` that starts a word, up to the end of its line. In a `${…}` no `#` is a comment. A heredoc operator in a comment mostly starts no heredoc in that reading.

<a id="r3"></a>**R3.** Shells differ on a `'` in a `${…}` that stands in double quotes. A command with such a form is read without its comments once in each way. That reading does not choose between the shells.

<a id="r4"></a>**R4.** One way of reading without comments reads no text twice, so a nested command does not multiply the work.

<a id="r5"></a>**R5.** A command found again is left out where one found before has the same words, alone or before its first word that opens with a `#`. So one command above or beside its comment is mostly one finding.

<a id="r6"></a>**R6.** A command that needs a `'` read in one way at one place and in the other way at another can stay hidden. So can one below a comment in or after backticks, or after a quote that spans lines. The module's document names the known forms as limits.

<a id="r7"></a>**R7.** R11 of [dec-0066-interaction-reader-dials-and-entry-matching](dec-0066-interaction-reader-dials-and-entry-matching.md#r11) stands. A comment is still read as text too, and one that holds a separator and a listed command still prompts.

## Applied

The commits of this record's branch apply every item, so the record is born `inactive`. The module takes a new version, and the shared package does not change.

<a id="r8"></a>**R8.** No new survey is made. Section 4 of [res-0012-const-interaction](../research/res-0012-const-interaction.md) surveyed where a `#` begins a comment, which forms are none and what other guards do. This change rests on it. Its verdict, to keep the reading, holds, so the mechanism is not reopened. What R2 and R3 say of a `${…}` was tried on bash, zsh and dash while this change was made.

## Carry list

1. R1 — [the module's invariant](../../modules/const-interaction/MODULE.md#t5); [the reader](../../modules/const-interaction/plugin/scripts/interaction_gate/tokens.py), `split`.
2. R2 — [the module's invariant](../../modules/const-interaction/MODULE.md#t5); [the reader](../../modules/const-interaction/plugin/scripts/interaction_gate/tokens.py), `_uncommented` and `_drop_heredocs`.
3. R3, R4 — [the module's invariant](../../modules/const-interaction/MODULE.md#t5); [the reader](../../modules/const-interaction/plugin/scripts/interaction_gate/tokens.py), `_Uncommented`.
4. R5 — [the module's invariant](../../modules/const-interaction/MODULE.md#t5); [the reader](../../modules/const-interaction/plugin/scripts/interaction_gate/tokens.py), `_add`.
5. R6, R7 — [the module's limit 4](../../modules/const-interaction/MODULE.md#t9).
6. R8 — history only: why this change made no survey.
