---
name: commit-before-edit
description: >
  Load this skill first, before the first edit of any change, such as a rename, a refactor or an
  edit of more than one file, and when a change is done — every time, whether or not the tree
  seems clean. Commit before you edit: commit a dirty tree before the first edit of any change,
  commit again after each coherent change, never end a turn with uncommitted work. A file outside
  the change that the user was asked what to do with waits for the answer. Use when a turn is ending,
  when the turn-end hook reports a dirty tree, or when rolling back to an earlier state. Advisory:
  the hook only reports the tree.
---

# Commit before you edit

Rollback points live in git, not in the chat's rewind. The rewind restores what the model wrote
through its file tools and nothing else. An edit made through the shell, a script, a heredoc or a
subagent stays. A rewind past it leaves a tree that matches no message. Work not committed did
not happen: it can be lost by the next edit, the next session, or the next rewind. So git is the
rollback layer, and a commit is the rollback point.

What is checked and what is not. This plugin's turn-end hook runs `git status --porcelain` in the
session's repository when a turn ends. It reports a dirty tree — any tracked change or untracked
file git does not ignore — once per turn. Under `severity: block` the model is asked to commit or stash, and
the turn continues once. Under `warn` the user is shown the notice. The second stop of a turn always
lets it end. While a subagent, a teammate or a workflow of the session still runs, the report
waits for the first turn end with none running. The hook cannot tell that agent's files from
yours, so commit your own work all the same. Whether a commit is coherent, and what its message says: yours.

## The three moments

1. **Before the first edit of any change,** such as a rename, a refactor or an edit of more
   than one file. If the tree is dirty, commit it first — whatever it holds is someone's work, and the
   change must be revertible on its own. Leave a file that waits for the user's answer, as in
   moment 3, and commit the rest by path. Ask again only before an edit of that file. With no such file:
   ```bash
   git add -A && git commit -m '<what is here and why>'
   ```
2. **After each coherent change.** One commit per thing that is done: a fix, a section, a fixture.
   The message says what changed and why, in the project's own conventions.
3. **At the end of a turn.** Never leave a dirty tree, except for files that wait for the user's answer.
   A change that is done is committed. A change
   that is half-done is committed as work in progress, its message saying so — or stashed, and the
   reply says so. A change that waits for a human yes is committed too, on its own branch. The
   yes is named in the merge that lands the branch, never given by leaving the tree dirty.
   A file outside your change that you asked the user what to do with, such as one a program wrote,
   is another case. A commit or a stash would act before the answer. Leave it, commit the rest by
   path, and say so in the reply. The hook reports it at each turn's end until it is settled.
   A commit also takes what is staged already. So first run `git reset -q -- <paths>` for what does
   not belong in it, with both paths of a rename. A clean tree is silent at the hook.

## Rolling back

`git revert <commit>` for a change that landed; `git checkout <commit> -- <path>` or
`git stash` for the working tree. Name the commit you are going back to; the chat's rewind is not a
rollback and is never relied on as one.

The checkout, and a revert, also replace a file that git ignores now and the older commit holds. Git has no
copy of what stands there now, and `git status` does not list it. So before a checkout, run
`git diff --name-only --no-renames --diff-filter=D <commit> -- <path>`. Before a revert, run it with
`<commit>^` and no path. The names start at the repository's top folder. A name in double quotes holds
codes, such as `\303\251` for an accented letter. Decode it before you look for the file. Copy each named
file that is still on disk to a place outside the repository.

## Scratch work

A scratch directory git ignores is invisible to the hook and is where trial files belong until the
task closes. A tracked scratch file is a working file, deleted at close.
