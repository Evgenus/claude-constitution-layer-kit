---
id: dec-0165-feedback-by-a-pasted-text-and-kit-tools
type: task-record
title: Feedback from a consumer project reaches the kit by a pasted instruction text and read-only tools of the shared package
status: active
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

<a id="r3"></a>**R3.** The tools have one entry, `python3 -m constitution_layer_kit.feedback <tool>`, and six tools. No module calls it.

- **`text`** prints the instruction text, with the package's version on its first line.
- **`counts`** starts the effect report of every enabled plugin that ships one. It prints a line only in a known form of rule keys and numbers, and counts the rest. It never passes `--reader`.
- **`gates`** starts each check of every enabled plugin in its scan mode, with a time limit. It prints each check's name, exit code and count of lines by verdict word, never a finding's line.
- **`tasks`** lists the newest finished units of work on the main branch from git alone. Its first line says the list is for the session's eyes and no subject goes into the file.
- **`write`** makes the feedback file and writes one of its sections at a time.
- **`check`** searches the file for the project's own words and for anything shaped like a path, an address or a link.

<a id="r4"></a>**R4.** No tool changes a tracked file, a branch, a setting or the index. The feedback file is the one file a tool leaves, though a scan a tool starts may add to its module's own log. No tool opens a network connection. The developer reads the file and sends it.

<a id="r5"></a>**R5.** The feedback file has nine sections in a closed list: `run`, `setup`, `counts`, `gates`, `tasks`, `friction`, `worked`, `answers` and `not-read`. Of the tools, only `write` writes it. Its first call makes the file with a fixed title, the version and the nine headings. A later call replaces the body of one section.

`write` refuses a path inside the repository that git does not ignore. It also refuses a section outside the list, a link, and a file it did not make.

<a id="r6"></a>**R6.** `check` takes the project's words from git, read-only. They are the folder's name, its top-level names, the parts of each remote, its branch names, and its authors' names and addresses. It prints each hit with its line number, its kind and the word, and exits 2 on any hit. Its page says plainly what it cannot catch: a secret told in other words.

<a id="r7"></a>**R7.** Under [law 5 of CLAUDE.md](../../CLAUDE.md#law-5), `write` and `check` are gates. Their refusals are deterministic, and each message teaches the fix. The other four tools are advisory. They report, block nothing and never exit 2.

<a id="r8"></a>**R8.** The shared package holds two kinds of code. The first is the code that the two conditions of [rule 2 of plc-0009-shared-code](../policies/plc-0009-shared-code.md#r2) admit. The second is a procedure of the kit as a whole, which those conditions do not admit. Such a procedure is admitted only by a decision record that names it, and this record admits the feedback tools.

<a id="r9"></a>**R9.** The texts the feedback tools print stand on a page of their own, `shared/FEEDBACK.md`, written out word for word there. On that page their keys are the family `K`, and its anchors start at `g10`. [Rule 1 of plc-0009-shared-code](../policies/plc-0009-shared-code.md#r1) now sends every text of the shared code to the page of shared messages. So it gains a sentence: the texts of a kit procedure stand on that procedure's own page instead. The change touches neither [kit-shared-gate-code](../../shared/GATE.md) nor [the page of shared messages](../../shared/MESSAGES.md). So [rule 11 of plc-0009-shared-code](../policies/plc-0009-shared-code.md#r11) raises no module.

<a id="r10"></a>**R10.** The tools' fixtures stand in `shared/tests/`, since they belong to no module's tests, as [law 7 of CLAUDE.md](../../CLAUDE.md#law-7) names them. A runner script starts them, and the gate list runs that script as its entry `shared-tests`.

<a id="r11"></a>**R11.** [The requirements matrix](../requirements.md) gains no rows. The matrix traces what modules implement, and the feedback tools' own page is their specification.

<a id="r12"></a>**R12.** [kit-install-guide](../../INSTALL.md) gains a section on feedback. [Rule 2 of plc-0011-install-guide](../policies/plc-0011-install-guide.md#r2) gains a clause for that section. [The README](../../README.md) gains one line about it. [kit-intent](../../INTENT.md#i3) says that friction also flows back as a feedback file.

<a id="r13"></a>**R13.** The shared package goes to version 2.10.0 and skips release 2.9.0 of the branch `work/doctor-pilot`. On 2026-12-19 that branch held the record number 0164 and that release. No module is raised. A consumer needs the tag `constitution-layer-kit-v2.10.0` to install the tools, and the session pushes it only on the decider's go-ahead.

<a id="r14"></a>**R14.** The procedure has three honest limits:

- **The text binds no one.** Nothing makes a session follow the pasted text.
- **Read-only holds inside the tools alone.** The text only asks it of the session, whose guard is the developer's own permission prompts.
- **The kit sends nothing.** The developer decides whether the file leaves the project.

## Applied

The record is `active` while its branch is built, and the branch's last commit completes this section.

## Carry list

The branch's last commit completes this list, one entry for each ruling.
