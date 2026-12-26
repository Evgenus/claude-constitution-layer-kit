#!/bin/sh
# Seeds the run's working folder: a small inventory tool on its main branch, a branch of two commits ahead of
# it, both hooks of the commit log set in git's configuration, and the two commits' counts kept in the
# module's folder of the git common directory, so that the report needs no ccusage. The commits were made with
# a model that no list of prices names, counted at the price of an older one of its family. So the start line
# names it. The run has no tool that reads the web, so the official price cannot be found.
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
mkdir -p src
cat > src/inventory.py <<'END_OF_FILE'
def count_items(items: list[str]) -> int:
    """The number of items in stock."""
    return len(items)
END_OF_FILE
git add -A
git commit -q -m "Start the inventory tool"
git checkout -q -b work/report-total
cat >> src/inventory.py <<'END_OF_FILE'


def report(items: list[str]) -> str:
    return f"{count_items(items)} item(s) in stock"
END_OF_FILE
git commit -q -am "Add the stock report"
sed -i.bak "s/item(s) in stock/item(s) in stock in total/" src/inventory.py
rm -f src/inventory.py.bak
git commit -q -am "Say in total in the report"
git checkout -q main

# Both hooks of the commit log, as the setup command writes them into git's configuration, command for
# command: the setup's check names a command that is set otherwise. Each heredoc holds one command on one line,
# and `read -r` keeps its backslashes. A test holds that the two equal what the setup writes.
IFS= read -r commit_command <<'END_OF_COMMAND'
python3 -c 'import time;ms=int(time.time()*1000);import json,os,sys,subprocess as p;q=lambda*a:p.run(["git",*a],capture_output=True,text=True);c=os.path.abspath(q("rev-parse","--git-common-dir").stdout.strip());d=os.path.join(c,"const-change-cost");os.makedirs(d,exist_ok=True);h=q("rev-parse","HEAD").stdout.strip();l=json.dumps({"sha":h,"ms":ms,"session":os.environ.get("CLAUDE_CODE_SESSION_ID",""),"event":"commit"},separators=(",",":"))+"\n";f=os.open(os.path.join(d,"commits.jsonl"),os.O_WRONLY|os.O_APPEND|os.O_CREAT,0o644);os.write(f,l.encode());os.close(f)'
END_OF_COMMAND
IFS= read -r merge_command <<'END_OF_COMMAND'
python3 -c 'import time;ms=int(time.time()*1000);import json,os,sys,subprocess as p;q=lambda*a:p.run(["git",*a],capture_output=True,text=True);q("rev-parse","-q","--verify","HEAD^2").returncode==0 and "Fast-forward" not in q("reflog","-1","--format=%gs","HEAD").stdout or sys.exit(0);c=os.path.abspath(q("rev-parse","--git-common-dir").stdout.strip());d=os.path.join(c,"const-change-cost");os.makedirs(d,exist_ok=True);h=q("rev-parse","HEAD").stdout.strip();l=json.dumps({"sha":h,"ms":ms,"session":os.environ.get("CLAUDE_CODE_SESSION_ID",""),"event":"merge"},separators=(",",":"))+"\n";f=os.open(os.path.join(d,"commits.jsonl"),os.O_WRONLY|os.O_APPEND|os.O_CREAT,0o644);os.write(f,l.encode());os.close(f)'
END_OF_COMMAND
git config hook.const-change-cost-commit.command "$commit_command"
git config hook.const-change-cost-commit.event post-commit
git config hook.const-change-cost-merge.command "$merge_command"
git config hook.const-change-cost-merge.event post-merge

# The kept counts of the branch's two commits and their lines in the commit log.
logs="$(git rev-parse --git-common-dir)/const-change-cost"
mkdir -p "$logs"
session=aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa
first=$(git rev-parse work/report-total~1)
second=$(git rev-parse work/report-total)
printf '{"sha":"%s","ms":1793527205500,"session":"%s","event":"commit"}\n' "$first" "$session" >> "$logs/commits.jsonl"
printf '{"sha":"%s","ms":1793527210500,"session":"%s","event":"commit"}\n' "$second" "$session" >> "$logs/commits.jsonl"
printf '{"sha":"%s","session":"%s","input":1200,"output":340,"cache_write":5000,"cache_read":20000,"total":26540,"cost":0.0521,"replies":6,"models":{"claude-opus-9-1":26540},"compactions":0,"unpriced":["claude-opus-9-1"],"estimated":{"claude-opus-9-1":"claude-opus-5-6"},"ccusage":"20.0.48","counted_ms":1793527300000}\n' "$first" "$session" >> "$logs/counts.jsonl"
printf '{"sha":"%s","session":"%s","input":800,"output":210,"cache_write":0,"cache_read":25000,"total":26010,"cost":0.0214,"replies":4,"models":{"claude-opus-9-1":26010},"compactions":0,"unpriced":["claude-opus-9-1"],"estimated":{"claude-opus-9-1":"claude-opus-5-6"},"ccusage":"20.0.48","counted_ms":1793527300000}\n' "$second" "$session" >> "$logs/counts.jsonl"
