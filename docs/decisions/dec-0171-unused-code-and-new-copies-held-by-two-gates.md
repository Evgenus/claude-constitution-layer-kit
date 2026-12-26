---
id: dec-0171-unused-code-and-new-copies-held-by-two-gates
type: task-record
title: Two gates hold unused code and new copies in the Python of the kit, and a reader judges the rest
status: inactive
stakes: process
decider: Eugene Chernyshov
---

# Two gates hold unused code and new copies in the Python of the kit, and a reader judges the rest

## Context

On 2026-12-26 the decider asked for two instruments in the kit's own tooling. One is a gate that stops new unused code and new copies of code. The other is a reader that judges what a gate cannot. Nothing in the kit held either until then.

An analysis of that day read the 344 Python files git tracks, about 141,000 lines. It found six names that nothing uses, and 480 blocks that stand twice. The session measured it again at the same commit, `ede7e83c`, and got the same numbers.

The session also measured the pull requests that were open that day for the diagnoses of eleven modules. Each of the eleven adds copies of ten lines or more. Nine of them add names that nothing uses, 16 in all. Twelve of those names were confirmed by a search, and four rest on Vulture alone.

Two tools were at hand. Vulture 2.16 finds unused names by their spelling. jscpd 5.4.4 finds blocks that stand twice. Both come from the Python package index, so the CI job needs nothing else.

The decider made six picks in chat on 2026-12-26, one per message. The session put them in another order than this record does.

## 1. Which instruments the kit gets

[CLAUDE.md](../../CLAUDE.md) bars machinery for failures no consumer has hit. The case against stands: no consumer met this failure, and no defect of the kit was traced to it. Unused code is rare, one new name in the last 40 merges. The kit's checks and their helpers were already about 41,600 lines.

- **A. Both gates and the reader.** A new copy turns CI red unless the change declares it.
  - **Pros:** the friction is measured, in the kit's own work of that week; review had let the copies through.
  - **Cons:** two more checks to maintain; some reds ask for a declaration.
- **B. The gate for unused code and the reader.** The reader reports copies, and nothing blocks them.
  - **Pros:** very few false reds.
  - **Cons:** a copy lands when the report is missed, and it costs an eval run to remove later.
- **C. Nothing now.**
  - **Pros:** the strictest reading of the rule.
  - **Cons:** nothing stops the same copies in the next work done in parallel.

The session recommended A. The rule guards against machinery for imagined failures, and this one is measured. Earlier kit checks, such as that of [dec-0083-handle-forms-held-by-a-kit-check](dec-0083-handle-forms-held-by-a-kit-check.md), rest on slips in the kit itself too. The decider chose A.

<a id="r1"></a>**R1.** The kit's Python in `modules/`, `scripts/` and `shared/` is held by two entries of the gate group, `dead-code` and `duplication`, in the job `kit`. They are kit tooling, never shipped in a module.

<a id="r2"></a>**R2.** `scripts/check-dead-code.py` is red for a function, a method, a property, a class or a name of a file's top level that nothing uses. It is red too for code that no run reaches. It runs Vulture on each module alone with the shared package. A run over the whole tree would hide a dead name that another module spells alike. One more run over all the code judges `scripts/` and `shared/`. Vulture passes over a constant with one leading underscore, so the check looks for those itself. It looks where an assignment gives a value to that name alone. A use in a test counts. Parameters, attributes, local variables, imports, variables of a class's body and names that tests alone use are left to the reader. A `yield` that ends its block after a `raise` or a `return` is no finding, since it makes its function a generator.

<a id="r3"></a>**R3.** Both checks run their tool at the version that the CI workflow pins. A tool that is missing, stands at another version or crashes is BROKEN, never green. So are output that cannot be read and an empty tree.

## 2. What makes a copy new

jscpd can keep a baseline of its own. It knows a copy by its content, so one edited line of an old copy makes a new one. So the check reads the change instead. The open question was the number of lines, and whether test code counts. The rule was replayed over the last 40 merges, 34 of which touch Python.

- **A. Ten added lines, test code left out.**
  - **Pros:** two merges red, each with a real copy.
  - **Cons:** copies between tests are left to the reader.
- **B. Ten added lines, test code included.**
  - **Pros:** it covers all the code.
  - **Cons:** seven merges red; test cases often repeat on purpose.
- **C. Fifteen added lines, test code left out.**
  - **Pros:** one merge red.
  - **Cons:** it misses every copy of 10 to 14 lines.

The session recommended A, which catches whole small helpers at a low rate of reds. The decider chose A.

<a id="r4"></a>**R4.** `scripts/check-duplication.py` is red for a copy when the change adds ten of its lines or more on one side. Import lines are not counted. The change is a work branch since its merge base with `main`, and on `main` the last landed change, both with the working tree. Older copies are not judged. A block that has a copy and moves to another place is red. So is an old copy in which the change edits ten lines or more. A block under 25 tokens is too small to count.

<a id="r5"></a>**R5.** A copy with a side in test code is left to the reader: `tests/`, the shared `testing/` and `layered-fixture/`. A copy between two entry files at the top of a module's `plugin/scripts/` is left to the reader too, wherever it stands in them. Those files open with one block on purpose, since it runs before the shared package can be imported. A file that is left out never hides a copy between two that are judged.

## 3. How a copy that is meant to stay passes

- **A. A tracked list,** with the two files and the reason.
  - **Pros:** every exception stands in one place.
  - **Cons:** an entry lets every later copy between its files pass; the list grows and goes stale.
- **B. A trailer on a commit of the change.**
  - **Pros:** it covers one change, as the gate does; it works like `No-Doc-Impact`.
  - **Cons:** old exceptions are found only in git's history; one more trailer to learn.

The session recommended B, since this gate judges a change and not the tree. The decider chose B.

<a id="r6"></a>**R6.** A copy that is meant to stay is declared in the last paragraph of a commit message of the change, as `Copy-Kept: <file> <file> — <reason>`. The trailer covers the new copies between those two files in that change, and no later one. A trailer that is not of that form, or matches no new copy, is a note and no finding.

<a id="r7"></a>**R7.** An unused name that must stay has an entry in `scripts/dead-code-allowed.toml`, with its file, its name and the reason. An entry that matches nothing is red. That gate judges the whole tree, so a list fits it.

<a id="r8"></a>**R8.** Neither exception is a comment in the code. A comment that would hide code from what either check judges is red.

## 4. The unused names that stood

Two of the six names stood in `scripts/`, and this change deletes them. The other four stood in two modules and in the shared package.

- **A. An entry for each in the list of R7,** until a change of its own.
  - **Pros:** the gate can start at once; no eval receipt goes stale.
  - **Cons:** the list starts with four entries, and nothing makes anyone remove them.
- **B. A clean-up first,** in a change of its own.
  - **Pros:** the list starts empty.
  - **Cons:** the gate waits; the modules need new eval runs.

The session recommended A. The decider chose B. A trial then showed that every name can go or be put to use, so no public name of the shared package is removed.

<a id="r9"></a>**R9.** The names in the modules and in the shared package are cleaned up by a change of its own, which lands before this one. The list of R7 starts with one entry, for a seventh name. `Tree` came with the shared parts of section 6, and release 2.15.0 holds it. A released name stays, as rule 11 of [plc-0009-shared-code](../policies/plc-0009-shared-code.md#r11) says. Any edit of the shared package makes all twelve eval receipts stale. So the entry stands until the package next changes. That change uses the name in the package's file `guard.py`, and the entry goes.

## 5. Who judges what the gates leave out

- **A. A new agent, read-only.**
  - **Pros:** its advice stays apart from the verifier's mark; it can read the whole tree.
  - **Cons:** one more agent to maintain, and one more run on a branch.
- **B. A part of the `verifier`, in its run on the whole branch.**
  - **Pros:** no new file and no extra run.
  - **Cons:** its findings lead to a mark, so advice could hold up a correct branch.

The session recommended A. The verifier asks whether a change is right. This reader asks whether code should be shared or removed, and the answer is often to leave it. The decider chose A.

<a id="r10"></a>**R10.** The agent `code-health-reader` judges what the gates leave out. It runs once on the whole branch before the merge of a change that touches Python, beside the `verifier`, and over the whole tree when asked. It is read-only. Its findings are advice, they block nothing, and it is never called a check. The `verifier` stays as it is.

<a id="r11"></a>**R11.** Both checks have a mode `--report` for that reader. For unused code it prints what the gate does not judge. For copies it prints every copy, those the gate judges among them. It does so for the files the change touches or, with `--all`, for every file. With `--all` it leaves out the exact copies under 50 tokens. It is never a verdict.

## 6. The order of the changes

The branch `work/diagnosis-shared-parts` was open that day. It moves what the diagnoses share into the shared package, and it makes every eval receipt again.

- **A. The shared parts, the clean-up, the gates, then the eleven diagnoses.**
  - **Pros:** the gates stand before the diagnoses land; the least work is done twice.
  - **Cons:** the gates wait; the diagnoses stay red until their copies are gone.
- **B. The clean-up, the gates, the shared parts, then the eleven.**
  - **Pros:** the gates stand soonest.
  - **Cons:** the branch of the shared parts makes receipts again.
- **C. The shared parts, the eleven, the clean-up, then the gates.**
  - **Pros:** no open work is disturbed.
  - **Cons:** the 16 unused names and the copies land first.

The session recommended A. The decider chose A, and asked that each change merges `main` first.

<a id="r12"></a>**R12.** The changes land in the order of option A, and each merges `main` and waits for a green CI before its own merge.

## Applied

The commit before the one that creates this record built the two checks, on `scripts/kit_code_health.py`, which both share. The commit that creates this record states the rulings in the documents that the list below names. The record is born `inactive`.

A verifier who did not build the checks found twelve faults in them on 2026-12-26. Most were ways past a gate with no word. The new agent found two more on its first run. A later commit mends them, and the self-tests gain cases for them. One fault was the least size of a block. The analysis had tried 50 tokens, and a common function of ten lines holds fewer. At 25 tokens the last 40 merges give the same two reds as in section 2.

The mended checks were replayed the same day. Of the last 140 merges, 94 touch Python, and the gate for copies would be red on 14 of them. Of the last 40, it would be red on two, `2c3eb5bb` and `2056b92a`. It names three pairs there, two blocks of ten lines and one of 41. Each is a real copy. The gate for unused code would be red for one new name in those 40, `found_by_helpers`, and it is a true finding.

On the branch of the shared parts, the gate for copies finds nothing. The gate for unused code finds one name there, `Tree`.

## Carry list

1. R1, R3, R4, R5, R6, R7, R8 — [kit-gate-list-and-ci](../guide/gate-list-and-ci.md#g5), the section on the kit's Python. Also [`scripts/check-dead-code.py`](../../scripts/check-dead-code.py), [`scripts/check-duplication.py`](../../scripts/check-duplication.py) and [`scripts/kit_code_health.py`](../../scripts/kit_code_health.py), their docstrings. Also [`scripts/gate-list.sh`](../../scripts/gate-list.sh), the gate group.
2. R2 — [`scripts/check-dead-code.py`](../../scripts/check-dead-code.py), its docstring. Also [kit-gate-list-and-ci](../guide/gate-list-and-ci.md#g5), the section on the kit's Python.
3. R9 — [`scripts/dead-code-allowed.toml`](../../scripts/dead-code-allowed.toml), the entry for `Tree` and its reason. The clean-up itself is history.
4. R12 — history only: the order in which the changes of those days land.
5. R10 — [kit-gate-list-and-ci](../guide/gate-list-and-ci.md#g5), the section on the kit's Python. Also [kit-developing-a-module](../guide/developing-a-module.md#s6), step 6, for a module's own change.
6. R11 — [`scripts/check-dead-code.py`](../../scripts/check-dead-code.py) and [`scripts/check-duplication.py`](../../scripts/check-duplication.py), the modes in their docstrings. Also [kit-gate-list-and-ci](../guide/gate-list-and-ci.md#g5), the section on the kit's Python.
