"""The small project that each case of a diagnosis's tests plays on, and what the cases ask of a check.

A module's tests hand themselves over as one `Diagnosed` and make a class of their own from `Small`, with the
files of its first state in `first`. A case is a function that takes one such project. `play` gives each case
a project of its own, with its own git configuration and Claude Code folder, so that no case reads the
person's. The `python3` that the module's scripts meet there imports the shared package beside this file, as a
session's does where the package is installed."""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import traceback
from collections.abc import Callable, Iterator, Mapping, Sequence
from contextlib import contextmanager
from dataclasses import dataclass, field, replace
from functools import cached_property, partial
from pathlib import Path
from typing import ClassVar

import pytest
import yaml

from .. import identity
from ..diagnose import claude, project, report
from ..diagnose.model import Check, Kind, Looked, Seen
from ..diagnose.project import Project
from ..diagnose.scenario import Scenarios
from ..identity import Identity
from ..model import PREFIX_KEY, Mode
from .harness import SHARED, Harness, Result, fake_program
from .player import MadeUpRuns

UNSET = (
    *("XDG_CONFIG_HOME", "PYTHONDONTWRITEBYTECODE", "PYTHONPATH"),
    *("CLAUDE_PLUGIN_DATA", "CLAUDE_PLUGIN_ROOT", "CLAUDE_CODE_SESSION_ID", "ANTHROPIC_MODEL"),
)


@dataclass(frozen=True)
class Diagnosed:
    """The module whose diagnosis is tested, as its tests hand it over. What a test does not use may stay
    out."""

    gate: Identity  # of its entry `diagnose.sh`, with the folder of the plugin
    checks: Sequence[Check] = ()
    handed: Scenarios = field(default_factory=Scenarios)
    runs: MadeUpRuns = field(default_factory=dict)  # `RUNS` of its `made_up_runs.py`
    project: Mapping[str, str] = field(default_factory=dict)  # `PROJECT` of the same file

    @property
    def plugin(self) -> Path:
        return self.gate.plugin_root

    @cached_property
    def harness(self) -> Harness:
        return Harness(self.plugin / "scripts", "diagnose.sh", "diagnose.py", self.gate.namespace)


def python_with(home: Path, command: str) -> None:
    """The `python3` that a session of the case meets."""
    (home / "bin").mkdir(exist_ok=True)
    fake_program(home / "bin" / "python3", f'{command} "$@"\n')


class Small:
    """A small project in a folder of the case, `home`. A module's class names its `diagnosed`, and says in
    `first` what the project holds at first."""

    diagnosed: ClassVar[Diagnosed]

    def __init__(self, home: Path, patch: pytest.MonkeyPatch) -> None:
        self.home, self.patch, self.root = home, patch, home / "project"
        self.scratch = home / "scratch"
        for name in [name for name in os.environ if name.startswith("GIT_")]:
            patch.delenv(name)
        for name in UNSET:
            patch.delenv(name, raising=False)
        (home / "gitconfig").write_text("[user]\n\tname = t\n\temail = t@example.invalid\n")
        patch.setenv("GIT_CONFIG_GLOBAL", str(home / "gitconfig"))
        patch.setenv("GIT_CONFIG_NOSYSTEM", "1")
        patch.setenv("HOME", str(home))
        patch.setenv("LC_ALL", "C")  # git's own lines, in English
        patch.setenv("CLAUDE_CONFIG_DIR", str(home / "claude"))
        patch.setattr(claude, "MANAGED", (home / "no-such-folder",))  # not the settings of this machine
        python_with(home, f"PYTHONPATH='{SHARED}' exec '{sys.executable}'")
        patch.setenv("PATH", os.pathsep.join([str(home / "bin"), os.environ["PATH"]]))
        self.root.mkdir()
        self.git("init", "-q", "-b", "main")
        self.first()

    def first(self) -> None:
        """The first state: one commit on `main`. A module's class writes its own."""
        self.write("README.md", "# A small project\n")
        self.dials()
        self.commit("the first commit")

    def fill(self, commits: int = 1) -> None:
        """The project in which every scenario can arise, in the place of the first state: the files of
        `diagnosed.project` alone, in one commit. With more than one commit, the later ones change the README
        alone. A module's class writes its own where that does not serve."""
        for entry in self.root.iterdir():
            if entry.name != ".git":
                shutil.rmtree(entry) if entry.is_dir() and not entry.is_symlink() else entry.unlink()
        for path, text in self.diagnosed.project.items():
            self.write(path, text)
        self.git("add", "-A")
        self.git("commit", "-q", "--amend", "--no-edit")
        for number in range(1, commits):
            self.write("README.md", f"{self.diagnosed.project.get('README.md', '')}\nTake {number}.\n")
            self.commit(f"commit {number + 1}")

    def git(self, *args: str, at: Path | None = None, env: Mapping[str, str] | None = None) -> str:
        """`env` stands over the environment of the case."""
        given = {**os.environ, **(env or {})}
        done = subprocess.run(
            ["git", *args], cwd=at or self.root, capture_output=True, text=True, check=False, env=given
        )
        assert done.returncode == 0, f"git {' '.join(args)}: {done.stderr}"
        return done.stdout.strip()

    def write(self, path: str, text: str) -> Path:
        target = self.root / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text, encoding="utf-8")
        return target

    def write_json(self, path: str, value: object) -> None:
        self.write(path, json.dumps(value))

    def dials(self, **own: object) -> None:
        """The dials file, in block style, with these keys in the module's own namespace."""
        gate = self.diagnosed.gate
        held = {PREFIX_KEY: gate.namespace.partition("-")[0] + "-", gate.namespace: own}
        self.write(gate.dials_file, yaml.safe_dump(held, sort_keys=False))

    def commit(self, *paragraphs: str) -> str:
        """The short name of the commit made."""
        self.git("add", "-A")
        self.git("commit", "-q", "--allow-empty", *(w for text in paragraphs for w in ("-m", text)))
        return self.git("rev-parse", "--short", "HEAD")

    def remote(self, name: str = "origin") -> None:
        bare = self.home / f"{name}.git"
        self.git("init", "-q", "--bare", "-b", "main", str(bare), at=self.home)
        self.git("remote", "add", name, str(bare))
        self.git("push", "-q", name, "main")
        self.git("remote", "set-head", name, "main")

    def copied_plugin(self, script: str | None = None, name: str = "diagnose.sh") -> Path:
        """The plugin's folder, to be changed by a case, with no compiled file in it; `script` in the place of
        its script `name`."""
        there = self.home / "plugin"
        ignored = shutil.ignore_patterns("__pycache__", ".mypy_cache")
        shutil.copytree(self.diagnosed.plugin, there, ignore=ignored)
        if script is not None:
            (there / "scripts" / name).write_text(script)
        return there

    @contextmanager
    def opened(self, plugin: Path | None = None, at: Path | None = None) -> Iterator[Project]:
        gate = replace(self.diagnosed.gate, plugin_root=plugin) if plugin else self.diagnosed.gate
        with identity.declared(gate, Mode.REPORT), project.opened(at or self.root, self.scratch) as found:
            yield found

    def look(self, key: str, plugin: Path | None = None) -> Looked:
        """What one check saw."""
        (check,) = (check for check in self.diagnosed.checks if check.key == key)
        with self.opened(plugin) as found:
            return report.look(found, check)

    def report(self, *checks: Check) -> list[str]:
        """The lines of a whole run of these checks."""
        said: list[str] = []
        with self.opened() as found:
            report.run(found, checks, said.append)
        return "\n".join(said).split("\n")

    def entry(self, *args: str, plugin: Path | None = None, cwd: Path | None = None) -> Result:
        """The real entry point, in a process of its own."""
        script, harness = (
            (plugin or self.diagnosed.plugin) / "scripts" / "diagnose.sh",
            self.diagnosed.harness,
        )
        return harness.run_gate("", args, command=[harness.sh, str(script)], cwd=cwd or self.root)


def label(case: Callable[..., object]) -> str:
    if isinstance(case, partial):
        values = [*map(repr, case.args), *(f"{name}={value!r}" for name, value in case.keywords.items())]
        return f"{case.func.__name__}({', '.join(values)})"
    return getattr(case, "__name__", repr(case))


def play(small: Callable[[Path, pytest.MonkeyPatch], Small], folder: Path) -> Callable[..., None]:
    """Gives a function that plays each case it is handed, on a project of its own in `folder`, and reports
    every one that failed, by its name. `small` is the module's class. A module's tests wrap it in a fixture
    of the same name, with the fixture `tmp_path` as `folder`."""

    def each(*cases: Callable[..., None]) -> None:
        failed: list[str] = []
        for number, case in enumerate(cases, start=1):
            home = Path(os.path.realpath(folder)) / str(number)
            home.mkdir()
            with pytest.MonkeyPatch.context() as patch:
                try:
                    case(small(home, patch))
                except (Exception, pytest.fail.Exception) as error:
                    place = traceback.extract_tb(error.__traceback__)[-1]
                    failed.append(f"{label(case)} ({place.name}, line {place.lineno}): {error!r}")
        assert not failed, f"{len(failed)} of {len(cases)} cases failed:\n" + "\n".join(failed)

    return each


# ---------------------------------------------------------------- what a case asks of a check


def same(found: object, wanted: object) -> None:
    assert found == wanted, f"\nfound:  {found!r}\nwanted: {wanted!r}"


def told(looked: Looked) -> str:
    return "\n".join(report.lines(looked))


def saw(looked: Looked, *things: Seen) -> None:
    """Exactly these things, each text typed whole, and the check came to its end."""
    same((looked.stopped, looked.idle), (None, None))
    same(looked.seen, things)


def only(looked: Looked, kind: Kind, *words: str) -> None:
    """One thing seen, of this kind, whose texts hold these words."""
    same((looked.stopped, looked.idle), (None, None))
    same([thing.kind for thing in looked.seen], [kind])
    text = told(looked)
    for word in words:
        assert word in text, f"{word!r} is not in:\n{text}"


def quiet(looked: Looked, amount: str | None = None) -> None:
    same((looked.stopped, looked.idle, looked.seen), (None, None, ()))
    if amount is not None:
        same(looked.amount, amount)


def idle(looked: Looked, reason: str) -> None:
    same((looked.stopped, looked.idle, looked.seen), (None, reason, ()))


def stopped(looked: Looked, reason: str) -> None:
    same(looked.stopped, reason)
