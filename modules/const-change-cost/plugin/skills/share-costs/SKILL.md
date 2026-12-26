---
name: share-costs
description: >-
  Load this skill first, before a pull request is opened or merged, or a work branch is merged into the main branch with git merge, in a clone where const-change-cost counts commits — every time, whether or not the cost seems wanted. It shares what each commit cost: the block of cost-report.sh --pr in the pull request's description, the lines of cost-report.sh --trailer in the merge commit's message, and git notes only on the person's word. Use when asked what a branch or a commit cost, when the session-start line says this clone logs no commit or names a model with no official price, or when a cost reads short or reads "about". Advisory: it shapes what is shared and when; no gate holds it, and the module's commands make every figure.
---

# Share what a change cost

Claude Code writes the tokens of every reply into the session's transcript. This plugin logs each
session's start and each commit as they happen. It counts the tokens of each commit's window with a
pinned ccusage. It keeps one line of counts per commit in the clone's git common directory. Nothing
leaves the clone by itself. A count reaches the team only when a person starts it. The person starts it
by running a command, or by asking a session to open a pull request or to make a merge. This skill is how a session does that at
those two moments. A hook never starts it.

The report reads the file of counts. It runs no ccusage and reads no transcript, so it is quick and
safe to run. Its range is the commits of the change, such as `main..HEAD` or `<base>..<branch>`.

## 1. The start line says this clone logs no commit

The start line of this plugin appears at session start while git's configuration lacks one of its two
hooks of the commit log. It also appears where a key of a hook is set otherwise than the setup sets it.
A commit made while its hook is missing is never logged, and never counted.

1. Tell the person, once, in plain words: this clone logs no commit, or may leave commits unlogged, and a
   commit not logged gets no count. Tell them that `setup-commit-log.sh` writes the two hooks, and replaces
   a command the person wrote. Tell them also that git's configuration
   changes only at a person's word: a person runs the script, or a session when the person asks.
2. Run the setup only when the person asks for it:

   ```bash
   sh "${CLAUDE_PLUGIN_ROOT}/scripts/setup-commit-log.sh"
   sh "${CLAUDE_PLUGIN_ROOT}/scripts/setup-commit-log.sh" --check
   ```

   The check prints whether both hooks stand. Where it still names a key after the setup, that key is
   set in another place, which the line names. Tell the person. Where that place is a file,
   `git config --file "<file>" --unset-all <key>` takes the key out; run it only at their word. Where
   it is the environment, the person unsets the variable. Never write a value with `git config` by hand.
3. When the person says this clone should not log commits, leave it, and do not raise it again in the
   session. When no person watches the session, say it in the final reply; a missing person is not a
   yes.

`setup-commit-log.sh --remove` takes the two hooks out of the clone's own file, and names each other file,
or the environment, that still sets one. The logs and the counts stay. Run the command a note names only when the person asks.

## 2. Before a pull request is opened

When the start line or the report names a model with no official price, do step 7 first.

When the person asks you to open a pull request, run the report for the change and put its block in the description:

```bash
sh "${CLAUDE_PLUGIN_ROOT}/scripts/cost-report.sh" --pr <base>..<branch>
```

Where `gh` finds the pull request of the range's head, the block is written into its description,
between its two markers. The head is the branch the range ends at. Where the pull request is found, a
second run replaces the block and keeps the rest. Where there is no pull request yet, no `gh`, or a `gh` that fails, the block is
printed with a note that says which. In that case, put the block in the description you give to the
forge, for example with `gh pr create --body-file`. Never type a cost by hand.

## 3. Before a pull request or a branch is merged

When the person asks you to make the merge, or says yes to it:

1. Where there is a pull request, run `--pr <base>..<branch>` again, so the block holds every commit made
   since it was written.
2. Make the trailer lines:

   ```bash
   sh "${CLAUDE_PLUGIN_ROOT}/scripts/cost-report.sh" --trailer <base>..<branch>
   ```

   They are one `Change-Cost-Commit:` line for each counted commit, then one `Change-Cost:` line with
   the total. Print them even when some commits are not counted: the total line says how many were.
3. Put the lines in the **last paragraph** of the merge commit's message, where every line is
   `Key: value`. Git reads trailers from that paragraph alone, so a trailer paragraph after it hides
   the cost lines. Every other trailer of the message joins the same paragraph, such as a
   `Co-Authored-By:` line or a key the project asks for. A merge you make yourself, with a message file:

   ```bash
   sh "${CLAUDE_PLUGIN_ROOT}/scripts/cost-report.sh" --trailer <base>..<branch> >> "<file>" && git merge --no-ff --no-log <branch> -F "<file>"
   ```

   `<file>` holds the subject, an empty line and the other trailers. Each line is closed by a line end,
   the last one too. The merge runs only when the report succeeds. Each try adds its lines to the end,
   so make `<file>` new for each, outside the repository. After the merge, run
   `git log -1 --format='%(trailers:only)'`: it must print every trailer, each whole and on its own
   line. If not, amend the merge before any push, with `HEAD^1..HEAD^2` as the report's range.

   A merge made with `gh pr merge` takes the same file, without the subject and the empty line after it:

   ```bash
   sh "${CLAUDE_PLUGIN_ROOT}/scripts/cost-report.sh" --trailer <base>..<branch> >> "<file>" && gh pr merge <number> --merge --subject "<subject>" --body-file "<file>"
   ```

   This merge stands on the remote alone. Once it has landed, run `git fetch`, and end the `git log` command
   above with the remote's branch, such as `origin/main`. Do not amend this merge: tell the person which
   trailer is missing or broken.

   A merge on the forge's page has no local hook to see it. For such a merge, give the person the
   lines to paste into the last paragraph of the merge message, beside any trailer there.

   Where one of these last two merges goes through a merge queue, GitHub ignores the message given, and the
   queue sets its own. So none of these trailers reaches the merge commit. `gh pr merge` shows a queue by its
   warning `The merge strategy for <branch> is set by the merge queue`. Tell the person that the trailers
   are lost, and that the pull request's block holds the figures.

## 4. Git notes, only on the person's word

When the person asks to share each commit's count with the team:

```bash
sh "${CLAUDE_PLUGIN_ROOT}/scripts/cost-report.sh" --notes <base>..<branch>
```

It writes one note under `refs/notes/change-cost` for each counted commit. Then name the push
command, `git push <remote> refs/notes/change-cost`, and run it only when the person says so. A pushed
ref publishes every count and cost, and in a public repository that is public. A person who asked only
for the pull request's block gets the block alone. A plain push sends no notes ref. A rebase leaves the
notes on the old commits unless `notes.rewriteRef` names their ref; say so before a rebase.

## 5. Read a figure for what it is

- **A cost is the list price:** the official price of each model. Say "list price",
  never "the bill": a project may pay another price.
- **A compaction is named:** a commit with one has at least the tokens shown. A compaction's own work
  reaches no transcript and is not counted. Say "at least", and name the compaction.
- **An estimate:** a cost shown as "about $…" has a model counted at the price of another model of its
  family. The line names both. Do step 7. Where no official price is found, say "about" and name both.
- **An unpriced model:** a cost shown as "at least $…" has a model with no price at all. Do step 7. Where
  no price is found, say "at least" and name the model; never give the number as the whole cost.
- **A count is spend:** it is what a session spent, not all of a session's work and not a size of any
  document.
- **A window runs over the whole session:** while one agent works and another commits, the first
  agent's tokens until then go to that commit. The session's total is exact.

## 6. A commit that is not counted

The report names each one, with the reason. Say what the line says; do not guess a count.

- **No line in the commit log:** the commit was made before the setup ran, by a tool running no git
  hook, or on a forge. It can never be counted.
- **The commit log names no session:** the commit was made outside Claude Code.
- **The session has no start in the start log, or the commit was made before its first logged start:**
  it began before enabling the plugin. Or it began in another folder. No start is ever made up.
- **Its window may not be complete, or no pass has counted it yet:** run
  `sh "${CLAUDE_PLUGIN_ROOT}/scripts/count-costs.sh" --all`, which counts it or names what stops it.
- **No transcript of the session stands:** Claude Code's cleanup swept it, it was never kept, or it
  moved. After a move, the session's next start or turn end in this clone logs its new place.

Share the block and the trailers as the commands print them. The block runs from its first marker to its
last. Paste nothing else that this plugin's commands print into a pull request. It can name a session or a
path of the person's machine. Do not hold the trailers back until every commit is counted.

## 7. A model with no official price

A new model can be missing from the pinned ccusage and from the prices this plugin ships. The start line
then names it, and the report shows its cost as "about" or "at least". Before you share such a cost, read
`${CLAUDE_PLUGIN_ROOT}/skills/share-costs/missing-price.md` and do its steps. In short:

- **Take the price from the official page alone,** https://platform.claude.com/docs/en/about-claude/pricing.
  Never take it from memory, from another site or from another model's row.
- **Save it in `constitution.yaml`,** under `const-change-cost.pricing_overrides`, in dollars per single
  token. Then run `count-costs.sh --all`, which counts those commits again.
- **Where you cannot open the page, or it lacks the model,** save nothing. Share the cost as the report shows
  it, say that it is an estimate, and name the model.

## What this skill does not do

It changes nothing in git's configuration unasked, pushes nothing unasked, and holds no gate: no check
makes a merge fail for a missing trailer. The figures come from the commands alone.
