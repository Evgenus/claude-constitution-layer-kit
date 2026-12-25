---
id: kit-shared-feedback
type: current-state
title: The feedback tools — a procedure of the kit as a whole, its tools, its file, its texts and its limits
status: active
---

# The feedback tools

*The feedback procedure of the kit, which no module calls. Its code is the subpackage `constitution_layer_kit/feedback/` of the shared package. This page is its specification and the one home of every text of its texts file, `texts.py`. Its sections start at `g10`. Every list item and table row carries a handle.*

<a id="g10"></a>
## What the procedure is, and why it stands in the package

The shared package holds two kinds of code. The first is the code that the two conditions of [rule 2 of plc-0009-shared-code](../docs/policies/plc-0009-shared-code.md#r2) admit, which [kit-shared-gate-code](GATE.md#g1) describes. The second is a procedure of the kit as a whole, which those conditions do not admit. Such a procedure is admitted only by a decision record that names it. The feedback tools are one such procedure (R8 of [dec-0165-feedback-by-a-pasted-text-and-kit-tools](../docs/decisions/dec-0165-feedback-by-a-pasted-text-and-kit-tools.md#r8)). [Rule 12 of plc-0009-shared-code](../docs/policies/plc-0009-shared-code.md#r12) states the kind.

The procedure is an instruction text and six tools. A developer of a project that uses the kit starts it. They paste the text into a fresh session in that project. No command, skill, agent or plugin carries the procedure. The session then runs the tools one at a time, asks the developer questions, and writes one feedback file with the developer.

No code of the tools opens a network connection, and no tool sends the file anywhere. The developer reads the file and decides alone whether it leaves the project.

No tool changes a tracked file, a branch, a setting or the index. The feedback file is the one file a tool leaves in the project. A run of `write` killed at the wrong moment can leave its temporary file beside it. This page is the tools' specification, since they have no rows in [the requirements matrix](../docs/requirements.md).

<a id="g11"></a>
## The entry and the six tools

Every tool runs through one entry, `python3 -m constitution_layer_kit.feedback <tool>`. The first argument names the tool, and the rest go to the tool. `--help`, `-h` or no argument prints the usage `K1` and exits 0. With a first argument that names no tool, the entry could not run: `K2` and exit 1. No module calls the entry.

The exit codes are the same for every tool: 0 done, 1 could not run, 2 refused or found. Only the two gate tools, `write` and `check`, exit 2. The kinds are declared under [law 5 of CLAUDE.md](../CLAUDE.md#law-5).

| tool | flags | reads | prints | exits | kind |
|---|---|---|---|---|---|
| `text` | none but `--help` | the package's own data file `text.md` | the version line `K10`, then the instruction text as written | 0 printed; 1 an argument it does not take, `K12` | advisory: it informs and blocks nothing |
| `counts` | `--since <YYYY-MM-DD>`, `--transcripts <dir>`, `--plugins <prefix>` | the plugin list of `claude plugin list --json`, and what each plugin's effect report prints | the headline `K20`, then each plugin's kept lines and counts of withheld lines | 0 counted; 1 could not run | advisory: it reports counts and never exits 2 |
| `gates` | `--plugins <prefix>` | the same plugin list, and what each check prints in its scan | the headline `K30`, then one line per check | 0 run; 1 could not run | advisory: it reports exit codes and counts and never exits 2 |
| `tasks` | `--since <YYYY-MM-DD>`, `--limit <n>` | git alone | the first line `K40`, then one line per task | 0 listed, or no task in the period; 1 could not run | advisory: the list is for the session's eyes and blocks nothing |
| `write` | `--file <path>`, `--section <name>`, both needed; the text on standard input | git, about the target's own folder, and the old file | the done line `K50` | 0 written; 2 refused; 1 could not run | gate: its refusals are deterministic, and each teaches its fix |
| `check` | `--file <path>` | the feedback file, and the project's words from git | the green line `K60`, or one finding per hit and a closing line | 0 no hit; 2 a hit; 1 could not run | gate: its findings are deterministic, and each teaches its fix |

<a id="a1"></a>**How `tasks` reads the history.** It takes the main branch in this order: what `refs/remotes/origin/HEAD` points at, else a local `main`, else `master`, else the current `HEAD`. A task is one commit of that branch's first-parent line, newest first. A merge is one task, with the commits it brought in and the files that differ from its first parent. Any other commit is one commit with the files it changed. A task's date is the committer's own day, and `--since` takes that day or later. `--limit` takes a whole number from 1 to 100, and is 10 when not given. In a shallow clone, the note `K70` follows the first line where a task is listed. Git reads the oldest commit there as the first one.

Each flag is given once. Its value stands after a space or after `=`. `--help` or `-h` prints the tool's usage and exits 0. `text`, `tasks`, `write` and `check` take it wherever it stands. `counts` and `gates` read their arguments in order, so with an argument they cannot use before `--help`, they could not run.

The entry does three things for every tool:

1. <a id="e1"></a>**One identity scope.** The tool runs inside a scope of the shared code's identity, with the namespace `feedback`. The shared texts a tool can meet name that identity. So for `write` and `check` a missing git is the shared line `C3` with the name `feedback`, as [the page of shared messages](MESSAGES.md#g3) writes it. The tools read no dials file.
2. <a id="e2"></a>**Two git settings.** For the length of the tool the entry sets `GIT_NO_LAZY_FETCH=1` and `GIT_OPTIONAL_LOCKS=0`, each one only where the caller has not set it. Every git call and every program the tool starts inherits both. In a partial clone a git call that only reads would download the objects it lacks and write them. With git 2.45 or later, the first setting makes git fail there instead. An older git ignores it and still downloads. The second keeps a reading call from refreshing the index. The entry removes what it set when the tool ends.
3. <a id="e3"></a>**The last catch.** An exception that no tool planned for, and that is no exit and no interrupt, ends in `K4` and then `K3`, with exit 1. `K4` names the tool and the exception's type. It never prints the exception's message, since that can hold a path of the project. No traceback is printed. An interrupt prints the shared line [`C12.15`](MESSAGES.md#g3) and ends the process by the interrupt, as every entry of the package does. After any tool that exits 1 the entry prints `K3`.

<a id="g12"></a>
## The instruction text

The text ships as package data, the file `text.md` beside the tools. The package reads it once, when `texts.py` is imported, so that a package built without it fails at once. The tool `text` prints the version line `K10` first, then the text. So the text and the tools are of one release. The feedback file says which release made it (R2 of [dec-0165-feedback-by-a-pasted-text-and-kit-tools](../docs/decisions/dec-0165-feedback-by-a-pasted-text-and-kit-tools.md#r2)).

In short, the text asks the session for the following:

1. <a id="t1"></a>**Five rules.** Change nothing, send nothing, and keep the project out of the file. Write no other file, inside the project or outside it, so a command's output goes on through a pipe. Ask one question at a time, in the chat message itself, with no question tool and no list of ready answers. That holds also where a skill of the kit asks for another shape of question. The developer may answer several questions in one message, or skip all that are left. Take a step that fails as a finding.
2. <a id="t2"></a>**Agree on the run.** First check by git whether the session runs in a git worktree of the project. In one, tell the developer that `counts` reads only the sessions of that worktree there, as [limit 14](#g17) says. Then ask whether to go on there, or to start again in the main folder. After that, ask for the period, for leave to read the transcripts, and for the file's place. The section `run` also says whether the session ran in a git worktree. For the transcripts the session works out the folder's name and asks one yes-or-no question. It does not list or open that folder before the yes.
3. <a id="t3"></a>**Collect.** Write what is installed, then the output of `counts` and of `gates` as printed. The text asks for these things there:
   - **The version of Claude Code.** `claude --version` names the command-line program. Where the transcripts may be read, the session also looks in the newest one. That is the newest in their folder itself, not in a folder inside it. It takes the last record there that has a `version` field. The session writes both versions when they differ, and says that the second came from a transcript. Where the transcripts may not be read, the session's own version stays unknown.
   - **The plugins.** If the list names no enabled `const-` plugin, the session writes that, notes it for the section `not-read`, and does not look for enabled plugins another way. It also notes there that a tool took 0 plugins, as [limit 13](#g17) says.
   - **The dials.** The session writes a dial's name. It writes the value only where that is a number, `true`, `false` or one of the kit's own words. It never writes a path, a pattern or a name of the project.
   - **One run, through a pipe.** A pipe sends the output of `counts` and of `gates` into its section. The session does not run a tool a second time just to read its output. `write` takes an empty section and says it is done. So a failed tool shows in its error output alone, by a line that starts with `BROKEN`. The session never hides that output, and notes such a failure for the section `not-read`.
   - **A long run.** `counts` can take minutes, so it gets a long time limit and does not go to the background.
   - **The keys.** Each plugin's own file `effect_rules.py` says what its `W` keys mean. In the file `messages.py` beside it, most message keys of the module start a function's name. The text of a key that is not there mostly stands in another file of that folder, or in the file `messages.py` of the installed package. The file `effect.py` of the installed package explains `B1` to `B6`. The text says how to find these files, and that reading the kit's own files is never a leak.
   - **The reader's line.** A line that asks to run again with `--reader` is expected. The session runs no reader and leaves the line as it is.
4. <a id="t4"></a>**Tasks against outcomes.** Read the list of `tasks`, judge each task's outcome and the kit's part in it, and let the developer correct the reading. Where the developer skips that review, the session writes the section `tasks` from its own reading. The section's first line then says that the developer did not review it.
5. <a id="t5"></a>**Ask.** Ask about the findings, then six fixed questions, and write the friction, what worked and the answers.
6. <a id="t6"></a>**Check and hand over.** Write what was not read, run `check` until it is green, read the file once more, and hand it over. A hit can be a word of the kit that is also a name in the project, such as a dial's name. The session then describes it in other words. After a hit above the first section, the session writes every section again into a new file. That new file is then the one feedback file. The session tells the developer that the old file still stands and may hold project words.

The text binds no one. Nothing makes a session follow it, as [limit 1](#g17) says.

<a id="g13"></a>
## The feedback file

`write` alone writes the file. Its lines end in `\n`, and it is read and written as UTF-8 that keeps every byte. A first call makes the file in this shape:

1. <a id="f1"></a>**The title.** The line `K55`.
2. <a id="f2"></a>**The version line.** A blank line, then `K56` with the package's version, then a blank line. The file keeps the version of its first write.
3. <a id="f3"></a>**The nine headings.** One `K57` per section, each followed by a blank line, in this order: `run`, `setup`, `counts`, `gates`, `tasks`, `friction`, `worked`, `answers` and `not-read`. The list is closed.

Each call replaces the body of the one section it names with the text on standard input. Every other byte of the file stays as it was. A body is kept as written, with two changes. Its trailing blank lines and its last line end are dropped, a `\r` before a line end counting as part of it. And a body line that reads as the frame is kept with one backslash before it. Such a line is one that a Markdown reader would take for the title or a heading. It is a heading of level one or two, indented by up to three spaces. Its words are those of the title or a section in any case, with or without a closing run of `#`. A line that is already such a line behind backslashes gains one more. The tools' own reader takes the backslash away again.

`write` refuses, with exit 2, and writes nothing in these cases:

1. <a id="w1"></a>**A section outside the list,** `K52`, since the file's readers must know where each thing stands.
2. <a id="w2"></a>**A path that is a link,** `K53`, a link that leads nowhere included, since a link can lead the write to another file.
3. <a id="w3"></a>**A path inside a git folder,** `K51.3`, since git reads that folder as the repository itself.
4. <a id="w4"></a>**A file git tracks,** `K51.2`, since a tracked file is someone's work. `write` refuses a path when git tracks a path that differs from it only in letter case or Unicode normal form, or not at all. This is Unicode's canonical caseless match. It holds whatever `core.ignorecase` and `core.precomposeunicode` say. The whole paths from the repository's top are compared.
5. <a id="w5"></a>**A path its repository does not ignore,** `K51.1`, since git could commit it by accident with the project's words.
6. <a id="w6"></a>**A file that write did not make,** `K54`, since write never overwrites someone's work.
7. <a id="w7"></a>**A file name git would read as a pattern,** `K71`, since git's answer on it could be about another file. Such a name holds `*`, `?`, `[`, `]`, a backslash, `:` or a control character.
8. <a id="w8"></a>**A file name git reads itself,** `K72`, since such a file could change what git ignores or tracks. Such a name starts with `.git` in any letter case, as `.gitignore` does. The name `.git` alone is case 3.

`write` asks in this order: case 1, case 2, case 7, case 8, then case 3, case 4, case 5 and case 6.

Git is asked in the target's own folder, by its real path, with none of the variables that name a repository to git. `write`'s own git calls also do not take `GIT_CEILING_DIRECTORIES`, and they set `GIT_DISCOVERY_ACROSS_FILESYSTEM`. So neither a ceiling nor a file system's edge cuts git's search for a repository short. So a path in another repository, a nested one or a submodule is judged by that repository. A folder that is in no repository is taken as it is. The ignore question puts `./` before the file's name, so git reads no pathspec magic in it, such as `:(top)`. A file name of [case 7](#w7) is refused before git is asked, since git matches its patterns against an escaped name too. A call that `K67` names starts with `git -C` and the folder as the path gives it, or `.` for none.

The file is written whole. `write` first names a temporary file beside the target: its stem, a dot, 12 random hex digits, then its suffix. Where git ignores that name, or the folder is in no repository, the file is written there and then renamed over the old one. A stop in the middle then leaves the old file. A run killed in the middle can also leave the temporary file beside it. Where git does not ignore the name, the file is written in place, since a temporary file there could be committed. A stop in the middle can then leave the file cut short. A new file has the mode 600, and a rewritten one keeps its mode.

`write` could not run, with `K59`, on a call it cannot use, such as an empty `--file`. So too on standard input that is closed, and on a write the system refuses. It makes no folder. With `GIT_DIR` or `GIT_WORK_TREE` set, `write` could not run, `K59`, before git is asked. A git that gives no answer is `K67`.

<a id="g14"></a>
## Which plugins and which lines

`counts` and `gates` take the same plugins:

1. <a id="p1"></a>**Enabled here.** The plugins that `claude plugin list --json` lists as enabled for the project at the repository's top folder, read by the shared effect entry's own reader. The list ties an install of project scope to the folder it was made in. Such a plugin is the project's where that folder is the top of a work tree of the repository. A git worktree is such a work tree. A plugin installed in several work trees is taken once. The install of the repository's top folder stands for it where there is one, else the first the list names. It is picked before any look at `enabled`. So a disabled install of the top folder is never replaced by another work tree's. Limit 17 of [kit-shared-gate-code](GATE.md#g4) says how git is asked. Each is taken once, sorted by its id.
2. <a id="p2"></a>**Of the prefix.** With `--plugins <prefix>`, only a plugin whose name starts with the prefix. Its name is the part of its id before `@`. A plugin of another prefix is dropped before anything is asked of it, so no text names it. The code of `counts` and `gates` names no prefix of its own.
3. <a id="p3"></a>**Plain names.** A name of 1 to 64 ASCII letters, digits, `.`, `_` and `-`. Any other plugin is passed over and only counted in the headline. So no text prints a name that could carry a control character or a project's words.
4. <a id="p4"></a>**An effect report.** A plugin that ships `scripts/effect-report.sh` as a regular file. Nothing shows that the scripts of another plugin only read. An entry the system will not let be reached is named, with `K29` or `K37`, only where a prefix was given. Without a prefix it is only counted.

`counts` starts each report as `sh <entry>`, with `--since` and `--transcripts` where they were given. It never passes `--reader`. Its clock is the shared report's, 3,600 seconds. Both streams are read as one, as UTF-8. Nothing is printed until every report has run.

`counts` prints a line only when the whole line matches one of five known forms. Each form is built from a shared message: [`U1`](MESSAGES.md#g3), [`U2`](MESSAGES.md#g3), [`U2.1`](MESSAGES.md#g3), [`U2.2`](MESSAGES.md#g3) and [`U5`](MESSAGES.md#g3). A form's slots are bounded:

1. <a id="l1"></a>**A module or a key.** 1 to 64 ASCII letters, digits, `.`, `_` and `-`, so that no path, space, quote or other script can stand there.
2. <a id="l2"></a>**A number.** 1 to 9 digits.
3. <a id="l3"></a>**The rest.** A date in the form `YYYY-MM-DD`, a judge `pattern` or `reader`, and the ways `B1` to `B6` of [the effect section of kit-template-slot-guidance](../module-template/slot-guidance.md#s5).
4. <a id="l4"></a>**The headline's module.** The module that a headline [`U1`](MESSAGES.md#g3) names must be the plugin whose report printed it. A headline that names another module is withheld. A module name outside the characters of item 1 never matches, so its headline is withheld too.

Every other line is withheld and never printed. It is counted by its first word, a colon after it left out: `DISAGREE`, `BROKEN`, `note`, or `other` for the rest. An empty line is not counted. One line `K21` per plugin and kind says how many.

`gates` starts each regular file `check-*.sh` in a taken plugin's `scripts/` folder, sorted by name. A check's file name must be `check-`, then ASCII letters, digits, `.`, `_` and `-`, then `.sh`, at most 64 characters in all. Another check is not started, and the headline only counts it. Each check runs as `sh <script> --scan` in the repository's top folder, with a clock of 300 seconds. `CLAUDE_PLUGIN_DATA` names a scratch folder made for the run and removed after it, and `CLAUDE_PROJECT_DIR` names the top folder. Its lines are counted by their first word, with or without a colon: `RED`, `note`, `BROKEN`, and every other line that is not empty. No line of a check is printed.

<a id="g15"></a>
## What check searches for

`check` reads the project's words from git, in the repository of the current folder, and writes no file itself. Its reads run with no pager, no prompt and no optional lock. It takes these words, kind by kind:

| kind | words |
|---|---|
| `repository name` | the top folder's name, and the main checkout's folder name where the top is a worktree |
| `top-level name` | the first part of the path of every tracked file |
| `remote` | each remote's name other than `origin` and `upstream`, and of each address its user name, its host's words and each part of its path, a final `.git` dropped |
| `branch name` | every part between `/` of each local and remote branch name. Within a part, each piece of letters, a hyphen and digits, as a ticket's id |
| `tag name` | the same parts of each tag name |
| `author` | the names and addresses of the authors and committers of the newest 5,000 commits. A name counts whole, by each word and by each part of a word between `-`. Each word and each part is searched as it is written, and also without the punctuation around it. An address counts whole, by its part before `@` and by its host's words |

A host is searched whole, and so is each label of 4 characters or more but the last. The labels `www`, `git`, `gitlab` and `github` are dropped, and so are the hosts `github.com` and `gitlab.com` whole, as hosts that nearly every project names.

A word is dropped when it is shorter than 4 characters, starts with `const-`, or is on the stop list or of the fixed-word set. The case does not count. A top-level name is dropped, too, where its part before its first dot is on the stop list, leading dots left out. So `README.md` and `.github` are not searched. The stop list is this, whole:

| group | words | why |
|---|---|---|
| S1 | `main`, `master`, `HEAD`, `origin`, `upstream`, `develop`, `work`, `feature`, `release` | the usual branches, remotes and first parts of a branch name, which tell nothing of one repository |
| S2 | `docs`, `tests`, `test`, `scripts`, `README`, `LICENSE`, `CHANGELOG`, `CONTRIBUTING`, `Makefile` | the usual top-level files and folders |
| S3 | `gitignore`, `gitattributes`, `github`, `gitlab`, `noreply`, `home`, `Users` | the forges' own names on their folders and merge commits, and the folders of a local remote's path |
| S4 | `setup`, `counts`, `gates`, `tasks`, `friction`, `worked`, `answers`, `not-read` | the names of the sections, which the file is written in; `run` is short enough to be dropped anyway |
| S5 | `constitution`, `constitution.yaml`, `constitution-layer-kit`, `feedback` | the dials file and the kit's names |
| S6 | `claude`, `claude-plugin`, `plugin`, `plugins`, `skills`, `hooks`, `agents`, `commands` | the platform's folders and the folders of a plugin |
| S7 | `modules`, `shared` | the folders of the kit |

The fixed-word set holds the words of the fixed parts of the lines that `counts` and `gates` print on standard output. These are the lines of a run that is not refused. The session writes those lines into the file as they are, so their words must not be hits. The set is computed once, when `check` is imported. It takes the texts `K20`, `K21`, `K22`, `K28`, `K29`, `K30`, `K31`, `K32`, `K36` and `K37`, and no usage, refusal or could-not-run text. Each is called with a stand-in in every slot. A string gets a stand-in with no letter. Each number is 0 in one call and 1 in another, so the clauses printed only for a count above zero are in too. A closed list gives each of its members in turn. The five known forms of `counts` are added, with their slots left out. The set keeps each word of letters of 4 characters or more, and each run of words joined by hyphens. A word also counts as fixed where it is one with an `s` or `es` after it, or with `es` alone for a word that ends in `s` already. On release 2.10.0 the set holds 86 words, such as `report`, `effect`, `project` and `folder`. The cost is that a project word of the set is never a hit, wherever it stands in the file.

A hit is a kept word in a line that `check` searches, as a whole word in any case, with an `s` or `es` after it or none. A word that ends in `s` already takes `es` and not `s`. So an author named `Clas` does not make `class` a hit, and a folder `glass` makes `glasses` one. The character before it and the one after it are no letter, no digit, no `_` and no `-`. Three shapes are hits too, wherever they stand:

1. <a id="h1"></a>**A link.** `http://`, `https://` or `www.` at the start of a word.
2. <a id="h2"></a>**An address.** A name, `@`, then a host with a top label of two letters or more.
3. <a id="h3"></a>**A path.** A token with a `/` between two parts, one that starts with `~/`, `./` or `../`, or one that starts with `/` and has more after it. A token is a run of characters with no space, without the quotes, brackets and stops at its ends. A token that holds a link is a link alone.

`check` skips the lines that `write` made: the title, the nine headings, and the version line at its own place, where a version stands in it. Every other line is searched, a line of the head above the first section included. Each hit is one finding `K61`, in the order the hits stand, and a closing line `K62` counts them.

`check` could not run where the file cannot be read (`K63`), the current folder is in no repository (`K66`), or the file is not one that `write` made (`K65`). It could not run, too, where git gives no answer (`K67`), or on a call it cannot use (`K68`).

<a id="g16"></a>
## The texts

Every text of the tools' own texts file is written out here, word for word. Each is as `texts.py` returns it (R9 of [dec-0165-feedback-by-a-pasted-text-and-kit-tools](../docs/decisions/dec-0165-feedback-by-a-pasted-text-and-kit-tools.md#r9)). Their keys start with `K`, and each function's name starts with its key. Where one key has several forms, each form has a sub-key here, such as `K39.1`, and the row names its function. `{name}` is a parameter. A text of several lines is written as one code span per line, in order. An optional part stands after the text, in a code span of its own, with the case that prints it.

Two helpers shape a parameter, as [the page of the shared gate code](GATE.md#g1) says. A value marked *escaped* shows its backslashes and line breaks escaped and is never cut. A value marked *echoed* is cut at 80 characters, then escaped. A plugin is always printed by the part of its id before `@`, escaped. `{entry}` stands for nothing: every text writes the entry out whole.

**The entry.**

| key | function | text |
|---|---|---|
| K1 | `k1_usage` | `usage: python3 -m constitution_layer_kit.feedback <tool> [--help]`, `  text    print the instruction text to paste into a fresh session`, `  counts  count each rule's moments by the effect reports, and withhold any line of project text`, `  gates   run every check of each enabled plugin with --scan, and count its lines by verdict word`, `  tasks   list the newest finished units of work from git, for the session's eyes only`, `  write   write one section of the feedback file, its text on standard input`, `  check   search the feedback file for the project's own words, paths, addresses and links`, `Each tool takes --help. Exit codes: 0 done, 1 could not run, 2 refused or found.` |
| K2 | `k2_unknown_tool` | `BROKEN: feedback has no tool '{tool}' — fix: run python3 -m constitution_layer_kit.feedback with one of text, counts, gates, tasks, write, check, or python3 -m constitution_layer_kit.feedback --help` — `{tool}` echoed |
| K3 | `k3_could_not_run` | `BROKEN: the feedback tool {tool} could not run — nothing was done; the line above says why` — `{tool}` echoed |
| K4 | `k4_unexpected` | `BROKEN: the feedback tool {tool} stopped on an unexpected {exception}; its message is not shown, since it can hold a path of the project — fix: run the tool again; if it fails the same way, write in the section not-read of the feedback file, in general words, that this tool could not run` — `{tool}` and the exception's type `{exception}` echoed |

**The tool text.**

| key | function | text |
|---|---|---|
| K10 | `k10_version` | `constitution-layer-kit {version}: the instruction text of the feedback tools` — `{version}` escaped |
| K11 | `k11_text_usage` | `usage: python3 -m constitution_layer_kit.feedback text [--help]`, `  prints the version of the package on its first line, then the instruction text to paste into a fresh session` |
| K12 | `k12_text_refused` | `BROKEN: text takes no argument '{argument}' — fix: run python3 -m constitution_layer_kit.feedback text with no argument, or python3 -m constitution_layer_kit.feedback text --help` — the first argument, echoed |

**The tool counts.**

| key | function | text |
|---|---|---|
| K20 | `k20_counts_headline` | `COUNTS: {reports} plugin(s) taken — enabled for this project, shipping an effect report, named with the prefix {prefix} — of {enabled} enabled; {unnamed} other(s) passed over and not named, since the name is not one of at most 64 ASCII letters, digits, '.', '_' and '-', or, with no prefix given, the effect report cannot be reached` — the part `, named with the prefix {prefix}` only with `--plugins`; the part `; {unnamed} other(s) passed over and not named, since the name is not one of at most 64 ASCII letters, digits, '.', '_' and '-', or, with no prefix given, the effect report cannot be reached` only where a plugin was passed over |
| K21 | `k21_withheld` | `withheld: {plugin}: {n} line(s) of the kind {kind}, since a line of no known form could hold project text` — `{kind}` is `DISAGREE`, `BROKEN`, `note` or `other` |
| K22 | `k22_report_failed` | `note: the effect report of {plugin} exited {code}; a line that says why, if it printed one, is withheld, since no known form holds one` |
| K23 | `k23_no_list` | `BROKEN: counts: {detail} — fix: {fix}` — `{detail}` is escaped. Where the plugin list cannot be read, it is `K23.3`, with the fix `K39.1`. Where the top folder cannot be read, it is `K23.1`, with `K39.2`. Where sh cannot be started, it is `K23.2`, with `K39.3` |
| K23.1 | `TOP_UNREAD` | `the repository's top folder cannot be read` — a fixed detail of `K23` and `K35`, since the shared text names the path and can carry git's own words |
| K23.2 | `NO_SH` | `sh, the POSIX shell that starts each plugin's scripts, could not be started` — a fixed detail of `K23` and `K35` |
| K23.3 | `k23_list_unread` | `the plugin list could not be read ({error})` — a fixed detail of `K23` and `K35`. `{error}` is the type of the error that stopped the read, such as `JSONDecodeError`, escaped. The shared text's message is not shown, since it can name a path |
| K24 | `k24_counts_usage` | `usage: python3 -m constitution_layer_kit.feedback counts [--since <YYYY-MM-DD>] [--transcripts <dir>] [--plugins <prefix>] [--help]`, `  starts the effect report of every enabled plugin that ships one, and prints only its lines of a known form, which hold a module's name, rule keys and numbers alone`, `  --since        count only what stands on that day or later`, `  --transcripts  a folder of session transcripts, for the sessions whose transcript no log names`, `  --plugins      take only the plugins whose name starts with this prefix` |
| K25 | `k25_counts_refused` | `BROKEN: counts cannot use the argument '{argument}': it is no flag of counts, a flag without its value, or a flag given twice — fix: run python3 -m constitution_layer_kit.feedback counts [--since <YYYY-MM-DD>] [--transcripts <dir>] [--plugins <prefix>], or python3 -m constitution_layer_kit.feedback counts --help` — `{argument}` echoed |
| K26 | `k26_no_date` | `BROKEN: counts: --since '{since}' is no date — fix: write the date as YYYY-MM-DD, a day the calendar has, such as 2026-12-01` — `{since}` echoed |
| K27 | `k27_no_folder` | `BROKEN: counts: the value of --transcripts is no folder — fix: name the folder that holds this project's session transcripts, the *.jsonl files` — the value is not shown, since it is a path |
| K28 | `k28_report_timed_out` | `note: the effect report of {plugin} gave no answer within {seconds} seconds; it was stopped, and the lines it printed before are counted above` |
| K29 | `k29_unreachable` | `note: the effect report of {plugin} cannot be reached ({reason}); it was not run` — `{reason}` the error's symbolic name, such as `EACCES`, or the exception's type name where it has none, echoed; said only with `--plugins` |

**The tool gates.**

| key | function | text |
|---|---|---|
| K30 | `k30_gates_headline` | `GATES: {checks} check(s) of {plugins} plugin(s) taken — enabled for this project, shipping an effect report, named with the prefix {prefix} — of {enabled} enabled; each run with --scan, no finding is shown; {unnamed} other(s) passed over and not named, since the name is not one of at most 64 ASCII letters, digits, '.', '_' and '-', or, with no prefix given, the effect report cannot be reached; {unstarted} check(s) not started and not named, since the file name is not check-, then ASCII letters, digits, '.', '_' and '-', then .sh, at most 64 characters in all` — the part `, named with the prefix {prefix}` only with `--plugins`; the part `; {unnamed} other(s) passed over and not named, since the name is not one of at most 64 ASCII letters, digits, '.', '_' and '-', or, with no prefix given, the effect report cannot be reached` only where a plugin was passed over; the part `; {unstarted} check(s) not started and not named, since the file name is not check-, then ASCII letters, digits, '.', '_' and '-', then .sh, at most 64 characters in all` only where a check was not started |
| K31 | `k31_check` | `{plugin} {script}: exit {code}; lines: RED {red}, note {note}, BROKEN {broken}, other {other}` — `{script}` the check's plain file name, escaped |
| K32 | `k32_timed_out` | `{plugin} {script}: no answer within {seconds} seconds; it was stopped, and counts as exit 1` |
| K33 | `k33_gates_usage` | `usage: python3 -m constitution_layer_kit.feedback gates [--plugins <prefix>] [--help]`, `  starts every check-*.sh of each enabled plugin that ships an effect report, with --scan in the repository's top folder, and prints per check its exit code and the count of its lines by their first word, never a line`, `  --plugins  take only the plugins whose name starts with this prefix` |
| K34 | `k34_gates_refused` | `BROKEN: gates cannot use the argument '{argument}': it is no flag of gates, a flag without its value, or a flag given twice — fix: run python3 -m constitution_layer_kit.feedback gates [--plugins <prefix>], or python3 -m constitution_layer_kit.feedback gates --help` — `{argument}` echoed |
| K35 | `k35_no_list` | `BROKEN: gates: {detail} — fix: {fix}` — the same `{detail}` and `{fix}` as `K23` |
| K36 | `k36_unreadable` | `note: the scripts folder of {plugin} cannot be read ({reason}); its checks were not run` — `{reason}` the error's symbolic name, as for `K29`, echoed |
| K37 | `k37_entry_unreachable` | `note: the effect report of {plugin} cannot be reached ({reason}); the plugin is not taken, and its checks were not run` — `{reason}` the error's symbolic name, as for `K29`, echoed; said only with `--plugins` |
| K38 | `k38_bad_prefix` | `BROKEN: {tool}: --plugins '{prefix}' is no name prefix — fix: write the start of the plugins' names in ASCII letters, digits, '.', '_' and '-' alone, with no part after '@'` — `{tool}` is `counts` or `gates`; `{prefix}` echoed |
| K39.1 | `k39_list_fix` | `outside this session, make claude plugin list --json run in this project's folder, then run python3 -m constitution_layer_kit.feedback {tool} again` — the fix of `K23` and `K35` where the plugin list cannot be read |
| K39.2 | `k39_top_fix` | `outside this session, a person makes git rev-parse --show-toplevel answer in this folder, with each folder from here up to the repository's top folder, and each .git entry in them, readable for this user, and git's own setup sound; then run python3 -m constitution_layer_kit.feedback {tool} again` — the fix where the top folder cannot be read |
| K39.3 | `k39_sh_fix` | `outside this session, a person puts sh on PATH for this user; then run python3 -m constitution_layer_kit.feedback {tool} again` — the fix where sh cannot be started |

**The tool tasks.**

| key | function | text |
|---|---|---|
| K40 | `k40_tasks_first_line` | `TASKS: for the session's eyes only — no subject and no commit id below may go into the feedback file; describe each task there by its T-number, in general words` |
| K41 | `k41_task` | `T{number} {commit} {date}: {commits} commit(s), {files} file(s): {subject}` — `{commit}` is the id's first 12 characters, escaped. `{subject}` is echoed. Then a tab shows as `\t`, and each character of the categories Cc, Cf, Zl and Zp by its code point. An empty subject leaves the line ending at `file(s):` |
| K42.1 | `k42_no_task` | `note: no finished task on the main branch since {since}` — with `--since`, escaped |
| K42.2 | `k42_no_task` | `note: no finished task on the main branch in the history` — with no `--since` |
| K43 | `k43_no_repository` | `BROKEN: tasks: the current folder is in no git repository — fix: run tasks from the top folder of the project's clone` |
| K44 | `k44_tasks_usage` | `usage: python3 -m constitution_layer_kit.feedback tasks [--since <YYYY-MM-DD>] [--limit <n>] [--help]`, `  lists the newest finished tasks of the main branch from git, newest first: a merge with the commits it brought in, or a single commit; it only reads git, and writes no file itself`, `  --since  only the tasks committed on that day or later; the whole history when not given`, `  --limit  at most that many tasks, a whole number from 1 to 100; 10 when not given` |
| K45 | `k45_tasks_refused` | `BROKEN: tasks cannot use the argument '{argument}': it is no flag of tasks, or a flag given a second time, since it reads only one period and one limit — fix: run python3 -m constitution_layer_kit.feedback tasks with --since <YYYY-MM-DD>, --limit <n>, both or neither, each once, or python3 -m constitution_layer_kit.feedback tasks --help` — `{argument}` echoed |
| K46.1 | `k46_bad_since` | `BROKEN: tasks: --since takes a calendar date as YYYY-MM-DD, not '{value}', since the period starts on that day — fix: run python3 -m constitution_layer_kit.feedback tasks --since with a day that exists, such as 2026-01-31, or leave --since out for the whole history` — `{value}` echoed |
| K46.2 | `k46_bad_since` | `BROKEN: tasks: --since takes a calendar date as YYYY-MM-DD, not no value, since the period starts on that day — fix: run python3 -m constitution_layer_kit.feedback tasks --since with a day that exists, such as 2026-01-31, or leave --since out for the whole history` — where the flag has no value |
| K47.1 | `k47_bad_limit` | `BROKEN: tasks: --limit takes a whole number from 1 to 100, not '{value}', since a longer list is more than a session reads closely — fix: run python3 -m constitution_layer_kit.feedback tasks --limit with a number such as 20, or leave --limit out for 10` — `{value}` echoed |
| K47.2 | `k47_bad_limit` | `BROKEN: tasks: --limit takes a whole number from 1 to 100, not no value, since a longer list is more than a session reads closely — fix: run python3 -m constitution_layer_kit.feedback tasks --limit with a number such as 20, or leave --limit out for 10` — where the flag has no value |
| K48.1 | `k48_git_failed` | `BROKEN: tasks: git could not read the main branch's history: {call} answered: {detail} — fix: outside this session, a person runs that call in the project's clone and repairs what it reports; then run tasks again` — `{call}` the call as a person runs it, `git` first, and `{detail}` git's first line, both escaped, each object id cut to 12 characters |
| K48.2 | `k48_git_failed` | `BROKEN: tasks: git could not read the main branch's history: {call} answered: {detail}; this clone was made with a filter, so it lacks objects that git would download, and tasks downloads nothing, since it sends nothing and receives nothing — fix: outside this session, a person runs tasks in a clone of the project made without --filter` — where the clone names a promisor remote |
| K49 | `k49_no_git` | `BROKEN: tasks needs a git on PATH that starts, since it reads the history from git alone — fix: outside this session, a person installs git (https://git-scm.com/downloads) or repairs the git that PATH finds first; then run tasks again` |
| K70 | `k70_shallow` | `note: tasks: this clone's history is cut short, so git reads its oldest commit as the first one; the numbers of commits and files of the oldest tasks listed may be too high` — the key of `tasks` after its tens were full |

**The tool write.**

| key | function | text |
|---|---|---|
| K50 | `k50_written` | `done: the section {section} is written in {file}` — `{file}` escaped |
| K51.1 | `k51_seen_by_git` | `RED: write: {path} is inside a repository that does not ignore it`, `  why: a file git can see can be committed by accident, and would carry the project's words into its history`, `  fix: name a file in a folder that git ignores, or outside the repository, and run write again with that --file` — `{path}` escaped |
| K51.2 | `k51_seen_by_git` | `RED: write: {path} names a file that git tracks, in this or another letter case or Unicode normal form`, `  why: a file git tracks is someone's work, and a write over it would be committed with the project's words`, `  fix: name a file in a folder that git ignores, or outside the repository, and run write again with that --file` |
| K51.3 | `k51_seen_by_git` | `RED: write: {path} is inside the folder where git keeps a repository's own data`, `  why: git reads that folder as the repository itself, and a file written there could change how it works`, `  fix: name a file in a folder that git ignores, or outside the repository, and run write again with that --file` |
| K52 | `k52_unknown_section` | `RED: write: there is no section '{section}'`, `  why: the feedback file has a closed list of sections, so that its readers know where each thing stands`, `  fix: run write again with --section set to one of run, setup, counts, gates, tasks, friction, worked, answers, not-read` — `{section}` echoed |
| K53 | `k53_link` | `RED: write: {path} is a link`, `  why: a link can lead the write to another file than the one named, a tracked one too`, `  fix: name the file itself with --file, never a link to it` |
| K54 | `k54_not_ours` | `RED: write: {path} exists, and write did not make it`, `  why: write changes only a feedback file of its own, so that it never overwrites someone's work`, `  fix: name a new file with --file, or a feedback file that write made before` |
| K55 | `k55_title` | `# Feedback on the constitution kit` |
| K56 | `k56_made_by` | `Made by the feedback tools of constitution-layer-kit {version}.` — `{version}` escaped |
| K57 | `k57_heading` | `## {section}` — one of the nine sections |
| K58 | `k58_write_usage` | `usage: python3 -m constitution_layer_kit.feedback write --file <path> --section <name> [--help]`, `  writes the text on standard input as the body of one section of the feedback file, in place of the body it had; the first write makes the file, with its title and its nine headings`, `  --file     the feedback file: outside the repository, or in a folder that git ignores`, `  --section  one of run, setup, counts, gates, tasks, friction, worked, answers, not-read`, `  a line of the text written with # as the title or as one of the nine headings is kept with one backslash before it, so that a Markdown reader shows it as text; a heading underlined with = or -, and a line after a lone carriage return, are kept as they are` |
| K59 | `k59_write_could_not_run` | `BROKEN: write could not run: {detail} — fix: run python3 -m constitution_layer_kit.feedback write --file <path> --section <name> with the section's text on standard input, naming a file in a folder that exists and that you may write, since write makes no folder` — `{detail}` escaped: argparse's words, `argument --{flag}: given more than once`, `argument --file: the value is empty, so it names no file`, `the environment sets {names}, so the folder of --file does not tell which repository holds the path; run write with {names} unset and with a --file outside the work tree of the repository the environment names` with `{names}` as `GIT_DIR`, `GIT_WORK_TREE` or `GIT_DIR and GIT_WORK_TREE`, `standard input is closed`, or the path and the system's words |
| K67 | `k67_git_failed` | `BROKEN: {tool}: {command} failed: {detail} — fix: outside this session, a person runs that call in the current folder and repairs what its message names; then run {tool} again` — printed by `write` and `check`; `{tool}` echoed, `{command}` the call as a person runs it, `git` first, escaped, for `write` with `-C` and the folder as the path gives it. `{detail}` is git's first line, for `write` with `exit {code}: ` before it, or the system's words where git cannot start, echoed |
| K71 | `k71_pattern_name` | `RED: write: the file name of {path} holds *, ?, [, ], a backslash, : or a control character`, `  why: git would read such a name as a pattern, so its answer on whether the file is ignored could be about another file`, `  fix: name the file with letters, digits, '.', '-', '_' and spaces, such as kit-feedback-<today's date>.md, and run write again with that --file` — `{path}` escaped, each control character shown by its code point; the key of `write` after its tens were full |
| K72 | `k72_git_file_name` | `RED: write: the file name of {path} starts with .git`, `  why: git reads files of such names itself, so such a file could change what git ignores or tracks`, `  fix: name the file with a plain name, such as kit-feedback-<today's date>.md, and run write again with that --file` — `{path}` escaped; the key of `write` after `K71` |

**The tool check.**

| key | function | text |
|---|---|---|
| K60 | `k60_green` | `GREEN: check found no project word and nothing shaped like a path, an address or a link in {file}` — `{file}` escaped |
| K61.1 | `k61_hit` | `RED: line {line}, section {section}: {kind} '{word}'`, `  why: the feedback file carries the kit's words alone, since the project's details are confidential`, `  fix: rewrite that section in general words with write, then run check again` — `{kind}` is `repository name`, `top-level name`, `remote`, `branch name`, `tag name`, `author`, `path`, `address` or `link`; `{word}` echoed, as the file has it |
| K61.2 | `k61_hit` | `RED: line {line}, the head, above the first section: {kind} '{word}'`, `  why: the feedback file carries the kit's words alone, since the project's details are confidential`, `  fix: write every section again with write into a new file, since write never puts a word there, then run check again` — a hit above the first heading |
| K62 | `k62_hits` | `check: {hits} hit(s); the file is not ready to send` |
| K63 | `k63_unreadable` | `BROKEN: check: {path} cannot be read ({reason}) — fix: name with --file the feedback file that write made, one that you may read` — `{path}` escaped, `{reason}` the system's words or `not a regular file`, echoed |
| K64 | `k64_check_usage` | `usage: python3 -m constitution_layer_kit.feedback check --file <path> [--help]`, `  searches the feedback file that write made for the project's own words, read from git: the repository's folder name, its top-level names, its remotes, its branch and tag names, and its authors' names and addresses; and for anything shaped like a path, an address or a link`, `  exit 0 no hit, 2 a hit, 1 could not run; it writes no file itself, and it cannot catch a secret told in other words` |
| K65 | `k65_not_made_by_write` | `BROKEN: check: {path} is not a feedback file that write made — fix: name with --file the file that write made, or make it with write first` |
| K66 | `k66_no_repository` | `BROKEN: check: the current folder is in no git repository, so the project's words cannot be read — fix: run check from the top folder of the project's clone` |
| K68 | `k68_check_could_not_run` | `BROKEN: check could not run: {detail} — fix: run python3 -m constitution_layer_kit.feedback check --file <path>, or python3 -m constitution_layer_kit.feedback check --help` — `{detail}` argparse's words or `argument --file: given more than once`, escaped |

The tools also print shared lines. `C3` names a missing git for `write` and `check`, and [`C12.15`](MESSAGES.md#g3) an interrupt. `tasks` prints a shared configuration failure as it is, such as a top folder that cannot be reached. Their words stand on [the page of shared messages](MESSAGES.md#g3).

<a id="g17"></a>
## Honest limits

1. <a id="x1"></a>**The text binds no one.** Nothing makes a session follow the pasted text. What no tool changes is the claim of [the fourth paragraph of section `g10`](#g10), and it binds the tools alone. The text only asks the session to change nothing, and its guard is the developer's own permission prompts.
2. <a id="x2"></a>**A started program is not the tools' own.** A report that `counts` starts, or a scan that `gates` starts, may add to its module's own log where the project sets one. It may also rotate that log at the shared code's fixed size. The full log then replaces the one older file kept beside it, and that file's records are lost. The instruction text tells the session so in its first rule. A scan runs with a scratch folder that `gates` makes for it and removes after it. The tools' code opens no network connection, but a program a tool starts, `claude` among them, is not held to that.
3. <a id="x3"></a>**`check` catches names and three shapes.** It cannot catch a secret told in other words, or a word of the project that git does not hold, such as a customer's name. A project word on the stop list or in the fixed-word set is never a hit. So a folder named `report` or a branch named `effect` passes, wherever it stands.
4. <a id="x4"></a>**A plugin of the project's own is named.** A plugin that ships `scripts/effect-report.sh` and whose name starts with the prefix is taken. Its name is printed, and its report and its checks run.
5. <a id="x5"></a>**A clock stops only the shell.** A report or a check that runs out of time is stopped by its `sh` process alone. A process that shell started can live on after it.
6. <a id="x6"></a>**A shallow clone counts too high.** Git reads the oldest commit there as the first one. So the numbers of commits and files of the oldest tasks may be too high, as `K70` says. `check` also reads only the authors of the commits the clone holds.
7. <a id="x7"></a>**With git 2.45 or later, a partial clone stops the reads that lack objects.** With git 2.45 or later, no git call downloads what the clone lacks, by `GIT_NO_LAZY_FETCH`, where the caller has not set that variable otherwise. An older git ignores that setting and downloads the objects. With git 2.45 or later, `tasks` stops with `K48.2`, and a read of `check` that needs such an object stops with `K67`.
8. <a id="x8"></a>**Where transcripts live is the platform's matter.** On Claude Code 2.1.286, read 2026-12-19, the documentation calls the transcript format internal. Claude Code keeps a project's transcripts under its own configuration folder, in `projects`, in a folder named after the project's path. The folder's name is made from that path, with `-` for every character that is not an ASCII letter or digit. This was seen on one machine on 2026-12-25, for 595 of 599 folders. A very long name is cut, so it differs from what this gives. Records of a transcript carry the version of Claude Code in a field `version`, though not every record has it. This was seen there too. Claude Code gives no command that lists a folder's transcripts. So the tools do not work the folder out themselves, and `counts` takes it by `--transcripts`. The instruction text has the session work its name out and ask the developer for leave. Backstop: where the folder the session worked out is not there, the instruction text asks the developer to name it. Fallback: without the flag, `counts` reads the transcripts that the modules' logs name.
9. <a id="x9"></a>**A write in place can leave the file cut short.** Where git does not ignore the temporary name, `write` writes the file in place. A run killed in the middle then leaves it cut short.
10. <a id="x10"></a>**The path shape flags plain words too.** A slash between two words, such as `and/or`, is a path to `check`. The session then writes those words another way.
11. <a id="x11"></a>**The escape covers one heading form.** A body line written as text with a line of `=` or `-` under it is kept as it is. So is a line after a lone carriage return. A Markdown reader can show such a line as a heading, though the tools' own reader is not misled.
12. <a id="x12"></a>**The rule on tracked files compares paths, not files.** `write` never tests the volume itself. On a volume that tells letter cases or normal forms apart, it refuses `KEPT.md` where git tracks `kept.md`, though they are two files there. The developer then names another file. A volume's own folding may also differ from Unicode's canonical caseless match. A volume may take two names for one file though Unicode's match keeps them apart. `write` does not see that. And a hard link is another path to the same file. A write to a hard link that git does not track also changes the tracked file in one case. The tracked file is then itself a feedback file that `write` made, and `write` writes in place, as [limit 9](#g17) says.
13. <a id="x13"></a>**A plugin that the list does not name as enabled is not taken.** `counts` and `gates` take only what `claude plugin list --json` names as enabled. On Claude Code 2.1.286, seen on 2026-12-25 in the kit's own repository, the list left out some plugins. Those were plugins that the project's settings enable from a marketplace declared by a local file. The tools then take 0 plugins, print no `BROKEN` line and exit 0. The list's `enabled` also follows the settings of the folder it is asked in. Asked in a folder below the top, it named no plugin of the project as enabled. Neither did it in a worktree whose checkout lacks the project's settings file. Both were seen on 2026-12-25, in a scratch project. The instruction text has the session note that for the section `not-read`.
14. <a id="x14"></a>**`counts` reads the sessions of one folder.** Claude Code keeps the transcripts of each folder's sessions in a folder of their own, and a git worktree is such a folder. The transcripts folder that the session works out is that of the folder it runs in. So a run in a worktree reads the sessions of that worktree alone. A run in the main folder mostly misses the sessions of worktrees. A wider folder given by hand does not mend this in a worktree. A report keeps a session only where one of its working folders is at or under the top folder of the run. So there it leaves out the sessions of the main folder and of other worktrees. In the main folder it keeps a worktree's sessions only where the worktree lies inside that folder. The plugins are no part of this limit, since [item 1 of the plugins taken](#p1) takes an install made in any work tree. Nor is `gates`, which scans the files of the folder it runs in. The instruction text has the session check for a worktree first, and ask the developer whether to go on there.

<a id="g18"></a>
## The fixtures

The tests of the feedback tools stand in `shared/tests/`. They belong to no module's tests (R10 of [dec-0165-feedback-by-a-pasted-text-and-kit-tools](../docs/decisions/dec-0165-feedback-by-a-pasted-text-and-kit-tools.md#r10)). There is one file per tool, and one more, `test_feedback_real.py`. It runs `counts` and `gates` against the kit's real modules, where the other files use stand-in plugins. The file of the tool `text` also holds the instruction text to the tools. It holds the commands, both sides of a pipe included, the flags, the sections, the limits of `tasks` and the length of the commit id. It also holds the ending of the reader's line and the three files that explain the keys. And it holds the git call that tells a worktree from the main folder. `scripts/check-shared-tests.py` runs them all with pytest, with warnings as errors, and with this tree's `shared/` first on the path. It is the entry `shared-tests` of the gate list, and its `--self-test` is its own fixture.

[Law 7 of CLAUDE.md](../CLAUDE.md#law-7) asks every gate for a red-then-green fixture. The two gate tools, `write` and `check`, each ship one, in `shared/tests/`, since the tools are no module's ([rule 12 of plc-0009-shared-code](../docs/policies/plc-0009-shared-code.md#r12)):

1. <a id="r1"></a>**`write`.** `test_red_then_green_a_path_git_does_not_ignore` in `test_feedback_write.py`. A path that git does not ignore is refused with `K51.1`, and no file appears. Once an ignore line covers it, the same call writes the file.
2. <a id="r2"></a>**`check`.** `test_red_then_green_a_branch_name_in_a_section` in `test_feedback_check.py`. A branch name of the repository in one section is a hit. The same section written again in general words is green.

<a id="g19"></a>
## Deferred parts

Each part not built is listed with the signal that would build it:

1. <a id="d1"></a>**A fence around the session.** Permission rules that let the session read and write the one file alone. Signal: a run that changed a file of the project, or sent something, though the text asked it not to.
2. <a id="d2"></a>**A reader without tools that judges tasks.** A model with no tools that judges excerpts of each task. Signal: feedback files whose task readings the developers often correct.
3. <a id="d3"></a>**A check that runs the install guide's command for the tools.** No check of the kit starts it today. Signal: a consumer whose install by that command fails.
4. <a id="d4"></a>**A public date check and a public list of the repository variables.** `counts` keeps a date check of its own, since the one of the effect report is private. `write` reads the shared code's private list of the variables that name a repository. Signal: a change to one copy that the other misses.
5. <a id="d5"></a>**An escape of the other heading forms.** A body line over a line of `=` or `-`, and a line after a lone carriage return, as [limit 11](#g17) says. Signal: a feedback file whose reader showed a body line as a heading.
