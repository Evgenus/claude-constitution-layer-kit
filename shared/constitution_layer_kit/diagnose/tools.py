"""The programs that the hooks of a session need, and what the fence opens for them.

A session under test has an empty home, so a tool that the person keeps under their own home must be named. Of
such a tool its programs and its libraries are opened, never the folder around them, which can hold a login.
The Python of a session is asked where it stands and where it looks for packages, since the hooks import
theirs from there. A folder of the project's real checkout is never opened."""

from __future__ import annotations

import json
import os
import re
import shutil
from collections.abc import Iterable, Iterator, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path

from .. import messages
from ..errors import ConfigurationFailure
from . import processes
from .files import lies_in
from .model import CouldNotRun

NAMES = ("node", "vale", "lychee", "git")  # beside Python, what hooks of installed plugins often start
PLAIN = ("/opt/homebrew/bin", "/usr/bin", "/bin", "/usr/sbin", "/sbin")
PARTS = ("bin", "lib", "libexec", "pyvenv.cfg")  # what is opened of a folder that a tool was installed in
ASK_SECONDS = 30
VERSION_SECONDS: float = 30
CLAUDE = "claude"
PACKAGE = "claude-code"  # the folder of an installation through a package manager
VERSION = re.compile(r"^\d+(?:\.\d+)+\S*", re.MULTILINE)  # as Claude Code prints it: `2.1.352 (Claude Code)`
ASK = (
    "import json, site, sys; print(json.dumps([sys.executable, sys.prefix, sys.base_prefix,"
    " site.getuserbase() if site.ENABLE_USER_SITE else '', *sys.path]))"
)


@dataclass(frozen=True, slots=True)
class Tools:
    path: str  # the PATH of a run
    reads: tuple[Path, ...]  # what the fence opens for them
    variables: Mapping[str, str]  # where Python finds the packages it finds in the person's sessions


@dataclass(frozen=True, slots=True)
class _Python:
    program: Path
    prefixes: tuple[str, ...]
    user: str  # the folder of the packages a person installed for themselves
    looks_in: tuple[str, ...]


def found(env: Mapping[str, str], scratch: Path, project: Sequence[Path]) -> Tools:
    """The tools as a session of the person finds them, by the PATH of `env`."""
    env = {**env, "PATH": _searched(env)}
    own = Path(os.path.realpath(env.get("HOME") or Path.home()))
    shut = [own, *project]
    python = _asked("python3", env, scratch)
    if any(lies_in(Path(prefix), project) for prefix in python.prefixes):
        raise ConfigurationFailure(messages.o10_python_of_the_project(str(python.program)))
    bins, reads = [python.program.parent], [*_parts(python.prefixes, own)]
    for name in NAMES:
        at = shutil.which(name, path=_searched(env, project))
        if at is not None:
            real = Path(os.path.realpath(at))
            bins.append(Path(at).parent if Path(at).parent == real.parent else real.parent)
            whole = real.parent.name == "bin"
            reads += _parts([str(real.parent.parent)], own) if whole else [real]
    plain = _asked(str(python.program), env, scratch)  # what a wrapper of `python3` adds to the import path
    added = [entry for entry in python.looks_in if entry not in plain.looks_in]
    packages = [Path(entry) for entry in python.looks_in if _fits(Path(entry), shut)]
    variables = {"PYTHONPATH": os.pathsep.join(added)} if added else {}
    if python.user:
        variables["PYTHONUSERBASE"] = python.user
    path = dict.fromkeys([*map(str, bins), *PLAIN])
    opened: list[Path] = []
    for folder in (*reads, *packages):
        if not any(folder.is_relative_to(other) for other in opened):
            opened.append(folder)
    return Tools(os.pathsep.join(path), tuple(opened), variables)


def _searched(env: Mapping[str, str], project: Sequence[Path] = ()) -> str:
    """The absolute entries of PATH, those in the project left out. Any other entry means the folder a program
    stands in, which for a session is the project itself."""
    entries = [entry for entry in env.get("PATH", "").split(os.pathsep) if os.path.isabs(entry)]
    return os.pathsep.join(entry for entry in entries if not lies_in(Path(entry), project)) or os.devnull


def _asked(program: str, env: Mapping[str, str], scratch: Path) -> _Python:
    try:
        done = processes.answer([program, "-c", ASK], scratch, ASK_SECONDS, env)
        executable, prefix, base, user, *looks_in = map(str, json.loads(done.stdout))
    except (CouldNotRun, ValueError) as exc:
        raise ConfigurationFailure(messages.o10_no_python(str(exc))) from exc
    entries = tuple(entry for entry in looks_in if os.path.isabs(entry))
    return _Python(Path(executable), tuple(dict.fromkeys((prefix, base))), user, entries)


def _parts(prefixes: Iterable[str], own: Path) -> Iterator[Path]:
    """What is opened of the folder a tool was installed in: the whole of it, where it is the tool's own
    folder outside the person's home; its programs and libraries alone, where it can hold other things."""
    for prefix in prefixes:
        folder = Path(os.path.realpath(prefix))
        if len(folder.parts) > 4 and not folder.is_relative_to(own):
            yield folder
        else:
            yield from (folder / part for part in PARTS if (folder / part).exists())


def _fits(folder: Path, shut: Sequence[Path]) -> bool:
    """Whether a folder of Python's import path is opened: never the person's home or a folder above it, and
    nothing of the project's checkout or around it."""
    return (
        folder.exists() and not lies_in(folder, shut[1:]) and not any(lies_in(top, (folder,)) for top in shut)
    )


def claude(env: Mapping[str, str], project: Sequence[Path]) -> tuple[Path, tuple[Path, ...]]:
    """Claude Code as the person starts it, and what the fence opens for it. One that stands in the project is
    the project's own program, and gets no credential."""
    at = shutil.which(CLAUDE, path=_searched(env, project))
    if at is None:
        raise ConfigurationFailure(messages.o10_no_claude())
    real = Path(os.path.realpath(at))
    package = [up for up in real.parents if up.name == PACKAGE]
    return real, (real, *package[:1])


def version(program: Path, scratch: Path, env: Mapping[str, str]) -> str:
    """The version that this Claude Code tells of itself. It is asked in the scratch folder, and a program
    that tells none is a `CouldNotRun` with the reason. The reason says `claude`, since a native install names
    the file itself by its version."""
    named = f"{CLAUDE} --version"
    done = processes.answer([str(program), "--version"], scratch, VERSION_SECONDS, env, named=named)
    if done.returncode != 0:
        said = os.fsdecode(done.stderr).strip().splitlines()
        raise CouldNotRun(messages.o26_ended(done.returncode, said[0] if said else ""))
    found = VERSION.search(os.fsdecode(done.stdout))
    if found is None:
        raise CouldNotRun(messages.o26_no_version())
    return found[0]
