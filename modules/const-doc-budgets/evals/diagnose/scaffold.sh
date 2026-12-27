#!/bin/sh
# Seeds the run's working folder: a small project of two notes under one ceiling. The ceiling
# names a folder that does not exist, so the checks have one finding to tell.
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
const-doc-budgets:
  ceilings:
    - name: notes
      paths:
        - doc/notes/**
      max: 2000
      level: warning
      window:
        from: 2026-12-01
        to: 2026-12-01
END_OF_FILE
mkdir -p docs/notes
cat > docs/notes/stock.md <<'END_OF_FILE'
# The stock

The stock of the shop is counted each Monday, before the doors open.
END_OF_FILE
cat > docs/notes/ledger.md <<'END_OF_FILE'
# The ledger

The ledger is a book on paper, kept in the office.
END_OF_FILE
git add -A
git commit -q -m "Two notes and their ceiling"
