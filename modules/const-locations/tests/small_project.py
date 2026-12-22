"""The small governed project that every case of the diagnosis plays on, and the helpers its fixtures share.

A case gets a folder of its own, with its own git configuration and Claude Code folder, so that no case reads
the person's. The `python3` that the module's scripts meet there imports the shared package of this tree, as
a session's does where the package is installed. The project holds a root policy, one kind of notes with one
note, and the kernel keys; a case changes what it needs."""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import traceback
from collections.abc import Callable, Iterator, Mapping, Sequence
from contextlib import contextmanager
from dataclasses import replace
from functools import partial
from pathlib import Path

import pytest
import yaml
from constitution_layer_kit import identity
from constitution_layer_kit.diagnose import project, report
from constitution_layer_kit.diagnose.model import Check, Kind, Looked, Seen
from constitution_layer_kit.diagnose.project import Project
from constitution_layer_kit.model import Mode
from constitution_layer_kit.testing.harness import SHARED, Harness, Result, fake_program
from locations_gate import start

PLUGIN = Path(__file__).resolve().parent.parent / "plugin"
H = Harness(PLUGIN / "scripts", "diagnose.sh", "diagnose.py", start.DIAGNOSE.namespace)
SETTINGS = ".claude/settings.json"
LOCAL_SETTINGS = ".claude/settings.local.json"
CLOSING = "BROKEN: the checks could not run — none was made"
ROOT_POLICY = "docs/policies/policies.md"


def envelope(doc_id: str, title: str, meta_type: str = "current-state", status: str = "active") -> str:
    """The four fields every governed document opens with, and its heading."""
    return f"---\nid: {doc_id}\ntype: {meta_type}\ntitle: {title}\nstatus: {status}\n---\n\n# {title}\n"


# The kinds of the small project: each policy's id, its file, its territory and its own text.
KINDS: dict[str, tuple[str, list[str], str]] = {
    "policies": (ROOT_POLICY, ["docs/policies/**"], "Governs the policies of this project."),
    "notes": ("docs/policies/notes.md", ["docs/notes/**"], "Governs the notes: one page each."),
}


def python_with(home: Path, command: str) -> None:
    """The `python3` that a session of the case meets."""
    (home / "bin").mkdir(exist_ok=True)
    fake_program(home / "bin" / "python3", f'{command} "$@"\n')


class Small:
    """A small project in a folder of the case, with its own git configuration and Claude Code folder."""

    def __init__(self, home: Path, patch: pytest.MonkeyPatch) -> None:
        self.home, self.patch, self.root = home, patch, home / "project"
        self.scratch = home / "scratch"
        for name in [name for name in os.environ if name.startswith("GIT_")]:
            patch.delenv(name)
        unset = ("XDG_CONFIG_HOME", "PYTHONDONTWRITEBYTECODE", "CLAUDE_PLUGIN_DATA", "CLAUDE_PLUGIN_ROOT")
        for name in (*unset, "PYTHONPATH"):
            patch.delenv(name, raising=False)
        (home / "gitconfig").write_text("[user]\n\tname = t\n\temail = t@example.invalid\n")
        patch.setenv("GIT_CONFIG_GLOBAL", str(home / "gitconfig"))
        patch.setenv("GIT_CONFIG_NOSYSTEM", "1")
        patch.setenv("HOME", str(home))
        patch.setenv("LC_ALL", "C")  # git's own lines, in English
        patch.setenv("CLAUDE_CONFIG_DIR", str(home / "claude"))
        python_with(home, f"PYTHONPATH='{SHARED}' exec '{sys.executable}'")
        patch.setenv("PATH", os.pathsep.join([str(home / "bin"), os.environ["PATH"]]))
        self.kinds: dict[str, tuple[str, list[str], str]] = dict(KINDS)
        self.own: dict[str, object] = {}
        self.root.mkdir()
        self.git("init", "-q", "-b", "main")
        for kind, (path, _, text) in self.kinds.items():
            self.write(path, envelope(kind, f"The {kind} policy") + f"\n{text}\n")
        self.write("docs/notes/first-note.md", envelope("first-note", "The first note") + "\nA note.\n")
        self.write("README.md", "# A small project\n\nIts notes and policies.\n")
        self.dials()
        self.commit("the first commit")

    def git(self, *args: str, at: Path | None = None) -> str:
        done = subprocess.run(
            ["git", *args], cwd=at or self.root, capture_output=True, text=True, check=False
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
        """The dials file: the kernel keys, the module's own namespace where it holds a key, and one namespace
        with its territory for each kind. The file is written in block style."""
        self.own = dict(own)
        held: dict[str, object] = {"root_policy": ROOT_POLICY, "module_prefix": "const-"}
        if own:
            held["const-locations"] = own
        for kind, (_, territory, _) in self.kinds.items():
            held[kind] = {"territory": list(territory)} if territory else {}
        self.write("constitution.yaml", yaml.safe_dump(held, sort_keys=False))

    def kind(self, kind: str, territory: Sequence[str], text: str = "Governs one kind.") -> None:
        """One more kind, or another territory for one: its policy document and its namespace."""
        path = f"docs/policies/{kind}.md"
        self.kinds[kind] = (path, list(territory), text)
        self.write(path, envelope(kind, f"The {kind} policy") + f"\n{text}\n")
        self.dials(**self.own)

    def commit(self, *paragraphs: str) -> str:
        """The short name of the commit made."""
        self.git("add", "-A")
        self.git("commit", "-q", "--allow-empty", *(w for text in paragraphs for w in ("-m", text)))
        return self.git("rev-parse", "--short", "HEAD")

    def copied_plugin(self) -> Path:
        """The plugin's folder, to be changed by a case, with no compiled file in it."""
        there = self.home / "plugin"
        shutil.copytree(PLUGIN, there, ignore=shutil.ignore_patterns("__pycache__", ".mypy_cache"))
        return there

    @contextmanager
    def opened(self, plugin: Path | None = None, at: Path | None = None) -> Iterator[Project]:
        gate = replace(start.DIAGNOSE, plugin_root=plugin) if plugin else start.DIAGNOSE
        with identity.declared(gate, Mode.REPORT), project.opened(at or self.root, self.scratch) as found:
            yield found

    def look(self, check: Check, plugin: Path | None = None) -> Looked:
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
        script = (plugin or PLUGIN) / "scripts" / "diagnose.sh"
        return H.run_gate("", args, command=[H.sh, str(script)], cwd=cwd or self.root)


Play = Callable[[Small], None]


def label(case: Play) -> str:
    if isinstance(case, partial):
        values = [*map(repr, case.args), *(f"{name}={value!r}" for name, value in case.keywords.items())]
        return f"{case.func.__name__}({', '.join(values)})"
    return getattr(case, "__name__", repr(case))


def played(tmp_path: Path) -> Callable[..., None]:
    """Plays each case on a small project of its own, and reports every one that failed, by its name. The
    fixture `play` of `conftest.py` hands it to a test."""

    def each(*cases: Play) -> None:
        failed: list[str] = []
        for number, case in enumerate(cases, start=1):
            home = Path(os.path.realpath(tmp_path)) / str(number)
            home.mkdir()
            with pytest.MonkeyPatch.context() as patch:
                try:
                    case(Small(home, patch))
                except (Exception, pytest.fail.Exception) as error:
                    place = traceback.extract_tb(error.__traceback__)[-1]
                    failed.append(f"{label(case)} ({place.name}, line {place.lineno}): {error!r}")
        assert not failed, f"{len(failed)} of {len(cases)} cases failed:\n" + "\n".join(failed)

    return each


def told(looked: Looked) -> str:
    return "\n".join(report.lines(looked))


def same(found: object, wanted: object) -> None:
    assert found == wanted, f"\nfound:  {found!r}\nwanted: {wanted!r}"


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


def settings_of(small: Small, path: str, value: Mapping[str, object]) -> None:
    """One settings file of Claude Code: the user's own, where `path` is `user`, or one of the project."""
    if path == "user":
        target = small.home / "claude" / "settings.json"
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(json.dumps(value), encoding="utf-8")
    else:
        small.write_json(path, value)
