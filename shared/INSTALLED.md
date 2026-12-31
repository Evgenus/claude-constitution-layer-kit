---
id: kit-shared-installed-diagnoses
type: current-state
title: The list of installed diagnoses — a procedure of the kit as a whole, its output, its texts and its limits
status: active
---

# The list of installed diagnoses

*A procedure of the kit as a whole, which no module calls. Its code is the file `constitution_layer_kit/installed.py` of the shared package. This page is its specification and the one home of every text of that file. Its sections start at `g20`. Every list item and table row carries a handle.*

<a id="g20"></a>
## What the tool is, and why it stands in the package

A module's diagnosis knows its own plugin alone. A person may ask one session for a diagnosis of several modules. This tool tells that session which installed modules ship a diagnosis, and where. The session then does the steps of the diagnosis for each one (R6 of [dec-0181-diagnosis-closes-in-one-form-and-asks-with-context](../docs/decisions/dec-0181-diagnosis-closes-in-one-form-and-asks-with-context.md#r6)).

The tool stands in the shared package as a procedure of the kit as a whole. [Rule 12 of plc-0009-shared-code](../docs/policies/plc-0009-shared-code.md#r12) states that kind. A decision record admits it by name (R28 of [dec-0181-diagnosis-closes-in-one-form-and-asks-with-context](../docs/decisions/dec-0181-diagnosis-closes-in-one-form-and-asks-with-context.md#r28)). No module could hold it, since a module names no sibling.

Its kind, under [law 5 of CLAUDE.md](../CLAUDE.md#law-5), is advisory. It informs a session and blocks nothing.

<a id="g21"></a>
## How it is called, and what it prints

A session calls `python3 -m constitution_layer_kit.installed` from inside the project. No module's entry calls it, and one module's diagnosis works without it. It takes no argument but `--help` or `-h`, which prints the usage `L1` wherever it stands.

The tool decides what it lists by these rules:

1. <a id="p1"></a>**The project.** It is the repository's top folder. Where the current folder is in no repository, it is the current folder.
2. <a id="p2"></a>**Enabled here.** The tool takes the plugins that `claude plugin list --json` names as enabled for the project. [Item 1 of the plugins that the feedback tools take](FEEDBACK.md#p1) says how that list is read. Both use the same code.
3. <a id="p3"></a>**A plain name.** A plugin's name is the part of its id before `@`. A name that is not 1 to 64 ASCII letters, digits, `.`, `_` and `-` is never printed. Such a plugin is only counted.
4. <a id="p4"></a>**A diagnosis.** The plugin ships `scripts/diagnose.sh` and `skills/diagnose/SKILL.md`. Both are regular files under its root, or links to one. A plugin that lacks one of them is not listed.
5. <a id="p5"></a>**A file out of reach.** The system may refuse to say whether one of the two files is there. Such a plugin is only counted, since nothing shows that it ships a diagnosis.

It prints `L2` for each plugin it lists, sorted by id, and closes with `L3.1` or `L3.2`. The path of the skill file is there since each module's copy words some steps for its own module.

The tool starts no entry and writes nothing. It keeps no log either, also where `CLAUDE_PLUGIN_DATA` is set. It opens no network connection of its own.

Its exits are these:

| exit | when |
|---|---|
| 0 | the list was printed, an empty one too, or the usage |
| 1 | the list could not be made; the first line gives the reason and the fix, and `L5` closes |

It never exits 2, since it judges nothing.

<a id="g22"></a>
## The texts

Every text of the tool's own is written out here, word for word, as `installed.py` returns it. The keys start with `L`, and each function's name starts with its key. `{name}` is a parameter. A text of several lines is written as one code span per line, in order. *Escaped* and *echoed* have the meaning that [the page of the shared gate code](GATE.md#g1) gives them.

| key | function | text |
|---|---|---|
| L1 | `l1_usage` | `usage: python3 -m constitution_layer_kit.installed [--help]`, `  lists each plugin that is enabled for this project and ships a diagnosis: its name, the path of its entry and the path of its skill file, one line each; a closing line counts them`, `  it starts no entry and writes nothing; the plugins are those claude plugin list --json names` |
| L2 | `l2_module` | `module: {name}`, `  entry: {entry}`, `  skill: {skill}` — both paths escaped, and a character that moves the cursor shown by its code point |
| L3.1 | `l3_count` | `{listed} module(s) with a diagnosis, of {enabled} plugin(s) enabled for this project` — then `L3.3`, only where a plugin was passed over |
| L3.2 | `l3_count` | `no module with a diagnosis, of {enabled} plugin(s) enabled for this project` — where nothing is listed; then `L3.3`, only where a plugin was passed over |
| L3.3 | `l3_count` | `; {unnamed} other(s) passed over and not named, since the name is not one of at most 64 ASCII letters, digits, '.', '_' and '-', or a file of the diagnosis cannot be reached` — on the same line as `L3.1` or `L3.2` |
| L4 | `l4_refused` | `BROKEN: misinvocation: the list of installed diagnoses takes no argument '{argument}' — fix: run python3 -m constitution_layer_kit.installed with no argument, or python3 -m constitution_layer_kit.installed --help` — the first argument, echoed |
| L5 | `l5_could_not_run` | `BROKEN: the list of installed diagnoses could not be made — no module listed` — the closing line of every exit 1 |

The first line of another failure is a shared one, as [the page of shared messages](MESSAGES.md#g3) writes it:

1. <a id="m1"></a>**The plugin list cannot be read.** `U6.2`.
2. <a id="m2"></a>**The project's folder cannot be found or reached.** `C3` with the name `installed`, `C12.5` or `C12.16`.
3. <a id="m3"></a>**A failure that nobody planned for.** `C12.11`, with the traceback after `L5`. Its closing clause is `until it is fixed no module is listed`.
4. <a id="m4"></a>**An interrupt.** `C12.15` alone. The process then ends by the interrupt.

<a id="g23"></a>
## Honest limits

1. <a id="x1"></a>**A plugin that the platform's list does not name as enabled is not listed.** The tool knows nothing but that list. [Limit 13 of the feedback tools](FEEDBACK.md#x13) tells which enabled plugins the list was seen to leave out, on which version and day. It was seen again on Claude Code 2.1.352, on 2026-12-31. In a clone of the kit, the list named no module of the kit as enabled, so the tool listed none. The closing line tells how many plugins the list named.
2. <a id="x2"></a>**The two files are looked for, not tried.** A plugin of any maker that ships both files is listed. Whether its diagnosis runs shows only when a session starts it.
3. <a id="x3"></a>**A started program is not the tool's own.** The tool starts `claude` and `git`. What `claude` writes or asks of the network is not held by the tool.
4. <a id="x4"></a>**An odd path is shown, not given.** A path with a backslash, a line break or a control character is printed escaped. A session cannot open it as printed.

<a id="g24"></a>
## The fixtures

The tests stand in `shared/tests/test_installed.py`, and the entry `shared-tests` of the gate list runs them. A fake `claude` prints the plugin list there, so no test needs a real one. The tool is no gate, so it owes no red-then-green fixture.

<a id="g25"></a>
## Deferred parts

1. <a id="d1"></a>**A command that runs the diagnosis of every listed module.** The session makes each run itself today. Signal: a diagnosis of many modules that a person stops since it takes too long.
