---
id: dec-0161-a-name-that-is-not-utf-8-is-named-and-stops-the-checks
type: task-record
title: A Markdown file whose name is not valid UTF-8 stops the checks, which name it
status: inactive
stakes: process
decider: Eugene Chernyshov
---

# A Markdown file whose name is not valid UTF-8 stops the checks, which name it

## Context

A Linux disk takes a file name in any bytes. An old file can have a name in an old encoding, such as Latin-1, which is not valid UTF-8. The disk of a Mac refuses such a name, but git can still hold it.

A review of the kit in December 2026 found that one such Markdown file ended many checks with the line "unexpected failure inside the checker". On 2026-12-17 the old code was run on a Linux disk with one such file and the modules' dials set. Nine scans ended so, and so did the five hooks that judge a document before a write. A hook that fails lets the write pass. The line blamed the gate, and named neither the file nor a way to mend it.

The fault was in the shared package. Its matcher, the part that matches paths against patterns, could not take such a name.

No project is known to have met it. The decider had picked, in chat on 2026-12-17, to mend every open finding of that review. So leaving it was no option.

## Options

Each option needs one release of the shared package and new eval receipts of all twelve modules.

- **A. Stop, and name the file** with the command that renames it.
  - **Pros:** the least code. It is the rule that a listed file nobody can read already has, the shared message `C12.10`.
  - **Cons:** until the rename these checks examine nothing, and the hooks let writes pass. A file that must keep such a name has no way out.
- **B. Keep the bytes and read the file.**
  - **Pros:** the file may keep its name, and almost every check examines it.
  - **Cons:** the most code, two modules included. The links inside the file stay unchecked, since the link checker refuses its path.
- **C. Leave the file out, with a note in each scan.**
  - **Pros:** every other document is judged at once.
  - **Cons:** a scan can be green with a document that nobody read.

## Recommendation

The session recommended A. One rename ends the fault, and the others put more code into the kit for a rare name.

## Choice

The decider picked A in chat on 2026-12-17, with the words "Stop and name it". The session had told them what R3 says, and that the effect reports go on beside such a file and do not name it. It had also told them that a file which must keep such a name has no way out.

## Ruling

<a id="r1"></a>**R1.** A listed Markdown file can stand on the disk under a name that is not valid UTF-8. It stops each check that lists the Markdown files of the tree. The check ends with the shared message `C12.17`, exit 1. The message names the path up to and with its first part that is not valid UTF-8, and gives the command that renames it.

<a id="r2"></a>**R2.** The shared matcher and the output log keep the bytes of such a name. So a check that lists no Markdown still judges a change that holds one.

<a id="r3"></a>**R3.** Until the rename such a check examines nothing, and its hook lets a write pass. Each run names one such file.

<a id="r4"></a>**R4.** The scan of module [`const-doc-budgets`](../requirements.md#const-doc-budgets) stops so even where the project sets no ceiling. Before, that scan was green beside such a file.

<a id="r5"></a>**R5.** The effect reports of modules [`const-locations`](../requirements.md#const-locations) and [`const-meta-types`](../requirements.md#const-meta-types) go on beside such a file, and do not name it. The first counts no moment of its rules [W1 and W2](../../modules/const-locations/MODULE.md#t13) for a `Write` of a new document. The second counts no moment of its rules [W1 and W5](../../modules/const-meta-types/MODULE.md#t13). Its rule W3 can misjudge a document that was moved, or written in another place, after a red. Before, both reports stopped and said so.

<a id="r6"></a>**R6.** The change raises `__version__` of the shared package to `2.8.0`, and the release every module requires with it. Each module takes its next version. Rules 7 and 11 of [plc-0009-shared-code](../policies/plc-0009-shared-code.md#r11) ask for both, since the message is new on a shared page.

<a id="r7"></a>**R7.** A project installs the release of the shared package first and updates the plugins after it. In the other order each gate stops until the release is there.

## Applied

The commits of this record's branch apply every item, so the record is born `inactive`.

## Carry list

1. R1 — [the shared messages](../../shared/MESSAGES.md#g3), row C12.17; [the shared limits](../../shared/GATE.md#g4), limit 7; [the shared listing](../../shared/constitution_layer_kit/repository.py), `list_markdown`.
2. R2 — [the shared messages](../../shared/MESSAGES.md#g3), row C12.17; [the shared items](../../shared/ITEMS.md#g5), row S207; [the matcher](../../shared/constitution_layer_kit/territory.py), `Matcher.match`; [the output](../../shared/constitution_layer_kit/output.py), where the log is opened.
3. R3 — [the shared messages](../../shared/MESSAGES.md#g3), row C12.17; [the shared limits](../../shared/GATE.md#g4), limit 2.
4. R4 — [the limits of doc-budgets](../../modules/const-doc-budgets/MODULE.md#t9), limit 8.
5. R5 — [the effect of locations](../../modules/const-locations/MODULE.md#t13) and [the effect of meta-types](../../modules/const-meta-types/MODULE.md#t13), the paragraph after the table.
6. R6 — history only: the raise and the new versions of this change.
7. R7 — [the install guide](../../INSTALL.md#s4), part "Update"; [the shared limits](../../shared/GATE.md#g4), limit 3, for the stop.
