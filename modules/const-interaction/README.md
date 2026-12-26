# const-interaction

<a id="a1"></a>
## What it gives you

Answer in the shape the question has, the answer first. List every assumption, and make every list item addressable. Put honesty over agreement. Stop before a hard-to-reverse act and wait for a yes, with a gate on listed destructive commands.

In plain words: nine rules for every reply are printed into every session, and one of them has a gate. The rules say how to answer: the answer first, assumptions listed, every item citable, findings never softened, no hard-to-reverse act without a yes. An assumption is something the reply took as true to do the work. An addressable item carries a handle, a number, a letter or a short key, so you can cite it without quoting it. Honesty over agreement means the reply says a request is wrong, even after you decided. A hard-to-reverse act is one you cannot undo, such as a forced push. A destructive command is a shell command on a list the module holds, such as a hard reset. The gate stops a listed destructive shell command until you confirm it.

<a id="a2"></a>
## Why use it

A short question is answered by a page. A yes-or-no question opens with three paragraphs of context, and the word arrives at the end, if at all. The assumption that made the answer possible is never said, so the user cannot correct it. A list of findings has no handles, so the user quotes a sentence to point at one. A request that is wrong is carried out with a softened note. A failure is reported as done because nobody checked. And a forced push, a hard reset or a recursive delete stays one keystroke away from a session that never learned the rule.

With the module installed, every session starts with the nine rules in its context. A yes-or-no question gets its word first. An assumption is written down where the user can correct it, and a list of findings carries handles. A forced push or a hard reset stops at a prompt that names the risk and the safer alternative. A scan finds the list items with no handle in the project's documents.

<a id="a3"></a>
## How Claude behaves with it

At every session start, nine rules for every reply are added to the session's context, about 2,300 characters. The reply matches the shape the question asks for: a yes-or-no question is answered with the word first. The answer stands first, and the elaboration follows only when asked. Every assumption is listed under its own heading, and one that would change the work is a question. A wrong or unreasonable request is said to be so. A failure is never hidden, and unverified work is never reported as done. Every list, table and option set carries a stable handle per item. A gap in the rules is a routine call noted in the commit, or, at recorded stakes, a question. A procedure the project has not written is never invented on the spot. Before a hard-to-reverse act, the consequence and the reversible alternative are stated and a yes is waited for. And chat is plain language for a reader whose first language is not English.

One of those rules has a gate. Before every shell command, the command is read. Where it matches an entry of the destructive list, the platform asks you to confirm. The default list has seventeen entries, a forced push and a hard reset among them. The prompt shows why the act is hard to reverse and what the reversible alternative is. You confirm once per command. Where no prompt can be shown, in a headless session, the command is denied with the same reason. The model then waits for a yes in chat.

```text
RED: destructive command: 'git push --force origin main' matches the entry git push with --force
  why: a forced push rewrites the branch on the remote: every other clone of it diverges, and the commits it replaced are unreachable there
  fix: push with --force-with-lease, which refuses when the remote moved, or push a new branch and open a pull request; to run it as written, confirm at the prompt — where no prompt can be shown, get the user's yes in chat and run it again, one yes per command; to stop gating it, remove the entry from const-interaction.destructive in constitution.yaml
```

A second check holds the handle rule for documents. A scan reports every bulleted list item in the project's Markdown files that opens with no handle: a number, a letter or a short key.

<a id="a4"></a>
## How it works

**The hook at session start.** A hook on the session-start event prints the nine rules into the session's context. Then it prints one line naming how much a reply says beyond its answer. When the project picks the quieter setting for how loud a match is, and its destructive list is not empty, it prints one line. The line says that a listed command runs unasked. It prints one line when the destructive list is empty, so a gate that examines nothing is never silent. Then it prints one line for each plain default command that a non-empty destructive list lets pass. A plain default command is the words of one entry of the default list with one of its flags. Where the entry has no flags, it is the words alone. An example is `git reset --hard`. The platform's cap is 10,000 characters on what a session-start hook prints. Where it counts the text over the cap, it prints those commands in one line. After them, one line says that another form of a default may pass unnamed. And it prints one line for each default wrapper or shell the project's dials drop or replace.

**The hook before a shell command.** A hook on the event before a shell command runs before every command of the platform's `Bash` tool. It splits the command as the platform does, on `&&`, `;`, `|` and the rest, and looks inside `$(…)`. It strips wrappers such as `sudo`, `env` and `time`, and reads the string a shell such as `bash -c` is told to run. It steps over a program's options to find its verb. Where a piece matches an entry, it answers the platform with the entry's teaching text and the ask decision. It cannot see a command built from a variable, an `eval`, a script file that deletes, or a deletion through a file tool. Nor can it see an argument the entries cannot name, such as `git checkout` of any path. The list is the gate; the class is the rule.

**The explain.** The same script has a second mode, run by hand with a command as its argument. It shows the reading of the command and what the list does to it, without running it, and exits 2 on a finding.

**The list scan.** A command-line scan over every Markdown file git lists, exit code 2 on a finding. It reads a grammar: the handle forms are patterns. A project whose documents key items by a bold label or a link adds those forms.

**The effect report.** A command you run by hand from the project's root, `sh <plugin root>/scripts/effect-report.sh --since <YYYY-MM-DD>`. It counts four rules. The module stays on with its list. A destructive command is not run another way while the prompt waits. The main branch has no list without handles. And the last reply before each of your messages follows the nine rules. It reads the session transcripts the module's log names, the log itself and the git history. At each moment a rule applies, it counts whether the rule was followed, bypassed or missed. `--since` limits it to a date. Run by hand, it finds the module's log only where `log_dir` is set, so name the folder of this project's session transcripts with `--transcripts`. The last rule needs judgment, so a language model judges it, only when you add `--reader`. Its counts stand on lines of their own. It blocks nothing, sets no threshold and is never red.

**The diagnosis.** A skill that only you start, `/const-interaction:diagnose`. First it runs checks of how the module is set up in the project, with no model. A setting can be valid and still do nothing, and a list can leave out a command you meant to stop. Then it can run small tasks in a copy of the project, on your own Claude plan. It does so only after your yes to the price, and only on macOS. After a task, a second model may read what the session wrote and say what it claims. It tells you what the session did and asks whether you meant that. It makes an edit only on your yes to that one edit. It sees only what its checks and tasks look for. It blocks nothing and is never red.

**Settings.** The module works with no configuration: the default destructive list, the default wrappers and shells, every Markdown file, and six handle forms. One dial replaces the destructive list; an empty list gates nothing and says so at every session start. Two dials add or drop a wrapper or a shell. Two name the documents the list scan reads and the handle forms. One adds the project's own examples of a bad reply beside a good one, printed at session start. One sets how much a reply says beyond its answer. One, `accepted`, holds the behaviours of a session that the team means, for the diagnosis. Two dials are every gate's: how loud a match is, and where the log goes. The quieter setting reports the match and lets the command run.

<a id="a5"></a>
## Get it

Install the shared Python package first, with the command in the module's [install note](plugin/INSTALL.md): the module's scripts import it and stop without it.

For one session, from a clone of the kit:

```bash
claude --plugin-dir <path to this module>/plugin
```

Or install it from the marketplace the kit's install guide names: `claude plugin install const-interaction@claude-constitution-layer-kit --scope project`. Then run the list scan from the project's root:

```bash
sh <plugin root>/scripts/check-list-handles.sh --scan
```

The full install procedure and every dial are in [INSTALL.md](plugin/INSTALL.md). The complete description of the module, with its rules, its messages and its limits, is [MODULE.md](MODULE.md).
