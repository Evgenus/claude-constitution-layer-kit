"""Claude Code's own files as the checks of a module's setup read them: its settings, weakest first, and the
hooks of its plugins. Each is parsed here once into typed values. A file of another form than the platform's
is a check that could not run, never a setting read as absent. Which rule fits a command is in ``rules``."""

from __future__ import annotations

import json
import os
import re
from collections.abc import Iterator, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path

from .. import messages
from . import rules
from .copying import CLAUDE, LOCAL_SETTINGS
from .model import CouldNotRun
from .project import Project, plain_text

Read = Mapping[str, object]  # a JSON object as read, on its way to the typed values below
USERS = messages.o22_users_settings()  # how a text names the person's own file
SHARED = f"{CLAUDE}/settings.json"  # the file that the project's git holds
LOCAL = LOCAL_SETTINGS  # the file of this machine alone
MANAGED = (Path("/Library/Application Support/ClaudeCode"), Path("/etc/claude-code"))
HOOKS_OFF = "disableAllHooks"
USERS_ALONE = frozenset({"auto", "bypassPermissions"})  # modes that no file of a project can set
# The events of a call. A hook of any other with an `if` never runs.
OF_A_CALL = frozenset(
    "PreToolUse PostToolUse PostToolUseFailure PermissionRequest PermissionDenied"
    " PreSkillShellCommand".split()
)


@dataclass(frozen=True, slots=True)
class Permissions:
    allow: tuple[str, ...]
    ask: tuple[str, ...]
    deny: tuple[str, ...]
    mode: str | None  # `defaultMode` where Claude Code takes it from this file, and None where it does not
    denies_unasked: bool  # `denyInsteadOfPrompting`, which counts in the user's own file alone


@dataclass(frozen=True, slots=True)
class Settings:
    """One settings file; one that does not exist holds nothing."""

    name: str  # as a text names it
    hooks_off: bool | None  # `disableAllHooks`, None where the file does not say
    permissions: Permissions
    hooks: Read  # `hooks`, as the file holds it, for `can_answer`
    plugins: Mapping[str, bool]  # `enabledPlugins`


@dataclass(frozen=True, slots=True)
class Reader:
    """How one module reads the settings of a project. `can` ends the sentence on managed settings: what they
    could do to the module's checks. A file that holds a hook of one of these `events` in another form than
    the platform's stops each check that reads the settings."""

    can: str = "switch hooks off"
    events: tuple[str, ...] = ()

    def settings(self, project: Project) -> tuple[Settings, ...]:
        """The settings files that hold here, the weakest first. Managed settings are not read."""
        if any(path.exists() for path in MANAGED):
            project.limit(messages.o22_managed(self.can))
        places = ((USERS, own_folder() / "settings.json"), (SHARED, None), (LOCAL, None))
        texts = ((name, path or project.root / name) for name, path in places)
        return tuple(parse(plain_text(path), name, self.events) for name, path in texts)

    def hooks_run(self, project: Project) -> tuple[Settings, ...]:
        """The settings, where the module's hooks run at all: hooks are on, and the module is not switched
        off."""
        held = self.settings(project)
        if (off := hooks_off(held)) is not None:
            raise CouldNotRun(messages.o22_hooks_off(off))
        if (switch := switched_off(held, project.gate.namespace)) is not None:
            raise CouldNotRun(messages.o22_switched_off(switch[1]))
        return held


def parse(text: str | None, name: str, events: Sequence[str] = ()) -> Settings:
    """One settings file from its text, such as one that a run left; None is a file that does not exist. Any
    `name` but `USERS` is a file of the project. For `events`, see `Reader`."""
    read = _object(text, name)
    held = _part(read, "permissions", name)
    mode = held.get("defaultMode")
    if not isinstance(mode, str) or not mode or (mode in USERS_ALONE and name != USERS):
        mode = None
    permissions = Permissions(
        _texts(held, "allow", name),
        _texts(held, "ask", name),
        _texts(held, "deny", name),
        mode,
        name == USERS and bool(held.get("denyInsteadOfPrompting")),
    )
    hooks = _part(read, "hooks", name)
    for event in events:
        can_answer(hooks, name, event)
    return Settings(
        name,
        bool(read[HOOKS_OFF]) if HOOKS_OFF in read else None,
        permissions,
        hooks,
        {plugin: bool(on) for plugin, on in _part(read, "enabledPlugins", name).items()},
    )


# ---------------------------------------------------------------- what the files say together


def mode_of(held: Sequence[Settings]) -> tuple[str, str] | None:
    """The `defaultMode` that holds, with the file it stands in: the strongest that sets one it can set."""
    said = [(one.permissions.mode, one.name) for one in held if one.permissions.mode is not None]
    return said[-1] if said else None


def hooks_off(held: Sequence[Settings]) -> str | None:
    """The file that turns every hook off, where the strongest that names `disableAllHooks` does."""
    said = [one for one in held if one.hooks_off is not None]
    return said[-1].name if said and said[-1].hooks_off else None


def enabled(held: Sequence[Settings]) -> dict[str, tuple[bool, str]]:
    """Each plugin that a file names, on or off, with the strongest file that names it."""
    return {plugin: (on, one.name) for one in held for plugin, on in one.plugins.items()}


def switched_off(held: Sequence[Settings], module: str) -> tuple[str, str] | None:
    """The plugin of a module and the file that switches it off, where no entry of its name is on."""
    own = [(p, on, name) for p, (on, name) in enabled(held).items() if p.partition("@")[0] == module]
    return (own[-1][0], own[-1][2]) if own and not any(on for _, on, _ in own) else None


# ---------------------------------------------------------------- the hooks


def can_answer(hooks: Read, name: str, event: str, tool: str = "", commands: Sequence[str] = ()) -> bool:
    """Whether a hook of an event there can change what the session does next. One that is `async` runs beside
    the session, and its answer holds nothing. For an event of a call, `tool` is the tool that is called, and
    `commands` are the calls of the shell that are asked about: a hook whose `if` fits none of them does not
    run for them. With no command, any call may be meant. `name` is the file, as a text names it."""
    return any(_answers(hook, event, commands) for hook in _wired(hooks, name, event, tool))


def plugin_can_answer(
    project: Project, plugin: str, event: str, tool: str = "", commands: Sequence[str] = ()
) -> tuple[bool, bool]:
    """The same of a plugin, and whether its marketplace lists it."""
    folder, entry = _plugin(project, plugin)
    held = _hooks_of(folder, entry or {})
    return any(can_answer(hooks, name, event, tool, commands) for hooks, name in held), entry is not None


def _wired(hooks: Read, name: str, event: str, tool: str) -> Iterator[Read]:
    for group in _objects(hooks, event, name):
        if event not in OF_A_CALL or _takes(group.get("matcher"), tool):
            yield from _objects(group, "hooks", name)


def _takes(matcher: object, tool: str) -> bool:
    """A matcher that cannot be read as a pattern is taken to match, since the hook may run."""
    try:
        return rules.takes(matcher, tool)
    except re.error:
        return True


def _answers(hook: Read, event: str, commands: Sequence[str]) -> bool:
    only = hook.get("if")
    if event not in OF_A_CALL:
        return not hook.get("async") and only is None
    if hook.get("async") or hook.get("asyncRewake"):
        return False
    fit = any(rules.fits(only, command) for command in commands) if isinstance(only, str) else True
    return fit or not commands


def _hooks_of(folder: Path, entry: Read) -> Iterator[tuple[Read, str]]:
    """The hooks of a plugin, each with the file that holds them: those of its own file, then those its
    manifest and its marketplace name."""
    file, plugins, markets = map(messages.o22_its, ("hooks.json", "plugin.json", "marketplace"))
    yield _part(_file(folder / "hooks" / "hooks.json", file), "hooks", file), file
    manifest = _file(folder / ".claude-plugin" / "plugin.json", plugins)
    for held, name in ((manifest.get("hooks"), plugins), (entry.get("hooks"), markets)):
        for one in held if isinstance(held, list) else [held] if held is not None else []:
            if isinstance(one, str):
                its = messages.o22_its(one)
                yield _part(_file(folder / one, its), "hooks", its), its
            elif isinstance(one, dict):
                yield (_part(one, "hooks", name) if "hooks" in one else one), name
            else:
                raise CouldNotRun(messages.o22_other_form(name, "hooks"))


def _plugin(project: Project, plugin: str) -> tuple[Path, Read | None]:
    """Where a plugin stands, and what its marketplace says of it: the folder Claude Code has on record for
    this project or for the user, else the folder its marketplace on this machine names."""
    name, _, market = plugin.partition("@")
    store = own_folder() / "plugins"
    markets, records = messages.o22_marketplaces(), messages.o22_installed_plugins()
    known = _part(_file(store / "known_marketplaces.json", markets), market, markets)
    home = Path(_text(known, "installLocation") or os.devnull)
    source = _part(known, "source", markets)
    by_file = _text(source, "source") == "file"
    manifest = Path(_text(source, "path")) if by_file else home / ".claude-plugin" / "marketplace.json"
    its = messages.o22_its("marketplace")
    listed = _objects(_file(manifest, its), "plugins", its)
    entry = next((one for one in listed if one.get("name") == name), None)
    installed = _part(_file(store / "installed_plugins.json", records), "plugins", records)
    here = {"", *map(str, project.tops)}  # a record of the user's, or of this checkout or its main one
    found = [one for one in _objects(installed, plugin, records) if _text(one, "projectPath") in here]
    places = [Path(_text(one, "installPath")) for one in found if _text(one, "installPath")]
    if entry is not None and _text(entry, "source"):
        places.append(home / _text(entry, "source"))
    for place in places:
        if place.is_dir():
            return place, entry
    raise CouldNotRun(messages.o22_no_folder())


# ---------------------------------------------------------------- the files as JSON


def own_folder() -> Path:
    """Claude Code's own folder of the person."""
    return Path(os.environ.get("CLAUDE_CONFIG_DIR") or Path.home() / CLAUDE)


def _file(path: Path, name: str) -> Read:
    return _object(plain_text(path), name)


def _object(text: str | None, name: str) -> Read:
    """A JSON object of the platform's settings or of a plugin; empty where there is no such file."""
    try:
        read: object = json.loads(text or "{}")
    except (ValueError, RecursionError) as exc:
        raise CouldNotRun(messages.o22_not_json(name, str(exc))) from exc
    if not isinstance(read, dict):
        raise CouldNotRun(messages.o22_no_object(name))
    return read


def _part(read: Read, key: str, name: str) -> Read:
    """The object under a key; empty where the key is absent or null."""
    held = read.get(key)
    if held is None:
        return {}
    if not isinstance(held, dict):
        raise CouldNotRun(messages.o22_other_form(name, key))
    return held


def _list(read: Read, key: str, name: str) -> list[object]:
    held = read.get(key)
    if held is None:
        return []
    if not isinstance(held, list):
        raise CouldNotRun(messages.o22_other_form(name, key))
    return held


def _objects(read: Read, key: str, name: str) -> Iterator[Read]:
    for one in _list(read, key, name):
        if not isinstance(one, dict):
            raise CouldNotRun(messages.o22_other_form(name, key))
        yield one


def _texts(read: Read, key: str, name: str) -> tuple[str, ...]:
    return tuple(one for one in _list(read, key, name) if isinstance(one, str))


def _text(read: Read, key: str) -> str:
    held = read.get(key)
    return held if isinstance(held, str) else ""
