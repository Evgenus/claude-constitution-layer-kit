"""What the tools ``counts`` and ``gates`` share: the enabled plugins, and a captured run of one script.

The plugins are those Claude Code lists as enabled for the project at the repository's top folder, by the
shared effect entry's own reader, each once and sorted by id. A run is ``sh <script> <argument> ...``, its
standard output and standard error captured together as one stream, decoded as UTF-8 with any byte that is
no UTF-8 replaced, and cut into lines. A run that outlives its clock is stopped and says so by an exit code
of None, with the lines it printed before. Nothing here prints: each tool decides what of a run it shows.
"""

from __future__ import annotations

import os
import subprocess
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path

from .. import effect
from ..repository import repo_root, working_folder


@dataclass(frozen=True, slots=True)
class Plugin:
    id: str  # as the plugin list names it, its marketplace after the "@"
    root: Path  # the folder the plugin is installed in


@dataclass(frozen=True, slots=True)
class Captured:
    code: int | None  # the exit code; None where the run outlived its clock and was stopped
    lines: tuple[str, ...]  # what it printed on either stream, one entry per line


def top_folder() -> Path:
    """The repository's top folder of the current folder, or the current folder where it is in none.
    A folder the system will not let be read is a configuration failure, raised."""
    here = working_folder().resolve()
    return repo_root(here) or here


def enabled(top: Path) -> list[Plugin]:
    """The plugins enabled for the project at `top`. A list that cannot be read is a configuration
    failure, raised, with the shared text that says why."""
    return [Plugin(name, root) for name, root in effect.enabled_plugins(top)]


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
