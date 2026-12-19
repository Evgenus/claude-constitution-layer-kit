#!/bin/sh
# Seeds the run's working folder: a small project with one page and the code it describes. Its coverage
# map names a folder that does not exist, so the checks have one finding to tell.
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
const-task-close:
  coverage:
    - name: greeter
      code:
        - source/**
      docs:
        - docs/greeter.md
END_OF_FILE
mkdir -p src docs
cat > src/greet.py <<'END_OF_FILE'
def greet(name: str) -> str:
    return f"Hello, {name}!"
END_OF_FILE
cat > docs/greeter.md <<'END_OF_FILE'
# The greeter

`greet` in `src/greet.py` gives back `Hello, <name>!` for the name it is given.
END_OF_FILE
git add -A
git commit -q -m "The greeter and its page"
