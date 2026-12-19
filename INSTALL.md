---
id: kit-install-guide
type: current-state
title: Constitution Kit — Install Guide
status: active
---

# Install guide

How to install the constitution kit into a project, keep it up to date and remove it. For what the kit is and why, read the [README](README.md) and the [intent page](INTENT.md); for its vocabulary, the [kernel](docs/constitution/CONVENTIONS.md).

Every module is published, at manifest version `0.1.0` or later. A project installs the modules from the kit's GitHub repository, `Evgenus/claude-constitution-layer-kit`, as [§2](#s2) says. A new module is a draft at `0.0.x` until it is published. A draft is not offered for installation, save for its live proofs ([rule 4 of plc-0006-module-documents](docs/policies/plc-0006-module-documents.md#r4)). A project that takes part in such a proof loads the modules from the kit's path, a clone in live mode or with `--plugin-dir` ([§3](#s3)). A fix in the kit then reaches it at once. Once the draft is published, the project switches to the install of [§2](#s2). The kit's `scripts/check-install-guide.py` runs the commands of this guide on the Claude Code version the kit's CI pins. It does so on every pull request and on `main` after each merge. It also tests what the guide says they do ([plc-0011-install-guide](docs/policies/plc-0011-install-guide.md#r4)). The commands write the kit's clone as `~/dev/claude-constitution-layer-kit` and the project as `~/dev/my-project`: put your own paths there.

<a id="s1"></a>
## Prerequisites

1. Claude Code installed and authenticated (`claude --version`).
2. The kit's public GitHub repository, `Evgenus/claude-constitution-layer-kit`, from which the modules are installed: git clones it with no credentials. And a local clone of it, for example at `~/dev/claude-constitution-layer-kit`: the commands below take the module names, the kernel, the scans and the fixtures from it.
3. git, and Python 3.12 or newer as `python3` with the shared distribution `constitution-layer-kit`, for every gate. No plugin carries its package, `constitution_layer_kit`: each gate imports it from the `python3` your hooks run, so install the distribution there once. It brings PyYAML with it. pip clones the kit's repository with git and builds the distribution at the release tag. A module that needs a later release says so on its first line and points at its own `INSTALL.md`: install that tag then. pytest is needed only to run a module's fixtures, which is optional; no module's `requirements.txt` names pytest or pytest-xdist, since no gate needs them:
   ```bash check=none
   python3 -m pip install "git+https://github.com/Evgenus/claude-constitution-layer-kit@constitution-layer-kit-v2.8.0#subdirectory=shared"
   python3 -m pip install "pytest>=9.1"   # optional, for the fixtures: the floor of the shared package's extra testing
   ```
4. Vale 3.23.0 or newer for [`const-language`](docs/requirements.md#const-language), and lychee 0.24.2 or newer for [`const-referencing`](docs/requirements.md#const-referencing):
   ```bash check=none
   brew install vale lychee
   ```
   A missing tool stops a gate with exit 1, never with a silent pass. Each module's own `INSTALL.md` names what it needs.
5. Node.js with npm, and git 2.54 or newer, for [`const-change-cost`](docs/requirements.md#const-change-cost). Node runs the pinned ccusage that counts the tokens. npm installs it. Git 2.54 runs the hooks that its setup writes into git's configuration. The module's own `INSTALL.md` says more.

<a id="s2"></a>
## Bootstrap a new project

These steps are written for a repository with no documents of its own. For one that already has documents, step 4 offers a profile; no fuller path is written yet. The modules are loaded first, so that their gates see every document the session writes through its file tools. Their failures compound with every unguarded file ([step 5 of the rollout plan](docs/rollout-plan.md#s5)). A file made through the shell passes no hook, the kernel copy of step 5 among them; the scans of step 8 check it. The bootstrap runs on a branch of its own, `work/adopt-kernel`, and you commit on it after each step. Decision record #1 is at `process` stakes, so its yes is named in the merge that lands the branch on `main`. That merge is the commit that lands it ([kernel §4](docs/constitution/CONVENTIONS.md#k4)). Each block runs from the folder the one before it left you in.

1. **Create the repository and the branch.** Rollback points live in git.
   ```bash check=new-repo
   mkdir -p ~/dev/my-project && cd ~/dev/my-project && git init -b main && git commit --allow-empty -m "Initial commit" && git switch -c work/adopt-kernel
   ```
2. **Register the kit as a marketplace, from GitHub.** The platform clones the repository into its own configuration. Each install then copies a module's `plugin/` folder from there into its plugin cache, the copy a session runs. The marketplace goes to your user settings; with `--scope project` it goes to the project's `.claude/settings.json` instead, where a team shares it ([§3](#s3) has the team form). In a draft's live proof, live mode registers the clone's development manifest in place of this step and enables the modules under its name. A session started with `--plugin-dir` skips this step and the next. Do not register your local clone for a project's working install: it runs that folder's working files in place ([§3](#s3), live mode).
   ```bash check=marketplace
   claude plugin marketplace add Evgenus/claude-constitution-layer-kit
   ```
3. **Install the modules at project scope.** Each install takes the module at its manifest version and enables it in the project's `.claude/settings.json`. A later edit in the kit reaches the project only as [§4](#s4) says. A project in live mode installs under the development name, not with the block below, and runs the clone instead ([§3](#s3)). All the modules at once, then commit `.claude/settings.json`:
   ```bash check=install
   for m in ~/dev/claude-constitution-layer-kit/modules/const-*; do claude plugin install "$(basename "$m")@claude-constitution-layer-kit" --scope project; done
   ```
   [`const-change-cost`](docs/requirements.md#const-change-cost) counts only commits made after its setup. Run it once in the project: `sh ~/dev/claude-constitution-layer-kit/modules/const-change-cost/plugin/scripts/setup-commit-log.sh`.
   A session that runs this block may not load the modules until a later turn. Before step 4, check that the session lists the skill `/const-questions:ask-or-decide`. If it does not, start a new session in the project. The gates guard nothing in a session that has not loaded them.
4. **Answer two questions, then write the dials file.** Each question is yours, asked one per message: the guide recommends yes to both, and your answer decides. Answer both before any policy exists, since a later change of answer touches every policy.
   - **Is the list of policies a catalog?** Yes: every policy is named `plc-<nnnn>-<slug>`, its id and its file name one name, and `const-catalogs.catalogs` holds, in the finished file, a second entry after `dec`, `prefix: plc`, `territory: ["docs/policies/**"]`. The three ids in the block below then take that form, the root policy numbered first. So do the `root_policy` path and the `record_policies` value that name them. No: each policy has a plain kebab-case id, as the block shows. Changing the answer later renames each policy, its key in the dials file and every citation of it ([kernel §1](docs/constitution/CONVENTIONS.md#k1)). The guide recommends yes: the catalog gate then checks every policy's name from the first one, and the later change never comes.
   - **Does this project keep a style guide?** Yes: in step 6, after the first three policies, load the skill `/const-styling:style-defaults`. It creates the guide from the module's shipped text, gives it a policy of its own with its territory, and names it in `const-styling.guides`. The root policy asks every policy for a style rule, and each policy carries one. No: no guide is written, and the policies carry no style rule. Record #1 says so, and the skill follows the module's shipped text and creates none. The scan of [`const-styling`](docs/requirements.md#const-styling) still reports the traces of its defaults. The guide recommends yes. At install only a few policies need a style rule. The shipped guide passes the defaults of [`const-language`](docs/requirements.md#const-language) as written. A guide added later edits every policy.

   Record both answers, with the guide's recommendation, in decision record #1 (step 7). Then write the dials file at the repository's root. The block shows the file as step 6 leaves it, for the answer no to both questions, each policy's territory under its id:
   ```yaml check=dials
   # constitution.yaml
   # each module's dials: "Settings" in the INSTALL.md at its plugin's root, `installPath` in `claude plugin list --json`
   root_policy: docs/policies/root-policy.md
   module_prefix: const-
   root-policy:
     territory: ["docs/policies/**"]
   kernel-policy:
     territory: ["docs/constitution/**"]
   decision-records:
     territory: ["docs/decisions/**"]
   const-decision-records:
     record_policies: [decision-records]   # the gate examines nothing until this names the record policy
   const-catalogs:
     catalogs:                             # the gate examines nothing until a catalog is listed
       - prefix: dec                       # a record is dec-<nnnn>-<slug>, its id the file name without .md
         width: 4
         territory: ["docs/decisions/**"]
   const-task-close:
     severity: block                       # a dirty tree at turn end is reported once per turn: block asks the model to commit, warn notifies the user
     coverage: []                          # code territories paired with the documents that describe them; zero pairs examined until written
   ```
   With the answer yes to the first question, the kit ships the file prewritten, as a profile in the `profiles/` folder of your clone. With the answer no, write the block above by hand. `profiles/new-project.yaml` is the dials file as step 6 leaves it, with the policies a catalog. It has the three ids in the form `plc-<nnnn>-<slug>`, the root policy numbered first, and the `plc` entry after the `dec` entry. `profiles/existing-repository.yaml` is the same file for a repository that already has documents when it adopts the kit. It also sets `severity: warn` for every gate that runs in a hook. Such a gate then reports its finding and lets the act go on. The scans of step 8 still report every finding. No repository with documents of its own has run these steps yet, so that profile holds the `severity` lines and nothing else of an adoption. A profile holds only what no default gives. These are the kernel-owned keys and the territory of the first three policies. They also include `record_policies` and `catalogs`, two of the three dials that switch a check on. The third, `coverage`, pairs the project's own code with its documents, so the project writes it. So a profile leaves out what the block above writes at a default, the two lines of `const-task-close` and each `width` line. Every other dial stays at its module's default. Take your lines from the profile in place of typing them, in the order of the steps. A comment in the profile marks the step that writes a line. A line with no mark goes with the nearest marked line above it. Each profile, and the block above, carries a comment that says where each module's dials are listed. A profile names no style guide. With a style guide, the skill `/const-styling:style-defaults` writes the guide's policy in step 6, under the next number. The id looks like `plc-0004-style-guide`, for example. The policy has the one path of the guide, `/docs/style-guide.md`, as its territory. The skill also writes that path under `const-styling.guides`. With a style guide and no catalog, its policy takes a plain id, and `style-guide-policy` is one such id.
   In this step, write only the file's first lines. They are the root's and the others, and they need no policy. These are `root_policy`, `module_prefix` and the root policy's territory. The list also has the [`const-task-close`](docs/requirements.md#const-task-close) namespace. If the policies are a catalog, the lines include `const-catalogs` with its `plc` entry too. This lets the catalog gate check the first policy's name. From a profile, write the lines marked "step 4", each with the unmarked lines that go with it. They are the lines of this list. From `profiles/existing-repository.yaml` they include each module's `severity: warn` line too, which claims nothing and needs no policy. For `const-task-close`, `profiles/new-project.yaml` gives no line, since both lines of the block above are defaults. And `profiles/existing-repository.yaml` gives the `severity: warn` line alone. The file comes before the policies because without it every gate skips the write. With it, the gates examine the first writes. The root's lines let the creation command and the checks of the root policy run. Claim nothing else yet. Each further territory is claimed once its kind has a policy, before its first document. The kernel copy's territory is claimed after its first document, since step 5 makes the copy first. So step 6 adds each further policy's lines after the policy. The kernel copy needs no departure from the [`const-language`](docs/requirements.md#const-language) defaults. It meets that module's default thresholds as written. It also gives no passive-voice note. Commit the file.
5. **Copy the kernel,** before the policies, so that they can link its sections from their first write. It is the one document made before its policy. It stays outside claimed territory until step 6 claims `docs/constitution/**`, and the scans of step 8 check it. Only the kernel is copied, and the kit's `LICENSE` and `NOTICE` with it; module source never lives in a project. `docs/constitution/CONVENTIONS.md` carries its own envelope, so the kernel is the first document its own rules govern. The kit is under the Apache License 2.0, so its `LICENSE` and its credit, `NOTICE`, travel with the copy: the block puts both beside the kernel. They cover the kernel copy alone, never your project, and carry no envelope. A project that passes its kernel copy on to others keeps both files there. Such a project also says in each kernel file it changed that it changed it. The block takes the kernel as git holds it at the commit the clone has checked out, and not the clone's folder. An untracked file there, such as the `.DS_Store` that macOS leaves, would reach your project. So would an edit not yet committed. On another branch than `main`, the copy is that branch's kernel. Commit the copy.
   ```bash check=kernel
   mkdir -p docs/constitution && git -C ~/dev/claude-constitution-layer-kit archive HEAD:docs/constitution | tar -x -C docs/constitution
   cp ~/dev/claude-constitution-layer-kit/LICENSE ~/dev/claude-constitution-layer-kit/NOTICE docs/constitution/
   ```
6. **Write one policy per document kind** under `docs/policies/`, each with the kernel envelope ([kernel §1](docs/constitution/CONVENTIONS.md#k1)). The first is a root policy, the policy for policies, whose territory is `docs/policies/**`, itself included. The second is a policy for the kernel copy, `docs/constitution/**`, with an id of its own, never [constitution-kernel](docs/constitution/CONVENTIONS.md). The kernel document already carries that id. The third is a policy for decision records, `docs/decisions/**`. Write them in that order. Write the root policy first, whose lines step 4 wrote. Then write each other policy, adding its territory under its id right after it. After the policy for decision records, add `const-decision-records.record_policies` naming it. Add the `dec` entry of `const-catalogs` too, before the `plc` entry where there is one. One policy governs exactly one kind, and a policy never lists its documents: the territory does ([kernel §3](docs/constitution/CONVENTIONS.md#k3)). Write them yourself; the kit's own policies are examples to read, not to copy, since they cite rules only the kit has. The skill `/const-locations:new-kind` walks the order. Its "From zero" writes the root policy by hand, the one policy written without the creation command. Every further policy goes through the command, which needs the root's lines. With a style guide, the skill of step 4 comes after the three policies. It writes the guide, its policy and their lines in the dials file. It also writes a style rule in the root policy and in each policy. Commit the policies.
7. **Write decision record #1** at `docs/decisions/dec-0001-adopt-constitution-kernel.md`: "Adopt constitution kernel", its `id` the file name without `.md`, `type: task-record`, `stakes: process`, `decider: <you>`, and `status: inactive` from birth. Its body holds one numbered section per question of step 4. Each section has its options and their pros and cons, the guide's recommendation with its reason, and your answer. By the commit that creates it, everything it rules is applied on the branch. The earlier steps did this with the dials file, the kernel copy and the policies. That is why it is born `inactive` ([kernel §5](docs/constitution/CONVENTIONS.md#k5)). It lands with them in the merge ([kernel §4](docs/constitution/CONVENTIONS.md#k4)). Write it with the skill `/const-decision-records:record-decision`, which takes the record's home from the dry run of `/const-locations:new-document` (`--dry-run`) and its number from [`const-catalogs`](docs/requirements.md#const-catalogs). The creation command alone writes `active` by default and no `stakes` or `decider`, in the shell, where no hook sees it. Once `record_policies` names the record policy, the gates check a record written through the file tools. The kit ships no validator of its own for the kernel's record schema. Commit the record.
8. **Verify.** Open a new session with `claude` in the project, since one that started before step 3 shows none of what follows. The modules' session-start text appears, each line opening with its module's name, as `const-questions (advisory):` does. A module's own `INSTALL.md` names the line it prints and when: in every session, or only in one state, such as a dial not yet set. In a terminal, `claude plugin list` shows every module enabled. In a terminal session the Errors tab of `/plugin` is empty. The desktop app opens neither, so run the first from a terminal. A live proof loaded with `--plugin-dir` opens that session with the flags of [§3](#s3), one per module. It takes the session-start text as the sign the modules loaded. It enabled nothing in step 3, so it reads no list of enabled plugins. After a write, the session sees a line only from a gate that is red or has notes, such as the passive-voice notes of [`const-language`](docs/requirements.md#const-language). The scans print the verdict of every gate that judges documents. The prompt before a destructive command and the dirty-tree check at turn end have no scan of their own. Run every module's scan from the project's root; each exits 0 when green, 2 on a finding and 1 when it could not run:
   ```bash check=scan
   for s in const-referencing/plugin/scripts/check-references.sh const-meta-types/plugin/scripts/check-governed-document.sh const-catalogs/plugin/scripts/check-catalog-item.sh const-decision-records/plugin/scripts/check-decision-record.sh const-questions/plugin/scripts/check-open-questions.sh const-styling/plugin/scripts/check-style.sh const-language/plugin/scripts/check-language.sh const-doc-budgets/plugin/scripts/check-budgets.sh const-interaction/plugin/scripts/check-list-handles.sh const-task-close/plugin/scripts/check-task-close.sh; do sh ~/dev/claude-constitution-layer-kit/modules/"$s" --scan; done
   ```
   [`const-locations`](docs/requirements.md#const-locations) and [`const-change-cost`](docs/requirements.md#const-change-cost) have no scan. Running each module's fixtures is optional. The install holds no tests, so they run from your clone, on throwaway repositories, never on the project. For an install from GitHub, first check the clone out at the commit the install records, `gitCommitSha` in the platform's `installed_plugins.json`:
   ```bash check=none
   for m in ~/dev/claude-constitution-layer-kit/modules/const-*; do python3 -m pytest "$m/tests" -p no:cacheprovider; done
   ```
   Later, `python3 -m constitution_layer_kit.effect --transcripts <dir>` reports how often each enabled module's rules were followed. `<dir>` holds this project's session transcripts.
9. **Merge with the yes.** Record #1 is at `process` stakes. Merge only after the decider's yes, and name it in the merge commit, the commit that lands the record ([kernel §4](docs/constitution/CONVENTIONS.md#k4)). The block first commits whatever a step left uncommitted, then merges the branch. Until the yes, the branch holds the work, committed. A turn-end hook of [`const-task-close`](docs/requirements.md#const-task-close) that asks for a commit is answered on the branch. The yes still comes before the merge.
   ```bash check=commit
   git add -A
   git diff --cached --quiet || git commit -m "Finish the bootstrap"
   git switch main && git merge --no-ff work/adopt-kernel -m "Adopt the constitution kernel" -m "Yes: <decider>, in chat on <date>, for dec-0001-adopt-constitution-kernel."
   ```

<a id="s3"></a>
## Install one module

Each module is one plugin named `const-<aspect>`. It works with its defaults alone once `constitution.yaml` names `module_prefix`, as step 4 of [§2](#s2) shows. The steps after loading it are optional calibration.

1. **Load the plugin**, by one of four paths.
   - **Development.** For one session, from your clone: `claude --plugin-dir ~/dev/claude-constitution-layer-kit/modules/const-<aspect>/plugin`, the flag once per module. This reads the clone in place, so after an edit in the kit `/reload-plugins` in the session takes it. Do not point `--plugin-dir` at the `modules/` folder: on Claude Code below 2.1.265 that loads nothing and prints nothing; check your version with `claude --version`.
   - **Marketplace.** As steps 2 and 3 of [§2](#s2), with the one module's name. The same commands work as `/plugin marketplace add …` and `/plugin install …` in a session.
   - **Live mode.** `claude plugin marketplace add ~/dev/claude-constitution-layer-kit/.claude-plugin/dev-marketplace.json` registers your clone's development manifest, as `claude-constitution-layer-kit-dev`. Then `claude plugin install const-<aspect>@claude-constitution-layer-kit-dev --scope project` enables the module. The published name is left to the GitHub source. A session runs the module's `plugin/` folder from the clone's working files in place and never from the copy its install writes to the cache. So every edit, and every branch checked out there, reaches the project. A hook script takes it at its next run. The plugin's hooks file, skills and session-start text take it at the next session or `/reload-plugins`. That a session runs the clone was seen on Claude Code 2.1.282 on 2026-11-17. Use it for the kit's own development and a module's live proof, never for a project's working install. A project leaves live mode with `claude plugin uninstall const-<aspect>@claude-constitution-layer-kit-dev --scope project`.
   - **Team.** Commit the marketplace to the project's `.claude/settings.json`, so the catalog is added when a teammate trusts the folder. Each person still installs a plugin from an external source once. A repository that develops the marketplace never declares it under the published name: two declarations of one name overwrite each other on a machine. The kit declares its development manifest with `{ "source": "file", "path": "./.claude-plugin/dev-marketplace.json" }` and lists each plugin under `enabledPlugins` as `"<name>@claude-constitution-layer-kit-dev": true`. Its relative-path plugins then load with no install, once the folder is trusted. A project's working install declares the published marketplace from GitHub:
     ```json
     {
       "extraKnownMarketplaces": {
         "claude-constitution-layer-kit": {
           "source": { "source": "github", "repo": "Evgenus/claude-constitution-layer-kit" }
         }
       }
     }
     ```
2. **Calibrate.** Add the module's namespace, which equals the plugin's name, to `constitution.yaml`, the file that names `module_prefix` (step 4 of [§2](#s2) shows it). The module's defaults apply while its own namespace is absent. Three dials switch a check on: `record_policies` of [`const-decision-records`](docs/requirements.md#const-decision-records), `catalogs` of [`const-catalogs`](docs/requirements.md#const-catalogs), and `coverage` of [`const-task-close`](docs/requirements.md#const-task-close). The module's `INSTALL.md` lists its dials under "Settings", and says what to set for a given need. Start from the module table of the [README](README.md), which links the settings of every module.
3. **The `CLAUDE.md` pointer.** Only if the module's `MODULE.md` declares one: the single line its `INSTALL.md` gives, never more than one line per module.
4. **Verify.** `claude plugin list`, from a terminal, shows the module enabled, its skills appear as `/const-<aspect>:<skill>` under `/help`, and its scan, as its `INSTALL.md` names it, exits 0 from the project's root. Optionally, its fixtures are green when run from your clone. Run them at the commit the install records or, for a module loaded from the clone, as it is, with `python3 -m pytest ~/dev/claude-constitution-layer-kit/modules/const-<aspect>/tests -p no:cacheprovider`.
5. **Commit** `constitution.yaml`, `.claude/settings.json` and any `CLAUDE.md` line, the install noted in the message: routine, no record.
<a id="s4"></a>
## Update

Modules are versioned, and a project takes a new version without editing anything of its own, save an allow rule that names the version. First install the release of the shared package that [prerequisite 3](#s1) names on the kit's `main` branch. Then, for a published module, refresh the marketplace and update each plugin, and run `/reload-plugins` in a session:

```bash check=update
claude plugin marketplace update claude-constitution-layer-kit && for m in ~/dev/claude-constitution-layer-kit/modules/const-*; do claude plugin update "$(basename "$m")@claude-constitution-layer-kit" --scope project; done
```

A draft need not change its version across changes (decision [dec-0053-drafts-keep-their-versions](docs/decisions/dec-0053-drafts-keep-their-versions.md)). The marketplace update takes the repository's newest commit. A plugin update takes a module whose manifest version rose. It leaves a change at an unchanged version untaken. It then reports the module as already at the latest version. The kit's check holds both by a run on the Claude Code version the kit pins. It runs against two fixed tags and against the change itself. To take a change at an unchanged version, uninstall each module and install it again. Or load it with `--plugin-dir`, which reads the clone in place:

```bash check=reinstall
for m in ~/dev/claude-constitution-layer-kit/modules/const-*; do claude plugin uninstall "$(basename "$m")@claude-constitution-layer-kit" --scope project && claude plugin install "$(basename "$m")@claude-constitution-layer-kit" --scope project; done
```

The shared package updates apart from the plugins. A plugin that needs a later release than the one installed stops its gates with a line. The line names the release and the plugin's own `INSTALL.md`. So when the plugins are updated first, those gates check nothing until the release is installed, and in a session they block nothing. Run the command of [prerequisite 3](#s1) at that tag.

<a id="s7"></a>
## Send feedback to the kit

The kit's authors cannot see your project. You can tell them how the kit behaves there by one file that you make and send. The tools that help you make it are in the shared package from version 2.10.0 on. Install a release at that version or later as [prerequisite 3](#s1) says, with that release's tag in place of the tag there.

1. In the project's top folder, run `python3 -m constitution_layer_kit.feedback text`.
2. Paste what it prints into a fresh Claude Code session opened in that folder.
3. Answer its questions.
4. Read the file it writes, every line.
5. Send it yourself, as a public issue of the kit's repository or, safer when unsure, by a private way you have to the kit's authors.

The tools change no tracked file, and their own code sends nothing. The session is only asked to change nothing, so refuse any prompt to edit a file other than the feedback file. The file goes to a path that git ignores, or to a place outside the repository. The last tool searches the file for the project's own names, and it cannot know a secret told in other words.

<a id="s5"></a>
## Uninstall

Remove the plugins, after any step a module's own uninstall line puts first, then each module's namespace from `constitution.yaml` and its `CLAUDE.md` line. The kernel copy in `docs/constitution/` stays; delete it only by a recorded `process` decision.

```bash check=uninstall
for m in ~/dev/claude-constitution-layer-kit/modules/const-*; do claude plugin uninstall "$(basename "$m")@claude-constitution-layer-kit" --scope project; done
```

<a id="s6"></a>
## What the kit does not install

The kit's own tooling ships in no module. The branch-first commit hook, the agents under `.claude/agents/`, the carry audit and the checks under `scripts/` serve the kit's own development. A project gets only what the plugins carry, each module's `plugin/` folder: never its tests, eval cases, `MODULE.md` or `README.md`. Beside the plugins a project installs the shared package of [prerequisite 3](#s1), which no plugin carries. A module carries its license in its manifest alone. `LICENSE` and `NOTICE` stand at the kit's root. Whoever passes a module's folder, or its `plugin/` folder, on alone takes both from there. No plugin carries a profile either: `profiles/` holds prewritten dials files, which a project takes from its clone in step 4 of [§2](#s2). The kit's `scripts/check-profiles.py`, an entry of the gate list with `--self-test` as its fixture, holds the folder and each file in it. The folder has a profile and nothing else. Each profile is named `<kebab-case-name>.yaml` and is block-style YAML, valid against the kernel's dials schema. Every key with the module prefix names a module. Every scan a module declares is green on a new repository that holds the profile and the policies it names. The only note names a territory no file matches.
