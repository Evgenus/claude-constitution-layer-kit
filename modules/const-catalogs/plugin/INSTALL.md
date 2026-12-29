# Install — const-catalogs

## Requires

The module needs git, Python 3.12 or newer as `python3`, and the libraries in `requirements.txt`
(`python3 -m pip install -r <plugin root>/requirements.txt`). A missing `python3` or library is
reported at session start and on the first `Write` or `Edit` of any file. A missing git is reported
on the first one of a Markdown file. Each report has the fix on its first line. Nothing is silently
skipped.

The shared code is the Python package `constitution-layer-kit`, which brings PyYAML with it. A project
installs it once, for the `python3` its hooks run, at the tag of the highest `REQUIRES` among the entry files:
```bash
python3 -m pip install "git+https://github.com/Evgenus/claude-constitution-layer-kit@constitution-layer-kit-v2.16.0#subdirectory=shared"
```
A line that starts `BROKEN: const-catalogs needs the Python package constitution-layer-kit`,
`BROKEN: const-catalogs needs constitution-layer-kit` or
`BROKEN: const-catalogs was written for constitution-layer-kit` points here.

## Install

1. Install the plugin (marketplace, or `claude --plugin-dir <path to this module>/plugin` for a
   session). Four hooks. At every session start — startup, resume, clear, compaction, fork — the
   plugin prints one line into the model's context while `catalogs` lists nothing. The line says
   so (the transcript does not show it). It prints no such line once a catalog is listed. It also prints, at every
   session start and at every subagent's start, one line naming the skill (step 9). The write-time hook fires on
   every `Write` and `Edit`. It examines Markdown files in a listed catalog's territory and nothing else.

<a id="dials"></a>
## Settings

2. **Switch the check on: list the catalogs.** A kind is numbered because an entry here says
   so. The module guesses none: until `catalogs` lists one, every run prints
   `0 documents examined` and says why. In the project's `constitution.yaml`:
   ```yaml
   const-catalogs:
     catalogs:
       - prefix: <short, lowercase letters and digits>   # sticky: an id never changes
         territory: ["<pattern of the paths where the kind lives>"]   # gitignore syntax
         width: 4         # digits in a number, 1 to 9; 4 when absent
     severity: block      # block (default) | warn — warn reports the finding and lets the write through
     accepted: []         # behaviours of a session that the team means; see step 7
     # log_dir: .gate-logs   # optional, and the directory must be git-ignored; see step 5
   ```
   The module reads no policy and needs no `root_policy`. The file must still name `module_prefix`. The whole file is still checked, so a malformed entry anywhere in it stops this check too. Where the kind also has a policy with
   the same territory, write the patterns once and use YAML's own alias. Then the two cannot
   drift apart:
   ```yaml
   <id of the kind's policy>:
     territory: &<name> ["<pattern>"]
   const-catalogs:
     catalogs:
       - {prefix: <prefix>, territory: *<name>}
   ```
   Everything in a territory is an item: a README or an index there is blocked for its name.
   Take it out with a negated pattern — `"!<path of the file>"` after the pattern that holds it.
   That works for a file directly in the top directory of a territory written `"<dir>/**"` or
   `"<dir>/*"` — not `"<dir>/"`, which names the directory itself. For a file deeper down, the
   territory must match files, not directories — `"<dir>/**/*.md"` rather than `"<dir>/**"`.
   This is because git re-includes nothing under a directory a pattern has excluded.
   A name with no other slash, `"<name>/"` or `"<name>"`, holds at any depth. Write it as
   `"**/<name>/**/*.md"`, or the documents of a deeper folder leave the catalog. Write
   `"<dir>/<name>/"` or `"<dir>/<name>"` as `"<dir>/<name>/**/*.md"`. Where the catalog has items, run
   the scan of step 4 before and after. Its count of items may change by the files taken out alone.
   Where the policy shares the patterns by an alias, this changes which documents the policy covers. So a
   person decides on it.

A change of the module's behaviour is a change of one dial. Each item names what a project may want,
then the dial that gives it.

- **Number a new kind of document.** Add an entry to `catalogs`: its `prefix` and its `territory`.
- **Share the territory with the kind's policy.** Write the patterns once and use YAML's alias (step 2).
- **Take a file out of a territory.** Add a negated pattern to the entry's `territory`. Step 2 says how, and when a person decides on it.
- **Change the digits of a number.** Set `width` in the entry, from 1 to 9. It is 4 when absent. A
  catalog that already has items renames each of them once.
- **Let a write through while old documents are renamed.** Set `severity` to `warn` (step 3).
- **Keep the log inside the repository.** Set `log_dir` to a git-ignored directory (step 5).
- **Say that a behaviour is meant.** Add an entry to `accepted`. It has three keys: `scenario`, `seen` for
  the name of the end, and `reason`. The diagnosis (step 7) shows you the entry. The gate never judges it.

After a change, run the scan of step 4. It refuses a key the module does not know.

## Adopt on a repository with findings

3. Adopting a kind that already has documents: every one of them is renamed once, with every
   link to it. Rename with the mover of a module that moves documents, where one is installed, else
   with `git mv`, which also works where the file system ignores case. Set
   `severity: warn` until that is done. The scan lists what is left. It tells each document whose
   name shows a number to keep it, and names the other file where two show the same one. New
   items are numbered above every number a name shows, renamed yet or not. A dated legacy name
   under width 4 — `<prefix>-2026-09-22-<slug>` — already has the form. It is an item numbered
   by its year. Once it is committed, its year stays in the advice.

## Run and observe

4. A backstop covers what the hook cannot see: `git mv`, shell edits, other tools, other people,
   and two branches that took one number. Run the scan on demand, and in CI on every pull
   request, where the checkout is the merge of both branches:
   ```bash
   sh <plugin root>/scripts/check-catalog-item.sh --scan
   ```
   Exit 0 green, 2 findings, 1 the checker could not run. The scan ignores `severity`. Its last
   line names each catalog's highest number, and the highest in history where a deleted item
   went further. Where history is incomplete — a shallow checkout — or could not be read, the
   line says so.
   The skill `catalog-item` runs this scan too, to take a number. A session that cannot ask, such as
   `claude -p` or mode `dontAsk`, is refused it unless rules or its permission mode allow it. These two
   rules do, in `permissions.allow` or after `--allowedTools`:
   ```text
   Bash(sh "<plugin root>/scripts/check-catalog-item.sh" *)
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
5. Output log: everything the gate prints is also appended, one JSON line per print (ts,
   module, gate, mode, session, path, transcript, stream, text), to `const-catalogs.jsonl`. Blocked writes,
   warnings and configuration failures leave no trace in git, so this is where they survive.
   By default it lives in the platform's per-plugin data directory, outside the repository.
   That directory exists only in hooks, so a scan run by hand logs nothing without `log_dir`.
   Set `log_dir` to keep it inside the repository instead. The directory must be git-ignored,
   and the gate refuses to run otherwise. The log rotates at 1 MiB.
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
   `/const-catalogs:diagnose` in a session, or run the checks alone from the repository:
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
8. Optional, the fixtures: the install holds no tests. So run them from a clone of the kit at the commit the install records (`gitCommitSha` in the platform's `installed_plugins.json`), `python3 -m pytest <kit clone>/modules/const-catalogs/tests -p no:cacheprovider` — all green.

## CLAUDE.md line

9. CLAUDE.md line: none. The skill `/const-catalogs:catalog-item` is named at the moments it
   applies. A pointer line names it at every session start and at every subagent's start (226
   characters, advisory). A line after every red of the gate names it too.

## What it does not check

What this module does not check: the rest of the envelope, and which policy governs a document.
Nor does it check whether a number was skipped (a gap is legitimate), or a file that carries a
catalog's prefix outside its territory.

## Uninstall

Uninstall: remove the plugin; remove the `const-catalogs:` namespace from `constitution.yaml`.
The files keep their names.
