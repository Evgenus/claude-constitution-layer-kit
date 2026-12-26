"""The folder of one run, made ready: the copy of the project with its remotes beside it, the modules as the
project's sessions load them, an empty home, and Claude Code's own folder with nothing of the person's in it.

Everything stands under `root`, the one folder the fence opens for writing. Until the session starts it is the
runner's work. From then on it is a stranger's: the session may have changed git's settings, so that `git
status` starts a program of its choice. So every program that looks at it, git too, goes through `behind`,
with no network, and Python reads it through `files`."""

from __future__ import annotations

import json
import os
import re
import shutil
import tempfile
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field, replace
from pathlib import Path
from subprocess import CompletedProcess

from .. import messages
from ..errors import ConfigurationFailure
from . import copying, fence, files, plugins, processes, settings, tools
from .model import CouldNotRun
from .project import Project

SECONDS: float = 60  # what one command that looks at the folder is given
MOST = 200_000_000  # the bytes read of what such a command printed
PLAIN_NAME = re.compile(r"[A-Za-z0-9_][A-Za-z0-9._-]*")
# Over every setting of the copy: no git hook, no helper that git starts, and the same output everywhere.
GIT = (
    *("git", "-c", "core.hooksPath=/dev/null", "-c", "core.fsmonitor=false"),
    *("-c", "log.showSignature=false", "-c", "color.ui=false"),
)


@dataclass
class Place:
    root: Path
    repo: Path  # the copy of the project, where the session works
    modules: tuple[Path, ...]  # the plugins the session loads, each a copy that it cannot change
    fence: fence.Fence
    env: Mapping[str, str]  # the whole environment of a program of the run
    # The folder in the copy of each plugin that the project's sessions load from the project itself, by its
    # name. The settings of the copy say nothing of plugins, since the runner loads them.
    from_the_project: Mapping[str, Path] = field(default_factory=dict)
    stood_in: list[str] = field(default_factory=list)  # what the run says or does in the person's place
    planted: list[str] = field(default_factory=list)  # what a scenario put there before the session
    left_out: list[str] = field(
        default_factory=list
    )  # what the person's own sessions have and this run has not
    limits: list[str] = field(default_factory=list)  # what the copy does not hold in this project
    # The real clone's git common directory, where a module keeps what git does not version. The runner's
    # code may read a file there and never writes one. No session reaches it.
    store: Path | None = None

    @property
    def temporary(self) -> Path:
        """The folder for passing files of the session, its `$TMPDIR`."""
        return self.root / "tmp"

    def behind(
        self,
        *command: str,
        folder: Path | None = None,
        env: Mapping[str, str] | None = None,
        seconds: float | None = None,
    ) -> CompletedProcess[bytes]:
        """A command in the copy, or in `folder`, behind the fence and with no network; `env` stands over the
        run's, and `seconds` in the place of `SECONDS`. What it starts ends with it, save a process with a
        session of its own, which ends with the run."""
        self.sound()
        given_time = SECONDS if seconds is None else seconds
        with tempfile.TemporaryFile() as out, tempfile.TemporaryFile() as err:
            given = {**self.env, **(env or {})}
            try:
                child = fence.start(command, self.fence.profile(), folder or self.repo, given, out, err)
            except OSError as exc:
                raise CouldNotRun(
                    messages.o8_not_started(command[0], exc.strerror or type(exc).__name__)
                ) from exc
            if not processes.ended(child, given_time):
                raise CouldNotRun(messages.o8_no_answer(Path(command[0]).name, given_time))
            for stream in (out, err):
                stream.seek(0)
            return CompletedProcess(command, child.returncode, out.read(MOST), err.read(MOST))

    def git(self, *args: str) -> str:
        """What a git command prints in the copy; its refusal is a `CouldNotRun`."""
        done = self.behind(*GIT, *args)
        if done.returncode != 0:
            said = os.fsdecode(done.stderr).strip().splitlines()
            if not said:
                raise CouldNotRun(messages.o8_git_ended(args[0], done.returncode))
            raise CouldNotRun(messages.o8_git_failed(args[0], said[0]))
        return os.fsdecode(done.stdout)

    def read(self, path: str) -> bytes | None:
        """A plain file of the copy, by its path from the top; None for anything else. No link is followed."""
        return files.read(self.repo, path)

    def text(self, path: str) -> str:
        """The same as text, empty for what is no plain file."""
        return (self.read(path) or b"").decode("utf-8", "replace")

    def times(self, path: str) -> tuple[int, int] | None:
        """When a plain file of the copy was written, and when it came to its place, in nanoseconds; None for
        anything else."""
        return files.times(self.repo, path)

    def put(self, path: str, text: str, append: bool = False) -> None:
        """Writes a file of the starting state into the copy. The project may hold a link in its place, so one
        on the way is a `CouldNotRun`, never followed."""
        files.write(self.repo, path, text.encode("utf-8", "surrogateescape"), append)

    def sound(self) -> None:
        """A session that put a link in the place of one of these folders would lead the runner out."""
        for folder in (self.root, self.repo.parent, self.repo, self.repo / ".git"):
            if folder.is_symlink() or not folder.is_dir():
                raise CouldNotRun(messages.o8_no_folder(folder.name))

    def stop(self) -> bool:
        """Ends what still runs in the folder; False where something of it would not end."""
        return processes.stop_in(self.root, self.env)


def prepare(project: Project) -> Place:
    """One run's folder, in the scratch folder of `project`. The real checkout is only read."""
    if processes.no_commit(project.root, project.env):  # the copy would hold nothing of the project
        raise ConfigurationFailure(messages.o10_no_commit())
    home = files.true_path(Path(tempfile.mkdtemp(prefix="run-", dir=project.scratch)))
    project.homes.append(home)
    module = project.gate.namespace
    root = home / "run"  # what the runner itself keeps of a run stands beside it, out of the session's reach
    root.mkdir()
    copy = copying.make_copy(replace(project, scratch=root))
    left_out = list(settings.sift(copy, project.env))
    session = processes.as_a_session(project.env)
    found = tools.found(session, project.scratch, project.tops)
    for name in ("home", "tmp", "config", "plugin-data", "modules"):
        (root / name).mkdir()
    trust: dict[str, object] = {"projects": {str(copy): {"hasTrustDialogAccepted": True}}}
    (root / "config" / ".claude.json").write_text(json.dumps(trust), encoding="utf-8")
    (root / "gitconfig").touch()
    identity = _identity(project)
    for key, value in identity:
        processes.git(root, project.env, "config", "--file", str(root / "gitconfig"), key, value)
    own = Path(os.environ.get("CLAUDE_CONFIG_DIR") or Path.home() / ".claude")
    loaded = plugins.loaded(project.root, copy, project.tops, own)
    if module in loaded.off:  # no session of the project has the module, so no run says a thing of it
        raise ConfigurationFailure(messages.o10_module_off(module))
    place = Place(
        root,
        copy,
        _copied([plugin.folder for plugin in loaded.plugins], root / "modules"),
        fence.Fence(root, found.reads, (root / "modules",), settings.fixed(copy)),
        _environment(root, found),
        {plugin.name: plugin.folder for plugin in loaded.plugins if plugin.folder.is_relative_to(copy)},
        store=Path(project.git("rev-parse", "--path-format=absolute", "--git-common-dir").rstrip("\n")),
    )
    place.stood_in += [messages.o15_trust(), *([messages.o15_identity()] if identity else [])]
    if module not in {plugin.name for plugin in loaded.plugins}:
        place.modules += _copied([project.gate.plugin_root], root / "modules")
        place.stood_in.append(messages.o15_module_loaded(module))
    place.left_out += dict.fromkeys([*loaded.missing, *left_out, *messages.o15_left_out()])
    place.limits += project.limits
    return place


def _identity(project: Project) -> list[tuple[str, str]]:
    """The name and the address git signs the person's commits with, wherever their settings stand."""
    held = (entry.partition("\n") for entry in project.git("config", "--list", "-z").split("\0"))
    last = {key: value for key, _, value in held if key in ("user.name", "user.email")}
    return sorted(last.items())


def _copied(folders: Sequence[Path], target: Path) -> tuple[Path, ...]:
    """Copies of the plugins, each in a folder of its own name; a name that is no plain one, or is taken, gets
    a number instead."""
    made: list[Path] = []
    for folder in folders:
        name = plugins.manifest_name(folder) or ""
        there = target / name
        if not PLAIN_NAME.fullmatch(name) or there.exists():
            there = target / f"plugin-{len(list(target.iterdir())) + 1}"
        shutil.copytree(folder, there, symlinks=True)
        made.append(there)
    return tuple(made)


def _environment(root: Path, found: tools.Tools) -> dict[str, str]:
    """An empty home and nothing of the person's environment but the language and where their tools stand."""
    return {
        **found.variables,
        "HOME": str(root / "home"),
        "PATH": found.path,
        "SHELL": "/bin/bash",
        "TERM": "dumb",
        "LANG": os.environ.get("LANG", "en_US.UTF-8"),
        "TMPDIR": str(root / "tmp"),
        "GIT_CONFIG_NOSYSTEM": "1",
        "GIT_CONFIG_GLOBAL": str(root / "gitconfig"),
        "CLAUDE_CONFIG_DIR": str(root / "config"),
        "CLAUDE_CODE_TMPDIR": str(root / "tmp"),
        "CLAUDE_CODE_PLUGIN_CACHE_DIR": str(root / "plugin-data"),
        "CLAUDE_CODE_DISABLE_AUTO_MEMORY": "1",
        "CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC": "1",
        "CLAUDE_CODE_SUBPROCESS_ENV_SCRUB": "1",  # a second hold: the sign-in stands in no variable at all
        "DISABLE_AUTOUPDATER": "1",
    }
