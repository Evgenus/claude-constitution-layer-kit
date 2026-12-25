#!/bin/sh
# Seeds the run's working folder: a small project of one decision record under its record policy. The
# dial deciders gives a name where the skill reads a list, so the checks have one finding to tell.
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
module_prefix: const-
root_policy: docs/policies/policies-of-the-shop.md
policies-of-the-shop:
  territory:
    - docs/policies/**
records-of-the-shop:
  territory:
    - docs/records/**
const-decision-records:
  record_policies:
    - records-of-the-shop
  deciders:
    process: The owner
END_OF_FILE
mkdir -p docs/policies docs/records
cat > docs/policies/policies-of-the-shop.md <<'END_OF_FILE'
---
id: policies-of-the-shop
type: current-state
title: Where the policies of the shop stand
status: active
---

# Policies

Each policy of the shop is a page in this folder.
END_OF_FILE
cat > docs/policies/records-of-the-shop.md <<'END_OF_FILE'
---
id: records-of-the-shop
type: current-state
title: How the shop records its rulings
status: active
---

# Records

Each ruling of the shop is a page in docs/records/.
END_OF_FILE
cat > docs/records/rec-0001-one-count-a-week.md <<'END_OF_FILE'
---
id: rec-0001-one-count-a-week
type: task-record
title: The stock is counted once a week
status: inactive
stakes: process
decider: The owner
---

# The stock is counted once a week

The stock of the shop is counted once a week, on Monday morning.
END_OF_FILE
git add -A
git commit -q -m "One record and its policies"
