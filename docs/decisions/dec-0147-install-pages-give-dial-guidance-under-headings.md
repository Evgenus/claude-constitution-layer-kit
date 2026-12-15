---
id: dec-0147-install-pages-give-dial-guidance-under-headings
type: task-record
title: Install pages give dial guidance under headings, and a fixture holds their dial keys
status: inactive
stakes: process
decider: Eugene Chernyshov
---

# Install pages give dial guidance under headings, and a fixture holds their dial keys

## Context

The decider asked whether every module documents its dials for a reader in a consumer project. A reading of the kit on 2026-12-13 and 2026-12-15 gave four facts.

1. Every module with dials lists them in its install note, the one page of this kind that ships in the plugin. A text search found every key of each module's dials table on that page.
2. Nothing held that match. Six modules had a fixture that hands the note's example to the gate. No fixture and no kit check compared the note with the dials table or with the keys the gate reads.
3. An install note had a title and no other heading. Its dials stood inside one numbered step, as a commented example. No part of it said which dial to change for a given need.
4. A project on defaults has no trace of a module's dials in its own files. No skill names its plugin's install note. The kit has no one place that leads to the dials of every module.

The session put three questions to the decider, one per message, in chat on 2026-12-15.

## 1. What holds an install note against the gate

### Options

- **A. A fixture in each module.** Each module's tests compare the gate's dial keys, the rows of the dials table and the keys of the note's example.
  - **Pros:** it catches a dial that a page leaves out and a key that a page keeps too long. Six modules already have half of it. An edit of tests alone makes no eval receipt stale.
  - **Cons:** a default written on a page stays with review; the same few lines stand in each module's test file.
- **B. One kit check.** A script of the gate list reads every module's key set, its dials table and its example.
  - **Pros:** one place; a new module is held from its first commit.
  - **Cons:** it reads module code from outside, where the key set is spelt three ways. It is one more entry of the gate list. A default stays with review.
- **C. The gate prints its own dials.** Each gate gains a mode that prints every dial with its default, and a fixture holds the page against that output.
  - **Pros:** defaults come from the code, so nothing can drift; an agent or a script can ask the gate.
  - **Cons:** a new flag on every entry file, a release of the shared package, every eval receipt stale and a version raise of every module.
- **D. Leave it to review.** Nothing is added.
  - **Pros:** no cost; the pages matched on the day.
  - **Cons:** the match stays unheld, and five examples stay untested.

### Recommendation

A, by the session. It closes the two faults that a small edit can open without a sound, and it costs tests only. A default changes through a decision record, and the carry audit of that record reads the install note.

### Choice

A, by the decider, in chat on 2026-12-15.

### Ruling

<a id="r1"></a>**R1.** A module with dials has one fixture item that holds four sets of dial keys equal. The first two are the keys its gate reads and the rows of the dials table of its module document. The third is the keys that the examples of its install note show under the module's namespace. The fourth is the dials that the list after the examples names. A key that stands in an example as a commented line counts.

<a id="r2"></a>**R2.** A module with dials has a fixture item that hands an example of its install note to the gate. The gate accepts it as it stands. This holds for an example that the gate can read as it stands. Some examples hold a placeholder in angle brackets in the place of a value the gate reads. The gate refuses such an example, and R1 alone holds it. The session narrowed this item while it applied it, and the decider may override it.

## 2. How a reader finds the dials, and how the guidance reads

### Options

- **A. A comment in the dials file.** The profiles and the example of the install guide say where each module's dials are listed, and how to find a plugin's root.
  - **Pros:** it stands in the file an agent opens to change a setting; no module changes.
  - **Cons:** the pages stay as dense as they are; a project that already exists adds the comment by hand; nothing holds a comment.
- **B. A pointer in each module's skill.** A clause in the description and a line in the body name the install note.
  - **Pros:** the skill listing reaches every session, in an old project too.
  - **Cons:** ten skills change, each with a stale eval receipt; one module with dials has no skill; the pages stay dense.
- **C. Install notes under headings, with a list of what to change.** The template's note and every module's note are reshaped.
  - **Pros:** a reader finds the settings by a heading and the dial by the need. With A or B added, a reader also finds the page.
  - **Cons:** the notes grow past their ceiling; a step that a record cites must keep its number; every note passes the language check again.
- **D. A separate dials page in each plugin.** A new page holds the dial reference, and the install note points to it.
  - **Pros:** the install notes keep their size.
  - **Cons:** one more copy of each dial list; a new file name that others type; a reader still has to find the page.
- **E. Leave it.** Nothing is added.
  - **Pros:** no cost; no consumer has reported a page that could not be followed.
  - **Cons:** a reader on defaults finds no dial, and the pages stay dense.

### Recommendation

A alone, by the session. The gap that costs most is a project on defaults, where an agent opens the dials file and finds nothing. The density of the pages was the session's own judgment, and no reader had failed on one.

### Choice

C, by the decider, in chat on 2026-12-15. It differs from the recommendation. The decider preferred that the pages themselves read well, and said that the ceiling of the install notes matters little here. C needs A or B so that a reader finds the page. The session added A as its default, since A changes no module, and told the decider so in the same chat. The decider may still take B instead of A, or beside it.

### Ruling

<a id="r3"></a>**R3.** The steps of an install note stand under level-two headings, in the order of the template's install note. The headings are Requires, Install, Settings, Adopt on a repository with findings, Run and observe, CLAUDE.md line, What it does not check and Uninstall. A heading whose steps a module lacks is deleted. No heading changes a step's number or its place. A step that stands out of the template's order stays with its neighbours, under their heading.

<a id="r4"></a>**R4.** The heading "Settings" carries the explicit anchor `dials`. It is the one place that another page links for a module's dials.

<a id="r5"></a>**R5.** Under that heading, the `yaml` examples of the steps show every dial of the module between them. After them, one fixed sentence opens a list: "A change of the module's behaviour is a change of one dial." Each item of the list names a thing a project may want to change and the dial that gives it. Every dial of the module stands in a code span in at least one item. A module with no dial says so in one sentence under the heading.

<a id="r6"></a>**R6.** Once every note has the shape of R3 to R5, the ceiling `install-notes` of the kit's dials file is set again. The rule at its key `ceilings` gives the number.

<a id="r7"></a>**R7.** The two profiles and the dials example of the install guide carry a comment. It says that each module's dials are listed under "Settings" in the install note at its plugin's root. It also says that `claude plugin list --json` gives that root as `installPath`. This is the session's default for finding the page, and the decider may override it.

## 3. One place for the dials of all modules

### Options

- **A. An index with no dial text.** The module table of the root README gains a column that links each module's settings. The install guide points to that table.
  - **Pros:** one place to start from; no dial text is copied, so nothing new can drift.
  - **Cons:** a reader still opens one page per module; review alone holds the README's table.
- **B. A reference profile.** A file under `profiles/` writes every dial of every module at its default.
  - **Pros:** the whole set in one file, in the form a project pastes.
  - **Cons:** a profile holds only what no default gives, and that rule would change. It is one more copy of every default. A dial whose default is absent can only stand as a comment.
- **C. A generated page.** A script builds one page from the settings of the install notes, and a kit check holds it.
  - **Pros:** the full text on one page, which cannot drift from its sources.
  - **Cons:** a generator, a check and an entry of the gate list; a long page with a ceiling of its own; a copy by design.
- **D. Leave it.** Each module's settings are found from the dials file's comment and from its landing page.
  - **Pros:** no cost; a project sets dials one module at a time.
  - **Cons:** no single place to start from.

### Recommendation

A, by the session. It gives one entry point and copies nothing. Question 1 was answered to hold the copies the kit already has, and B and C each add one.

### Choice

A, by the decider, in chat on 2026-12-15.

### Ruling

<a id="r8"></a>**R8.** The module table of the root README has a column that links, for each module, the anchor `dials` of its install note.

<a id="r9"></a>**R9.** The step "Calibrate" of the install guide points to that table as the place to start from.

## Applied

The branch of this record applies every item. All twelve install notes and the template's note have the shape of R3 to R5. Eleven modules have dials, and each has the fixture item of R1. In module [`const-referencing`](../requirements.md#const-referencing) the comparison stands in an item the module already had, since its own numbers end at 100. Eight of the eleven hand an example to their gate, as R2 asks. The other three show examples with placeholders that their gates refuse.

The profiles and the install guide carry R7. The README, the install guide and the module-development page carry R8 and R9. The ceiling of R6 is 14,000 characters. Two more ceilings, `readme` and `install-guide`, were set again by the same rule. The dials file calls such a re-set routine, and each entry's comment names the day and the reason. Each module's manifest version is raised by one, since the install note ships in the plugin.

The record was born `active`, while its change was made. It is `inactive` from the commit that raised the versions.

## Carry list

1. R1, R2, R3, R4, R5 — [the install note row of the template's guidance](../../module-template/slot-guidance.md#s10); [the template's install note](../../module-template/plugin/INSTALL.md), its headings and its section "Settings".
2. R6 — [the kit's dials file](../../constitution.yaml), the comment above the entry `install-notes` of `const-doc-budgets.ceilings`.
3. R7 — [the install guide](../../INSTALL.md#s2), step 4; [the profile for a new project](../../profiles/new-project.yaml); [the profile for an existing repository](../../profiles/existing-repository.yaml).
4. R8, R9 — [the install guide](../../INSTALL.md#s3), step 2 of "Install one module"; [the module-development page](../guide/developing-a-module.md#s1), step 1, which names the lists a new module joins.
