---
id: dec-0172-a-price-for-each-model-that-ccusage-does-not-know
type: task-record
title: A model that ccusage does not know gets the official price, or a named estimate from its family
status: inactive
stakes: process
decider: Eugene Chernyshov
---

# A model that ccusage does not know gets the official price, or a named estimate from its family

## Context

Module [`const-change-cost`](../requirements.md#const-change-cost) has ccusage price each commit, at a pinned version and with `--offline`. So it knows the prices that were built into that version, and no later ones. R9 of [dec-0117-change-cost-module-rulings](dec-0117-change-cost-module-rulings.md#r9) rules on a newer model. Its cost is left out, and the report says "at least".

On 2026-12-26 the decider saw "at least $0.00" for all 49 commits of one pull request, made with Claude Opus 5.6. In the kit's own clone, 412 of 1,314 counts named a model with no price. The models were Claude Fable 5.2, Opus 5.6 and Sonnet 5.6.

The decider then set the order in which a price is found, in chat on 2026-12-26:

1. If the price is not known, update the tool.
2. If the tool does not know the new model yet, find the price in the official documents.
3. Otherwise, use the price of the newest known model of the same family.

Trials of the same day gave these facts:

- **The pinned ccusage, 20.0.48,** knows none of the three models offline. Without `--offline` it downloads a public price table, and that table had all three at the official price.
- **The newest ccusage, 20.1.4,** knows Fable 5.2 offline and neither 5.6 model. On a made-up reply of a million tokens of each kind, it priced Sonnet 4.5 at $41.10. [The official page](https://platform.claude.com/docs/en/about-claude/pricing) gives $24.30.
- **A family's price can move between versions.** From Opus 5.5 to 5.6, and from Sonnet 5.5 to 5.6, it is the same. Fable 5.1 costs 25% more than Fable 5.2. Haiku 4.5 costs 2 to 10 times as much as Haiku 5.5.
- **A reply in fast mode was passed over.** ccusage marks its model under the name with `-fast`. The module dropped that name, so the cost was short and the line said "unpriced: none".

## 1. Who looks up a missing price

- **A. The module looks it up by itself.** It counts offline first. Only where a model has no price does it ask the downloaded table, then the shipped prices, then the family.
  - **Pros:** a new model usually needs no work from anyone. The network is needed only when a price is missing.
  - **Cons:** it trusts a table that another public project keeps. A count made with no network can show an estimate where another clone shows the price. The count is no longer offline.
- **B. Only the kit's releases bring new prices.** Until a release, the module shows the family's price.
  - **Pros:** a person checks every shipped price. One version gives one price in every clone.
  - **Cons:** each new model needs a release, and every project must install it.
- **C. The session looks it up.** The module names the missing price. The session reads the official page and saves the price in the project's settings.
  - **Pros:** the price comes from the official page. No release is needed.
  - **Cons:** every project repeats the work. A session can copy a price wrongly. The module needs its first setting.

The session recommended A, since the gap then closes by itself in most cases. The decider picked C in chat on 2026-12-26. The session keeps one objection: a wrongly copied price is not caught by any check, unless it is far too large.

<a id="r1"></a>**R1.** A model gets its price from the first of these that has one:

1. the table of the pinned ccusage;
2. the project's own saved prices;
3. the list of official prices that the plugin ships;
4. the newest known model of the same family, in the project's prices and the shipped list together.

The second and the third hold for a model of the same name, or of the same family and version.

<a id="r2"></a>**R2.** The price of step 4 is an estimate. The report says "about" before the cost, and names the model and the model whose price it took. A model of a family that no list holds has no price. Its cost stays a lower bound, said as "at least".

<a id="r3"></a>**R3.** The count stays offline. A session finds a missing price on the official price page alone, and never from memory. It saves the price in the project's dials file before it shares a cost. Where the page cannot be read or lacks the model, the estimate stays, and the session says so.

<a id="r4"></a>**R4.** The start hook names each counted Claude model that has no official price in either list. The model's name must hold a version. It does so at each session's start until the price is known. Where the project's saved prices cannot be read, it says that instead.

<a id="r5"></a>**R5.** The plugin ships the newest model of each family with its official price. An older model stays in the list until the pinned ccusage knows it. When a new model appears, the kit first looks at a newer ccusage. The pin moves only by the rule of [row A15.6](../requirements.md#a15-6), and only where the new version also gives the official prices. Otherwise the kit adds the model's official price to the shipped list. Either one reaches a project with a release.

<a id="r6"></a>**R6.** The pin stays at 20.0.48 in this change. The version 20.1.4 solves too little, and it prices one model otherwise than the official page.

<a id="r7"></a>**R7.** A reply in fast mode gets the fast price where the price in use gives one. Its model is named by its plain name.

## 2. What happens to a count already made

With option C a price always comes after the first count of a new model. R5 of [dec-0116-tokens-per-commit-counted-by-ccusage](dec-0116-tokens-per-commit-counted-by-ccusage.md#r5) says a count is not made again. So those first commits would never get their price. A trial on a copy of the clone's logs, later on the same day, counted 424 such commits again. Each gave the same tokens. Their cost went from $487.61 to $2,703.75.

- **A. The module counts them again by itself,** when a price is known, the transcript still stands and the tokens come out the same.
  - **Pros:** old commits get their price with no extra step.
  - **Cons:** it changes the rule of one count for this case. A cost already written in a pull request or a merge commit does not change.
- **B. A person runs a command to count them again.**
  - **Pros:** a count changes only when someone asks.
  - **Cons:** it is easy to forget, and the transcripts are deleted after a time.
- **C. Old counts stay as they are.**
  - **Pros:** the rule stays as it was.
  - **Cons:** the first commits of every new model keep an estimate for good.

The session recommended A, since a late price is the normal case here. The decider picked A in chat on 2026-12-26.

<a id="r8"></a>**R8.** A pass counts a commit again where a model of its count now has a better price. That is an estimate or the official price where it had none, or the official price where it had an estimate. A count with such a model is also tried once more when the pinned ccusage has changed. The new count stands in place of the old one. No other count is made again.

<a id="r9"></a>**R9.** The new count is kept only where its tokens equal the old ones and no model of it has a worse price than before. Where the tokens differ, the old figures stand and that commit is never tried again. Where the transcript is gone, the old count stays.

## 3. The form of the setting

- **A. `prices`, in dollars per million tokens,** with the date of the reading.
  - **Pros:** the numbers look like those of the page, so an error is easy to see.
  - **Cons:** the module must convert them for ccusage.
- **B. `pricing_overrides`, with ccusage's own names,** in dollars per single token.
  - **Pros:** the module hands it to ccusage as it stands. ccusage's own documents explain the names.
  - **Cons:** one wrong zero is hard to see. The setting breaks if ccusage renames its keys.

The session recommended A, since a person reviews the numbers beside the page. The decider picked B in chat on 2026-12-26.

<a id="r10"></a>**R10.** The setting is `const-change-cost.pricing_overrides` in the dials file. It holds one entry for each model, under the model's name. Each entry has the four keys `inputCostPerToken`, `outputCostPerToken`, `cacheCreationInputTokenCost` and `cacheReadInputTokenCost`, in dollars per single token. It may have a fifth, `fastMultiplier`.

<a id="r11"></a>**R11.** The setting is used only for a model that the pinned ccusage does not know. A project that pays another price than the list price still has no setting for it. R11 of [dec-0117-change-cost-module-rulings](dec-0117-change-cost-module-rulings.md#r11) keeps that one deferred.

<a id="r12"></a>**R12.** A setting that cannot be read stops no count. The pass counts without it, says what is wrong and how to mend it, and exits 1. A window that is lost with its transcript is lost for good, and an estimate can be repaired. A price above $0.001 for one token counts as a price that cannot be read, since it was most likely copied per million.

<a id="r13"></a>**R13.** This record narrows these earlier rulings, and the rest of each stands:

- R1 of [dec-0116-tokens-per-commit-counted-by-ccusage](dec-0116-tokens-per-commit-counted-by-ccusage.md#r1), the empty configuration file, by R1 here;
- R8 of [dec-0116-tokens-per-commit-counted-by-ccusage](dec-0116-tokens-per-commit-counted-by-ccusage.md#r8), the known count as the one condition of a new pin, by R5 here;
- R4 of [dec-0117-change-cost-module-rulings](dec-0117-change-cost-module-rulings.md#r4), one line for each counted commit, by R8 and R9 here;
- R5 of [dec-0116-tokens-per-commit-counted-by-ccusage](dec-0116-tokens-per-commit-counted-by-ccusage.md#r5), the count made once, by R8 and R9 here;
- R9 of [dec-0117-change-cost-module-rulings](dec-0117-change-cost-module-rulings.md#r9), the unpriced model as a lower bound, by R1 and R2 here;
- R11 of [dec-0117-change-cost-module-rulings](dec-0117-change-cost-module-rulings.md#r11), no dials and one price table, by R1 and R10 here.

## Applied

The commits of this record's branch apply every item, so the record is born `inactive`.

## Carry list

1. R1 — [the module's readings](../../modules/const-change-cost/MODULE.md#t3), the row on the counter; [the row A15.2 of the requirements matrix](../requirements.md#a15-2).
2. R2 — [the module's readings](../../modules/const-change-cost/MODULE.md#t3), the row on the count's reach; [its messages](../../modules/const-change-cost/MODULE.md#t6), "Error messages"; [requirement A15.2](../requirements.md#a15-2).
3. R3 — [the module's readings](../../modules/const-change-cost/MODULE.md#t3), the row on the counter; [the module's rules](../../modules/const-change-cost/MODULE.md#t5), J-e; [the skill `share-costs`](../../modules/const-change-cost/plugin/skills/share-costs/SKILL.md), step 7.
4. R4 — [the module's messages](../../modules/const-change-cost/MODULE.md#t6), J20 and J21.
5. R5 — [the module's readings](../../modules/const-change-cost/MODULE.md#t3), the row on the pin; [the row A15.6 of the requirements matrix](../requirements.md#a15-6).
6. R6 — history only: the state of ccusage's releases on 2026-12-26.
7. R7 — [the module's readings](../../modules/const-change-cost/MODULE.md#t3), the row on the counter.
8. R8, R9 — [the module's readings](../../modules/const-change-cost/MODULE.md#t3), the row on the count; [the row A15.4 of the requirements matrix](../requirements.md#a15-4).
9. R10, R11, R12 — [the module's dials](../../modules/const-change-cost/MODULE.md#t7).
10. R13 — history only: it names the parts of earlier rulings that this record narrows.
