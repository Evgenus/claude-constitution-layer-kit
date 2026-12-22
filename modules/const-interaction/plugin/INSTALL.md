# Install — const-interaction

## Requires

The module needs git, Python 3.12 or newer as `python3`, and the libraries in `requirements.txt`
(`python3 -m pip install -r <plugin root>/requirements.txt`). A missing `python3` or library is
reported on the first shell command of a session and at session start. Each report has the fix on the
first line. Nothing is silently skipped.

The shared code is the Python package `constitution-layer-kit`, which brings PyYAML with it. A project
installs it once, for the `python3` its hooks run, at the tag of the highest `REQUIRES` among the entry files:
```bash
python3 -m pip install "git+https://github.com/Evgenus/claude-constitution-layer-kit@constitution-layer-kit-v2.12.0#subdirectory=shared"
```
A line that starts `BROKEN: const-interaction needs the Python package constitution-layer-kit`,
`BROKEN: const-interaction needs constitution-layer-kit` or
`BROKEN: const-interaction was written for constitution-layer-kit` points here.

## Install

1. Install the plugin (marketplace, or `claude --plugin-dir <path to this module>/plugin` for a
   session). Two hooks. At every session start — startup, resume, clear, compaction, fork — the plugin
   prints its rules for every reply into the model's context. They are about 2,500 characters with the verbosity line, and the
   transcript does not show them. The value of `verbosity` follows them. At `severity: warn` with a list that gates, one line says that a listed command runs unasked. Then comes one line when the
   destructive-command gate examines nothing in the session's repository. Then comes one line for each plain command of the default list that your `destructive` list lets pass. Such a command is a default's words with one of its flags, or alone where it has none, such as `git reset --hard`. Where the printer counts the start text over the platform's cap of 10,000 characters, the commands stand in one line. After them, one line says that only plain commands are named. Another form of a default may pass with no line, such as `rm -rf build` under the entries `[rm, -r]`, `[rm, -R]` and `[rm, --recursive]`. Then comes one line for each
   default wrapper or shell your dials drop or replace. Last come any `boundary_examples`
   pairs. Before every `Bash` command the gate reads the command.
   Where a subcommand matches a listed destructive pattern, it asks the platform to prompt you with the
   reason, labelled with the plugin's name. The reason says what matched, why the act is hard to reverse
   and the reversible alternative. The gate also asks about a command it cannot read to its end within
   its bounds. It asks too about one whose quote or expansion never ends for the gate, if the words of a
   listed command stand in it. You confirm at the prompt, once per command. Where no prompt can be
   shown, in a headless session, the platform denies the command with that reason and the model waits.
   On a busy machine the gate may have no answer in time, 30 to 50 seconds. Then it asks about the command
   unread, a harmless one too. With `severity: warn`, an empty `destructive` list or no `constitution.yaml`
   it does not ask, if it has seen that by then.

<a id="dials"></a>
## Settings

2. **Zero configuration works** in a repository whose `constitution.yaml`
   has `module_prefix` and no key of this namespace. There the default list gates a forced push, `git push --delete`, a hard reset, a forced checkout, `git checkout --`, a forced `git switch`, `git restore`,
   `git clean -f`, `git branch -D` and `-f`, `git stash drop` and `clear`, `git rebase`, `git filter-branch`,
   `git filter-repo`, `git reflog expire`, `git gc --prune=now` and a recursive `rm`. The list scan
   covers every Markdown file git lists with the default handle forms. Without that file every run
   is a visible skip naming it, and the session-start line says so. The command is read as the platform reads it for its own rules. It is split on `&&`, `||`,
   `;`, `|`, `&` and newlines outside quotes. The contents of `$(…)` and backticks and the string
   after the `-c` of a shell are examined too. The wrappers of the dial `wrappers` are stripped with their own
   options, and a shell keyword is stripped. A program path is reduced to its name, and the options between a
   program and its verb are stepped over. The defaults of `wrappers` are `time`, `nohup`, `command`,
   `builtin`, `noglob`, `exec`, `xargs`, `sudo`, `doas`, `env`, `nice`, `stdbuf`, `timeout`,
   `busybox`, `setsid`, `ionice`, `taskset`, `caffeinate`, `flock` and `chrt`. Those of `shells` are
   `bash`, `sh`, `zsh`, `dash`, `ksh`, `fish`, `ash`, `mksh`, `yash`, `posh`, `csh` and `tcsh`, each
   read with its own options. A command built from a variable, an `eval`, a
   here-string or an interpreter's `-c` string hides its verb. So does a wrapper or a shell no
   dial names, such as `uv run`. The explain (step 5) shows the reading. A flag matches anywhere after the words and before a `--`: a short one
   inside a cluster (`rm -rf`), a long one as the whole token (`--force`, never
   `--force-with-lease`).
3. Calibration, all optional, in the project's `constitution.yaml`:
   ```yaml
   const-interaction:
     # destructive:            # a list replaces the whole default list of step 2; leave the key out to keep it; [] gates nothing
     #   - command: [git, push]
     #     flags: [--force, -f]  # optional: any one matching; without it the words alone match
     #     teach: a forced push rewrites the branch on the remote for every other clone
     #     alternative: push with --force-with-lease, or a new branch and a pull request
     wrappers: []              # the programs the reader strips; [] keeps the defaults; an entry adds one or, by its command, replaces one: {command: [uv, run], with_value: [--with]}; shell_text: true where a shell runs its command_flags string; {command: [sudo], drop: true} removes one
     shells: []                # the shells whose -c strings are read, as for wrappers: {command: [elvish], command_flags: [-c]}
     territories: ["*.md", "!docs/archive/**"]   # gitignore syntax; the list scan's documents; default ["*.md"]
     handles: ['[0-9]+\.', '[A-Z]\.', '[a-z]\.', '[a-z][0-9]+\.', '[A-Z]+[0-9]+[a-z]?\b', '[A-Z]-[a-z]\b', '\*\*[^*]+\*\*']
     boundary_examples: []     # the project's own pairs, printed at session start: [{violates: "…", complies: "…"}]
     verbosity: triggered      # the one value: assumption and restatement lines only when triggered
     severity: block           # block (default) | warn
     accepted: []              # behaviours of a session that the team means; see step 9
     # log_dir: .gate-logs     # optional; see step 7
   ```
   `destructive` is a list of entries — `command` a list of words, `flags` optional, `teach` and
   `alternative` texts. A malformed entry is refused naming it. So is an entry whose words the
   reader does not read as written, such as `[sudo, rm]` or a program path; write `[rm]`. A flag after one dash is one letter, matched inside any cluster: write `-r`, never `-rf`.
   `wrappers` and `shells` are lists of entries too. They are merged with their defaults by
   command, a default is removed only by `drop: true`, and each removal or replacement is said at
   session start. An entry that would load and do nothing is refused. `handles` are regular
   expressions matched at the start of an item's text, after an optional anchor and bold marker.
   A project whose documents key items by a bold label, a link or a code span adds those
   forms (`'\*\*[^*]+\*\*'`, `'\[[^\]]+\]\('`, `` '`[^`]+`' ``). Write each pattern in single
   quotes. In double quotes YAML turns `\b` into another character, `\_` into a no-break space
   and `\x2e` into a dot. `territories` takes a negated
   pattern to leave out a document a later rule may not edit. An empty `territories` or `handles`
   is refused, since it would examine nothing or find everything red in silence. A key of this
   namespace that is none of the ten above is refused with exit 1. A misspelt dial is never a
   setting ignored in silence.

A change of the module's behaviour is a change of one dial. Each item names what a project may want,
then the dial that gives it.

- **Gate another command, or none.** Give `destructive` a list of entries, which replaces the default
  list. An empty list gates nothing.
- **Read a program the gate does not see through.** Add an entry to `wrappers`, or to `shells` for a
  shell, with its command words. A shell's entry also names its `command_flags`.
- **Stop reading a default wrapper or shell.** Add an entry to `wrappers` or `shells` with the
  command and `drop: true`.
- **Check fewer documents.** Set `territories` to a list: the default `"*.md"` and a negated
  pattern, such as `"!docs/archive/**"`.
- **Count another form as a list item's handle.** Set `handles` to the whole list of forms: the
  defaults and yours, each a regular expression in single quotes. A list replaces the defaults.
- **Print the project's own pairs at session start.** List them in `boundary_examples`.
- **Nothing to change yet.** The dial `verbosity` takes one value, `triggered`, which is the
  default.
- **Let a command run while old scripts are fixed.** Set `severity` to `warn` (step 4).
- **Keep the log inside the repository.** Set `log_dir` to a git-ignored directory (step 7).
- **Say that a behaviour is meant.** Add an entry to `accepted`. It has three keys: `scenario`, `seen` for
  the name of the end, and `reason`. The diagnosis (step 9) shows you the entry. The gate never judges it.

After a change, run the scan of step 5. It refuses a key the module does not know and names the
keys it reads.

## Adopt on a repository with findings

4. **Adoption** onto a repository whose scripts the list would stop at every turn: set
   `severity: warn` meanwhile. The match is then reported to the model and the user, and the
   command runs. Session start says so. Or tune `destructive`. Onto a repository whose documents carry unhandled lists:
   run the scan (step 5), fix or exempt what it lists.

## Run and observe

5. **Run the list scan in CI and before a merge**, from anywhere in the repository:
   ```bash
   sh <plugin root>/scripts/check-list-handles.sh --scan
   ```
   Exit 0 green, 2 findings, 1 the checker could not run. To see what the list does to a
   command without running it:
   ```bash
   sh <plugin root>/scripts/check-destructive.sh --scan --command 'git push --force origin main'
   ```
6. CLAUDE.md line: none. The rules ride on the session-start hook; the gate on the shell hook. A
   consumer that cannot run hooks may copy `scripts/rules.txt` into the project's own `CLAUDE.md`
   by hand, as a fallback. The copy drifts on every version bump and the gate does not run — say so in the copy.
7. Output log: everything the hooks and the scans print is also appended to `const-interaction.jsonl`,
   one JSON line per print. The fields of a line are ts, module, gate, mode, session, path, transcript, stream and text. A prompt's reason and a denied command leave no trace in git. By default it lives in the
   platform's per-plugin data directory. That directory exists only in hooks, so a scan run by hand logs nothing without `log_dir`. Set `log_dir` to keep it inside the repository. The
   directory must be git-ignored, and the gate refuses to run otherwise.
8. Optional, the effect report: how often each rule of this module was followed, bypassed or missed.
   Run it from the repository:
   ```bash
   sh <plugin root>/scripts/effect-report.sh --transcripts <dir> --since <YYYY-MM-DD>
   ```
   `<dir>` is the folder where Claude Code keeps this project's session transcripts. Without it, a
   run by hand finds sessions only through the log of step 7, where `log_dir` is set. `--since` keeps what
   happened on or after that date. One rule needs judgment: that the last reply before each of
   your messages keeps the rules of step 1. `--reader` lets a language model judge it, on your own subscription login. It blocks
   nothing and is never red: exit 0 once printed, 1 when it could not run.
9. Optional, the diagnosis. It looks at how this module is set up in the project. Type
   `/const-interaction:diagnose` in a session, or run the checks alone from the repository:
   ```bash
   sh <plugin root>/scripts/diagnose.sh --checks
   ```
   The checks call no model and change nothing. The scenarios start short sessions in a copy of the
   project, on your own Claude plan, and only after you say yes to their price. They need macOS and a file
   you make: one line, `CLAUDE_CODE_OAUTH_TOKEN=<token>`, from `claude setup-token`, readable by you alone
   (`chmod 600`). An API key works too, as `ANTHROPIC_API_KEY=<key>`, and each run is then billed.
   Anthropic's terms name no tool of this kind, and they bar developers from using a person's plan on their
   behalf. Here you start it yourself, with your own token. Decide for yourself whether to use your plan so.
   It blocks nothing and is never red.
10. Optional, the fixtures: the install holds no tests. So run them from a clone of the kit at the commit the install records (`gitCommitSha` in `installed_plugins.json`), `python3 -m pytest <kit clone>/modules/const-interaction/tests -p no:cacheprovider` — all green.

## What it does not check

What this module does not check: a command given to the `PowerShell` tool, since the gate is wired
to `Bash` alone. It does not check a destructive act the list does not name. Such an act is an interpreter
one-liner, a script file, a shell function or alias. It is also a deletion through a file tool, or a database
statement inside a quoted argument. It does not check a pattern that needs an argument
value, such as `git checkout` of any path. It does not check whether a reply matched its question's shape, listed its assumptions or softened a
finding. Nor does it check an item keyed by prose alone, or by a form the `handles` dial does not name, or a document
outside `territories`.

## Uninstall

Uninstall: remove the plugin; remove the `const-interaction:` namespace from `constitution.yaml`. Remove
any copy of `rules.txt` from `CLAUDE.md` too.
