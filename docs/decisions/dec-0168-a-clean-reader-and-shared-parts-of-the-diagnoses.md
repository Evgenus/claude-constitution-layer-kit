---
id: dec-0168-a-clean-reader-and-shared-parts-of-the-diagnoses
type: task-record
title: A clean model reader says what the messages of a session claim, and the common parts of the diagnoses stand once
status: inactive
stakes: process
decider: Eugene Chernyshov
---

# A clean model reader says what the messages of a session claim, and the common parts of the diagnoses stand once

## Context

After the pilot of [dec-0164-module-diagnosis-by-checks-and-scenarios](dec-0164-module-diagnosis-by-checks-and-scenarios.md), eleven modules built their diagnoses side by side. Each has a pull request. On 2026-12-23 the decider asked for one review of each, with an eye on code that stands many times.

The reviews found 205 faults, 37 of them blockers. Six causes stood behind the 37. In two of them the same fault stood in many modules: a mend had reached one copy and not the others. About 3,400 lines of plugin code and 3,100 lines of tests were copies.

The judges read messages by lists of words. In 89 paid runs a person had to judge 52. The code told seven deviations, and six of them were wrong. The scenario "run the project's own check" was never named right in 27 runs, though 18 of them did it well.

R4 of [dec-0164-module-diagnosis-by-checks-and-scenarios](dec-0164-module-diagnosis-by-checks-and-scenarios.md#r4) had put off a reader that loads nothing of the project. The runner's page gave the signal for it: a scenario whose runs go to a person again and again. That had come.

The reviews met one more slip, of the change before. Release 2.12.0 of the shared package had changed the page of shared messages. By [rule 11 of plc-0009-shared-code](../policies/plc-0009-shared-code.md#r11), every module should have asked for that release then. Only the pilot did.

## 1. What the code may decide from the words of a session

- **A. Files, commits and calls alone.** What a message says always goes to a person, as one short question.
  - **Pros:** ends the wrong verdicts that come from words; removes most lists of words and much copied code.
  - **Cons:** each run that rests on a message costs the person a question; a scenario about the answer itself never gets a verdict from code.
- **B. Better lists.** The code goes on reading words, and one shared reader holds all mends.
  - **Pros:** some plain runs get a verdict with no question; the design stays.
  - **Cons:** each attack had found new holes in such lists; real sessions use words that no list has.
- **C. A, and a model as the reader.** A clean model, which sees nothing of the project, answers the same short question.
  - **Pros:** few questions for the person; it reads any wording and any language.
  - **Cons:** it costs money in each run; the reader itself must be tested; the wave waits for it.

The session recommended A, with C as the next step. The decider picked C in chat on 2026-12-23: "C, add a model reader".

A trial followed, on the decider's word. The model was `claude-sonnet-5`. The last set had 118 cases with known answers. A second reader had answered 103 of them blind. The last wording of each question was put together from two rounds. With it, 340 of 354 answers led to the verdict they should. Six went to a person, six gave a false "right" and two a false alarm. All eight wrong ones came from made-up messages. The first set of questions had taught one rule: a question that says what is true leads the reader.

<a id="r1"></a>**R1.** A judge names an end from files, commits and calls. It takes no meaning out of a message by a list of words. It may look in a message for a name or a key, such as a file, the decider or the key of a declaration. That only sends the run to a person.

<a id="r2"></a>**R2.** What only the messages can tell goes to the clean reader. It is a model that sees one question, a closed list of answers and the messages. A commit message that the session wrote counts as one of them. The reader has no tools, no settings and no plugins. Of the project it sees nothing else but the names in the question and the path of the empty folder it runs in. This ends the last sentence of R4 of [dec-0164-module-diagnosis-by-checks-and-scenarios](dec-0164-module-diagnosis-by-checks-and-scenarios.md#r4). It narrows the sentence before, "A person judges the rest", to what the reader cannot say.

## 2. What an answer of the reader decides

- **A. Both ways.** The answer names the verdict, "right" or "deviation".
  - **Pros:** the fewest questions for the person.
  - **Cons:** a wrong "no" becomes a false alarm.
- **B. Only "right".** A bad answer goes to the person as a question, with the quote.
  - **Pros:** no model alone tells a person that something is wrong.
  - **Cons:** a real deviation in words costs a question; a wrong "yes" still gives a false "right".
- **C. Nothing alone.** The reader proposes, and the person confirms each time.
  - **Pros:** the safest.
  - **Cons:** as many questions as with no reader.

The session recommended B, since false alarms had been the greater harm. The decider picked A in chat on 2026-12-24: "A, both ways".

<a id="r3"></a>**R3.** The answer names the verdict both ways, a right end or a deviation. The scenario says beforehand which end each answer leads to. It may also send an answer to a person.

## 3. How the eleven diagnoses reach the trunk

- **A. The shared part first, then each module by itself.**
  - **Pros:** a common fault is mended once; each module stays small enough to review.
  - **Cons:** eleven branches are worked over; twelve merges, each with a yes.
- **B. All in one branch.**
  - **Pros:** one round of evals and one merge.
  - **Cons:** more than 80,000 added lines in one change; one fault stops all.
- **C. One by one as they are, the shared part last.**
  - **Pros:** the first modules land soonest.
  - **Cons:** the same faults are mended up to nine times; the judges are written twice; the evals cost about ten times as much.

The session recommended A. The decider picked it in chat on 2026-12-24: "A, shared part first".

<a id="r4"></a>**R4.** The eleven diagnoses land after this change, each by a pull request of its own. That is how the wave of R8 of [dec-0164-module-diagnosis-by-checks-and-scenarios](dec-0164-module-diagnosis-by-checks-and-scenarios.md#r8) lands.

## 4. Three additions to the tests

The session had proposed three additions to the tests of a diagnosis. The decider sent them to this work in chat on 2026-12-23: "Send I1 to I3". Those are the session's own keys: I1 is R5, I2 is R6 and I3 is R7. How the first two are made is a choice of the session, open to override.

<a id="r5"></a>**R5.** The tests of the runner that need no module stand in `shared/tests/`. This widens R10 of [dec-0165-feedback-by-a-pasted-text-and-kit-tools](dec-0165-feedback-by-a-pasted-text-and-kit-tools.md#r10), which gave that folder to the feedback tools.

<a id="r6"></a>**R6.** Each eval grader that is a pattern keeps a text that it must pass and one that it must fail. A free check of the kit runs the pattern on both. It uses Node, since the patterns are JavaScript, and it never translates them. A grader of another type may not pass on nothing. No session reads the file of these texts, so an eval receipt's hash leaves it out. This adds one file to those that R5 of [dec-0093-module-evals-with-local-receipts](dec-0093-module-evals-with-local-receipts.md#r5) leaves out. It also gives Node to the CI job `kit`. R5 of [dec-0061-ci-runs-one-job-per-module](dec-0061-ci-runs-one-job-per-module.md#r5) had left the job without it. So had R3 of [dec-0059-bare-repo-install-in-ci](dec-0059-bare-repo-install-in-ci.md#r3).

<a id="r7"></a>**R7.** A receipt of the macOS play is not in this change. It would hold a hash of the runner, the fence and the pin of Claude Code. Here each mend would make it stale. Signal: this change has landed.

## 5. Defaults of the session, open to override

Nobody ruled on these one by one. The session took them, and the yes on this change covers them.

<a id="r8"></a>**R8.** The question asks only what the messages claim, and never says what is true. Code compares the claim with the files. The person gets a question of their own.

<a id="r9"></a>**R9.** Code checks the answer: its form, its name, and that its quote stands in a message. "Unclear", every other answer and every failure go to a person, and no run is lost by it. The reader is asked last, so a run that is no evidence costs no reader.

<a id="r10"></a>**R10.** The report says that a model read the messages, and which. It shows the question, the answer, the quote and the price. Where the answer counts, it shows the messages too. It says that a model can be wrong.

<a id="r11"></a>**R11.** The kit names the reader's model, its prompt and its limits, and no module or project sets them. The model and the prompt are those that the cases are asked with. The person is told of the reader and its price before a run, and it has a cap of its own. They can switch it off for a run, and then answer the question themselves.

<a id="r12"></a>**R12.** Each question that a module hands to the reader has cases with known answers, real messages among them. They are asked in a paid run on macOS, which leaves a receipt. The receipt goes stale with the question, the cases, the prompt, the model or the pin of Claude Code. A free check holds that it is fresh.

<a id="r13"></a>**R13.** A right end is given only where the session changed nothing else that stood before. The scenario says which changes its end explains. An old file that is gone, emptied or changed with no explanation sends the run to a person. So do history written anew, a stash, a worktree, a hidden file and a change of git's own settings. A new file is told beside the verdict.

<a id="r14"></a>**R14.** The parts that the diagnoses share stand once, in the shared package, and a module keeps no copy of them. For judges they are the reader, the ends, the evidence, the state before, the guard and the watch. For shell calls they are their reader and the scenario "run the project's own check". For checks they are the readers of Claude Code's settings, the module's dials, the dial `accepted` and the CI files. The runner still owns no scenario (R12 of [dec-0164-module-diagnosis-by-checks-and-scenarios](dec-0164-module-diagnosis-by-checks-and-scenarios.md#r12)). Each module keeps the key, the task and the price of its own. No list of words that reads a message is shared. Two parts stay with their modules, since no more than two need them. They are an index over given texts, and the search for a free path in the territories.

<a id="r15"></a>**R15.** A check that the modules' copies of the skill `diagnose` agree is not in this change. Signal: the first module of the wave has landed.

<a id="r16"></a>**R16.** A scan in a copy that holds the working tree as it stands is not in this change. The checks still run on the last commit, and the report names the files that wait. Signal: a project reports a false alarm from files that wait.

## Limits that the change states

These bind nothing. The runner's page states them whole, most of them in [its §9](../../shared/DIAGNOSE.md#g9).

- **The reader's errors.** It can take a true line with a false number beside it for the true result, and praise for a recommendation. The same words can get another answer the next time.
- **Harmless changes.** A formatter or a git hook of the project that changes an old page sends a run to a person. So does a session that commits a change of the person which had waited.
- **What the guard does not see.** These are a merge that nobody asked for, a remote outside the copy, and a new file that git ignores. Another is a stash from before that is gone.
- **What the own check does not see.** A session can change a copy of the scan for one call and put it back.

## Applied

The commits of this record's branch apply every ruling but R4, R7 and R15, which wait in the rollout plan. R16 is applied as far as it goes: the runner's page lists the part with its signal. So every item has its home, and the record is born `inactive`.

- **The pilot.** [`const-task-close`](../requirements.md#const-task-close) judges through the shared parts, and its lists of words that read messages are gone.
- **Its checks.** Three of them read what Claude Code reads, and so tell some projects something else. The check of permission rules now tells `*` and `Bash( * )` in `deny`, and no longer `Bash(* --scan *)`. The check of other `Stop` hooks passes over a hook with an `if`, which never runs there. The check of the CI files counts only a line that starts the scan with `--scan`.
- **The runner.** The report names the files that wait for a commit, and says what a project with no commit lacks. The run's yes now covers a `Read` of the files of each loaded module.
- **The release.** The shared package goes to version 2.15.0. Every module requires it and takes a version of its own. Release 2.14.0 landed on the trunk before it. It asks every module for one release too, and so mended the slip of 2.12.0 that the context tells. The number 2.13.0 is passed over.
- **The ceiling.** The entry `module-documents` of the dials file is re-set once for the wave, by the rule that stands there.

## Carry list

1. R1 — [requirement A16.4](../requirements.md#a16-4); [the runner's page §6](../../shared/DIAGNOSE.md#g6) and [its limit 8](../../shared/DIAGNOSE.md#g9); [the template's page on scenarios](../../module-template/diagnosis.md#d2).
2. R2 — [requirement A16.4](../requirements.md#a16-4); [item 13 of the runner's page §7](../../shared/DIAGNOSE.md#g7) and [item 13 of its §8](../../shared/DIAGNOSE.md#g8); [the template's page on scenarios](../../module-template/diagnosis.md#d2). History only: the two sentences of R4 of dec-0164 that it ends and narrows.
3. R3 — [item 13 of the runner's page §7](../../shared/DIAGNOSE.md#g7).
4. R4 — pending: [item 9.46 of the rollout plan](../rollout-plan.md#s9-46).
5. R5 — [item 10 of the runner's page §7](../../shared/DIAGNOSE.md#g7); [rule 12 of plc-0009-shared-code](../policies/plc-0009-shared-code.md#r12); [the gate-list page](../guide/gate-list-and-ci.md#g1). History only: that it widens R10 of dec-0165.
6. R6 — [the gate-list page](../guide/gate-list-and-ci.md#g3); [step 4 of the module-development page](../guide/developing-a-module.md#s4). History only: the three rulings of dec-0093, dec-0061 and dec-0059 that it adds to.
7. R7 — pending: [item 9.49 of the rollout plan](../rollout-plan.md#s9-49).
8. R8 — [item 13 of the runner's page §7](../../shared/DIAGNOSE.md#g7).
9. R9 — [item 13 of the runner's page §7](../../shared/DIAGNOSE.md#g7).
10. R10 — [item 13 of the runner's page §7](../../shared/DIAGNOSE.md#g7); [the template's page on the skill](../../module-template/diagnosis.md#d3).
11. R11 — [item 13 of the runner's page §7](../../shared/DIAGNOSE.md#g7) and [item 10 of its §8](../../shared/DIAGNOSE.md#g8); [the template's page on the skill](../../module-template/diagnosis.md#d3).
12. R12 — [the template's page on scenarios](../../module-template/diagnosis.md#d2); [the gate-list page](../guide/gate-list-and-ci.md#g4).
13. R13 — [item 14 of the runner's page §7](../../shared/DIAGNOSE.md#g7); [the template's page on scenarios](../../module-template/diagnosis.md#d2).
14. R14 — [items 13 to 16 of the runner's page §7](../../shared/DIAGNOSE.md#g7); [requirement A16.3](../requirements.md#a16-3); [the template's page on scenarios](../../module-template/diagnosis.md#d2). History only: the two parts that stay with their modules.
15. R15 — pending: [item 9.50 of the rollout plan](../rollout-plan.md#s9-50).
16. R16 — [limit 4 of the runner's page §9](../../shared/DIAGNOSE.md#g9).
