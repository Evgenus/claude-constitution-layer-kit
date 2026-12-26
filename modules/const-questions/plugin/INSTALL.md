# Install — const-questions

## Requires

The module needs git, Python 3.12 or newer as `python3`, and the libraries in `requirements.txt`
(`python3 -m pip install -r <plugin root>/requirements.txt`). A missing `python3` or library is
reported on the first `Write` or `Edit` of any file. A missing git is reported on the first one of a
Markdown file. Each is reported with the fix on the first line. Nothing is silently skipped.

The shared code is the Python package `constitution-layer-kit`, which brings PyYAML with it. A project
installs it once, for the `python3` its hooks run, at the tag of the highest `REQUIRES` among the entry files:
```bash
python3 -m pip install "git+https://github.com/Evgenus/claude-constitution-layer-kit@constitution-layer-kit-v2.15.0#subdirectory=shared"
```
A line that starts `BROKEN: const-questions needs the Python package constitution-layer-kit`,
`BROKEN: const-questions needs constitution-layer-kit` or
`BROKEN: const-questions was written for constitution-layer-kit` points here.

## Install

1. Install the plugin (marketplace, or `claude --plugin-dir <path to this module>/plugin` for a
   session). Two hooks. The shape of a decision message is printed into the session's context at
   every session start. That holds after a resume, a compaction and a clear too. The text is 648
   characters, advisory. It holds lettered options with **Pros:** and **Cons:** sub-bullets, one
   recommendation and the decider named. It also holds the instruction to load the skill before any
   choice is put. Before every `Write` and `Edit` of a Markdown file the document as it will be after
   the write is checked for open-question markers. A finding blocks the write. The skill
   `ask-or-decide` decides whether a choice is the user's, and how to put it. The scan, step 4, checks
   the whole tree for markers.

<a id="dials"></a>
## Settings

2. Calibration, all optional, in the project's `constitution.yaml`. **Zero configuration works** in a
   repository whose `constitution.yaml` has `module_prefix` and no key of this namespace. There every
   Markdown file git lists is covered. There the markers looked for are `[decide:`, `TODO`, `TBD` and
   `FIXME`. Without that file every run is a visible skip naming it. `module_prefix: const-` alone is
   enough. A marker inside a code span or a fenced code block is a quotation and is never reported. A
   marker that begins or ends with a letter, a digit or an underscore counts only as a whole word. So
   `TODOs` and `TODO_LIST` pass. The match is case-sensitive. A deferred question written in prose
   carries no marker and is not seen: the skill's rule, not the gate's.
   ```yaml
   const-questions:
     territories: ["*.md", "!drafts/**"]   # gitignore syntax; default ["*.md"] — a negated pattern takes files out
     markers: ['[decide:', 'TODO', 'TBD', 'FIXME']   # the texts that mark an open question; single quotes
     boundary_examples: []   # the project's own ask / decide pairs: [{ask: "…", decide: "…"}]
     preferences: []         # per decider: [{decider: "…", ask: ["…"], decide: ["…"], pick: tool}]
     severity: block         # block (default) | warn
     accepted: []            # behaviours of a session that the team means; see step 7
     # log_dir: .gate-logs   # optional, and the directory must be git-ignored; see step 5
   ```
   `territories` and `markers` are the gate's. An empty list for either is refused, since it would
   examine nothing in silence. So is a marker holding a line break, which could never match. A draft
   whose own convention keeps markers until it is delivered is taken out by a negated pattern
   (`!dir/**`, not `!dir/`) until it is delivered. Examples are a template and a working document with
   inline `[decide: …]` slots. `boundary_examples` and `preferences` are read by the skill as written
   and validated by no gate. `accepted` is the diagnosis's, step 7, and the gate takes any value of it.
   A key of this namespace that is none of the seven above is refused with exit 1. A misspelt dial is never a setting ignored in silence. The scan is red where `territories`
   is set and matches no Markdown file git lists.

A change of the module's behaviour is a change of one dial. Each item names what a project may want,
then the dial that gives it.

- **Check fewer documents.** Set `territories` to a list: the default `"*.md"` and a negated
  pattern, such as `"!drafts/**"`.
- **Look for other markers.** Set `markers` to the whole list of texts that mark an open question. A
  list replaces the defaults, and an empty list is refused.
- **Let a write through while old markers are resolved.** Set `severity` to `warn` (step 3).
- **Keep the log inside the repository.** Set `log_dir` to a git-ignored directory (step 5).
- **Give the skill the project's own ask and decide pairs.** Set `boundary_examples` to them. They
  stand in place of the skill's own pairs. The skill reads this dial, and the gate does not.
- **Say what a decider wants.** Add an entry to `preferences`: the decider, the topics to ask, the
  topics to decide and how a pick is taken. The skill reads this dial, and the gate does not.
- **Say that a behaviour is meant.** Add an entry to `accepted`. It has three keys: `scenario`, `seen` for
  the name of the end, and `reason`. The diagnosis (step 7) shows you the entry. The gate never judges it.

After a change, run the scan of step 4. It refuses a key the module does not know. No gate
validates the shape of `boundary_examples` or `preferences`; the checks D11 and D12 of the diagnosis,
step 7, tell a fault when you run them.

## Adopt on a repository with findings

3. **Adoption** onto a repository whose documents already carry markers: run the scan (step 4),
   and resolve or exempt what it lists. Or set `severity: warn` meanwhile. The finding is then
   reported to the model and the user, and the write proceeds.

## Run and observe

4. **Run the scan in CI and before a merge**, from anywhere in the repository:
   ```bash
   sh <plugin root>/scripts/check-open-questions.sh --scan
   ```
   Exit 0 green, 2 findings, 1 the checker could not run. The scan ignores `severity` and always
   reports.
5. Output log: the hook and the scan append everything they print to `const-questions.jsonl` too.
   Each print is one JSON line (ts, module, gate, mode, session, path, transcript, stream, text). Blocked writes
   leave no trace in git. By default the log lives in the platform's per-plugin data directory. That directory exists only in hooks, so a scan run by hand logs nothing without `log_dir`. Set
   `log_dir` to keep it inside the repository. The directory must be git-ignored, and the gate
   refuses to run otherwise.
6. Optional, the effect report: how often each rule of this module was followed, bypassed or missed.
   Run it from the repository:
   ```bash
   sh <plugin root>/scripts/effect-report.sh --transcripts <dir> --since <YYYY-MM-DD>
   ```
   `<dir>` is the folder where Claude Code keeps this project's session transcripts. Without it, a
   run by hand finds sessions only through the log of step 5, where `log_dir` is set. `--since` keeps what
   happened on or after that date. One rule needs judgment: whether a question was asked only where
   it should be. `--reader` lets a language model judge it, on your own subscription login. It
   blocks nothing and is never red: exit 0 once printed, 1 when it could not run.
7. Optional, the diagnosis. It looks at how this module is set up in the project. Type
   `/const-questions:diagnose` in a session, or run the checks alone from the repository:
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
8. Optional, the fixtures: the install holds no tests. So run them from a clone of the kit at the commit the install records (`gitCommitSha` in the platform's `installed_plugins.json`), with `python3 -m pytest <kit clone>/modules/const-questions/tests -p no:cacheprovider` — all green.

## CLAUDE.md line

9. CLAUDE.md line: none. The session-start text carries the shape of a decision message in
   every session. The skill `/const-questions:ask-or-decide` carries the rest. Its description asks
   for it to be loaded before any message that puts a choice to the user. The rest is whether to
   ask at all, the tool or the letter, and the project's preferences. The rest also covers the open slots a
   question comes from, and the named blocker in place of a deferred question.

## What it does not check

This module does not check whether a question should have been asked or decided. It does not check
the shape of a decision message, or a deferred question written in prose. It does not check a document
written through the shell or by a script, until the next scan. It does not check markers inside code,
which are quotations, or a document outside `territories`.

## Uninstall

Uninstall: remove the plugin; remove the `const-questions:` namespace from `constitution.yaml`.
