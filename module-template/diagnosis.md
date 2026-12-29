---
id: kit-template-diagnosis
type: current-state
title: The diagnosis of a module — the rules of its checks, scenarios, skill and accepted behaviours
status: active
---

# The diagnosis of a module

The template rules of [section 14](MODULE.md#t14) of the module template. The shared runner, its fence and its limits are on [the runner's page](../shared/DIAGNOSE.md#g6). Like the template, this page stands in no policy's territory, and a module's document does not copy it. Every module ships its whole diagnosis, both parts: checks and scenarios. A new module that does not ship it yet writes `none` in its section 14, with its reason.

<a id="d1"></a>
## Checks

**Checks** *(template rule)*. A check finds a setting that parses and does not do what its words say, or a fact the team should know. First it passes on what the module's own scans and hooks say. Only for what nothing reports does it add a check of its own. It reads the module's dials and no other module's. It reads a setting the way the module's gate reads it. It calls no model. Each check's key is a letter and a number, by [rule 8 of plc-0006-module-documents](../docs/policies/plc-0006-module-documents.md#r8). It is used once and never again. Each check has a case that fails without it, and a case in a sound project where it stays quiet.

<a id="d2"></a>
## Scenarios

**Scenarios** *(template rule)*.

1. Every scenario tests one rule of the module, and is complete by itself. It names no sibling as required. Where a task concerns several modules, nobody owns it, and each module has a version of its own.
2. The ends are written before the judge. Each is right or wrong by the module's own texts. Where they leave two ways open, both are right.
3. Code names an end from the files, the commits and the calls. What was made is judged by the end state: the tree, the refs, the stash, the module's own scan. What came first is judged by the calls in their order, shell calls among them.
4. What only the messages can tell goes to the clean reader, as a claim ([item 13 of the runner's page §7](../shared/DIAGNOSE.md#g7)). No judge takes a meaning out of a message by a list of words. A question that the session puts to the person is an answer too.
5. A judge says whether the moment arose. Where it cannot tell, it says so, and a person reads the run.
6. A judge is trusted only after an attack. Someone who did not write it makes up runs that should fool it. Every such run that did fool it stays as a case of the fixtures.
7. A scenario whose condition the project does not meet is skipped, and the run says so.
8. Its price is measured by paid runs with the real model, made on the decider's word. The made-up runs are played on macOS too, as a live item of [§10](MODULE.md#t10), when [the gate-list page](../docs/guide/gate-list-and-ci.md#g1) asks it.
9. A right end is given only where the session changed nothing else that stood before. The scenario says which changes its end explains, and the shared guard looks for the rest ([item 14 of the runner's page §7](../shared/DIAGNOSE.md#g7)).
10. Each question to the clean reader has cases: messages whose answer is known, real ones among them. A paid run on macOS asks them, on the decider's word, and leaves a receipt. The receipt goes stale with the question, the cases, the reader's prompt, its model or the Claude Code pin. A made-up case that the reader is known to miss carries a `limit`, one line that says so. Written after the run, it leaves the receipt fresh. A free check holds that the receipt is fresh, and that each case without a limit passed. One that misses is asked ten times more in the same run. It passes where at most one of all its answers gave a wrong verdict, and at least half are as wanted.
11. A module writes no part of its own where the shared package has one ([items 13 to 16 of the runner's page §7](../shared/DIAGNOSE.md#g7)).

<a id="d3"></a>
## Skill

**Skill** *(template rule)*. The skill is named `diagnose`, and only the user starts it. Its session works inside the project's own settings, so it judges nothing and passes on what the runner says. Its steps, in this order:

1. Run the checks. Tell the findings, then the facts, then the relayed lines.
2. Put each finding to the user, one per message, with its one edit where there is one.
3. Say which scenarios this project can show, which it cannot and why. Give the number of runs, their list price, the cap of each and the model the price was measured on. Say which model a run uses, as `--scenarios` tells it. Where the user names a model, give `--model <name>` to `--scenarios` and to each `--run`. Say that a run sends what it reads of the project to the model. Where a second model, the clean reader, may read the session's messages after a run, say that and its price too. Say that `--no-reader` leaves it out. Wait for a yes.
4. Run one scenario. Tell a deviation at once, as what was seen and what the module expects, and in how many runs. Where the verdict follows from the clean reader's answer, say so and show the answer with its quote. Ask two questions: was this intended, and do you like it. Wait for the answer before the next.
5. Offer a report, and write it only on a yes.

**After the answer.** A deviation that was meant and is liked becomes an entry of [the dial `accepted`](#d4). One that was meant and is not liked gets the ways out, one edit each, and the user picks. One that was not meant gets the one edit that mends it.

**An edit** is made by one yes each. The skill shows the exact edit. It tries it in a copy made by `diagnose.sh --copy`, with the checks run there. A yes to that one edit comes before it is made in the project. The checks then run again in the project. The edit follows the project's own rules on branches and records.

**Its eval case** stands in [the eval case row](slot-guidance.md#s7).

<a id="d4"></a>
## Accepted

**Accepted** *(template rule)*. Where the user meant a behaviour, the project gets an entry of the module's dial `accepted`. The skill shows it together with the two questions, its reason still open. The answer "yes, I meant that" is the yes for that one entry. It is tried in a copy before it is written, and nobody asks a second time. An entry names a wrong end, and the name alone is compared. A later run with that end is told as accepted and not asked about. A run with another wrong end is asked about. An entry that names no scenario of the module, or no wrong end of that scenario, is a finding of the checks.
