---
id: dec-0148-cost-block-without-paths-and-moved-transcripts-logged
type: task-record
title: The reasons in a pull request's cost block name no session and no path, and the Stop hook logs a transcript's new place
status: inactive
stakes: process
decider: Eugene Chernyshov
---

# The reasons in a pull request's cost block name no session and no path, and the Stop hook logs a transcript's new place

A review of the modules in December 2026 found two faults in module [`const-change-cost`](../requirements.md#const-change-cost). It showed each by a run. The commits of this record's branch give the red and the green of both.

1. `cost-report.sh --pr` writes a block into a pull request's description. The block gave the reason of each commit with no count. Two of the five reasons held the session's id, and one of them held the full path of its transcript. So a public page could show a person's login and folder names.
2. Claude Code moves a session's transcript when the session enters a worktree that Claude Code created with git. The start log kept the old place. A commit made after the move got no count until the transcript came back or the session started again.

Each fault left one choice. Each was put to the decider in a message of its own, with lettered options, pros and cons and one recommendation.

## 1. What the block says of a commit with no count

- **A. The reason, with the session's id and no path.**
  - **Pros:** the author finds the session in the clone's logs at once.
  - **Cons:** the ids stand in public, and they show which commits came from one session.
- **B. The reason, with neither.**
  - **Pros:** a reviewer sees which commit has no count and why, and nothing of the person's machine.
  - **Cons:** each later change of a reason must be checked for what it makes public.
- **C. The total alone.**
  - **Pros:** it is all that the earlier ruling asks of the block, and no later reason can leak.
  - **Cons:** the reviewer does not read why, and the author needs a second command.

The session recommended C, since no later change can then leak. The decider picked B in chat on 2026-12-15, with the words "B, reason only". The pick differs from the recommendation. The record keeps the objection: a later reason can leak again. A fixture of the module now types each reason by hand, so a changed reason turns it red.

<a id="r1"></a>**R1.** The block of `--pr` gives each commit of the range with no count one line, with its reason. The line holds no session id and no path.

<a id="r2"></a>**R2.** Where the block is printed and not written, standard output holds the block alone. The note that says why it is printed goes to standard error. Of what the module's commands print, a session pastes the block alone into a pull request.

<a id="r3"></a>**R3.** The plain report, run with no flag, still names the session and the path.

## 2. How the count finds a transcript that moved

- **A. The count looks in the folders beside the logged one.**
  - **Pros:** it mends commits already logged, and a session that ends no turn after the move.
  - **Cons:** it is the larger change. It leans on how the platform lays out its folders, and needs a rule for a folder it may not read.
- **B. The `Stop` hook logs the new place.**
  - **Pros:** the platform names the place, and the count asks no other folder. It is the smaller change.
  - **Cons:** it misses a session that neither ends a turn after the move nor starts again. It misses one that `/cd` took to another repository, whose hook then works there.
- **C. Both.**
  - **Pros:** it misses least.
  - **Cons:** it has the costs of the two.

The session recommended B, with A as the way back if a `Stop` event did not name the new place. The decider picked that in chat on 2026-12-15, with the words "As recommended B with fallback to A". On the same day a live session, with the fix loaded, entered a worktree, committed and ended its turn. The start log gained the new place, and the commit was counted.

<a id="r4"></a>**R4.** At a turn's end, the count of that session reads the transcript's path from the hook's event. Where no start line of the session holds that path, it adds one, with the source `stop`. The count and the report read every logged place.

<a id="r5"></a>**R5.** No start is made up. A session with no start line gets none at a turn's end, and the added line is never dated before the session's start. An event of another session, or one with no path, adds no line.

<a id="r6"></a>**R6.** What this way misses is a limit the module states. The report names each commit that is left with no count.

<a id="r7"></a>**R7.** Option A was the way back for the case that a live `Stop` event did not name the new place. The event named it, so A was not built.

## Earlier rulings added to

<a id="r8"></a>**R8.** R14 of [dec-0117-change-cost-module-rulings](dec-0117-change-cost-module-rulings.md#r14) puts the counted commits and their total into the block. R1 of this record adds a line for each commit with no count. The rest of that ruling stands.

<a id="r9"></a>**R9.** R7 of [dec-0116-tokens-per-commit-counted-by-ccusage](dec-0116-tokens-per-commit-counted-by-ccusage.md#r7) has the `SessionStart` hook write the start log. By R4 of this record the `Stop` hook adds a line to it too. The rest of that ruling stands.

## Applied

The commits of this record's branch apply every item, so the record is born `inactive`. The module takes one new version, and the shared package does not change.

## Carry list

1. R1 — [the module's reading of row A15.7](../../modules/const-change-cost/MODULE.md#t3); [its messages](../../modules/const-change-cost/MODULE.md#t6), row J14.
2. R2 — [the module's messages](../../modules/const-change-cost/MODULE.md#t6), row J15; [its skill](../../modules/const-change-cost/plugin/skills/share-costs/SKILL.md), section 6.
3. R3 — [the module's messages](../../modules/const-change-cost/MODULE.md#t6), row J11.
4. R4 — [the module's reading of row A15.5](../../modules/const-change-cost/MODULE.md#t3); [its package](../../modules/const-change-cost/MODULE.md#t6), the part `counting`; [requirement A15.5](../requirements.md#a15-5); [the report's code](../../modules/const-change-cost/plugin/scripts/change_cost_gate/report.py), `reason_of`.
5. R5 — [the module's reading of row A15.5](../../modules/const-change-cost/MODULE.md#t3); [its fixture](../../modules/const-change-cost/MODULE.md#t10), row T36; [the code](../../modules/const-change-cost/plugin/scripts/change_cost_gate/logs.py), `append_place`.
6. R6 — [the module's limits](../../modules/const-change-cost/MODULE.md#t9), limit 25.
7. R7 — history only: a way back whose condition was tested once and did not occur.
8. R8, R9 — history only: they name the parts of two rulings that R1 and R4 add to.
