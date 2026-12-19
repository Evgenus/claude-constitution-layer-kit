"""What the tools ``counts`` and ``gates`` share: their flags, the plugins they take, and a captured run.

A flag is written ``--flag value`` or ``--flag=value``; ``--help`` or ``-h`` asks for the usage. The
plugins taken are those Claude Code lists as enabled for the project at the repository's top folder, by
the shared effect entry's own reader, each once and sorted by id, that ship the effect report's entry: a
plugin that ships none is not taken, since nothing shows that its scripts only read. With ``--plugins
<prefix>`` only a plugin whose name, its id before the "@", starts with the prefix is taken; this code names
no prefix of its own. A plugin of another prefix is dropped before anything is asked of it, so that no text
names it. A run is ``sh <script> <argument> ...``, its standard output and standard error captured together
as one stream, decoded as UTF-8 with any byte that is no UTF-8 replaced, and cut into lines. A run that
outlives its clock is stopped and says so by an exit code of None, with the lines it printed before.
Nothing here prints: each tool decides what it shows.
"""

from __future__ import annotations

import os
import re
import stat
import subprocess
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path

from .. import effect
from ..errors import ConfigurationFailure
from ..repository import repo_root, stat_or_none, working_folder

HELP = ("--help", "-h")
PREFIX = re.compile(r"[A-Za-z0-9._-]+")  # what a value of --plugins may hold


@dataclass(frozen=True, slots=True)
class Plugin:
    id: str  # as the plugin list names it, its marketplace after the "@"
    root: Path  # the folder the plugin is installed in


@dataclass(frozen=True, slots=True)
class Taken:
    plugins: tuple[Plugin, ...]  # the plugins taken, sorted by id
    unreached: tuple[tuple[Plugin, str], ...]  # of the prefix, whose entry the system withholds, and why
    enabled: int  # the plugins enabled for the project, of any prefix


@dataclass(frozen=True, slots=True)
class Captured:
    code: int | None  # the exit code; None where the run outlived its clock and was stopped
    lines: tuple[str, ...]  # what it printed on either stream, one entry per line


class Refused(Exception):
    """An argument a tool cannot use: its could-not-run text."""

    def __init__(self, text: str) -> None:
        super().__init__(text)
        self.text = text


def parse_flags(
    argv: Sequence[str], names: Sequence[str], refused: Callable[[str], str]
) -> dict[str, str] | None:
    """The values of the flags `names`, or None where help is asked. An argument that is no such flag, a
    flag without its value or a flag given twice is `Refused` with the text `refused` makes of it."""
    values: dict[str, str] = {}
    rest = list(argv)
    while rest:
        argument = rest.pop(0)
        if argument in HELP:
            return None
        flag, equals, value = argument.partition("=")
        if flag not in names or flag in values:
            raise Refused(refused(argument))
        if not equals:
            if not rest or rest[0].startswith("-"):
                raise Refused(refused(argument))
            value = rest.pop(0)
        values[flag] = value
    return values


def is_prefix(text: str) -> bool:
    """Whether a value of --plugins is a name prefix: ASCII letters, digits, ".", "_" and "-" alone."""
    return PREFIX.fullmatch(text) is not None


def top_folder() -> Path:
    """The repository's top folder of the current folder, or the current folder where it is in none.
    A folder the system will not let be read is a configuration failure, raised."""
    here = working_folder().resolve()
    return repo_root(here) or here


def enabled(top: Path) -> list[Plugin]:
    """The plugins enabled for the project at `top`. A list that cannot be read is a configuration
    failure, raised, with the shared text that says why."""
    return [Plugin(name, root) for name, root in effect.enabled_plugins(top)]


def take(listed: Sequence[Plugin], prefix: str) -> Taken:
    """The plugins of `listed` whose name starts with `prefix` (any, where it is empty) and that ship the
    effect report's entry as a regular file. An entry the system will not let be reached is said, never
    passed over."""
    plugins: list[Plugin] = []
    unreached: list[tuple[Plugin, str]] = []
    for plugin in listed:
        if not plugin.id.partition("@")[0].startswith(prefix):
            continue
        try:
            found = stat_or_none(plugin.root.joinpath(*effect.ENTRY))
        except OSError as exc:
            unreached.append((plugin, exc.strerror or type(exc).__name__))
            continue
        if found is not None and stat.S_ISREG(found.st_mode):
            plugins.append(plugin)
    return Taken(tuple(plugins), tuple(unreached), len(listed))


def read_plugins(prefix: str, list_fix: str, failed: Callable[[str, str], str]) -> tuple[Path, Taken]:
    """The top folder and the plugins taken there. Where the folder or the list cannot be read, `Refused`
    with the text `failed` makes of the shared text's detail and a fix: `list_fix` for the list, the shared
    text's own for the folder."""
    try:
        top = top_folder()
    except ConfigurationFailure as failure:
        raise Refused(failed(failure.broken.headline, failure.broken.fix)) from failure
    try:
        listed = enabled(top)
    except ConfigurationFailure as failure:
        raise Refused(failed(failure.broken.headline, list_fix)) from failure
    return top, take(listed, prefix)


def run_captured(
    argv: Sequence[str], seconds: float, cwd: Path | None = None, env: Mapping[str, str] | None = None
) -> Captured:
    """One run of `argv`, both streams captured, stopped after `seconds`."""
    try:
        done = subprocess.run(
            list(argv),
            cwd=cwd,
            env=None if env is None else dict(env),
            stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            timeout=seconds,
            check=False,
        )
    except subprocess.TimeoutExpired as exc:
        return Captured(None, _lines(exc.output))
    return Captured(done.returncode, _lines(done.stdout))


def _lines(output: bytes | str | None) -> tuple[str, ...]:
    if output is None:
        return ()
    text = output if isinstance(output, str) else output.decode("utf-8", errors="replace")
    return tuple(text.splitlines())


def first_word(line: str) -> str:
    """The first word of a line, without the colon a verdict word carries: "RED: x" and "RED x" both
    give "RED". An empty line gives ""."""
    words = line.split(maxsplit=1)
    return words[0].removesuffix(":") if words else ""


def scan_environment(data: Path, top: Path) -> dict[str, str]:
    """The environment of a started scan: the caller's own, the platform's data directory set to `data`,
    a scratch folder, so that the scan's own log is written there, and the project's folder set to `top`."""
    return {**os.environ, "CLAUDE_PLUGIN_DATA": str(data), "CLAUDE_PROJECT_DIR": str(top)}
