---
id: dec-0156-allow-rules-in-five-install-notes
type: task-record
title: Five install notes give allow rules for what their skills run, and none for the mover
status: inactive
stakes: process
decider: Eugene Chernyshov
---

# Five install notes give allow rules for what their skills run, and none for the mover

## Context

Beside modules [`const-locations`](../requirements.md#const-locations) and [`const-task-close`](../requirements.md#const-task-close), the skills of five modules have a session run a script by its path in the plugin. Four of them run a scan, which only reads. The skill of module [`const-change-cost`](../requirements.md#const-change-cost) runs the cost report. The skill of module [`const-referencing`](../requirements.md#const-referencing) also runs the mover, the script that moves a document and repairs its links.

On 2026-12-16 the kit tried these commands on Claude Code 2.1.282, with a stub server in the model's place. In mode `dontAsk` each was refused. In `claude -p` with no mode named, the scans and `cost-report.sh --trailer` were refused too. The five install notes named no allow rule for them, and no hook grants them.

So a project whose sessions cannot ask, and which wrote no rule of its own, loses these commands. Without the scan of module [`const-catalogs`](../requirements.md#const-catalogs), a session can give a new document a number that a deleted one held, and CI stays green. Where one command joins the cost report and the merge, the refusal stops the merge too.

R10 of [dec-0152-one-order-where-two-texts-disagreed](dec-0152-one-order-where-two-texts-disagreed.md#r10) gave two such rules in the note of module [`const-task-close`](../requirements.md#const-task-close). The decider had picked a rule in the note there, and not a hook. The choice was put as a pattern for these five modules too. This record follows it and does not ask it again. Sections 1 and 2 give the two choices that were open.

**The folder must be trusted.** The rules in a project's committed `.claude/settings.json` did not count until a person had trusted the folder. The same rules after `--allowedTools` needed no trust. The note of module [`const-task-close`](../requirements.md#const-task-close) did not say so.

**Not tested:** a session with a real model under these rules, and what it does after a refusal. Nor was a real pull request or a real marketplace install.

## 1. Whether a command that writes gets a rule

The choice was put for two commands: `cost-report.sh --pr` and the mover.

**The benefit is small.** The kit took the calls of earlier sessions, which had been allowed every command. It gave each again to Claude Code under the rules of the notes. For the mover it added a rule for the trial alone.

| command | sessions | first call allowed whole |
|---|---|---|
| scan of module [`const-catalogs`](../requirements.md#const-catalogs) | 34 | 11 |
| mover | 7 | 5 |
| scan of module [`const-referencing`](../requirements.md#const-referencing) | 8 | 0 |
| scan of module [`const-decision-records`](../requirements.md#const-decision-records) | 16 | 0 |
| cost report | 16 | 0 |

The refused calls join the command to another one, or hold its path in a shell variable. No earlier session ran the scan of module [`const-meta-types`](../requirements.md#const-meta-types).

**The risk of `--pr` is small.** It writes between its two markers in one pull request's description, where others read the costs.

**The risk of the mover is of another kind.** In the same trials, with a rule of its own, a session could run by files that it had moved itself:

- **The permission file taken away.** The session moved the project's permission file, and later wrote where that file had forbidden it.
- **Another file in its place.** The hooks of the new file ran in the same session.
- **A script among git's own hooks.** The session had been refused that script. The next commit ran it.

No `Edit` deny rule stops the mover. A rule held to the paths of one folder did not stop it. An allow rule for `git mv` opens as much.

The options:

- **A. Both get a rule.**
  - **Pros:** a session that cannot ask can rename a document. Without the rule it is refused `git mv` too.
  - **Cons:** the rule opens a way past the project's own denials. Only the note's warning stands against it.
- **B. `--pr` gets one, the mover none.**
  - **Pros:** a cost report that stands alone runs, at a small risk. The mover cannot reach the permission file or git's hooks.
  - **Cons:** the rule of `--pr` helps no call of the earlier sessions. A person makes each move, or the project writes a rule itself.
- **C. Neither.**
  - **Pros:** no command that changes a file or a forge gets a rule. No call of the earlier sessions loses by it against B.
  - **Cons:** the cost block needs a person too, though its risk is small.

The session recommended B. The mover helps most, but its risk is of another kind, and the narrower rule that was tried did not hold. The rule of `--pr` risks little. The decider picked B in chat on 2026-12-16, with the words "B, cost block only".

<a id="r1"></a>**R1.** Five modules give allow rules in their install notes, for a session that cannot ask. The rules are for what their skills run. The modules are [`const-catalogs`](../requirements.md#const-catalogs), [`const-change-cost`](../requirements.md#const-change-cost), [`const-decision-records`](../requirements.md#const-decision-records), [`const-meta-types`](../requirements.md#const-meta-types) and [`const-referencing`](../requirements.md#const-referencing). This is the pattern of R10 of [dec-0152-one-order-where-two-texts-disagreed](dec-0152-one-order-where-two-texts-disagreed.md#r10). The project writes the rules into its own permissions.

<a id="r2"></a>**R2.** A command that only reads gets a rule: the four scans, and `cost-report.sh --trailer`. Beside it stands the rule for an `echo` of the exit code.

<a id="r3"></a>**R3.** `cost-report.sh --pr` gets a rule too. It writes between its two markers in one pull request's description, and the note says that others read it.

<a id="r4"></a>**R4.** The mover of module [`const-referencing`](../requirements.md#const-referencing) gets no rule. Under one, a session could replace the project's own permission file, or put a script among git's own hooks. It could then run by them, and no `Edit` deny rule stops it. The note says so.

<a id="r5"></a>**R5.** `cost-report.sh --notes` and `setup-commit-log.sh` get no rule, since they wait for a person's word. `count-costs.sh --all` gets none, since it can install ccusage with `npm`.

<a id="r6"></a>**R6.** Each of the five states as a limit that such a session is refused the command, and names what stands behind it. For a catalog's number used again, and for the cost lines, nothing does.

<a id="r7"></a>**R7.** Each of the five notes says that a project's own list of allowed commands waits until a person trusts the folder. The note of module [`const-task-close`](../requirements.md#const-task-close), which gives such rules too, says the same.

## 2. Whether a note offers a `*` for the version

In a marketplace install the path in a rule holds the plugin's version, so the rule stops matching at every update. A `*` in that place goes on matching. The note of module [`const-task-close`](../requirements.md#const-task-close) offered it, and so did the first words of the five notes.

After the pick of section 1, runs of the same day showed that such a rule also lets other scripts through. Under the rule for the scan of module [`const-referencing`](../requirements.md#const-referencing) the mover moved a file. A rule from the note of module [`const-catalogs`](../requirements.md#const-catalogs) reached that mover too. Under the rules of the cost report, Claude Code let through `--notes`, `setup-commit-log.sh` and `count-costs.sh --all`. Their own check of the arguments then stopped them, and none did its work. With the version named, the same calls were refused.

- **A. Keep it, with a warning.**
  - **Pros:** the project writes the rule once, and it keeps working after updates.
  - **Cons:** a project that copies it can open the way to the mover, which the pick of section 1 wanted closed. Only a warning stands against that.
- **B. Drop it.**
  - **Pros:** a project that follows the notes cannot open the mover this way. A forgotten update fails safely, since the command is then refused.
  - **Cons:** one more step at every plugin update. Automatic runs lose these commands until someone does it. One sentence of dec-0152 is narrowed.

The session recommended B. It keeps the pick of section 1 true in practice, and its failure is a refused command, not an open door. Where projects update plugins often and nobody watches their CI, A is the more comfortable one. The decider picked B in chat on 2026-12-16, with the words "B, drop it".

<a id="r8"></a>**R8.** The five notes, and that of module [`const-task-close`](../requirements.md#const-task-close), offer no `*` for the version in an allow rule. Each says to write the rule anew at every update, and that with a `*` other scripts can run too.

<a id="r9"></a>**R9.** R8 narrows the last part of R10 of [dec-0152-one-order-where-two-texts-disagreed](dec-0152-one-order-where-two-texts-disagreed.md#r10), "and what a `*` in its place costs". The note still says what one costs, and no longer offers it. The rest of that ruling stands.

## Applied

The commits of this record's branch apply every item, so the record is born `inactive`. Each of the six modules takes a new version.

## Carry list

1. R1, R2 — [the install note of catalogs](../../modules/const-catalogs/plugin/INSTALL.md), step 4; [the install note of change-cost](../../modules/const-change-cost/plugin/INSTALL.md), step 4. Also [the install note of decision-records](../../modules/const-decision-records/plugin/INSTALL.md), step 5; [the install note of meta-types](../../modules/const-meta-types/plugin/INSTALL.md), step 4; [the install note of referencing](../../modules/const-referencing/plugin/INSTALL.md), step 5.
2. R3, R5 — [the install note of change-cost](../../modules/const-change-cost/plugin/INSTALL.md), step 4; [the limits of change-cost](../../modules/const-change-cost/MODULE.md#t9), limit 27.
3. R4 — [the install note of referencing](../../modules/const-referencing/plugin/INSTALL.md), step 6; [the limits of referencing](../../modules/const-referencing/MODULE.md#t9), limit 17.
4. R6 — [the limits of catalogs](../../modules/const-catalogs/MODULE.md#t9), limit 15; [the limits of change-cost](../../modules/const-change-cost/MODULE.md#t9), limit 27. Also [the limits of decision-records](../../modules/const-decision-records/MODULE.md#t9), limit 9; [the limits of meta-types](../../modules/const-meta-types/MODULE.md#t9), limit 7; [the limits of referencing](../../modules/const-referencing/MODULE.md#t9), limits 16 and 17.
5. R7, R8 — the five notes of item 1, at the same steps. Also [the install note of task-close](../../modules/const-task-close/plugin/INSTALL.md), step 5.
6. R9 — history only: it names the part of a ruling of dec-0152 that R8 narrows.
