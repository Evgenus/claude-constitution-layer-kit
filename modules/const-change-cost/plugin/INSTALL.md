# Install — const-change-cost

## Requires

The module needs git 2.54 or newer, which runs hooks set in its configuration. The module also needs Node and npm,
which run the pinned ccusage that counts the tokens. It needs Python 3.12 or newer as `python3`, and
the libraries in `requirements.txt` (`python3 -m pip install -r <plugin root>/requirements.txt`). The GitHub command
line `gh` is optional, for `cost-report.sh --pr` alone. A missing `python3`, library, Node or npm is
reported with the fix on the first line; nothing is silently skipped. With a git older than 2.54 the
sessions' starts are logged, the setup refuses, and no commit is logged. The first count needs the
network once: it downloads the pinned ccusage from the npm registry into the plugin's data folder.

The shared code is the Python package `constitution-layer-kit`, which brings PyYAML with it. A project
installs it once, for the `python3` its hooks run, at the tag of the highest `REQUIRES` among the entry files:
```bash
python3 -m pip install "git+https://github.com/Evgenus/claude-constitution-layer-kit@constitution-layer-kit-v2.15.0#subdirectory=shared"
```
A line that starts `BROKEN: const-change-cost needs the Python package constitution-layer-kit`,
`BROKEN: const-change-cost needs constitution-layer-kit` or
`BROKEN: const-change-cost was written for constitution-layer-kit` points here.

## Install

1. Install the plugin (marketplace, or `claude --plugin-dir <path to this module>/plugin` for a
   session). Five hooks and two skills come with it, one of which only you start (step 7). Two of the hooks print the pointer line of step 9. At every session start, a hook appends the
   session's id, its start time, its source and its transcript's path to the start log. At each start
   it also prints the start line of step 2, while a hook of that step is missing or set otherwise. A second `SessionStart` hook runs in
   the background and counts every complete window of every session in the clone. A `Stop` hook does
   the same after each turn, for its own session only. Where Claude Code has moved that session's
   transcript, it first logs the new place in the start log. At a start, one more line comes while a
   counted model has no official price, or while the project's saved prices cannot be read. The skill
   `share-costs` tells a session how to put the counts into a pull
   request and a merge commit. It tells the session to share them only when a person starts it. A person starts
   it by a command, or by asking the session to open a pull request or make a merge. A hook never
   starts it. The pinned ccusage comes with the plugin as a manifest and a lockfile in its folder
   `ccusage/`, and the platform installs nothing for them. The count installs ccusage into the plugin's data folder, with `npm ci --ignore-scripts`, at the
   first pass that has a complete window to count. The start hook and the count record that data folder
   in the clone. This lets a count you run by hand, in a shell that has no `CLAUDE_PLUGIN_DATA`, find
   the same ccusage.
2. **Once per clone, a person runs the setup command.** It writes two hooks into the clone's git
   configuration. They are `hook.const-change-cost-commit` on `post-commit` and
   `hook.const-change-cost-merge` on `post-merge`, which log each commit git runs them for, with the
   session that made it:
   ```bash
   sh "<plugin root>/scripts/setup-commit-log.sh"
   ```
   A person runs it, or a session when the person asks: git's configuration changes only at a
   person's word. While either hook is missing, or set otherwise than the setup sets it, the start line
   names it at every session start. A commit made before the setup is never logged, so never counted.
   `--check` tells whether both hooks stand, and names each
   key set otherwise with its file. It exits 0 either way. `--remove` takes both out of the clone's own file, and keeps the logs and the counts. It names each
   other file, or the environment, that still sets one.

<a id="dials"></a>
## Settings

The module works with no setting. It has two, in the project's `constitution.yaml`. One is the official price
of a model that the pinned ccusage does not know. The other holds the behaviours of a session that the team
means, for the diagnosis of step 7. The numbers of a price are dollars per single token. Each is the number of
the [price page](https://platform.claude.com/docs/en/about-claude/pricing), divided by 1,000,000.

```yaml
const-change-cost:
  pricing_overrides:        # default: none; the plugin's own list, then the model's family, give the price
    claude-example-9-1:     # an example: write the model and the numbers of the page
      inputCostPerToken: 0.000004
      outputCostPerToken: 0.00002
      cacheCreationInputTokenCost: 0.000005    # the page's cache write of 5 minutes
      cacheReadInputTokenCost: 0.0000002
      fastMultiplier: 2     # optional: how many times this price a reply in fast mode costs
  accepted: []              # default: none; behaviours of a session that the team means
```

A price above $0.001 for one token is refused: it was most likely copied per million. A setting that cannot
be read never stops the count. The count goes on without it, says what is wrong and exits 1. The next
session's start says it too.

A change of the module's behaviour is a change of one dial. Each item names what a project may want,
then the dial that gives it.

- **Give a new model its official price.** Set `pricing_overrides` to an entry for the model. Each commit that
  lacked the price is counted again while its transcript stands. The skill `share-costs` tells a session how.
- **Tell the diagnosis that a behaviour is meant.** Set `accepted` to a list of entries, each with three keys:
  `scenario`, `seen` for the name of the end, and `reason`. The diagnosis shows you the entry.

After a change, run `count-costs.sh --all` of step 3. It refuses a key the module does not know. Step 6 says
what the effect report reads from the same file.

## Run and observe

3. **The count** runs by itself, after each turn and at each start. A person can run it:
   ```bash
   sh "<plugin root>/scripts/count-costs.sh" --all
   ```
   A commit is counted once its window is complete, which is when the session has a record dated after
   the commit. Each count is one line. It is made again only where a model of it had no official price, and kept
   only with the same tokens and no worse price. Where it knows no data folder
   to install ccusage into, it says so: start a session in this project, which records the data
   folder, and run it again.
4. **The report**, run by a person or by a session at their word, from anywhere in the clone:
   ```bash
   sh "<plugin root>/scripts/cost-report.sh" [<range>]
   sh "<plugin root>/scripts/cost-report.sh" --trailer <range>
   sh "<plugin root>/scripts/cost-report.sh" --pr <range>
   sh "<plugin root>/scripts/cost-report.sh" --notes <range>
   ```
   The range is such as `main..HEAD`. The plain report lists each commit with its tokens and cost and
   names each commit that is not counted, with the reason. `--trailer` prints the lines for the last
   paragraph of a merge commit's message. Every other trailer of that message joins the same paragraph.
   `--pr` writes a block into the pull request's description
   through `gh`, and prints it where `gh` finds no pull request. Its reasons name no session and no path.
   A model's name can be a path, so the trailers, the block and the notes show only its last part.
   `--notes` writes one git note for each counted commit under `refs/notes/change-cost`.
   The module never pushes: share the notes by `git push <remote> refs/notes/change-cost`, which
   publishes every count and cost. Every cost is a list price, not what anyone paid.
   A model that the pinned ccusage does not know gets the price the project saved, else the official one the
   plugin ships. Else it gets the price of the newest model of its family in those two lists. Such a cost reads
   "about $…", and the line names both models.
   The skill `share-costs` runs `--pr` and `--trailer` for a pull request or a merge that the person asks for.
   A session that cannot ask, such as `claude -p` or mode `dontAsk`, is refused them unless rules or its
   permission mode allow them. These three rules do, in `permissions.allow` or after `--allowedTools`:
   ```text
   Bash(sh "<plugin root>/scripts/cost-report.sh" --trailer *)
   Bash(sh "<plugin root>/scripts/cost-report.sh" --pr *)
   Bash(echo "*$?*")
   ```
   The first two hold the full path in double quotes, as the skill writes it. The third is for a session that
   adds `echo "exit $?"` to the call: without it the rules do not allow the call. In a settings file, write
   each `"` inside a rule as `\"`, or Claude Code drops the whole file. After `--allowedTools`, put each rule
   in single quotes.
   In the project's `.claude/settings.json`, the list `permissions.allow` counts only once a person has
   trusted the folder. `claude -p` never asks for that trust, so on a fresh checkout use `--allowedTools`.
   In a marketplace install the last folder of `<plugin root>` is the version, so the first two rules stop
   matching at every update. Write them anew then, with the new version. With `*` in that folder's place other
   scripts can run too.
   The rule of `--pr` lets the session write the costs into a pull request, where others read them. Leave it
   out where the session must not.
   The skill's merge command also writes the lines into a file with `>>`, and then merges. Each of the two
   needs a rule of its own. The file needs an `Edit` rule for its folder, where a full path starts with two
   slashes: `Edit(//srv/messages/**)` for the folder `/srv/messages`. The merge needs `Bash(git merge *)` or
   `Bash(gh pr merge *)`.
   `--notes` and `setup-commit-log.sh` get no rule, since they wait for a person's word. `count-costs.sh --all`
   gets none, since it can install ccusage with `npm`. Without it, the lines leave out each commit that no pass
   has counted yet, such as one made in the same turn. A price saved in that turn does not reach the lines
   either: they still read "about" until a later pass. Their last line says how many were counted.
5. Where the logs live: the two logs and the file of counts, in the folder `const-change-cost/` of the
   clone's git common directory. Every worktree of the clone shares them: the start log, the commit log
   and the file of counts. They are never committed or pushed, and the module writes no file in the working tree.
   Where the platform's per-plugin data directory is set, everything the hooks and commands print is
   also appended there. It goes to `const-change-cost.jsonl`, one JSON line per print. That directory
   is set only for hooks, so a command run by hand appends nothing there.
6. Optional, the effect report: how often each rule of this module was followed, bypassed or missed.
   Run it from the repository:
   ```bash
   sh <plugin root>/scripts/effect-report.sh --transcripts <dir> --since <YYYY-MM-DD>
   ```
   `<dir>` is the folder where Claude Code keeps this project's session transcripts. A run by hand
   reads sessions only through that folder. The report reads `constitution.yaml` too. It takes the
   kernel keys, the namespaces' territories and, under `const-change-cost`, the keys `severity` and `log_dir`. Leave `log_dir`
   unset: no other part writes to that folder, so the report would find no session there. `--since`
   keeps what happened on or after that date. It blocks nothing and is never red: exit 0 once
   printed, 1 when it could not run.
7. Optional, the diagnosis. It looks at how this module is set up in the project. Type
   `/const-change-cost:diagnose` in a session, or run the checks alone from the repository:
   ```bash
   sh <plugin root>/scripts/diagnose.sh --checks
   ```
   The checks call no model and change nothing. One makes a commit and a merge in a copy, to see whether
   the commit log takes them. The scenarios start short sessions in a copy of the project, on your own
   Claude plan, and only after you say yes to their price. After a run, a second model may read what the
   session wrote. With `--no-reader` you read that yourself. They need macOS and a file you make: one
   line, `CLAUDE_CODE_OAUTH_TOKEN=<token>`, from `claude setup-token`, readable by you alone
   (`chmod 600`). An API key works too, as `ANTHROPIC_API_KEY=<key>`, and is billed. Anthropic's terms name
   no tool of this kind, and they bar developers from using a person's plan on their behalf. Here you
   start it yourself, with your own token. It blocks nothing and is never red.
8. Optional, the fixtures: the install holds no tests. So run
   `python3 -m pytest <kit clone>/modules/const-change-cost/tests -p no:cacheprovider` from a clone of
   the kit, at the commit the install records (`gitCommitSha` in the platform's `installed_plugins.json`). They need git
   2.54 or newer, Node, npm and the network once, to install the pinned ccusage into a scratch folder.

## CLAUDE.md line

9. CLAUDE.md line: none. The skill `/const-change-cost:share-costs` is named by a pointer line. It is
   printed at every session start and given to every subagent at its start, 182 characters each time. The start
   line of step 2 names the skill too.

## What it does not check

What this module does not check: it blocks nothing and no check holds its numbers. It does not count
a commit made before the setup, or one made by a tool that runs no git hook. Nor does it count one
made on a forge's page, or one whose session started before the plugin was enabled. It does not count the tokens of a
compaction, which reach no transcript. It does not count a session whose transcript Claude Code's
cleanup removed (30 days by default) before the window was counted. Nor does it count one whose transcript
moved, until the session's next start or turn end in this clone logs its new place. A cost is the list price, not a bill.

## Uninstall

Uninstall: run `sh "<plugin root>/scripts/setup-commit-log.sh" --remove` first, then remove the plugin.
The logs and the counts stay in the git common directory; delete the folder `const-change-cost/` there
to remove them. Trailers, blocks and notes already shared stay in history and mean what they said.
