# Install — const-referencing

## Requires

The module needs git. It requires Python 3.12 or newer as `python3`, with the libraries in `requirements.txt`
(`python3 -m pip install -r <plugin root>/requirements.txt`). It also requires `lychee` 0.24.2 or newer on
`PATH` (<https://lychee.cli.rs/installation/>), in every session and on the CI runner.
That binary is needed there, since the check after a write and the scan both ask it whether links resolve. A missing `python3` or
library is reported on the first `Write` or `Edit` of any file. A missing git or `lychee` is reported on the
first one of a Markdown file. Each report has the fix on the first line; nothing is silently skipped.
Without `lychee` the forms of references are still checked and blocked. Whether they resolve is
not, and every write says so until it is installed.

The shared code is the Python package `constitution-layer-kit`, which brings PyYAML with it. A project
installs it once, for the `python3` its hooks and commands run, at the tag of the highest `REQUIRES`
among the entry files:
```bash
python3 -m pip install "git+https://github.com/Evgenus/claude-constitution-layer-kit@constitution-layer-kit-v2.12.0#subdirectory=shared"
```
A line that starts `BROKEN: const-referencing needs the Python package constitution-layer-kit`,
`BROKEN: const-referencing needs constitution-layer-kit` or
`BROKEN: const-referencing was written for constitution-layer-kit` points here.

## Install

1. Install the plugin (marketplace, or `claude --plugin-dir <path to this module>/plugin` for a
   session). It has five hooks. Before every `Write` and `Edit` of a Markdown file the forms of its
   references are checked, and a finding blocks the write. After it the whole tree is checked
   and what the write broke is reported. This cannot block, since the write has happened. At
   session start two sentences about references in chat are added to the session's context. A
   pointer line that names the skill `referencing` is added at session start and at each subagent's
   start.

<a id="dials"></a>
## Settings

2. **Zero configuration works** in a repository whose `constitution.yaml` has `module_prefix`,
   whatever else it says: every Markdown file git lists is covered. Without that file every run is a visible
   skip naming it; `module_prefix: const-` alone is enough. Covered documents are checked for three forms. The first is a
   covered document's id in backticks outside a link. The second is a link whose text is such an id and
   whose target is another file. The third is a path on one machine. That is a path into a user's home directory as macOS, Linux and Windows lay it
   out, or a `file:` link. Other absolute paths are not judged. The third is read
   inside code and comments too, where every other check of form leaves code alone. Covered
   documents are checked too for three breaks. One is a link target that does not exist. One is an anchor that does not
   exist. The last is a link that resolves only through a heading's generated name instead of an anchor
   written in the target.
3. Calibration, all optional, in the project's `constitution.yaml`:
   ```yaml
   const-referencing:
     territories: ["*.md", "!vendor/**"]   # gitignore syntax; default ["*.md"]
     governed_only: false      # true: only documents a policy governs; needs root_policy
     heading_anchors: refuse   # refuse (default) | allow — see adoption, step 4
     bare_ids: refuse          # refuse (default) | allow — for ids that are everyday words
     local_paths: refuse       # refuse (default) | allow — for documents that must show a home directory
     severity: block           # block (default) | warn
     # log_dir: .gate-logs     # optional, and the directory must be git-ignored; see step 7
     lanes:                    # the project's own bare forms; none by default
       - pattern: '\bREQ-[0-9]+\b'
         names: a requirement
         fix: '[REQ-7](<path to the document that defines them>#req-7)'
         home: ["<pattern of that document>"]
     mentions:                 # ids named outside Markdown; none by default; scan only
       - pattern: '\brfc-[0-9]{4}-[a-z0-9-]+'
         files: ["<patterns of the files that name documents>"]
     accepted: []              # behaviours of a session that the team means; see step 9
   ```
   A key of this namespace that is none of those above is refused with exit 1. A misspelt dial
   is never a setting ignored in silence.
   A negated pattern takes documents out: `"!vendor/**"` after `"*.md"` leaves a whole tree
   uncovered. `"!vendor/"` does not — it names the directory, and the files inside it still
   match `"*.md"`. Where `territories` is set and matches no Markdown file git lists, the scan is red.
   A lane declares a form the project writes as a link everywhere but in its home documents.
   Its key `pattern` finds it where it stands bare, outside links, code and the YAML block that opens
   a file. The keys `names` and `fix` fill the finding (`'REQ-7' cites a requirement by a bare handle` …
   `write it as a link: [REQ-7](…)`). The reason the finding gives is the plugin's own and
   cannot be replaced. A `home` whose patterns match no Markdown file git lists is red in the scan too.
   **Write a pattern in single quotes**: there a backslash stands for
   itself. In double quotes YAML reads `\b` as a backspace. A pattern holding such a
   character is a configuration failure, since compiled it would match nothing and pass in
   silence. A pattern that is no regular expression is a configuration failure that quotes the
   compiler. A mention's `pattern` says how a document's id looks where a script or a
   configuration file names it. Its whole match must be the id of a covered document. Without
   `files` every file git lists that is no Markdown, no link and not binary is read.
   Where the patterns of `files` match none of those, the scan is red.
   Fixtures and examples are read too, so name the places that mean it.

A change of the module's behaviour is a change of one dial. Each item names what a project may want,
then the dial that gives it.

- **Check fewer documents.** Set `territories` to a list: the default `"*.md"` and a negated
  pattern, such as `"!vendor/**"`.
- **Check only the documents a policy governs.** Set `governed_only` to `true`. It needs `root_policy`.
- **Let links go through headings.** Set `heading_anchors` to `allow` (step 4).
- **Let an id stand bare where it is an everyday word.** Set `bare_ids` to `allow`.
- **Show a home directory in a document.** Set `local_paths` to `allow`.
- **Let a write through while old documents are fixed.** Set `severity` to `warn` (step 4).
- **Hold a form of the project's own to a link.** Add an entry to `lanes`: its pattern, its
  names, its fix and, where it has them, its home documents.
- **Find ids that scripts and configuration name.** Add an entry to `mentions`. It works in the
  scan only.
- **Keep the log inside the repository.** Set `log_dir` to a git-ignored directory (step 7).
- **Say that a behaviour is meant.** Add an entry to `accepted`. It has three keys: `scenario`, `seen` for
  the name of the end, and `reason`. The diagnosis (step 9) shows you the entry. The gate never judges it.

After a change, run the scan of step 5. It refuses a key the module does not know.

## Adopt on a repository with findings

4. Adopting a repository whose links already exist: set `severity: warn` so that nothing is
   blocked. Set `heading_anchors: allow` too if its links go through headings, as most repositories'
   do. Run the scan; repair what does not resolve first. Then convert heading links at your own
   pace — an `<a id="key"></a>` line before the heading, the key cited — and remove `allow`
   when the scan is green without it.

## Run and observe

5. Backstop for what the hooks cannot see: `git mv`, shell edits, other tools and other people.
   The scan is that backstop, and also **the gate for whether references resolve**. Run the scan on demand, and in CI on every
   pull request, on a runner with `lychee` installed:
   ```bash
   sh <plugin root>/scripts/check-references.sh --scan
   ```
   Exit 0 green, 2 findings, 1 the checker could not run. The scan ignores `severity`. The
   plugin starts `lychee` itself, outside the repository and with its own configuration. A
   `lychee.toml` or a `.lycheeignore` of the project's has no effect on this check. None of
   the options of `lychee` is a dial.
   The skill `referencing` runs this scan too. A session that cannot ask, such as `claude -p` or mode
   `dontAsk`, is refused it unless rules or its permission mode allow it. These two rules do, in
   `permissions.allow` or after `--allowedTools`:
   ```text
   Bash(sh "<plugin root>/scripts/check-references.sh" *)
   Bash(echo "*$?*")
   ```
   The first holds the full path in double quotes, as the skill writes it. The second is for a session that
   adds `echo "exit $?"` to the call: without it the rules do not allow the call. A call that also does
   something else, such as a merge, needs a rule for that part too. In a settings file, write each `"`
   inside a rule as `\"`, or Claude Code drops the whole file. After `--allowedTools`, put each rule in
   single quotes.
   In the project's `.claude/settings.json`, the list `permissions.allow` counts only once a person has
   trusted the folder. `claude -p` never asks for that trust, so on a fresh checkout use `--allowedTools`.
   In a marketplace install the last folder of `<plugin root>` is the version, so the first rule stops
   matching at every update. Write it anew then, with the new version. With `*` in that folder's place the
   rule can let the mover run too, and step 6 says what that opens.
6. Moving or renaming a document: `sh <plugin root>/scripts/move-document.sh <old> <new>` moves
   it with `git mv`. It repairs every covered document's links to it and its own. It lists, and does
   not change, what names the old path elsewhere in any text file git lists, covered or not.
   It ends with the scan. After a move made by hand: `--moved <old> <new>`. To point every
   link whose text is a document's id at that document: `--ids`. The skill `/const-referencing:referencing` carries the procedure.
   Give the paths from the folder where you run the command. Exit 0: the move was made and the tree
   is green. Exit 2: the move was made and the scan reports findings. Exit 1: the move was refused,
   or it stopped midway, and the last line says which.
   A session that cannot ask is refused the mover as well, and this note gives no rule for it. A rule for the
   mover lets the session move any file git tracks. With it, the session can take away the project's
   permission file, or put another in its place, hooks included. It can also put a script into a folder
   of the project that git's `core.hooksPath` names. The same session can then run by them. An `Edit` deny
   rule does not stop the mover. Leave such a rule out where that is too much, and let a person make the move.
7. Output log: everything the gate and the mover print is also appended to `const-referencing.jsonl`,
   one JSON line per print. The fields of a line are ts, module, gate, mode, session, path, transcript, stream and text. The log is kept because
   blocked writes and reports after a write leave no trace in git. By default it lives
   in the platform's per-plugin data directory. That directory is set only for hooks: a scan or a
   move run by hand writes no log unless `log_dir` is set. Set `log_dir` to keep it inside the repository.
   The directory must be git-ignored, and the gate refuses to run otherwise.
8. Optional, the effect report: how often each rule of this module was followed, bypassed or missed.
   Run it from the repository, with `lychee` installed:
   ```bash
   sh <plugin root>/scripts/effect-report.sh --transcripts <dir> --since <YYYY-MM-DD>
   ```
   `<dir>` is the folder where Claude Code keeps this project's session transcripts. Without it, a
   run by hand finds sessions only through the log of step 7, where `log_dir` is set. `--since` keeps what
   happened on or after that date. It blocks nothing and is never red: exit 0 once printed, 1 when
   it could not run.
9. Optional, the diagnosis. It looks at how this module is set up in the project. Type
   `/const-referencing:diagnose` in a session, or run the checks alone from the repository:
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
10. Optional, the fixtures: the install holds no tests. So run them from a clone of the kit at the commit the install records (`gitCommitSha` in the platform's `installed_plugins.json`). The command is `python3 -m pytest <kit clone>/modules/const-referencing/tests -p no:cacheprovider`, and all are green.

## CLAUDE.md line

11. CLAUDE.md line: none. The rule about chat arrives through the session-start hook. The skill
   is named by a pointer line of 209 characters printed at session start. The same line names it at the
   start of every subagent. The line after the count line of every red of the gate names it too.

## What it does not check

This module does not check remote links, since the check is offline. It does not check links inside code, or links
a template or a script assembles. It does not check whether a path link should have been an id link. It does not check anchors
inside files that are not covered Markdown, or the rest of a document's YAML block. It does not check chat
replies themselves: the two sentences shape them, and nothing inspects them.

## Uninstall

Uninstall: remove the plugin; remove the `const-referencing:` namespace from
`constitution.yaml`. Documents keep their links and anchors.
