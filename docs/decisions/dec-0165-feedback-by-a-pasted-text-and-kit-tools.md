---
id: dec-0165-feedback-by-a-pasted-text-and-kit-tools
type: task-record
title: Feedback from a consumer project reaches the kit by a pasted instruction text and read-only tools of the shared package
status: inactive
stakes: process
decider: Eugene Chernyshov
---

# Feedback from a consumer project reaches the kit by a pasted instruction text and read-only tools of the shared package

## Context

One real project uses the kit. Another person develops it, and its details cannot be disclosed. Its feedback must still reach the kit. [kit-intent](../../INTENT.md#i3) says that friction flows back as commit notes. That channel is closed when the kit's authors cannot read the project's history.

The kit has two parts that come close today:

- **The effect report.** Each module ships one, and the shared effect entry runs them all, as [kit-shared-gate-code](../../shared/GATE.md#g1) says. It counts how often each rule was followed. Some of its lines print project text.
- **The doctor.** It is an agent that diagnoses an install. On 2026-12-19 it was in build on the branch `work/doctor-pilot`, which held release 2.9.0 and the record number 0164. It looks for faults, not for the developer's view.

Three things are missing:

- **A safe form.** Nothing gives the developer a file they can send without leaking the project.
- **The developer's own words.** Nothing asks what was hard and what worked.
- **A path back.** Nothing tells the developer how the feedback reaches the kit.

On 2026-12-19 the decider said what the procedure can do. The user starts it in the consumer project. It asks the user questions, and compares tasks to their outcome. It runs the modules' scripts and gates read-only. It reads the project's git history, the modules' logs and the sessions. It produces one file with the feedback. It is separate from the doctor, may share parts with it, and can be one procedure for the kit as a whole.

## Options

- **A. A plugin for feedback, with a skill.** 73 points: one more plugin, not a module, whose skill runs the procedure in the developer's session behind a hook.
  - **Pros:** the session does what the decider listed and follows up; it installs like a module; its own version moves no module.
  - **Cons:** no law yet covers a plugin that is no module; its hook's switch is unproven. One kit check refuses its marketplace entry, and others do not read its folder.
- **B. A new module.** 67 points: a thirteenth module, with matrix rows and the template's full shape, and the skill of option A.
  - **Pros:** every kit check already knows a module; the template, tests and install note apply as they stand; the session and install of option A.
  - **Cons:** it runs its siblings, against [law 3 of CLAUDE.md](../../CLAUDE.md#law-3); [dec-0114-module-effect-report-design](dec-0114-module-effect-report-design.md) refused such a module.
- **C. A shared command that only counts.** 68 points: an entry of the shared package that runs every scan and report and prints counts in the kit's own words.
  - **Pros:** every line is printed by a script, so a test can prove no project text leaks; no model runs; it is installed already.
  - **Cons:** it asks nothing; [rule 2 of plc-0009-shared-code](../policies/plc-0009-shared-code.md#r2) does not admit it; a new message raises every module.
- **D. A folder the developer copies or loads by path.** 64 points: the skill and its hook in a folder of the kit's repository, copied in or loaded for one session.
  - **Pros:** no version, no receipt and no marketplace change; it can change daily; the session of option A.
  - **Cons:** copies drift and carry no version; the developer needs a clone of the kit; no check reads the copy that runs.
- **E. A launcher command with a fenced session.** 71 points: one command collects the counts, then opens a session whose permission rules allow only reads and the one file.
  - **Pros:** read-only is set from outside the session by documented rules; a full session that can follow up; its own version moves no module.
  - **Cons:** the fence was never run; a second pip package breaks what several checks assume; the question tool is refused; it runs in a terminal.
- **F. A form that a script writes and the developer fills.** 63 points: a script writes the counts and leaves blank fields for the questions and the tasks.
  - **Pros:** the developer sees every question first; it works with no model; the script part can be proved free of project text.
  - **Cons:** no follow-up questions; the task comparison has no fixed judge; a session that fills the form has no fence.
- **G. A run from the kit's own clone.** 58 points: a skill of the kit's own tooling reads the project as data from a clone of the kit.
  - **Pros:** nothing ships and nothing is versioned; it is current after each pull; the project gets no new file.
  - **Cons:** it does not start in the project, as the decider asked; it needs a clone of the kit; the session can write there.
- **H. One plugin for the kit itself.** 73 points: option A, but the plugin is the home of everything that concerns the kit as a whole.
  - **Pros:** the new kind of plugin is defined once, for every later procedure of the kit; all that option A gives.
  - **Cons:** all that option A costs; a general home invites growth no friction has earned; the scores cannot tell it from option A.
- **I. A script with a reader that has no tools.** 78 points: a script does all that touches the project and asks in the terminal, and a model with no tools judges excerpts.
  - **Pros:** read-only holds by construction; the reader already runs in the shared package; every write is the script's; its parts serve any later session.
  - **Cons:** the questions are bounded and the model cannot explore; the script must define a task; a second pip package.
- **J. A pasted instruction text with shared tools.** 69 points, 73 with the text in the package: the developer pastes a text into a fresh session, which calls tools of the shared package.
  - **Pros:** nothing new in kind; a full session in the developer's usual window; what the tools print is script-made and can be proved safe.
  - **Cons:** no fence; [rule 2 of plc-0009-shared-code](../policies/plc-0009-shared-code.md#r2) does not admit the tools; a change to the tools renews all twelve eval receipts.

The session scored each option from 1 to 5 on seven factors and set their weights. The factors were the cover of what the decider listed, safety on a confidential project, fit with the kit's laws and cost to the kit. They were also effort for the developer, one versioned source and technical risk. Their weights were 20, 20, 15, 15, 10, 10 and 10. The points are the weighted mean, out of 100. They are one session's judgment, and the decider set none of them.

## Recommendation

The session recommended option I. It was the one option with a model where read-only holds by construction, since the model can call no tool. It also reuses the reader that the effect report already has. Its lead over options A and H was 5 points, near the edge of what such scores can separate. Before the scoring the session had recommended option E. Two facts moved E down. A plugin's hook can also refuse writes, and E needs a second pip package and an untried fence.

## Choice

The decider picked option J, with the text shipped in the package, in chat on 2026-12-19. Their words were "go with pasted text, ship the text inside the package". They had proposed that shape themselves after the scored comparison of nine options, and it was then scored as the tenth. They also picked the time, "Now, in parallel". The decider gave no reason for either pick. The session had recommended waiting until the doctor's branch merged.

## Ruling

<a id="r1"></a>**R1.** The kit ships a feedback procedure made of an instruction text and tools. A person pastes the text into a fresh session in the consumer project. No command, skill, agent or plugin carries the procedure.

<a id="r2"></a>**R2.** The text ships inside the shared package. The tool `text` prints it, and its first line names the package's version. So the text and the tools cannot drift apart, and the file says which version made it.

<a id="r3"></a>**R3.** The tools have one entry, `python3 -m constitution_layer_kit.feedback <tool>`, and six tools. No module calls it. `counts` and `gates` take only an enabled plugin with a plain name that ships an effect report. Where a prefix is given, they take only those whose name starts with it.

- **`text`** prints the instruction text, with the package's version on its first line.
- **`counts`** starts the effect report of each plugin it takes. It prints a line only in one of its known forms, and counts the rest. It never passes `--reader`.
- **`gates`** starts each check with a plain file name of each plugin it takes, in its scan mode, with a time limit. It prints each check's name, exit code and count of lines by verdict word, never a finding's line.
- **`tasks`** lists the newest finished units of work on the main branch from git alone. Its first line says the list is for the session's eyes, and no subject or commit id goes into the file. Each task's line shows the first 12 characters of its commit's id.
- **`write`** makes the feedback file and writes one of its sections at a time.
- **`check`** searches the file for the project's own words and for anything shaped like a path, an address or a link.

<a id="r4"></a>**R4.** No tool changes a tracked file, a branch, a setting or the index. The feedback file is the one file a tool leaves in the project. A report or a scan that a tool starts may still add to its module's own log. The tools' own code opens no network connection. The common entry sets git so that, with git 2.45 or later, a reading call downloads nothing in a partial clone. What a program that a tool starts does is that program's own matter. The developer reads the file and sends it.

<a id="r5"></a>**R5.** The feedback file has nine sections in a closed list: `run`, `setup`, `counts`, `gates`, `tasks`, `friction`, `worked`, `answers` and `not-read`. Of the tools, only `write` writes it. Its first call makes the file with a fixed title, the version and the nine headings. A later call replaces the body of one section.

`write` asks the repository that holds the target path, and refuses a path that this repository does not ignore. It also refuses a section outside the list, a link, and a file it did not make. It refuses a path inside a git folder, and a file name that git would read as a pattern. It refuses a file name that git reads as its own file. It refuses a file that git tracks, in any letter case where that repository's `core.ignorecase` is set.

<a id="r6"></a>**R6.** `check` takes the project's words from git, read-only. They are the folder's name, its top-level names, the parts of each remote, and its branch and tag names. They are also the names and addresses of the authors and committers of its newest 5,000 commits. An address counts whole, by its part before `@` and by the words of its host. It prints each hit with its line number, its section, its kind and the word, and exits 2 on any hit. Its page says plainly what it cannot catch. One such thing is a secret told in other words. Another is a project word that is on its stop list or is a word of the fixed output of `counts` and `gates`.

<a id="r7"></a>**R7.** Under [law 5 of CLAUDE.md](../../CLAUDE.md#law-5), `write` and `check` are gates. Their refusals are deterministic, and each message teaches the fix. The other four tools are advisory. They report, block nothing and never exit 2.

<a id="r8"></a>**R8.** The shared package holds two kinds of code. The first is the code that the two conditions of [rule 2 of plc-0009-shared-code](../policies/plc-0009-shared-code.md#r2) admit. The second is a procedure of the kit as a whole, which those conditions do not admit. Such a procedure is admitted only by a decision record that names it, and this record admits the feedback tools.

<a id="r9"></a>**R9.** The texts the feedback tools print stand on a page of their own, `shared/FEEDBACK.md`, written out word for word there. On that page their keys start with the letter `K`, and its anchors start at `g10`. On 2026-12-19 the branch `work/doctor-pilot` held the anchors `g6` to `g9` for a page of its own. [Rule 1 of plc-0009-shared-code](../policies/plc-0009-shared-code.md#r1) now sends every text of the shared code to the page of shared messages. So it gains a sentence: the texts of a kit procedure stand on that procedure's own page instead. The change touches neither [kit-shared-gate-code](../../shared/GATE.md) nor [the page of shared messages](../../shared/MESSAGES.md). So [rule 11 of plc-0009-shared-code](../policies/plc-0009-shared-code.md#r11) raises no module.

<a id="r10"></a>**R10.** The tools' fixtures stand in `shared/tests/`, since they belong to no module's tests, as [law 7 of CLAUDE.md](../../CLAUDE.md#law-7) names them. A runner script starts them, and the gate list runs that script as its entry `shared-tests`.

<a id="r11"></a>**R11.** [The requirements matrix](../requirements.md) gains no rows. The matrix traces what modules implement, and the feedback tools' own page is their specification.

<a id="r12"></a>**R12.** [kit-install-guide](../../INSTALL.md) gains a section on feedback. [Rule 2 of plc-0011-install-guide](../policies/plc-0011-install-guide.md#r2) gains a clause for that section. [The README](../../README.md) gains one line about it. [kit-intent](../../INTENT.md#i3) says that friction also flows back as a feedback file.

<a id="r13"></a>**R13.** The shared package goes to version 2.10.0 and skips release 2.9.0 of the branch `work/doctor-pilot`. On 2026-12-19 that branch held the record number 0164 and that release. No module is raised. A consumer needs the tag `constitution-layer-kit-v2.10.0` to install the tools, and the session pushes it only on the decider's go-ahead.

<a id="r14"></a>**R14.** The procedure has three honest limits:

- **The text binds no one.** Nothing makes a session follow the pasted text.
- **What no tool changes binds the tools alone.** The text only asks the session to change nothing, and its guard is the developer's own permission prompts.
- **The tools' own code sends nothing.** The developer decides whether the file leaves the project.

<a id="r15"></a>**R15.** R8 and R9 narrow three older rulings. The first is item 1 of the Ruling of [dec-0025-shared-gate-code-linked](dec-0025-shared-gate-code-linked.md): admission stays as ruled, by two conditions. The second is item 6 of that Ruling: the shared texts have one home. The third is R4 of [dec-0115-long-documents-split-and-carry-entries-follow-moved-text](dec-0115-long-documents-split-and-carry-entries-follow-moved-text.md#r4). It puts every message the shared code prints on the page of shared messages, and the three pages in the policy's territory. Each of the three now holds for the shared gate code. A procedure of the kit as a whole follows R8 and R9 of this record instead. The two older records are not touched. The page of the shared gate code and the page of shared messages speak of the shared gate code alone. This record does not change them.

## Applied

The commits of this record's branch applied every ruling:

- **The tools.** The shared package gained the subpackage `feedback`, with the entry and the six tools. It holds every text the tools print, and the instruction text as package data.
- **The tests.** The tests of the tools went into the package's own test folder, `shared/tests/`, one file per tool. The runner `scripts/check-shared-tests.py` starts them, as the gate list's entry `shared-tests`.
- **The page.** [kit-shared-feedback](../../shared/FEEDBACK.md) became the tools' page. The dials file added it to the territory of the shared-code policy and to the documents of its coverage pair.
- **The policies.** [Rule 12 of plc-0009-shared-code](../policies/plc-0009-shared-code.md#r12) was added. Rules 1, 2 and 9 of that policy each gained a sentence. [Rule 2 of plc-0011-install-guide](../policies/plc-0011-install-guide.md#r2) gained a clause for the section on feedback.
- **The documents.** [kit-install-guide](../../INSTALL.md#s7) gained its section on feedback. [kit-intent](../../INTENT.md#i3) gained a sentence, and [the README](../../README.md) a line. [kit-gate-list-and-ci](../guide/gate-list-and-ci.md#g1) gained a paragraph on the shared tests.
- **The version.** The shared package went to version 2.10.0.

The change touched no module. It touched neither the page of the shared gate code nor the page of shared messages. The record was born `active`, and a commit of the branch set it `inactive`.

A separate verifier read each tool and attacked it. Later commits of the branch mended its findings before this close.

## Carry list

1. R1 — The second paragraph of section [g10](../../shared/FEEDBACK.md#g10) of [kit-shared-feedback](../../shared/FEEDBACK.md). Steps 1 and 2 of section [s7](../../INSTALL.md#s7) of [kit-install-guide](../../INSTALL.md).
2. R2 — Section [g12](../../shared/FEEDBACK.md#g12) and item [f2](../../shared/FEEDBACK.md#f2), the file's version line, of [kit-shared-feedback](../../shared/FEEDBACK.md). The package data of [shared/pyproject.toml](../../shared/pyproject.toml).
3. R3 — Sections [g11](../../shared/FEEDBACK.md#g11), [g12](../../shared/FEEDBACK.md#g12), [g13](../../shared/FEEDBACK.md#g13), [g14](../../shared/FEEDBACK.md#g14), [g15](../../shared/FEEDBACK.md#g15) and [g16](../../shared/FEEDBACK.md#g16) of [kit-shared-feedback](../../shared/FEEDBACK.md). Section `g16` holds the texts `K40`, `K41` and `K44` of `tasks`.
4. R4 — The first two sentences of the fourth paragraph of section [g10](../../shared/FEEDBACK.md#g10), on what no tool changes and on the one file a tool leaves. Its third paragraph, and items [e2](../../shared/FEEDBACK.md#e2), [x2](../../shared/FEEDBACK.md#x2) and [x7](../../shared/FEEDBACK.md#x7), of [kit-shared-feedback](../../shared/FEEDBACK.md). Its section [g14](../../shared/FEEDBACK.md#g14) gives the scratch folder of `gates`. The docstring of [shared/constitution_layer_kit/feedback/\_\_init\_\_.py](../../shared/constitution_layer_kit/feedback/__init__.py) says what no tool changes, and which one file a tool leaves in the project.
5. R5 — Section [g13](../../shared/FEEDBACK.md#g13) of [kit-shared-feedback](../../shared/FEEDBACK.md): the file's shape, the cases of refusal and how git is asked.
6. R6 — Section [g15](../../shared/FEEDBACK.md#g15) of [kit-shared-feedback](../../shared/FEEDBACK.md), and the text `K61` in its section [g16](../../shared/FEEDBACK.md#g16). The exit codes in its section [g11](../../shared/FEEDBACK.md#g11), and its item [x3](../../shared/FEEDBACK.md#x3), on what `check` cannot catch.
7. R7 — Section [g11](../../shared/FEEDBACK.md#g11) of [kit-shared-feedback](../../shared/FEEDBACK.md), the exit codes and the kind of each tool.
8. R8 — The first paragraph of section [g10](../../shared/FEEDBACK.md#g10) of [kit-shared-feedback](../../shared/FEEDBACK.md). [Rule 12 of plc-0009-shared-code](../policies/plc-0009-shared-code.md#r12), and the last sentence of [rule 2](../policies/plc-0009-shared-code.md#r2) of that policy.
9. R9 — Section [g16](../../shared/FEEDBACK.md#g16) of [kit-shared-feedback](../../shared/FEEDBACK.md), the texts and their keys. Its sections carry the anchors [g10](../../shared/FEEDBACK.md#g10) to [g19](../../shared/FEEDBACK.md#g19). The last sentence of [rule 1 of plc-0009-shared-code](../policies/plc-0009-shared-code.md#r1), and [rule 12](../policies/plc-0009-shared-code.md#r12) of that policy. History only: the anchors `g6` to `g9` that the branch `work/doctor-pilot` held on 2026-12-19.
10. R10 — Section [g18](../../shared/FEEDBACK.md#g18) of [kit-shared-feedback](../../shared/FEEDBACK.md). [Rule 9](../policies/plc-0009-shared-code.md#r9) and [rule 12](../policies/plc-0009-shared-code.md#r12) of [plc-0009-shared-code](../policies/plc-0009-shared-code.md). The paragraph on the shared tests in section [g1](../guide/gate-list-and-ci.md#g1) of [kit-gate-list-and-ci](../guide/gate-list-and-ci.md). The entry `shared-tests` of [scripts/gate-list.sh](../../scripts/gate-list.sh).
11. R11 — The last two sentences of [rule 12 of plc-0009-shared-code](../policies/plc-0009-shared-code.md#r12). The last sentence of section [g10](../../shared/FEEDBACK.md#g10) of [kit-shared-feedback](../../shared/FEEDBACK.md), which names the page the specification.
12. R12 — Section [s7](../../INSTALL.md#s7) of [kit-install-guide](../../INSTALL.md), and [rule 2 of plc-0011-install-guide](../policies/plc-0011-install-guide.md#r2). Section [i3](../../INTENT.md#i3) of [kit-intent](../../INTENT.md). The README's one line points to that section of the guide.
13. R13 — The `__version__` of [shared/constitution_layer_kit/\_\_init\_\_.py](../../shared/constitution_layer_kit/__init__.py). The release and its tag in section [s7](../../INSTALL.md#s7) of [kit-install-guide](../../INSTALL.md). No module raised, in [rule 12 of plc-0009-shared-code](../policies/plc-0009-shared-code.md#r12). The tag pushed only on the decider's go-ahead, in [rule 11](../policies/plc-0009-shared-code.md#r11) of that policy. History only: the release 2.9.0 and the record number 0164 that the branch `work/doctor-pilot` held on 2026-12-19.
14. R14 — Item [x1](../../shared/FEEDBACK.md#x1) and the third paragraph of section [g10](../../shared/FEEDBACK.md#g10) of [kit-shared-feedback](../../shared/FEEDBACK.md). The last paragraph of section [s7](../../INSTALL.md#s7) of [kit-install-guide](../../INSTALL.md).
15. R15 — [Rule 12 of plc-0009-shared-code](../policies/plc-0009-shared-code.md#r12), on what the two older pages speak of. The last sentence of [rule 1](../policies/plc-0009-shared-code.md#r1) and the last sentence of [rule 2](../policies/plc-0009-shared-code.md#r2) of that policy, on what each narrowed ruling holds for. History only: the naming of the three narrowed rulings. They are items 1 and 6 of the Ruling of dec-0025, and R4 of dec-0115.
