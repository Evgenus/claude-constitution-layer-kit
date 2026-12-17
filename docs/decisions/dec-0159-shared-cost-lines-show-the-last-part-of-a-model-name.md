---
id: dec-0159-shared-cost-lines-show-the-last-part-of-a-model-name
type: task-record
title: The shared cost lines show only the last part of a model name
status: inactive
stakes: process
decider: Eugene Chernyshov
---

# The shared cost lines show only the last part of a model name

## Context

Module [`const-change-cost`](../requirements.md#const-change-cost) counts what each commit cost, for each model by name. It shares the figures in three places: the trailers of a merge commit, a block in the pull request's description, and git notes. R17 of [dec-0117-change-cost-module-rulings](dec-0117-change-cost-module-rulings.md#r17) asks that each place name the models.

A review of the kit in December 2026 found that these three places showed each name whole, and that a name can be a path. Claude Code can be pointed at a model server on the person's own machine. One such server, llama.cpp v1.2.0, names a model by the path of its file unless told otherwise ([its README](https://github.com/ggml-org/llama.cpp/blob/v1.2.0/tools/server/README.md)). So a person who shares the costs can publish their login and the names of their folders.

The module was run on a made-up transcript with such a path. Its counter, ccusage 20.0.48, kept the path, and the three places showed it whole. No live session was run on such a server, and no project is known to have met this.

The decider had picked, in chat on 2026-12-17, to mend every open finding of that review. So leaving the names as they were was no option.

## Options

A name such as `models/client/m` is a path. A name such as `openrouter/anthropic/claude-x` is not: it starts with the provider. Nothing at the start of the two tells them apart.

- **A. The last part of every name.**
  - **Pros:** it is one short rule, and it cuts a relative path too.
  - **Cons:** an ordinary name with a `/` loses its provider in these three places.
- **B. The last part of a name that starts as a path does,** with `/`, `~` or a drive letter, for example.
  - **Pros:** a provider stays in the name.
  - **Cons:** a relative path stays whole, with the names of its folders.
- **C. B, and also each name that ends as a model file does,** such as `.gguf`.
  - **Pros:** it cuts a relative path to such a file, and a provider stays.
  - **Cons:** the kit must keep a list of endings. A relative path to a folder stays whole.
- **D. The words "a local model" for a name that starts as a path does.**
  - **Pros:** the name of the file is not shown either.
  - **Cons:** the reader does not learn which model it was. A relative path stays whole.
- **E. Words in the skill:** read the lines before you share them.
  - **Pros:** it covers any odd name.
  - **Cons:** the report can write the block into the pull request before anybody has read it.

## Recommendation

The session recommended A. It is the only option that cuts every path, and what is published cannot be taken back.

## Choice

The decider picked A in chat on 2026-12-17, with the words "Its last part".

## Ruling

<a id="r1"></a>**R1.** The trailers, the block and the notes show only the last part of each model's name. That holds for a model with a price and for one without.

<a id="r2"></a>**R2.** One rule gives the last part of every name. Each `/` and `\` at the end of the name is left out first. Then what follows the last `/` or `\` is shown. A name with nothing left is shown as it is.

<a id="r3"></a>**R3.** Two models with one last part keep an entry each.

<a id="r4"></a>**R4.** The plain report and the file of counts keep the whole name.

<a id="r5"></a>**R5.** The last part is shared as it stands, whatever it says. A note written before this change keeps the whole name in the history of the notes, even after it is written again.

<a id="r6"></a>**R6.** R1 narrows R17 of [dec-0117-change-cost-module-rulings](dec-0117-change-cost-module-rulings.md#r17) for the names of models. The rest of that ruling stands.

## Applied

The commits of this record's branch apply every item, so the record is born `inactive`.

## Carry list

1. R1 — [the module's readings](../../modules/const-change-cost/MODULE.md#t3), the row on sharing; [the install note](../../modules/const-change-cost/plugin/INSTALL.md), the step with the report's commands; [the report](../../modules/const-change-cost/plugin/scripts/change_cost_gate/report.py), `shared`.
2. R2 — [the module's messages](../../modules/const-change-cost/MODULE.md#t6), the paragraph "Error messages"; [the module's texts](../../modules/const-change-cost/plugin/scripts/change_cost_gate/messages.py), `last_part`.
3. R3 — [the module's messages](../../modules/const-change-cost/MODULE.md#t6), the paragraph "Error messages"; [the report](../../modules/const-change-cost/plugin/scripts/change_cost_gate/report.py), `shared`.
4. R4 — [the module's messages](../../modules/const-change-cost/MODULE.md#t6), the paragraph "Error messages".
5. R5 — [the module's limits](../../modules/const-change-cost/MODULE.md#t9), limit 28.
6. R6 — history only: it names the part of a ruling of dec-0117 that R1 narrows.
