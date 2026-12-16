---
id: dec-0158-a-late-shell-gate-asks-by-a-clock-of-its-own
type: task-record
title: A shell gate that is late asks about the whole command, by a clock of its own
status: inactive
stakes: process
decider: Eugene Chernyshov
---

# A shell gate that is late asks about the whole command, by a clock of its own

## Context

The shell gate of module [`const-interaction`](../requirements.md#const-interaction) runs in a hook before each `Bash` command. Until this change the hook had 30 seconds. The platform stops a hook that takes longer, and the command then runs ([the hooks page](https://code.claude.com/docs/en/hooks#timeouts)). On Claude Code 2.1.282 no message says so, to the user or to the model.

This happened twice in this repository's own sessions, on 2026-11-15 at 00:12 UTC, after 34.3 and 32.6 seconds. The whole machine was slow: the gates answered in seconds and not in tenths of one. Both commands were harmless. They are the only two in some 200,000 recorded runs of hooks before a tool call.

The gate's own deadline of 25 seconds did not help. It is R2 of [dec-0084-one-deadline-per-hook-run](dec-0084-one-deadline-per-hook-run.md#r2). It starts after Python and the imports, about 70 of 100 parts of a run, and is looked at only before a wait.

The shared page deferred the case, with the signal "the timeout hit". R23 of [dec-0105-template-gives-the-shapes-modules-fill](dec-0105-template-gives-the-shapes-modules-fill.md#r23) had put the deferral there. So the signal had fired. The same page spoke of a notice of the platform for a cut hook, which does not exist on 2.1.282.

## 1. What a late gate does

- **A. Correct the words, build nothing now.** The pages say that a late hook is silent.
  - **Pros:** a small edit; no known harm was done.
  - **Cons:** a listed command can still run unasked on a slow machine.
- **C. Ask when late.** The gate's start file keeps a clock and asks about the command.
  - **Pros:** the question comes where the gate's promise is, on every version of the platform.
  - **Cons:** it asks about harmless commands too, since it has not read them; it does not help where git is slow.
- **F. Report when late.** The gate says that it was late, and the command runs.
  - **Pros:** no needless question.
  - **Cons:** the model is not told; on 2.1.325 it takes away the platform's own warning.
- **D2. Let Claude Code refuse.** The field `onFailure` of the hooks file, with a few lines that let a command pass when the setup itself is broken.
  - **Pros:** the model reads why; a repair of the setup still works.
  - **Cons:** it needs Claude Code 2.1.295 or later, and the kit pins 2.1.282. It refuses and does not ask. The module's tests were not run with it.

Two more were dropped before the choice. A longer time limit alone (B) still cuts a later run in silence. The bare field (D) also refuses the command that mends a broken setup.

The session recommended A, sent out with the fix of [dec-0155-unread-command-asked-about-whole](dec-0155-unread-command-asked-about-whole.md). No harm was done, and each of the other three has a fault or must wait. The decider was told three things of C before the pick. It asks about harmless commands. Its first trial had let a delete run and left two tests red. And it does not help where git is slow. The decider picked C in chat on 2026-12-16, with the words "C, ask when late".

<a id="r1"></a>**R1.** The shell gate keeps a clock, the interval timer of the system. Its entry file starts it before anything that has to be installed is imported. A run with no answer when the clock ends it asks once about the whole command, unread. Once an answer is written, the clock does nothing.

<a id="r2"></a>**R2.** The clock rings 30 seconds and 50 seconds after the entry file starts. The hook's time limit is 90 seconds. The gate's own deadline is 55 seconds, so it does not end a late run before the clock. The 40 seconds after the last ring are for the start of `sh` and of Python, which no code can count.

<a id="r3"></a>**R3.** The question has a text of its own. Two cases hold once the dials are read. At `severity: warn` the user gets one line and the command runs. Where the list `destructive` is empty, nobody is asked.

<a id="r4"></a>**R4.** Four cases stay without a question. `sh` and Python need 40 seconds or more to start. The answer is written after the time limit. Git gives no answer in 3 seconds, which is a configuration failure as before. The system has no interval timer, as Windows.

## 2. A run that has not read the settings yet

Most of a slow run is the import of the shared package. So the clock can ring before the gate knows whether the project switched it off. The first form of the fix took that from the text of `constitution.yaml`, read by hand. In checks with random files it was silent where the true reader would have asked. The first form was so 1,376 times in 64,000 files, the second 237 times in 240,000. So this fix was narrowed and not mended a third time. A look for a missing file alone was weighed too. It can be wrong where git's setting `core.worktree` puts the repository's top elsewhere.

<a id="r5"></a>**R5.** A late run takes nothing from the dials file but by the dials' own reader. Where the dials are read at 30 seconds, they decide at once. Where they are not, the run goes on and may still give its own answer. At 50 seconds it ends, and asks where the dials are still not read.

The price is a needless question in a project that set `severity: warn`, that switched the gate off, or that has no `constitution.yaml`. It needs a run that does not come as far as the dials in 50 seconds.

## 3. What is departed from, and why

<a id="r6"></a>**R6.** A timeout is non-blocking in hook mode, as limit 2 of the shared limits says. For this gate the clock ends the run with a question before that. The reason: the limit's backstop is a later scan, and a shell command has none. A configuration failure still lets the command run, as R4 of [dec-0084-one-deadline-per-hook-run](dec-0084-one-deadline-per-hook-run.md#r4) says of one.

<a id="r7"></a>**R7.** The gate departs from five of the gate-script rules of the template, in the clock alone. The reason: the shared package and the gate's own code are not all loaded yet. Their import is what a slow machine spends its time on. At a later ring, the gate did not answer the one before. The rules stay as they are. Their page names this one exception.

- **Rule 2, one messages module.** The late texts stand in the module `clock`.
- **Rule 3, one exit.** An answer that the clock writes by itself ends the process there.
- **Rule 6, the preflight before a verdict.** Such an answer can come before the declared libraries are checked.
- **Rule 12, the output log.** Such an answer is in no log.
- **Rule 16, imports at the top.** The entry file imports the module `clock` before the shared package and its version check. Item 6 of [kit-shared-gate-code §2](../../shared/GATE.md#g2) and R5 of [dec-0099-shared-code-installed-as-a-pip-package](dec-0099-shared-code-installed-as-a-pip-package.md#r5) ask for the check first. They stand for all the rest of the module's package.

<a id="r8"></a>**R8.** The shared page's deferral of a run past its handler's timeout stays. It says that the shell gate asks before that, and that most others have a scan. Its signal is now a timeout hit by a gate's own work in a real session. The two cut runs do not count, since their whole machine was slow.

<a id="r9"></a>**R9.** This record narrows R4 of [dec-0155-unread-command-asked-about-whole](dec-0155-unread-command-asked-about-whole.md#r4). A long crafted command can still take the gate longer than 30 seconds, but then the gate asks about it, unread.

<a id="r10"></a>**R10.** No new survey is made. The change rests on runs on Claude Code 2.1.282 and 2.1.325, with a stand-in for the model. It also rests on the platform's hooks page, read on 2026-12-16. How the gate splits a command does not change.

## Applied

The commits of this record's branch apply every item, so the record is born `inactive`. Three module documents and comments of the shared package also lose the words that a spent deadline always ends before the platform's cut. The decider chose in chat on 2026-12-16 to send the change out on this branch.

## Carry list

1. R1 — [the module's invariant](../../modules/const-interaction/MODULE.md#t5); [the module's limit 12](../../modules/const-interaction/MODULE.md#t9); [the clock](../../modules/const-interaction/plugin/scripts/interaction_gate/clock.py), `start` and `stop`.
2. R2 — [the module's cost and budget](../../modules/const-interaction/MODULE.md#t6); [the clock](../../modules/const-interaction/plugin/scripts/interaction_gate/clock.py), `FIRST` and `LAST`; [the hooks file](../../modules/const-interaction/plugin/hooks/hooks.json).
3. R3 — [the module's message table](../../modules/const-interaction/MODULE.md#t6), its row D3; [the clock](../../modules/const-interaction/plugin/scripts/interaction_gate/clock.py), `answer`.
4. R4 — [the module's limit 12](../../modules/const-interaction/MODULE.md#t9).
5. R5 — [the module's limit 12](../../modules/const-interaction/MODULE.md#t9); [the clock](../../modules/const-interaction/plugin/scripts/interaction_gate/clock.py), `_ring` and `know`.
6. R6 — [the shared limits](../../shared/GATE.md#g4), limit 2; [the module's limit 12](../../modules/const-interaction/MODULE.md#t9).
7. R7 — [the gate-script rules](../../module-template/gate-script-rules.md), the opening; [the module's artifacts](../../modules/const-interaction/MODULE.md#t6), the row of the package; [the clock](../../modules/const-interaction/plugin/scripts/interaction_gate/clock.py), its docstring.
8. R8 — [the shared page](../../shared/GATE.md#g1), the deferred parts.
9. R9 — [the module's limit 8](../../modules/const-interaction/MODULE.md#t9). That this narrows the older record is history only.
10. R10 — history only: why this change made no survey.
