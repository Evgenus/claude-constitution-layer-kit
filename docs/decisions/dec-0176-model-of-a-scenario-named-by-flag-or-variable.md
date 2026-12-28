---
id: dec-0176-model-of-a-scenario-named-by-flag-or-variable
type: task-record
title: The model of a scenario may be named by a flag or by the variable ANTHROPIC_MODEL, and the flag wins
status: active
stakes: process
decider: Eugene Chernyshov
---

# The model of a scenario may be named by a flag or by the variable ANTHROPIC_MODEL, and the flag wins

## Context

A scenario of a diagnosis runs a session of Claude Code in a copy of the project. That session uses the model that the project's settings name. Where they name none, it uses the default of the account that signs in. So says item 10 of [kit-shared-diagnosis §8](../../shared/DIAGNOSE.md#g8). A person who wants one run on another model must edit the settings of the clone, or of a copy.

The first trial of every diagnosis on the kit itself stopped on 2026-12-28. The decider had asked which model runs the scenarios. The answer was the account's default, since the kit's settings name none.

The same day the decider asked whether `diagnose.sh` takes the model as a parameter. It does not. The session then tried the variable `ANTHROPIC_MODEL` with Claude Code 2.1.282, through the real fence and a stand-in for the model. The variable had no effect. The runner builds the environment of a session from nothing, so the variable never reaches Claude Code. In a control, the variable was put into that environment by a patch. Claude Code then asked for the named model, though the project's settings named another.

## Options

- **A. The project's settings alone, as today.** Nothing changes. A person edits `model` in the settings of the clone or of a copy.
  - **Pros:** no new code; every run of a project uses the model its sessions use.
  - **Cons:** one run on another model costs an edit and its removal; a round over all modules costs that for each.
- **B. A flag alone.** The forms that run or price a scenario take `--model <name>`.
  - **Pros:** the choice stands in the command that makes the run; nothing of the person's environment counts.
  - **Cons:** a person who sets the variable for Claude Code finds that it does nothing here.
- **C. A flag and the variable, and the flag wins.** As B, and without the flag the variable `ANTHROPIC_MODEL` names the model.
  - **Pros:** both ways that Claude Code itself takes a model work here; one setting of a shell serves a round over all modules.
  - **Cons:** a variable that a shell's profile sets changes every run made there, with no word in the command.

## Recommendation

C, by the session. The variable is Claude Code's own way, so a person expects it to count. The report of a run answers its cost: it says who named the model.

## Choice

C, by the decider in chat on 2026-12-28. The decider asked for it before the session had put the options. Their words were two.

- **On the variable:** "can we make ANTHROPIC_MODEL environment variable works?"
- **On the flag:** "also add a --model parameter to diagnose.sh. parameter beats env variable as usual."

## Ruling

<a id="r1"></a>**R1.** The forms `--run` and `--scenarios` of a module's `diagnose.sh` take `--model <name>`. The session of a scenario then starts on that model. With `--checks` and with `--copy` the flag is a misinvocation.

<a id="r2"></a>**R2.** Without the flag, the variable `ANTHROPIC_MODEL` names the model, where the environment of the call holds it. An empty one counts as not set. The two forms of R1 read it, and no other form does.

<a id="r3"></a>**R3.** The order is the flag, then the variable, then `model` of the project's settings, then the default of the account that signs in. With no flag and no variable, a run is as it was before this record.

<a id="r4"></a>**R4.** The runner reads the variable itself. It hands the name to Claude Code as that program's own argument `--model`. The environment of a session stays as it was. Nothing else of the person's environment enters it, and this variable does not enter it either.

<a id="r5"></a>**R5.** A name is checked before anything is copied or paid. It is refused where it begins with `-`, and where it is longer than 200 characters. It is refused too where it holds a character outside a closed list. The list is a letter of A to Z or a to z, a digit and the signs `.`, `_`, `-`, `:`, `/`, `@`, `[` and `]`. An empty name is refused where the flag gives it. The run then exits 1, and its first line names the source and the fix. The kit keeps no list of models. A name that the platform does not know ends the run as any session that could not start.

<a id="r6"></a>**R6.** The clean reader keeps the model that the kit fixes. Neither the flag nor the variable names it.

<a id="r7"></a>**R7.** The report of a run says who named the model, where the flag or the variable did. It says there that a session of the project may use another model, and act otherwise. The form `--scenarios` says which model a run would use. Where nobody named one, it tells of the flag and of the variable.

<a id="r8"></a>**R8.** The prices stay those that were measured on the model the module names. The cap of a run holds on any model.

<a id="r9"></a>**R9.** The skill `diagnose` of a module passes on which model a run uses, as `--scenarios` tells it. Where the user names a model, the skill gives `--model <name>` to `--scenarios` and to each `--run`.

## Carry list

1. R1 — [kit-shared-diagnosis §6](../../shared/DIAGNOSE.md#g6), the table of the forms and the paragraph after it.
2. R2, R3, R4, R5, R6 — [kit-shared-diagnosis §8](../../shared/DIAGNOSE.md#g8), item 14.
3. R7 — [kit-shared-diagnosis §8](../../shared/DIAGNOSE.md#g8), item 14; [the page of shared messages §3](../../shared/MESSAGES.md#g3), the rows `O13.1` and `O14.9`.
4. R8 — [kit-shared-diagnosis §8](../../shared/DIAGNOSE.md#g8), item 10.
5. R9 — [kit-template-diagnosis](../../module-template/diagnosis.md#d3), step 3 of the skill.
