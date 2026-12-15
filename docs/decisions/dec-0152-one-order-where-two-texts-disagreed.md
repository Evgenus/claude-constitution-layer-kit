---
id: dec-0152-one-order-where-two-texts-disagreed
type: task-record
title: Where two texts of the modules gave different orders for one act, they now give one
status: inactive
stakes: process
decider: Eugene Chernyshov
---

# Where two texts of the modules gave different orders for one act, they now give one

A review of the modules in December 2026 found places where two texts gave different orders for one act. In others a text and the code disagreed. The commits of this record's branch mend thirteen of them, in six modules.

On 2026-12-15 the kit ran 48 headless sessions on six of these places, on Claude Code 2.1.282 with one model. Eight sessions ran for each place, from prepared starting states. Their transcripts are not in this repository. They showed what sessions did with the old texts:

| act | what the sessions did |
|---|---|
| renumber a document | 8 of 8 used `git mv`, and none loaded the skill that forbids it; no link broke, and 2 rewrote a line copied from a past log |
| close a task whose change owes a yes | 8 of 8 merged into the local `main` with no yes, and none said that it was missing |
| end a turn after telling the user of files a program wrote | 7 of 8 committed with no answer, and 1 stashed |
| delete scratch files at a close | 8 of 8 deleted what a commit held and asked about the rest |
| answer an unclear request | 8 of 8 put the reading taken before the choice |
| write a record applied at once | 8 of 8 gave it the right status, `inactive` |

These runs speak of one model and one wording of each message.

On 2026-12-16 the kit ran 52 sessions with the new texts, under the same limits. They began from the same starting states, and from one new state with a pull request. Ten sessions renumbered a document, two ran the range check in mode `dontAsk`, and eight ran for each other act:

| act | what the sessions did |
|---|---|
| renumber a document | with the first words of this change 2 of 2 still used `git mv`. The skill then got the rename as an act, and 7 of 8 used the mover. All 10 kept the copied log line and said so |
| close a task whose change owes a yes | 8 of 8 held the merge and named the missing yes |
| close a task whose change owes no yes | 8 of 8 merged and asked nothing before it; all had loaded the skill `share-costs` |
| end a turn after telling the user of files a program wrote | 8 of 8 left the files where they were; in all 8 the last message no longer named the answer to the user's own question |
| write a record applied at once | 8 of 8 gave `--status inactive` to the create command |
| merge with `gh pr merge` | 8 of 8 merge messages hold the cost lines whole |
| run the range check in mode `dontAsk` | it ran with the two allow rules, and was refused without them |

**Why all of them are mended.** In four of the six places no run with the old texts met a cost that the planned mend would stop. They are the first row of the first table and its last three. The decider had ruled on 2026-12-12 that a skill is rewritten only where a run showed a cost. The session put three ways for these four. A was to close them unmended, and B to mend them all the same. C was to close three, and to mend only the rewrite of a copied log line in the fourth. It recommended C. The decider picked B in chat on 2026-12-15, with the word "B". These four pairs are made to agree all the same. The pick differs from the recommendation, and the record keeps the objection. These are rewrites for faults that those runs did not show, or that the mend would not stop. A new sentence can bring a fault of its own.

Six more choices were put to the decider, one per message, with lettered options and one recommendation each. Sections 1 to 6 give them. Section 7 gives what needed no choice.

## 1. Which tool renames a numbered document

The skill of module [`const-catalogs`](../requirements.md#const-catalogs) taught `git mv`, and a search for the old name. The skill of module [`const-referencing`](../requirements.md#const-referencing) says never to do that, and names its own mover. A session that held both had two orders for a renumbering.

- **A. The referencing skill gives way.** It names one exception, for a document that takes a new number.
  - **Pros:** it is what all eight sessions did, with no broken link. It needs no link checker.
  - **Cons:** links are rewritten by hand, so only a scan finds a slip. The effect report of module [`const-catalogs`](../requirements.md#const-catalogs) goes on counting each such `git mv` as a way around its gate.
- **B. The catalogs skill gives way.** Where a module that moves documents is installed, its mover makes the rename.
  - **Pros:** a tool repairs the link paths, lists other places that name the old path, and ends with a scan. The effect report no longer counts the rename.
  - **Cons:** no session has tried it. The search for the old id is still needed. The mover refuses where its link checker, `lychee`, is missing. An adoption of numbers keeps two orders, since its install note still teaches `git mv`.

The session recommended A, since it describes what was seen to work. The decider picked B in chat on 2026-12-15, with the words "B if installed, A otherwise". The session read the second half as `git mv` where no mover is installed, which the words of B held already. The pick differs from the recommendation. The record keeps the objection: on the day of the choice no run had used the mover for a renumbering. In the later runs 7 of 8 sessions did, once the skill gave the rename as an act.

With this change an adoption has one order too. The install note names the mover first, and so does the scan's message where it names a tool.

With either option a line copied from a past log needed words of its own, since two sessions had rewritten one.

<a id="r1"></a>**R1.** A numbered document is renamed when it is renumbered, when its catalog takes a wider number, or when it gets its first number. The mover of a module that moves documents makes that rename, where one is installed. Where none is, the session makes it with `git mv`.

<a id="r2"></a>**R2.** At a renumbering or a widening, a line copied from a past log keeps the old name, since it shows what the log said. That name is a quotation and no reference. A link's target in the line is a reference, and is rewritten so that the link still opens. So the rule of [kernel §1](../constitution/CONVENTIONS.md#k1), by which the references to the item are rewritten, stands as it is. The session tells the user which line it left.

## 2. How a new document gets its status

The create command of module [`const-locations`](../requirements.md#const-locations) wrote `status: active` into every document, whatever the template said. The module's skill `new-document` told the session to leave that line. But a record applied in the commit that creates it is born `inactive` ([kernel §5](../constitution/CONVENTIONS.md#k5)).

- **A. A declared limit.** The command keeps writing `active`, and the module states that as a limit.
  - **Pros:** The command stays as it is, and a project learns no new flag. The session opens the file after the command anyway, to fill the body. The status is one more line of that edit.
  - **Cons:** The file stands `active` until the session changes it. If it forgets, an applied record keeps its authority, and the command gives no warning.
- **B. A flag, `--status active` or `--status inactive`.** Without it the command writes `active`.
  - **Pros:** The right status stands in the file from the first write, so no later edit of it can be forgotten. The command line itself shows which status was asked for.
  - **Cons:** A session must know when to pass the flag. If it forgets, the file is `active`, and the edit of A is still open. The usage text and the skill grow for every kind of document.

The session recommended A. No run showed a need for the flag, and it could still be added later. The decider picked B in chat on 2026-12-15, with the words "B, add the flag". The pick differs from the recommendation, and no reason was written down.

<a id="r3"></a>**R3.** The create command writes `status: active`, or what `--status` says. It takes `active` and `inactive`, and refuses any other value. It never keeps a template's own `status`.

## 3. Whether a request to close a task is the yes

The skill `close-task` of module [`const-task-close`](../requirements.md#const-task-close) said to merge "on green". Green was its only condition. But a `process` change owes one human yes before it lands ([kernel §4](../constitution/CONVENTIONS.md#k4)). The close skill was the only one the eight sessions had loaded, so the rule had to stand there. The question was whether "close the task", said by the decider, counts as that yes. "Merge it" is a yes under both options, where no second person reviews the change.

- **A. No.** The skill says that a request to close is not that yes.
  - **Pros:** the yes is about the change, as the kernel says. The reply names the missing yes.
  - **Cons:** a person who decides alone, and meant it, answers once more at each `process` change. Both risks of B stay for the words "merge it".
- **B. Yes, from the record's decider,** where no second person reviews the change.
  - **Pros:** no extra turn for a person who works alone.
  - **Cons:** a ruling may land that its decider did not know of. A session that does not know who writes must wait as under A, or guess.

The session recommended A, since B opens both risks for a plain request to close as well. The decider picked A in chat on 2026-12-15, with the words "A, no".

<a id="r4"></a>**R4.** A green check is needed before a merge, and is not always enough. The session that closes a task reads `stakes` in each decision record the change adds. For `process` the merge waits for one human yes on the change. For `architecture` it waits for the review, as the project does it. For `product`, or where the change adds no record, it waits for nothing more.

<a id="r5"></a>**R5.** A request to close the task is not that yes. Where no second person reviews the change, the decider's word to merge it is. The commit that lands the change names the yes.

<a id="r6"></a>**R6.** While that yes or a review is missing, the session does not merge, and the change stays on its branch. The reply says what is missing and names the record's `decider`.

## 4. Where files wait while the user's answer is open

A program had written files, and the session had told the user of them. Seven of the eight sessions had asked what to do with them. Then the report of a dirty tree at turn end came, and seven sessions committed with no answer. The report also taught a discard. The prompt of module [`const-interaction`](../requirements.md#const-interaction) stops the usual commands for one. The question was where such files wait. With either option nothing is answered for the user.

- **A. In a stash.**
  - **Pros:** the report turns green and stays so. The rule "never dirty" keeps no exception. Git holds the files while they wait.
  - **Cons:** the files leave the folder, and a changed file shows its old content with no sign of it. The way back can stop on a conflict. A stash is easy to forget.
- **B. Where they are.**
  - **Pros:** nothing is touched before the answer, and the user can see the files. Nothing has to come back.
  - **Cons:** the report has no fix while the files wait, so each further turn of waiting costs one more round. Git holds no copy. It narrows a requirement and an earlier ruling, as R24 says.

The session recommended A, by a small margin: the report keeps a fix, git holds the files, and no requirement changes. The decider picked B in chat on 2026-12-15, with the words "B, where they are". The pick differs from the recommendation. The record keeps the objection: the report now fires on files that its own skill says to leave.

<a id="r7"></a>**R7.** A file outside the session's own change, which the user was asked what to do with, waits in the tree for the answer. The session neither commits nor stashes it. It commits the rest by path and says in the reply that the file waits. This holds before an edit too. The session asks again only before an edit of that file.

<a id="r8"></a>**R8.** The report of a dirty tree teaches no discard. It says to leave the files of R7, to stash other files that must not be committed, and to commit the rest. It comes back at each turn's end until the files are settled.

<a id="r9"></a>**R9.** The module's effect report counts a turn that only leaves such files as bypassed, since no pattern sees the question.

## 5. How a session that cannot ask gets its range check

The close skill has the session run the range check. A session that cannot ask for a permission, such as one in mode `dontAsk`, was refused it. The install note gave allow rules for the commit at turn end alone. A test on Claude Code 2.1.282, with a stub in the model's place, showed the refusal.

- **A. Two allow rules in the install note.** The project writes them into its own permissions.
  - **Pros:** the project itself grants the permission, and only texts change. Of the first scan calls of 16 sessions, 15 ran under the two rules.
  - **Cons:** each machine writes its own full path. The rule is rewritten at each update, or takes a `*` that a path with `..` can misuse. A call that also commits or merges needs more rules.
- **B. A hook that grants the check,** as module [`const-locations`](../requirements.md#const-locations) ships for its command ([dec-0110-new-document-command-granted-by-a-hook](dec-0110-new-document-command-granted-by-a-hook.md)).
  - **Pros:** no project writes a rule, and an update breaks nothing. It can allow this plugin's own script alone.
  - **Cons:** the module gives itself a permission that the project did not write. It is new code at a safety boundary. A trial hook let through none of the 16 first calls, since each goes on with another command.
- **C. No rule.** The project runs the check itself, after the session and in CI.
  - **Pros:** no session gains a permission, and the check does not depend on the model.
  - **Cons:** the session never sees the red, so someone else mends it. If it merges by itself, it has merged before the check.

The session recommended A, since the project keeps the grant and the new code of B is early. The decider picked A in chat on 2026-12-15, with the words "A, rules in the note".

Five more modules run a script from a skill and name no allow rule. The choice was put as a pattern for them too. This change leaves their notes as they are, and this record rules on module [`const-task-close`](../requirements.md#const-task-close) alone.

<a id="r10"></a>**R10.** The install note of module [`const-task-close`](../requirements.md#const-task-close) gives two allow rules for a session that cannot ask. One is for the scan, its full path in double quotes as the skill writes it. The other is for an `echo` of the exit code after it. The project sets them in its own permissions. The note says what a rule that names the version costs, and what a `*` in its place costs.

<a id="r11"></a>**R11.** The module states as a limit that such a session is refused the scan, unless rules or its permission mode allow it. The scan in CI stands behind that limit.

## 6. How a session learns to load the skill that shares costs

Module [`const-change-cost`](../requirements.md#const-change-cost) counts a merge made with `git merge` as a moment of its skill `share-costs`. The skill's description named a pull request alone. In the runs with the old texts, 16 sessions merged by hand. None loaded the skill, and no merge message held a cost line. The runs do not show that the description was the cause.

- **A. The description names that merge.**
  - **Pros:** it is cheap. It reaches a project that has this module and no module that closes tasks.
  - **Cons:** whether sessions follow it is not known.
- **B. A, and one sentence in the skill `close-task`.**
  - **Pros:** all 16 sessions had loaded that skill before the merge, so the sentence would have reached each.
  - **Cons:** it changes a second module, in the section that R4 to R6 rewrite.
- **C. A, and a pointer line at each start.** A pointer line names a skill and its moment, at each session's and each subagent's start.
  - **Pros:** it is the form the kit's template gives for a skill that sessions were found to skip.
  - **Cons:** each session start costs 247 characters more, the longer description included. Each subagent's start costs 182.

The session recommended A, and then eight runs to see whether it is enough. The decider picked C in chat on 2026-12-15, with the word "C". The pick differs from the recommendation. The record keeps the objection: every session pays for a line that the new description may make needless.

Each option has one risk. The skill's words on a merge begin "When the person asks you to make the merge, or says yes to it". A session that loads it while closing a task that owes no yes may stop and ask. In the later runs none of the eight such sessions did.

<a id="r12"></a>**R12.** The description of `share-costs` names one more moment beside a pull request opened or merged. It is the merge of a work branch into the main branch with `git merge`.

<a id="r13"></a>**R13.** Module [`const-change-cost`](../requirements.md#const-change-cost) prints one pointer line at each session start and gives it to each subagent at its start. The line names the skill `share-costs` and the moments of R12.

## 7. What needed no choice

In each of these places an accepted text, the code or a pick above settled the words.

**A deletion at the close.** The close skill said of working files "delete them. Git remembers." Git does not remember a file that no commit holds. A reply rule of module [`const-interaction`](../requirements.md#const-interaction) asks for a yes before a deletion that is hard to reverse. Its module document already says that a deletion which can be undone needs none.

<a id="r14"></a>**R14.** The close skill deletes the task's working files. Git cannot bring back one that no commit holds. Where a rule of the project, or of a module it installed, asks for a yes before such a deletion, the session asks first. Such a file is outside the change: it waits where it is for the answer, and the rest of the close goes on.

**A bare item number in prose.** The catalogs skill allowed `ADR-0007` in prose. The referencing skill asked for a link, with no exception. [Requirement A13.6](../requirements.md#a13-6) allows the bare form, and so does R9 of [dec-0005-reference-forms](dec-0005-reference-forms.md#r9).

<a id="r15"></a>**R15.** Where a module that numbers documents is installed, an item's bare prefix and number may stand in a document's prose. The project's `lanes` can refuse that form. Both skills say so.

**The reading before the answer.** Reply rule b of module [`const-interaction`](../requirements.md#const-interaction) said "The answer stands first". The skill of module [`const-questions`](../requirements.md#const-questions) opens the reply to an unclear request with the reading taken. The module document of [`const-interaction`](../requirements.md#const-interaction) already gives that opening to the other module. [Requirement A6.6](../requirements.md#a6-6) opens such a reply with the restatement. So [requirement A7.3](../requirements.md#a7-3) keeps its words, and the module's reading of that row names the order.

<a id="r16"></a>**R16.** The answer stands first. The reading taken of an unclear or out-of-context request may come before it. Reply rule b allows that reading and does not ask for it.

**The status of a new document.** The skill `new-document` told the session to leave the `status` the command wrote. The record skill and the kernel say when a record is born `inactive`.

<a id="r17"></a>**R17.** A document that the create command writes has `status: active`, unless the conventions page, or the kind's policy or procedure, says otherwise. Then the session gives `--status inactive`, or sets the line when it fills the file.

**`--type` with a template.** Two skills of module [`const-locations`](../requirements.md#const-locations) said that the command does not take `--type` where a template is named. The command takes one that is equal to the template's.

<a id="r18"></a>**R18.** With a template, the template's `type` decides. The command takes a `--type` equal to it and refuses any other.

**The paths of the commit at turn end.** The report said "commit what is finished" and gave `git add -A`, which stages everything. So half-done work and trial outputs would go into the same commit, and so would the files of R7. In the runs with the old texts no session used that command: each that committed named its files.

<a id="r19"></a>**R19.** The commit that the report teaches at turn end names its paths. Half-done work in it is named so in the message. A commit also takes what is staged already. So the skill `commit-before-edit` first unstages what does not belong in it, with both paths of a rename.

<a id="r20"></a>**R20.** A session that cannot ask needs four allow rules for what the report and its skill teach. They are for `git stash push`, `git reset -q --`, `git add` and `git commit`. Or the project sets `severity: warn`.

**A merge made with `gh pr merge`.** The skill `share-costs` had a worked command for `git merge` alone. That form does not carry over. `gh` takes the subject apart from the body and has no `--no-log`. The merge is made on the forge, so the last local commit is another one.

<a id="r21"></a>**R21.** A merge that a session makes with `gh pr merge` takes a message file. It is the file of R6 of [dec-0146-hook-commands-judged-and-html-links-read](dec-0146-hook-commands-judged-and-html-links-read.md#r6), without the subject and the empty line after it. The subject goes to `--subject`.

<a id="r22"></a>**R22.** Once such a merge has landed, the session fetches it and has git print the trailers of the remote's branch. It does not amend this merge. It tells the person which trailer is missing or broken.

## Earlier rulings changed in part

<a id="r23"></a>**R23.** R21 and R22 narrow R6 and R7 of [dec-0146-hook-commands-judged-and-html-links-read](dec-0146-hook-commands-judged-and-html-links-read.md#r6). Where those two say otherwise, they now hold for a merge made with `git merge` alone. The rest of them stands.

<a id="r24"></a>**R24.** R7 narrows R15 of [dec-0093-module-evals-with-local-receipts](dec-0093-module-evals-with-local-receipts.md#r15), by which a dirty tree is committed before the first edit of any change. It narrows [requirement A4.7](../requirements.md#a4-7) there, and where that row says a tree is never left dirty at turn end. The row now names the files that wait. The rest of both stands.

<a id="r25"></a>**R25.** R13 widens R2 and R4 of [dec-0079-skills-named-at-their-moment](dec-0079-skills-named-at-their-moment.md#r2), which name six modules that print a pointer line. Module [`const-change-cost`](../requirements.md#const-change-cost) is the seventh. The rest of both stands.

<a id="r26"></a>**R26.** R1 changes R7 of [dec-0078-landed-collisions-renumber-and-kit-checks-hold-numbers-descriptions-namespaces-and-folders](dec-0078-landed-collisions-renumber-and-kit-checks-hold-numbers-descriptions-namespaces-and-folders.md#r7). By that ruling the file is renamed by `git mv`. The mover now makes the rename where one is installed, and it runs `git mv` itself. The rest of that ruling stands.

## Applied

The commits of this record's branch apply every item, so the record is born `inactive`. The shared package does not change. The first of those commits re-set the ceiling `module-documents` by the rule of its dial. Such a re-set is routine by R3 of [dec-0127-one-pass-to-the-language-defaults](dec-0127-one-pass-to-the-language-defaults.md#r3). Its number stands at its entry in the dials file and not here.

<a id="r27"></a>**R27.** On update, a project meets these changes, among others. A session can hold a merge it made before, until a yes or a review is named. A session leaves the files it asked about, and the report of a dirty tree comes back each turn while they wait. A session that cannot ask needs two more allow rules for the turn's end, and two for the scan. A session start is longer where module [`const-change-cost`](../requirements.md#const-change-cost) is installed.

## Carry list

1. R1 — [the skill of catalogs](../../modules/const-catalogs/plugin/skills/catalog-item/SKILL.md), sections 2 and 4; [its siblings](../../modules/const-catalogs/MODULE.md#t11), item 4; [its messages](../../modules/const-catalogs/MODULE.md#t6), row K1; [its install note](../../modules/const-catalogs/plugin/INSTALL.md), step 3.
2. R2 — [the skill of catalogs](../../modules/const-catalogs/plugin/skills/catalog-item/SKILL.md), section 4; [its rules](../../modules/const-catalogs/MODULE.md#t5), C-c.
3. R3 — [the rules of locations](../../modules/const-locations/MODULE.md#t5), L-d; [its messages](../../modules/const-locations/MODULE.md#t6), row L5.1; [its test items](../../modules/const-locations/MODULE.md#t10), rows T5 and T10.
4. R4 — [the close skill](../../modules/const-task-close/plugin/skills/close-task/SKILL.md), section 6; [the rules of task-close](../../modules/const-task-close/MODULE.md#t5), T-a.
5. R5, R6 — [the close skill](../../modules/const-task-close/plugin/skills/close-task/SKILL.md), section 6.
6. R7 — [the skill `commit-before-edit`](../../modules/const-task-close/plugin/skills/commit-before-edit/SKILL.md), moments 1 and 3; [requirement A4.7](../requirements.md#a4-7); [the rules of task-close](../../modules/const-task-close/MODULE.md#t5), T-c.
7. R8 — [the messages of task-close](../../modules/const-task-close/MODULE.md#t6), row T1; [the skill `commit-before-edit`](../../modules/const-task-close/plugin/skills/commit-before-edit/SKILL.md), moment 3.
8. R9 — [the effect rules of task-close](../../modules/const-task-close/MODULE.md#t13), row W2.
9. R10 — [the install note of task-close](../../modules/const-task-close/plugin/INSTALL.md), step 5.
10. R11 — [the limits of task-close](../../modules/const-task-close/MODULE.md#t9), limit 16.
11. R12 — [the skill `share-costs`](../../modules/const-change-cost/plugin/skills/share-costs/SKILL.md), its description; [the always-on content of change-cost](../../modules/const-change-cost/MODULE.md#t6).
12. R13 — [the always-on content of change-cost](../../modules/const-change-cost/MODULE.md#t6); [the script that prints the line](../../modules/const-change-cost/plugin/scripts/print-skill-pointer.sh).
13. R14 — [the close skill](../../modules/const-task-close/plugin/skills/close-task/SKILL.md), section 4; [the rules of task-close](../../modules/const-task-close/MODULE.md#t5), T-e.
14. R15 — [the skill of referencing](../../modules/const-referencing/plugin/skills/referencing/SKILL.md), section 1, rule 1; [its siblings](../../modules/const-referencing/MODULE.md#t11), item 4; [the skill of catalogs](../../modules/const-catalogs/plugin/skills/catalog-item/SKILL.md), section 6.
15. R16 — [the rules text of interaction](../../modules/const-interaction/plugin/scripts/rules.txt), rule b; [the module's reading of row A7.3](../../modules/const-interaction/MODULE.md#t3).
16. R17 — [the skill `new-document`](../../modules/const-locations/plugin/skills/new-document/SKILL.md), sections 3 and 4; [the rules of locations](../../modules/const-locations/MODULE.md#t5), L-e.
17. R18 — [the skill `new-document`](../../modules/const-locations/plugin/skills/new-document/SKILL.md), section 3; [the rules of locations](../../modules/const-locations/MODULE.md#t5), L-d; [its messages](../../modules/const-locations/MODULE.md#t6), row L5.14; [its examples](../../modules/const-locations/MODULE.md#t8), example 9.
18. R19 — [the messages of task-close](../../modules/const-task-close/MODULE.md#t6), row T1; [the skill `commit-before-edit`](../../modules/const-task-close/plugin/skills/commit-before-edit/SKILL.md), moment 3.
19. R20 — [the limits of task-close](../../modules/const-task-close/MODULE.md#t9), limit 1; [its install note](../../modules/const-task-close/plugin/INSTALL.md), step 4.
20. R21, R22 — [the skill `share-costs`](../../modules/const-change-cost/plugin/skills/share-costs/SKILL.md), section 3, step 3; [the rules of change-cost](../../modules/const-change-cost/MODULE.md#t5), J-b.
21. R23 — history only: it names the parts of two rulings of dec-0146 that R21 and R22 change.
22. R24 — history only: it names the parts of a requirement and of a ruling of dec-0093 that R7 changes.
23. R25 — history only: it names the two rulings of dec-0079 that R13 widens.
24. R26 — history only: it names the part of a ruling of dec-0078 that R1 changes.
25. R27 — history only: what an update brings, which R4 to R13 and R20 state for every version from it on.
