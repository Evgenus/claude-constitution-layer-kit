"""Claude Code's own files as the checks of the module's setup read them: its settings, weakest first, and
the hooks of its plugins. Each is parsed here once into typed values. A file of another form than the
platform's is a check that could not run, never a setting read as absent."""

from __future__ import annotations

import json
import os
import re
from collections.abc import Iterator, Mapping
from dataclasses import dataclass
from pathlib import Path

from constitution_layer_kit.diagnose.model import CouldNotRun
from constitution_layer_kit.diagnose.project import Project, plain_text

from . import messages

Read = Mapping[str, object]  # a JSON object as read, on its way to the typed values below
CLAUDE = ".claude"  # the platform's folder, in a project and in the user's home
USERS = messages.d0_users_settings()
SHARED = f"{CLAUDE}/settings.json"
LOCAL = f"{CLAUDE}/settings.local.json"
MANAGED = (Path("/Library/Application Support/ClaudeCode"), Path("/etc/claude-code"))
HOOKS_OFF = "disableAllHooks"


@dataclass(frozen=True, slots=True)
class Permissions:
    allow: tuple[str, ...]
    ask: tuple[str, ...]
    deny: tuple[str, ...]
    mode: str | None  # `defaultMode`
    denies_unasked: bool  # `denyInsteadOfPrompting`


@dataclass(frozen=True, slots=True)
class Settings:
    """One settings file; one that does not exist holds nothing."""

    name: str  # as a text names it
    hooks_off: bool | None  # `disableAllHooks`, None where the file does not say
    permissions: Permissions
    holds_a_stop: bool  # a `Stop` hook here can make the session go on
    plugins: Mapping[str, bool]  # `enabledPlugins`


def settings(project: Project) -> tuple[Settings, ...]:
    """The settings files that hold here, the weakest first. Managed settings are not read."""
    if any(path.exists() for path in MANAGED):
        project.limit(messages.d0_managed())
    places = ((USERS, _home() / "settings.json"), (SHARED, None), (LOCAL, None))
    return tuple(_settings(path or project.root / name, name) for name, path in places)


def hooks_run(project: Project) -> tuple[Settings, ...]:
    """The settings, where the module's hook runs at all: hooks are on, and the module is not switched off.
    The strongest file that names a switch decides."""
    held = settings(project)
    said = [one for one in held if one.hooks_off is not None]
    if said and said[-1].hooks_off:
        raise CouldNotRun(messages.d0_hooks_off(said[-1].name))
    own: dict[str, tuple[bool, str]] = {}  # the module's entries, each with the file that decides
    for one in held:
        for plugin, on in one.plugins.items():
            if plugin.partition("@")[0] == project.gate.namespace:
                own[plugin] = on, one.name
    if own and not any(on for on, _ in own.values()):
        raise CouldNotRun(messages.d0_switched_off([name for _, name in own.values()][-1]))
    return held


def plugin_holds_a_stop(project: Project, plugin: str) -> tuple[bool, bool]:
    """Whether a plugin has a `Stop` hook that can make the session go on, and whether its marketplace lists
    it."""
    folder, entry = _plugin(project, plugin)
    return any(_can_go_on(hooks, name) for hooks, name in _hooks_of(folder, entry or {})), entry is not None


def _home() -> Path:
    return Path(os.environ.get("CLAUDE_CONFIG_DIR") or Path.home() / CLAUDE)


def _settings(path: Path, name: str) -> Settings:
    read = _object(path, name)
    rules = _part(read, "permissions", name)
    mode = rules.get("defaultMode")
    return Settings(
        name,
        bool(read[HOOKS_OFF]) if HOOKS_OFF in read else None,
        Permissions(
            _texts(rules, "allow", name),
            _texts(rules, "ask", name),
            _texts(rules, "deny", name),
            mode if isinstance(mode, str) and mode else None,
            bool(rules.get("denyInsteadOfPrompting")),
        ),
        _can_go_on(_part(read, "hooks", name), name),
        {plugin: bool(on) for plugin, on in _part(read, "enabledPlugins", name).items()},
    )


def _object(path: Path, name: str) -> Read:
    """A JSON object of the platform's settings or of a plugin; empty where there is no such file."""
    text = plain_text(path)
    try:
        read: object = json.loads(text or "{}")
    except (ValueError, RecursionError) as exc:
        raise CouldNotRun(messages.d0_not_json(name, str(exc))) from exc
    if not isinstance(read, dict):
        raise CouldNotRun(messages.d0_no_object(name))
    return read


def _part(read: Read, key: str, name: str) -> Read:
    """The object under a key; empty where the key is absent or null."""
    held = read.get(key)
    if held is None:
        return {}
    if not isinstance(held, dict):
        raise CouldNotRun(messages.d0_other_form(name, key))
    return held


def _list(read: Read, key: str, name: str) -> list[object]:
    held = read.get(key)
    if held is None:
        return []
    if not isinstance(held, list):
        raise CouldNotRun(messages.d0_other_form(name, key))
    return held


def _objects(read: Read, key: str, name: str) -> Iterator[Read]:
    for one in _list(read, key, name):
        if not isinstance(one, dict):
            raise CouldNotRun(messages.d0_other_form(name, key))
        yield one


def _texts(read: Read, key: str, name: str) -> tuple[str, ...]:
    return tuple(one for one in _list(read, key, name) if isinstance(one, str))


def _text(read: Read, key: str) -> str:
    held = read.get(key)
    return held if isinstance(held, str) else ""


def _can_go_on(hooks: Read, name: str) -> bool:
    """Whether a `Stop` hook there can make the session go on. One that is `async` runs beside the session,
    and its answer holds nothing."""
    groups = _objects(hooks, "Stop", name)
    return any(not hook.get("async") for group in groups for hook in _objects(group, "hooks", name))


def _hooks_of(folder: Path, entry: Read) -> Iterator[tuple[Read, str]]:
    """The hooks of a plugin, each with the file that holds them: those of its own file, then those its
    manifest and its marketplace name."""
    file, plugins, markets = map(messages.d0_its, ("hooks.json", "plugin.json", "marketplace"))
    yield _part(_object(folder / "hooks" / "hooks.json", file), "hooks", file), file
    manifest = _object(folder / ".claude-plugin" / "plugin.json", plugins)
    for held, name in ((manifest.get("hooks"), plugins), (entry.get("hooks"), markets)):
        for one in held if isinstance(held, list) else [held] if held is not None else []:
            if isinstance(one, str):
                its = messages.d0_its(one)
                yield _part(_object(folder / one, its), "hooks", its), its
            elif isinstance(one, dict):
                yield (_part(one, "hooks", name) if "hooks" in one else one), name
            else:
                raise CouldNotRun(messages.d0_other_form(name, "hooks"))


def _plugin(project: Project, plugin: str) -> tuple[Path, Read | None]:
    """Where a plugin stands, and what its marketplace says of it: the folder Claude Code has on record for
    this project or for the user, else the folder its marketplace on this machine names."""
    name, _, market = plugin.partition("@")
    store = _home() / "plugins"
    markets, records = messages.d0_marketplaces(), messages.d0_installed_plugins()
    known = _part(_object(store / "known_marketplaces.json", markets), market, markets)
    home = Path(_text(known, "installLocation") or os.devnull)
    source = _part(known, "source", markets)
    by_file = _text(source, "source") == "file"
    manifest = Path(_text(source, "path")) if by_file else home / ".claude-plugin" / "marketplace.json"
    its = messages.d0_its("marketplace")
    listed = _objects(_object(manifest, its), "plugins", its)
    entry = next((one for one in listed if one.get("name") == name), None)
    installed = _part(_object(store / "installed_plugins.json", records), "plugins", records)
    here = {"", *map(str, project.tops)}  # a record of the user's, or of this checkout or its main one
    found = [one for one in _objects(installed, plugin, records) if _text(one, "projectPath") in here]
    places = [Path(_text(one, "installPath")) for one in found if _text(one, "installPath")]
    if entry is not None and _text(entry, "source"):
        places.append(home / _text(entry, "source"))
    for place in places:
        if place.is_dir():
            return place, entry
    raise CouldNotRun(messages.d15_no_folder())


# ---------------------------------------------------------------- permission rules


def fits(rule: str, command: str) -> bool:
    """Whether a permission rule for the Bash tool fits a command: `*` is any text, `:*` at the end is ` *`,
    and a ` *` at the end also fits the command with nothing after it."""
    if rule in ("Bash", "Bash(*)"):
        return True
    if not rule.startswith("Bash(") or not rule.endswith(")"):
        return False
    words = re.sub(r":\*$", " *", rule[5:-1])
    tail = "(?: .*)?" if words.endswith(" *") else ""
    body = words.removesuffix(" *") if tail else words
    return re.fullmatch(".*".join(map(re.escape, body.split("*"))) + tail, command, re.DOTALL) is not None
