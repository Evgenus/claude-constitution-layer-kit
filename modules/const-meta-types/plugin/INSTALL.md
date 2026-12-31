# Install — const-meta-types

## Requires

The module needs git, Python 3.12 or newer as `python3`, and the libraries in `requirements.txt`
(`python3 -m pip install -r <plugin root>/requirements.txt`). A missing one is reported on the
first `Write` or `Edit` of any file, with the fix on the first line; nothing is silently skipped.

The shared code is the Python package `constitution-layer-kit`, which brings PyYAML with it. A project
installs it once, for the `python3` its hooks run, at the tag of the highest `REQUIRES` among the entry files:
```bash
python3 -m pip install "git+https://github.com/Evgenus/claude-constitution-layer-kit@constitution-layer-kit-v2.17.0#subdirectory=shared"
```
A line that starts `BROKEN: const-meta-types needs the Python package constitution-layer-kit`,
`BROKEN: const-meta-types needs constitution-layer-kit` or
`BROKEN: const-meta-types was written for constitution-layer-kit` points here.

## Install

1. Install the plugin (marketplace, or `claude --plugin-dir <path to this module>/plugin` for a
   session). It brings five parts.
   - The gate: a hook that fires before every `Write` and `Edit`. It examines Markdown files inside
     the territories declared in the repository's `constitution.yaml` and nothing else. Every red of
     the gate carries, after its count line, a line naming the skill.
   - The pointer to the skill: a hook at session start prints one pointer line, 182 characters,
     advisory, naming the skill `/const-meta-types:choose-meta-type` and its moment. A hook at each
     subagent's start gives the same line to that subagent.
   - The pointer to the governing policy: one advisory line in the model's context. The first write
     of a session that passes for a document of a policy adds it. The line names the policy's path
     and, where the policy has a rule named Enforcement, that rule's anchor. Such a rule is written
     `<a id="<anchor>"></a>**Enforcement.**`, the full stop optional, and the first such rule in the
     policy is named. A policy without one earns the path alone. The line is said once per session,
     repository and policy, remembered in the memo of step 5. With no log location, or an event that
     names no session, there is no memo entry and nothing is pointed.
   - The skill `choose-meta-type`, which helps to pick the type of a document.
   - The skill `diagnose`, which looks at this setup with you. It runs only when you type it (step 7).

<a id="dials"></a>
## Settings

2. Optional calibration in the project's `constitution.yaml`; defaults apply otherwise.
   The module works with zero configuration (with no `constitution.yaml`, or no
   `root_policy` in one that names `module_prefix`, nothing is claimed and nothing is checked):
   ```yaml
   const-meta-types:
     severity: block      # block (default) | warn — warn reports the finding and lets the write through
     accepted: []         # behaviours of a session that the team means; see step 7
     # log_dir: .gate-logs   # optional, and the directory must be git-ignored; see step 5
   ```

A change of the module's behaviour is a change of one dial. Each item names what a project may want,
then the dial that gives it.

- **Let a write through while old documents are fixed.** Set `severity` to `warn` (step 3).
- **Keep the log inside the repository.** Set `log_dir` to a git-ignored directory (step 5).
- **Say that a behaviour is meant.** Add an entry to `accepted`. It has three keys: `scenario`, `seen` for
  the name of the end, and `reason`. The diagnosis (step 7) shows you the entry. The gate never judges it.

After a change, run the scan of step 4. It refuses a key the module does not know and names the
keys it reads.

## Adopt on a repository with findings

3. Adoption: on a repository with documents written before the module, set `severity: warn`. The
   gate then reports each finding and lets the write through, while the old documents are fixed;
   `block` is the default.

## Run and observe

4. Backstop for writes the hook cannot see (shell edits, other tools, other people). Run the
   scan on demand and in CI and before a merge, from anywhere in the repository:
   ```bash
   sh <plugin root>/scripts/check-governed-document.sh --scan
   ```
   Exit 0 green, 2 findings, 1 the checker could not run. The scan ignores `severity`. A policy whose
   territory has patterns that match none of the files scanned earns a note, and the exit code stays
   as it was.
   The skill `choose-meta-type` runs this scan too, after a shell edit of a document. A session that cannot
   ask, such as `claude -p` or mode `dontAsk`, is refused it unless rules or its permission mode allow it.
   These two rules do, in `permissions.allow` or after `--allowedTools`:
   ```text
   Bash(sh "<plugin root>/scripts/check-governed-document.sh" *)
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
5. Output log: everything the gate prints is also appended to `const-meta-types.jsonl`, one JSON
   line per print (ts, module, gate, mode, session, path, transcript, stream, text). Blocked writes,
   warnings and configuration failures leave no trace in git, so this is where they
   survive. By default it lives in the platform's per-plugin data directory, outside the
   repository. That directory exists only in hooks, so a scan run by hand logs nothing without `log_dir`. Set `log_dir` to keep it inside the repository instead; the directory must
   be git-ignored, and the gate refuses to run otherwise. The log rotates at 1 MiB.
   Beside the log lives `const-meta-types.pointed`, the memo of the pointers above. It holds one line
   per pointer: the session, the repository and the policy. Its last 200 lines are kept.
6. Optional, the effect report: how often each rule of this module was followed, bypassed or missed.
   Run it from the repository:
   ```bash
   sh <plugin root>/scripts/effect-report.sh --transcripts <dir> --since <YYYY-MM-DD>
   ```
   `<dir>` is the folder where Claude Code keeps this project's session transcripts. Without it, a
   run by hand finds sessions only through the log of step 5, where `log_dir` is set. `--since` keeps what
   happened on or after that date. It blocks nothing and is never red: exit 0 once printed, 1 when
   it could not run.
7. Optional, the diagnosis. It looks at how this module is set up in the project. Type
   `/const-meta-types:diagnose` in a session, or run the checks alone from the repository:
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
8. Optional, the fixtures: the install holds no tests. So run them from a clone of the kit at the
   commit the install records (`gitCommitSha` in the platform's `installed_plugins.json`),
   `python3 -m pytest <kit clone>/modules/const-meta-types/tests -p no:cacheprovider` — all green.

## CLAUDE.md line

9. CLAUDE.md line: none. The session-start hook already names the skill in every session and
   every subagent, so no line in the project's `CLAUDE.md` is needed.

## What it does not check

What this module does not check: a Markdown file written by a shell command, a script or
another person is seen only by the scan. A file outside every territory that declares no policy
is left alone. The module does not check whether a document's type is the right one of the three,
which the skill helps with. Nor does it check whether a `policy:` declaration in an envelope is
still needed. It does not check an id reused in the past either, since only the present files are
compared.

## Uninstall

Uninstall: remove the plugin; remove the `const-meta-types:` namespace from
`constitution.yaml` if present.
