"""The project a check looks at. Its checkout is read and never written in; a git command that can write is
refused before it starts. What has to run, runs in a copy made the first time a check asks for it."""

from __future__ import annotations

import os
import tempfile
from collections.abc import Iterator, Mapping, Sequence
from contextlib import contextmanager
from dataclasses import dataclass, field
from functools import cached_property
from pathlib import Path

from .. import identity, messages
from ..dials import load_dials
from ..errors import ConfigurationFailure
from ..identity import Identity
from ..model import Dials
from ..territory import Matcher
from . import copying, files, kept, processes
from .model import CouldNotRun, Ran

# The git commands run in the real checkout. Two of them can write too, so their reading form is asked for.
READS = frozenset(
    "cat-file check-attr config log ls-files remote rev-list rev-parse status symbolic-ref".split()
)
READING_FORM = {"config": "--list", "symbolic-ref": "--quiet"}


@dataclass
class Project:
    root: Path  # the real checkout: read only
    scratch: Path  # the folder a run works in
    env: Mapping[str, str]  # what each process of the run gets
    gate: Identity
    matcher: Matcher  # the shared reader of gitignore patterns
    tops: tuple[Path, ...]  # the checkout, and the main checkout where this one is a worktree of it
    shut: tuple[Path, ...]  # every folder that counts as the project, where nothing is written
    homes: list[Path] = field(default_factory=list)  # the folders of the copies made
    limits: list[str] = field(default_factory=list)  # what this run could not see here, told at its end
    keep: kept.Keep | None = None  # where its data file goes, and None where nobody asked for one

    @property
    def scripts(self) -> Path:
        """The scripts folder of the module's plugin."""
        return self.gate.plugin_root / "scripts"

    def limit(self, text: str) -> None:
        if text not in self.limits:
            self.limits.append(text)

    def git(self, *args: str, stdin: str = "") -> str:
        """A read-only git command in the real checkout; its refusal is a check that could not run."""
        if args[0] not in READS or READING_FORM.get(args[0], args[0]) not in args:
            raise ValueError(f"git {' '.join(args)} is not on the list of commands that only read")
        return processes.git(self.root, self.env, *args, stdin=stdin)

    def ask(self, *args: str) -> str:
        """The same, where a refusal is an answer too: nothing."""
        try:
            return self.git(*args).strip()
        except CouldNotRun:
            return ""

    def in_copy(self, *args: str) -> str:
        return processes.git(self.copy, self.env, *args)

    def script(self, name: str, *args: str, stdin: str = "") -> Ran:
        """A script of the module, run in the copy as a session's hook would run it. Its lines name the real
        folder, as they would there."""
        command = ["sh", str(self.scripts / name), *args]
        env = processes.as_a_session(self.env)
        if self.env.get("PYTHONPATH"):
            self.limit(messages.o9_python_path())
        done = processes.answer(command, self.copy, processes.SCRIPT_SECONDS, env, stdin)
        text = os.fsdecode(done.stdout + done.stderr).replace(str(self.copy), str(self.root))
        if done.returncode not in (0, 1, 2):
            raise CouldNotRun(messages.o8_script_ended(name, done.returncode, text.strip()))
        return Ran(done.returncode, tuple(line for line in text.split("\n") if line.strip()))

    def match(self, patterns: Sequence[str], paths: Sequence[str]) -> set[str]:
        """The paths that gitignore patterns reach."""
        self.limit(messages.o9_no_time_limit())
        return set(self.matcher.match(patterns, paths))

    def text(self, path: str) -> str | None:
        return plain_text(self.root / path)

    @cached_property
    def dials(self) -> Dials | None:
        return load_dials(self.root)

    @cached_property
    def tracked(self) -> list[str]:
        return sorted({p for p in self.git("ls-files", "-z").split("\0") if p})

    @cached_property
    def copy(self) -> Path:
        return copying.make_copy(self)


def plain_text(path: Path) -> str | None:
    """A file's text; None where there is no file. A pipe or a device never ends, so it is not opened."""
    try:
        if path.exists() and not path.is_file():
            raise CouldNotRun(messages.o8_no_plain_file(str(path)))
        return path.read_text(encoding="utf-8", errors="replace")
    except (FileNotFoundError, NotADirectoryError):
        return None
    except OSError as exc:
        raise CouldNotRun(messages.o8_unreadable(str(path), exc.strerror or type(exc).__name__)) from exc


@contextmanager
def opened(folder: Path, scratch: Path | None = None, wanted: kept.Wanted | None = None) -> Iterator[Project]:
    """The project of one run, for the gate the scope in progress declares. With no scratch folder it makes
    one of its own in the system's temporary folder. The copies go at the end, and that folder too.
    What `wanted` asks for, the folder of the data files, stays."""
    folder = Path(os.path.realpath(folder))
    env = processes.environment()
    try:
        os.stat(os.path.join(folder, ""))  # the system's own reason, where there is no such folder
        top, store = _places(folder, env)
        tops = _checkouts(top, store)
        shut = (*tops, store, *_superprojects(top, env))
        env |= processes.filters_off(top, env)
    except CouldNotRun as exc:
        held = any(os.path.exists(up / ".git") for up in (folder, *folder.parents))
        reason = str(exc) if held else messages.o8_no_checkout()
        raise ConfigurationFailure(messages.o10_project(str(folder), reason)) from exc
    except OSError as exc:
        reason = exc.strerror or type(exc).__name__
        raise ConfigurationFailure(messages.o10_project(str(folder), reason)) from exc
    with processes.ended_by_signals() as ignore_signals:
        place = _made(scratch, shut)
        env["TMPDIR"] = str(place)
        homes: list[Path] = []
        keep: kept.Keep | None = None
        try:
            if wanted is not None:
                keep = kept.begun(wanted, top, shut, env)
            with processes.in_this_process(env, place), Matcher() as matcher:
                yield Project(top, place, env, identity.current(), matcher, tops, shut, homes, keep=keep)
        finally:
            ignore_signals()
            for home in homes if scratch is not None else [place]:  # each one a folder this run made
                files.gone(home)
            if keep is not None:
                keep.closed()


def _places(folder: Path, env: Mapping[str, str]) -> tuple[Path, Path]:
    """The top of the checkout, and git's own folder: a worktree's lies in the main checkout."""
    top = processes.git(folder, env, "rev-parse", "--show-toplevel").rstrip("\n")
    store = processes.git(folder, env, "rev-parse", "--path-format=absolute", "--git-common-dir").rstrip("\n")
    return Path(os.path.realpath(top)), Path(os.path.realpath(store))


def _checkouts(top: Path, store: Path) -> tuple[Path, ...]:
    """The checkout, and the main checkout where this one is a worktree of it."""
    return (top, store.parent) if store.name == ".git" else (top,)


def tops(folder: Path) -> tuple[Path, ...]:
    """The folders of the project that `folder` lies in, as `Project.tops` holds them, for a caller that opens
    no project. Git is only asked; its refusal is `CouldNotRun`."""
    return _checkouts(*_places(folder, processes.environment()))


def _superprojects(top: Path, env: Mapping[str, str]) -> Iterator[Path]:
    """The checkouts that hold this one as a submodule, at any depth, each with git's own folder. The
    question may renew the time of the shared index of a repository around this one; its content stays."""
    ask = ("rev-parse", "--show-superproject-working-tree")
    while held := processes.git(top, env, *ask).rstrip("\n"):
        top, store = _places(Path(held), env)
        yield from (*_checkouts(top, store), store)


def _made(asked: Path | None, project: Sequence[Path]) -> Path:
    """The scratch folder, refused inside the project before anything is made there."""
    refused = messages.o10_scratch_inside
    if asked is not None:
        files.outside(asked, project, refused)
    else:
        files.temporary(project, refused)
    try:
        if asked is None:
            return Path(os.path.realpath(tempfile.mkdtemp(prefix="diagnose-")))
        asked.mkdir(parents=True, exist_ok=True)
    except OSError as exc:
        where = str(asked or tempfile.gettempdir())
        raise ConfigurationFailure(
            messages.o10_no_scratch(where, exc.strerror or type(exc).__name__)
        ) from exc
    return Path(os.path.realpath(asked))
