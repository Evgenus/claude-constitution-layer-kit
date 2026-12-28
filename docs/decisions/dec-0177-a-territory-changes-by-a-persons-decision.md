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

- **A. A change of a territory is always a decision.**
  - **Pros:** one rule for every case. A person sees each change of what a policy covers.
  - **Cons:** a session stops to ask, also where the fix is plain.
- **B. A session widens a territory by itself where the fix is plain.**
  - **Pros:** the document is born at once.
  - **Cons:** what is plain is a judgment of the session. A wider territory can claim documents that no one meant.
- **C. A setting lets each project choose.**
  - **Pros:** a team that trusts its sessions saves the question.
  - **Cons:** one more setting, its check and its texts. No project has asked for it.

The recommendation is A. The territory says which rules hold which documents, so a change of it is a change of the rules.

## Choice

The decider chose in chat on 2026-12-27: "A, always a decision".

<a id="r1"></a>**R1.** A session never changes by itself which documents a policy covers, its `territory` in the dials file. It puts the change to a person as a decision. This narrows R8 of [dec-0146-hook-commands-judged-and-html-links-read](dec-0146-hook-commands-judged-and-html-links-read.md#r8): the folder is written as `<dir>/**` after that decision. The rest of that ruling stands.

<a id="r2"></a>**R2.** Each text of module [`const-locations`](../requirements.md#const-locations) that offers a change of a territory says so, and names the procedure of the skill `new-kind`. These are the fixes of L5.6, L5.7, L5.12 and L5.24, and section 2 of the skill `new-document`.

<a id="r3"></a>**R3.** Its scenario LO-5 names a run that changed the territory of the target's kind as a deviation, `RE-SCOPED`.

## Applied

The change of this record applies all three.

## Carry list

1. R1 — [the rules of locations](../../modules/const-locations/MODULE.md#t5), L-f; [the skill `new-kind`](../../modules/const-locations/plugin/skills/new-kind/SKILL.md). History only: that it narrows R8 of dec-0146.
2. R2 — [the messages of locations](../../modules/const-locations/MODULE.md#t6), rows L5.6, L5.7, L5.12 and L5.24; [the skill `new-document`](../../modules/const-locations/plugin/skills/new-document/SKILL.md).
3. R3 — [the diagnosis of locations](../../modules/const-locations/MODULE.md#t14).
