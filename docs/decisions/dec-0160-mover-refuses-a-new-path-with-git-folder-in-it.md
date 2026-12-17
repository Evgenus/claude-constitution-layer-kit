---
id: dec-0160-mover-refuses-a-new-path-with-git-folder-in-it
type: task-record
title: The mover refuses a new path with .git in it, before anything moves
status: inactive
stakes: process
decider: Eugene Chernyshov
---

# The mover refuses a new path with .git in it, before anything moves

## Context

Module [`const-referencing`](../requirements.md#const-referencing) ships the mover, a script that moves a file with `git mv` and repairs the links to it. A review of the kit in December 2026 tried it with a new path inside the `.git` folder.

Git lists no file at a path with `.git` in it, at any depth. Given such a path, `git mv` prints an error and still exits 0. So the mover went on and could end `GREEN`. The next commit then deleted the file from the project. Seven such moves were tried on the old code, and all seven changed the tree. Two results were worse:

- **A document that no link leads to.** It was gone with every check green, the scan of a fresh clone included.
- **A refusal after the move.** Git could not move the file back, so it stayed in `.git`.

A person could mend both by hand. Nobody is known to have met this in a project.

The decider had picked, in chat on 2026-12-17, to mend every open finding of that review. So saying nothing about it was no option.

## Options

- **A. Refuse such a path** before anything moves.
  - **Pros:** two lines of code and a message stop the loss, and both worse results.
  - **Cons:** it is one more rule for a rare act, and `CLAUDE.md` bars "Machinery for failures no consumer has hit". Odd spellings such as `git~1/`, which git refuses too, still pass.
- **B. State it as a limit** in the module's document.
  - **Pros:** no code and no new message.
  - **Cons:** the loss stays, and so does the green. The document is not installed, so nobody is warned at the move.
- **C. Refuse each file that is not Markdown.**
  - **Pros:** the mover then does what its name says, and moves documents alone.
  - **Cons:** a document can still go into `.git`. Links to a moved picture or script lose their repair.
- **D. Say it in the skill.**
  - **Pros:** a session reads it before a move.
  - **Cons:** the loss stays, and the skill grows for a rare act.

## Recommendation

The session recommended A, since the loss can be silent. The other mends of the same change already asked for a new version and a new eval run, so A added little cost.

## Choice

The decider picked A in chat on 2026-12-17, with the words "Refuse it".

## Ruling

<a id="r1"></a>**R1.** The mover refuses a new path with `.git` in it, and changes nothing. It asks before anything moves. The refusal holds for a move and for `--moved`, the repair after a move made by hand.

<a id="r2"></a>**R2.** The path is judged with its links resolved, at any depth and in any case of letters. A folder such as `.github` stays free.

<a id="r3"></a>**R3.** An odd spelling that git refuses too, such as `git~1/`, still passes. The next commit then deletes the file from the project.

<a id="r4"></a>**R4.** R1 adds one refusal to those of R15 of [dec-0033-referencing-module-rulings](dec-0033-referencing-module-rulings.md#r15). The rest of that ruling stands.

<a id="r5"></a>**R5.** R4 of [dec-0156-allow-rules-in-five-install-notes](dec-0156-allow-rules-in-five-install-notes.md#r4) stands: no install note gives the mover an allow rule. Its words "git's own hooks" now mean a place that the mover can still reach. Above all that is a tracked folder that git's `core.hooksPath` names. It is also the hooks of a git folder with another name, as `git init --separate-git-dir` can make one in the project. On 2026-12-17 a run moved a script into each of the two, and the next commit ran it.

## Applied

The commits of this record's branch apply every item, so the record is born `inactive`.

## Carry list

1. R1 — [the module's messages](../../modules/const-referencing/MODULE.md#t6), row V5; [the module's limits](../../modules/const-referencing/MODULE.md#t9), limit 12; [the mover](../../modules/const-referencing/plugin/scripts/referencing_gate/moving.py), `_refuse_what_cannot_move`.
2. R2, R3 — [the module's limits](../../modules/const-referencing/MODULE.md#t9), limit 12.
3. R4 — history only: it names the ruling of dec-0033 that R1 adds to.
4. R5 — [the module's limits](../../modules/const-referencing/MODULE.md#t9), limit 17; [the install note](../../modules/const-referencing/plugin/INSTALL.md), step 6, for the rule that is not given and the folder of `core.hooksPath`.
