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
2. <a id="p2"></a>**Enabled by the project's settings.** The tool reads `.claude/settings.json` and `.claude/settings.local.json` of the project as data. The second wins. A plugin that they switch off is not listed.
3. <a id="p3"></a>**Where a plugin lies.** The code is that of the runner of a scenario, `loaded` in `diagnose/plugins.py`. A plugin of a marketplace that is a file or a folder of the project is taken from the project. Any other is the installed copy that Claude Code's own list names. That list is `plugins/installed_plugins.json` in the folder `CLAUDE_CONFIG_DIR` names, else in `~/.claude`. In a worktree, a copy installed for the main checkout counts too.
4. <a id="p4"></a>**A plugin that is not found.** The settings may enable a plugin that stands in neither place, or one whose manifest is missing or cannot be read. The tool tells it by `L7`.
5. <a id="p5"></a>**A plain name.** A plugin's name is the part of its id before `@`. A name that is not 1 to 64 ASCII letters, digits, `.`, `_` and `-` is never printed. Such a plugin is only counted.
6. <a id="p6"></a>**A diagnosis.** The plugin ships `scripts/diagnose.sh` and `skills/diagnose/SKILL.md`. Both are regular files under its root, or links to one. A plugin that lacks one of them is not listed.
7. <a id="p7"></a>**A file out of reach.** The system may refuse to say whether one of the two files is there. Such a plugin is only counted, since nothing shows that it ships a diagnosis.

The tool does not ask `claude plugin list --json`. That command was seen to name no plugin of a file marketplace as enabled. This was on Claude Code 2.1.352, on 2026-12-31, in a clone of the kit.

It prints `L2` for each plugin it lists, sorted by name. Then come the lines `L7`, and `L3.1` or `L3.2` closes. The path of the skill file is there since each module's copy words some steps for its own module.

The tool starts no entry and no `claude`. The one program it starts is `git`, by `git rev-parse` alone, to learn the project's top folder and its main checkout. It writes nothing. It keeps no log either, also where `CLAUDE_PLUGIN_DATA` is set. It opens no network connection.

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
| L1 | `l1_usage` | `usage: python3 -m constitution_layer_kit.installed [--help]`, `  lists each plugin that this project's settings enable and that ships a diagnosis: its name, the path of its entry and the path of its skill file, one line each; a closing line counts them`, `  it starts no entry and writes nothing; it reads the project's Claude Code settings and Claude Code's own list of installed plugins` |
| L2 | `l2_module` | `module: {name}`, `  entry: {entry}`, `  skill: {skill}` — both paths escaped, and a character that moves the cursor shown by its code point |
| L3.1 | `l3_count` | `{listed} module(s) with a diagnosis, of {enabled} plugin(s) that this project's settings enable` — then `L3.3`, only where a plugin was passed over |
| L3.2 | `l3_count` | `no module with a diagnosis, of {enabled} plugin(s) that this project's settings enable` — where nothing is listed; then `L3.3`, only where a plugin was passed over |
| L3.3 | `l3_count` | `; {unnamed} other(s) passed over and not named, since the name is not one of at most 64 ASCII letters, digits, '.', '_' and '-', or a file of the diagnosis cannot be reached` — on the same line as `L3.1` or `L3.2` |
| L4 | `l4_refused` | `BROKEN: misinvocation: the list of installed diagnoses takes no argument '{argument}' — fix: run python3 -m constitution_layer_kit.installed with no argument, or python3 -m constitution_layer_kit.installed --help` — the first argument, echoed |
| L5 | `l5_could_not_run` | `BROKEN: the list of installed diagnoses could not be made — no module listed` — the closing line of every exit 1 |
| L6 | `l6_unread` | `BROKEN: {file} cannot be read as a JSON object, and it says which plugins this project loads — fix: repair that file, or the right to read it, then run python3 -m constitution_layer_kit.installed again` — `{file}` escaped, a settings file by its place in the project, Claude Code's own list by its whole path. The list counts only where an enabled plugin was not found |
| L7 | `l7_not_found` | `note: {name} is not looked at: this project's settings enable it, and no copy of it with a manifest that can be read was found, in the project or in Claude Code's own list of installed plugins` |

The first line of another failure is a shared one, as [the page of shared messages](MESSAGES.md#g3) writes it:

1. <a id="m1"></a>**Git cannot tell the project's main checkout.** `O10.1`, with the name `installed`.
2. <a id="m2"></a>**Git is missing, or the project's folder cannot be found or reached.** `C3` with the name `installed`, `C12.5` or `C12.16`.
3. <a id="m3"></a>**A failure that nobody planned for.** `C12.11`, with the traceback after `L5`. Its closing clause is `until it is fixed no module is listed`.
4. <a id="m4"></a>**An interrupt.** `C12.15` alone. The process then ends by the interrupt.

<a id="g23"></a>
## Honest limits

1. <a id="x1"></a>**A plugin that only the person's own settings enable is left out.** Its own entry can still diagnose it, since a run loads the module under diagnosis in any case. The other plugins of a run are those that the project's settings enable, as [limit 5 of the runner's page](DIAGNOSE.md#g9) says.
2. <a id="x2"></a>**The two files are looked for, not tried.** A plugin of any maker that ships both files is listed. Whether its diagnosis runs shows only when a session starts it.
3. <a id="x3"></a>**The path is the one a run would load.** In a worktree of a project with a file marketplace, it is the worktree's own copy. The hooks of a session there may come from another checkout.
4. <a id="x4"></a>**An odd path is shown, not given.** A path with a backslash, a line break or a control character is printed escaped. A session cannot open it as printed.
5. <a id="x5"></a>**The form of Claude Code's own list is the platform's matter.** It was read as [item 3 above](#p3) says on Claude Code 2.1.352, on 2026-12-31. Backstop: where its form changes, the plugins it named are told by `L7`, never dropped in silence. Fallback: a plugin of a file marketplace of the project needs no list.

<a id="g24"></a>
## The fixtures

The tests stand in `shared/tests/test_installed.py`, and the entry `shared-tests` of the gate list runs them. The settings and the folder of Claude Code are made up there, so no test needs a real one. The tool is no gate, so it owes no red-then-green fixture.

<a id="g25"></a>
## Deferred parts

1. <a id="d1"></a>**A command that runs the diagnosis of every listed module.** The session makes each run itself today. Signal: a diagnosis of many modules that a person stops since it takes too long.
