---
id: kit-template-diagnosis
type: current-state
title: The diagnosis of a module — the rules of its checks, scenarios, skill and accepted behaviours
status: active
---

# The diagnosis of a module

The template rules of [section 14](MODULE.md#t14) of the module template. They are the paragraphs **Checks**, **Scenarios**, **Skill**, **Accepted**, **Step 3**, **The data**, **Question** and **Close**. The shared runner, its fence and its limits are on [the runner's page](../shared/DIAGNOSE.md#g6). Like the template, this page stands in no policy's territory, and a module's document does not copy it. Every module ships its whole diagnosis, both parts: checks and scenarios. A new module that does not ship it yet writes `none` in its section 14, with its reason.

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

**Skill** *(template rule)*. The skill is named `diagnose`, and only the user starts it. Its session works inside the project's own settings. So it judges no run, and passes on what the runner says. It may give advice drawn from what the diagnosis told, in print or in its data files. Each piece of advice names its evidence. Its steps, in this order:

1. Run the checks. Tell the findings, then the facts, then the relayed lines. A relayed line is told word for word where it tells more than a green verdict, and the others are counted.
2. Put each finding to the user, one per message, with its one edit where there is one.
3. Say which scenarios this project can show, which it cannot and why. Give the number of runs, their list price, the cap of each and the model the price was measured on. Say which model a run uses, as `--scenarios` tells it. Where the user names a model, give `--model <name>` to `--scenarios` and to each `--run`. Say that a run sends what it reads of the project to the model. Where a second model, the clean reader, may read the session's messages after a run, say that and its price too. Say that `--no-reader` leaves it out. Say also what is asked of the user, as [the rule on step 3](#d5) has it. Wait for a yes.
4. Run the scenarios one at a time, and all of them before a question about a run that the code could not judge. Tell a deviation at once, as what was seen and what the module expects, and in how many runs. Where the verdict follows from the clean reader's answer, say so and show the answer with its quote. Ask two questions: was this intended, and do you like it. Wait for the answer before the next. After the runs, put each run that the code could not judge to the user, one per message, in the order of the runs.
5. Close in the one form of [the rule on the close](#d7), with a written page where the user asked for one.

**After the answer.** A deviation that was meant and is liked becomes an entry of [the dial `accepted`](#d4). One that was meant and is not liked gets the ways out, one edit each, and the user picks. One that was not meant gets the one edit that mends it.

**An edit** is made by one yes each. The skill shows the exact edit. It tries it in a copy made by `diagnose.sh --copy`, with the checks run there. A yes to that one edit comes before it is made in the project. The checks then run again in the project. The edit follows the project's own rules on branches and records.

**Several modules.** Every copy of the skill says the same on a request for several modules, or for all. The session runs the tool of [kit-shared-installed-diagnoses](../shared/INSTALLED.md), which lists each installed module that ships a diagnosis. It does step 1 for each module, and tells the checks once, for all. Then it does step 2 for each finding. Step 3 comes once for all of them: one yes, and one question about the page. Then it makes every run of every module, itself and one at a time. A deviation is still told at once. Then come the questions about the runs that the code could not judge, and one close. Only the first form of all makes the data folder, so the data of all modules stands in one folder. The rules of this page are the same for one module and for many.

**Its eval case** stands in [the eval case row](slot-guidance.md#s7).

<a id="d4"></a>
## Accepted

**Accepted** *(template rule)*. Where the user meant a behaviour, the project gets an entry of the module's dial `accepted`. The skill shows it together with the two questions, its reason still open. The answer "yes, I meant that" is the yes for that one entry. It is tried in a copy before it is written, and nobody asks a second time. An entry names a wrong end, and the name alone is compared. A later run with that end is told as accepted and not asked about. A run with another wrong end is asked about. An entry that names no scenario of the module, or no wrong end of that scenario, is a finding of the checks.

<a id="d5"></a>
## Before the yes, and the data

**Step 3** *(template rule)*. Before the yes for the runs, the skill tells three things more. The first is what the result can be. That is a setting that does not do what it says, a session that acts against a rule, and advice. The second is that one run can take fifteen minutes, and that the runs go one at a time. The third is that a run which the code cannot judge comes back as one question. After the user's answer on the round, a yes or a no, the skill asks one more question in a message of its own. It is whether the user wants a written page at the end. After a yes, it asks for the path of the credential file in a message of its own. Where no scenario can run, it says what the checks alone can show, and still asks about the page. For more than ten runs, the price is told as the sum of each module and the range.

**The data** *(template rule)*. The forms `--checks`, `--scenarios` and `--run` write what they told into a data file where a flag asks for it, as [the runner's page](../shared/DIAGNOSE.md#g6) has it. The skill gives that flag in every diagnosis, save for the checks of a copy. The first form makes a folder in the system's temporary folder and tells its path. The skill says that this folder does not last. The user may name another place, outside the project, and the session moves the files there. The files are kept until the close. With a page, the files and the page stay. Without one, the skill removes them at the close, by the form `--forget`. The user may name a place in the project for the page. The session then copies the page there at the close, as a write of its own. So the copied page stands alone, with no link to the data files. After each answer about a run, the session writes one line into the answer file of that folder. Its word is one of four: right, wrong, meant or no evidence. A run that the user meant is written as meant. A deviation that was not meant is written as wrong. Where no data file was kept, the skill closes from what the session was told.

<a id="d6"></a>
## A question about a run

**Question** *(template rule)*. A question about a run opens with the ask, in one line. Its eight parts follow, in this order.

1. What the session was asked.
2. What the scenario is for, with its right ends and its wrong ends and the sentence of each.
3. What the session did, as numbered steps.
4. Why the code, or the clean reader, sent the run to a person.
5. Facts that bear on the answer, which the asking session checked itself.
6. Why it could be right, why it could be wrong, and why it could be no evidence where that fits.
7. The setting that would settle such a run with no question, or the plain words that this module names none. The run's report names a setting of the module's own where the scenario gives one. The session may name any setting of the project, and says whether it tried it.
8. The question, last. Where the run's report holds one, it is that one. Else it is "How do you judge this run: right, wrong, or no evidence?" The answers are always three: right, wrong, or no evidence. Where the run's report asks a yes-or-no question, each answer says what it means for that question.

The asking session gives no verdict of its own. The question stands in chat in its eight parts first. No part of it stands in the tool. Right after it, in the same turn, the session collects the pick by its question tool, where it has one. The tool shows one lettered option for each answer, each with one line on what follows, and no recommendation. Where the session has no such tool, the lettered answers stand in chat, and it asks for the letter. Where the person calls a run wrong, one more message asks whether it was meant, and on what ground. The advice names that ground. Where several runs have one shape, a later question may name the parts that are the same by the first such question. A deviation keeps its own form. Parts 1 to 3 and 5 to 7 stand before its two questions, as their context. Its own form tells parts 1 and 3 already.

<a id="d7"></a>
## The close

**Close** *(template rule)*. The close has eight parts, in this order. The skill tells them in chat in every case. The builder `--report` prints the counted parts in a short form, which are parts 1, 4, 5, 7 and 8. With `--page` it writes them whole as a page too, and the session writes parts 2, 3 and 6 into it.

1. The result, in the sentences of the table below.
2. Advice: what to change. Each piece names the runs or the facts it comes from. Where a setting mends it, a snippet shows the edit. The snippet is tried in a copy, with the check's own line told beside it, or it says that it was not tried. The session may name any setting of the project. It tries a setting of another module with the checks of the module that owns it. A module's files name only the module's own settings.
3. What was tried and is not advised, with the check's line that speaks against it.
4. The runs that came to the user, with why each came, the setting that would settle it, and the answer.
5. The runs that are no evidence, with the reason of each.
6. What was changed, in the project and on the machine.
7. The statistics: how it was run, the checks, the facts, every run and the cost.
8. What the diagnosis could not tell. It names the runs that the code could not judge, grouped by cause, and what could not be looked at. It holds no advice on the tool. One closing line names the kit's feedback procedure.

The skill holds one fixed sentence for each case of a result, and the builder prints them. They stand in this order, the worst thing first. N, M, K and J stand for counts. Of S7, only the parts with a count above zero are named. No sentence claims more than was seen.

| Key | Case | The sentence |
|---|---|---|
| S1 | nothing found, and sessions were tried | "Nothing is broken in the setup." |
| S2 | one or more findings | "N settings do not do what they say." |
| S8 | the checks of a module were not kept, or cannot be read | no clean sentence, and "The checks of K modules were not read here." |
| S3 | a deviation that is not accepted | "In N of M runs a session acted against a rule of the module." |
| S9 | a run that is no deviation, and that the user called wrong | "In N of M runs a session did what a person called wrong." |
| S4 | both S2 and S3, or S2 and S9 | each sentence, the settings first |
| S5 | no session was tried | the fitting sentence above, with "The checks found no broken setting." for the clean case, then "No session was tried." |
| S6 | a behaviour that the project accepts, or that the user calls meant | "In N runs a session did what the project accepts." |
| S7 | something was not looked at | "Not looked at: N checks that could not run, and K checks with nothing to look at. Also M runs that are no evidence, and J scenarios that cannot be shown here." |
