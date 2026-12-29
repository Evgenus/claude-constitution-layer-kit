# const-catalogs

<a id="a1"></a>
## What it gives you

Numbered kinds: a catalogued document's file name and id are one name, <prefix>-<nnnn>-<slug>. A new item's number must be free, and no two items of a catalog share one. Catalogs are declared in this module's own dial. Plus a skill for taking a number, renumbering after a collision, listing and citing.

In plain words: a numbered kind is a kind of document that people cite by number, such as a decision record. A catalog is all the documents of one kind. An item is one such document. Its name has a prefix that names the kind, a number with a fixed count of digits, and a short slug of words, for example `dec-0007-use-sqlite.md`. The id is a field at the top of the file, and it repeats that name without `.md`. A dial is one setting in the project's `constitution.yaml`; here it lists the catalogs. A collision is two items under one number, which happens when two branches each take the next one. A skill is a page of advice that Claude loads when the work needs it. The module checks the name and the id at the write, and refuses a number already taken. Its scan finds two items under one number. The skill says how to take the next number, how to renumber after a collision, and how to list and cite items.

<a id="a2"></a>
## Why use it

People cite decisions, tasks and incidents by number, "see D41". The numbers live wherever they were first typed: a register file, a heading, a chat message. Then the register moves, or an entry is renumbered, split or deleted. Every citation of the old number now points at nothing, or at something else, and nobody can tell which. Each citation written under a loose scheme is one more to repair when the scheme breaks. A number should mean one document for good.

With the module installed, a number is taken once and kept. A new document in a numbered folder is refused until its name carries a number no other item holds, and its id matches. A refusal over the number names the next one to take, while the width can still write one. Two branches that took one number are caught by the scan before the merge. A citation by number then leads to one document, for as long as the project lives.

<a id="a3"></a>
## How Claude behaves with it

The project declares its numbered kinds in `constitution.yaml`: a prefix, the folders where the kind lives, and how many digits a number has. A session that writes a Markdown file in one of those folders must name it `<prefix>-<number>-<slug>.md`. The number has exactly that many digits, and the file's `id` equals the name without `.md`. A new file must take a number no other item carries. Otherwise the write is refused. The refusal names the next free number, while the width can still write one, so the session can take it and write again. While no catalog is declared, nothing is examined. The session is told so in one line at every session start.

```text
RED: docs/records/second.md: file name 'second' is not rec-<4 digits>-<kebab-slug>, the form of catalog 'rec', whose territory holds this file
  why: an item of a numbered kind is cited by its number, and a citation resolves only when the number stands in the file's name, in one form for the whole catalog
  fix: rename the file to rec-<number>-<slug>.md: the number it is already cited by, or, if it has none, one more than the highest the catalog has held — the scan's last line names it — written with exactly 4 digit(s), zero-padded; the slug is lowercase words and digits joined by '-'; then set id to that name without .md. A README or an index, never a document of the kind, is not meant as an item: take it out with "!<path>" at the end of the entry's `territory` in constitution.yaml, and write each pattern of a whole folder there as one of files: "<name>/" or "<name>", with no other slash, as "**/<name>/**/*.md", "<dir>/<name>/" or "<dir>/<name>" as "<dir>/<name>/**/*.md", "<dir>/**" or "<dir>/*" as "<dir>/**/*.md"; run the scan before and after: its count of items may change by the files you take out alone; where that `territory` is an alias of a policy's, ask a person first, since that changes which documents the policy covers
```

The skill `catalog-item` is for the moments when a numbered document is created, renumbered, listed or cited. It teaches the rules the gate cannot hold. A new item takes one more than the highest number the catalog has ever held, deleted items included. A number is provisional until its branch lands on the main branch. At a collision between two branches, the item already on the main branch keeps its number and the other renumbers. If both have landed, the one that landed second renumbers. A gap is never filled. A catalog is listed with a git command, never kept in a register file.

<a id="a4"></a>
## How it works

**Before a write.** A hook runs before every `Write` and `Edit` of the platform's file tools. For a Markdown file in a declared catalog's folders it checks the name's form and that the id equals the name. For a file that does not exist yet, it checks that the number is free in the working tree. For the advice about the next number it also reads the branch's history. So a number a deleted item once held is not handed out again. It cannot see a rename made with `git mv`, a file written by a shell command, or two branches that took one number before they met.

**At session start.** Two hooks run. The first prints one line into the session's context while no catalog is declared. The line says that no document is examined and which dial to write. Once a catalog is declared it prints nothing. The second prints one line that names the skill and the moments to load it. It reads nothing, and it works without Python.

**At a subagent's start.** A hook gives the same line that names the skill to the subagent as its starting context. That is because a subagent does not see what was printed at session start.

**The scan.** The same checks over every Markdown file git lists, plus the one only a whole tree shows: two items of one catalog under one number. That is where two branches that each took a number meet. It exits with code 2 on a finding. Its last line names each catalog's highest number, the one a new item counts on from. Run it in CI on every pull request, where both branches are in the tree.

**The skill.** A procedure in prose, loaded when the activity occurs. Nothing in it blocks a write. The module names its skill at session start, at each subagent's start and after every red of the gate. That way the session knows when to load it.

**The effect report.** A command you run by hand from the project's root, `sh <plugin root>/scripts/effect-report.sh --since <YYYY-MM-DD>`. It counts six rules. Numbered documents are written where the hook sees them, and the module stays on at full strength. A refusal is fixed, not walked around. The skill is loaded after a refusal and before a numbered document. The main branch has no bad name and no repeated number. It reads the session transcripts the module's log names, the log itself and the git history. At each moment a rule applies, it counts whether the rule was followed, bypassed or missed. `--since` limits it to a date. Run by hand, it finds the module's log only where `log_dir` is set, so name the folder of this project's session transcripts with `--transcripts`. It blocks nothing, sets no threshold and is never red.

**The diagnosis.** A skill that only you start, `/const-catalogs:diagnose`. First it runs checks of how the module is set up in the project, with no model. A setting can be valid and still examine nothing, and a folder of numbered files can lie outside every catalog. Then it can run small tasks in a copy of the project, on your own Claude plan. It does so only after your yes to the price, and only on macOS. It tells you what the session did and asks whether you meant that. It makes an edit only on your yes to that one edit. It sees only what its checks and tasks look for. It blocks nothing and is never red.

**Settings.** The module works with no configuration beyond the one dial that switches it on, the list of catalogs. It reads no policy and nothing else of the dials file. A folder's patterns can be shared with the policy that governs the kind by a YAML alias, so the two never drift apart. A file in a catalog's folders that is not meant as an item, such as an index page, is taken out by a negated pattern. Another dial, `accepted`, holds the behaviours of a session that you told the diagnosis you meant. The other two are every gate's: how loud a finding is, and where the log goes. The quieter setting reports the finding and lets the write through, the path for adopting a kind that already has documents.

<a id="a5"></a>
## Get it

Install the shared Python package first, with the command in the module's [install note](plugin/INSTALL.md): the module's scripts import it and stop without it.

For one session, from a clone of the kit:

```bash
claude --plugin-dir <path to this module>/plugin
```

Or install it from the marketplace: `claude plugin install const-catalogs@claude-constitution-layer-kit --scope project`. Then run the scan from the project's root:

```bash
sh <plugin root>/scripts/check-catalog-item.sh --scan
```

The full install procedure and every dial are in [INSTALL.md](plugin/INSTALL.md). The complete description of the module, with its rules, its messages and its limits, is [MODULE.md](MODULE.md).
