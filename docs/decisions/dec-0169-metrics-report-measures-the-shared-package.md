---
id: dec-0169-metrics-report-measures-the-shared-package
type: task-record
title: The metrics report measures the code of the shared package in a row of its own and in the complexity list
status: inactive
stakes: process
decider: Eugene Chernyshov
---

# The metrics report measures the code of the shared package in a row of its own and in the complexity list

## Context

On 2026-12-25 the decider asked how `scripts/metrics.py` covers the feedback tools and the diagnosis of a module. The first answer was a table of features in the mode `--loc`, which [dec-0166-feature-table-in-the-line-counts](dec-0166-feature-table-in-the-line-counts.md) records. That mode is run by hand, and it counts lines alone.

A gap stayed. The two modes that CI runs walked the module folders alone. They are the default mode and `--complexity`. So the code of the shared package had no function count and no complexity in any report. That package is `shared/constitution_layer_kit/`. The feedback tools stand there whole, and so does the runner of the diagnosis.

R1 of [dec-0087-module-metrics-report](dec-0087-module-metrics-report.md#r1) rules what the report measures: every module folder. This record widens that item. For the tables it only adds a row. For the mode `--complexity` it replaces one clause of the item, which R7 names. It reverses no other item of that record. Each module is measured as before, and the CI step of R2 of that record does not change. A change to a recorded report changes the kit's harness. So this is a `process` change under [law 9 of CLAUDE.md](../../CLAUDE.md#law-9).

## Options

- **A. Leave it.** CI keeps the tables per module, and sizes come from the mode `--loc`, run by hand.
  - **Pros:** no change and no new record; the report stays a report of the modules.
  - **Cons:** the code of the shared package has no function count and no complexity anywhere.
- **B. CI also runs the mode `--loc`.** The job installs cloc and prints the tree and the features' table on every run.
  - **Pros:** the sizes of both features on every pull request; a small change of the workflow.
  - **Cons:** one more tool for CI to install; still no complexity for shared code. It also reverses R5 of [dec-0134-line-counts-in-the-metrics-report](dec-0134-line-counts-in-the-metrics-report.md#r5).
- **C. The code table and the complexity list also measure the shared package.** A row `shared` joins the code table, and its functions join the list.
  - **Pros:** it closes the one gap that no command fills; no new tool.
  - **Cons:** it widens what the report measures, so a new record; the complexity list may fill with shared functions.

## Recommendation

C, recommended by the session. Sizes can be had by hand at any time, and the complexity of the shared code could not be had at all.

## Choice

The decider chose C in chat on 2026-12-25.

## Ruling

<a id="r1"></a>**R1.** The default mode measures the kit's shared package beside the modules. It stands as one row, `shared`, in the code table alone, after the modules. It has no module document and no plugin, so no skill and no hook of its own. So it has no key of the other two tables, and stands in neither. The JSON holds it under the key `shared`, with the keys of the code table alone.

<a id="r2"></a>**R2.** The code of that row is the `.py` and `.sh` files git tracks under `shared/constitution_layer_kit/`, save its subpackage `testing`. Its tests are that subpackage and `shared/tests/`. The subpackage holds what only tests use. That is the fixtures that the modules' tests share, and the helpers of the diagnosis's tests and play. So it is counted as tests, and none of its functions is counted.

<a id="r3"></a>**R3.** The other keys of the row are these. Its functions and their complexity are those of the code's Python, counted as a module's. Its `hook_events` is 0, since the package has no hooks file. The package's imports of itself are its own, a relative import among them, so its `shared_imports` is 0. Its `churn_90d` counts the commits that touch `shared/`.

<a id="r4"></a>**R4.** The totals row takes in the row `shared` too, in each table and in the JSON key `totals`. It sums every key, save `cc_max`, which stays the largest of all rows. To the keys of the other two tables that row adds 0.

<a id="r5"></a>**R5.** The mode `--complexity` ranks the functions of the modules' own code and of the shared package's code in one list. In the JSON, a function of the package has `shared` for its module. The table names no module, so there such a function is told by its path.

<a id="r6"></a>**R6.** No other code has a row. The kit's own scripts, under `scripts/`, stand in none of the three tables and not in the complexity list. Of the script's modes, only `--loc` counts them.

<a id="r7"></a>**R7.** This record replaces one clause of R1 of [dec-0087-module-metrics-report](dec-0087-module-metrics-report.md#r1). That clause made `--complexity` list the most complex functions of the modules' own code. The list now holds the package's functions too, and no mode lists the modules' functions alone.

## Applied

The commit before the one that creates this record built the row and the wider list. The commit that creates this record states R1 and R5 on the page of the gate list and CI. It states them also in the comments of two recipes of the `justfile`. The record is born `inactive`.

The decider asked in chat on 2026-12-25, before the yes, for the CI workflow to say the same. A later commit of the branch changes its two comments on the report and the name of the report's step. The steps themselves do not change.

At the commit before this record the row reads 7,114 code lines and 8,374 test lines. It reads 751 functions, the largest complexity 22, and 19 functions above 10. Three of the 20 most complex functions are the package's, so three functions of the modules left that list. No module's number changed.

The subpackage `testing`, which R2 counts as tests, holds 300 functions that day. Of them 17 are above 10, and the largest complexity is 31. The row leaves them out, as it leaves out the tests of a module.

The script has no self-test, as R3 of [dec-0087-module-metrics-report](dec-0087-module-metrics-report.md#r3) rules. So no check holds any number of the new row. A verifier recounted the row with a script of its own and got the same numbers. It then changed the script three ways on a copy. The lint, the types and the run stayed green each time.

## Carry list

1. R1, R5 — [`scripts/metrics.py`](../../scripts/metrics.py), its docstring. Also [kit-gate-list-and-ci](../guide/gate-list-and-ci.md), the paragraph on what CI runs. Also [the `justfile`](../../justfile), the comments of the recipes `metrics` and `complexity`. Also [the workflow](../../.github/workflows/gates.yml), its header and the comment over the report's steps.
2. R2, R3, R4, R6 — [`scripts/metrics.py`](../../scripts/metrics.py), its docstring, the paragraph of the row `shared`.
3. R7 — history only: the reversal of one clause of R1 of the record of the module metrics report. R5 states what holds now.
