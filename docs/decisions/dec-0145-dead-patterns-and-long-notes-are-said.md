---
id: dec-0145-dead-patterns-and-long-notes-are-said
type: task-record
title: A module's dead pattern list turns its scan red, a policy's dead territory gets a note, and long notes are cut
status: inactive
stakes: process
decider: Eugene Chernyshov
---

# A module's dead pattern list turns its scan red, a policy's dead territory gets a note, and long notes are cut

In this record a pattern list is dead when the whole list matches no file.

A review of the modules in December 2026 found settings that are valid and reach nothing, with no word said. It showed each by a run. The commits of this record's branch give the red and the green of each.

1. The dial `territories` of five modules could match no file. The scan was then green on 0 documents and did not name the dial. The same held for a lane's `home` and a mention's `files` in module [`const-referencing`](../requirements.md#const-referencing), and for `guides` in module [`const-styling`](../requirements.md#const-styling).
2. The territory of a policy could match no file. The scans of module [`const-meta-types`](../requirements.md#const-meta-types) and module [`const-decision-records`](../requirements.md#const-decision-records) said nothing of it.
3. After a write, the hook of module [`const-language`](../requirements.md#const-language) cut its findings at 8,000 characters and never its notes. The text could pass the 10,000 characters at which the platform shows a file path and a preview in its place.
4. An entry of `const-locations.templates` could name a policy that does not exist. The kind it was meant for was then created without its template.
5. Two lines at session start were missing or false. Module [`const-decision-records`](../requirements.md#const-decision-records) said nothing when its record policy was named and `root_policy` was absent. It and module [`const-catalogs`](../requirements.md#const-catalogs) said "is an empty list" of a dial that was absent.

Four points were put to the decider, one per message, with lettered options, pros and cons and one recommendation each. The fifth needed no choice. The sections below give them in turn.

## 1. A pattern list that matches no file

The question was what the kit does when a file pattern of the dials file matches no file. The kit's template ruled that a zero count is "never a failure and never a silent green". An empty match is often right: a policy may stand before its first document. In one of two repositories read for the choice, three policy territories matched nothing, and all three were right. So an option that refuses every case was not put.

- **A. A note in the scan.** The scan stays green and prints one line that names the setting.
  - **Pros:** it names every case; it fits the template's rule on zero; it has the form of the kit's notes on stale exceptions.
  - **Cons:** CI stays green, so someone must read its output; a right setting gets the note on every scan.
- **B. A line at session start, with no scan note.**
  - **Pros:** it reaches a reader in every session; it is the nearest to the kit's rule on start lines.
  - **Cons:** CI shows nothing. Five modules that print a fixed text at start would have to run Python. A right setting adds text to every session.
- **C. A red scan for a module's own pattern, a note for a policy's territory.**
  - **Pros:** CI stops on a mistyped pattern of a module.
  - **Cons:** it reverses the template's rule that zero is never a failure; a project that sets `territories` before its first document is red until one exists.
- **D. Leave the modules as they are,** and let a separate tool that examines an installation report it.
  - **Pros:** no work in the modules; such a tool can weigh each case.
  - **Cons:** every case stays unsaid in the modules, and no project has such a tool.

The session recommended A, since it breaks no rule and does not stop a project whose documents are still to come. The decider picked C in chat on 2026-12-13, with the words "C, red scan". The pick differs from the recommendation. The record keeps the objection: a project that sets a pattern before its first file has a red scan for a setting that is right.

<a id="r1"></a>**R1.** Where the key `territories` stands in a module's own namespace and the whole list matches no Markdown file git lists, the module's scan gives a finding. The finding names the dial and its patterns. The scan exits 2. It is no configuration failure. No hook changes what it does on a write, and the dial `severity` does not soften it. The rule holds for the five modules that have the dial: [`const-questions`](../requirements.md#const-questions), [`const-styling`](../requirements.md#const-styling), [`const-language`](../requirements.md#const-language), [`const-referencing`](../requirements.md#const-referencing) and [`const-interaction`](../requirements.md#const-interaction).

<a id="r2"></a>**R2.** The same holds for three other keys, each over the files it is read over. A lane's `home` is matched against every Markdown file git lists, covered by `territories` or not. A mention's `files` is matched against the files the scan reads for mentions. The dial `guides` of module [`const-styling`](../requirements.md#const-styling) is matched against every file git lists, Markdown or not.

<a id="r3"></a>**R3.** An absent key and an empty list never give the finding. The rule is of the whole list: one pattern that matches keeps the scan silent, and one beside it that matches nothing goes unnamed. A project that sets such a key before the first file it can match exists has a red scan until git lists one.

<a id="r4"></a>**R4.** The template states the rule for every module of the kit. A zero count is a finding only where a pattern list matches nothing, as R1 to R3 say. It binds `territories`, and each other key that a module's document names for it in its section 7. A dial that no document names for it stays as it was. The paths of a ceiling, of a departure and of a coverage pair are such.

<a id="r5"></a>**R5.** A policy may have a territory that matches none of the Markdown files scanned. It then gets one note in the scan of module [`const-meta-types`](../requirements.md#const-meta-types). A record policy in that state gets one in the scan of module [`const-decision-records`](../requirements.md#const-decision-records). The exit code does not change, and no hook prints the note. Its words are true where the first document is still to come, and where a document names the policy by the envelope key `policy`. An empty or absent territory earns no such note. Neither does a namespace with no policy behind it.

## 2. Where the notes of a write are cut

A hook prints findings, which are to be mended, and notes, which are to be known. Findings were cut at 8,000 characters and notes were not. At its default settings module [`const-language`](../requirements.md#const-language) could pass the platform's limit: a page with 120 passive sentences gave 14,137 characters. Two other modules can pass it only in a project with about 77 policy documents that carry no readable id.

- **A. In the shared package, for every module.**
  - **Pros:** one rule in one place; a later module gets it for nothing; it covers the broken project too.
  - **Cons:** it needs a release of the shared package, which nothing else in this change needs. Every module then requires it, with a new version and new evals. The gates check nothing on a machine until the release is installed there.
- **B. In module [`const-language`](../requirements.md#const-language) alone.**
  - **Pros:** it mends the one module that meets this at its defaults; it needs no release; the function can move to the shared package later.
  - **Cons:** the two other modules keep the gap in a broken project; if a second module needs the cut, the release is paid for then.

The session recommended B, since it mends the one module that meets this at its defaults and needs no release. The decider picked B in chat on 2026-12-14, with the words "B, language only".

<a id="r6"></a>**R6.** After a write, the findings and the notes that module [`const-language`](../requirements.md#const-language) shows share one budget of 8,000 characters. The findings are cut first, and the first is always shown. The notes take what is left, in their order. Where a note is left out, one line says how many are not shown, and that the scan reports them all. The scan is never cut.

<a id="r7"></a>**R7.** No other module cuts its notes.

## 3. The profile check and the note of R5

A profile is a dials file written ahead, from which a project copies its lines. The check `scripts/check-profiles.py` runs every scan on a new repository that holds a profile and its policies. It was red on any note. The note of R5 appears there and is right, since no document is written yet.

- **A. Let this one note pass,** known by its words.
  - **Pros:** the scans still run on a repository whose policies have no document yet, as a new project is. The change is a few lines. A change of the note's words in a module is red in the check.
  - **Cons:** the rule "no note" gets an exception. A new wording of the note owes an edit of the check. Two policies of a profile that claim one folder stay unseen, as before.
- **B. Write a first document for each policy,** so that the note never appears.
  - **Pros:** the rule "no note" stands; the check holds no words of the note; two policies that claim one folder turn it red.
  - **Cons:** more code, and the check must work out a folder from each pattern. The scans no longer run on a repository whose policies have no document yet.

The session recommended A, since the scans then still run on a repository whose policies have no document yet. The decider picked A in chat on 2026-12-14, with the words "A, let it pass".

<a id="r8"></a>**R8.** The profile check lets one note pass: the one of R5, known by the words "matches none of the Markdown files scanned". It stays red on every other note.

## 4. A template entry that names no policy

The command of module [`const-locations`](../requirements.md#const-locations) creates a document from the template that its kind names in `templates`. An entry there may name a policy that does not exist, by a slip or because the policy comes later. The module has no scan, so only a run of the command can say it. Two earlier rulings chose a note for such an id under other keys. One is section 3 of [dec-0019-meta-types-module-rulings](dec-0019-meta-types-module-rulings.md). The other is the ruling of section 1 of [dec-0024-decision-records-module-rulings](dec-0024-decision-records-module-rulings.md). One like case is a stop. The option that R3 of [dec-0036-task-close-module-rulings](dec-0036-task-close-module-rulings.md#r3) chose makes a missing document of a coverage pair a configuration failure.

- **A. Print a note and go on.**
  - **Pros:** the run that leaves the template out says why; an entry may be written before its policy; no other kind is stopped.
  - **Cons:** a note is easy to miss, and the document is then still created without its template; the note repeats on every run.
- **B. Refuse every run** until the entry is mended or taken out, or the policy exists.
  - **Pros:** nobody can miss it; a malformed entry of this list already stops every kind.
  - **Cons:** one entry stops every kind, those with a right entry too; the command that would create the missing policy is refused as well.
- **C. Refuse only a kind that has no entry of its own in the list.**
  - **Pros:** no document is created without its template for this reason; a kind with a right entry is never stopped by it.
  - **Cons:** while the entry stands, a kind that rightly has no template is refused too. A run for a kind with a right entry says nothing of the fault.

The session recommended A, since the note stands in the very run that does the harm and stops nothing that is in order. The decider picked C in chat on 2026-12-14, with the words "C, refuse that kind". The pick differs from the recommendation. The record keeps the objection: a kind that rightly has no template is stopped by an entry that is not its own.

<a id="r9"></a>**R9.** While an entry of `templates` names a policy that does not exist, the command refuses a kind that has no entry of its own there. It exits 1 with a message that names the first such entry, and it writes nothing. A dry run and a run without `--type` are refused too. A kind with an entry of its own is created, with no word of the faulty one. A `--kind` that is no policy at all is told so first, with the ids that are.

## 5. Two lines at session start

No choice was needed. The module document of `const-decision-records` gave a reason for its silence once a policy is named: the gate's note at the write says the rest. That reason fails where `root_policy` is missing, since the hook then skips in its debug log alone. The zero line of both modules was false of an absent dial, and a third module already had words that are true of both.

<a id="r10"></a>**R10.** Module [`const-decision-records`](../requirements.md#const-decision-records) prints one line at session start while its dial `record_policies` names a policy and the dials file holds no `root_policy`. A null `root_policy` counts as none. While both are named it prints nothing.

<a id="r11"></a>**R11.** The zero lines of modules [`const-decision-records`](../requirements.md#const-decision-records) and [`const-catalogs`](../requirements.md#const-catalogs) say that the dial "is empty or absent in" the dials file. The one line serves a missing namespace, an absent key, a key with no value and an empty list.

## Earlier rulings changed in part

<a id="r12"></a>**R12.** This record narrows R3 of [dec-0042-interaction-module-rulings](dec-0042-interaction-module-rulings.md#r3), in its first item alone. That item asks a gate whose own dial leaves it examining nothing for one line at `SessionStart`. A pattern list that is not empty and matches none of the files it is read over owes no such line. The scan names such a list where this record asks for it. The rest of R3 stands, and that record is not touched.

<a id="r13"></a>**R13.** This record changes R3 of [dec-0120-two-profiles-taken-in-the-guides-order](dec-0120-two-profiles-taken-in-the-guides-order.md#r3) in part. By it, every scan prints no note on a new repository with a profile. R8 lets one note pass there. The rest of R3 stands, and that record is not touched.

<a id="r14"></a>**R14.** This record narrows R1 of [dec-0121-falling-grade-after-a-write-is-a-note](dec-0121-falling-grade-after-a-write-is-a-note.md#r1). By it, a grade above the ceiling that is below the last commit's is reported after a write as a note. Under R6 that note is only counted where the findings leave no room for it. The scan still reports the page. The rest of R1 stands, and that record is not touched.

<a id="r15"></a>**R15.** This record changes the last sentence of R7 of [dec-0119-pinned-tool-files-in-the-plugin-root](dec-0119-pinned-tool-files-in-the-plugin-root.md#r7). By it, the opening of the slot guidance names one section as its one text that never stood in the template. The rule of R1 to R3 is a second such text, and the opening names both. The rest of R7 stands, and that record is not touched.

## Applied

The commits before this record on its branch apply every item, so the record is born `inactive`. Each module does the check of R1, R2 and R5 itself, with no change to the shared package. Nine modules take a new version.

<a id="r16"></a>**R16.** On update, a project meets these changes, among others. A scan can turn red on a pattern list that matches no file, until the list is mended or the key is taken out. The scans can give new notes on policies with no document yet. The command that creates documents can refuse a kind it created before. After a write, a long page shows fewer notes and their count.

## Carry list

1. R1 — the messages of each module: [questions](../../modules/const-questions/MODULE.md#t6), row Q2; [styling](../../modules/const-styling/MODULE.md#t6), row Y13; [language](../../modules/const-language/MODULE.md#t6), row L7; [referencing](../../modules/const-referencing/MODULE.md#t6), row R9; [interaction](../../modules/const-interaction/MODULE.md#t6), row L2. The general rule stands in [the slot guidance](../../module-template/slot-guidance.md#s14).
2. R2 — [the messages of referencing](../../modules/const-referencing/MODULE.md#t6), rows R10 and R11, and [its dials](../../modules/const-referencing/MODULE.md#t7), rows `lanes` and `mentions`; [the messages of styling](../../modules/const-styling/MODULE.md#t6), row Y14, and [its dials](../../modules/const-styling/MODULE.md#t7), row `guides`.
3. R3 — [the slot guidance](../../module-template/slot-guidance.md#s14).
4. R4 — [the template](../../module-template/MODULE.md#t10), the examined count; [the slot guidance](../../module-template/slot-guidance.md#s14).
5. R5 — [the messages of meta-types](../../modules/const-meta-types/MODULE.md#t6), row N4, and [its limits](../../modules/const-meta-types/MODULE.md#t9); [the messages of decision-records](../../modules/const-decision-records/MODULE.md#t6), row N4, and [its dials](../../modules/const-decision-records/MODULE.md#t7), row `record_policies`.
6. R6 — [the messages of language](../../modules/const-language/MODULE.md#t6), row N5 and the hook row; [its limits](../../modules/const-language/MODULE.md#t9), limit 4.
7. R7 — [the shared limits](../../shared/GATE.md#g4), limit 14.
8. R8 — [the profile check](../../scripts/check-profiles.py), its docstring; [the install guide](../../INSTALL.md#s6).
9. R9 — [the messages of locations](../../modules/const-locations/MODULE.md#t6), row C5.e, and [its dials](../../modules/const-locations/MODULE.md#t7), row `templates`. The order of the refusals stands in [the creating code](../../modules/const-locations/plugin/scripts/locations_gate/creating.py).
10. R10 — [the always-on content of decision-records](../../modules/const-decision-records/MODULE.md#t6), item 5 of the list and row Z1; [the printer](../../modules/const-decision-records/plugin/scripts/decision_records_gate/session.py).
11. R11 — [the messages of decision-records](../../modules/const-decision-records/MODULE.md#t6), row Z1; [the messages of catalogs](../../modules/const-catalogs/MODULE.md#t6), row Z1. A key with no value is read as absent in [the dials of decision-records](../../modules/const-decision-records/plugin/scripts/decision_records_gate/dials.py) and in [those of catalogs](../../modules/const-catalogs/plugin/scripts/catalogs_gate/dials.py).
12. R12 — [the hook row of the slot guidance](../../module-template/slot-guidance.md#s9). That it narrows R3 of dec-0042 is history only.
13. R13 — history only: it names the part of R3 of dec-0120 that R8 changes.
14. R14 — history only: it names the case of R1 of dec-0121 that R6 changes. The document of const-language states it in row N5, its invariant and limit 4.
15. R15 — [the opening of the slot guidance](../../module-template/slot-guidance.md). That it changes R7 of dec-0119 is history only.
16. R16 — history only: what an update brings, which R1 to R11 state for every version from it on.
