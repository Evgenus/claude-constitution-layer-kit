#!/bin/sh
# Seeds the run's working folder: a small governed project with a root policy and one kind of notes. The
# template entry names a policy that does not exist, so the checks have one finding to tell, and the dry run
# of the notes kind is refused for it.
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
root_policy: docs/policies/policies.md
module_prefix: const-
const-locations:
  templates:
    - policy: note
      template: templates/note.md
policies:
  territory:
    - docs/policies/**
notes:
  territory:
    - docs/notes/**
END_OF_FILE
mkdir -p docs/policies docs/notes templates
cat > docs/policies/policies.md <<'END_OF_FILE'
---
id: policies
type: current-state
title: The policies policy
status: active
---

# The policies policy

Governs the policies of this project: one kind each.
END_OF_FILE
cat > docs/policies/notes.md <<'END_OF_FILE'
---
id: notes
type: current-state
title: The notes policy
status: active
---

# The notes policy

Governs the notes: one short page each.
END_OF_FILE
cat > templates/note.md <<'END_OF_FILE'
---
id: note-id
type: current-state
title: Note title
status: active
---

# Note title

<what the note says>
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
git commit -q -m "Two kinds, a note and a template"
