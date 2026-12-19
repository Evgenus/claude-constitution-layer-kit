"""How a session under test signs in: by a file of one line that the person made and only they can read.

The launcher, a shell script, checks the file and gives its line to Claude Code as a variable. No Python of
the runner opens the file, and the value stands in no argument. The file is read once, so it cannot change
between the check and the use. Claude Code itself takes the variable out of what its commands and hooks
see."""

from __future__ import annotations

from collections.abc import Iterable, Mapping, Sequence
from pathlib import Path

from .. import messages
from ..errors import ConfigurationFailure
from ..model import Broken
from . import files, processes

TAKEN = (
    "CLAUDE_CODE_OAUTH_TOKEN",
    "ANTHROPIC_API_KEY",
)  # the names a credential file may hold, the one place
# What else Claude Code signs in with, or turns to another provider by: dropped before the file's line is set.
DROPPED = (
    *TAKEN,
    "ANTHROPIC_AUTH_TOKEN",
    *(f"CLAUDE_CODE_USE_{provider}" for provider in ("BEDROCK", "VERTEX", "FOUNDRY")),
)
NO_FILE, OPEN_TO_OTHERS, NO_CREDENTIAL = 91, 92, 93  # how the launcher ends where it refuses the file
# launcher <file> <command...>
LAUNCHER = f"""\
file=$1
shift
[ -f "$file" ] && [ ! -L "$file" ] || exit {NO_FILE}
mode=$(stat -c %a "$file" 2>/dev/null || stat -f %Lp "$file" 2>/dev/null) || exit {NO_FILE}
case $mode in 600 | 400) ;; *) exit {OPEN_TO_OTHERS} ;; esac
held=$(cat "$file" 2>/dev/null) || exit {NO_FILE}
case $held in *=*) ;; *) exit {NO_CREDENTIAL} ;; esac
case ${{held%%=*}} in {" | ".join(TAKEN)}) ;; *) exit {NO_CREDENTIAL} ;; esac
case ${{held#*=}} in '' | *[!A-Za-z0-9_-]*) exit {NO_CREDENTIAL} ;; esac
unset {" ".join(DROPPED)}
export "$held"
unset held
exec "$@"
"""


def launcher(credential: Path) -> list[str]:
    """The words that stand before a command that gets the credential."""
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
    command: Sequence[str] = [*launcher(credential), "/usr/bin/true"]
    broken = refusal(processes.answer(command, folder, processes.SCRIPT_SECONDS, env).returncode, credential)
    if broken is not None:
        raise ConfigurationFailure(broken)


def out_of_reach(credential: Path, seen: Iterable[Path]) -> None:
    """Ends the run where the file stands in a folder that the session, or its copy of the project, can
    read."""
    for folder in seen:
        if files.lies_in(credential, (folder,)):
            raise ConfigurationFailure(messages.o10_credential_in_reach(str(credential), str(folder)))
