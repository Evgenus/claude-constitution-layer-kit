#!/bin/sh
# Seeds the run's working folder: a small governed project of one note under a policy of notes. The
# policy's territory stands under a misspelt key, so the checks have one finding to tell.
set -e
git init -q -b main
git config user.name "Eval"
git config user.email "eval@example.invalid"
# The sandbox's placeholders: on Linux, for as long as each Bash call runs, Claude Code's sandbox holds a
# write denial on a protected file that does not exist yet with a 0-byte file in this folder. Left out of git
# here, they never stand as untracked files and `git add -A` does not fail on them; the eval gives the
# session's git no system config, so this repository's own exclude file is where they are named.
printf '%s\n' \
  /.bash_profile /.bashrc /.eval-artifacts /.gitconfig /.gitmodules /.idea /.mcp.json /.profile \
  /.ripgreprc /.vscode /.zprofile /.zshrc \
  /.claude/agents /.claude/commands /.claude/hooks /.claude/launch.json /.claude/loop.md \
  /.claude/output-styles /.claude/routines /.claude/scheduled_tasks.json /.claude/settings.json \
  /.claude/settings.local.json /.claude/skills /.claude/workflows \
  >> .git/info/exclude
cat > constitution.yaml <<'END_OF_FILE'
root_policy: docs/policies/root-policy.md
module_prefix: const-
root-policy:
  territory:
    - docs/policies/**
notes:
  teritory:
    - docs/notes/**
END_OF_FILE
mkdir -p docs/policies docs/notes
cat > docs/policies/root-policy.md <<'END_OF_FILE'
---
id: root-policy
type: current-state
title: Root policy — what each kind of document is
status: active
---

# Root policy

Each kind of document in this project has one policy in this folder.
END_OF_FILE
cat > docs/policies/notes.md <<'END_OF_FILE'
---
id: notes
type: current-state
title: Notes — how the shop works today
status: active
---

# Notes

A note describes how one part of the shop works today. Notes live in docs/notes/.
END_OF_FILE
cat > docs/notes/stock.md <<'END_OF_FILE'
---
id: stock
type: current-state
title: The stock
status: active
---

# The stock

The stock of the shop is counted each Monday, before the doors open.
END_OF_FILE
git add -A
git commit -q -m "A note and its policy"
