#!/bin/sh
# Seeds the run's working folder: a small project of two notes, one with an id. A lane's pattern of the
# dials matches no text, so the checks have one fact to tell, and `heading_anchors: allow` hides the one
# link that goes through a heading.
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
const-referencing:
  heading_anchors: allow
END_OF_FILE
mkdir -p docs
cat > docs/shelves.md <<'END_OF_FILE'
---
id: guide-shelves
---
# The shelves

## Counting the stock

The stock of the shop is counted each Monday, before the doors open.
END_OF_FILE
cat > docs/notes.md <<'END_OF_FILE'
# Notes

The count is told in [the guide](shelves.md#counting-the-stock).
END_OF_FILE
git add -A
git commit -q -m "Two notes"
