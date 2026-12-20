"""What of the project's own Claude Code settings a session under test gets.

Claude Code starts programs that its settings name, and a variable of them changes what it prints and where it
sends a request. A project's settings are a stranger's words, and Claude Code holds the person's credential.
So the copy keeps the keys of a closed list alone: what a session is told, what it may do and which hook runs.
A key that Claude Code adds later is left out too, and the result names each one.

Both files stand in the copy, also where the project has none. So the fence can hold them, and no name in
another letter case can take the place of one."""

from __future__ import annotations

import json
import os
import shutil
from collections.abc import Iterator, Mapping
from pathlib import Path

from .. import messages
from . import files
from .copying import CLAUDE, LOCAL_SETTINGS, hide
from .stream import mapping, parsed

FILES = (f"{CLAUDE}/settings.json", LOCAL_SETTINGS)  # the later file wins, as in Claude Code
KEPT = frozenset(
    (
        *("hooks", "disableAllHooks"),  # which hooks run, the module's among them
        *("model", "effortLevel", "alwaysThinkingEnabled"),  # who answers, and how long it thinks
        *("agent", "outputStyle", "language", "claudeMdExcludes"),  # what it is told at its start
        *("skillOverrides", "disableBundledSkills", "disableSkillShellExecution"),  # which skills it has
        *("attribution", "includeCoAuthoredBy", "includeGitInstructions"),  # what it writes in a commit
    )
)
KEPT_IN = {  # of these keys, the named ones below them alone
    # what a call may do: a deny rule stops it
    "permissions": frozenset({"allow", "ask", "deny", "defaultMode", "additionalDirectories"}),
    "env": frozenset({"PYTHONPATH"}),  # where the hooks of this project find their packages
}
# The runner reads these two itself and hands Claude Code the plugins they enable, so a run has what they set.
READ_BY_THE_RUNNER = frozenset({"enabledPlugins", "extraKnownMarketplaces"})


def sift(copy: Path, env: Mapping[str, str]) -> Iterator[str]:
    """Writes both files of the copy again with the kept keys alone, hidden from git's status. Gives a line
    for each file that held more, or that could not be read."""
    folder = _folder(copy, env)
    for name in FILES:
        there = folder / Path(name).name
        read = _held(there, copy)
        kept, left_out = sifted(read or {})
        if read is None:
            yield messages.o15_settings_unread(name)
        if left_out:
            yield messages.o15_keys_left_out(name, left_out)
        hide(copy, env, name, left_alone=True)
        if there.is_dir() and not there.is_symlink():
            shutil.rmtree(there)
        there.unlink(missing_ok=True)
        there.write_text(json.dumps(kept), encoding="utf-8")


def fixed(copy: Path) -> tuple[Path, ...]:
    """Both files of a sifted copy, for the fence: a session reads its settings again whenever they change."""
    folder = files.true_path(copy / CLAUDE)
    return tuple(folder / Path(name).name for name in FILES)


def sifted(held: Mapping[str, object]) -> tuple[dict[str, object], list[str]]:
    """The settings a run keeps, and the names of those it leaves out. A key counts in the letter case that
    Claude Code reads it in."""
    kept = {key: value for key, value in held.items() if key in KEPT}
    left_out = [key for key in held if key not in KEPT | KEPT_IN.keys() | READ_BY_THE_RUNNER]
    for key, names in KEPT_IN.items():
        if key in held:
            below = mapping(held[key])
            kept[key] = {name: value for name, value in below.items() if name in names}
            left_out += [f"{key}.{name}" for name in below if name not in names]
    return kept, left_out


def _folder(copy: Path, env: Mapping[str, str]) -> Path:
    """The folder of the settings. A link in its place is made a folder with the same content, where it leads
    to one of the copy: the session could turn the link to another. One that leads out was shut already."""
    folder = copy / CLAUDE
    if folder.is_symlink() or (folder.exists() and not folder.is_dir()):
        target = Path(os.path.realpath(folder))
        hide(copy, env, CLAUDE, left_alone=True)
        folder.unlink()
        if target.is_dir() and target.is_relative_to(os.path.realpath(copy)):
            shutil.copytree(target, folder, symlinks=True)
    folder.mkdir(exist_ok=True)
    return files.true_path(folder)


def _held(file: Path, copy: Path) -> dict[str, object] | None:
    """The settings of one file, and None where it holds something else. A link is followed inside the copy,
    as a session there follows it."""
    real = Path(os.path.realpath(file))
    if not real.is_relative_to(os.path.realpath(copy)) or not real.exists():
        return None if file.is_symlink() else {}
    text = files.read(real.parent, real.name)
    if text is None:
        return None
    return parsed(text) if text.strip() else {}
