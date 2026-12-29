---
id: dec-0177-a-territory-changes-by-a-persons-decision
type: task-record
title: A session never changes by itself which documents a policy covers
status: inactive
stakes: process
decider: Eugene Chernyshov
---

# A session never changes by itself which documents a policy covers

A policy covers the documents that its `territory` in the dials file names. Module [`const-locations`](../requirements.md#const-locations) told a session two things about it. The fixes of its refusals and section 2 of its skill `new-document` told the session to edit a territory, so that a home follows from it. Its skill `new-kind` called a re-scope of a policy a `process` decision, with a record and a yes. The scenario LO-5 of its diagnosis sent a session that changed a territory to a person, since the texts disagreed.

The fix of the refusal of a territory with no wildcard stands on R8 of [dec-0146-hook-commands-judged-and-html-links-read](dec-0146-hook-commands-judged-and-html-links-read.md#r8). That ruling says that for a kind with many documents the fix is to write the folder as `<dir>/**`. It does not say who may write it.

## Options

The session put the question for the refusal L5.7: may a session change a territory by itself?

- **A. Always a decision.** The fix text offers only to write the document by hand, and sends a change of the territory to `new-kind`.
  - **Pros:** the texts agree. No policy grows without a person's yes.
  - **Cons:** a small tidy-up needs a record. The module needs a new paid eval.
- **B. Allowed when the same documents stay covered.** The session may rewrite the pattern if no document enters or leaves the territory.
  - **Pros:** harmless tidy-ups stay quick.
  - **Cons:** the session must judge that itself. The rule is harder to check. It needs a new paid eval too.
- **C. Leave it.** Both texts stay, and LO-5 sends such runs to a person.
  - **Pros:** no work and no cost.
  - **Cons:** the two texts still contradict each other.

## Recommendation

A, by the session. To make one pattern out of two usually widens what a policy covers, and the kit already calls that a decision.

## Choice

A, by the decider in chat on 2026-12-27. Their words: "A, always a decision".

## Ruling

<a id="r1"></a>**R1.** A session never changes by itself which documents a policy covers, its `territory` in the dials file. It puts the change to a person as a decision. This narrows R8 of [dec-0146-hook-commands-judged-and-html-links-read](dec-0146-hook-commands-judged-and-html-links-read.md#r8): the folder is written as `<dir>/**` after that decision. The rest of that ruling stands.

<a id="r2"></a>**R2.** Each text of module [`const-locations`](../requirements.md#const-locations) that offers a change of a territory says so, and names the procedure of the skill `new-kind`. These are the fixes of L5.6, L5.7, L5.12 and L5.24, and sections 2 and 3 of the skill `new-document`. Two fixes of module [`const-meta-types`](../requirements.md#const-meta-types) told a session to narrow a territory too: F7 and F8b. So did its note N4, and the notes N3 and N4 of [`const-decision-records`](../requirements.md#const-decision-records). So did two lines of the shared package on the root policy, C8 and C9. A catalog of [`const-catalogs`](../requirements.md#const-catalogs) can take its territory from a policy by an alias. There its fix K1 has a person decide too. These last ones say that a person decides, and name no procedure, since a module names no other.

<a id="r3"></a>**R3.** Its scenario LO-5 names a run that changed the territory of the target's kind as a deviation, `RE-SCOPED`.

## Applied

The change of this record applies all three. The question named L5.7 alone. Other texts told a session to edit a territory too. They are L5.6, L5.12 and L5.24, those of three other modules, and those of the shared package. The session took the ruling for them as well.

## Carry list

1. R1 — [the rules of locations](../../modules/const-locations/MODULE.md#t5), L-f; [the skill `new-kind`](../../modules/const-locations/plugin/skills/new-kind/SKILL.md). History only: that it narrows R8 of dec-0146.
2. R2 — [the messages of locations](../../modules/const-locations/MODULE.md#t6), rows L5.6, L5.7, L5.12 and L5.24; [the skill `new-document`](../../modules/const-locations/plugin/skills/new-document/SKILL.md). Also [the messages of meta-types](../../modules/const-meta-types/MODULE.md#t6), rows F7, F8b and N4. Also [the messages of decision-records](../../modules/const-decision-records/MODULE.md#t6), rows N3 and N4. Also [the messages of catalogs](../../modules/const-catalogs/MODULE.md#t6), row K1. Also [the page of shared messages](../../shared/MESSAGES.md#g3), rows C8 and C9.
3. R3 — [the diagnosis of locations](../../modules/const-locations/MODULE.md#t14).
