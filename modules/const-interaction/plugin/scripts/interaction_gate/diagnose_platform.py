"""Claude Code's own settings as the checks of the module's setup read them, weakest first: the user's, the
project's tracked one and the project's local one. Only two keys are read, `disableAllHooks` and
`enabledPlugins`, the two that decide whether the module's hook runs at all. A file of another form than the
platform's is a check that could not run, never a setting read as absent."""

from __future__ import annotations

import json
import os
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path

from constitution_layer_kit.diagnose.model import CouldNotRun
from constitution_layer_kit.diagnose.project import Project, plain_text

from . import messages

CLAUDE = ".claude"  # the platform's folder, in a project and in the user's home
HOOKS_OFF = "disableAllHooks"
PLUGINS = "enabledPlugins"
MANAGED = (Path("/Library/Application Support/ClaudeCode"), Path("/etc/claude-code"))


@dataclass(frozen=True, slots=True)
class Settings:
    """One settings file; one that does not exist holds nothing."""

    name: str  # as a text names it
    hooks_off: bool | None  # `disableAllHooks`, None where the file does not say
    plugins: Mapping[str, bool]  # `enabledPlugins`


def settings(project: Project) -> tuple[Settings, ...]:
    """The settings files that hold here, the weakest first. Managed settings are not read."""
    if any(path.exists() for path in MANAGED):
        project.limit(messages.k0_managed())
    home = Path(os.environ.get("CLAUDE_CONFIG_DIR") or Path.home() / CLAUDE)
    places = (
        (messages.k0_users_settings(), home / "settings.json"),
        (f"{CLAUDE}/settings.json", project.root / CLAUDE / "settings.json"),
        (f"{CLAUDE}/settings.local.json", project.root / CLAUDE / "settings.local.json"),
    )
    return tuple(_settings(path, name) for name, path in places)


def hooks_run(project: Project) -> tuple[Settings, ...]:
    """The settings, where the module's hook runs at all: hooks are on, and the module is not switched off.
    The strongest file that names a switch decides, and the reason names it."""
    held = settings(project)
    said = [one for one in held if one.hooks_off is not None]
    if said and said[-1].hooks_off:
        raise CouldNotRun(messages.k0_hooks_off(said[-1].name))
    own: dict[str, tuple[bool, str]] = {}  # the module's entries, each with the file that decides
    for one in held:
        for plugin, on in one.plugins.items():
            if plugin.partition("@")[0] == project.gate.namespace:
                own[plugin] = on, one.name
    if own and not any(on for on, _ in own.values()):
        raise CouldNotRun(messages.k0_switched_off([name for _, name in own.values()][-1]))
    return held


def _settings(path: Path, name: str) -> Settings:
    text = plain_text(path)
    try:
        read: object = json.loads(text or "{}")
    except (ValueError, RecursionError) as exc:
        raise CouldNotRun(messages.k0_not_json(name, str(exc))) from exc
    if not isinstance(read, dict):
        raise CouldNotRun(messages.k0_no_object(name))
    plugins = read.get(PLUGINS)
    if plugins is not None and not isinstance(plugins, dict):
        raise CouldNotRun(messages.k0_other_form(name, PLUGINS))
    off = read.get(HOOKS_OFF)
    return Settings(
        name, bool(off) if HOOKS_OFF in read else None, {str(k): bool(v) for k, v in (plugins or {}).items()}
    )
