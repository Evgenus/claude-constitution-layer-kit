---
id: dec-0146-hook-commands-judged-and-html-links-read
type: task-record
title: The commit-log check judges the hook command, the trailers of a merge share one paragraph, and an HTML link is read by its text
status: inactive
stakes: process
decider: Eugene Chernyshov
---

# The commit-log check judges the hook command, the trailers of a merge share one paragraph, and an HTML link is read by its text

A review of the modules in December 2026 found five places where a check or a text of a module said what was not so. It showed each by a run. The commits of this record's branch give the red and the green of each.

1. Module [`const-change-cost`](../requirements.md#const-change-cost) logs each commit through two hooks in git's configuration. Its check and its start hook took any command that was not blank. With the command `true`, no commit was logged and both found nothing wrong.
2. The `--remove` of its setup edits the clone's own file alone. It said the hooks were removed while git still read them from another file.
3. Its skill taught a merge command that put the cost lines alone in the last paragraph of the message. A second paragraph of trailers after them hid them from git, with no word said.
4. The command of module [`const-locations`](../requirements.md#const-locations) refused the territory `docs/notes` as "the single path". That pattern claims every file in the folder.
5. Module [`const-referencing`](../requirements.md#const-referencing) checks a Markdown link that shows a document's id and opens another file. It read no text of a link written as `<a href>`. A right one with its id in backticks got a false red.

Five points were put to the decider, one per message, with lettered options, pros and cons and one recommendation each. The first item had two of them, and the second needed no choice.

## 1. Which hook command the check accepts

The setup writes each hook as `python3 -c '<a small program>'`. The question was which command counts as right. Three options were weighed, and two of them, A and C, were put to the decider. B, any command that holds the program, was dropped before. It passed a hook switched off with `#`, which logs nothing.

- **A. The exact text the setup writes.** Any other command is named as wrong.
  - **Pros:** it is the simplest rule. No command that logs nothing passes, and no hand edit does. The setup is the only writer the module's document names.
  - **Cons:** where git cannot find `python3`, a person can mend the hook with a full path. That hook logs, and A names it at every session start. Following the message then stops the log, and the check says all is well.
- **C. The exact text, or the same with a full path to `python3`.** The path must name a program that exists and can be run.
  - **Pros:** it leaves that mend alone; it still names `true`, a hook switched off with `#`, a path that is gone and a lost quote.
  - **Cons:** it needs about ten more lines of code. It passes the path of another program, such as `/usr/bin/true`, which logs nothing. It names other mends that work, such as one that sets `PATH` in front, and following the message stops those.

Both share one cost. Where a later release changes the program, each clone set up before it is named until the setup runs again.

The session recommended C, since the full path is the likeliest hand edit that still works, and A tells the person to break it. The decider picked C in chat on 2026-12-14, with the words "C, also a full path".

The audit of this change raised a second choice: whether the check also reads git's `enabled` settings, which switch a hook off. Its two options have letters of their own.

- **A. Name such a hook.** The check and the start hook name a hook that is switched off.
  - **Pros:** the check then never calls a clone right whose hooks are switched off. A forgotten setting in a global file is found.
  - **Cons:** it needs new code and new words after the fix was checked. A person who switched the log off on purpose is told at every session start.
- **B. State the limit.** The module's document says that the check does not read these settings.
  - **Pros:** it needs no code, and the report still names each commit that was not logged.
  - **Cons:** the check says all is well while nothing is logged.

The session recommended B, since the switch is git's own and is set on purpose. The decider picked it in chat on 2026-12-14, with the word "B".

<a id="r1"></a>**R1.** A hook of the commit log stands when its `command` is the setup's own and its `event` is the hook's own. That git's `enabled` settings are not read is a limit the module states. The setup's own command is three words: `python3`, `-c` and the setup's program. The full path of a program that can be run may stand in place of `python3`. A text with a line break, or one whose quote is not closed, is not that command. Of several `command` values git acts on the last. Of the `event` values it acts on all, and an empty one clears those before it.

<a id="r2"></a>**R2.** A hook is missing where its `command` or its `event` is set nowhere, and its other key is then not judged. A key that is set otherwise than R1 asks is named with the file of its last value, or as set in the environment. `--check` names it in a line of its own and still exits 0. The start hook names it in a line of its own at each session start.

<a id="r3"></a>**R3.** The fix both lines lead to is the setup command, which replaces a command the person wrote. A session runs it only when the person asks. Where the check still names a key after that, the key is set in the place the line names. A session takes it out of there only at the person's word.

## 2. What `--remove` leaves

No choice was needed. The setup never wrote the other files, and a change there would reach every repository that reads them. So the command leaves them alone and says what still stands in them.

<a id="r4"></a>**R4.** `--remove` edits the clone's own file and no other. After that it prints one note for each hook and each file in which git still reads a `command` or an `event` of it. The note gives the command that takes the key out of that file. For a key set by the environment, the note says to unset the variable. The exit code stays 0. A session runs the command of a note only when the person asks.

## 3. The form of a merge with other trailers

Git reads trailers from the last paragraph of a message alone. The question was which command the skill teaches for a merge the session makes itself. With every option the session reads the trailers back after the merge, and amends the merge where one is missing or broken.

- **A. One command that prints every trailer.** The cost lines and the other trailers go into one paragraph of a single `git merge` command.
  - **Pros:** it is the smallest change; there is one command and no file; the eval's checks stay as they are.
  - **Cons:** each apostrophe in a value needs an escape. Two plain ones can land a merge with no trailer git reads, and only the reading after the merge shows it. If the cost report fails, the merge still lands, without cost lines.
- **B. A message file.** The session writes the message to a file, adds the cost lines to it, and merges with that file.
  - **Pros:** apostrophes need no care; if the cost report fails, no merge is made.
  - **Cons:** the session makes a new file for each try and deletes it. Three slips stay silent until the reading after the merge. They are an empty last line, a missing line end, and a second try on the same file. One check of the eval is rewritten.
- **C. Merge and commit apart.** The merge stops before its commit, and `git commit --trailer` places each trailer.
  - **Pros:** git places the trailers itself; plain apostrophes stop the commit in most cases; the eval's checks stay.
  - **Cons:** a project's `pre-merge-commit` hook is passed over, and nothing shows it. A `pre-commit` hook that refuses commits on `main` stops every such merge. After a failure the merge stays open and is finished by hand.

The session recommended A, since the reading after the merge shows its silent slips, and it is the smallest change. The decider picked B in chat on 2026-12-14, with the words "B, a message file". The pick differs from the recommendation. The record keeps the objection: B is the larger change, and it is no safer than A once the trailers are read back.

<a id="r5"></a>**R5.** The cost lines and every other trailer of a merge message stand in one paragraph, the last. For a merge on the forge's page, the person gets the cost lines to paste there, beside any trailer.

<a id="r6"></a>**R6.** A merge that a session makes itself takes a message file. The file holds the subject, an empty line and the other trailers, each line closed by a line end. The cost report is added to its end, and the merge runs only when the report succeeds. The file is new for each try and stands outside the repository. The merge takes `--no-log`, since git's setting `merge.log` would add a list of commits as the last paragraph.

<a id="r7"></a>**R7.** After the merge the session has git print the trailers it reads. Where one is missing or broken, the session amends the merge before any push. The cost report then takes the range `HEAD^1..HEAD^2`.

## 4. A territory with no wildcard

A project may write a territory as `docs/notes`, with no wildcard. The pattern alone does not say whether it names a folder or one document. Only the end of the old message named the form that works, `<dir>/**`.

- **A. A message of its own for a folder.** The command still refuses, and prints the exact edit, `docs/notes/**`.
  - **Pros:** the edit is ready to copy. `docs/notes/`, with a slash at the end, gets the same answer. The message for a single document stays short and firm.
  - **Cons:** the project still loses one refused run and makes one edit per kind. It needs a new message and four new rules. The rules guess from the name: a file `docs/README` is called a folder, and a folder `docs/old.md` a single document.
- **B. Accept the folder.** The command creates the document in `docs/notes/`, as if `docs/notes/**` were written.
  - **Pros:** no refusal, no edit and no lost turn; the pattern claims the same documents, so the place is as sure.
  - **Cons:** it needs the same four rules. Where no file `docs/README` exists, that territory makes a folder of that name with no warning. The effect report then counts documents written by hand there as missed.
- **C. Reword the old message only.** It says what holds if the pattern names one document, and what holds if it names a folder.
  - **Pros:** it guesses nothing, so it is true whatever the name; it is the smallest change; it can grow into A or B later.
  - **Cons:** the project still loses one refused run and makes one edit per kind. The session puts its own folder into `<dir>/**`. The message for a single document is longer and less firm, and `docs/notes/` keeps another message.

The session recommended C: beside A it leaves the session one small step, and it avoids rules that can guess wrong. The decider picked C in chat on 2026-12-14, with the words "C, reword".

<a id="r8"></a>**R8.** A territory of one path, with no wildcard and no slash at its end, has no home, and the command refuses it with one message. The message says that nothing new is born there if it names one document. It says that no home follows from this form if it names a folder. Its fix is to create one document by hand at that path, once. For a kind with many documents, the fix is to write the folder as `<dir>/**`.

## 5. A link written as `<a href>`

The question was whether the check of an id link, and the repair `move-document.sh --ids`, read the text of `<a href>`. Both options mend the false red.

- **A. Read the text.** The check and the repair treat such a link like a Markdown link.
  - **Pros:** the module does what its document says, which speaks of "a link" with no exception. A misleading link is refused when it is written. One command repairs the old ones.
  - **Cons:** after the update a project's scan and CI turn red on each such old link. An edit of that document is blocked by default. The check has no switch of its own. Where an id is an everyday word, such as `install`, a right link can turn red, and the repair aims it wrongly. Markdown links have this already.
- **B. Declare a limit.** The module's document says that the check does not read such links.
  - **Pros:** no project turns red after the update, and the repair rewrites no HTML link. The case is rare, since the kit teaches the Markdown form.
  - **Cons:** a misleading HTML link stays, and only a reader can find it.

The session recommended A, since each new red names a real fault in nearly every case and gives its repair. The decider picked A in chat on 2026-12-14, with the words "A, read the text".

<a id="r9"></a>**R9.** A link written as `<a href>`, its target in quotes, is judged by its text, without the tags inside it. Where that text is a document's id and the link opens another file, the link is a finding. The repair `--ids` aims it at that document. The text is part of the link, so a bare form or an id in backticks inside it is no finding.

<a id="r10"></a>**R10.** The text runs to the first `</a>`, on a later line too. It is at most 1,000 characters long, the tags inside it counted, and holds no other `<a`. Where no such end is found, the link has an empty text and is not judged by it.

## Earlier rulings changed in part

<a id="r11"></a>**R11.** This record widens R2 of [dec-0117-change-cost-module-rulings](dec-0117-change-cost-module-rulings.md#r2) in two parts. By it, while either key is missing, the start hook names the missing keys and the setup command. Under R2 of this record the hook also names a key set otherwise. By it, the command removes the two keys when asked. Under R4 the command also says what it left. The rest of that ruling stands.

<a id="r12"></a>**R12.** This record widens R10 of [dec-0117-change-cost-module-rulings](dec-0117-change-cost-module-rulings.md#r10) in one part. By it, `--check` reports whether the two keys stand. Under R1 a hook stands only with the command and the event the setup gives it. The rest of that ruling stands.

## Applied

The commits of this record's branch apply every item, so the record is born `inactive`. The three modules take a new version each, and the shared package does not change.

<a id="r13"></a>**R13.** On update, a project can meet two new messages, among others. The start line can name a hook command that a person edited by hand. The scan of references can turn red on an `<a href>` link that shows one document's id and opens another file.

## Carry list

1. R1 — [the module's reading of row A15.5](../../modules/const-change-cost/MODULE.md#t3); [its limit 24](../../modules/const-change-cost/MODULE.md#t9); [the judging code](../../modules/const-change-cost/plugin/scripts/change_cost_gate/setup.py), `is_own_command` and `judge_hooks`.
2. R2 — [the module's reading of row A15.5](../../modules/const-change-cost/MODULE.md#t3); [the messages of change-cost](../../modules/const-change-cost/MODULE.md#t6), rows J1 and J19; [the judging code](../../modules/const-change-cost/plugin/scripts/change_cost_gate/setup.py), `judge_hooks`.
3. R3 — [the skill of change-cost](../../modules/const-change-cost/plugin/skills/share-costs/SKILL.md), section 1; [its rules](../../modules/const-change-cost/MODULE.md#t5), J-a; [its messages](../../modules/const-change-cost/MODULE.md#t6), row J19.
4. R4 — [the messages of change-cost](../../modules/const-change-cost/MODULE.md#t6), row J18; [its skill](../../modules/const-change-cost/plugin/skills/share-costs/SKILL.md), section 1.
5. R5, R6, R7 — [the skill of change-cost](../../modules/const-change-cost/plugin/skills/share-costs/SKILL.md), section 3, step 3; [its rules](../../modules/const-change-cost/MODULE.md#t5), J-b.
6. R8 — [the rules of locations](../../modules/const-locations/MODULE.md#t5), L-c; [its messages](../../modules/const-locations/MODULE.md#t6), row L5.6.
7. R9 — [the module's reading of row A5.1](../../modules/const-referencing/MODULE.md#t3); [its limit 8](../../modules/const-referencing/MODULE.md#t9), on the quotes; [the repair](../../modules/const-referencing/plugin/scripts/referencing_gate/repair.py).
8. R10 — [the module's reading of row A5.1](../../modules/const-referencing/MODULE.md#t3); [the reading of links](../../modules/const-referencing/plugin/scripts/referencing_gate/links.py), `_HREF` and the comment above it.
9. R11, R12 — history only: they name the parts of two rulings of dec-0117 that R1, R2 and R4 change.
10. R13 — history only: what an update brings, which R1, R2 and R9 state for every version from it on.
