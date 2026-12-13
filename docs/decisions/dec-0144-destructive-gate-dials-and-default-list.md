---
id: dec-0144-destructive-gate-dials-and-default-list
type: task-record
title: The destructive-command gate refuses flags it never matches, session start names what a list lets pass, and the default list gains three entries
status: inactive
stakes: process
decider: Eugene Chernyshov
---

# The destructive-command gate refuses flags it never matches, session start names what a list lets pass, and the default list gains three entries

A review of the modules in December 2026 found faults in the destructive-command gate of module [`const-interaction`](../requirements.md#const-interaction) and in its dials. It showed each by a run. The commits of this record's branch give the red and the green of each.

The review found five faults. Remember that a project's `destructive` list replaces the default list whole.

1. An entry with a flag such as `-rf` loaded, and no command ever matched it. A project that listed `rm` with `-rf` believed recursive deletes were asked. None was.
2. At `severity: warn` the session-start text was the same as at `block`. The hook lets a listed command run and adds a report afterwards, while the rules text told the model that the hook prompts.
3. A project that copied the install example kept one entry and lost the rest of the default list. Session start said nothing of the entries that were gone.
4. Three texts of the module said that no entry can name `git checkout -- .`. That was false. An entry with the command words `git checkout --` matches it.
5. In double quotes, YAML turns `\b` in a pattern of the dial `handles` into a backspace. The pattern then matches no item. Every list keyed by that form is red, and no line names the dial.

Three corrections needed no choice. Section 1 was ruled already by a text of the module. Section 2 was ruled already by the decider on 2026-12-12. The third is the install example of section 6. No choice was put on it, since it follows from the fault behind section 3, whatever was picked there. Five points were put to the decider, one per message, with lettered options, pros and cons and one recommendation each. The sections below give them in turn.

## 1. A flag that the gate can never match

No choice was needed. [Section 5 of the module document](../../modules/const-interaction/MODULE.md#t5) says how a flag matches. A short flag matches one letter at a time inside any cluster. A long flag matches only as the whole token. Its honest limits already list `find -delete` as not seen. The install note already says that an entry that would load and do nothing is refused. So a single-dash word is refused, and never matched whole.

<a id="r1"></a>**R1.** When the dials load, a flag of a `destructive` entry that the gate can never match is a configuration failure. Such a flag is a lone sign, such as `-` or `--`, or one dash and more than one letter, such as `-rf` or `-delete`. The failure has a message of its own, which names the entry and gives the fix. What stays allowed: a short flag of one letter, a long flag such as `--name`, and a long flag with a value, `--name=value`. A flag that holds white space, or has no leading sign, keeps the older message. A flag that holds a tab takes that older message too. The install note says that a flag after one dash is one letter, matched inside any cluster, and tells a project to write `-r` and never `-rf`.

## 2. The warn line at session start

No choice was needed. The decider had ruled on 2026-12-12 that this change touches one module and no shared code. A word in the shared warn tail would need a release of the shared package. So the correction is a line of the module's own printer.

<a id="r2"></a>**R2.** At `severity: warn`, with a `destructive` list that gates, session start prints one line right after the verbosity line. It says that a listed destructive command is reported, not asked, and that it runs. It tells the model to ask the user in chat before one. At `block`, with an empty list, and where the printer is skipped, it prints nothing for this.

## 3. How a list that leaves defaults out is said at session start

The question was how many lines such a list prints. The printer already prints one line for each dropped wrapper, by R7 of [dec-0066-interaction-reader-dials-and-entry-matching](dec-0066-interaction-reader-dials-and-entry-matching.md#r7).

- **A. One line per command let pass.**
  - **Pros:** it has the form of the wrapper lines, and each line is short and stands alone.
  - **Cons:** many lines at every session start of such a project, each with the same opening words.
- **B. One line with all the commands.**
  - **Pros:** the opening words are paid once, so the start text is shortest.
  - **Cons:** one long line when many commands pass, and it differs from the one-line-per-item form of the wrapper lines.

The writer of the correction and the session recommended B, to keep the start short. The decider picked A in chat on 2026-12-13, with the word "A". The pick differs from the recommendation. The record keeps the objection: the lines cost start text at every session of such a project. Section 5 answers that cost where it can grow past a limit.

<a id="r3"></a>**R3.** A non-empty `destructive` list can let a plain command of the default list pass. Session start then prints one line for each such command. They come after the verbosity line, the warn line of R2 and the empty-list line, in that order. The lines come in the order of the default list and of each default's flags. A list that lets none pass prints none. An empty list prints its own line and no command line.

<a id="r4"></a>**R4.** A plain command is a default's command words with one of its flags, or the words alone where the default has no flag. The printer splits the text as the gate splits a command, through the reader's lists. It names the command when an entry of the default list matches it and no entry of the given list does. The lines claim nothing about another form of a default. Three things can let a command pass with no line. They are a flag after another word, a flag in a cluster, and an option word among an entry's command words. An example is `rm -rf build` under `[rm, -r]`, `[rm, -R]` and `[rm, --recursive]`. A `wrappers` entry that hides a default's program lets its plain commands pass unnamed too.

## 4. Whether the start text points at its own limit

The lines name plain commands only. Another form of a default can pass with no line. The question was whether the start text itself says so.

- **A. With a pointer,** said once after the last command line.
  - **Pros:** the session itself learns that the lines are not the whole list of what passes.
  - **Cons:** more start text for every session that prints the lines, and one more size to state in the module document.
- **B. No pointer.**
  - **Pros:** the shortest text, and each line is true as it stands.
  - **Cons:** the limit stays in the module document and the install note, outside the session's context.

The writer of the correction recommended B. The session recommended A, since one line per command had been picked and one short pointer adds little to it. The decider picked A, said once, in chat on 2026-12-13, with the word "A". So the pick follows the session's recommendation, and not the writer's.

<a id="r5"></a>**R5.** After the last command line, or after the one line of R6, session start prints one pointer line. It says that the text above names only plain commands that the list lets pass. It adds that another form of a default command may pass unnamed. It is printed once. A list that names no command prints no pointer.

## 5. The platform's cap on session-start text

With one line per command, the start text can pass the platform's cap of 10,000 characters on plain hook output in one corner. That corner is a list that leaves most defaults out, beside dials that drop or replace most default wrappers and shells. Over the cap, the platform saves the text to a file. It gives the model the file's path and a preview of at most the first 2,000 characters, which is less than the rules text.

- **A. State the corner as a limit, with no guard.**
  - **Pros:** no new code for a corner that takes dozens of written entries.
  - **Cons:** a project in that corner gets sessions that read only the first 2,000 characters, with no line that says so.
- **B. A guard.** Where the start text would pass the cap, the commands print as one line and not one per command.
  - **Pros:** this path can no longer pass the cap, and one line per command holds everywhere else.
  - **Cons:** two forms of the same text, each with its tests and sizes. The printer must measure the whole text before it prints. Long pairs of `boundary_examples` can still pass the cap.
- **C. One line with all the commands, always.**
  - **Pros:** one form, the shortest text, and no cap corner from these lines.
  - **Cons:** it gives up the one-line-per-command form of section 3, and long pairs can still pass the cap.

The session recommended A, since no project had met the corner and long pairs can pass the same cap today. The decider picked B in chat on 2026-12-13, with the word "B". The pick differs from the recommendation. So the guard is built, with the cost the record names in the cons of B.

<a id="r6"></a>**R6.** The printer builds every line first, with one line per command. It counts the whole text it is to print: the rules text, then every printer line with its line end. Where the count is over 10,000 and two or more commands are named, one line with all the commands replaces the command lines. The commands stand in it joined by `; `. The pointer of R5 follows that line. A count of exactly 10,000 keeps one line per command, and so does a single command.

<a id="r7"></a>**R7.** The count goes by code point. A character outside the basic plane counts as two, and each line end counts as one. The count never goes through an encoder, which refuses a lone surrogate. It is made before the output is written.

<a id="r8"></a>**R8.** Two limits stay, and the module document states them. The first is the dial `boundary_examples`, which has no size limit, so long pairs can still pass the cap. The second is a character that the output writes as a longer escape. Examples are a lone surrogate and a character that the output encoding lacks. The written text is then longer than the count. The rules text, which the wrapper prints, is written as it is and is counted from its file.

## 6. The install example keeps the default list

No choice was put. It follows from the fault behind section 3, whatever was picked there. The install example, copied as it stood, left one entry and dropped the rest of the default list.

<a id="r9"></a>**R9.** The install note's example of the dials keeps the default list. It shows the `destructive` key as a comment, with its entries. It says that a list replaces the whole default list. It says that leaving the key out keeps it.

## 7. What the default list gains

Three texts of the module said that no entry can name `git checkout -- .`. R8 of [dec-0042-interaction-module-rulings](dec-0042-interaction-module-rulings.md#r8) had left the command out of the default list for an argument form it was thought to need. The three texts are corrected whichever option is picked. They are the second honest limit of [section 9 of the module document](../../modules/const-interaction/MODULE.md#t9). They are also the hook paragraph of the module's README and the limits paragraph of the install note. The question was whether the default list gains commands apart from that repair.

- **A. No addition.**
  - **Pros:** no new prompt for any project, and R8 of [dec-0042-interaction-module-rulings](dec-0042-interaction-module-rulings.md#r8) stands whole.
  - **Cons:** `git checkout -- .` still runs unasked in a project on the defaults, though the one reason it was left out is known to be false.
- **B. Add the entry `git checkout --` alone.**
  - **Pros:** it closes the one gap that came from a false premise. The same act through `git restore` is asked already.
  - **Cons:** one more prompt for projects on the defaults. `git checkout .` and `git checkout main -- a` still pass under the default list, which has no entry for them.
- **C. B, and two more entries.** They are `git switch` with `-f`, `--force` or `--discard-changes`, and `git push` with `--delete` or `-d`.
  - **Pros:** a forced switch loses the same work as `git checkout -f`, which is asked already. Deleting a branch on the remote is asked too.
  - **Cons:** three new kinds of prompt. No project had reported these two commands. A deleted remote branch is often still in a clone, so less is lost.

The writer of the correction and the session recommended B. The decider picked C in chat on 2026-12-13, with the word "C". The pick differs from the recommendation. The record keeps the objection that the two added entries have no report behind them.

<a id="r10"></a>**R10.** The default list of the dial `destructive` holds seventeen entries. It gains three: `git push` with `--delete` or `-d`, `git checkout --` with its words alone, and `git switch` with `-f`, `--force` or `--discard-changes`. Each entry carries its teaching text and its reversible alternative. [Section 7 of the module document](../../modules/const-interaction/MODULE.md#t7) gives them word for word as the code has them.

<a id="r11"></a>**R11.** This ruling reverses R8 of [dec-0042-interaction-module-rulings](dec-0042-interaction-module-rulings.md#r8) in part. The reversed part is R8's default list of fourteen entries, and its naming of `git checkout -- .` among what the list leaves out. The rest of R8 stands. Each entry carries its teaching text and its reversible alternative in the module's document. What the list leaves out is named there and in the gate's own words. SQL is no shell gate's default. The older record is accepted and is not touched.

<a id="r12"></a>**R12.** The three texts that said no entry can name `git checkout -- .` say what is true. The entry `[git, checkout, --]` matches a command with no word between the verb and `--`, so `git checkout -- .` asks. It also asks where options stand before the `--`, and where one word follows an option written without `=`, so `git checkout -q main -- a` asks. The default entry does not reach `git checkout .`, `git checkout HEAD -- a` or `git checkout main -- a`. A project that wants more asked lists it itself. An entry `[git, checkout, .]` names `git checkout .` alone. An entry `[git, checkout]` with no flags asks for every checkout.

## 8. A handle pattern that holds a control character

In double quotes, YAML turns `\b` in a pattern of the dial `handles` into a backspace.

- **A. Refuse in code, and warn in the install note.** A pattern that holds a control character, or a line or paragraph separator, is refused when the dials load. The message names the dial and says to use single quotes.
  - **Pros:** a file already written is caught, and the message names the true cause and the exact fix.
  - **Cons:** a raw tab in a pattern, which works, is refused too. While a pattern is refused, the module's three entry points stop with exit 1 until the one-line fix.
- **B. Warn in the install note only.**
  - **Pros:** nothing that loads today stops loading.
  - **Cons:** a file already written keeps failing with no line that names the dial.

The writer of the correction and the session recommended A. The decider picked A in chat on 2026-12-13, with the word "A".

<a id="r13"></a>**R13.** A pattern of the dial `handles` that holds a control character, or a line or paragraph separator, is a configuration failure when the dials load. The message shows each such character as its escape. It says to write the pattern in single quotes. It says to write a tab or a line break that the pattern needs as `\t` or `\n`. A raw tab is refused too. The install note tells a project to write each pattern in single quotes, since in double quotes YAML turns `\b` into another character.

<a id="r14"></a>**R14.** Some things stay allowed in a pattern of `handles`. Any other character is allowed, a no-break space included. A tab or line break is allowed where it is written as the escape `\t` or `\n` in a pattern in single quotes. In double quotes YAML makes a real tab of `\t`, which is refused. A pattern that does not compile, and an empty list, stay refused as before.

## Applied

The commits before this record on its branch apply every item. This record's own commit raises the module's manifest to `0.1.4`. So the record is born `inactive`. The first commit of the branch re-set the ceiling `install-notes` of the dials file by the rule at the key `ceilings`. The dials file calls such a re-set routine, so no ruling stands for it.

<a id="r15"></a>**R15.** On update to `0.1.4`, a project meets these changes. Three new kinds of prompt come with the default list, for `git push --delete`, `git checkout --` and a forced `git switch`. Each is a refusal in a headless session. A file with a flag such as `-rf` stops the module's three entry points with exit 1. So does a file with a `handles` pattern that holds a control character. They stay stopped until the one-line fix that the message gives. A project that copied the old install example keeps its one-entry list. It now reads the lines that name what the list lets pass.

## Carry list

1. R1 — [the dials of the module](../../modules/const-interaction/MODULE.md#t7), row `destructive`; [the invariant](../../modules/const-interaction/MODULE.md#t5); [the error messages of the module](../../modules/const-interaction/MODULE.md#t6), row C5; [the install note](../../modules/const-interaction/plugin/INSTALL.md), step 3; [the dials reader](../../modules/const-interaction/plugin/scripts/interaction_gate/dials.py).
2. R2 — [the always-on content](../../modules/const-interaction/MODULE.md#t6), item 3 of the list; [the messages of the module](../../modules/const-interaction/MODULE.md#t6), row Z1; [the printer](../../modules/const-interaction/plugin/scripts/interaction_gate/session.py).
3. R3, R4 — [the dials of the module](../../modules/const-interaction/MODULE.md#t7), row `destructive`; [the always-on content](../../modules/const-interaction/MODULE.md#t6), item 5 of the list; [the honest limits](../../modules/const-interaction/MODULE.md#t9), limit 10; [the printer](../../modules/const-interaction/plugin/scripts/interaction_gate/session.py). The rule for naming a command stands in [the checks](../../modules/const-interaction/plugin/scripts/interaction_gate/checks.py).
4. R5 — [the always-on content](../../modules/const-interaction/MODULE.md#t6), item 5 of the list; [the messages of the module](../../modules/const-interaction/MODULE.md#t6), row Z1; [the honest limits](../../modules/const-interaction/MODULE.md#t9), limit 10.
5. R6, R7 — [the always-on content](../../modules/const-interaction/MODULE.md#t6), item 5 of the list; [the printer](../../modules/const-interaction/plugin/scripts/interaction_gate/session.py).
6. R8 — [the honest limits](../../modules/const-interaction/MODULE.md#t9), limit 11; [the always-on content](../../modules/const-interaction/MODULE.md#t6), the budget paragraph; [the printer](../../modules/const-interaction/plugin/scripts/interaction_gate/session.py).
7. R9 — [the install note](../../modules/const-interaction/plugin/INSTALL.md), step 3.
8. R10 — [the default entries](../../modules/const-interaction/MODULE.md#t7), items 2, 5 and 6; [the default list in the code](../../modules/const-interaction/plugin/scripts/interaction_gate/model.py).
9. R11 — history only: it names the part of R8 of dec-0042 that this record reverses. What stands of it is stated in the module document, where R10 and the rest of this list point.
10. R12 — [the honest limits](../../modules/const-interaction/MODULE.md#t9), limit 2; [the install note](../../modules/const-interaction/plugin/INSTALL.md), the limits paragraph. The module's README says it too, in its hook paragraph, and binds nothing.
11. R13, R14 — [the dials](../../modules/const-interaction/MODULE.md#t7), row `handles`; [the error messages](../../modules/const-interaction/MODULE.md#t6), row C5; [the install note](../../modules/const-interaction/plugin/INSTALL.md), step 3; [messages.py](../../modules/const-interaction/plugin/scripts/interaction_gate/messages.py).
12. R15 — history only: what an update to `0.1.4` brings, which R1, R10 and R13 state for every version from it on.
