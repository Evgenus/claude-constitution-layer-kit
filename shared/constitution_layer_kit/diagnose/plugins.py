"""Which plugins a session of the project loads, found as Claude Code finds them, so that a run loads the
same.

A plugin that the project's settings enable comes from its marketplace. Where that is a file or a folder of
the project, the plugin is taken from the copy, as the project's sessions take it from their checkout. Any
other comes from the installed copy that Claude Code's own list names for this project; the list is read as
data, and no program is started for it. Plugins that only the person's own settings enable are left out, like
the rest of those settings."""

from __future__ import annotations

import os
import stat
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path

from .. import messages
from ..repository import stat_or_none
from .copying import CLAUDE, LOCAL_SETTINGS
from .stream import listed, mapping, parsed

SETTINGS = (f"{CLAUDE}/settings.json", LOCAL_SETTINGS)  # the later file wins, as in Claude Code
OWN = ".claude-plugin"  # the folder of a plugin, and of a marketplace, that the platform reads
MANIFEST = Path(OWN, "plugin.json")
MARKETPLACE = Path(OWN, "marketplace.json")
INSTALLED = Path("plugins", "installed_plugins.json")  # Claude Code's own list, below its folder


@dataclass(frozen=True, slots=True)
class Plugin:
    name: str
    folder: Path


@dataclass(frozen=True, slots=True)
class Loaded:
    plugins: tuple[Plugin, ...]
    missing: tuple[
        str, ...
    ]  # why an enabled plugin, or the settings themselves, could not be read, a line each
    off: frozenset[str]  # the plugins that the project's settings switch off under every name they give them
    not_found: tuple[str, ...] = ()  # the enabled plugins of `missing`, as the settings name them
    # the files that hold something and could not be read: one of `SETTINGS`, or Claude Code's own list
    unread: tuple[str, ...] = ()


def loaded(project: Path, copy: Path, tops: Sequence[Path], claude_folder: Path) -> Loaded:
    """The plugins the project's settings enable. `tops` are the project's folders, the main checkout of a
    worktree among them; `claude_folder` is Claude Code's own."""
    enabled: dict[str, object] = {}
    markets: dict[str, object] = {}
    missing: list[str] = []
    not_found: list[str] = []
    unread: list[str] = []
    for name in SETTINGS:
        data = _read(project / name)
        if not data and _holds_text(project / name):
            missing.append(messages.o15_settings_unread(name))
            unread.append(name)
        enabled |= mapping(data.get("enabledPlugins"))
        markets |= mapping(data.get("extraKnownMarketplaces"))
    installed = _installed(claude_folder, tops)
    if not _read(claude_folder / INSTALLED) and _holds_text(claude_folder / INSTALLED):
        unread.append(str(claude_folder / INSTALLED))
    plugins: list[Plugin] = []
    for key, on in enabled.items():
        name, _, market = key.partition("@")
        if on is not True or not market:
            continue
        source = mapping(mapping(markets.get(market)).get("source"))
        folder = _of_the_project(name, source, project, copy) or installed.get(key)
        if folder is not None and manifest_name(folder) is not None:
            plugins.append(Plugin(name, folder))
        else:
            missing.append(messages.o15_plugin_not_found(key))
            not_found.append(key)
    names = {
        on: {key.partition("@")[0] for key, value in enabled.items() if value is on} for on in (True, False)
    }
    off = frozenset(names[False] - names[True])
    return Loaded(tuple(plugins), tuple(missing), off, tuple(not_found), tuple(unread))


def manifest_name(folder: Path) -> str | None:
    """The name a plugin's manifest gives it; None for a folder that holds no plugin."""
    name = _read(folder / MANIFEST).get("name")
    return name if isinstance(name, str) and name else None


def _of_the_project(name: str, source: Mapping[str, object], project: Path, copy: Path) -> Path | None:
    """The plugin's folder in the copy, where its marketplace is a file or a folder of the project. One that a
    path or a link leads out of the copy is none: a run would carry the person's files into the fence."""
    path = source.get("path")
    if source.get("source") not in ("file", "directory") or not isinstance(path, str):
        return None
    real = Path(os.path.normpath(project / path))
    if not real.is_relative_to(project):
        return None
    listing = copy / real.relative_to(project)
    if source["source"] == "directory":
        listing /= MARKETPLACE
    top = listing.parent.parent if listing.parent.name == OWN else listing.parent
    entries = _read(listing).get("plugins")
    for entry in map(mapping, listed(entries)):
        place = entry.get("source")
        if entry.get("name") == name and isinstance(place, str):
            folder = Path(os.path.realpath(top / place))
            return folder if folder.is_relative_to(os.path.realpath(copy)) else None
    return None


def _installed(claude_folder: Path, tops: Sequence[Path]) -> dict[str, Path]:
    """The installed copies, from Claude Code's own list: one installed for this project before one installed
    for the person."""
    found: dict[str, Path] = {}
    for key, installs in mapping(_read(claude_folder / INSTALLED).get("plugins")).items():
        entries = [mapping(entry) for entry in listed(installs)]
        for_project = [entry for entry in entries if entry.get("projectPath") in {str(top) for top in tops}]
        for_person = [entry for entry in entries if entry.get("scope") == "user"]
        for entry in (*for_project, *for_person):
            if isinstance(entry.get("installPath"), str):
                found.setdefault(key, Path(str(entry["installPath"])))
    return found


def _holds_text(path: Path) -> bool:
    """Whether a settings file that gave nothing holds something all the same: one that is empty, or an empty
    object, sets nothing, and any other could not be read."""
    held = _bytes(path)
    return held is None or held.decode("utf-8", "replace").strip() not in ("", "{}")


def _read(path: Path) -> dict[str, object]:
    return parsed(_bytes(path) or b"") or {}


def _bytes(path: Path) -> bytes | None:
    """What a file holds: nothing where it is absent, and None where something stands there that cannot be
    read as a file, or the system will not say what does. `stat_or_none` tells the two apart on every Python;
    `Path.is_file` calls both absent from 3.14 on. What is no regular file is never opened: a pipe has no
    end. A path that no file system can take, as one with a null character in it, is absent too."""
    try:
        found = stat_or_none(path)
        if found is None:
            return b""
        return path.read_bytes() if stat.S_ISREG(found.st_mode) else None
    except OSError:
        return None
    except ValueError:  # what Python raises for such a path, before it asks the system
        return b""
