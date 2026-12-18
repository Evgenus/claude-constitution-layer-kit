---
id: dec-0162-a-second-walk-reads-a-command-the-readings-miss
type: task-record
title: Where the shell gate's readings find no listed command, a second walk reads it, and an unclear command with an entry's words asks
status: inactive
stakes: process
decider: Eugene Chernyshov
---

# Where the shell gate's readings find no listed command, a second walk reads it, and an unclear command with an entry's words asks

## Context

The shell gate of module [`const-interaction`](../requirements.md#const-interaction) reads each `Bash` command before it runs. Several small walks split the command, and each knows a part of the shell. In some texts they lose their place. A listed command then ran with no question. These are some of the forms:

- **A blank in an unquoted `$(…)`.** `x=$(date -u) git push --force` passed, and so did `git -C $(git rev-parse --show-toplevel) push --force`.
- **A `$'…'` that holds an escaped quote.** `echo $'it\'s' && git push --force` passed.
- **A `case` in a `$(…)`.** Its `)` was taken as the end of the `$(…)`.

A review of the kit in December 2026 found it, with made-up commands. No harm is known. With the `$(…)` in double quotes, the gate asked.

## 1. What the gate does where its reading loses its place

These options were put to the decider:

- **F. A second walk beside the old reader, and a net.** Where the old reading finds nothing, one walk reads the text again. Where that one ends with something open, the gate looks for an entry's words.
  - **Pros:** it can only add a question, and no older test changes its answer.
  - **Cons:** much code for a rare harm, with two readers and one new message to keep. The old reader's faults and its needless questions stay. The gate's reading of a command takes about a third of a millisecond more.
- **A. The walk in place of the reader, and the net.**
  - **Pros:** the cause goes, with less code, and the old reader's needless questions end.
  - **Cons:** a mistake in the new walk hides what the gate sees today, and trials found such mistakes. Those found were mended, and nearly all losses left are run by dash alone.
- **C. Ask where the reader is lost and the text holds listed words.**
  - **Pros:** the reader stays, with little code. Of these options, only C asks about a heredoc fed to `bash -c "$(…)"`.
  - **Cons:** it misses a form where a later mark closes what the first one opened, and a `case`; it asks without need beside `x=$(mktemp -d)`.
- **D. A rule for each known form.**
  - **Pros:** small rules and no new message.
  - **Cons:** the next form passes, as a `case` did.
- **E. Name the forms as limits.**
  - **Pros:** no code, no version and no eval, and no harm is known.
  - **Cons:** `x=$(date -u) git push --force` still passes.

Three variants were named and not put as options of their own. They are F and A without the net, and C asking wherever the reader is lost. A parser from outside was not tried. `bashlex` is under GPLv3 or later, and each project would have to install `tree-sitter-bash`.

The session recommended F. The decider had this choice before, in [dec-0151-shell-comment-read-both-ways](dec-0151-shell-comment-read-both-ways.md), and picked "A, add a reading". A mistake in the new reading then hides nothing that the gate sees today, and the trials showed that such mistakes happen. The walk is the one of option A, so the old reader can be dropped later. The session told the decider the case against F: much code for a rare harm, and E if that weighs more. It also said that the judge of the made-up texts had let some reach real programs. So a few figures might be slightly off. The figures in the section "Measures" were measured again by a judge fenced off from every real program.

The decider picked F in chat on 2026-12-17, with the words "F, second walk". The decider then gave the go-ahead in chat on 2026-12-17, with the words "A, start now". The work was to start on a branch of its own. It was to merge after the change then under way, which released the shared package 2.8.0.

<a id="r1"></a>**R1.** Where the readings of the gate find no listed command, one walk reads the command again. It takes a quote, a `$'…'`, a backtick pair, a `$(…)` and a `${…}` each to its own end. It knows a `case` in a `$(…)`, and a `<<` in a `((…))` or `$((…))` on one line with at most two levels of parentheses inside. It leaves the comments out, and it reads a `'` in a `"${…}"` in both ways. A backslash-newline is joined, so digits after one can open a word as a redirection's descriptor. What the walk finds is asked about as a destructive command (D1). Where the readings find a listed command, the walk is not asked, and what they find is asked about as before.

<a id="r2"></a>**R2.** Where the walk finds nothing either, the text, or one inside it, can still end with a quote, a backtick pair, a `$(` or a `${` open. Where the text holds a `'` in a `"${…}"`, this counts only where both ways end so. The gate then looks for the words of an entry in their order, each a whole word. It also looks for one of the entry's flags after them, where the entry lists any. A short flag may stand in a cluster. A backslash-newline is joined first. Where the text holds them, the gate asks about the whole command with a message of its own (D4), and the scan exits 2. Where the list `destructive` is empty, nothing is asked.

<a id="r3"></a>**R3.** The walk has the two bounds of R1 of [dec-0155-unread-command-asked-about-whole](dec-0155-unread-command-asked-about-whole.md#r1), counted anew, and its two ways share the count. In the walk, a step to a heredoc's end word counts the characters it steps over, each for a fiftieth. A command past a bound of the walk, or past Python's recursion limit, is not read to its end. The gate asks about it as a whole (D2).

<a id="r4"></a>**R4.** The module's document names, as a limit, the forms that still pass. Among them are a command built from a variable, an `eval` or a `trap`, and a here-string. So is a heredoc body that feeds a shell. So is a command where one `"${…}"` needs a `'` read as a quote and another needs it read as a character. Both the readings and the walk are written by hand, so a form of the shell that neither knows can hide a command too. D4 asks only where the text then ends with something open.

## 2. The older rulings on this gate

<a id="r5"></a>**R5.** This record widens R1 of [dec-0155-unread-command-asked-about-whole](dec-0155-unread-command-asked-about-whole.md#r1). It adds a second count, the walk's own, with its own unit for a heredoc's end word. R2 of [dec-0155-unread-command-asked-about-whole](dec-0155-unread-command-asked-about-whole.md#r2) stands. This record narrows R6 of [dec-0155-unread-command-asked-about-whole](dec-0155-unread-command-asked-about-whole.md#r6). This also narrows R6 and R7 of [dec-0042-interaction-module-rulings](dec-0042-interaction-module-rulings.md#r6). R3 of [dec-0066-interaction-reader-dials-and-entry-matching](dec-0066-interaction-reader-dials-and-entry-matching.md#r3) calls another word or a `--` between an entry's words no match. By R2, such a text can still be asked about (D4). A command that the readings read to its end and that matches no entry can still be asked about, by R2.

<a id="r6"></a>**R6.** R1 of [dec-0151-shell-comment-read-both-ways](dec-0151-shell-comment-read-both-ways.md#r1) stands, with one more reading. The walk only adds, and nothing that the readings find is taken away. R3 of [dec-0151-shell-comment-read-both-ways](dec-0151-shell-comment-read-both-ways.md#r3) holds in the walk too. Most forms that R6 of [dec-0151-shell-comment-read-both-ways](dec-0151-shell-comment-read-both-ways.md#r6) names now ask, and R4 names those that still pass.

<a id="r7"></a>**R7.** These rulings on the reading stand. The module's tests that hold them pass unchanged.

- **Matching and shells:** R3, R8, R10 and R11 of [dec-0066-interaction-reader-dials-and-entry-matching](dec-0066-interaction-reader-dials-and-entry-matching.md#r3).
- **The string of `flock -c`:** R3 and R4 of [dec-0136-flock-string-read-as-shell-text](dec-0136-flock-string-read-as-shell-text.md#r3).
- **The clock of a late run:** every ruling of [dec-0158-a-late-shell-gate-asks-by-a-clock-of-its-own](dec-0158-a-late-shell-gate-asks-by-a-clock-of-its-own.md).

<a id="r8"></a>**R8.** No new survey is made. The change rests on the runs named here. How the gate splits a command stays as [res-0012-const-interaction](../research/res-0012-const-interaction.md) surveyed it, so no mechanism is reopened.

## Measures

A check of the fix measured it. Its judge ran each made-up text in bash, zsh and dash, fenced off from every real program. "Missed" counts the texts in which a shell ran a listed command and the gate let it pass. The number run by bash, version 3.2, stands in brackets.

- **A grammar of made-up commands,** seeds 3, 4 and 5, 12,000 texts each. A shell ran a listed command in 29,682 of the 36,000. The gate before this change missed 9,583 (8,197). With the walk it missed 144 (129). Of those, 138 had a backslash-newline before a redirection's descriptor. With the descriptor read as R1 says, 6 (4) were missed.
- **Two text makers of the review,** "forms" and "rough", seed 4242, 5,000 texts each. A shell ran a listed command in 4,389 and in 2,806. Before, the gate missed 603 (569) and 78 (72). With the walk it missed none.
- **A third text maker,** seed 4242, 5,000 texts. A shell ran a listed command in 3,594. Before, the gate missed 415 (380). With the walk it missed none.
- **Risky words in random order around a listed command,** seed 1, 20,000 texts, judged more loosely. A shell ran a listed command in 4,593. Before, the gate missed 194 (174), and with the walk 169 (150). Of those, 167 hold an `eval`, a variable or a word glued to an expansion.
- **Lost questions.** No text of these sets that the gate asked about before passes with the walk.
- **New questions on made-up texts that ran nothing listed.** On seeds 3, 4 and 5 of the grammar, the gate now asks about 696, 739 and 702 of them. D4 is the message for 205, 210 and 202.
- **Real commands.** The kit's own sessions hold 4,644 transcripts, with 138,245 different `Bash` commands. The gate asked about 1,495 before and about 1,496 with the walk. The one more is a D4 on a command of 6,862 characters with eight heredocs. None is asked about less, and none goes past a bound.
- **Time.** An ordinary command of 73 characters takes 0.293 ms through the gate's reading, against 0.165 ms before, as the median of 400 runs. Over 3,000 real commands the median is 0.818 ms against 0.487 ms. The 95th percentile is 3.122 ms against 2.213 ms. The whole hook takes 129.2 ms against 126.6 ms, as the median of 100 runs.

## Applied

The commits of this record's branch apply every item, so the record is born `inactive`. The module takes the version 0.1.12, and the shared package does not change.

## Carry list

1. R1 — [the module's invariant](../../modules/const-interaction/MODULE.md#t5); [the module's artifacts](../../modules/const-interaction/MODULE.md#t6), the row of the package; [the walk](../../modules/const-interaction/plugin/scripts/interaction_gate/walk.py), `read`, `_collect`, `_arithmetic` and `_unredirected`; [the two modes](../../modules/const-interaction/plugin/scripts/interaction_gate/modes.py), `_read`.
2. R2 — [the module's invariant](../../modules/const-interaction/MODULE.md#t5); [the module's message table](../../modules/const-interaction/MODULE.md#t6), its row D4; [the module's rows E1 and E2](../../modules/const-interaction/MODULE.md#t9); [the checks](../../modules/const-interaction/plugin/scripts/interaction_gate/checks.py), `holds`; [the messages](../../modules/const-interaction/plugin/scripts/interaction_gate/messages.py), `d4_not_followed`. Also [the install note](../../modules/const-interaction/plugin/INSTALL.md), the questions the gate asks; [the entry file](../../modules/const-interaction/plugin/scripts/check-destructive.py), its docstring.
3. R3 — [the module's invariant](../../modules/const-interaction/MODULE.md#t5); [the walk](../../modules/const-interaction/plugin/scripts/interaction_gate/walk.py), `read` and `_Way`.
4. R4 — [the module's limit 4](../../modules/const-interaction/MODULE.md#t9).
5. R5, R6, R7 — history only: what R1 to R3 change in older rulings, and which stand.
6. R8 — history only: why this change made no survey.
