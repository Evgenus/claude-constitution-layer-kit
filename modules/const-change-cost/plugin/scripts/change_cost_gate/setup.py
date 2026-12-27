"""The setup: the two hooks of the commit log, written into git's configuration at a person's word, removed
the same way, and checked.

Each hook is a whole command of git's own configuration, `hook.<name>.command` with `hook.<name>.event`:
git runs it with no plugin path, so its command is one line of POSIX shell that runs `python3 -c` with a
program of the standard library alone. The program takes its clock in milliseconds first, then appends the
SHA of `HEAD`, that time, the value of `CLAUDE_CODE_SESSION_ID` (empty when unset) and its event, in one
write, to `commits.jsonl` in the folder of the logs in git's common directory, making the folder where it is
missing. Only the setup command, run at a person's word, writes the two keys, and it writes nothing else
into git's configuration."""

from __future__ import annotations

import os
import shlex
import shutil
from collections.abc import Sequence
from pathlib import Path

from constitution_layer_kit.errors import ConfigurationFailure
from constitution_layer_kit.output import Output

from . import git as gitpart
from . import logs, messages
from .model import COMMITS, FOLDER, HOOK_COMMIT, HOOK_MERGE

# The program of both commands. It holds no single quote, so that the shell holds it whole in single quotes,
# and no compound statement, which would swallow what follows it on the line. It takes the clock first.
_CLOCK = "import time;ms=int(time.time()*1000)"
_IMPORTS = "import json,os,sys,subprocess as p"
_ASK = 'q=lambda*a:p.run(["git",*a],capture_output=True,text=True)'
_APPEND = (
    'c=os.path.abspath(q("rev-parse","--git-common-dir").stdout.strip());'
    f'd=os.path.join(c,"{FOLDER}");os.makedirs(d,exist_ok=True);'
    'h=q("rev-parse","HEAD").stdout.strip();'
    'l=json.dumps({"sha":h,"ms":ms,"session":os.environ.get("CLAUDE_CODE_SESSION_ID",""),"event":"%s"},'
    'separators=(",",":"))+"\\n";'
    f'f=os.open(os.path.join(d,"{COMMITS}"),os.O_WRONLY|os.O_APPEND|os.O_CREAT,0o644);'
    "os.write(f,l.encode());os.close(f)"
)
# A merge commit whose reflog entry is no fast-forward: a fast-forward and a pull fire post-merge too.
_MERGE_ONLY = (
    'q("rev-parse","-q","--verify","HEAD^2").returncode==0 and '
    '"Fast-forward" not in q("reflog","-1","--format=%gs","HEAD").stdout or sys.exit(0);'
)


def program(event: str) -> str:
    """The Python program of one hook: the whole of it, on one line. A change of it makes the check name every
    clone set up before the change, until the setup runs there again."""
    head = f"{_CLOCK};{_IMPORTS};{_ASK};"
    append = _APPEND % event
    return f"{head}{_MERGE_ONLY}{append}" if event == "merge" else f"{head}{append}"


def command(event: str) -> str:
    """The command of the hook, one line of POSIX shell."""
    return f"python3 -c '{program(event)}'"


EVENT_OF = {HOOK_COMMIT: ("post-commit", "commit"), HOOK_MERGE: ("post-merge", "merge")}


def run_set(output: Output, directory: Path) -> int:
    common = gitpart.common_directory(directory)
    if gitpart.is_old(directory):
        raise ConfigurationFailure(messages.j6_10_old_git(gitpart.version_text(directory)))
    for key, (git_event, name) in EVENT_OF.items():
        gitpart.set_config(directory, common, f"{key}.command", [command(name)])
        gitpart.set_config(directory, common, f"{key}.event", [git_event])
    output.out(messages.j17_set(str(gitpart.config_file(common))))
    return 0


def run_remove(output: Output, directory: Path) -> int:
    common = gitpart.common_directory(directory)
    for key in EVENT_OF:
        gitpart.remove_section(directory, common, key)
    output.out(messages.j18_removed(str(gitpart.config_file(common)), str(logs.folder_of(common))))
    seen: set[tuple[str, str | None]] = set()
    for held in gitpart.hook_values(directory):  # what git still reads, in git's order, once for each file
        if (held.key, held.file) in seen:
            continue
        seen.add((held.key, held.file))
        output.out(messages.j18_note(held.key, held.file))
    return 0


def is_own_command(text: str, name: str) -> bool:
    """Whether `text` is the command the setup writes for the event `name`: three words, `python3` or the
    full path of a program that can be run, then `-c`, then the setup's program. A text that holds a line
    break, or that `shlex.split` cannot split, such as one that lost its closing quote, is not."""
    if "\n" in text or "\r" in text:
        return False
    try:
        words = shlex.split(text)
    except ValueError:
        return False
    if len(words) != 3 or words[1] != "-c" or words[2] != program(name):
        return False
    return words[0] == "python3" or (os.path.isabs(words[0]) and shutil.which(words[0]) is not None)


def judge_hooks(directory: Path) -> tuple[list[str], list[tuple[str, str | None]]]:
    """What git's configuration holds of the two hooks: the keys that are missing, and the keys that are set
    otherwise than the setup sets them, each with the file of its last value, None for the environment."""
    return judged(gitpart.hook_values(directory))


def judged(values: Sequence[gitpart.HookValue]) -> tuple[list[str], list[tuple[str, str | None]]]:
    """The same, of the values git reads, in git's order. A hook is missing where its `command` or its `event`
    is set nowhere. Git acts on the last `command`, and on all `event` values, an empty one clearing those
    before it."""
    missing: list[str] = []
    wrong: list[tuple[str, str | None]] = []
    for key, (git_event, name) in EVENT_OF.items():
        commands = [held for held in values if held.key == key and held.name == "command"]
        events = [held for held in values if held.key == key and held.name == "event"]
        if not commands or not events:
            missing.append(key)
            continue
        if not is_own_command(commands[-1].value, name):
            wrong.append((f"{key}.command", commands[-1].file))
        counted: list[str] = []
        for held in events:
            counted = [] if held.value == "" else [*counted, held.value]
        if git_event not in counted:
            wrong.append((f"{key}.event", events[-1].file))
    return missing, wrong


def check_lines(missing: list[str], wrong: list[tuple[str, str | None]]) -> list[str]:
    """What `--check` prints of the hooks as `judged` found them."""
    first = [messages.j19_check(missing)] if missing or not wrong else []
    return [*first, *([messages.j19_wrong(wrong)] if wrong else [])]


def start_lines(missing: list[str], wrong: list[tuple[str, str | None]], root: str) -> list[str]:
    """What a session is told at its start of the same; nothing where both hooks stand."""
    first = [messages.j1_start_line(missing, root)] if missing else []
    return [*first, *([messages.j1_wrong_line(wrong, root)] if wrong else [])]


def run_check(output: Output, directory: Path) -> int:
    gitpart.common_directory(directory)
    for line in check_lines(*judge_hooks(directory)):
        output.out(line)
    return 0
