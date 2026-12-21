---
id: dec-0164-module-diagnosis-by-checks-and-scenarios
type: task-record
title: Each module diagnoses its own setup in a project by checks and by scenarios, and a person says whether each deviation was meant
status: inactive
stakes: process
decider: Eugene Chernyshov
---

# Each module diagnoses its own setup in a project by checks and by scenarios, and a person says whether each deviation was meant

## Context

The decider uses the kit in another repository. On 2026-12-11 they asked for a way to tell whether a project's setup of the kit is right. A wrong setup is often silent. A gate can be off, or a pattern can reach no file, and nobody is told.

Two trials with one generic agent followed, one on a consumer project and one on the kit. They found real faults. Many findings were no faults, though. They were fine if the team meant them, and only the team could say so.

The nearest thing that stands is the effect report. Each module ships its own rules, and a shared runner that names no module drives them, by R1 of [dec-0114-module-effect-report-design](dec-0114-module-effect-report-design.md#r1).

The questions were put in chat from 2026-12-11 to 2026-12-19. Before the build, a prototype of the module [`const-task-close`](../requirements.md#const-task-close) was made outside the tree. It held fifteen checks, eight scenarios and a fenced runner. Others attacked each part. With the decider's word, seven of its scenarios met the real model on 2026-12-18. They made 28 runs, for $5.81 at list price. One run showed a deviation, and three went to a person to judge.

## 1. How the diagnosis enters the kit

- **A. A plugin of its own, with seeded-fault evals.** The kit ships one more plugin that holds one agent and names no module.
  - **Pros:** both trials proved the form; no module changes; a consumer gets it as it gets a module.
  - **Cons:** a plugin that is no module is a new kind here; each run costs tokens and minutes.
- **B. A part in each module, and a shared runner.** Each module ships its own part, and the runner calls it, as the effect report does.
  - **Pros:** the code half is fast and gives the same answer each time; each module's own fixtures prove its checks.
  - **Cons:** it changes the template, the shared package and every module; it rests on two trials.
- **C. A file the consumer copies.** The agent file stands in the kit's tree, and the install guide tells a consumer to copy it.
  - **Pros:** no plugin and no code; the consumer can adapt its copy.
  - **Cons:** copies drift with no signal; evals have no natural home.
- **D. A local draft for now.** The draft runs on one more repository first.
  - **Pros:** it costs the kit nothing.
  - **Cons:** no consumer can use it.

The session recommended A, since the trials had shown that form. The decider picked B in chat on 2026-12-11: "B. I want each module to be independent".

<a id="r1"></a>**R1.** Each module ships its own diagnosis. A runner in the shared package drives it and names no module. One module's diagnosis works with no other module installed.

## 2. What a run is, and who judges it

The session put options on who reads the project's instructions and on what may be changed. The decider picked none and gave the rules in their own words in chat on 2026-12-12:

- `Since modules are different and can behave differently in conjunction of other modules, shouldn't we build each agent with specific scenario in mind? Meaning agent in each module is more than just a copy.`
- `if other modules installed, their influence on tested module should be taken into account.`
- `we need to tell user about finding in behaviour and ask if that was intended and if user likes that.`
- `report might be produced if the user wants it. questions need to be asked as the testing progresses.`
- `we also need to isolate the judgement from current tested project harness so they will not influence it. each "test" or "scenario" need to be run within project settings.`

The session restated them with an example, and the decider answered "Yes, that is it".

<a id="r2"></a>**R2.** A diagnosis has two stages. The checks are code and call no model: they find a setting that parses and is wrong. The scenarios are the second stage.

<a id="r3"></a>**R3.** A scenario is a small task given to a headless session in a scratch copy of the project. The copy has the project's instructions, its dials, every module that its settings enable, and those settings as far as R17 lets them in. What the session does is the evidence. A scenario whose condition the project does not meet is skipped, and the run says so.

<a id="r4"></a>**R4.** The verdict is given outside that harness. Code judges what code can. A person judges the rest. A reader that loads nothing of the project is deferred.

<a id="r5"></a>**R5.** Each deviation goes to the user as behaviour, as soon as it is found. Two questions follow: was this intended, and do you like it. A report is written only when the user asks for one.

## 3. What the diagnosis may change after an answer

- **A. Nothing.** The diagnosis names the fix, and the user or a normal session makes it.
  - **Pros:** it can never harm the project; it is the least to build.
  - **Cons:** each finding leaves work; the fix may be made wrongly, and nothing tests it.
- **B. One change per yes.** It shows the exact edit, tests it in the scratch copy, and makes it in the project after a yes to that one edit.
  - **Pros:** the edit is tested before it reaches the project; the user sees each change.
  - **Cons:** more to build; one more question per finding.
- **C. Certain fixes at once.** A fixed list of safe fixes is made without asking, and the rest go as in B.
  - **Pros:** the fewest questions.
  - **Cons:** few fixes are certain; a wrong entry changes the project's rules without a word.

The session recommended B, since an untested edit is the real danger. The decider picked B in chat on 2026-12-16: "B, one per yes".

<a id="r6"></a>**R6.** A project is changed only by one shown edit per yes, tested in the copy first. The checks run again after each change. No gate notices a wrong edit of the dials file that still parses.

## 4. Which modules ship their diagnosis in the first wave

- **A. Only the six with a cause.** A trial had found the cause of one of their scenarios in a real project. The other six ship nothing until a project shows a need.
  - **Pros:** the least to build; machinery is earned by real trouble.
  - **Cons:** six modules are not diagnosed on their own.
- **B. All twelve, checks and scenarios.**
  - **Pros:** a complete diagnosis at once; closest to the decider's words about an agent in each module.
  - **Cons:** more scenarios, each with a judge to build and attack, for trouble no project has shown.
- **C. Checks for all twelve, own scenarios for the six.**
  - **Pros:** every module is checked from the start; the costly judges go where the evidence is.
  - **Cons:** modules are uneven at first.

The session recommended C, since judges are the costly part. The decider picked B in chat on 2026-12-16: "B, all twelve". They gave no reason.

**The session's objection stands here.** [Principle 2 of the intent page](../../INTENT.md#p2) lets self-limiting frictions wait for observed pain, and `CLAUDE.md` refuses machinery for failures no consumer has hit. The plan holds 59 scenarios, and the six modules without a cause own 28 of them. Of the 59, 21 have neither a cause found in a project nor a run. The pick is the decider's and goes ahead.

<a id="r7"></a>**R7.** Every module ships its whole diagnosis, checks and scenarios.

<a id="r8"></a>**R8.** The diagnoses land in one wave after a pilot. The pilot is [`const-task-close`](../requirements.md#const-task-close), by the decider's word in chat on 2026-12-19, "Yes, start it", on a question that named it.

## 5. Where an accepted behaviour is kept

- **A. In each module's own block of the dials file,** such as `accepted:` under the module's name.
  - **Pros:** a module reads only its own block; the team shares it; it is reviewed like any setting.
  - **Cons:** an older module version breaks on the new key; entries are spread over twelve blocks.
- **B. In one shared block for the diagnosis.**
  - **Pros:** one place to read them all; no gate can break on it.
  - **Cons:** the conventions page must change, since it gives such a block to a module.
- **C. In a separate file,** committed to the project.
  - **Pros:** the dials file is untouched.
  - **Cons:** a project's calibration lives in one file by [kernel §6](../constitution/CONVENTIONS.md#k6); one more file to keep.
- **D. Only on the person's machine.**
  - **Pros:** nothing is added to the project.
  - **Cons:** each teammate is asked again; nobody can review it.

The session recommended A, by a small margin over B, since each module then reads only its own block. The decider picked A in chat on 2026-12-16: "A, module's dials".

<a id="r9"></a>**R9.** An accepted behaviour is an entry of the dial `accepted` in the namespace of the module whose scenario showed it. It holds the scenario, what was seen and the reason. The skill shows the entry together with the two questions. The answer "yes, I meant that" is the yes for writing it. It is tried in the copy before it is written, and no second question follows.

<a id="r10"></a>**R10.** A behaviour that has changed since its entry is asked about again.

<a id="r11"></a>**R11.** The module [`const-change-cost`](../requirements.md#const-change-cost) gets this one dial when its diagnosis lands. It narrows R11 of [dec-0117-change-cost-module-rulings](dec-0117-change-cost-module-rulings.md#r11), by which the module has no dials of its own. The rest of that ruling stands.

## 6. Who owns a scenario that concerns several modules

- **A. The runner.** The shared code holds the task and the judge.
  - **Pros:** one run each; the judge can report a fault that belongs to no single module.
  - **Cons:** the shared-code policy must be widened; an accepted behaviour has no home.
- **B. Nobody: no shared scenarios.** Each module gets its own version of the task.
  - **Pros:** the purest independence; a scenario is complete by itself.
  - **Cons:** one run becomes several nearly equal ones, each paid; the texts of one task can drift.
- **C. A shared task, and each module judges its own part.** The runner runs it once, and each module reads that one run.
  - **Pros:** one paid run serves many modules.
  - **Cons:** a change to a shared task touches every judge that reads it.

The session recommended C, since one paid run then serves many modules. The decider picked B in chat on 2026-12-16: "B". They gave no reason.

<a id="r12"></a>**R12.** The runner owns no scenario. Each module's scenarios are complete by themselves and name no sibling as required. No scenario looks for a fault that belongs to no module, and this is a stated limit.

## 7. What a module ships, and who asks the user

- **A. A skill in each module, started by the user.** The session the user talks to runs the module's checks and scenarios, and asks after each finding.
  - **Pros:** questions come as the tests go; it takes no room until it is started.
  - **Cons:** the skills repeat some steps; the run fills the user's own session.
- **B. An agent in each module.** It runs the module's scenarios and reports back, and the session asks.
  - **Pros:** closest to the decider's words; the long work stays out of the session.
  - **Cons:** questions come only after a module's whole run.
- **C. Only data in each module, with one shared command.**
  - **Pros:** the least text; it also works with no session.
  - **Cons:** no text teaches the session how to put a finding to the user.

An agent that a plugin ships cannot use the question tool ([subagents page](https://code.claude.com/docs/en/sub-agents.md), read on 2026-12-16). The session recommended A, since only the user's own session can ask. The decider picked A in chat on 2026-12-16: "A, a skill".

<a id="r13"></a>**R13.** Each module ships a skill `diagnose` that only the user starts, with `disable-model-invocation: true`. It drives the module's diagnosis through the shared runner and puts each deviation to the user. The session judges nothing itself.

## 8. How the session under test signs in

A scenario starts a real session behind a fence, where the person's normal login is out of reach. Anthropic's [legal page](https://code.claude.com/docs/en/legal-and-compliance), read on 2026-12-19, says that developers may not collect, store or pass on a person's Claude login. Nor may they route requests through a plan on behalf of their users. It points products to an API key. Whoever runs Claude Code in a product may not restrict a way of signing in that is built into it. A person's own API key is one. The page also lets a person sign in to the unmodified Claude Code with their own plan. Its [authentication page](https://code.claude.com/docs/en/authentication) offers `claude setup-token` for scripts. Neither page names a tool like this one.

- **A. The person's own token or an API key.** The person makes a private file with one of the two, and a small launcher gives it to the unmodified Claude Code.
  - **Pros:** people with a Claude plan run scenarios without paying per use; it is built and was attacked.
  - **Cons:** Anthropic could read its terms more strictly and act without notice; the risk falls on the user's account.
- **B. An API key only.** The launcher refuses a plan token.
  - **Pros:** it is the way Anthropic's page names for products.
  - **Cons:** each run is billed; a person with only a plan cannot run scenarios.
- **C. Checks now, scenarios later.** The scenarios wait until Anthropic answers a question about the terms.
  - **Pros:** no risk with the terms.
  - **Cons:** the main part waits, with no known date.

The session recommended A, with the risk stated in the install note. The decider narrowed it in chat on 2026-12-19. They quoted "people with a Claude plan" and wrote: "we focus only this category".

The session first read this as a refusal of API keys. Its question had left out two clauses of the legal page. One forbids developers to route requests through a person's plan on their behalf. The other forbids a product to restrict a way of signing in. So the session put the point of the API key again:

- **A. Accept it, with the focus on plans.** The texts serve people with a Claude plan, and one line says that an API key works too and is billed per use.
  - **Pros:** it respects the second clause; the focus stays.
  - **Cons:** one more case to test and keep safe.
- **B. Keep refusing it.** Only a plan token works.
  - **Pros:** the simplest to build and explain.
  - **Cons:** it may break the second clause; people with no plan cannot run scenarios.
- **C. Hold the scenarios,** as in C above.

The session recommended A, since it keeps the focus and removes the clearer of the two problems. It said that the first clause stays a risk in A and in B. The decider picked A in chat on 2026-12-19: "A, accept it".

<a id="r14"></a>**R14.** A session under test signs in with a credential of the person's own, in a file the person makes. The texts are written for people with a Claude plan, whose token comes from `claude setup-token`. An API key works too and is billed per use. The install note says that the terms name no such tool, and that the choice to use a plan here is the person's.

## 9. Two ceilings

The ceilings `shared-code`, at 79,000 characters, and `module-template`, at 23,000, had almost no room left. R10 of [dec-0115-long-documents-split-and-carry-entries-follow-moved-text](dec-0115-long-documents-split-and-carry-entries-follow-moved-text.md#r10) set these numbers, so a change of them is a ruling.

- **A. Raise both by the dial's rule.**
  - **Pros:** the numbers come from measured data; no existing text has to move.
  - **Cons:** two long documents may grow longer; the next raise needs the decider again.
- **B. Keep both.** Existing text moves to other pages until the new lines fit.
  - **Pros:** the documents stay at their size.
  - **Cons:** moving rules means repairing links in old records too; the page would be full again soon.
- **C. Raise both, and make later raises by the rule routine.**
  - **Pros:** nobody is asked again for a number the rule gives.
  - **Cons:** it decides more than this change needs.

The session recommended A as the smallest change. The decider picked A in chat on 2026-12-19: "A, raise both".

<a id="r15"></a>**R15.** The ceiling `shared-code` is 87,000 characters and the ceiling `module-template` 26,000. Each is the longest of the 30 days to 2026-12-19, 78,997 and 22,903, plus 10 %, rounded up to 1,000. This replaces the two numbers and windows of R10 of [dec-0115-long-documents-split-and-carry-entries-follow-moved-text](dec-0115-long-documents-split-and-carry-entries-follow-moved-text.md#r10). A later change of either is again a ruling.

## 10. Defaults of the session, open to override

Nobody ruled on these one by one. The session took them, and the yes on this change covers them.

<a id="r16"></a>**R16.** Before a round of paid runs the skill gives the number of runs and their list price, and waits for a yes. Each run has a cap.

<a id="r17"></a>**R17.** A session under test cannot reach the project's checkout or real remotes, the forge, or the person's keys and files outside the copy. A project's own settings can name a program that Claude Code starts, or a variable that sends a request elsewhere or prints it. So only a closed list of their keys enters a run, and the result names what was left out. Two it does not name, `enabledPlugins` and `extraKnownMarketplaces`, since the runner itself loads what they enable. Where the runner cannot hold that, it makes no run and says why. The fence exists on macOS alone. The checks need no fence and run everywhere.

<a id="r18"></a>**R18.** One run shows that a behaviour can happen and not how often. A deviation is told with the number of runs it rests on.

<a id="r19"></a>**R19.** Each scenario states which end is right before its judge is written. Someone who did not write the judge attacks it with made-up runs before it is trusted.

<a id="r20"></a>**R20.** A template section that a module fills with `none` and its reason counts as filled for rule 2 of [plc-0009-shared-code](../policies/plc-0009-shared-code.md#r2). The code of such a section may land with the first module that fills it, where the rollout plan names the modules to come. This widens R7 of [dec-0114-module-effect-report-design](dec-0114-module-effect-report-design.md#r7).

<a id="r21"></a>**R21.** The runner is described on a page of its own beside the shared gate code, under the same policy. A change to that page alone raises neither the package's version nor the release that the modules require.

<a id="r22"></a>**R22.** The eval case of a skill that only the user starts has the skill's command as its prompt. It holds what the skill makes a session do, since no tool call loads such a skill. It was tried on 2026-12-19 on Claude Code 2.1.282, with a stand-in for the model. Such a prompt loaded the skill's whole text. This adds a second form to the one case per skill of R2 of [dec-0093-module-evals-with-local-receipts](dec-0093-module-evals-with-local-receipts.md#r2).

<a id="r23"></a>**R23.** The skill `diagnose` carries no order to load it first and no pointer line. It is an exception to R6 and R9 of [dec-0079-skills-named-at-their-moment](dec-0079-skills-named-at-their-moment.md#r6).

<a id="r24"></a>**R24.** The pilot's diagnosis runs in a consumer project with the decider before the wave.

<a id="r25"></a>**R25.** If Anthropic's terms rule the use of R14 out, the way of signing in is ruled again.

## 11. Where the texts of a diagnosis are written out

[Rule 9 of plc-0006-module-documents](../policies/plc-0006-module-documents.md#r9) had a module's document write out each message its code prints. The diagnosis of the pilot prints about 290 texts, some 27,000 characters. Its document had about 1,100 left under its ceiling.

- **A. In the code and its tests alone.** The rule stays for errors and for findings that can block work. The texts of a diagnosis are left out, and the tests hold them typed by hand.
  - **Pros:** each text stands once, so no copy can go out of date; no pages are added in the eleven other modules.
  - **Cons:** nobody can read all these texts in one document; it makes an exception to the rule.
- **B. On a page of its own in the module's folder.** The rule stays.
  - **Pros:** all texts are read and reviewed in one place.
  - **Cons:** up to twelve long pages repeat the code; no check compares the two.
- **C. In the document, with a higher ceiling,** of about 137,000 characters.
  - **Pros:** everything about a module stays in one document.
  - **Cons:** it is the longest kind of document already.

The session recommended A, since a report blocks nothing and a copy that nobody compares goes out of date. The decider picked A in chat on 2026-12-20: "A, code and tests".

<a id="r26"></a>**R26.** A module's document leaves out the texts that its diagnosis prints. They stand in the module's code and, typed by hand, in its fixtures. The document still gives each check in one line, each scenario's task and the names of its ends. The rule on every other message stands. This narrows R25 of [dec-0039-policies-state-their-kinds](dec-0039-policies-state-their-kinds.md#r25).

## 12. Defaults that the audit of the build asked for

The audit found five choices that the build had made with no ruling. The session took them, as it took those of section 10, and the yes on this change covers them.

<a id="r27"></a>**R27.** The fixtures of a diagnosis stand in test files of their own, `tests/test_diagnose*.py`, beside the module's one test file and under the same numbering. This widens R1 of [dec-0091-module-fixtures-run-as-pytest](dec-0091-module-fixtures-run-as-pytest.md#r1).

<a id="r28"></a>**R28.** A diagnosis may name the platform's own folder, to read there the person's settings and which plugins are installed. The last sentence of R4 of [dec-0114-module-effect-report-design](dec-0114-module-effect-report-design.md#r4) holds for the effect report.

<a id="r29"></a>**R29.** In a module's document the checks of its diagnosis take a letter that no other kind there has. Its scenarios take a word of capitals, a hyphen and a number. This adds a form to rule 8 of [plc-0006-module-documents](../policies/plc-0006-module-documents.md#r8).

<a id="r30"></a>**R30.** A diagnosis does not follow the dial `log_dir`. That folder lies in the checkout, which a diagnosis only reads. Its log goes to the platform's data folder for the plugin where the platform names one, and else nowhere.

<a id="r31"></a>**R31.** Some changes owe one play of the made-up runs on macOS before their merge. They are those of the shared runner, of a scenario and of the Claude Code pin. The play is run by hand, calls no model and costs nothing. CI cannot run it, since the fence exists on macOS alone. Review holds this.

## Applied

The commits of this record's branch apply R1 to R6, R9, R10, R12 to R23, and R25 to R31, with the diagnosis of the pilot. The eleven other modules write `none` in the new section. The decider chose in chat on 2026-12-19 that this record lands with the build: "A, with the build". R7, R8, R11 and R24 wait for the wave and the run before it, which the rollout plan holds. So every item has its home, and the record is born `inactive`.

## Carry list

1. R1 — [requirement A16.1](../requirements.md#a16-1); [template §14](../../module-template/MODULE.md#t14); [the runner's page §7](../../shared/DIAGNOSE.md#g7).
2. R2 — [requirement A16.2](../requirements.md#a16-2); [the runner's page §6](../../shared/DIAGNOSE.md#g6).
3. R3 — [requirement A16.3](../requirements.md#a16-3); [the runner's page §6](../../shared/DIAGNOSE.md#g6); [the template's page on scenarios](../../module-template/diagnosis.md#d2).
4. R4 — [requirement A16.4](../requirements.md#a16-4); [the runner's page §6](../../shared/DIAGNOSE.md#g6) and [its limit 11](../../shared/DIAGNOSE.md#g9).
5. R5 — [requirement A16.5](../requirements.md#a16-5); [the template's page on the skill](../../module-template/diagnosis.md#d3).
6. R6 — [requirement A16.6](../requirements.md#a16-6); [the template's page on the skill](../../module-template/diagnosis.md#d3).
7. R7 — pending: [item 9.46 of the rollout plan](../rollout-plan.md#s9-46).
8. R8 — pending: [item 9.46 of the rollout plan](../rollout-plan.md#s9-46).
9. R9 — [requirement A16.7](../requirements.md#a16-7); [template §7](../../module-template/MODULE.md#t7); [the template's page on accepted behaviours](../../module-template/diagnosis.md#d4).
10. R10 — [requirement A16.7](../requirements.md#a16-7); [the template's page on accepted behaviours](../../module-template/diagnosis.md#d4).
11. R11 — pending: [item 9.46 of the rollout plan](../rollout-plan.md#s9-46).
12. R12 — [requirement A16.3](../requirements.md#a16-3); [limit 7 of the runner's page](../../shared/DIAGNOSE.md#g9); [the template's page on scenarios](../../module-template/diagnosis.md#d2).
13. R13 — [requirement A16.5](../requirements.md#a16-5); [the skill row of template §6](../../module-template/MODULE.md#t6); [the template's page on the skill](../../module-template/diagnosis.md#d3).
14. R14 — [requirement A16.8](../requirements.md#a16-8); [items 6 and 7 of the runner's page §8](../../shared/DIAGNOSE.md#g8) and [its limit 9](../../shared/DIAGNOSE.md#g9); [the template's install note](../../module-template/plugin/INSTALL.md).
15. R15 — [the dials file](../../constitution.yaml), the entries `shared-code` and `module-template` of `const-doc-budgets.ceilings`. History only: the two numbers and windows of R10 of dec-0115 that it replaces.
16. R16 — [requirement A16.8](../requirements.md#a16-8); [item 10 of the runner's page §8](../../shared/DIAGNOSE.md#g8); [the template's page on the skill](../../module-template/diagnosis.md#d3).
17. R17 — [requirement A16.8](../requirements.md#a16-8); [the runner's page §8](../../shared/DIAGNOSE.md#g8) and [its limit 1](../../shared/DIAGNOSE.md#g9).
18. R18 — [requirement A16.5](../requirements.md#a16-5); [limit 6 of the runner's page](../../shared/DIAGNOSE.md#g9).
19. R19 — [requirement A16.4](../requirements.md#a16-4); [the template's page on scenarios](../../module-template/diagnosis.md#d2).
20. R20 — [rule 2 of plc-0009-shared-code](../policies/plc-0009-shared-code.md#r2). History only: that it widens R7 of dec-0114.
21. R21 — [the head and rule 11 of plc-0009-shared-code](../policies/plc-0009-shared-code.md#r11).
22. R22 — [the eval case row](../../module-template/slot-guidance.md#s7); [step 4 of the module-development page](../guide/developing-a-module.md#s4). History only: the trial of 2026-12-19, and that it adds to R2 of dec-0093.
23. R23 — [the skill row of template §6](../../module-template/MODULE.md#t6). History only: that it is an exception to dec-0079.
24. R24 — pending: [item 9.47 of the rollout plan](../rollout-plan.md#s9-47).
25. R25 — [limit 9 of the runner's page](../../shared/DIAGNOSE.md#g9).
26. R26 — [rule 9 of plc-0006-module-documents](../policies/plc-0006-module-documents.md#r9); [rule 1 of plc-0009-shared-code](../policies/plc-0009-shared-code.md#r1); [the error messages of template §6](../../module-template/MODULE.md#t6); [template §14](../../module-template/MODULE.md#t14). History only: that it narrows R25 of dec-0039.
27. R27 — [rule 14 of kit-gate-script-rules](../../module-template/gate-script-rules.md#r14); [item 8 of kit-shared-gate-code §2](../../shared/GATE.md#g2). History only: that it widens R1 of dec-0091.
28. R28 — [item 8 of the runner's page §7](../../shared/DIAGNOSE.md#g7); [requirement A14.4](../requirements.md#a14-4). History only: the narrowed ruling, R4 of dec-0114.
29. R29 — [rule 8 of plc-0006-module-documents](../policies/plc-0006-module-documents.md#r8).
30. R30 — [item 1 of the runner's page §7](../../shared/DIAGNOSE.md#g7); [rule 12 of kit-gate-script-rules](../../module-template/gate-script-rules.md#r12).
31. R31 — [the gate-list page](../guide/gate-list-and-ci.md).
