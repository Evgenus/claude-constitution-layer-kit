---
id: dec-0179-claude-code-pinned-at-2-1-352
type: task-record
title: The kit runs its checks on Claude Code 2.1.352, the stable release of 2026-12-28
status: inactive
stakes: process
decider: Eugene Chernyshov
---

# The kit runs its checks on Claude Code 2.1.352, the stable release of 2026-12-28

## Context

The kit pins one Claude Code for its install checks, its paid evals, its reader cases and the play of the diagnoses. R2 of [dec-0074-install-checks-run-on-the-pinned-claude-code-and-read-its-documented-json](dec-0074-install-checks-run-on-the-pinned-claude-code-and-read-its-documented-json.md#r2) rules on that pin. It kept the version of that time, and so the kit stayed at 2.1.282 until now. On 2026-12-28 npm named 2.1.352 as `stable` and 2.1.358 as `latest`.

A probe of that day ran the install checks, the session checks and the install guide on both. All were green. The play of the diagnoses showed the same three faults on both. Two made-up runs held a shell command that the newer versions refuse. A control of the settings part was cut off before it could answer. None of the three was a gate of a module.

A move of the pin makes every receipt stale: the evals, the reader's cases and the plays. Release 2.16.0 of the shared package makes the evals and the plays stale in any case.

## Options

- **A. 2.1.358, the latest.**
  - **Pros:** the longest time until the next move. All twelve modules were played on it in the probe.
  - **Cons:** a latest release can still be taken back.
- **B. 2.1.352, the stable one.**
  - **Pros:** the release that npm gives to those who ask for the stable one.
  - **Cons:** the same three mends. Only the failing runs were played on it, so a full play is owed.
- **C. Stay at 2.1.282 for now.**
  - **Pros:** no work.
  - **Cons:** the kit is proved on a version that few still run, and the receipts are paid for twice.

The session of the probe recommended A.

## Choice

B, by the decider in chat on 2026-12-28. Their words were two.

- **On the version:** "Pin 2.1.352".
- **On the reason:** "Take the stable tag; it needs the same three mends and a full play".

That it comes with release 2.16.0 is the decider's pick of the same day: "A, all in one".

## Ruling

<a id="r1"></a>**R1.** `scripts/claude-code.version` names 2.1.352. This narrows R2 of [dec-0074-install-checks-run-on-the-pinned-claude-code-and-read-its-documented-json](dec-0074-install-checks-run-on-the-pinned-claude-code-and-read-its-documented-json.md#r2). Its words "The version stays 2.1.282" hold no more. The rest of that ruling stands.

<a id="r2"></a>**R2.** A document that dates an observation to an older version keeps that version when the pin moves, since that is what was seen.

<a id="r3"></a>**R3.** The checks run `claude` without a fifth variable, `CLAUDE_CODE_USE_COWORK_PLUGINS`. At `1` it keeps the plugins in `cowork_plugins` and the settings in `cowork_settings.json`. The probe that a move of the pin asks for found it on 2026-12-29. This widens R3 of [dec-0075-install-checks-read-the-init-event-keep-plugin-variables-and-run-locally-on-the-pin](dec-0075-install-checks-read-the-init-event-keep-plugin-variables-and-run-locally-on-the-pin.md#r3), which names four. Its "four variables" are five now. The rest of that ruling stands, and the probe is what it asks for.

<a id="r4"></a>**R4.** The eval runner gives the runs a folder outside `/tmp`, by `TMPDIR`. On 2.1.352 the shell of a case cannot write under `/tmp`. A shell call that met a read-only file system fails its case, since such a run shows no session as it is. This narrows R3 of [dec-0093-module-evals-with-local-receipts](dec-0093-module-evals-with-local-receipts.md#r3), by which the graders alone decide. The rest of that ruling stands.

## Applied

The change of this record moves the file. The three mends came just before it. The whole play then found two more made-up runs whose call Claude Code refuses. Their mend, the fifth variable of R3 and the folder of R4 came on 2026-12-29. The made-up versions in the tests of the kit's checks stay as they are. The receipts are made anew before the merge of the release.

## Carry list

1. R1 — [the pin](../../scripts/claude-code.version). History only: that it narrows R2 of dec-0074.
2. R2 — [the gate-list page](../guide/gate-list-and-ci.md#g4).
3. R3 — [the kit's reader of its documents](../../scripts/kit_module_doc.py), `PLUGIN_PLACE_ENV` and `claude_env`. History only: that it widens R3 of dec-0075, and the date of the probe.
4. R4 — [the eval runner](../../scripts/run-evals.py), `CONTAINER_TMP` and `read_only_shells`; [the gate-list page](../guide/gate-list-and-ci.md#g2). History only: that it narrows R3 of dec-0093.
