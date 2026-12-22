"""What the checks of the module's setup read, and how: the values of the two hooks of the commit log as git
reads them in the real checkout, judged by the setup's own judge; the module's block of the dials file as it
is written; the module's folder in the clone's git common directory; the trunk; and the tools a hook finds on
its `PATH`. The real checkout is read through the runner's closed list of git commands alone. What must run,
the module's start hook and its report, runs in a copy."""

from __future__ import annotations

import json
import os
import re
import shutil
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path

from constitution_layer_kit.diagnose import processes
from constitution_layer_kit.diagnose.model import CouldNotRun, NothingToLookAt
from constitution_layer_kit.diagnose.project import Project, plain_text
from constitution_layer_kit.errors import ConfigurationFailure

from . import messages, setup
from .git import HOOKS, HookValue
from .model import COMMITS, COUNTS, FOLDER, PIN, PLUGIN_DATA, STARTS

SESSION_START, CHECK, REPORT, COUNT = (
    "session-start.sh",
    "setup-commit-log.sh",
    "cost-report.sh",
    "count-costs.sh",
)
OWN_HOOK = re.compile("^(" + "|".join(re.escape(key) for key, _ in HOOKS) + r")\.(command|event)$")
# Every key of the two hooks, and the switch of the event a hook runs on, which git also reads.
SWITCHES = re.compile(
    "^(?:(?:"
    + "|".join(re.escape(key) for key, _ in HOOKS)
    + r")\.[^.]+|hook\.(?:post-commit|post-merge)\.enabled)$"
)
LOGS = (STARTS, COMMITS, COUNTS)
TRUNKS = ("main", "master")


@dataclass(frozen=True, slots=True)
class Setting:
    """One value of git's configuration as the real checkout reads it: its scope, its file or None for one
    no file sets, its key and its value."""

    scope: str
    file: str | None
    key: str
    value: str


def settings(project: Project) -> list[Setting]:
    """Every value git reads in the real checkout, in git's order. A file that git names from the top folder
    is made whole."""
    fields = project.git("config", "--list", "-z", "--show-scope", "--show-origin").split("\0")
    found = []
    for scope, origin, entry in zip(fields[0::3], fields[1::3], fields[2::3], strict=False):
        key, _, value = entry.partition("\n")
        file = origin.removeprefix("file:") if origin.startswith("file:") else None
        if file is not None and not os.path.isabs(file):
            file = str(project.root / file)
        found.append(Setting(scope, file, key, value))
    return found


def hook_values(project: Project) -> list[HookValue]:
    """The `command` and `event` values of the two hooks, as the module's own `hook_values` reads them."""
    found = []
    for held in settings(project):
        matched = OWN_HOOK.fullmatch(held.key)
        if matched:
            found.append(HookValue(matched[1], matched[2].lower(), held.value, held.file))
    return found


def judged(project: Project) -> tuple[list[str], list[tuple[str, str | None]]]:
    """The keys of the hooks that are missing, and those set otherwise, by the setup's own judge."""
    return setup.judged(hook_values(project))


def switches(project: Project) -> list[Setting]:
    """Every value git reads of the keys of the two hooks, and of the switch of their events."""
    return [held for held in settings(project) if SWITCHES.fullmatch(held.key)]


def switched_off(project: Project) -> list[Setting]:
    """The switches whose last value tells git not to run a hook of the commit log."""
    last: dict[str, Setting] = {}
    for held in switches(project):
        if held.key.endswith(".enabled"):
            last[held.key] = held
    return [held for held in last.values() if held.value.strip().lower() in ("false", "no", "off", "0")]


def common(project: Project) -> Path:
    """The real clone's git common directory, which every worktree shares."""
    asked = project.git("rev-parse", "--path-format=absolute", "--git-common-dir").strip()
    return Path(os.path.realpath(asked))


def logs_folder(project: Project) -> Path:
    return common(project) / FOLDER


def lines_of(project: Project, name: str) -> list[str]:
    """The lines of one of the module's logs in the real clone, the empty ones aside; none where it is
    missing."""
    text = plain_text(logs_folder(project) / name)
    return [line for line in (text or "").splitlines() if line.strip()]


def as_written(project: Project) -> Mapping[str, object]:
    """The module's block of the dials file, as it stands. No file, or no block, is nothing to look at."""
    try:
        if project.dials is None:
            raise NothingToLookAt(messages.d0_no_dials())
        held = project.dials.own
    except ConfigurationFailure as exc:
        raise CouldNotRun(messages.d0_refused(exc.broken.render())) from exc
    return held


def trunk(project: Project) -> str | None:
    """The trunk as the effect report finds it: the branch `origin/HEAD` names, else `main`, else `master`,
    where the clone holds it."""
    named = project.ask("symbolic-ref", "--quiet", "refs/remotes/origin/HEAD")
    first = named.removeprefix("refs/remotes/origin/") if named else ""
    for branch in (first, *TRUNKS):
        if branch and project.ask("rev-parse", "--verify", "--quiet", f"refs/heads/{branch}"):
            return branch
    return None


def copy_with_logs(project: Project) -> Path:
    """The runner's copy, its common directory holding the module's two logs and its file of counts as the
    real clone holds them. A log that is missing there is missing here too."""
    folder = project.copy / ".git" / FOLDER
    folder.mkdir(exist_ok=True)
    for name in LOGS:
        text = plain_text(logs_folder(project) / name)
        if text is None:
            (folder / name).unlink(missing_ok=True)
        else:
            (folder / name).write_text(text, encoding="utf-8")
    return project.copy


def session_path(project: Project) -> str:
    """The `PATH` a session's hook has: git runs the hooks of the commit log with it."""
    return processes.as_a_session(project.env).get("PATH", "")


def program(project: Project, name: str) -> str | None:
    return shutil.which(name, path=session_path(project))


def version(project: Project) -> tuple[str, tuple[int, int] | None]:
    """The git a session finds first: how it names its version, and its major and minor."""
    done = processes.answer(["git", "--version"], project.root, 30, processes.as_a_session(project.env))
    said = os.fsdecode(done.stdout).strip()
    found = re.match(r"git version (\d+)\.(\d+)", said)
    shown = re.match(r"git version (\S+)", said)
    return (shown[1] if shown else said or "no answer"), ((int(found[1]), int(found[2])) if found else None)


@dataclass(frozen=True, slots=True)
class Data:
    """The plugin's data folder, as the last hook that had it recorded it in the clone."""

    folder: str  # the path the record holds, empty where there is none
    stands: bool
    ccusage: str | None  # the version of the ccusage installed there, None where none is


def data_folder(project: Project) -> Data:
    text = plain_text(logs_folder(project) / PLUGIN_DATA)
    folder = (text or "").strip()
    if not folder or not os.path.isabs(folder):
        return Data(folder, False, None)
    there = Path(folder)
    stands = there.is_dir()
    manifest = plain_text(there / "node_modules" / "ccusage" / "package.json") if stands else None
    installed = None
    if manifest is not None:
        try:
            read = json.loads(manifest)
        except ValueError:
            read = {}
        value = read.get("version") if isinstance(read, dict) else None
        installed = value if isinstance(value, str) else ""
    launcher = there / "node_modules" / ".bin" / "ccusage"
    return Data(folder, stands, installed if installed is not None and launcher.exists() else None)


def pinned(data: Data) -> bool:
    return data.ccusage == PIN


def first_lines(lines: Sequence[str], most: int) -> list[str]:
    """At most `most` lines, then one that says how many more there were."""
    return [*lines[:most], *([messages.d0_more(len(lines) - most)] if len(lines) > most else [])]
