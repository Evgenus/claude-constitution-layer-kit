# const-locations

<a id="a1"></a>
## What it gives you

Documents born in their canonical home. A command derives the home from the policy's territory and proves it resolves to exactly that policy. It writes the document from the kind's template with a valid envelope. It comes with a skill for creating documents through it, and one for introducing a new kind — policy first, then territory, then document.

In plain words: a new document is created through a command, and a skill asks the session to use it instead of writing by hand. A kind is one sort of document, such as notes or records. A policy is the document that holds the rules for one kind. Its territory is the set of paths it claims. The canonical home is the one place in that territory where a new document of the kind belongs. The command works that place out and puts the file there. It fills the file's envelope from the kind's template, the model file the project keeps for that kind. The envelope is the block of fields at the top (id, type, title, status). The other skill says what to do when no policy covers the new kind yet.

<a id="a2"></a>
## Why use it

A session is asked for a policy, a note or a record. It writes the file where the conversation happens to be looking: a new folder, the repository's root, beside the file it was reading. The file opens with whatever front matter the model saw last. It has a date field, an id that is not the file's name, or no status at all. Nothing ties it to a rule set, so nothing governs it. Its shape matches no sibling, so the next document of its kind copies it instead of the rule. Each one costs a move, an envelope repair and a link repair later, paid by someone who did not write it.

With the module installed, a session creates a governed document through the command. The file lands in the folder its policy names, with a valid header and the right template. Only then does the session write the body. For a kind that no policy covers, the second skill has the session create the policy first. Nothing here refuses a write: a document written by hand is not seen.

<a id="a3"></a>
## How Claude behaves with it

Nothing here refuses a write. When a session is about to create a governed Markdown document, the skill `new-document` loads on its own. It has the session run the module's command instead of writing the file by hand. The command reads the project's `constitution.yaml` and derives the home from the territory of the policy the session names. Before writing, it proves that the home lies in exactly that policy's territory, that nothing exists there, and that no document carries the id. Then it writes the file from the kind's template, when the project names one, with the id, the title and the status already filled. Without a template it writes the envelope alone. The session then fills the body. When the session names a kind no policy covers, the command refuses and says so. The second skill, `new-kind`, then takes over: the policy comes first, then its territory line in the dials file, then the first document.

```text
BROKEN: 'plc-nope' is not a policy: no document in the root policy's territory carries that id — fix: name one of: plc-notes, plc-records, plc-root; for a new kind, create its policy first — the new-kind procedure
BROKEN: the document could not be created — nothing was written
```

Outside plan mode, no session needs a permission rule for the skills or the command. That holds even for a session that cannot ask the user, such as a headless run. In plan mode the command is asked for, since no hook may approve a command that writes there. The module's hook approves its own command when the session runs it alone, with plain or single-quoted values. A command chained to another, or written another way, is asked for as any other.

<a id="a4"></a>
## How it works

**The command.** A script the session runs from inside the repository, with the policy's id, the file's stem and the title. It reads the root policy and the territories from `constitution.yaml`, and the optional list of templates per kind. It derives a home from three shapes of territory only. The shapes: a folder, a folder of Markdown files, or a folder with one free segment and a fixed file name. Any other shape gets an honest refusal that names the shapes that work. A folder written with no wildcard, `docs/notes`, gets no home either and is refused. The form that works is `docs/notes/**`. A change of a territory is a person's decision, taken by the procedure of the skill `new-kind`. A dry run prints the home and the template and writes nothing. The command never checks or fills the body, never edits the dials file, and never takes a number for a numbered kind. That stem comes from the numbering procedure, and the command takes it as given. Every refusal happens before anything is written.

**What it cannot see.** It sees nothing it did not write. A document written without the command, through a shell, an editor or the `Write` tool, is not seen here at all. That is the job of the write-time guard of the envelope module, when it is installed. A document the command writes is no tool event either, so that guard sees it in its scan or at the next edit.

**The grant.** A hook that runs before each shell command that starts with `sh `. It approves one command: the module's own script, run alone, with values that are plain or in single quotes. For every other command it says nothing, and Claude Code asks as usual. It judges nothing and blocks nothing. A rule of yours that denies or asks for the command still wins over it. It reads no settings and no repository.

**The skill `new-document`.** A procedure in prose, loaded when a document is about to be created. It has the session name the kind and take the stem from where it is owned. The session runs the command, and then fills the body from the template's placeholders. It reads the project's `constitution.yaml` and its policy documents. It cannot make a session follow it: the model may still write the file by hand.

**The skill `new-kind`.** A procedure in prose, loaded when a document is asked for that no policy covers, or when a repository has no `constitution.yaml` yet. It has the session price the new kind and create its policy through the command. The session adds the territory line to the dials file by hand, and only then creates the first document. It never edits the dials file for the session.

**The effect report.** A command you run by hand from the project's root, `sh <plugin root>/scripts/effect-report.sh --since <YYYY-MM-DD>`. It counts three rules. Documents are born through the command, and the skill `new-document` is loaded before a new document. The plugin stays on. It reads the session transcripts the module's log names, the log itself and the git history. At each moment a rule applies, it counts whether the rule was followed, bypassed or missed. `--since` limits it to a date. Run by hand, it finds the module's log only where `log_dir` is set, so name the folder of this project's session transcripts with `--transcripts`. It blocks nothing, sets no threshold and is never red.

**The diagnosis.** A skill that only you start, `/const-locations:diagnose`. First it runs checks of how the module is set up in the project, with no model. It runs the command as a dry run for each kind, in a copy, and tells you what each kind gets. It also tells you a template the command cannot use and a rule of yours that stops the command. Then it can run small tasks in a copy of the project, on your own Claude plan. It does so only after your yes to the price, and only on macOS. It tells you what the session did and asks whether you meant that. It makes an edit only on your yes to that one edit. It sees only what its checks and tasks look for. It blocks nothing and is never red.

**Settings.** The module works with no configuration. Every kind whose territory has one of the three shapes gets its documents created with the envelope alone. One dial names the kinds that have a template, as pairs of a policy id and a path. Another, `accepted`, holds the behaviours of a session that the team means, for the diagnosis. The last names where the log goes. There is no loudness dial, since the module blocks nothing. A line that would mean nothing here is refused rather than kept in silence. An entry of `accepted` that accepts nothing is told by the diagnosis alone. A pair whose policy does not exist is refused only when the kind being created has no pair of its own.

<a id="a5"></a>
## Get it

Install the shared Python package first, with the command in the module's [install note](plugin/INSTALL.md): the module's scripts import it and stop without it.

For one session, from a clone of the kit:

```bash
claude --plugin-dir <path to this module>/plugin
```

Or install it from the kit's marketplace:

```bash
claude plugin install const-locations@claude-constitution-layer-kit --scope project
```

There is no scan: the module checks nothing after the fact. The command, from the project's root:

```bash
sh <plugin root>/scripts/new-document.sh --kind <policy id> --stem <stem> --title '<title>' --dry-run
```

The full install procedure and every dial are in [INSTALL.md](plugin/INSTALL.md). The complete description of the module, with its rules, its messages and its limits, is [MODULE.md](MODULE.md).
