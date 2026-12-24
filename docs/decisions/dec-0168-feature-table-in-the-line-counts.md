---
id: dec-0168-feature-table-in-the-line-counts
type: task-record
title: The line counts split the shared package into finer parts and sum each feature in a second table
status: inactive
stakes: process
decider: Eugene Chernyshov
---

# The line counts split the shared package into finer parts and sum each feature in a second table

## Context

On 2026-12-25 the decider asked how `scripts/metrics.py` covers two things the kit gained that month. One is the feedback tools. The other is the diagnosis of a module, which the decider calls the doctor. A session measured it. The two modes that CI runs walk the module folders alone. So they give the feedback tools no number, and the diagnosis only inside the one module that ships it. The mode `--loc` counts every file the kit maintains, but it gave neither a line of its own.

The session also audited where `--loc` puts each file. Every file matched a pattern, and none fell in the group `other`. One label was wrong. The seven test files of `shared/tests/` fell in the part `docs` of the group `shared`, since only the pattern `shared/*` matched them.

The decider then asked for the report to give all content correctly by categories. A tree by place cannot show the diagnosis as one number. Its files stand in four of the five groups. They are the module's plugin, its tests and eval case, the shared package, and one script of the kit.

R3 of [dec-0134-line-counts-in-the-metrics-report](dec-0134-line-counts-in-the-metrics-report.md#r3) rules the groups. R1 of [dec-0134-line-counts-in-the-metrics-report](dec-0134-line-counts-in-the-metrics-report.md#r1) rules what the mode prints. A change to a recorded report changes the kit's harness. So this is a `process` change under [law 9 of CLAUDE.md](../../CLAUDE.md#law-9). It reverses no item of that record. The five groups stay, the tree stays, and the rule that the first matching pattern places a file stays.

## Options

- **A. Finer parts in the group `shared` only.** The part `runtime` splits into `gates`, `feedback` and `diagnose`.
  - **Pros:** a small change; the tree grows by two lines; every pattern is a folder.
  - **Cons:** the diagnosis shows only its shared part; its files in the module and in the kit's scripts stay hidden.
- **B. Option A, and a second table by feature.** After the tree, one short table sums each named feature over all groups.
  - **Pros:** one total per feature, which a tree by place cannot give; the agreed tree stays; about ten more lines of output.
  - **Cons:** a feature is found by patterns over file names; a file named another way is missed with no sign; one more table to keep.
- **C. Option A, and a fourth level in the module folders.** Each module's part splits by kind of content, the diagnosis files a kind of their own.
  - **Pros:** every kind of content is a line of the tree; no second table.
  - **Cons:** the tree grows about three times; the diagnosis is still spread over four groups with no total.

## Recommendation

B, recommended by the session. The decider's first question asked how large the two features are, and only a cut across the groups answers that.

## Choice

The decider chose B in chat on 2026-12-25.

## Ruling

<a id="r1"></a>**R1.** In the mode `--loc`, the group `shared` has six parts. `feedback` and `diagnose` are the two folders of those names in the package. `gates` is the rest of the package, save its test helpers. `testing` is those helpers. `tests` is the package's own tests, `shared/tests/`. `docs` is the package's pages and its build file. The part `runtime` is gone.

<a id="r2"></a>**R2.** After the tree, its totals line and the groups' titles, the mode prints the features' table. Each feature has one line with its files and its blank, comment and code lines. Under it stands the same per group. The table is left out when no feature holds a file. The JSON holds the same numbers under the key `features`.

<a id="r3"></a>**R3.** A feature is the content of one purpose that stands in more than one part of the tree. The table `FEATURES` of the script names each feature and its patterns. It names two: `feedback` and `diagnosis`. A file is in the first feature that one of its patterns matches. A file that none matches is in no feature, as most are.

<a id="r4"></a>**R4.** The table is a second cut of the files the tree counts. It adds nothing to the totals.

<a id="r5"></a>**R5.** A feature's files are found by their paths alone. A file of a feature under a name no pattern has is in no feature, and nothing says so. So a change that gives a feature such a file adds the pattern to `FEATURES`. Review holds that, and no check does.

<a id="r6"></a>**R6.** No decision record is in a feature. A record rules on a feature and is no part of it. Later records on one feature would also have to be listed one by one.

## Applied

The commits before the one that creates this record built the parts and the table. The first moved the tests of `shared/tests/` to a part of their own. The second split the part `runtime` and added the table. The commit that creates this record adds the duty of R5 to the comment of `FEATURES`. The record is born `inactive`.

The session gave two numbers in chat before the choice. They were 5,015 code lines of feedback and 11,347 of diagnosis. It found both by matching file names. Each held one decision record, which R6 leaves out. The diagnosis number also missed thirteen files whose names do not say diagnosis. Ten are in module [`const-task-close`](../requirements.md#const-task-close): the made-up runs that the diagnosis tests play. Three are test helpers of the shared package. A verifier found two of those three before the yes. The patterns name all thirteen now. With them the table counts 20 files and 4,908 code lines of feedback. It counts 65 files and 14,612 code lines of diagnosis.

The session checked the patterns against the eleven diagnosis branches pushed to the remote that day. Seven files there fall in no feature. Each has a name that one branch alone uses. They are the first use of R5.

The script has no self-test, as R7 of [dec-0134-line-counts-in-the-metrics-report](dec-0134-line-counts-in-the-metrics-report.md#r7) rules. So no check holds a pattern or a sum of the table. The verifier changed one pattern, doubled one sum and widened one part, each on a copy. The lint, the types and the run stayed green each time.

## Carry list

1. R1 — [`scripts/metrics.py`](../../scripts/metrics.py), the tables `GROUPS` and `PARTS`.
2. R2, R3, R4, R6 — [`scripts/metrics.py`](../../scripts/metrics.py), its docstring of `--loc`, and the table `FEATURES` with its comment.
3. R5 — [`scripts/metrics.py`](../../scripts/metrics.py), its docstring of `--loc`, and the comment of the table `FEATURES`.
