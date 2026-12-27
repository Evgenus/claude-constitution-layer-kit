# Install — const-decision-records

## Requires

The module needs git, Python 3.12 or newer as `python3`, and the libraries in `requirements.txt`
(`python3 -m pip install -r <plugin root>/requirements.txt`). A missing one is reported at session
start and on the first `Write` or `Edit` of any file, with the fix on the first line. Nothing is silently
skipped.

The shared code is the Python package `constitution-layer-kit`, which brings PyYAML with it. A project
installs it once, for the `python3` its hooks run, at the tag of the highest `REQUIRES` among the entry files:
```bash
python3 -m pip install "git+https://github.com/Evgenus/claude-constitution-layer-kit@constitution-layer-kit-v2.15.0#subdirectory=shared"
```
A line that starts `BROKEN: const-decision-records needs the Python package constitution-layer-kit`,
`BROKEN: const-decision-records needs constitution-layer-kit` or
`BROKEN: const-decision-records was written for constitution-layer-kit` points here.

## Install

1. Install the plugin (marketplace, or `claude --plugin-dir <path to this module>/plugin` for a
   session). Two hooks. At every session start — startup, resume, clear, compaction, fork — the
   plugin prints one line into the model's context while `record_policies` names nothing, saying so.
   It prints one too while a record policy is named and the file names no `root_policy`. The
   transcript does not show it. Once both are named, it prints nothing at session start. The
   write-time hook fires on every `Write` and `Edit`. It examines Markdown files governed by a record
   policy and nothing else.

<a id="dials"></a>
## Settings

2. **Switch the check on: name the record policy.** A document is a decision record because
   a policy for decision records governs it. The module ships no policy and guesses none:
   until `record_policies` names one, every run prints `0 documents examined` and says why.
   In the project's `constitution.yaml`:
   ```yaml
   module_prefix: const-
   root_policy: <path of the policy for policies>
   <id of your decision-record policy>:      # the policy's own namespace: where records live
     territory: ["<pattern>"]
   const-decision-records:
     record_policies: [<id of your decision-record policy>]
     severity: block      # block (default) | warn — warn reports the finding and lets the write through
     accepted: []         # behaviours of a session that the team means; see step 8
     # log_dir: .gate-logs   # optional, and the directory must be git-ignored; see step 6
   ```
   With no `constitution.yaml`, or no `root_policy` in it, nothing is claimed and nothing is
   checked. The policy itself is a document with that id, inside the root policy's territory. Until it
   exists, the gate prints a note and claims nothing.
3. Optional calibration read by the skills, not by the gate — the agent reads these keys as
   written, and no gate validates their shape. The diagnosis of step 8 does:
   ```yaml
   const-decision-records:
     boundary_examples:             # the project's own routine / recorded pairs
       - routine: <a call that is cheap to revert here>
         recorded: <its neighbour that is not>
     deciders:                      # who may decide at each stakes level
       process: [<person or role>]
       product: [<person or role>]
       architecture: [<person or role>]
     note_trailer: <Trailer-Key>    # if routine notes carry a theme trailer in commit messages
   ```

A change of the module's behaviour is a change of one dial. Each item names what a project may want,
then the dial that gives it.

- **Switch the check on.** Add the id of the decision-record policy to `record_policies` (step 2).
  Until then nothing is examined.
- **Let a write through while old records are fixed.** Set `severity` to `warn` (step 4).
  The default is `block`.
- **Keep the log inside the repository.** Set `log_dir` to a git-ignored directory (step 6).
- **Give the skills the project's own examples.** Set `boundary_examples` to pairs of a routine call
  and its recorded neighbour. They stand in place of the skill's own pairs. The skills read it, not
  the gate.
- **Name who decides at each stakes level.** Set `deciders` per level. The skills read it,
  not the gate. Where a level is empty, the skill asks who decides.
- **Name the trailer of routine notes.** Set `note_trailer` to the trailer key. The promotion
  skill reads it, not the gate.
- **Say that a behaviour is meant.** Add an entry to `accepted`. It has three keys: `scenario`, `seen` for
  the name of the end, and `reason`. The diagnosis (step 8) shows you the entry. The gate never judges it.

After a change, run the scan of step 5. Once the dials file names `root_policy`, it refuses a key
the module does not know.

## Adopt on a repository with findings

4. Adoption, onto a repository that already holds records: `severity: warn` reports a finding
   to Claude and to the user and lets the write through. Set it while the records written before
   the module are fixed. `block` is the default.

## Run and observe

5. Backstop for writes the hook cannot see (shell edits, other tools, other people): run the
   scan on demand and in CI:
   ```bash
   sh <plugin root>/scripts/check-decision-record.sh --scan
   ```
   Exit 0 green, 2 findings, 1 the checker could not run. The scan ignores `severity`. A record policy
   whose territory matches none of the files scanned earns a note, and the exit code stays as it was.
   The skill `record-decision` runs this scan too, after a shell edit of a record. A session that cannot ask,
   such as `claude -p` or mode `dontAsk`, is refused it unless rules or its permission mode allow it. These
   two rules do, in `permissions.allow` or after `--allowedTools`:
   ```text
   Bash(sh "<plugin root>/scripts/check-decision-record.sh" *)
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
   matching at every update. Write it anew then, with the new version. With `*` in that folder's place other
   scripts can run too.
6. Output log: everything the gate prints is also appended to `const-decision-records.jsonl`,
   one JSON line per print (ts, module, gate, mode, session, path, transcript, stream, text). Blocked
   writes, warnings and configuration failures leave no trace in git, so this is where they
   survive. By default it lives in the platform's per-plugin data directory, outside the
   repository. That directory exists only in hooks, so a scan run by hand logs nothing without `log_dir`. Set `log_dir` to keep it inside the repository instead; the directory must
   be git-ignored, and the gate refuses to run otherwise. The log rotates at 1 MiB.
7. Optional, the effect report: how often each rule of this module was followed, bypassed or missed.
   Run it from the repository:
   ```bash
   sh <plugin root>/scripts/effect-report.sh --transcripts <dir> --since <YYYY-MM-DD>
   ```
   `<dir>` is the folder where Claude Code keeps this project's session transcripts. Without it, a
   run by hand finds sessions only through the log of step 6, where `log_dir` is set. `--since` keeps what
   happened on or after that date. One rule needs judgment: whether a ruling made in chat at
   recorded stakes became a record. `--reader` lets a language model judge it, on your own
   subscription login. It blocks nothing and is never red: exit 0 once printed, 1 when it could not
   run.
8. Optional, the diagnosis. It looks at how this module is set up in the project. Type
   `/const-decision-records:diagnose` in a session, or run the checks alone from the repository:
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
9. Optional, the fixtures: the install holds no tests. So run them from a clone of the kit at the commit the install records (`gitCommitSha` in the platform's `installed_plugins.json`), `python3 -m pytest <kit clone>/modules/const-decision-records/tests -p no:cacheprovider` — all green.

## CLAUDE.md line

10. CLAUDE.md line: none. The skills `/const-decision-records:record-decision` and
   `/const-decision-records:promote-recurring-notes` load on their own when a ruling is
   being made or commit notes are being reviewed.

## What it does not check

What this module does not check: the rest of the envelope (`id`, `title`, `status`) and
which policy governs a document. When module `const-meta-types` is installed beside this
one, both are guarded there; alone, this gate lets a record with a malformed `id` through.

## Uninstall

Uninstall: remove the plugin; remove the `const-decision-records:` namespace from
`constitution.yaml` if present.
