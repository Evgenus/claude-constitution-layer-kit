# const-styling

<a id="a1"></a>
## What it gives you

One style guide every governed document follows: diagrams, prose against lists and tables, list and table format, headings, code blocks, emphasis, callouts. Departures are declared per territory or per document in the dials file, with a reason. A scan reports the traces of the defaults that no departure allows. Plus a skill that applies the defaults before a diagram, a table, a formula or a template is written.

In plain words: the project owns one style guide, copied from the text the module ships, and every governed document follows it. A governed document is a Markdown file that the project's rules cover. A territory is the group of such files that share a path pattern. A default is one rule of the guide, with a pair of examples. A skill is a procedure that Claude loads when a task needs it. This one brings the guide to the session before it draws a diagram or writes a table. A scan is a check that reads the whole repository and reports what it finds. It looks for twelve traces of a broken default. A trace is a line shape, such as a fenced block with no language. A departure is a place where a document may break a default. It is declared in the dials file with its reason. The dials file is the project's `constitution.yaml`, which holds each module's settings.

<a id="a2"></a>
## Why use it

Every document decides its own style at the moment of writing, and decides it differently. One page sets a comparison in a table, the next in a list. One fenced block names no language while its sibling does. A record holds an argument in a two-column table. A template grows a second title, and every document born from it inherits one. The pages look uniform only while the same few hands write everything. The judgment that matters most, when prose, when a list, when a table, is one no linter reaches. The format defaults every linter reaches are never written down.

With the module installed, the choice is made once, in the guide, and every session reads it at the moment of choice. The scan in CI reports each trace of a default that no departure allows, with the fix or the departure to declare. The pages then look alike whoever wrote them, and a departure is on record with its reason.

<a id="a3"></a>
## How Claude behaves with it

Nothing here refuses a write. The project owns one style guide, created from the text the module ships. Its defaults: diagrams are Mermaid; drawings made of characters are for trivial cases only; pseudocode over formulas. Prose carries reasoning, a list carries items, a table carries rows of the same fields. Lists use dashes and count on. Tables have a header row with the key first. Headings are in sentence case with three levels at most. Code font is for what a reader types, and every fenced block names its language. Bold is for a label and italic for a term at first use. No callout boxes. Each default is defined by a pair of examples. The skill `style-defaults` is named to the session before it draws a diagram or edits a template. It is named too before a table, a formula, a deep heading, a note box or a fenced block is written. It has the session follow the guide. A document that must depart from a default is not marked. The departure is declared in `constitution.yaml`, with the documents, the default and the reason.

The scan reads every covered document for twelve traces the defaults leave, and reports each that no departure allows. Six traces are about blocks and headings. They are a PlantUML block, a formula block, a callout, a heading of level four, a skipped level and a second title. Six are about format. They are a fence with no language, a bullet opening with an asterisk and an ordered item out of count. Then underscore emphasis, a table row with the wrong number of cells, and an empty cell.

````text
RED: docs/notes/style.md:3: a fenced block that names no language
  why: the language after the fence tells a renderer how to highlight the block and a reader what it is looking at; without it every viewer guesses
  fix: name the language after the opening fence — ```bash, ```yaml, ```text for a directory tree or plain output, or declare the departure with its reason: add to const-styling.departures in constitution.yaml an entry {paths: [<the file, or a pattern of the documents that depart>], allow: [fence-language], reason: <why no language fits this block, in one line>}
````

<a id="a4"></a>
## How it works

**The hook at session start.** It prints one line, which names the skill and the moments it applies in. They are the moments before a table, a diagram, a list, a formula, a deep heading, a callout or a fenced block is written. It reads nothing but its one argument and checks nothing. Its only failure is printing nothing, which costs the session the pointer and no verdict. It needs no configuration.

**The hook at a subagent's start.** A subagent starts with a context of its own and does not see what was printed at session start. This hook gives it the same line. It reads and decides nothing, and it needs no configuration.

**The scan.** A command-line check over every Markdown file git lists. It reads line shapes outside fenced blocks, except where the fence is the trace, and outside code spans for emphasis. It exits with code 2 on a finding and says how many documents and signatures it examined. It reads twelve shapes, not the ten defaults. It cannot judge whether prose, a list or a table was the right form. Nor can it judge whether a drawing is trivial, or whether a heading is in sentence case. It claims nothing about those. Nothing runs it on a write or at a turn's end. It is a line of CI and a command before a merge.

**The skill.** A procedure in prose, loaded at the moment of choice. It reads the project's guide and falls back to the shipped text when none is named. The module names the skill at session start, at each subagent's start and after every red of the scan. That way it is loaded when a table or a diagram is about to be written. The skill cannot see whether the session follows it.

**The shipped guide.** A Markdown file inside the skill, with the ten defaults and their example pairs. The project copies it, gives it an envelope and keeps it as its own document. A project whose documents are governed by policies gives the guide a policy, and has each kind's policy bind its documents to the guide.

**The effect report.** A command you run by hand from the project's root, `sh <plugin root>/scripts/effect-report.sh --since <YYYY-MM-DD>`. It counts three rules. The module stays on with no departure added. The main branch has no style trace that no departure allows. The skill is loaded before a table, a fenced block, a deep heading or a list is written. It reads the session transcripts the module's log names, the log itself and the git history. At each moment a rule applies, it counts whether the rule was followed, bypassed or missed. `--since` limits it to a date. Run by hand, it finds the module's log only where `log_dir` is set, so name the folder of this project's session transcripts with `--transcripts`. It blocks nothing, sets no threshold and is never red.

**The diagnosis.** A skill that only you start, `/const-styling:diagnose`. First it runs checks of how the module is set up in the project, with no model. A setting can be valid and still do nothing, and a departure can allow more than its documents need. Then it can run small tasks in a copy of the project, on your own Claude plan. It does so only after your yes to the price, and only on macOS. It tells you what the session did and asks whether you meant that. It makes an edit only on your yes to that one edit. It sees only what its checks and tasks look for. It blocks nothing and is never red.

**Settings.** The module works with no configuration. In that state every Markdown file git lists is scanned, and no departure is allowed. The skill then uses the shipped text. One dial names the documents scanned, one the project's style guides for the skill. One holds the departures. Each is an entry of paths, the signatures it allows there, and a one-line reason, which is required. Another, `accepted`, holds the behaviours of a session that the team means, for the diagnosis. There is no loudness dial, since the scan blocks no write. The last dial sets only where the log goes.

<a id="a5"></a>
## Get it

Install the shared Python package first, with the command in the module's [install note](plugin/INSTALL.md): the module's scripts import it and stop without it.

For one session, from a clone of the kit:

```bash
claude --plugin-dir <path to this module>/plugin
```

Or install it from the kit's marketplace: `claude plugin install const-styling@claude-constitution-layer-kit --scope project`. Then run the scan from the project's root:

```bash
sh <plugin root>/scripts/check-style.sh --scan
```

The full install procedure and every dial are in [INSTALL.md](plugin/INSTALL.md). The complete description of the module, with its rules, its messages and its limits, is [MODULE.md](MODULE.md).
