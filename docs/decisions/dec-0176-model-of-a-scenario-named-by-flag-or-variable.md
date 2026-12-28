---
id: dec-0176-model-of-a-scenario-named-by-flag-or-variable
type: task-record
title: A flag or the variable ANTHROPIC_MODEL may name the model of a scenario, the flag wins, and the kit fixes no default
status: inactive
stakes: process
decider: Eugene Chernyshov
---

# A flag or the variable ANTHROPIC_MODEL may name the model of a scenario, the flag wins, and the kit fixes no default

This record answers two questions of one change. The second came up while the change was made, before this record was accepted.

## 1. Who may name the model of a run

### Context

A scenario of a diagnosis runs a session of Claude Code in a copy of the project. That session uses the model that the project's settings name. Where they name none, it uses the default of the account that signs in. So says item 10 of [kit-shared-diagnosis §8](../../shared/DIAGNOSE.md#g8). A person who wants one run on another model must edit the settings of the clone, or of a copy.

The first trial of every diagnosis on the kit itself stopped on 2026-12-28. The decider had asked which model runs the scenarios. The answer was the account's default, since the kit's settings name none.

The same day the decider asked whether `diagnose.sh` takes the model as a parameter. It does not. The session then tried the variable `ANTHROPIC_MODEL` with Claude Code 2.1.282, through the real fence and a stand-in for the model. The variable had no effect. The runner builds the environment of a session from nothing, so the variable never reaches Claude Code. In a control, the variable was put into that environment by a patch. Claude Code then asked for the named model, though the project's settings named another.

### Options

- **A. The project's settings alone, as today.** Nothing changes. A person edits `model` in the settings of the clone or of a copy.
  - **Pros:** no new code; every run of a project uses the model its sessions use.
  - **Cons:** one run on another model costs an edit and its removal; a round over all modules costs that for each.
- **B. A flag alone.** The forms that run or price a scenario take `--model <name>`.
  - **Pros:** the choice stands in the command that makes the run; nothing of the person's environment counts.
  - **Cons:** a person who sets the variable for Claude Code finds that it does nothing here.
- **C. A flag and the variable, and the flag wins.** As B, and without the flag the variable `ANTHROPIC_MODEL` names the model.
  - **Pros:** both ways that Claude Code itself takes a model work here; one setting of a shell serves a round over all modules.
  - **Cons:** a variable that a shell's profile sets changes every run made there, with no word in the command.

### Recommendation

C, by the session. The variable is Claude Code's own way, so a person expects it to count. The report of a run answers its cost: it says who named the model.

### Choice

C, by the decider in chat on 2026-12-28. The decider asked for it before the session had put the options. Their words were two.

- **On the variable:** "can we make ANTHROPIC_MODEL environment variable works?"
- **On the flag:** "also add a --model parameter to diagnose.sh. parameter beats env variable as usual."

### Ruling

<a id="r1"></a>**R1.** The forms `--run` and `--scenarios` of a module's `diagnose.sh` take `--model <name>`. The session of a scenario then starts on that model. With `--checks` and with `--copy` the flag is a misinvocation.

<a id="r2"></a>**R2.** Without the flag, the variable `ANTHROPIC_MODEL` names the model, where the environment of the call holds it. An empty one counts as not set. The two forms of R1 read it, and no other form does.

<a id="r3"></a>**R3.** The order is the flag, then the variable, then `model` of the project's settings, then the default of the account that signs in. With no flag and no variable, a run is as it was before this record.

<a id="r4"></a>**R4.** The runner reads the variable itself. It hands the name to Claude Code as that program's own argument `--model`. The environment of a session stays as it was. Nothing else of the person's environment enters it, and this variable does not enter it either.

<a id="r5"></a>**R5.** A name is checked before anything is copied or paid. It is refused where it begins with `-`, and where it is longer than 200 characters. It is refused too where it holds a character outside a closed list. The list is a letter of A to Z or a to z, a digit and the signs `.`, `_`, `-`, `:`, `/`, `@`, `[` and `]`. An empty name is refused where the flag gives it. The run then exits 1, and its first line names the source and the fix. The kit keeps no list of models. A name that the platform does not know ends the run as any session that could not start.

<a id="r6"></a>**R6.** The clean reader keeps the model that the kit fixes. Neither the flag nor the variable names it.

<a id="r7"></a>**R7.** The report of a run says who named the model, where the flag or the variable did. It says there that a session of the project may use another model, and act otherwise. The form `--scenarios` says which model a run would use. Where nobody named one, it tells of the flag and of the variable.

<a id="r8"></a>**R8.** The prices stay those that were measured on the model the module names. The cap of a run holds on any model.

<a id="r9"></a>**R9.** The skill `diagnose` of a module passes on which model a run uses, as `--scenarios` tells it. Where the user names a model, the skill gives `--model <name>` to `--scenarios` and to each `--run`.

## 2. Whether the kit fixes a default model

### Context

With their request, the decider wrote that `claude-sonnet-5` "can remain a default". That sentence has two readings. In one, a run that nobody names a model for stays as it is. In the other, the kit itself names `claude-sonnet-5` for such a run.

The name came from the session's trial of that day. There a session with a made-up sign-in asked the stand-in for `claude-sonnet-5`. With a real sign-in, the default is the account's own, and it can be another model. Eleven of the twelve modules measured the prices of their scenarios on `claude-sonnet-5`. One measured them on `claude-opus-5-5`.

The session took the first reading and said so. The decider then asked what a fixed default would mean, and the session put the options in chat on 2026-12-28.

### Options

- **A. No fixed default.** Where nobody names a model, the project's settings do, and else the account.
  - **Pros:** a run uses what a session of the person would most likely use; the kit keeps no model name current; no further work.
  - **Cons:** two people get different models on one project; a price that is told may be measured on another model than the one that runs.
- **B. A fixed default below the project's settings.** The order is the flag, the variable, the project's `model`, then the kit's `claude-sonnet-5`.
  - **Pros:** the same model for everyone where the project names none; the told prices fit for eleven modules.
  - **Cons:** most projects name no model, so their runs use a model that perhaps nobody there uses; the name ages and needs a release.
- **C. A fixed default above the project's settings.** The order is the flag, the variable, then `claude-sonnet-5`.
  - **Pros:** the simplest rule; every run without a named model is on one known model.
  - **Cons:** the diagnosis no longer shows how the project's own sessions behave; a project repeats its model on every command.

### Recommendation

A, by the session. A diagnosis shows how sessions behave in the project, and a fixed name trades that for tidy prices. A person who wants one model says so once, by the flag or by the variable.

### Choice

A, by the decider in chat on 2026-12-28: "keep no fixed default, project's settings then account".

### Ruling

<a id="r10"></a>**R10.** The kit fixes no default model for the session of a scenario. Where neither the flag nor the variable names one, the runner names none. Claude Code then takes the `model` of the project's settings, else the default of the account that signs in.

## Applied

The branch that brings this record states each ruling in the documents of the carry list. So the record is `inactive` by the last commit of that branch. It was born `active`, since the code followed its first commit.

The change touches the shared package together with the page of shared messages. So the package goes from release 2.15.0 to 2.16.0, as [rule 11 of plc-0009-shared-code](../policies/plc-0009-shared-code.md#r11) asks. Every module requires that release, and each module's own version rises by one patch.

The play of 2026-12-28 on Claude Code 2.1.282 showed the order of R3 for the flag. A model that the runner names was the only one asked, with a model in the project's settings and with none.

The same branch uses the name `Tree` in the guard and removes its entry of allowed unused names. R9 of [dec-0171-unused-code-and-new-copies-held-by-two-gates](dec-0171-unused-code-and-new-copies-held-by-two-gates.md#r9) asked that of the next change of the package.

## Carry list

1. R1 — [kit-shared-diagnosis §6](../../shared/DIAGNOSE.md#g6), the table of the forms and the paragraph after it.
2. R2, R3, R4, R5, R6 — [kit-shared-diagnosis §8](../../shared/DIAGNOSE.md#g8), item 14.
3. R7 — [kit-shared-diagnosis §8](../../shared/DIAGNOSE.md#g8), item 14; [the page of shared messages §3](../../shared/MESSAGES.md#g3), the rows `O13.1` and `O14.9`.
4. R8 — [kit-shared-diagnosis §8](../../shared/DIAGNOSE.md#g8), item 10.
5. R9 — [kit-template-diagnosis](../../module-template/diagnosis.md#d3), step 3 of the skill.
6. R10 — [kit-shared-diagnosis §8](../../shared/DIAGNOSE.md#g8), item 14, the line on a run with no flag and no variable.
