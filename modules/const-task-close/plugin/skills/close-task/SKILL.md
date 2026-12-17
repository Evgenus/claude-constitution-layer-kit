---
name: close-task
description: >
  Load this skill first, before a task, a story, a branch or a pull request is finished, merged or
  handed off — every time, whether or not the close seems simple. It closes the task as one act:
  merge the deltas into the current-state documents that describe the changed code, run the range
  check, delete the working files, set the task's record inactive, commit as one change. Use when
  a change touched code and the question is which documents it owes, when writing a no-impact
  declaration, or when the range check is red. Advisory: it shapes the close; the check judges
  only the range.
---

# Close a task

A task that ends with its code merged and its documents untouched leaves two truths in the
repository. The next reader has to guess which one holds. Task close is one act, defined by
the constitution's conventions page the project adopted. The code and the current-state documents
that describe it change together. Then the task's record is set `inactive` and its working files
are deleted, git remembering both. Nothing here redefines that; this is the order of work.

What is checked and what is not. This plugin's range check reads the project's coverage map —
`coverage` under `const-task-close` in `constitution.yaml`, named pairs of code patterns and the
documents that describe that code. It turns red when a change touches a pair's code and neither
updates one of its documents nor declares no impact for that pair. Whether an update is right,
whether a declaration is honest, whether a file is a working file: judgment, and yours.

## 1. Name what the change owes

Run the check on the change as it stands, from the repository:

```bash
sh "${CLAUDE_PLUGIN_ROOT}/scripts/check-task-close.sh" --scan
```

On a branch it examines the commits since the trunk. The dial `trunk` under `const-task-close` names it, `main` by
default. The trunk is found as the local branch or as that branch on the remote that `trunk_remote` names, `origin` by
default. When both exist, the check takes the remote's if git finds the local one its ancestor or equal to it,
else the local one. `--since <ref>` names another base; `--change <commit>` examines one landed
change, a merge by its first-parent diff. Read the verdict: each `RED` line names a pair, the code paths the
change touched, and the documents that did not move. Exit 0 with a count of pairs is green. Exit 2
is a finding — fix the pair each `RED` names, or declare no impact for it. Exit 1 is a
configuration failure to repair first — the message says what.

## 2. Merge the deltas

For each pair named, open its documents. Change in them what the code change made false or
incomplete — a rule, a message, a dial, a path, a limit. Write the state as it now is; never a
changelog, never "as of this task". Intent that is not yet real belongs in the task's record, not
in a current-state page.

## 3. Declare no impact — only when true

A code change may leave a pair's documents true — comments reworded, a formatter pass, a
helper the page never describes. In that case, say so where the check reads it, one line per pair:

- **As a trailer** on a commit of the change. It stands in the message's **last paragraph, where every line is
  `Key: value`** — one line without a colon can hide the whole paragraph from git:
  `No-Doc-Impact: <pair name> — <why the documents are unaffected>`
- **Or in the description:** the same line on its own in the pull request's description. It is read
  only where the description is given to the check with `--body <file>`; where it is not, the
  trailer is the only form.

The reason is for the reviewer: write what a reviewer needs to agree. Never declare what an update
would have fixed. The key is `declaration_key` under `const-task-close` when the project changed it.

## 4. Delete the working files

Scratch scripts, notes that became the record's reasoning, trial outputs: delete them. Git can
bring back what a commit holds. It cannot bring back what no commit holds. Where a rule of the project,
or of a module it installed, asks for a yes before such a deletion, ask first.
Such a file is outside the change: it waits where it is for the answer, and the rest of the close
goes on.
A deleted file leaves its links dangling. Find each one and remove it, or redirect it
to where the content went — the record, the document — in the same change. When a module that
checks references is installed, its scan lists every link left dangling after the deletion. So
run it before the commit of step 6. The project may name their patterns in `working_files` under
`const-task-close`; the check then lists tracked files that match as a note. A file kept is kept
with a reason in the commit message. A fixture the check runs, a template, a script the project
keeps: code, not working files.

## 5. Set the record inactive

If the task has a record — a decision record, a plan — set its `status` to `inactive` in the same
change. Its ruling now lives in the documents it changed, and the record is evidence. It is kept
while something should still reference it. Once nothing should, it is deleted, and git history is
its archive. Whether anything should is judgment, never a count of links. When a
module that guards records is installed, its own skill defines when a record is `inactive`; this
step performs it. An active record whose scope sees no commits is stalled drift. Commit it back
or roll it back, never leave the halfway state as the truth.

## 6. Commit as one change, and check again

Commit the documents, the deletions and the status change together, the message naming the close.
Run the check once more. On green, open the pull request, or merge. Before a merge, read `stakes` in
each decision record the change adds. The project's conventions page says what the merge waits for:

- **`process`:** one human yes on the change, such as the approval of its pull request. Where no second
  person reviews it, the decider's word to merge it is that yes. The commit that lands the change names
  the yes.
- **`architecture`:** the review, as the project does it.
- **`product`, or no record added:** nothing more.

A request to close the task is not that yes. While that yes or a review is missing, do not merge. Leave
the change on its branch. Say in the reply what is missing, and name the record's `decider`.

Where the base branch has a merge queue, GitHub ignores the merge message given and writes its own. So name
the yes in the pull request's description before the queue takes it. If only the answer of `gh pr merge`
tells you of the queue, add it then, though it can be too late for the commit. The commit holds the
description only where the repository's default merge message is set to include it. Tell the person so, and
that the yes may stand in the pull request alone.

In a project's CI on a pull
request, the same check can run with `--since` given the base from the event. It can also take the
description as `--body`, where that CI writes it to a file:

```bash
sh <plugin root>/scripts/check-task-close.sh --scan --since <base commit> --body <description file>
```

where `<plugin root>` is the plugin's path on the runner: the placeholder above is filled only in a session.
Drop `--body` where the CI writes no description, and the trailers alone are read.
