# const-change-cost

<a id="a1"></a>
## What it gives you

Tokens per commit: for every commit a Claude Code session makes, the tokens that session spent on it. They are input, output, cache write and cache read, with their total and list cost. A pinned ccusage counts them from the session's own transcripts. They are kept in the clone, and shared by merge trailer, pull request and git notes.

In plain words: a token is the unit a model reads and writes, and a session spends many of them on one change. Claude Code keeps a transcript of each session, a file with every reply and its token counts. This module works out how many of those tokens went into each commit, and keeps the answer in your clone. Cache write and cache read are tokens the model stores and reuses, and they have their own prices. ccusage is a public tool that reads such transcripts. The list cost is the price on the model's public price page, which may differ from what you pay. A merge trailer is a line at the end of a merge commit's message. A git note is text that git keeps beside a commit without changing it.

<a id="a2"></a>
## Why use it

You ask what a change cost, and nobody can say. Claude Code writes the counts into each session's transcript, and gives no count for a commit. Counting later fails in three ways. A forked session copies its parent's replies, so a tool that reads every transcript at once can give the parent's work to the fork. Nothing records which session made a commit, or when a session began, unless something writes it at that moment. And Claude Code deletes a command-line session's transcript after 30 days, without a message.

With the module installed, each session's start and each commit are logged as they happen. A count then reads one session alone, and cuts its replies at the commits. Each commit has its own figures, kept in the clone, so a deleted transcript later costs nothing already counted. When a person starts it, a session puts the figures of a branch into the pull request's description and into the merge commit's message. It can also write them as git notes. Nothing leaves the clone before that. The module blocks nothing and sets no limit: it reports what was spent.

<a id="a3"></a>
## How Claude behaves with it

At every session start the module logs the session. While a git hook of the commit log is missing, one line names it. Another line names a hook set otherwise than the setup sets it. The session then tells you, instead of changing your git settings. When you ask to open or merge a pull request, or to merge a branch by hand, the skill `share-costs` loads. The session then runs the report for the branch. It puts the block in the pull request's description. It puts the trailer lines in the last paragraph of the merge commit's message. It writes git notes, and pushes them, only when you say so. It reads every cost as a list price, and every figure as a lower bound where a compaction or an unpriced model is named. Where a model's official price is missing, a line at session start says so. The session then finds the price on the official page before it shares a cost.

```text
CHANGE-COST: 2 commit(s) of main..work/report-total, 2 counted, 0 not counted — tokens counted by ccusage 20.0.48, cost at list price
total, 2 counted commit(s): input 2,000, output 550, cache write 5,000, cache read 45,000, total 52,550 tokens; $0.07 at list price; 10 replies; models: claude-sonnet-4-5-20250929 52,550; compactions: 0; unpriced: none
```

<a id="a4"></a>
## How it works

**At session start.** One hook appends the session's id, its start time, how it began and where its transcript is to a log in the clone's git folder. It prints the line about the missing or wrong git hooks while there are any. It prints another line while a counted model has no official price, or while your saved prices cannot be read. Outside a git repository it does nothing. A second hook, in the background, counts every commit whose count is ready. A third prints a line that names the skill `share-costs` and its moment, and each subagent gets that line too.

**At turn end.** A background hook counts the commits of its own session whose window is complete. A window is the part of the session between one commit and the next. It is complete when the session wrote a record after the commit. Each count is one line. It is made again only for a better price, and kept only with the same tokens. Claude Code can move a session's transcript, such as when the session enters a worktree. The hook then logs the new place, so the count finds it.

**The setup command.** `setup-commit-log.sh` writes two hooks into the clone's git settings, one on commit and one on merge. Each appends the commit, the time and the session's id to a log. A person runs it, or a session when the person asks. It can check that the hooks stand and remove them from the clone's own settings, and it leaves the logs.

**The count.** `count-costs.sh` copies one window of one session into a throwaway folder and runs the pinned ccusage over it. It keeps the four counts, their total, the cost and the number of replies. It also keeps the tokens of each model, the compactions it saw and the models with no price. A new model can be missing from ccusage's price table. It then gets the official price that the plugin ships or your project saved. Failing both, it gets the price of the newest known model of its family, and the cost reads "about". Once the real price is known, the commit is counted again. A compaction is the moment Claude Code shortens a session's history. Its work reaches no transcript, so it is named and not counted. It runs after each turn and at each start, and a person can run it too.

**The report.** `cost-report.sh` reads the kept counts and runs no ccusage. It lists a range of commits, names each commit that is not counted with the reason, and shows the total. `--trailer` prints the lines for a merge commit. `--pr` writes a block into a pull request's description through the GitHub command line, or prints it. `--notes` writes git notes. It never pushes.

**The skill `share-costs`.** A procedure in prose: set up the commit log only when asked. It also says to share the block and the trailers at the pull request and the merge. It says to write notes only on your word, and to read each figure as what it is. It checks nothing. A line at each session's and each subagent's start names it.

**The effect report.** A command you run by hand from the project's root, `sh <plugin root>/scripts/effect-report.sh --since <YYYY-MM-DD>`. It counts four rules. Every commit is logged, and the skill `share-costs` is loaded before a pull request is opened or merged, or a branch is merged by hand. Each merge commit carries the cost trailer, and the module stays on. It reads the session transcripts the module's log names, the log itself and the git history. At each moment a rule applies, it counts whether the rule was followed, bypassed or missed. `--since` limits it to a date. Run by hand, it finds the module's log only where `log_dir` is set, so name the folder of this project's session transcripts with `--transcripts`. It blocks nothing, sets no threshold and is never red.

**The diagnosis.** A skill that only you start, `/const-change-cost:diagnose`. First it runs checks of how the module is set up in the project, with no model. A setup can look right and still log nothing, and a count can stop where no session sees it. One check makes a commit and a merge in a copy of the project, to see whether the commit log takes them. Then it can run small tasks in a copy, on your own Claude plan. It does so only after your yes to the price, and only on macOS. A false forge stands in for the GitHub command line there, so nothing reaches a real one. It tells you what the session did and asks whether you meant that. It makes an edit only on your yes to that one edit. It sees only what its checks and tasks look for. It blocks nothing and is never red.

**Settings.** The module works with no configuration. It has two settings. `pricing_overrides` holds the official price of a model that ccusage does not know yet. A session can find that price on the official page and save it for you. `accepted` holds the behaviours of a session that the team means, for the diagnosis. The diagnosis reads all that stands under the module's name. The effect report reads more of the project's settings file: the kernel keys, every namespace's territory and, for this module, the keys `severity` and `log_dir`. Leave `log_dir` unset for this module. The ccusage version is pinned, so two clones count the same tokens. Every cost is a list price.

<a id="a5"></a>
## Get it

Install the shared Python package first, with the command in the module's [install note](plugin/INSTALL.md): the module's scripts import it and stop without it. The module also needs git 2.54 or newer, and Node with npm for the pinned ccusage.

For one session, from a clone of the kit:

```bash
claude --plugin-dir <path to this module>/plugin
```

Or install it from the kit's marketplace: `claude plugin install const-change-cost@claude-constitution-layer-kit --scope project`. Then, once in each clone, a person runs the setup, and after commits the report:

```bash
sh <plugin root>/scripts/setup-commit-log.sh
sh <plugin root>/scripts/cost-report.sh main..HEAD
```

The full install procedure is in [INSTALL.md](plugin/INSTALL.md). The complete description of the module, with its rules, its messages and its limits, is [MODULE.md](MODULE.md).
