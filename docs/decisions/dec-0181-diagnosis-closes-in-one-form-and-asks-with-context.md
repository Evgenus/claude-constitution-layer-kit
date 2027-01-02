---
id: dec-0181-diagnosis-closes-in-one-form-and-asks-with-context
type: task-record
title: A diagnosis closes in one fixed form, keeps its data until the close, and asks about a run with its context
status: active
stakes: process
decider: Eugene Chernyshov
---

# A diagnosis closes in one fixed form, keeps its data until the close, and asks about a run with its context

## Context

On 2026-12-30 the decider ran the diagnosis of all twelve modules on the kit. The round was sound: no finding, and no deviation in 50 runs. Its close was not. The first report gave no result line and no advice. Twenty questions about runs came with too little context. The decider approved a rebuilt report. Its form, and the form of a question, must ship with every module, the same for one module as for many.

A brief named the pieces of that change, and two sessions that did not write it checked it. Seventeen points needed the decider. Sections 1 to 17 hold them in the order they were ruled. In each, the session recommended and the decider chose in chat. Section 18 holds what follows with no choice left. Sections 19 and 20 hold two points that the fresh round of R17 brought. The old record is [dec-0164-module-diagnosis-by-checks-and-scenarios](dec-0164-module-diagnosis-by-checks-and-scenarios.md).

## 1. Advice beside "the session judges nothing"

The old record says that the session judges nothing. Advice is judgment too, and the decider wants advice.

- **A. No verdict, and advice.** The old rule is narrowed to verdicts, and each piece of advice names its evidence.
  - **Pros:** it is what the approved report does, and a verdict stays out of the session's hands.
  - **Cons:** the project's own instructions can still bend advice.
- **B. The runner prints the advice.** Code makes it from fixed patterns.
  - **Pros:** the old rule stands whole.
  - **Cons:** four of the round's seven pieces came from reading a session's steps, and would be lost.
- **C. Both, under two headings.** The runner prints fixed hints, and the session adds its own.
  - **Pros:** the certain part and the judged part are told apart.
  - **Cons:** the most work, and one part more than the approved form.

**Recommendation:** A, since the old rule guards against a wrong verdict, and A keeps that guard whole.

**Choice:** A, by the decider in chat on 2026-12-30.

<a id="r1"></a>**R1.** The session of a diagnosis judges no run. It may give advice drawn from what the diagnosis told, in print or in its data files. Each piece names its evidence. The runner gains no advice of its own, and the `fix` line of a check stays.

## 2. When the page is asked for

The old record has a report written only when the user asks. The builder of section 3 needs the runs kept from the first one on.

- **A. Ask at the end, as before.**
  - **Pros:** the person decides when they know the result.
  - **Cons:** one more question at the end, and every diagnosis keeps its runs for a yes that may not come.
- **B. Always write the page.**
  - **Pros:** one step fewer.
  - **Cons:** a file that nobody asked for.
- **C. Ask once, before the runs.** The question stands beside the yes for the round.
  - **Pros:** no question at the end, and a page is still written only on a yes.
  - **Cons:** the person decides before they know the result.

**Recommendation:** C, since the person already gives one yes at that step.

**Choice:** C, by the decider in chat on 2026-12-30.

<a id="r2"></a>**R2.** Before the runs, the skill asks whether the person wants a written page at the end. The close tells the result and the advice in chat in every case. R14 says what is kept.

## 3. What the builder of the page reads

Code makes the counted parts of the page. A run printed its report and kept nothing. A printed report names no module, and shows the steps only of a run that goes to a person.

- **A. The printed text.** The session saves it, and the builder reads the facts out of it.
  - **Pros:** a run writes nothing new.
  - **Cons:** the builder breaks when a message is reworded, which any release may do.
- **B. A data file that the run writes on request.**
  - **Pros:** a fixed form, which carries the module's name and the steps of every run.
  - **Cons:** a new file form to keep stable, and its place matters.
- **C. One process that makes the runs and the page.**
  - **Pros:** no file stands between them.
  - **Cons:** a stop loses everything, and it must reach across modules.

**Recommendation:** B, since code that reads facts out of prose keeps breaking.

**Choice:** B, by the decider in chat on 2026-12-30.

<a id="r3"></a>**R3.** On request, `--run` writes one data file for each run. The file holds the module, the scenario, the end, the seconds, the price and the model. It also holds the reader's answer, the guard's lines, the refused calls and the steps. The builder reads those files, and no printed text.

## 4. Where the files are put

The files hold the session's words and paths of the person's machine.

- **A. The person names the folder each time.**
  - **Pros:** nothing lands where nobody chose.
  - **Cons:** one answer more, and no help for a person who knows no good place.
- **B. A default outside the project, and the person may name another.**
  - **Pros:** it works in every project with no answer.
  - **Cons:** the system clears its temporary folder in time.
- **C. A default inside the project,** in a folder that git ignores.
  - **Pros:** the page is at hand.
  - **Cons:** the runner would write into the project that it only reads.

**Recommendation:** B, the one option that is safe in a project the module knows nothing about.

**Choice:** B, by the decider in chat on 2026-12-31.

<a id="r4"></a>**R4.** With no word of the person, the runner makes a new folder in the system's temporary folder and tells its path. The person may name another place before the runs. The skill says that the default folder does not last. R16 narrows where that place may lie.

## 5. A setting of another module

Three of the round's seven pieces of advice name a setting of another module than the one whose run showed it.

- **A. Only the module's own settings, everywhere.**
  - **Pros:** the simplest rule.
  - **Cons:** those three pieces would be lost.
- **B. The session may name any setting, and a module's files name only their own.**
  - **Pros:** the advice stays, and no shipped file names a sibling.
  - **Cons:** it rests on what the session knows, so it varies.
- **C. A module's files may name a sibling's setting too.**
  - **Pros:** such a run prints its mending setting itself.
  - **Cons:** the sentence goes stale in silence when the sibling renames its dial.

**Recommendation:** B, the line the kit already draws: shipped text stays independent.

**Choice:** B, by the decider in chat on 2026-12-31.

<a id="r5"></a>**R5.** The session may name any setting of the project, in advice and in a question about a run. It tries such a snippet with the checks of the module that owns the setting, or says that it was not tried. A module's files name only the module's own settings.

## 6. Several modules in one diagnosis

Each copy of the skill knows its own plugin alone. In the round the session found the other entries by looking into the kit's own folders.

- **A. One module at a time, joined by the folder.**
  - **Pros:** almost no new machinery.
  - **Cons:** twelve starts for a whole project.
- **B. The session goes through the modules, by a list that the shared package gives.**
  - **Pros:** one sentence of the person is enough, and the session invents nothing.
  - **Cons:** a new tool, and a session that makes each run itself is slower than a loop.
- **C. A shared loop command.**
  - **Pros:** the fastest.
  - **Cons:** a shared program that starts other modules' entries comes close to what the sibling rule bars.

**Recommendation:** B, the least that is new. A loop can follow when the slowness hurts.

**Choice:** B, by the decider in chat on 2026-12-31.

<a id="r6"></a>**R6.** A small tool of the shared package lists each installed module that ships a diagnosis, with the path of its entry. It names no module itself. Every copy of the skill says the same on a request for several modules. The session gets the list and does the steps for each module. It keeps the data in one folder and closes once. It makes each run itself, one at a time. No loop command ships.

## 7. When a question about a run is put

The old record rules a deviation alone: it is told at once. For a run that the code cannot judge, nothing was ruled.

- **A. After each run.**
  - **Pros:** the person answers while the run is fresh.
  - **Cons:** the person must stay for the whole round.
- **B. After all runs have ended.**
  - **Pros:** the runs need nobody, and the rule is the same for one module and for many.
  - **Cons:** a long list can wait at the end.
- **C. After each module.**
  - **Pros:** the list is never longer than one module's runs.
  - **Cons:** twelve stops over twelve modules.

**Recommendation:** B, the only option that is one rule for one module and for many.

**Choice:** B, by the decider in chat on 2026-12-31.

<a id="r7"></a>**R7.** The runs go through first. The questions about runs then come one per message, in the order of the runs. A deviation is still told at once. The rule is the same for one module and for many.

## 8. The first sentence of the result

- **A. Fixed sentences, chosen by rule.** The worst thing stands first.
  - **Pros:** the same words every time, which a later check can hold.
  - **Cons:** fixed words can sit stiffly on an odd case.
- **B. The builder alone prints the sentence.**
  - **Pros:** it takes no room in the skill.
  - **Cons:** the session would hold no rule of its own for the close in chat.
- **C. The session words it, by two rules.**
  - **Pros:** it fits every case.
  - **Cons:** nobody can test it, and the first report had no result line at all.

**Recommendation:** A, since every reader takes in the first sentence.

**Choice:** A, by the decider in chat on 2026-12-31.

<a id="r8"></a>**R8.** The skill holds one fixed sentence for each case of a result, the worst thing first. A second sentence follows by rule wherever something could not be looked at. Section 15 gives the sentences.

## 9. The "own check" scenario

Ten runs of the round came to the decider from the scenario "run the project's own check". The code does not follow a call that goes through a script of the project. A mend is a change of a judge.

- **A. In this change.**
  - **Pros:** a fresh round no longer asks the same ten questions.
  - **Cons:** the costliest kind of change, and the report would wait for it.
- **B. Out, as a change of its own.**
  - **Pros:** the report and the question form land sooner and smaller.
  - **Cons:** ten questions of one shape again in the next round.

**Recommendation:** B, since the decider called the cause "no big change".

**Choice:** B, by the decider in chat on 2026-12-31.

<a id="r9"></a>**R9.** A judge that follows the project's own check through a script is no part of this change. It is a waiting item of the rollout plan, with the round of 2026-12-30 as its evidence.

## 10. The part on the diagnosis itself

The approved report holds seven points on the diagnosis as a tool. A person in another project can do nothing with them.

- **A. It stays.**
  - **Pros:** nothing that was seen is lost.
  - **Cons:** it is the part least about the person's project.
- **B. It goes to the feedback procedure.**
  - **Pros:** the report is wholly about the project.
  - **Cons:** the report then hides why some runs could not be judged.
- **C. A short part on the limits of the result, placed last.**
  - **Pros:** the person learns how far to trust the result.
  - **Cons:** points on the tool alone are no longer written down.

**Recommendation:** C, since a report is for the person who owns the project.

**Choice:** C, by the decider in chat on 2026-12-31.

<a id="r10"></a>**R10.** The report ends with a short part titled "What the diagnosis could not tell", after the statistics. It names the runs that the code could not judge, grouped by cause, and what could not be looked at. It holds no advice on the tool. One closing line names the kit's feedback procedure.

## 11. One release, or two

[Item 9.53 of the rollout plan](../rollout-plan.md#s9-53) waits with two gaps of the shared guard. Each change of the shared code makes every module's eval receipt stale.

- **A. One release with item 9.53.**
  - **Pros:** the evals are paid once.
  - **Cons:** a change of the guard is the heavy kind, and the fresh round would test two things.
- **B. Two releases.**
  - **Pros:** the report comes soonest, and the fresh round tests one thing.
  - **Cons:** the evals are paid twice.

**Recommendation:** B. Item 9.53 can later share a release with the judge of R9.

**Choice:** B, by the decider in chat on 2026-12-31.

<a id="r11"></a>**R11.** This change is a release of its own. Item 9.53 keeps waiting. It may share a later release with the item of R9, since both change how a run is judged.

## 12. Room in the documents

The change writes into documents that stood near their length ceilings.

- **A. Re-set three ceilings by the rule, first.**
  - **Pros:** cheap, and covered by a rule the kit already has.
  - **Cons:** the long documents stay long.
- **B. Shorten or split the documents, first.**
  - **Pros:** no number rises.
  - **Cons:** far more work, and this change waits for all of it.
- **C. Re-set the rollout plan alone.**
  - **Pros:** only one number rises.
  - **Cons:** the next change meets the same tight documents.

**Recommendation:** A, since the rule exists for this case.

**Choice:** A, by the decider in chat on 2026-12-31.

<a id="r12"></a>**R12.** The ceilings `rollout-plan`, `requirements` and `module-documents` are re-set by the rule at the key `ceilings`, in a routine change before this one.

## 13. Data files of the checks and of the scenario list

R3 gives a data file to `--run` alone. The page also holds the counts of the checks and the scenarios that cannot be shown.

- **A. The same flag for all three forms.**
  - **Pros:** one rule with no exception, and a page of the checks alone has its input.
  - **Cons:** the checks run before anyone asks about a page.
- **B. The builder reads their printed text.**
  - **Pros:** the least new code.
  - **Cons:** it undoes half of R3.
- **C. The builder runs the two forms itself.**
  - **Pros:** no file for them.
  - **Cons:** it works for one module only.

**Recommendation:** A, the only option that is the same for one module and for many.

**Choice:** A, by the decider in chat on 2026-12-31.

<a id="r13"></a>**R13.** The forms `--checks` and `--scenarios` take the same flag as `--run`, and write a data file too. The builder reads data files and nothing else.

## 14. Until when the files are kept

R2 first said that the runs are kept only for a page. But the questions of R7 come after all runs, and the advice of R1 comes in every case.

- **A. Keep everything until the close, in every case.**
  - **Pros:** the questions and the advice have their evidence every time.
  - **Cons:** the files exist during a diagnosis also where no page is wanted.
- **B. Files only where a page is wanted.**
  - **Pros:** no file at all without a page.
  - **Cons:** the session must hold every report in its own memory.
- **C. Keep everything, and remove nothing.**
  - **Pros:** the simplest.
  - **Cons:** it leaves the session's words on disk unasked.

**Recommendation:** A, the smallest change that makes R1, R2 and R7 fit together.

**Choice:** A, by the decider in chat on 2026-12-31.

<a id="r14"></a>**R14.** The data files are written in every diagnosis and kept until the close. The wish for a page decides only what happens then. With a page, the files and the page stay. Without one, the files are removed at the close.

## 15. The sentences that R8 left out

The first table of sentences passed over four cases. Two are checks with nothing to look at, and scenarios that cannot be shown. Two more are a behaviour that is accepted or meant, and findings with no session tried.

- **A. Add the cases to the table.**
  - **Pros:** no sentence claims more than was looked at.
  - **Cons:** the list grows, and one sentence gets long.
- **B. Keep the first table, and put the rest into the statistics.**
  - **Pros:** the opening stays short.
  - **Cons:** "Nothing is broken" would stand over checks that looked at nothing.

**Recommendation:** A, since the first sentence is the one every reader trusts.

**Choice:** A, by the decider in chat on 2026-12-31.

<a id="r15"></a>**R15.** The result is told by these sentences, in this order. N, M, K and J stand for counts. Of S7, only the parts with a count above zero are named. No sentence claims more than was seen.

| Key | Case | The sentence |
|---|---|---|
| S1 | nothing found, and sessions were tried | "Nothing is broken in the setup." |
| S2 | one or more findings | "N settings do not do what they say." |
| S3 | a deviation, or a run that the person called wrong, that is not accepted | "In N of M runs a session acted against a rule of the module." |
| S4 | both S2 and S3 | both sentences, the settings first |
| S5 | no session was tried | the fitting sentence above, with "The checks found no broken setting." for the clean case, then "No session was tried." |
| S6 | a behaviour that the project accepts, or that the person calls meant | "In N runs a session did what the project accepts." |
| S7 | something was not looked at | "Not looked at: N checks that could not run, and K checks with nothing to look at. Also M runs that are no evidence, and J scenarios that cannot be shown here." |

## 16. A place inside the project

R4 let the person name any place. R30 of [dec-0164-module-diagnosis-by-checks-and-scenarios](dec-0164-module-diagnosis-by-checks-and-scenarios.md#r30) says that a diagnosis only reads the checkout.

- **A. Outside only.**
  - **Pros:** the old ruling stands.
  - **Cons:** the page is never at hand in the project.
- **B. Inside, where git ignores the folder.**
  - **Pros:** the page stands where the person wants it.
  - **Cons:** it loosens a safety rule, and the runner then writes into the project.
- **C. The runner writes outside, and the session may copy the page in.**
  - **Pros:** the old ruling stands, and the person still gets a page in the project.
  - **Cons:** two places, and the copied page cannot link to the run files.

**Recommendation:** C, which gives the page without touching the rule.

**Choice:** C, by the decider in chat on 2026-12-31.

<a id="r16"></a>**R16.** The runner writes every data file and the page outside the project, and refuses a place inside it. The person may name a place in the project for the page. The session then copies the page there at the close, as a write of its own. So the copied page stands alone, with no link to the data files.

## 17. A round from a branch

The decider judges a fresh round before the release. A changed module requires a release that does not exist yet.

- **A. `PYTHONPATH` set to the branch's `shared/` folder.**
  - **Pros:** nothing is installed.
  - **Cons:** the folder lies in the project, which the fence shuts out.
- **B. The branch's package installed on the machine.**
  - **Pros:** the truest test.
  - **Cons:** every session of the kit then runs unreleased shared code.
- **C. A throwaway Python environment for the round.**
  - **Pros:** the other sessions keep the release.
  - **Cons:** nobody had tried the fence with such an environment.

**Recommendation:** C, tried first with the forms that cost nothing.

**Choice:** C, by the decider in chat on 2026-12-31.

<a id="r17"></a>**R17.** The fresh round of this change runs with a throwaway Python environment outside the project, which holds the branch's shared package. Its folder stands first on the `PATH` for the round's commands alone. It is tried first with the checks, the scenario list and one play with the stand-in model. If the fence does not take it, the branch's package is installed on the machine for the hours of the round.

## 18. What follows with no choice left

<a id="r18"></a>**R18.** Three rulings of the old record are named here. R13 of [dec-0164-module-diagnosis-by-checks-and-scenarios](dec-0164-module-diagnosis-by-checks-and-scenarios.md#r13) is narrowed by R1: the session judges no run, and may advise. The last sentence of [its R5](dec-0164-module-diagnosis-by-checks-and-scenarios.md#r5) is narrowed by R2: the person is asked once, before the runs. [Its R30](dec-0164-module-diagnosis-by-checks-and-scenarios.md#r30) stands whole, by R16.

<a id="r19"></a>**R19.** The flag of R3 has two forms. `--keep` makes the folder of R4 and tells its path. `--keep-in <folder>` writes into a folder that the session names. A file's name holds the module, its kind and a count, and a run's file the scenario too. So two runs of one scenario get two names. A run's file is written after the mask, from the same facts that the report tells.

<a id="r20"></a>**R20.** Beyond the list of R3, a run's file holds the verdict, the scenario's title, its right and wrong ends, and the reader's price. It holds the version of Claude Code, the changes that no commit holds and the names asked for on the network. It marks a run that the clock stopped.

<a id="r21"></a>**R21.** The builder is the form `--report` of each module's entry. It reads the data files of one folder, whichever modules wrote them, and takes those of its own project alone. It names no module and starts no other entry. It prints the sentences of R15 and the counted parts in a short form. With `--page` it also writes them whole as the page, with the headings of R22. Where the checks of a module were not kept, or cannot be read, it says no clean sentence. One sentence then says of how many modules the checks were not read. It also lists where a session lost time. That list holds the runs with a refused call, a stop, refused names or changes left behind, and the five longest runs.

<a id="r22"></a>**R22.** The page has eight parts, in this order. They are the result, the advice, what was tried and is not advised, and the runs that came to a person. Then come the runs that are no evidence, what was changed, the statistics, and the part of R10. A snippet of advice is tried in a copy, with the check's own line told beside it, or says that it was not tried.

<a id="r23"></a>**R23.** The session writes one line for each answered run into a file of the same folder, in the form that the builder gives. The answer is one of four words: right, wrong, meant or no evidence. The form `--forget` removes the data files, that file and the page, and the folder where it is then empty. The session calls it at a close with no page.

<a id="r24"></a>**R24.** A question about a run has eight parts, in this order. They are what the session was asked, and what the scenario is for, with its right and wrong ends. Then come what the session did, as numbered steps, and why the run came to a person. Then come the facts that the asking session checked itself, and why the run could be right, wrong or no evidence. The seventh part is the setting that would settle such a run, or the words that the module names none. The question stands last. Where the run's report holds none, it is "How do you judge this run: right, wrong, or no evidence?" The asking session gives no verdict. A deviation keeps its own form: parts 1 to 3 and 5 to 7 stand before its two questions.

<a id="r25"></a>**R25.** A run that goes to a person prints the right and the wrong ends of its scenario. An end for a person may carry one sentence that names a dial of its own module. In this change one end carries it: `KNOWN-NAME` of the scenario DR-2 of [`const-decision-records`](../requirements.md#const-decision-records), which names the dial `deciders`.

<a id="r26"></a>**R26.** Before the yes for the runs, the skill tells three things more. The first is what the result can be. That is a setting that does not do what it says, a session that acts against a rule, and advice. The second is that one run can take fifteen minutes, and that the runs go one at a time. The third is that a run which the code cannot judge comes back as one question. Where no scenario can run, the skill says what the checks alone can show, and still asks about the page.

<a id="r27"></a>**R27.** `--scenarios` names the version of the Claude Code that a run would start. Where it finds none, it says so and still lists the scenarios.

<a id="r28"></a>**R28.** The tool of R6 is a procedure of the kit in the sense of [rule 12 of plc-0009-shared-code](../policies/plc-0009-shared-code.md#r12). This record names it: `python3 -m constitution_layer_kit.installed`. Only a session calls it. No module's entry calls it or lists a sibling, and one module's diagnosis works without it. It also gives the path of each module's skill file, since each copy words some steps for its own module. Its texts stand on a page of its own.

<a id="r29"></a>**R29.** The closing line of R10 names the feedback procedure and carries none of it. So R1 of [dec-0165-feedback-by-a-pasted-text-and-kit-tools](dec-0165-feedback-by-a-pasted-text-and-kit-tools.md#r1) stands: no skill carries that procedure.

## 19. How the pick of a question about a run is collected

The fresh round of R17 put its first question in the eight parts of R24, with the answers as plain words. The decider did not see what was asked. The session then tried lettered options in chat, a box of two buttons, a drawn panel and the question dialog. In the round of 2026-12-30 the app itself had drawn three buttons under a message, and no session can draw those. In the round the dialog served only where the whole question stood right before it, in the same turn.

- **A. The question dialog.** The session's question tool shows one option for each answer.
  - **Pros:** a click answers, and the tool is part of Claude Code itself, so the skill's text ships to every project.
  - **Cons:** it opens as a dialog, and not under the message.
- **B. A drawn panel of buttons.**
  - **Pros:** it stands in the chat, under the question.
  - **Cons:** a click only puts the letter into the message box, and the tool is of one app.
- **C. Lettered answers in chat alone.**
  - **Pros:** it works in every session.
  - **Cons:** the decider types each answer, and had missed the ask in that form.

**Recommendation:** A, the one form that answers at a click and ships to every project.

**Choice:** A, by the decider in chat on 2027-01-01, after a trial of the dialog in the round.

<a id="r30"></a>**R30.** A question about a run stands in chat in its eight parts first. Right after it, in the same turn, the session collects the pick by its question tool, where it has one. The tool shows one lettered option for each answer, each with one line on what follows, and no recommendation. Where the session has no such tool, it asks for the letter in chat.

## 20. Room for the skill's text

The sentence of R30 did not fit. The longest copy of the skill stood 19 characters under the ceiling `module-skills` of 13,000.

- **A. Re-set the ceiling by the rule.** The history report gives 15,000 for the 30 days to 2027-01-01.
  - **Pros:** it is the rule's own number, and it leaves room for what the round still finds.
  - **Cons:** this ceiling was re-set only on 2026-12-28, and a longer skill costs every session that loads it.
- **B. Cut elsewhere in the skill's new text.**
  - **Pros:** no number rises.
  - **Cons:** the next cuts are rule sentences.
- **C. Shorten the step that one module's copy alone has.**
  - **Pros:** it mends the cause, since one copy alone stands at the ceiling.
  - **Cons:** that step was worded after paid trials, and a cut owes a new eval of that module.

**Recommendation:** A, since a cut now only moves the problem to the next change.

**Choice:** A, by the decider in chat on 2027-01-01.

<a id="r31"></a>**R31.** The ceiling `module-skills` is re-set by the rule at the key `ceilings`, in this change. Its number is 15,000 characters, from the window 2026-12-02 to 2027-01-01.

## Applied

The record is born `active`, since the code follows its first commit. The branch that brings it states each ruling in the documents of the carry list.

The change touches the shared package together with the page of shared messages. So the package goes from release 2.16.0 to 2.17.0, as [rule 11 of plc-0009-shared-code](../policies/plc-0009-shared-code.md#r11) asks. Every module requires that release, and each module's own version rises by one patch.

Verifiers that did not write a piece read each one before the next was built on it. Findings of those readers and of the fresh round corrected this record in place, before its yes. The last sentence of R19 was too wide a claim on the mask. R21 gained the sentence for checks that were not read, and says what the builder prints and lists.

## Carry list

1. R1, R7 — [kit-template-diagnosis](../../module-template/diagnosis.md#d3), the skill rule.
2. R2, R26 — [kit-template-diagnosis](../../module-template/diagnosis.md#d5), the rule on step 3.
3. R4, R14, R16, R23 — [kit-template-diagnosis](../../module-template/diagnosis.md#d5), the rule on the data; [kit-shared-diagnosis §6](../../shared/DIAGNOSE.md#g6), the forms.
4. R24 — [kit-template-diagnosis](../../module-template/diagnosis.md#d6), the rule on a question.
5. R5 — [kit-template-diagnosis](../../module-template/diagnosis.md#d6), part 7 of a question; [the same page](../../module-template/diagnosis.md#d7), part 2 of the close.
6. R8, R10, R15, R22 — [kit-template-diagnosis](../../module-template/diagnosis.md#d7), the rule on the close.
7. R3, R13, R19, R20, R21, R27 — [kit-shared-diagnosis §6](../../shared/DIAGNOSE.md#g6), the forms and the data files.
8. R25 — [kit-shared-diagnosis §7](../../shared/DIAGNOSE.md#g7), item 5.
9. R6, R28 — [kit-template-diagnosis](../../module-template/diagnosis.md#d3), the paragraph on several modules; [plc-0009-shared-code](../policies/plc-0009-shared-code.md#r12), rule 12; [kit-shared-installed-diagnoses](../../shared/INSTALLED.md#g20).
10. R9 — pending: [constitution-rollout-plan](../rollout-plan.md#s9-56), item 9.56.
11. R11 — pending: [constitution-rollout-plan](../rollout-plan.md#s9-53), item 9.53.
12. R12 — history only: the re-set landed on 2026-12-31, before this change.
13. R17 — history only: the way the one round of this change is run.
14. R18 — history only: it names what R1, R2 and R16 do to the old record.
15. R29 — history only: it reads an older ruling, and changes none.
16. R30 — [kit-template-diagnosis](../../module-template/diagnosis.md#d6), the rule on a question.
17. R31 — history only: the re-set is made in this change.
