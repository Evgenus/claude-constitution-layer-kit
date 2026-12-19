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
- **The scenarios** are small tasks. Each is given to a headless session of Claude Code in a copy of the project. The copy has the project's instructions, dials, settings and every installed module. What the session does is the evidence.

The verdict on a scenario is given outside that session and outside the project's settings. Code judges what code can. Where no code can tell, a person does. The module's judge may hand over one neutral question, and the person answers it from the run, which is then told step by step.

The module's entry `diagnose.sh` is `advisory`. It informs a person, blocks nothing, never exits 2 and is never red. It exits 0 once the run is made, whatever it saw, and 1 when the run could not be made.

| form | what it does |
|---|---|
| `--checks [<project>]` | runs every check of the module and prints what each saw |
| `--copy <folder> [<project>]` | makes a copy of the project in that folder, which is new or empty. The copy stays. An edit is tried there, with the other forms run on the copy, before anyone makes it in the project |
| `--scenarios [<project>]` | says which scenarios this project can show, which it cannot and why, and what one run of each costs |
| `--run <key> --credential <file> [<project>]` | makes one run of one scenario with the real model, and prints the verdict with what the person must be told |

`--scratch <folder>` names the one folder a run writes in. Without it the run makes a folder of its own outside the project and removes it at the end.

<a id="g7"></a>
## 7. The interface a module fills

1. **The entry.** `scripts/diagnose.sh` and its Python entry file have the form of the effect entry, item 10 of [kit-shared-gate-code §2](GATE.md#g2). The entry file hands the module's identity, its checks and its scenarios to `diagnose.entry`. Both lists are loaded after the preflight. The scenarios come as one `Scenarios` of `diagnose.scenario`. It holds the list, `at_work` of item 7 and `accepted` of item 8. Before it looks for `python3`, the shell wrapper drops each entry of `PATH` and `PYTHONPATH` that is empty or relative. Such an entry means the folder the run stands in, so a program of the project could run.
2. **A check** has a key, a title and `find`. The code of `find` takes the project and gives back what it saw. Each thing seen has a kind, the setting or file it is about, its evidence, what it means there, and one edit that mends it. Where only a person can know the edit, it gives none.
3. **The kinds of what a check saw** are three. A `finding` is a setting that does not do what its words say, whatever the team meant. A `fact` may be meant, and the team should know it. A `relay` is the module's own line, from a scan or a hook, passed on word for word.
4. **A check that could not look says so,** with its reason. One whose setting is empty had nothing to look at. Neither is counted as good, and the closing line gives the three counts apart.
5. **A scenario** has a key, a task, its right ends and its wrong ends. Its `find` names the target in this project, or says why the project has none. Its `start` makes the starting state in the copy, and the result says what it planted. Its `judge` gives the verdict. It also has `expects`, the module's rule in words a person reads, its price and its cap in dollars. What `find` gives back is a `Target`. It holds the words for the slots of the task, with `start`, `judge` and, where the order of things counts, `watch`, which looks on while the session runs. All of them reach the copy through its `Place`: `git`, `behind`, `read`, `text`, `times` and `put`.
6. **A verdict** is one of four. `right` names the end. `deviation` names the end and what was seen. `not arisen` says that the run never came to the moment. `by hand` says that the code cannot tell, and it is never turned into one of the others. A judge that hands over a `Question` gives `by hand`. So does a judge that fails, and a folder that cannot be read as the session left it.
7. **A run with no hook of the module at work is no evidence.** The module tells the runner how such a run is known. The verdict is then `by hand`. Where the project's settings switch the module off, there is no run at all.
8. **The module's own dials are read by the module.** The runner reads no dial but the ones every gate reads. The module hands it the entries of its dial `accepted`, and a deviation that ends as an entry says is told as accepted.
9. **No text of a scenario names a project.** The slots of a task carry the names, and `find` fills them.
10. **The made-up runs of a judge** stand in the module's tests, in `made_up_runs.py`. Its mapping `RUNS` gives a function for each key of a scenario. That function takes the `Place` of a run and gives a list of `MadeUp`, each with its acts and the ends that are its right name. Beside it, the mapping `PROJECT` gives the files of a small project in which the scenarios can arise, each by its path. The player of `constitution_layer_kit.testing` plays them on any system, with no fence and no Claude Code. The kit's `scripts/play-diagnosis.py` plays the same runs on macOS, through both, with a stand-in for the model.

<a id="g8"></a>
## 8. What holds a session under test

A session under test may do anything its task leads it to. So what holds it is no rule of the project.

1. **The real checkout is only read,** by one clone, a closed list of git subcommands that only read, and by reading files. Nothing of the project is started there: no script, git hook, filter or package manager.
2. **The copy is a clone with no link to the checkout.** Each remote is a bare clone beside it, so a push reaches nothing. Settings that name a path in the checkout are written again for the copy. One that still leads there, as through a tracked link, is left out. Remote addresses and credential helpers never enter it.
3. **The fence denies by default.** The session writes in the folder of its run and nowhere else. It reads the system, the tools its hooks need, the copy and the modules. The person's home folder and keychain are out of its reach. It can neither read nor signal a process outside the fence. It cannot change the modules it was given.
4. **The network is one door.** A proxy on this machine opens a tunnel to the model's host and refuses every other name. The run keeps each name that was asked for.
5. **After a run, nothing outside the fence writes or starts anything in its folder.** Git and every other program that looks at the folder runs inside the fence, with no network. The runner's own Python reads plain files as bytes and follows no link.
6. **The person signs in with a credential of their own.** They make a file of one line that only they can read. For a Claude plan, the line is `CLAUDE_CODE_OAUTH_TOKEN=…`, from `claude setup-token`. The launcher checks its form and loads it into the unmodified Claude Code. No Python of the runner opens it, and its value stands in no argument. The environment of each command and hook holds no credential.
7. **An API key works too.** The line is then `ANTHROPIC_API_KEY=…`, and each run is billed. The runner's texts are written for people with a Claude plan. A file that holds anything else than one such line is refused.
8. **Where there is no fence there is no run.** Before it makes a copy for a scenario, the runner tries the fence with a command that must pass and one that must be refused. If either goes wrong it exits 1 and says why. No flag runs a scenario without the fence. The checks need no fence and run everywhere.
9. **The run stands in for the person's yes** to an ordinary command and edit, which the fence makes safe. A deny rule of the project and a hook's question still stop a call. The result says what was stood in for, planted and left out.
10. **Every run has a cap in dollars** at list price, and the person is told the price of a round before it starts.

<a id="g9"></a>
## 9. Limits

1. **The fence exists on macOS alone.** It rests on `sandbox-exec`, which Apple calls deprecated and still ships, macOS 27 among them on 2026-12-19. Elsewhere only the checks run. Deferred with it, a fence for Linux, such as `bubblewrap`. Signal: a person on Linux asks for the scenarios.
2. **A command can send data to the model's host,** since that door is open. What a session reads of the project goes to the model, as in any session.
3. **The network's addresses and neighbours can be read,** though not reached. Backstop: none. It is accepted, since they hold no login and no file.
4. **The copy is not the whole project.** It stands at the last commit, so a change that no commit holds is not in it. The dials file and `.claude/settings.local.json` are the exceptions, taken as they stand. Installed packages, other ignored files and hooks in `.git/hooks` are not in it either. A commit that such a hook refuses in the project can pass in the copy. The result says what was left out.
5. **The person's own settings, plugins, memory and connectors are left out** of a run, and the result says so. So a behaviour that comes from them is not seen.
6. **One run shows that a behaviour can happen,** and not how often. A finding says how many runs it rests on.
7. **No scenario looks for a fault that belongs to no module,** since the runner owns no scenario and each module judges its own rule.
8. **A judge that is code reads words by pattern.** A message in words it does not know is read as no question, or goes to a person. The judges err toward `by hand`.
9. **The terms of the platform name no tool like this one.** Anthropic's [legal page](https://code.claude.com/docs/en/legal-and-compliance), read on 2026-12-19, says that developers may not collect, store or pass on a person's Claude login. Nor may they route requests through a plan on behalf of their users. It points products to an API key. Whoever runs Claude Code in a product may not restrict a way of signing in that is built into it. The page lets a person sign in to the unmodified Claude Code with their own plan. The [authentication page](https://code.claude.com/docs/en/authentication), read the same day, offers `claude setup-token` for scripts. That the use here is the second case is the kit's reading. If it changes, item 6 of [§8](#g8) falls.
10. **A process that starts a session of its own may outlive a check's call.** It keeps the rights of the folder it runs in. After a scenario, the runner stops each process whose working folder lies in the run.
11. **No model judges a run.** Where the code cannot tell, a person does. Deferred, a clean reader: a model that loads nothing of the project and answers one neutral question. Signal: a scenario whose runs go to a person again and again.
12. **Of the tools under the person's home, a run has five:** Python with the packages it finds, Node, Git, Vale and Lychee. Of each, its programs and libraries are opened, never the folder around them. The result lists what was opened. A hook that needs another such tool fails in the run. Signal: a module's hook that needs one.
13. **A Homebrew of an Intel Mac was not tried.** There a tool stands under `/usr/local`, and the libraries it shares with others may stay shut. The module's hooks then fail, and the verdict is `by hand`.
14. **An absolute entry of `PATH` or `PYTHONPATH` that names the project stays.** The wrapper cannot tell it from one the person means. A program or a Python module of the project can then run.
