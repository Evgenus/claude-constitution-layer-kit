"""The copy of the project a module's scripts run in: a clean clone in the scratch folder, on the same branch,
with the git settings that change what a session would meet there and none of the others."""

from __future__ import annotations

import os
import tempfile
from collections.abc import Iterator, Mapping, Sequence
from pathlib import Path
from typing import TYPE_CHECKING

from .. import messages
from ..errors import ConfigurationFailure
from ..output import log_name
from . import processes
from .files import above
from .model import CouldNotRun

if TYPE_CHECKING:
    from .project import Project

# The settings of a checkout that change what git answers, or what a session in the copy meets. All others
# stay behind: remote addresses, credential helpers, `core.fsmonitor`, includes, and hooks set by `hook.*`.
SETTINGS = frozenset(
    "core.ignorecase core.precomposeunicode core.filemode core.symlinks core.autocrlf core.eol"
    " core.safecrlf core.excludesfile core.attributesfile core.hookspath merge.ff pull.ff pull.rebase"
    " push.default trailer.separators user.name user.email".split()
)
CLAUDE = ".claude"  # the platform's folder in a project
LOCAL_SETTINGS = (
    f"{CLAUDE}/settings.local.json"  # Claude Code's settings of one person, which git rarely holds
)
PATHS = frozenset({"core.excludesfile", "core.attributesfile", "core.hookspath"})  # those that name a path
HEADS = "refs/heads"  # where git keeps the branches of a repository
# The files that name a Python for a version manager this run does not follow.
VERSION_FILES = frozenset({".tool-versions", "mise.toml", ".mise.toml"})


def make_copy(project: Project, home: Path | None = None) -> Path:
    """A clone with every branch, tag and remote-tracking branch of the real checkout, on the same branch. It
    shares no file with it: git refreshes the time of an object it writes again, through a hard link too. With
    `home`, a folder that stands, it is made there and stays after the run."""

    def git(folder: Path, *args: str) -> str:
        return processes.git(folder, project.env, *args)

    if home is None:
        home = Path(tempfile.mkdtemp(prefix="copy-", dir=project.scratch))
        project.homes.append(home)
    copy, store = home / "copy", home / "copy" / ".git"
    git(home, "clone", "-q", "--mirror", "--no-hardlinks", "--template=", str(project.root), str(store))
    git(home, "--git-dir", str(store), "config", "core.bare", "false")
    git(copy, "config", "--remove-section", "remote.origin")  # the real checkout's address
    settings = list(settings_of(project, copy))
    for key, value in settings:
        git(copy, "config", "--add", key, value)
    for number, remote in enumerate(project.git("remote").splitlines()):
        _remote(project, home / f"remote-{number}.git", copy, remote)
    exclude = project.root / project.git("rev-parse", "--git-path", "info/exclude").rstrip("\n")
    (store / "info").mkdir(exist_ok=True)
    if exclude.is_file():
        (store / "info" / "exclude").write_bytes(exclude.read_bytes())
    if project.ask("rev-parse", "--verify", "--quiet", "HEAD"):
        git(copy, "reset", "-q", "--hard")
    for key, value in {key.lower(): value for key, value in settings}.items():  # git takes the last one
        there = Path(os.path.realpath(copy / os.path.expanduser(value)))
        if key in PATHS and above(there, project.tops) is not None:  # as through a link the project tracks
            git(copy, "config", "--unset-all", key)
    _tell_limits(project)
    _as_it_stands(project, copy, project.gate.dials_file)
    _as_it_stands(project, copy, LOCAL_SETTINGS)
    _log_stays_inside(project, copy)
    return copy


def _tell_limits(project: Project) -> None:
    """What the copy does not hold, or a session's Python that this run may not find, where this project has
    it."""
    if processes.no_commit(project.root, project.env):
        project.limit(messages.o9_no_commit(project.gate.dials_file))
    else:
        _tell_what_waits(project)
    managers = sorted(VERSION_FILES & set(project.tracked))
    if managers:
        project.limit(messages.o9_version_manager(managers[0]))
    store = Path(project.git("rev-parse", "--path-format=absolute", "--git-common-dir").rstrip("\n"))
    if any(store.glob("sharedindex.*")):
        project.limit(messages.o9_split_index())


def _tell_what_waits(project: Project) -> None:
    """The files that git calls changed, staged or new, save the two that the copy takes as they stand. Git
    starts no filter for it and no process in a submodule."""
    ask = ("ls-files", "-z", "--others", "--modified", "--exclude-standard", "--", "*.gitignore")
    rules = [path for path in project.git(*ask).split("\0") if path]
    if rules:
        project.limit(messages.o9_rules_not_committed(rules[0]))
    state = ("--porcelain", "-z", "--no-renames", "--untracked-files=all", "--ignore-submodules=dirty")
    listed = [entry[3:] for entry in project.git("status", *state).split("\0") if entry]
    waiting = [path for path in listed if path not in (project.gate.dials_file, LOCAL_SETTINGS)]
    if waiting:
        project.limit(messages.o9_files_wait(waiting))


def settings_of(project: Project, copy: Path) -> Iterator[tuple[str, str]]:
    """The named settings the checkout itself holds, a path into it turned into the same path in the copy."""
    fields = project.git("config", "--list", "-z", "--show-scope").split("\0")
    for scope, entry in zip(fields[::2], fields[1::2], strict=False):
        key, _, value = entry.partition("\n")
        if scope in ("local", "worktree") and key.lower() in SETTINGS:
            yield key, _rewritten(value, project.tops, copy)


def _rewritten(value: str, tops: Sequence[Path], copy: Path) -> str:
    path = Path(os.path.expanduser(value))
    if path.is_absolute():
        real = Path(os.path.realpath(path))
        top = above(real, tops)
        if top is not None:
            return str(copy / real.relative_to(top))
    return value


def _remote(project: Project, bare: Path, copy: Path, name: str) -> None:
    """A bare clone in scratch that holds what the real checkout last saw of this remote. Its folder takes no
    part of the name, which can hold `../`. Git keeps no branch for a name that fits no branch."""

    def git(folder: Path, *args: str) -> str:
        return processes.git(folder, project.env, *args)

    try:
        git(copy, "check-ref-format", f"refs/remotes/{name}/x")
    except CouldNotRun:
        project.limit(messages.o9_remote_left_out(name))
        return
    git(copy, "clone", "-q", "--bare", "--template=", str(copy / ".git"), str(bare))
    seen = f"+refs/remotes/{name}/*:{HEADS}/*"
    git(bare, "fetch", "-q", "--prune", "--no-tags", "origin", seen, f"^refs/remotes/{name}/HEAD")
    git(bare, "config", "--remove-section", "remote.origin")
    git(copy, "config", f"remote.{name}.url", str(bare))
    git(copy, "config", f"remote.{name}.fetch", f"+{HEADS}/*:refs/remotes/{name}/*")
    default = project.ask("symbolic-ref", "--quiet", f"refs/remotes/{name}/HEAD")
    if default:
        git(copy, "symbolic-ref", f"refs/remotes/{name}/HEAD", default)
        git(bare, "symbolic-ref", "HEAD", default.replace(f"refs/remotes/{name}/", f"{HEADS}/", 1))


def _as_it_stands(project: Project, copy: Path, name: str) -> None:
    """One file as it stands in the real tree, a change not yet committed too, hidden from git's status in the
    copy: the copy is clean, and what runs there reads the settings the project's own sessions read. The
    project can hold a link in the place of the file, which goes first, or of its folder: then nothing is
    written, since a link can lead to a file of the person."""
    real, there = project.root / name, copy / name
    wanted = real.read_bytes() if real.is_file() else None
    folder = there.parent
    if folder.is_symlink() or (folder.exists() and not folder.is_dir()):
        if wanted is not None:
            project.limit(messages.o9_folder_is_a_link(name))
        return
    if not there.is_symlink() and wanted == (there.read_bytes() if there.is_file() else None):
        return
    hide(copy, project.env, name)
    there.unlink(missing_ok=True)
    if wanted is not None:
        folder.mkdir(exist_ok=True)
        there.write_bytes(wanted)


def hide(copy: Path, env: Mapping[str, str], name: str, left_alone: bool = False) -> None:
    """What the runner changes at a path of the copy is no change to git: in what git holds there, in any
    letter case, since the disk may ignore it, and in what it does not hold. `left_alone`: git does not write
    the file back either, as `git stash` and `git reset --hard` do, and no session can add it."""
    held = [
        path for path in processes.git(copy, env, "ls-files", "-z", f":(icase){name}").split("\0") if path
    ]
    mark = "--skip-worktree" if left_alone else "--assume-unchanged"
    if held:
        processes.git(copy, env, "update-index", mark, "--", *held)
    with (copy / ".git" / "info" / "exclude").open("a", encoding="utf-8") as exclude:
        exclude.write(f"\n/{name}\n")


def _log_stays_inside(project: Project, copy: Path) -> None:
    """The module's scripts write their log under the dial `log_dir`, in the copy. A link that the project
    tracks could lead that log out of the copy, into a file of the person: then no script runs."""
    try:
        folder = project.dials.log_dir if project.dials is not None else None
    except ConfigurationFailure:
        return  # the module refuses these dials before it writes
    if folder is not None:
        log = Path(os.path.realpath(copy / folder / log_name()))
        if not log.is_relative_to(os.path.realpath(copy)):
            raise CouldNotRun(messages.o8_log_leaves(folder))
