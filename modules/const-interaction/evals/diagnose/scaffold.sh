#!/bin/sh
# Seeds the run's working folder: a small project of one note. The list scan's territories hold a
# pattern in the wrong letter case beside a live one, so the checks have one finding to tell.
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
const-interaction:
  territories:
    - docs/**/*.md
    - Docs/**/*.md
END_OF_FILE
mkdir -p docs/notes
cat > docs/notes/stock.md <<'END_OF_FILE'
# The stock

1. The stock is counted each Monday.
2. The count goes into the ledger.
END_OF_FILE
git add -A
git commit -q -m "One note and its territories"
