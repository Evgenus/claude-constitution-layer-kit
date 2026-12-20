"""How a session under test signs in: by a file of one line that the person made and only they can read.

The launcher, a shell script, checks the file and gives its value to Claude Code through a pipe, which Claude
Code reads once, before it reads a setting. So the value stands in no environment and in no argument, and a
program that Claude Code starts finds an empty pipe at most. No Python of the runner opens the file. It is
read once, so it cannot change between the check and the use.

A second pipe takes the words that mask the value in a text. This process holds it unread while the session
runs, and hands it to the program that masks what the session printed, before any of that is read."""

from __future__ import annotations

from collections.abc import Iterable, Mapping, Sequence
from pathlib import Path
from typing import IO

from .. import messages
from ..errors import ConfigurationFailure
from ..model import Broken
from . import files, processes
from .model import CouldNotRun

# The names a credential file may hold, the one place, each with the variable that tells Claude Code the
# number of the pipe. No public page of the platform names those two variables.
TAKEN = {
    "CLAUDE_CODE_OAUTH_TOKEN": "CLAUDE_CODE_OAUTH_TOKEN_FILE_DESCRIPTOR",
    "ANTHROPIC_API_KEY": "CLAUDE_CODE_API_KEY_FILE_DESCRIPTOR",
}
# What else Claude Code signs in with, or turns to another provider by: dropped before the file's line is set.
DROPPED = (
    *TAKEN,
    *TAKEN.values(),
    "ANTHROPIC_AUTH_TOKEN",
    *(f"CLAUDE_CODE_USE_{provider}" for provider in ("BEDROCK", "VERTEX", "FOUNDRY")),
)
NO_FILE, OPEN_TO_OTHERS, NO_CREDENTIAL = 91, 92, 93  # how the launcher ends where it refuses the file
MASK = "(the credential)"  # what a kept text holds in the place of the value
LONGEST = 500  # characters of a value, so that each pipe takes its text whole before anyone reads it
# launcher <file> [<command...>], its standard input the pipe of the words that mask the value. Without a
# command the file is looked at alone. The pipe to Claude Code has the number 3. The shell itself says nothing
# on the errors, where it would tell of a session that a signal ended.
LAUNCHER = f"""\
file=$1
shift
[ -f "$file" ] && [ ! -L "$file" ] || exit {NO_FILE}
mode=$(stat -c %a "$file" 2>/dev/null || stat -f %Lp "$file" 2>/dev/null) || exit {NO_FILE}
case $mode in 600 | 400) ;; *) exit {OPEN_TO_OTHERS} ;; esac
held=$(cat "$file" 2>/dev/null) || exit {NO_FILE}
case $held in *=*) ;; *) exit {NO_CREDENTIAL} ;; esac
case ${{held%%=*}} in
{"".join(f"{name}) by={by} ;;{chr(10)}" for name, by in TAKEN.items())}*) exit {NO_CREDENTIAL} ;;
esac
value=${{held#*=}}
case $value in '' | *[!A-Za-z0-9_-]*) exit {NO_CREDENTIAL} ;; esac
[ ${{#value}} -le {LONGEST} ] || exit {NO_CREDENTIAL}
[ $# -gt 0 ] || exit 0
unset {" ".join(DROPPED)}
export "$by=3"
printf 's/%s/%s/g\\n' "$value" '{MASK}' >&0 || exit 1
exec 4>&2 2>/dev/null
printf %s "$value" | {{ exec 3<&0 </dev/null 2>&4 4>&-; exec "$@"; }}
"""
# masker <file...>, its standard input the pipe of the words; none of them, and nothing was started
MASKER = """\
words=$(cat)
[ -n "$words" ] || exit 0
for file; do
    printf '%s\\n' "$words" | LC_ALL=C sed -f /dev/stdin "$file" >"$file.masked" || exit 1
    mv -f "$file.masked" "$file" || exit 1
done
"""


def launcher(credential: Path) -> list[str]:
    """The words that stand before a command that gets the credential. Its standard input is a pipe that takes
    what `masked` reads."""
    return ["/bin/sh", "-c", LAUNCHER, "launcher", str(credential)]


def refusal(code: int, credential: Path) -> Broken | None:
    """What the launcher's exit code says of the file; None where it is no refusal."""
    path = str(credential)
    said = {
        NO_FILE: messages.o10_no_credential_file,
        OPEN_TO_OTHERS: messages.o10_credential_open,
        NO_CREDENTIAL: messages.o10_no_credential,
    }
    return said[code](path) if code in said else None


def checked(credential: Path, folder: Path, env: Mapping[str, str]) -> None:
    """Ends the run before anything is made where the launcher would refuse the file."""
    done = processes.answer(launcher(credential), folder, processes.SCRIPT_SECONDS, env)
    broken = refusal(done.returncode, credential)
    if broken is not None:
        raise ConfigurationFailure(broken)


def masked(words: IO[bytes], kept: Sequence[Path]) -> None:
    """Takes the credential out of what a session printed, before anyone reads it. Where that cannot be done,
    nothing of it is kept."""
    command = ["/bin/sh", "-c", MASKER, "masker", *map(str, kept)]
    env = {"PATH": "/usr/bin:/bin"}
    try:
        done = processes.answer(command, kept[0].parent, processes.SCRIPT_SECONDS, env, words).returncode == 0
    except CouldNotRun:
        done = False
    if not done:
        for file in kept:
            file.unlink(missing_ok=True)
        raise ConfigurationFailure(messages.o10_not_masked())


def out_of_reach(credential: Path, seen: Iterable[Path]) -> None:
    """Ends the run where the file stands in a folder that the session, or its copy of the project, can
    read."""
    for folder in seen:
        if files.lies_in(credential, (folder,)):
            raise ConfigurationFailure(messages.o10_credential_in_reach(str(credential), str(folder)))
