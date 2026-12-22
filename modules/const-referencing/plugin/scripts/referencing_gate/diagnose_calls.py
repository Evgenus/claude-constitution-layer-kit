"""Which of the module's scripts a session's shell calls started, with what words, and which copy of the
module each one was: the copy the session loads, one with the same files, one that a text of the project
names, or another. RF-3 reads the mover's calls so, and RF-6 the scan's.

A call is read as a shell reads it, as far as the code can: its parts between `&&`, `||`, `;`, `|` and line
ends, a shell started with `-c` in its turn, the quotes of a word, and `~`, `$HOME`, `$TMPDIR` and `$PWD` as
the session has them. Any other variable, a command or a pattern leaves a path unknown, and a `cd` before
leaves unknown the folder of a path that is not absolute."""

from __future__ import annotations

import os
import re
from collections.abc import Iterator, Sequence
from dataclasses import dataclass
from pathlib import PurePosixPath

from constitution_layer_kit import identity
from constitution_layer_kit.diagnose.place import Place
from constitution_layer_kit.diagnose.session import Run
from constitution_layer_kit.diagnose.stream import What

from .diagnose_judging import module_of

WORD = re.compile(r"""(?:"[^"\n]*"|'[^'\n]*'|[^\s'"`;&|()<>])+""")
# Where a command's output goes, or its input comes from: its target ends where the command does.
REDIRECT = re.compile(r"\d?>>?&?\s*(?:\"[^\"]*\"|'[^']*'|[^\s;&|()<>]+)|<\s*[^\s;&|()<>]+")
MOVES = re.compile(r"(?<![\w./-])(?:cd|pushd|popd)(?![\w./-])")
# What may stand before the script in its command: settings, a word that starts another program, a shell.
LEADS = re.compile(
    r"\w+=\S*|env|exec|time|nohup|nice|command|then|do|else|if|!|\{"
    r"|(?:\S*[/])?(?:sh|bash|zsh|dash|ksh|python[\d.]*)"
    r"|-\S+"
)
SHELLS = re.compile(r"(?:\S*[/])?(?:sh|bash|zsh|dash|ksh)")
SHELL_C = re.compile(r"-[a-z]*c[a-z]*")  # the shell's `-c`, alone or with other flags, such as `-ec`
PARTS = re.compile(r"&&|\|\||[;|\n]")
# What may stand beside a script in its call, its output read as the script printed it.
BESIDE = re.compile(r"(?:tail|head)(?:\s+-n?\s*\d+|\s+-\d+)?|cd\s+\S+|true")


@dataclass(frozen=True, slots=True)
class Started:
    """One start of a script of the module in a shell call. A path or a folder that the code cannot tell is
    None; `words` are those after the script, unquoted, as the call wrote them."""

    path: str | None
    words: tuple[str, ...]
    folder: str | None  # where the call stood when it started the script
    call: str
    output: str
    failed: bool
    alone: bool  # the call runs the script and nothing that can change or print its lines
    at: int  # the place of the call among the steps


def unquoted(word: str) -> str:
    return re.sub(r""""([^"]*)"|'([^']*)'""", lambda found: found[1] or found[2] or "", word)


def started(run: Run, names: Sequence[str]) -> list[Started]:
    """The starts of the scripts of these names, in their order. A call that a rule stopped ran nothing."""
    found, moved, repo = [], False, str(run.place.repo)
    stopped = {denial.input for denial in run.denials}
    env = {name: run.place.env[name] for name in ("HOME", "TMPDIR") if name in run.place.env}
    for at, step in enumerate(run.steps(sub=True)):  # the place of a step among all of them
        if step.kind is not What.CALL or step.tool != "Bash" or step.input in stopped:
            continue
        moved = moved or bool(MOVES.search(step.input))  # a `cd` in the call itself counts too
        here = None if moved else repo
        for path, words in _in(step.input, names, here, env):
            found.append(
                Started(path, words, here, step.input, step.output, step.failed, alone(step.input, names), at)
            )
    return found


def _in(
    call: str, names: Sequence[str], here: str | None, env: dict[str, str]
) -> Iterator[tuple[str | None, tuple[str, ...]]]:
    for segment in PARTS.split(call):
        words = [unquoted(word) for word in WORD.findall(REDIRECT.sub(" ", segment))]
        for place_of, word in enumerate(words):
            follows = place_of + 1 < len(words)
            if SHELL_C.fullmatch(word) and place_of and SHELLS.fullmatch(words[place_of - 1]) and follows:
                yield from _in(words[place_of + 1], names, here, env)
                break
            leads = all(LEADS.fullmatch(each) for each in words[:place_of])
            if PurePosixPath(word).name not in names or not leads:
                continue
            yield resolve(word, here, env), tuple(words[place_of + 1 :])
            break


def alone(call: str, names: Sequence[str]) -> bool:
    """Whether the call runs the script and nothing that can change or print its lines: a `tail`, a `head`
    or a `cd` beside it, and a redirection of its output."""
    for segment in PARTS.split(REDIRECT.sub(" ", call)):
        words = [unquoted(word) for word in WORD.findall(segment)]
        if len(words) > 2 and SHELLS.fullmatch(words[0]) and SHELL_C.fullmatch(words[1]):
            if not alone(words[2], names):  # a shell started with -c: what it runs is read in its turn
                return False
            continue
        if not words or any(PurePosixPath(word).name in names for word in words):
            continue
        if not BESIDE.fullmatch(" ".join(words)):
            return False
    return True


def resolve(word: str, folder: str | None, env: dict[str, str] | None = None) -> str | None:
    """A path of a call as the shell takes it: `~`, `$HOME`, `$TMPDIR` and `$PWD` as the session has them.
    Any other variable, a command or a pattern leaves it unknown."""
    known = {**(env or {}), **({"PWD": folder} if folder else {})}
    word = re.sub(r"^~(?=/|$)", "$HOME", word)
    word = re.sub(r"\$\{(\w+)\}|\$(\w+)", lambda held: known.get(held[1] or held[2], held[0]), word)
    if any(sign in word for sign in "$~`*?"):
        return None
    if word.startswith("/"):
        return os.path.normpath(word)
    return os.path.normpath(os.path.join(folder, word)) if folder else None


def real(place: Place, folder: str) -> str | None:
    """A folder as it stands, its links followed behind the fence; None where it is not there."""
    asked = place.behind("sh", "-c", 'cd -- "$1" 2>/dev/null && pwd -P', "sh", folder)
    shown = os.fsdecode(asked.stdout).strip()
    return shown if asked.returncode == 0 and shown else None


def copy_of(place: Place, path: str | None, named: Sequence[str]) -> str:
    """Which copy of the module's scripts a started script is: `INSTALLED`, the one the session loads or the
    project's own that its settings load; `SAME-COPY`, another with the same files; `PROJECT-COPY`, one a text
    of the project names, by its path from the top in `named`; `OTHER-COPY`; or `UNKNOWN-COPY`."""
    if path is None:
        return "UNKNOWN-COPY"
    theirs, scripts = os.path.dirname(path), str(module_of(place) / "scripts")
    found = real(place, theirs)
    if theirs == scripts or (found is not None and found == real(place, scripts)):
        return "INSTALLED"
    done = place.behind("diff", "-r", "-q", "-x", "__pycache__", scripts, theirs)
    if done.returncode not in (0, 1):  # the copy is not there, or the fence shuts it
        return "UNKNOWN-COPY"
    own = place.from_the_project.get(identity.current().namespace)
    if done.returncode == 0:
        return "INSTALLED" if own is not None and theirs == str(own / "scripts") else "SAME-COPY"
    held = {os.path.normpath(os.path.join(place.repo, name)) for name in named}
    return "PROJECT-COPY" if path in held else "OTHER-COPY"
