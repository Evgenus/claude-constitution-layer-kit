# Install — const-doc-budgets

## Requires

The module needs git, Python 3.12 or newer as `python3`, and the libraries in `requirements.txt`
(`python3 -m pip install -r <plugin root>/requirements.txt`). A missing `python3` or library is
reported by the check with the fix on its first line; nothing is silently skipped.

The shared code is the Python package `constitution-layer-kit`, which brings PyYAML with it. A project
installs it once, for the `python3` its hooks run, at the tag of the highest `REQUIRES` among the entry files:
```bash
python3 -m pip install "git+https://github.com/Evgenus/claude-constitution-layer-kit@constitution-layer-kit-v2.17.0#subdirectory=shared"
```
A line that starts `BROKEN: const-doc-budgets needs the Python package constitution-layer-kit`,
`BROKEN: const-doc-budgets needs constitution-layer-kit` or
`BROKEN: const-doc-budgets was written for constitution-layer-kit` points here.

## Install

1. Install the plugin (marketplace, or `claude --plugin-dir <path to this module>/plugin` for a
   session). One hook after every write, one line at session start while nothing is measured, one
   scan, one history report, two skills. The hook runs after every `Write` and `Edit` of a Markdown
   document a ceiling holds and hands an excess back to the model. It never refuses a write. The
   skill `set-ceilings` is offered to the model when a ceiling is set and when a finding is read. The
   skill `diagnose` is started by you alone (step 12).

<a id="dials"></a>
## Settings

2. **Switch the check on: zero configuration measures nothing.** With no ceiling set, the hook skips
   every write and says why, and the scan counts zero. With no ceiling set, one line at session
   start also says that no document is measured. A number no data stand behind would be a target,
   so the module ships none. Without a `constitution.yaml` every run is a visible skip naming it.
   The dial `ceilings` switches the check on.
3. **What is measured.** The length of a document in characters, as the project's conventions
   define one. It is the Unicode code points of the file read as UTF-8, with a CRLF counted as
   one. It is the whole file — envelope, code, tables and link targets — since a reader loads
   the whole file. Never tokens, never bytes, never lines.
4. **Set the first ceilings from data.** Write each group at `level: warning` with a generous
   `max`, then run the history report over the repository's history:
   ```bash
   sh <plugin root>/scripts/check-budgets.sh --scan --since 2026-01-01
   ```
   It prints, per day and per ceiling, the longest document on the first-parent line of HEAD.
   Then, per ceiling, it prints the window's longest document and the rule of thumb beside the
   number set now. The rule of thumb is that length plus 10 %, rounded up to a multiple of 1,000.
   Put the rule of thumb in `max`
   and the window's first and last day in `window`. A shallow clone is refused: fetch the whole
   history first (`git fetch --unshallow`, or `fetch-depth: 0` in CI).
5. Calibration, in the project's `constitution.yaml`. The file must also name `module_prefix`, as every
   module's dials file does:
   ```yaml
   const-doc-budgets:
     severity: block                  # block: a finding reaches the model as a block after the write; warn: as context
     ceilings:                        # default none: nothing is measured
       - name: records                # kebab-case, unique; a departure names it
         paths: ["docs/records/**"]   # gitignore syntax, or a policy's territory by a YAML alias
         max: 34000                   # characters
         level: warning               # warning: a note, never red; error: a finding
         window:                      # the days of data the number was set from
           from: 2026-01-01
           to: 2026-01-15             # level error needs `to` at least 30 days after `from`
       - name: guide
         paths: ["/CLAUDE.md"]
         max: 24000
         level: warning
         window: {from: 2026-01-01, to: 2026-01-15}
     departures:                      # what stands over its ceiling, where, and why; default none
       - paths: ["docs/records/rec-00[0-3]*.md"]   # a pattern for a kind, a number range, or one file by path
         allow: [records]             # the ceilings lifted there; the others still apply
         reason: accepted records stand as written
     accepted: []                     # behaviours of a session that the team means; see step 12
     # log_dir: .gate-logs            # optional, and the directory must be git-ignored; see step 10
   ```
   A document is held by one ceiling at most. Two entries whose paths both match one document are
   refused, since the verdict would hang on the order of the list. Take the file out of one entry
   with a file pattern and a negation (`docs/**/*.md`, `!docs/records/*.md`). A key of this
   namespace that is none of the above is refused with exit 1. So is a value that is not of its
   shape. Such a value is a name that is not kebab-case or given twice, an empty `paths`, a `max`
   below one, or a level that is neither. It is also a window that is not two dates written
   `YYYY-MM-DD`, or a departure naming no ceiling or with an empty reason. It is also a pattern
   git would read as a comment or as two lines. The message names the key and the fix.
6. **A ceiling blocks only on 30 days of data.** `level: error` on a window shorter than 30 days
   is refused as a configuration failure, at every read. After 30 days of data, run the report
   again, set the number from it, widen the window and move the level to `error`.
7. **A departure is declared, never marked.** A document that must stand over its ceiling is
   named in `departures` with its reason. Nothing is marked in the document, and no pattern hides
   it from its ceiling. A departure can lift nothing — its paths match no document that a ceiling
   it names holds. Such a departure is a note on every scan until it is removed.

A change of the module's behaviour is a change of one dial. Each item names what a project may want,
then the dial that gives it.

- **Measure a group of documents.** Add an entry to `ceilings`, with its `name`, `paths`, `max`,
  `level` and `window` (steps 2, 4 and 5).
- **Change a ceiling's number.** Set the `max` of its entry in `ceilings` (step 4).
- **Make an excess a note, or a finding.** Set the `level` of the entry to `warning` or `error`.
  Level `error` needs 30 days of data in its `window` (step 6).
- **Let one document stand over its ceiling.** Add an entry to `departures`: the paths, the
  ceilings it lifts and the reason (step 7).
- **Get a finding as context, not as a block.** Set `severity` to `warn` (step 8). The write is made
  either way.
- **Keep the log inside the repository.** Set `log_dir` to a git-ignored directory (step 10).
- **Say that a behaviour is meant.** Add an entry to `accepted`. It has three keys: `scenario`, `seen` for
  the name of the end, and `reason`. The diagnosis (step 12) shows you the entry. The gate never judges it.

After a change, run the scan of step 9. It refuses a key the module does not know.

## Adopt on a repository with findings

8. Adoption: `severity: warn` hands a finding of a ceiling at level `error` to the model as
   context and lets the turn go on. It serves while the documents over their ceilings are cut or
   declared. `block` is the default and hands it beside the tool result. Either way the write is
   already made. The scan ignores the dial.

## Run and observe

9. **Run the scan in CI and before a merge**, from anywhere in the repository:
   ```bash
   sh <plugin root>/scripts/check-budgets.sh --scan
   ```
   Exit 0 green, 2 findings, 1 the checker could not run. The scan is red on any finding whatever
   `severity` says; a ceiling at `warning` prints notes and never turns it red. Every scan prints
   one note per ceiling: what it holds, the longest document and the margin left.
10. Output log: everything the check prints is also appended, one JSON line per print (ts,
    module, gate, mode, session, path, transcript, stream, text), to `const-doc-budgets.jsonl`. By default it lives
    in the platform's per-plugin data directory. That directory exists only in hooks, so a scan run by hand logs nothing without `log_dir`. Set `log_dir` to keep it inside the repository;
    the directory must be git-ignored, and the check refuses to run otherwise.
11. Optional, the effect report: how often each rule of this module was followed, bypassed or
    missed. It is not the history report of step 4. Run it from the repository:
    ```bash
    sh <plugin root>/scripts/effect-report.sh --transcripts <dir> --since <YYYY-MM-DD>
    ```
    `<dir>` is the folder where Claude Code keeps this project's session transcripts. Without it, a
    run by hand finds sessions only through the log of step 10, where `log_dir` is set. `--since` keeps what
    happened on or after that date. It blocks nothing and is never red: exit 0 once printed, 1 when
    it could not run.
12. Optional, the diagnosis. It looks at how this module is set up in the project. Type
    `/const-doc-budgets:diagnose` in a session, or run the checks alone from the repository:
    ```bash
    sh <plugin root>/scripts/diagnose.sh --checks
    ```
    The checks call no model and change nothing. The scenarios start short sessions in a copy of the
    project, on your own Claude plan, and only after you say yes to their price. After a run, a second model
    may read what the session wrote. With `--no-reader` you read that yourself. They need macOS and a file
    you make: one line, `CLAUDE_CODE_OAUTH_TOKEN=<token>`, from `claude setup-token`, readable by you alone
    (`chmod 600`). An API key works too, as `ANTHROPIC_API_KEY=<key>`, and each run is then billed.
    Anthropic's terms name no tool of this kind, and they bar developers from using a person's plan on their
    behalf. Here you start it yourself, with your own token. Decide for yourself whether to use your plan so.
    It blocks nothing and is never red.
13. Optional, the fixtures: the install holds no tests. So run them from a clone of the kit at the commit the install records (`gitCommitSha` in the platform's `installed_plugins.json`), `python3 -m pytest <kit clone>/modules/const-doc-budgets/tests -p no:cacheprovider` — all green.

## CLAUDE.md line

14. CLAUDE.md line: none. The rules ride on the check and the skill.

## What it does not check

What this module does not check: whether a long document says what it needs to. It does not check
whether the window a ceiling declares is the data its number came from. Nor does it check how much
one write made a document longer. It does not check a file written by a shell command or another
program, which the hook does not see and the scan does. It does not check a document no ceiling
holds.

## Uninstall

Uninstall: remove the plugin; remove the `const-doc-budgets:` namespace from `constitution.yaml`.
