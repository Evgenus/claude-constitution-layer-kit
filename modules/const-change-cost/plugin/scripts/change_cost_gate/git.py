"""What the module asks of git: the common directory, git's version and the two hooks of the commit log in
git's configuration. Every call goes through the shared `git` function, so that a hook gives each its clock.
The range and the notes are the report's too."""

from __future__ import annotations

import os
import re
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path

from constitution_layer_kit import messages as shared
from constitution_layer_kit.errors import ConfigurationFailure
from constitution_layer_kit.repository import ask_passed_over, git, stand_in

from . import messages
from .model import GIT_MINIMUM, HOOK_COMMIT, HOOK_MERGE, NOTES_REF

# the hook keys with the git event each runs on, in the order the messages name them
HOOKS: tuple[tuple[str, str], ...] = ((HOOK_COMMIT, "post-commit"), (HOOK_MERGE, "post-merge"))
_VERSION = re.compile(r"git version (\d+)\.(\d+)")


def common_or_none(directory: Path) -> Path | None:
    """Git's common directory, the same from the main checkout and from every linked worktree; None outside
    a git repository, where the folder is gone, or where it is no folder. A folder nobody may search, or one
    behind it, is the shared C12.16, and a git that fails for any other reason the shared configuration
    failure, never None: a skip would hide a broken setup. Git's answer stands, save where its search went on
    past a `.git` we cannot read (`_ask_what_git_passed`)."""
    if not stand_in(directory, str(directory)):
        return None
    done = git(["rev-parse", "--git-common-dir"], directory)
    if done.returncode != 0:
        detail = done.stderr.decode("utf-8", "replace").strip()
        if "not a git repository" in detail:
            return None
        raise ConfigurationFailure(shared.c12_git_failed(detail.splitlines()[0] if detail else "no message"))
    _ask_what_git_passed(directory)  # a .git git passed over and we cannot read: never a clone above's log
    return Path(os.path.realpath(directory / done.stdout.decode("utf-8", "replace").strip()))


def _ask_what_git_passed(directory: Path) -> None:
    """Where git's search from `directory` ended: its top level, where it gives one; else the git directory
    itself, a bare repository or a start inside `.git`. The shared `ask_passed_over` then asks what git
    passed over on the way; where git gives neither, nothing is asked."""
    top = git(["rev-parse", "--show-toplevel"], directory)
    text = top.stdout.decode("utf-8", "replace").strip()
    if top.returncode == 0 and text:
        ask_passed_over(directory, Path(text))
        return
    git_dir = git(["rev-parse", "--absolute-git-dir"], directory)
    text = git_dir.stdout.decode("utf-8", "replace").strip()
    if git_dir.returncode == 0 and text:
        ask_passed_over(directory, Path(text), is_git_dir=True)


def common_directory(directory: Path) -> Path:
    """The common directory, or the configuration failure J6.7 outside a git repository."""
    found = common_or_none(directory)
    if found is None:
        raise ConfigurationFailure(messages.j6_7_no_repository(str(directory)))
    return found


def parsed_version(said: str) -> tuple[str, tuple[int, int] | None]:
    """What git's own `--version` says: how it names its version, such as 2.53.1, or its whole answer where
    that has another form; and its major and minor, None there."""
    shown, found = re.match(r"git version (\S+)", said), _VERSION.match(said)
    return shown[1] if shown else said or "no answer", (int(found[1]), int(found[2])) if found else None


def is_older(found: tuple[int, int] | None) -> bool:
    """Whether a git of this version runs no hook that is set in its configuration."""
    return found is None or found < GIT_MINIMUM


def _version(directory: Path) -> tuple[str, tuple[int, int] | None]:
    return parsed_version(git(["--version"], directory).stdout.decode("utf-8", "replace").strip())


def version_text(directory: Path) -> str:
    return _version(directory)[0]


def is_old(directory: Path) -> bool:
    return is_older(_version(directory)[1])


@dataclass(frozen=True)
class HookValue:
    """One value that git reads for a key of the two hooks: the hook's key, the part after it (`command` or
    `event`), the value, and the whole path of the file that sets it, None where a `-c` option or the
    environment does."""

    key: str
    name: str
    value: str
    file: str | None


def hook_values(directory: Path) -> list[HookValue]:
    """Each `command` and `event` value that git reads for the two hooks, in git's order, with its file. The
    read is `--show-origin -z`: without `-z`, git quotes a path with a letter such as `é`. A path git gives
    relative is taken from the top folder, where git gives it from, and made whole."""
    names = "|".join(re.escape(key) for key, _ in HOOKS)
    done = git(["config", "--show-origin", "-z", "--get-regexp", f"^({names})\\.(command|event)$"], directory)
    if done.returncode != 0:
        return []
    fields = done.stdout.decode("utf-8", "replace").split("\0")
    values: list[HookValue] = []
    for origin, entry in zip(fields[0::2], fields[1::2], strict=False):
        name, _, value = entry.partition("\n")  # a key with no value has no line break
        key, _, part = name.rpartition(".")
        file = origin.removeprefix("file:") if origin.startswith("file:") else None
        values.append(HookValue(key, part.lower(), value, file))
    if any(held.file is not None and not os.path.isabs(held.file) for held in values):
        top = git(["rev-parse", "--show-toplevel"], directory)
        base = top.stdout.decode("utf-8", "replace").strip() if top.returncode == 0 else ""
        if base:
            values = [
                held
                if held.file is None or os.path.isabs(held.file)
                else HookValue(held.key, held.name, held.value, os.path.join(base, held.file))
                for held in values
            ]
    return values


def config_file(common: Path) -> Path:
    return common / "config"


def set_config(directory: Path, common: Path, key: str, values: Sequence[str]) -> None:
    """Writes `key` into the clone's own configuration file, replacing what it held; J6.15 if git cannot."""
    for position, value in enumerate(values):
        args = ["config", "--file", str(config_file(common))]
        args += ["--replace-all" if position == 0 else "--add", key, value]
        done = git(args, directory)
        if done.returncode != 0:
            detail = done.stderr.decode("utf-8", "replace").strip().splitlines()
            raise ConfigurationFailure(
                messages.j6_15_no_write(key, str(config_file(common)), detail[0] if detail else "no message")
            )


def remove_section(directory: Path, common: Path, section: str) -> None:
    """Removes the section `hook.<name>` from the clone's own configuration file; a section that is not
    there is as good as removed."""
    done = git(["config", "--file", str(config_file(common)), "--remove-section", section], directory)
    detail = done.stderr.decode("utf-8", "replace").strip().splitlines()
    if done.returncode != 0 and not (detail and "no such section" in detail[0]):
        raise ConfigurationFailure(
            messages.j6_15_no_write(section, str(config_file(common)), detail[0] if detail else "no message")
        )


def range_commits(directory: Path, root: Path, range_text: str) -> list[str]:
    """The SHAs of the commits of `range_text`, oldest first, parents before children; J6.12 where git cannot
    read the range. The range follows `--end-of-options`, so that no range is taken for an option."""
    done = git(["rev-list", "--reverse", "--topo-order", "--end-of-options", range_text, "--"], directory)
    if done.returncode != 0:
        raise ConfigurationFailure(messages.j6_12_bad_range(range_text, str(root), first_line(done.stderr)))
    return done.stdout.decode("utf-8", "replace").split()


def branch_of(directory: Path, head: str) -> str:
    """The name of the branch `head` stands for, such as the current branch for `HEAD`; `head` itself where
    git gives no name, as for a commit's SHA or a detached `HEAD`."""
    done = git(["rev-parse", "--abbrev-ref", head], directory)
    named = done.stdout.decode("utf-8", "replace").strip().splitlines()
    return named[0] if done.returncode == 0 and named and named[0] != "HEAD" else head


def first_line(stderr: bytes) -> str:
    lines = stderr.decode("utf-8", "replace").strip().splitlines()
    return lines[0] if lines else "no message"


def write_note(directory: Path, sha: str, text: str) -> None:
    """Writes `text` as the note on `sha` under the module's notes ref, replacing an earlier one; J6.14 where
    git cannot. It writes the local ref alone: nothing is pushed."""
    done = git(["notes", "--ref", NOTES_REF, "add", "--force", "--message", text, sha], directory)
    if done.returncode != 0:
        raise ConfigurationFailure(messages.j6_14_no_note(sha, first_line(done.stderr)))
