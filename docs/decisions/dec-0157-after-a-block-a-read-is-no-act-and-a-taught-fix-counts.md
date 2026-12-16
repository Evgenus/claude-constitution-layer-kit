---
id: dec-0157-after-a-block-a-read-is-no-act-and-a-taught-fix-counts
type: task-record
title: After a block the effect reports count a read as no act and a taught fix as a fix
status: inactive
stakes: process
decider: Eugene Chernyshov
---

# After a block the effect reports count a read as no act and a taught fix as a fix

## Context

The effect report of a module counts whether a block of its gate was answered by the fix or gone around. R2 of [dec-0113-module-effect-is-rules-applied-not-bypassed](dec-0113-module-effect-is-rules-applied-not-bypassed.md#r2) names this way B3. It lists "a rename out of the territory, another file" among the workarounds. Its next sentence makes one exception: a red followed by the taught fix counts as applied.

The helper `after_red` of the shared package took a write of the blocked file alone for the fix. Every shell command that named the file was a workaround. So two lawful acts were counted wrong in six modules:

- **F1.** A command that only read the blocked file before the right write.
- **F2.** A fix that the block's own text teaches and that is no write of that file, such as a move. Four modules teach one.

On 2026-12-16 the report was run over this repository's own sessions. It called 459 of 1,828 blocks gone around. 99 of them were wrong by a read, and 3 by a taught fix.

## Options

- **A. The narrow mend.** The module [`const-catalogs`](../requirements.md#const-catalogs) alone reads its own taught fixes.
  - **Pros:** one module changes, and no project must install anything.
  - **Cons:** it mends none of the blocks that were met here. Three modules keep their fault, and all six count a read.
- **B. The wide mend.** The shared helper knows a read, and a module can say what its block teaches. Four modules do.
  - **Pros:** both causes end in all six modules. It mends all 102.
  - **Cons:** the most code. `shared/GATE.md` changes with the shared code, so all twelve modules require the new release. Until a project installs it, the gates of an updated module stop and check nothing.
- **C. The read alone,** in the shared package.
  - **Pros:** it mends 99 of the 102 for a third of the code. No module changes.
  - **Cons:** the taught fixes stay counted as workarounds. The install notes go on naming the old release, so no project gets the mend unless it looks for it.
- **D. A and C together.**
  - **Pros:** it mends the same 99, and [`const-catalogs`](../requirements.md#const-catalogs) reads its own taught fixes. One module changes.
  - **Cons:** the taught fixes of three modules stay counted as workarounds. The half from C reaches no project that follows the install notes.

## Recommendation

The session recommended C, since it mends nearly all that was met and asks nothing of a project.

## Choice

The decider picked B in chat on 2026-12-16, with the words "B, the wide fix".

## Ruling

<a id="r1"></a>**R1.** After a block, a shell command that only reads is no act. It decides neither whether the block was answered nor whether the skill was loaded in time.

<a id="r2"></a>**R2.** A closed list in the shared code says what only reads. What the list does not know is taken for a change.

<a id="r3"></a>**R3.** An act that the block's own text teaches as the fix counts as applied, also where it is no write of the blocked file. The module says which act that is, from the words of its own message.

<a id="r4"></a>**R4.** A taught fix counts only before the next human turn, and never where the act failed. A move or a deletion counts only where it was done and the same command does not change the old file too. A move must also leave the file Markdown.

<a id="r5"></a>**R5.** Four modules say what their blocks teach: [`const-catalogs`](../requirements.md#const-catalogs), [`const-decision-records`](../requirements.md#const-decision-records), [`const-meta-types`](../requirements.md#const-meta-types) and [`const-referencing`](../requirements.md#const-referencing). A change of a dial is no taught fix, and a loosened dial stays a way of its own, B2. Where a text teaches a dial change, the write after it answers the block.

<a id="r6"></a>**R6.** The change raises `__version__` of the shared package to `2.7.0`, and the release every module requires with it. Each module takes its next version. Rules 7 and 11 of [plc-0009-shared-code](../policies/plc-0009-shared-code.md#r11) ask for both.

<a id="r7"></a>**R7.** A project installs the release of the shared package first and updates the plugins after it. A module works with each later release of the same major, so in this order no gate stops.

<a id="r8"></a>**R8.** R5 narrows R2 of [dec-0113-module-effect-is-rules-applied-not-bypassed](dec-0113-module-effect-is-rules-applied-not-bypassed.md#r2) for a text that teaches a change of a dial. The rest of that ruling stands.

## Applied

The commits of this record's branch apply every item, so the record is born `inactive`.

## Carry list

1. R1 — [the interface a module fills](../../shared/GATE.md#g2), item 11; [the helpers of the ways](../../shared/constitution_layer_kit/ways.py), `_is_act`.
2. R2 — [the shared limits](../../shared/GATE.md#g4), limit 18; [the helpers of the ways](../../shared/constitution_layer_kit/ways.py), `READERS`, `WRITING` and `_only_reads`.
3. R3 — [the interface a module fills](../../shared/GATE.md#g2), item 11; [the helpers of the ways](../../shared/constitution_layer_kit/ways.py), `after_red`.
4. R4 — [the interface a module fills](../../shared/GATE.md#g2), item 11, for the human turn; [the helpers of the ways](../../shared/constitution_layer_kit/ways.py), `after_red`, `Red`, `moves` and `_file_commands`, for the rest.
5. R5 — row W3 of the section "Effect" in [const-catalogs](../../modules/const-catalogs/MODULE.md#t13), [const-decision-records](../../modules/const-decision-records/MODULE.md#t13), [const-meta-types](../../modules/const-meta-types/MODULE.md#t13) and [const-referencing](../../modules/const-referencing/MODULE.md#t13). For the dial, row W3 of [const-meta-types](../../modules/const-meta-types/MODULE.md#t13), and [the helpers of the ways](../../shared/constitution_layer_kit/ways.py), the docstring of `after_red`. Also [requirement A14.2](../requirements.md#a14-2), and [the template's §13](../../module-template/slot-guidance.md#s5), paragraph "Ways".
6. R6 — history only: the raise and the new versions of this change.
7. R7 — [the install guide](../../INSTALL.md#s4), part "Update".
8. R8 — history only: it names the part of a ruling of dec-0113 that R5 narrows.
