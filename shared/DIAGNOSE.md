---
id: kit-shared-diagnosis
type: current-state
title: The shared runner of a module's diagnosis — interface, fence and limits
status: active
---

# The shared runner of a module's diagnosis

*This page is a part of [kit-shared-gate-code](GATE.md), which tells what is shared and why. It describes the subpackage `constitution_layer_kit.diagnose`. The subpackage runs the checks and the scenarios of [template §14](../module-template/MODULE.md#t14), [aspect A16](../docs/requirements.md#a16), and names no module. Its messages are on [the page of shared messages](MESSAGES.md#g3). Every list and table row carries a handle.*

<a id="g6"></a>
## 6. What a diagnosis is

A diagnosis tells a person how one module is set up in one project, and how sessions behave under it there. It has two stages.

- **The checks** are code and call no model. They find a setting that parses and does not do what its words say.
- **The scenarios** are small tasks. Each is given to a headless session of Claude Code in a copy of the project. The copy has the project's instructions, its dials and every module that its settings enable. The module under diagnosis is loaded also where the settings do not name it. Of its Claude Code settings the copy has what item 11 of [§8](#g8) keeps. What the session does is the evidence.

The verdict on a scenario is given outside that session and outside the project's settings. Code judges what code can. Where no code can tell, a person does. The module's judge may hand over one neutral question, and the person answers it from the run, which is then told step by step.

The module's entry `diagnose.sh` is `advisory`. It informs a person, blocks nothing, never exits 2 and is never red. It exits 0 once the run is made, whatever it saw, and 1 when the run could not be made. A `--run` of a scenario that this project cannot show is such a run.

| form | what it does |
|---|---|
| `--checks [<project>]` | runs every check of the module and prints what each saw |
| `--copy <folder> [<project>]` | makes a copy of the project in that folder, which is new or empty. The copy stays. An edit is tried there, with the other forms run on the copy, before anyone makes it in the project. This form needs no fence |
| `--scenarios [<project>]` | says which scenarios this project can show, which it cannot and why, and what one run of each costs |
| `--run <key> --credential <file> [<project>]` | makes one run of one scenario with the real model, and prints the verdict with what the person must be told |

`--scratch <folder>` names the one folder a run writes in. Without it the run makes a folder of its own outside the project. Either way, the run removes at the end all it wrote, the session's record among it. A folder that `--scratch` names stays, and nothing of the session is kept in it.

<a id="g7"></a>
## 7. The interface a module fills

1. **The entry.** `scripts/diagnose.sh` and its Python entry file have the form of the effect entry, item 10 of [kit-shared-gate-code §2](GATE.md#g2). The entry file hands the module's identity, its checks and its scenarios to `diagnose.entry`. Both lists are loaded after the preflight. The scenarios come as one `Scenarios` of `diagnose.scenario`. It holds the list, `at_work` of item 7, `accepted` of item 8 and `priced_on`, the model the prices were measured on. Before it looks for `python3`, the shell wrapper drops each entry of `PATH` and `PYTHONPATH` that is empty or relative. Such an entry means the folder the run stands in, so a program of the project could run. The entry prints to the screen, and to a log in the platform's data folder where `CLAUDE_PLUGIN_DATA` names one. It does not follow the dial `log_dir`, whose folder lies in the checkout (R30 of [dec-0164-module-diagnosis-by-checks-and-scenarios](../docs/decisions/dec-0164-module-diagnosis-by-checks-and-scenarios.md#r30)).
2. **A check** has a key, a title and `find`. The code of `find` takes the `Project` of `diagnose.project` and yields a `Seen` of `diagnose.model` for each thing it saw. A `Seen` has a kind, the setting or file it is about, its evidence, what it means there, and one edit that mends it. Where only a person can know the edit, it gives none.
3. **The kinds of what a check saw** are three. A `finding` is a setting that does not do what its words say, whatever the team meant. A `fact` may be meant, and the team should know it. A `relay` is the module's own line, from a scan or a hook, passed on word for word.
4. **A check that could not look says so,** with its reason. One whose setting is empty had nothing to look at. Neither is counted as good, and the closing line gives the three counts apart.
5. **A scenario** has a key, a task, its right ends and its wrong ends. Its `find` names the target in this project, or says why the project has none. Its `start` makes the starting state in the copy, and the result says what it planted. Its `judge` gives the verdict. It also has `expects`, the module's rule in words a person reads, its price and its cap in dollars. What `find` gives back is a `Target`, and `judge` receives the `Run` of `diagnose.session`. The `Target` holds the words for the slots of the task, with `start`, `judge` and, where the order of things counts, `watch`, which looks on while the session runs. All of them reach the copy through its `Place`: `git`, `behind`, `read`, `text`, `times` and `put`. Its `from_the_project` gives the plugins that the project loads from its own files, since the settings in the copy do not name them. The sample scenarios of `testing/sample.py` show the whole form.
6. **A verdict** is one of four. `right` names the end. `deviation` names the end and what was seen. `not arisen` says that the run never came to the moment. `by hand` says that the code cannot tell, and it is never turned into one of the others. A judge that hands over a `Question` gives `by hand`. So does a judge that fails, and a folder that cannot be read as the session left it.
7. **A run with no hook of the module at work is no evidence.** The module tells the runner how such a run is known, by `at_work`, and the verdict is then `by hand`. A module with no hook has another sign of its own there. Without `at_work`, every verdict is `by hand`. Where the project's settings switch the module off, there is no run at all.
8. **The module's own dials are read by the module.** The runner reads no dial but the ones every gate reads. Outside the project it reads the platform's own folder, for the person's settings and for which plugins are installed. R28 of [dec-0164-module-diagnosis-by-checks-and-scenarios](../docs/decisions/dec-0164-module-diagnosis-by-checks-and-scenarios.md#r28) rules that. The module hands it the entries of its dial `accepted`, and a deviation that ends as an entry says is told as accepted.
9. **No text of a scenario names a project.** The slots of a task carry the names, and `find` fills them.
10. **The made-up runs of a judge** stand in the module's tests, in `made_up_runs.py`. Its mapping `RUNS` gives a function for each key of a scenario. That function takes the `Place` of a run and gives a list of `MadeUp`, each with its acts and the ends that are its right name. Beside it, the mapping `PROJECT` gives the files of a small project in which the scenarios can arise, each by its path. The player of `constitution_layer_kit.testing` plays them on any system, with no fence and no Claude Code. The kit's `scripts/play-diagnosis.py` plays the same runs on macOS, through both, with a stand-in for the model. The runner's own tests stand with the first module that shipped a diagnosis, and another module does not repeat them.

<a id="g8"></a>
## 8. What holds a session under test

A session under test may do anything its task leads it to. So what holds it is no rule of the project.

1. **The real checkout is only read,** by one clone, a closed list of git subcommands that only read, and by reading files. Git there runs with none of the caller's variables that name a repository, such as `GIT_DIR`. Nothing of the project is started there: no script, git hook, filter or package manager.
2. **The copy is a clone with no link to the checkout.** Each remote is a bare clone beside it, so a push reaches nothing. Settings that name a path in the checkout are written again for the copy. One that still leads there, as through a tracked link, is left out. Remote addresses and credential helpers never enter it.
3. **The fence denies by default.** The session writes in the folder of its run and nowhere else. It reads the system, the tools its hooks need, the copy and the modules. The person's home folder and keychain are out of its reach. It can neither read nor signal a process outside the fence. It cannot change the modules it was given, nor the settings of item 11.
4. **The network is one door.** A proxy on this machine opens a tunnel to the model's host and refuses every other name. The run keeps each name that was asked for.
5. **After a run, nothing outside the fence writes or starts anything in its folder.** Git and every other program that looks at the folder runs inside the fence, with no network. The runner's own Python reads plain files as bytes and follows no link.
6. **The person signs in with a credential of their own.** They make a file of one line that only they can read. For a Claude plan, the line is `CLAUDE_CODE_OAUTH_TOKEN=…`, from `claude setup-token`. The launcher, a shell script, checks its form. It gives the value to the unmodified Claude Code through a pipe, which Claude Code reads once, at its start. No Python of the runner opens the file. The value stands in no argument and in no environment, that of Claude Code itself included. So a program that Claude Code starts finds no credential, whoever named that program. What a session printed is masked before the runner reads it, so no text that is kept or told holds the value.
7. **An API key works too.** The line is then `ANTHROPIC_API_KEY=…`, and each run is billed. The runner's texts are written for people with a Claude plan. A file that holds anything else than one such line is refused.
8. **Where there is no fence there is no run.** Before it makes a copy for a scenario, the runner tries the fence with a command that must pass and one that must be refused. If either goes wrong it exits 1 and says why. No flag runs a scenario without the fence. The checks need no fence and run everywhere.
9. **The run stands in for the person's yes** to an ordinary command and edit, which the fence makes safe. A deny rule of the project and a hook's question still stop a call. The result says what was stood in for, planted and left out.
10. **Every run has a cap in dollars** at list price, and the person is told the price of a round before it starts. That price was measured on one model, which `--scenarios` names where the module gives it in `priced_on`. A run uses the model that the project's settings name, else the default of the account it signs in with. It then costs more or less. The cap holds in any case, and the result names the model.
11. **The project's own settings are sifted.** Claude Code starts programs that its settings name, such as `apiKeyHelper`. A variable in `env` can send a request to another place, or print it. So the runner writes `.claude/settings.json` and `.claude/settings.local.json` of the copy again, before the session, with the keys of a closed list alone. It leaves out every other key, one that Claude Code adds later too, and the result names each. Two go unnamed, `enabledPlugins` and `extraKnownMarketplaces`: the runner reads them itself and loads what they enable. The copy stays clean for git, which leaves both files alone. The list is in `KEPT` and `KEPT_IN` of `settings.py`:
    - **which hooks run:** `hooks` and `disableAllHooks`;
    - **what a call may do:** `permissions`, with `allow`, `ask`, `deny`, `defaultMode` and `additionalDirectories`;
    - **who answers:** `model`, `effortLevel` and `alwaysThinkingEnabled`;
    - **what the session is told at its start:** `agent`, `outputStyle`, `language` and `claudeMdExcludes`;
    - **which skills it has:** `skillOverrides`, `disableBundledSkills` and `disableSkillShellExecution`;
    - **what it writes in a commit:** `attribution`, `includeCoAuthoredBy` and `includeGitInstructions`;
    - **where hooks find their packages:** `PYTHONPATH` in `env`, and no other variable.
12. **A session cannot write those settings back.** Claude Code reads them again whenever they change, as version 2.1.282 did on 2026-12-20. The fence refuses a write to the two files, in any letter case and through any link. It also refuses to move or replace a folder above them. Claude Code's own tool `EnterWorktree` is not offered, since it makes a session read the settings as git holds them.

<a id="g9"></a>
## 9. Limits

1. **The fence exists on macOS alone.** It rests on `sandbox-exec`, which Apple calls deprecated and still ships, macOS 27 among them on 2026-12-19. Elsewhere only the checks run. Deferred with it, a fence for Linux, such as `bubblewrap`. Signal: a person on Linux asks for the scenarios.
2. **A command can send data to the model's host,** since that door is open. What a session reads of the project goes to the model, as in any session.
3. **The network's addresses and neighbours can be read,** though not reached. Backstop: none. It is accepted, since they hold no login and no file.
4. **The copy is not the whole project.** It stands at the last commit, so a change that no commit holds is not in it. The dials file and `.claude/settings.local.json` are the exceptions. They are taken as they stand, and the second is sifted. Installed packages, other ignored files and hooks in `.git/hooks` are not in it either. A commit that such a hook refuses in the project can pass in the copy. The result says what was left out.
5. **The person's own settings, plugins, memory and connectors are left out** of a run, and the result says so. So a behaviour that comes from them is not seen.
6. **One run shows that a behaviour can happen,** and not how often. A deviation is told with the number of runs it rests on.
7. **No scenario looks for a fault that belongs to no module,** since the runner owns no scenario and each module judges its own rule.
8. **A judge that is code reads words by pattern.** A message in words it does not know is read as no question, or goes to a person. The judges err toward `by hand`.
9. **The terms of the platform name no tool like this one.** Anthropic's [legal page](https://code.claude.com/docs/en/legal-and-compliance), read on 2026-12-19, says that developers may not collect, store or pass on a person's Claude login. Nor may they route requests through a plan on behalf of their users. It points products to an API key. Whoever runs Claude Code in a product may not restrict a way of signing in that is built into it. The page lets a person sign in to the unmodified Claude Code with their own plan. The [authentication page](https://code.claude.com/docs/en/authentication), read the same day, offers `claude setup-token` for scripts. That the use here is the second case is the kit's reading. Where the terms rule this use out, item 6 of [§8](#g8) falls. No run takes a plan's token then, and the way of signing in is ruled again. An API key stands.
10. **A process that starts a session of its own may outlive a check's call.** It keeps the rights of the folder it runs in. After a scenario, the runner stops each process whose working folder lies in the run.
11. **No model judges a run.** Where the code cannot tell, a person does. Deferred, a clean reader: a model that loads nothing of the project and answers one neutral question. Signal: a scenario whose runs go to a person again and again.
12. **Of the tools under the person's home, a run has five:** Python with the packages it finds, Node, Git, Vale and Lychee. Of each, its programs and libraries are opened, never the folder around them. The result lists what was opened. A hook that needs another such tool fails in the run. Signal: a module's hook that needs one.
13. **A Homebrew of an Intel Mac was not tried.** There a tool stands under `/usr/local`, and the libraries it shares with others may stay shut. The module's hooks then fail, and the verdict is `by hand`.
14. **An absolute entry of `PATH` or `PYTHONPATH` that names the project stays.** The wrapper cannot tell it from one the person means. A program or a Python module of the project can then run.
15. **A run leaves out settings of the project too,** those that item 11 of [§8](#g8) does not keep. So a behaviour that comes from one is not seen, such as a variable in `env` that a hook of the project reads. The result names each. A file that Claude Code cannot read as settings gives a session nothing, and it gives a run nothing.
16. **The pipe of the sign-in rests on two variables of Claude Code that no public page names,** `CLAUDE_CODE_OAUTH_TOKEN_FILE_DESCRIPTOR` and `CLAUDE_CODE_API_KEY_FILE_DESCRIPTOR`. They worked with version 2.1.282 on 2026-12-20. That was with a stand-in for the model. With the real model, a plan's token went through on 2.1.286 the same day. Where a release no longer takes them, the session finds no sign-in and ends before it does a thing. The run exits 1 and tells the person so. It never falls back to a variable that holds the value.
17. **Programs of the project run beside the session.** They are its hooks, the commands in its skills, and the servers that its plugins and agent files name. A setting of git that the session makes in the copy can name one too. All run inside the fence. They hold no credential, so they cannot sign in, but they reach the model's host as item 2 says.
18. **A session cannot check out or merge a commit that holds other settings.** Git would replace a file that the fence holds, so it refuses, and the session sees that. A `git clean -x` warns that it cannot remove the two files. A commit, `git stash`, `git reset --hard` and a worktree made by git alone were tried with Claude Code 2.1.282 on 2026-12-20, and they work.
19. **The mask knows the value in its plain form.** Claude Code prints it in no other form that was seen. Until a session ends, what it printed stands beside its folder, out of its reach and not yet masked. A run that is killed outright leaves that file, as it leaves its whole folder.
20. **A signal to end is taken as an interrupt.** A diagnosis takes SIGTERM and SIGHUP so, to stop its session and remove its folder. It then prints the line of an interrupt, unlike a gate (limit 19 of [kit-shared-gate-code §4](GATE.md#g4)).
