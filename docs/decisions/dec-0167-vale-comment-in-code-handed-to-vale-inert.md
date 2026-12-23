---
id: dec-0167-vale-comment-in-code-handed-to-vale-inert
type: task-record
title: A Vale comment the language check takes for code is handed to Vale inert, and a fence line is read as CommonMark reads it
status: inactive
stakes: process
decider: Eugene Chernyshov
---

# A Vale comment the language check takes for code is handed to Vale inert, and a fence line is read as CommonMark reads it

## Context

Defect H38 of the kit's defect ledger, found on 2026-12-22, is in module [`const-language`](../requirements.md#const-language). The gate reads a fence and a code span in its own way, and Vale reads them as CommonMark does. The two readers differ. Two lines show it. One is a backtick fence with a backtick after its run. The other is a closer with words after its run. Each is a fence to the gate and no fence to Vale. The gate then takes a Vale comment after such a line for code and leaves it as it stands. Vale obeys the comment, and every rule is off for the rest of the page. No finding says so.

The cause is the gate's reader. Three other forms show it. One is a fence line inside an HTML block. One is a fence closed by the end of a list item. One is a code span that CommonMark does not read. Each form has the same effect. R4 of [dec-0046-language-module-rulings](dec-0046-language-module-rulings.md#r4) says that a comment inside code is a mention. Vale does not honour it, and the gate leaves it as it stands. That holds only where the gate and Vale read the same code.

## Options

- **A. Follow CommonMark.** The gate reads the two fence-line rules, HTML blocks of seven kinds, list items, escapes and runs.
  - **Pros:** [section 5 of the module document](../../modules/const-language/MODULE.md#t5) stays true as written.
  - **Cons:** it is a parser by hand of over 40 lines. The first try missed two forms and the second missed a third. Each miss is silent.
- **B. Report every Vale comment outside a code span.**
  - **Pros:** it closes most of the fence misreads.
  - **Cons:** three forms stay silent. A fenced example of a Vale comment turns red. Section 5 of the module document and R4 of [dec-0046-language-module-rulings](dec-0046-language-module-rulings.md#r4) change.
- **C. Change nothing, and name it in limit 6.**
  - **Pros:** no code.
  - **Cons:** the rules stay off on such a page, and nobody sees it.
- **D. Hand Vale no Vale comment, and add the two fence-line rules.**
  - **Pros:** no misread, known or not, can switch a rule off. The change is a few lines.
  - **Cons:** a comment in code that the gate misreads gets no finding, so limit 6 changes. R4 of [dec-0046-language-module-rulings](dec-0046-language-module-rulings.md#r4) changes for every comment in code.

## Recommendation

The session recommended option D. It closes the loss in every form, where option A chases the forms one by one.

## Choice

The decider picked option D, in chat on 2026-12-23, with the word "D".

## Ruling

<a id="r1"></a>**R1.** A Vale comment that the gate takes for code, inside a fence or a code span, keeps its place and its length. Its word `vale`, the one right after `<!--` and any white space, is replaced by `xxxx`. So the gate hands Vale no Vale comment. A comment outside code is blanked and reported, as before. For a comment in code, this replaces the last sentence of R4 of [dec-0046-language-module-rulings](dec-0046-language-module-rulings.md#r4). That sentence says it is "left as it stands". The other sentences of that ruling stand.

<a id="r2"></a>**R2.** A backtick fence opens on a line that has no backtick after its run. A tilde fence may hold backticks after its run, as CommonMark says. A fence closes on a run of its own character, at least as long as the opener, followed only by spaces or tabs. A carriage return before the line feed is the end of the line, not text after the run.

<a id="r3"></a>**R3.** Limit 6 of the module document names what stays unreported. Four cases are taken for code. One is a comment after a fence line in an HTML block. One is a comment after a fence line that the end of a list item closes. One is a comment after the line that closes a fence opened on a bullet line. One is a comment in a code span that CommonMark does not read. Each keeps its place with `vale` replaced, so Vale does not honour it, and it gets no finding.

## Applied

The commits of this record's branch apply every ruling. The commit that creates this record applied R1 and R2 as first written, and R3. Before the yes, the carry audit found that a closer with a carriage return did not close. R2 was corrected in place to say that a carriage return before the line feed ends the line. A later commit of the branch applied it, and R3 was reworded in place in the same way. The branch changes `prepare.py` of the module and its tests, the module document, and the manifest version, which goes from `0.1.9` to `0.1.10`. So the record is born `inactive`. The receipt of the module's eval cases for `0.1.10` comes from a later run.

## Carry list

1. R1 — [the module document](../../modules/const-language/MODULE.md#t7), the sentence on a comment in code.
2. R2 — [the module document](../../modules/const-language/MODULE.md#t7), the two rules for a fence line.
3. R3 — [the module document](../../modules/const-language/MODULE.md#t9), limit 6.
