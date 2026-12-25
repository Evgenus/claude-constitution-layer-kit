---
id: dec-0170-install-in-any-work-tree-belongs-to-the-project
type: task-record
title: An install made in any work tree of the repository belongs to the project
status: inactive
stakes: process
decider: Eugene Chernyshov
---

# An install made in any work tree of the repository belongs to the project

## Context

The shared package reads `claude plugin list --json` to learn which plugins a project has enabled. The list ties an install of project scope to a folder, its `projectPath`. The reader kept such an entry only where that folder was the top folder of the run.

In a git worktree the top folder is the worktree's own. The list still names the folder where the install was made, which is mostly the main checkout. So in a worktree the reader dropped every such plugin. This was seen on 2026-12-25, on Claude Code 2.1.286, in a worktree of a consumer project. The Claude desktop app makes a worktree for a session, so this is a common place to work in.

Three places held the comparison:

- **The shared entry.** `enabled_plugins` in `effect.py` serves `python3 -m constitution_layer_kit.effect`. In a worktree it printed that 0 plugins were enabled, and exited 0.
- **The feedback tools.** `counts` and `gates` use the same reader. In a worktree they took 0 plugins, printed no `BROKEN` line and exited 0.
- **The switched-off rule.** `ways.py` held a second copy, for the rule of a module's own effect report that counts whether its plugin is switched off. In a worktree the report printed the shared note `U7.1` and did not count the moment.

R20 of [dec-0167-feedback-text-mended-and-write-ignores-letter-case](dec-0167-feedback-text-mended-and-write-ignores-letter-case.md#r20) had accepted this as a limit of the feedback tools. It had the session warn the developer.

The session first proved the defect. It built a scratch repository with one linked work tree inside it and one outside. A stand-in `claude` printed two installs for the main folder. These are the plugins each entry took, before this change:

| run in | the shared entry | `counts` | `gates` |
|---|---|---|---|
| the main folder | 2 | 2 | 2 |
| a folder below the top | 0 | 2 | 2 |
| a work tree inside the main folder | 0 | 0 | 0 |
| a work tree outside it | 0 | 0 | 0 |

The session then asked the real program, in a scratch project with a scratch configuration folder and a scratch marketplace:

- **Every record is listed.** The list prints every install, whatever folder it is asked in.
- **The folder is where the install was made.** An install made inside a worktree records the worktree's own folder.
- **`enabled` follows the folder asked in.** It was true in a worktree whose checkout holds the project's settings file, and false in one without it. It was false in a folder below the top. It was true in an unrelated repository whose settings enable the same plugin.

The documentation agrees, as read on 2026-12-25. The [plugins reference](https://code.claude.com/docs/en/plugins/cli-reference.md) calls `enabled` "Whether the plugin is enabled in your merged settings". It calls `projectPath` the project that the install belongs to. The [page on worktrees](https://code.claude.com/docs/en/worktrees.md) says that plugins installed at project scope from the main checkout also load in a worktree of the same repository. They load there when the settings file of the worktree enables them.

One thing stayed open. No page says whether an install loads in an unrelated folder whose settings enable its plugin. Two probes with headless sessions and no login showed nothing, in the main folder too. So they prove nothing.

Git 2.56 was asked too. `git rev-parse --git-common-dir` named one folder for a main checkout and each of its linked work trees. That held for a submodule, a separate git folder and a bare repository. Git does not name the main work tree in every case. For a submodule and for a separate git folder, the first entry of `git worktree list` is the git folder itself. So is the folder above the shared git folder.

The diagnosis has a reader of its own for the install records. It already takes the main checkout beside the folder of the run. This change leaves it as it is.

## 1. Which installs are the project's

- **A. The same repository, asked of git.** An entry is the project's where its folder is the top of a work tree that shares the git folder of the run's repository. One function serves every place.
  - **Pros:** it follows the documentation's words; an install is found from the main folder and from a worktree; nothing about git is modelled.
  - **Cons:** one git call for each folder the list names, other projects' folders included; a folder that is gone is dropped as before.
- **B. The main checkout only.** An entry is also kept where its folder is the folder above the shared git folder, as the diagnosis does.
  - **Pros:** no git call in another project's folder; the smallest change.
  - **Cons:** it misses an install made inside a worktree; it models git, and is wrong for a submodule and a separate git folder.
- **C. No filter.** Every entry that the program calls enabled is taken.
  - **Pros:** it is the simplest; it equals the documented meaning of `enabled`.
  - **Cons:** it takes a plugin installed only for another project; the documentation suggests that such a plugin does not load, and that stayed open.

The session recommended A. It is the one option that follows what the program documents and asks git. The decider picked A in chat on 2026-12-25, in the words "A: same repository".

<a id="r1"></a>**R1.** An entry of the plugin list that names a folder is the project's in two cases. In one, that folder is the folder of the run. In the other, it is the top of a work tree of the repository the run stands in. The main checkout and every linked work tree are such work trees. An entry that names no folder is taken as before. A plugin may have entries for several work trees. One folder then stands for the project, and the plugin is taken once. That folder is the folder of the run where the plugin has an entry for it, else the first the list names. It is picked before any look at whether an entry is enabled.

<a id="r2"></a>**R2.** Git is asked, and nothing about git is worked out. Two work trees are of one repository where `git rev-parse --git-common-dir` names one folder for both. A folder is the top of its work tree where `git rev-parse --show-toplevel` names it. For this answer the shared package looks for no main work tree.

<a id="r3"></a>**R3.** The question in the folder of the run keeps the variables that name a repository to git, such as `GIT_DIR`. They name the project there. The question in a folder that the list names drops them all. With `GIT_DIR` set, as git sets it for a commit hook, git would otherwise answer for the run's repository in every folder. Neither question has a clock, since no hook asks them.

<a id="r4"></a>**R4.** One function of the shared package gives this answer, `work_trees_of` in `repository.py`. One more, `installed_here` in `effect.py`, picks the entries of the list by it. The shared entry, `counts`, `gates` and the switched-off rule all use that one. No second copy of this comparison of an install's folder stands in the package's effect code.

<a id="r5"></a>**R5.** These limits are accepted. A folder that is gone is not taken, and neither is one that nobody may enter. A folder inside a work tree that is not its top is not taken. So an install made in a work tree that was removed since is not found. A run in the folder of a bare repository takes no other folder's install. Neither does a run on a git older than 2.31, which does not know the question. A folder written in another letter case or Unicode form than git gives is not taken. The folder of the run itself is taken without a question, so the answer stands where git is absent.

<a id="r6"></a>**R6.** This reverses one sentence of R20 of [dec-0167-feedback-text-mended-and-write-ignores-letter-case](dec-0167-feedback-text-mended-and-write-ignores-letter-case.md#r20). That sentence accepted that in a worktree `counts` and `gates` take no plugin tied to the main folder. The rest of that ruling stands, with the session's words as R8 below gives them. R3 above also narrows R2 of [dec-0141-scratch-calls-drop-repository-variables](dec-0141-scratch-calls-drop-repository-variables.md#r2). That ruling had every git call outside a scratch repository keep the caller's variables. The question in a folder that the list names is now one more call that drops them.

## 2. Which sessions a report counts

A report keeps a session only where one of its working folders is at or under the top folder of the run. So a run in a worktree counts no session of the main folder. A run in the main folder counts a worktree's sessions only where the worktree lies inside it.

The program keeps the transcripts of each folder's sessions in a folder of their own. The scratch runs showed one such folder for the main folder, one for each work tree and one for a folder below the top. The feedback text passes the one folder of its own session to `counts`. So in the feedback procedure the transcripts folder limits the count, and this filter does not. The filter decides only where a person passes a wider folder by hand.

- **A. Leave it, and state the limit.** The filter stays. The pages say what is still true after section 1.
  - **Pros:** the modules' effect reports count as before; no machinery for a failure that no project has reported; the change stays small.
  - **Cons:** a run in a worktree with a wider folder still misses the sessions of the main folder and of other worktrees.
- **B. Widen it to the same repository.** A session is kept where one of its working folders lies in any work tree of the run's repository.
  - **Pros:** one meaning of the project for plugins and for sessions; a wider folder then gives the whole project from any work tree.
  - **Cons:** every module's effect report counts differently; a removed work tree's sessions are still missed; the feedback procedure gains nothing.

The session recommended A, since B changes the modules' reports and does not mend the feedback procedure. The decider picked A in chat on 2026-12-25, in the words "A: leave it". The session named one more change: let the feedback procedure read the transcripts folders of all work trees. This record rules nothing on it.

<a id="r7"></a>**R7.** The session filter stays as it is. A report keeps a session only where one of its working folders is at or under the top folder of the run.

<a id="r8"></a>**R8.** In a git worktree, the session of the feedback text tells the developer that `counts` reads only the sessions of that worktree. It then asks whether to go on there, or to start again in the main folder. These words replace "read almost nothing there" in R20 of [dec-0167-feedback-text-mended-and-write-ignores-letter-case](dec-0167-feedback-text-mended-and-write-ignores-letter-case.md#r20).

## 3. The versions

<a id="r9"></a>**R9.** This change raises the version of the shared package. It changes the page of the shared gate code with the code, so every module requires the new release, and each module's version rises. The decider was told this cost with the options of section 1. The commit that raises the versions names their numbers.

## Applied

Two commits of this record's branch applied R1 to R8 before the commit that created the record:

- **The code.** `work_trees_of` in `repository.py`, used by `enabled_plugins` in `effect.py` and by the switched-off rule in `ways.py`.
- **The tests.** The tests of `counts` in `shared/tests/` run in the main checkout, in two linked work trees and in a folder below the top. They run plain and under `GIT_DIR`. The shared item 203 holds the same for the shared entry, and the new item 208 for the switched-off rule. The cases that take an install of another work tree were red on the code before the change, and both items were. The cases that guard what did not change pass on both. Six changes made to `work_trees_of` on a scratch copy each failed a test.
- **The pages.** The pages of the shared gate code, of the shared items and of the feedback procedure. Step 0 of the instruction text follows them.

A later commit of the same branch raised the versions, as R9 says. The shared package went to 2.14.0. The number 2.13.0 was passed over, since three open pull requests held it on their branches.

A separate verifier then read the three commits and gave eleven findings. One more commit mended them, and with them this record, before its yes:

- **One plugin, two installs.** A plugin installed in the main checkout and in a linked work tree passed twice. The three sentences of R1 before its last came from this finding, and `installed_here` with them.
- **The tests.** The test of `gates` ran one way only, and now runs both ways, plain and under `GIT_DIR`. New tests hold the plugin installed twice, a git that does not know the question, and an install that names no folder.
- **The clock.** The question to git had a clock that no test reached. It has none now, as no git call of a scan has, since no hook asks it.
- **The limits.** R5 gained the bare repository and the old git.
- **The texts.** The page of the shared gate code said which calls drop the variables that name a repository, and left this one out. Two comments in `repository.py` did the same.

The carry audit then read the branch at its commit `6036f15d`. Ten readers read the 98 older records that cite a file of this change. One reader read this record, and one answered eight questions from the pages alone. Its fix commit made the pages say what only the code had said, and corrected this record in place, before its yes:

- **The older ruling.** R6 now names the ruling of the earlier record that R3 narrows.
- **The pick.** The shared entry now picks the folder that stands for a plugin before it looks at `enabled`. The switched-off rule already did. The last sentence of R1 says so.
- **The wording.** R2 and R4 claimed more than this change does, since the diagnosis keeps a reader of its own. R3 gained the missing clock, and R5 the letter case.

A confirming reader then read that fix commit. One more commit corrected a count of sentences in this section and four wordings in the pages.

## Carry list

1. R1 — The row of the effect report in [section 1](../../shared/GATE.md#g1) and limit 17 in [section 4](../../shared/GATE.md#g4) of the page of the shared gate code. Item [p1](../../shared/FEEDBACK.md#p1) of the page of the feedback procedure. The function `enabled_plugins` of [shared/constitution_layer_kit/effect.py](../../shared/constitution_layer_kit/effect.py).
2. R2, R3, R5 — Limit 17 in [section 4](../../shared/GATE.md#g4) of the page of the shared gate code. The function `work_trees_of` of [shared/constitution_layer_kit/repository.py](../../shared/constitution_layer_kit/repository.py).
3. R4 — Item 11 in [section 2](../../shared/GATE.md#g2) of the page of the shared gate code. The function `installed_here` of [shared/constitution_layer_kit/effect.py](../../shared/constitution_layer_kit/effect.py) and the function `_plugin_entries` of [shared/constitution_layer_kit/ways.py](../../shared/constitution_layer_kit/ways.py).
4. R6 — history only: the naming of the sentence that this reverses, and of the ruling that R3 narrows.
5. R7 — The row of the effect report in [section 1](../../shared/GATE.md#g1) and limit 17 in [section 4](../../shared/GATE.md#g4) of the page of the shared gate code. Item [x14](../../shared/FEEDBACK.md#x14) of the page of the feedback procedure.
6. R8 — Items [t2](../../shared/FEEDBACK.md#t2) and [x14](../../shared/FEEDBACK.md#x14) of the page of the feedback procedure. Step 0 of the instruction text gives the words to the session.
7. R9 — [Rule 11](../policies/plc-0009-shared-code.md#r11) of the policy of the shared code, on which change raises the versions. History only: that the decider was told the cost, and that the commit names the numbers.
