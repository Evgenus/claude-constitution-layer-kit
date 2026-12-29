# Install — const-locations

## Requires

The module needs git; Python 3.12 or newer as `python3`, with the libraries in `requirements.txt`
(`python3 -m pip install -r <plugin root>/requirements.txt`). A missing `python3`, library or git
is reported by the command with the fix on its first line and nothing is written; nothing is
silently skipped.

The shared code is the Python package `constitution-layer-kit`, which brings PyYAML with it. A project
installs it once, for the `python3` its commands run, at the tag of the highest `REQUIRES` among the entry files:
```bash
python3 -m pip install "git+https://github.com/Evgenus/claude-constitution-layer-kit@constitution-layer-kit-v2.16.0#subdirectory=shared"
```
A line that starts `BROKEN: const-locations needs the Python package constitution-layer-kit`,
`BROKEN: const-locations needs constitution-layer-kit` or
`BROKEN: const-locations was written for constitution-layer-kit` points here.

## Install

1. Install the plugin (marketplace, or `claude --plugin-dir <path to this module>/plugin` for a
   session). The plugin ships three skills, one command and one hook, and nothing here blocks a
   write. The skill `new-document` has the session create a document through the script; the
   skill `new-kind` carries the procedure for a kind no policy covers yet. The skill `diagnose` is
   started by you alone, as step 7 says. The hook is a grant:
   it approves the plugin's own script, as step 3 says, and nothing else.

<a id="dials"></a>
## Settings

2. Calibration, optional: **zero configuration works** in a repository whose `constitution.yaml`
   names `module_prefix`, a `root_policy` and the policies' territories. Every kind whose
   territory is `<dir>/**`, `<dir>/**/*.md` or `<dir>/*/NAME.md` gets its documents created at
   the home that follows. They get the four-field envelope and the title's heading as the body.
   Without a `constitution.yaml`, or without a `root_policy`, the command refuses and says what
   to declare first. The `new-kind` skill carries the procedure from zero. To name a template
   per kind, add a `const-locations:` namespace to the project's `constitution.yaml`:
   ```yaml
   const-locations:
     templates:                # the kinds that have a template; none by default
       - {policy: <policy id>, template: <repository-relative path of the template>}
     accepted: []              # behaviours of a session that the team means; see step 7
     # log_dir: .gate-logs     # optional, and the directory must be git-ignored; see step 5
   ```
   A template is a Markdown file that opens with the envelope a document of the kind carries —
   `id`, `type`, `title`, `status`, and any field the kind adds — with placeholders where the
   writer fills; its `type` decides the created document's type. The command writes `id`,
   `title` and `status` as values, and keeps every other envelope line and the whole body as they
   stand. So a template's own `status` is never kept: the document gets `active`, or what
   `--status` says. It says on its `TEMPLATE:` line which file it used. An entry whose policy does not
   exist is refused with exit 1 when the kind being created has no entry of its own. A key of
   this namespace that is none of those above is refused with exit 1, `severity` among them.
   This plugin blocks nothing, so the key has no meaning here.

A change of the module's behaviour is a change of one dial. Each item names what a project may want,
then the dial that gives it.

- **Give a kind a template of its own.** Add an entry to `templates`: the policy's id and the
  path of the template.
- **Keep the log inside the repository.** Set `log_dir` to a git-ignored directory (step 5).
- **Say that a behaviour is meant.** Add an entry to `accepted`. It has three keys: `scenario`, `seen` for
  the name of the end, and `reason`. The diagnosis (step 7) shows you the entry. The command never judges it.

After a change, run the command of step 3 with `--dry-run`. It refuses a key the module does not
know and writes nothing.

## Run and observe

3. The command, from inside the repository:
   ```bash
   sh <plugin root>/scripts/new-document.sh --kind <policy id> --stem <stem> --title '<title>' [--type <meta-type>] [--status <active or inactive>] [--segment <segment>] [--id <id>] [--dry-run]
   ```
   `--kind` is a policy's id. `--stem` is the file name without `.md`, kebab-case, also the id
   unless `--id` is given. `--type` is the meta-type when the kind has no template. `--status` is the
   document's status, `active` when not given; section 4 of the skill `new-document` says which texts
   make it `inactive`. `--segment` stands in
   place of `--stem` for a territory with one free segment (`<dir>/*/NAME.md`). `--dry-run`
   prints the home and the template and writes nothing. Exit 0 created or dry run; 1 refused
   before anything was written, or the command could not run. It never exits 2: a generator has
   no findings. The skill `/const-locations:new-document <kind> <stem>` carries the procedure.
   Outside plan mode no allow rule is needed, in every other permission mode and in a session
   that cannot ask — `claude -p`, `dontAsk`, `--permission-prompts none`. That holds for the model's own
   load of `new-document` or `new-kind`, and for the command they run. Neither of them pre-approves a
   tool, so the model loads them as any skill. The plugin's hook on `PreToolUse` answers `allow` for the
   command. It answers for exactly `sh <plugin root>/scripts/new-document.sh` followed by zero or
   more values, one space before each. Each value is plain — ASCII letters, digits and `_ . / : , @ + -` —
   or in single quotes with no single quote, line break, carriage return or NUL inside. The
   plugin root is the one Claude Code names to the hook, an absolute path, and a trailing slash on it
   changes nothing. A root of any character but ASCII letters, digits and `_ . / @ + -` is
   matched by nothing. In plan mode Claude Code lets no hook approve a command that writes, so
   there the command is asked for. Any other call gets no answer from the hook and is
   asked for as any other. Such a call is a second command chained to it, a
   redirection, a value in double quotes, another path. A deny or ask rule you write for the command still wins over the hook.
   The hook runs on each shell call that starts a command with `sh `, and on each call whose
   parts Claude Code cannot tell apart. Each run costs about 0.1 s, a Python start. If the hook
   cannot run, it grants nothing and exits 1. Claude Code then asks for the command as for any other.
4. Introducing a kind: the skill `/const-locations:new-kind` — the policy first, its territory
   line by hand at the end of `constitution.yaml`, then the first document. The command creates
   the policy itself when given the root policy's id as the kind.
5. Output log: everything the command prints is also appended to `const-locations.jsonl`, one JSON line per print (ts,
   module, gate, mode, session, path, transcript, stream, text). Refusals leave no
   trace in git. By default it lives in the platform's per-plugin data directory. That directory is
   set only for hooks, so the command writes no log there. Set `log_dir`
   to keep it inside the repository; the directory must be git-ignored, and the command refuses
   to run otherwise. The hook's records — its answers, and its failures once the shared package is
   found and serves the module — always go to the data directory. They go nowhere when the platform
   names none: the hook reads no `constitution.yaml`.
6. Optional, the effect report: how often each rule of this module was followed, bypassed or missed.
   Run it from the repository:
   ```bash
   sh <plugin root>/scripts/effect-report.sh --transcripts <dir> --since <YYYY-MM-DD>
   ```
   `<dir>` is the folder where Claude Code keeps this project's session transcripts. The hook's
   records stay in the platform's data directory, which a run by hand cannot read. So name the
   transcripts folder even with `log_dir` set. `--since` keeps what happened on or after that date.
   It blocks nothing and is never red: exit 0 once printed, 1 when it could not run.
7. Optional, the diagnosis. It looks at how this module is set up in the project. Type
   `/const-locations:diagnose` in a session, or run the checks alone from the repository:
   ```bash
   sh <plugin root>/scripts/diagnose.sh --checks
   ```
   The checks call no model and change nothing in the project. They run the create command as a dry run,
   and the hook, in a copy. The scenarios start short sessions in a copy of the project, on your own Claude
   plan, and only after you say yes to their price. They need macOS and a file you make: one line,
   `CLAUDE_CODE_OAUTH_TOKEN=<token>`, from `claude setup-token`, readable by you alone (`chmod 600`). An API
   key works too, as `ANTHROPIC_API_KEY=<key>`, and each run is then billed. Anthropic's terms name no tool
   of this kind, and they bar developers from using a person's plan on their behalf. Here you start it
   yourself, with your own token. Decide for yourself whether to use your plan so. It blocks nothing and is
   never red.
8. Optional, the fixtures: the install holds no tests. So run them from a clone of the kit at the
   commit the install records (`gitCommitSha` in the platform's `installed_plugins.json`),
   `python3 -m pytest <kit clone>/modules/const-locations/tests -p no:cacheprovider` — all green.

## CLAUDE.md line

9. CLAUDE.md line: none. The skill's description is in the session's skill listing. The
   skill loads on its own when a document is about to be created, and its command needs no
   allow rule (step 3).

## What it does not check

What this module does not check: a document written without the command — a heredoc, a
`Write`, an editor. The write-time gate of module `const-meta-types` catches such a document when
installed. A document the command writes is no tool event. So that gate judges it in
its scan or at the document's next edit, never at creation. The module does not derive a home from a
territory of two patterns, a negation or a `*` inside a file name. Nor does it derive one from a
folder with no wildcard. The command refuses and names the shapes that work. It does not check or fill the body, edit `constitution.yaml`, or
allocate a number for a numbered kind. There is no scan, and no `severity: warn` step: the module
blocks nothing.

## Uninstall

Uninstall: remove the plugin; remove the `const-locations:` namespace from
`constitution.yaml`. Documents keep their homes.
