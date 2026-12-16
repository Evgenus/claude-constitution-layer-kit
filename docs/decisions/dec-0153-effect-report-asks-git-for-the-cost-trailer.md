---
id: dec-0153-effect-report-asks-git-for-the-cost-trailer
type: task-record
title: The effect report asks git whether a merge carries its cost trailer
status: inactive
stakes: process
decider: Eugene Chernyshov
---

# The effect report asks git whether a merge carries its cost trailer

## Context

The effect report of module [`const-change-cost`](../requirements.md#const-change-cost) looks at each merge that lands counted commits. Its rule W3 counts whether the merge message carries the trailer `Change-Cost:`. A trailer is a `Key: value` line at the end of a commit message.

The report looked for that line in the last paragraph, with a pattern of its own. Git reads a message another way. A merge that stops on a conflict gets a paragraph `# Conflicts:` under its message, and `git commit --no-edit` keeps it. Git passes over it and still reads the trailers. The report did not, and called a good merge missed.

It was wrong the other way too. A line of prose in the trailer's paragraph mostly keeps git from reading the trailer. The report counted that merge as applied.

R7 of [dec-0146-hook-commands-judged-and-html-links-read](dec-0146-hook-commands-judged-and-html-links-read.md#r7) has the session print the trailers git reads after a merge. So the report and the session could give two answers for one merge.

The fault is rare. The report names no commit there and blocks nothing. On 2026-12-16 the two readings agreed on all 243 merges of this repository's `main`.

## Options

- **A. Ask git.** The report takes git's own answer.
  - **Pros:** the report and the session's check after a merge agree. Every form of the message is read right, both ways.
  - **Cons:** a release, an eval run and a record. A past merge can turn from applied to missed, where git never read its line.
- **B. Drop the closing `#` lines before the look.** The report keeps its own pattern.
  - **Pros:** two lines of code. The merge after a conflict is read right, and no past merge turns to missed.
  - **Cons:** the release, the eval run and the record of A. The module then holds a second copy of one of git's rules. The line of prose is still read wrong, and so are most other forms.
- **C. Declare a limit.** The module's document names the case, and the code stays.
  - **Pros:** no code and no release. The report is advisory and the case is rare.
  - **Cons:** the report goes on calling a good merge missed.

## Recommendation

The session recommended A. It costs what B costs, and it ends the cause.

## Choice

The decider picked A in chat on 2026-12-16, with the words "A, ask git".

## Ruling

<a id="r1"></a>**R1.** Rule W3 of the module's effect report asks git which trailers it reads in a merge message. The rule is applied where git reads a `Change-Cost:` trailer with a value there, and missed otherwise.

<a id="r2"></a>**R2.** A signature changes nothing in that count. With git's setting `log.showSignature` the check of a signed merge is printed too, and the report keeps it out of the answer.

## Applied

The commits of this record's branch apply both items, so the record is born `inactive`. The module takes a new version, and the shared package does not change.

## Carry list

1. R1 — [rule W3 in the module's document](../../modules/const-change-cost/MODULE.md#t13); [the rule's code](../../modules/const-change-cost/plugin/scripts/change_cost_gate/effect_rules.py), `_carries_trailer`.
2. R2 — [test T29 in the module's document](../../modules/const-change-cost/MODULE.md#t10); [the rule's code](../../modules/const-change-cost/plugin/scripts/change_cost_gate/effect_rules.py), `_carries_trailer`.
