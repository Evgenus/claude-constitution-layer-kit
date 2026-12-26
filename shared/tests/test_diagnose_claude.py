"""The reader of Claude Code's settings and of the hooks of its plugins. The person's home is a made-up one in
each test. Each expected text is typed by hand."""

from __future__ import annotations

import json
import shutil
from collections.abc import Callable, Mapping
from contextlib import AbstractContextManager
from dataclasses import dataclass
from pathlib import Path

import pytest
from constitution_layer_kit.diagnose import claude
from constitution_layer_kit.diagnose.claude import Permissions, Reader, Settings, can_answer, parse
from constitution_layer_kit.diagnose.model import CouldNotRun
from constitution_layer_kit.diagnose.project import Project
from constitution_layer_kit.testing.small_project import Small
from probe import NAME, small_with

SHARED, LOCAL = ".claude/settings.json", ".claude/settings.local.json"
USERS = "the user's settings.json"
HOOK = {"type": "command", "command": "true"}
STOP = "Stop"
READER = Reader("change X1 and X2", (STOP,))
NOTHING = Permissions((), (), (), None, False)


@dataclass
class Case:
    small: Small

    def user(self, text: str) -> None:
        self.at("claude/settings.json", text)

    def at(self, path: str, text: str) -> None:
        """A file of the made-up home."""
        (self.small.home / path).parent.mkdir(parents=True, exist_ok=True)
        (self.small.home / path).write_text(text)

    def opened(self) -> AbstractContextManager[Project]:
        return self.small.opened()

    def refused(self, read: Callable[[Project], object]) -> str:
        with self.opened() as project, pytest.raises(CouldNotRun) as caught:
            read(project)
        return str(caught.value)


@pytest.fixture
def case(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Case:
    return Case(small_with(tmp_path.resolve(), monkeypatch))


# ---------------------------------------------------------------- the three files


def test_no_file_and_an_empty_one(case: Case) -> None:
    case.small.write(SHARED, "")
    case.small.write(LOCAL, '{"permissions": null, "hooks": null, "enabledPlugins": null}')
    with case.opened() as project:
        held = READER.settings(project)
        assert project.limits == []
    assert held == tuple(Settings(name, None, NOTHING, {}, {}) for name in (USERS, SHARED, LOCAL))


def test_what_each_file_says(case: Case) -> None:
    rules = {"allow": ["Bash(a *)", 3], "ask": ["b"], "deny": ["c"], "defaultMode": "plan"}
    case.user('{"permissions": {"denyInsteadOfPrompting": true}}')
    case.small.write_json(
        SHARED, {"permissions": rules, "disableAllHooks": True, "enabledPlugins": {"p@m": True}}
    )
    case.small.write_json(LOCAL, {"permissions": {"denyInsteadOfPrompting": True}, "hooks": {STOP: []}})
    with case.opened() as project:
        user, shared, local = READER.settings(project)
    assert user.permissions == Permissions((), (), (), None, True)
    held = Permissions(("Bash(a *)",), ("b",), ("c",), "plan", False)
    assert shared == Settings(SHARED, True, held, {}, {"p@m": True})
    assert local == Settings(LOCAL, None, NOTHING, {STOP: []}, {})


@pytest.mark.parametrize(
    ("text", "reason"),
    [
        ("{", "Expecting property name enclosed in double quotes: line 1 column 2 (char 1)"),
        ("[" * 100_000, "maximum recursion depth exceeded"),
    ],
)
def test_file_that_is_no_json(case: Case, text: str, reason: str) -> None:
    case.small.write(SHARED, text)
    assert case.refused(READER.settings).startswith(f"{SHARED} cannot be read: {reason}")


@pytest.mark.parametrize(
    ("text", "key"),
    [
        ('{"permissions": []}', "permissions"),
        ('{"permissions": {"allow": "Bash"}}', "allow"),
        ('{"permissions": {"deny": {}}}', "deny"),
        ('{"hooks": []}', "hooks"),
        ('{"hooks": {"Stop": ["true"]}}', "Stop"),
        ('{"hooks": {"Stop": [{"hooks": "true"}]}}', "hooks"),
        ('{"enabledPlugins": ["p@m"]}', "enabledPlugins"),
    ],
)
def test_file_of_another_form(case: Case, text: str, key: str) -> None:
    """It is never read as a setting that is absent."""
    case.user(text)
    assert case.refused(READER.settings) == f"{USERS} holds a `{key}` of another form than Claude Code's"
    case.user("[]")
    assert case.refused(READER.settings) == f"{USERS} holds no JSON object"


def test_event_that_the_module_does_not_name(case: Case) -> None:
    case.small.write(SHARED, '{"hooks": {"Stop": ["true"]}}')
    with case.opened() as project:
        assert len(Reader().settings(project)) == 3


def test_managed_settings(case: Case) -> None:
    case.small.patch.setattr(claude, "MANAGED", (case.small.home / "none", case.small.home))
    said = "Managed settings stand on this machine. They are not read, and they can "
    with case.opened() as project:
        READER.settings(project)
        Reader().settings(project)
        assert project.limits == [f"{said}change X1 and X2.", f"{said}switch hooks off."]


# ---------------------------------------------------------------- what the files say together


def held_by(user: Mapping[str, object], shared: Mapping[str, object], local: Mapping[str, object]) -> object:
    texts = ((USERS, user), (SHARED, shared), (LOCAL, local))
    return tuple(parse(json.dumps(held), name) for name, held in texts)


@pytest.mark.parametrize(
    ("user", "shared", "local", "holds"),
    [
        (None, None, None, None),
        ("plan", None, None, ("plan", USERS)),
        ("plan", "dontAsk", None, ("dontAsk", SHARED)),
        ("plan", "dontAsk", "default", ("default", LOCAL)),
        ("bypassPermissions", None, None, ("bypassPermissions", USERS)),
        ("auto", None, None, ("auto", USERS)),
        # no file of a project can set these two, so a weaker file that sets one still holds
        (None, "bypassPermissions", "auto", None),
        ("dontAsk", "auto", "bypassPermissions", ("dontAsk", USERS)),
        ("plan", 3, "", ("plan", USERS)),
    ],
)
def test_mode_that_holds(user: object, shared: object, local: object, holds: object) -> None:
    files = [{} if mode is None else {"permissions": {"defaultMode": mode}} for mode in (user, shared, local)]
    held = held_by(*files)
    assert isinstance(held, tuple)
    assert claude.mode_of(held) == holds


def test_hooks_that_are_off(case: Case) -> None:
    """The strongest file that names the switch decides."""
    case.user('{"disableAllHooks": true}')
    off = "`disableAllHooks` stands in {}, so no hook runs here"
    assert case.refused(READER.hooks_run) == off.format(USERS)
    case.small.write_json(SHARED, {"disableAllHooks": False})
    with case.opened() as project:
        assert len(READER.hooks_run(project)) == 3
    case.small.write_json(LOCAL, {"disableAllHooks": True})
    assert case.refused(READER.hooks_run) == off.format(LOCAL)


def test_module_that_is_off(case: Case) -> None:
    """One entry of the module that is on is enough, and the strongest file that names an entry decides."""
    own, other = f"{NAME}@m", f"{NAME}@n"
    case.user(json.dumps({"enabledPlugins": {own: True, "p@m": False}}))
    case.small.write_json(SHARED, {"enabledPlugins": {own: False, "p@m": True}})
    said = f"`enabledPlugins` of {SHARED} switches this module off, so its hook does not run here"
    assert case.refused(READER.hooks_run) == said
    with case.opened() as project:
        held = READER.settings(project)
        assert claude.enabled(held) == {own: (False, SHARED), "p@m": (True, SHARED)}
        assert claude.switched_off(held, NAME) == (own, SHARED)
        assert claude.switched_off(held, "p") is None
        assert claude.switched_off(held, "no-such") is None
    case.small.write_json(LOCAL, {"enabledPlugins": {other: True}})
    with case.opened() as project:
        assert claude.switched_off(READER.hooks_run(project), NAME) is None


# ---------------------------------------------------------------- the hooks

CREATE = 'sh "/p/new.sh" --kind note'


@pytest.mark.parametrize(
    ("event", "group", "answers"),
    [
        (STOP, {"hooks": [HOOK]}, True),
        (STOP, {"hooks": []}, False),
        (STOP, {"matcher": "Edit", "hooks": [HOOK]}, True),  # that event has no matcher
        (STOP, {"hooks": [{**HOOK, "async": True}]}, False),
        (STOP, {"hooks": [{**HOOK, "async": True}, HOOK]}, True),
        (STOP, {"hooks": [{**HOOK, "asyncRewake": True}]}, True),  # its exit 2 wakes the session
        (STOP, {"hooks": [{**HOOK, "if": "Bash(sh *)"}]}, False),  # a hook with an `if` never runs there
        ("PreToolUse", {"hooks": [HOOK]}, True),
        ("PreToolUse", {"matcher": "Edit|Write", "hooks": [HOOK]}, False),
        ("PreToolUse", {"matcher": "^B", "hooks": [HOOK]}, True),
        ("PreToolUse", {"matcher": "Bash(", "hooks": [HOOK]}, True),  # no pattern: it may run
        ("PreToolUse", {"hooks": [{**HOOK, "async": True}]}, False),
        ("PreToolUse", {"hooks": [{**HOOK, "asyncRewake": True}]}, False),
        ("PreToolUse", {"hooks": [{**HOOK, "if": "Bash(sh *)"}]}, True),
        ("PreToolUse", {"hooks": [{**HOOK, "if": "Bash(git *)"}]}, False),
        ("PreToolUse", {"hooks": [{**HOOK, "if": "Edit(*.ts)"}]}, False),
        ("PostToolUse", {"hooks": [HOOK]}, False),  # another event than the one asked about
    ],
)
def test_hook_that_can_answer(event: str, group: object, answers: bool) -> None:
    asked = "PreToolUse" if event == "PostToolUse" else event
    assert can_answer({event: [group]}, SHARED, asked, "Bash", [CREATE]) is answers


def test_any_command() -> None:
    """With no command named, a hook whose `if` fits some call may run."""
    held = {"PreToolUse": [{"hooks": [{**HOOK, "if": "Bash(git *)"}]}]}
    assert can_answer(held, SHARED, "PreToolUse", "Bash")


def installed(case: Case, listed: bool = True, record: Mapping[str, object] | None = None) -> None:
    """A plugin `p@m` with a `Stop` hook, in a marketplace of this machine."""
    store, folder = "claude/plugins", case.small.home / "p"
    case.at("p/hooks/hooks.json", json.dumps({"hooks": {STOP: [{"hooks": [HOOK]}]}}))
    entries = [{"name": "p", "source": "./p"}] if listed else []
    case.at(f"{store}/m/.claude-plugin/marketplace.json", json.dumps({"plugins": entries}))
    where = {"installLocation": str(case.small.home / store / "m")}
    case.at(f"{store}/known_marketplaces.json", json.dumps({"m": where}))
    place = {"installPath": str(folder), **(record or {})}
    case.at(f"{store}/installed_plugins.json", json.dumps({"plugins": {"p@m": [place]}}))


def asked_of_the_plugin(case: Case) -> tuple[bool, bool]:
    with case.opened() as project:
        return claude.plugin_can_answer(project, "p@m", STOP)


@pytest.mark.parametrize("listed", [True, False])
def test_plugin(case: Case, listed: bool) -> None:
    installed(case, listed)
    assert asked_of_the_plugin(case) == (True, listed)
    case.at("p/hooks/hooks.json", json.dumps({"hooks": {"PreToolUse": [{"hooks": [HOOK]}]}}))
    assert asked_of_the_plugin(case) == (False, listed)


@pytest.mark.parametrize("place", ["inline", "bare", "file", "entry"])
def test_every_place_a_plugin_keeps_hooks(case: Case, place: str) -> None:
    installed(case)
    hooks = {STOP: [{"hooks": [HOOK]}]}
    case.at("p/hooks/hooks.json", "{}")
    case.at("p/more.json", json.dumps({"hooks": hooks}))
    ways: dict[str, object] = {"inline": {"hooks": hooks}, "bare": hooks, "file": ["./more.json"]}
    if place in ways:
        case.at("p/.claude-plugin/plugin.json", json.dumps({"hooks": ways[place]}))
    else:
        entry = {"plugins": [{"name": "p", "source": "./p", "hooks": hooks}]}
        case.at("claude/plugins/m/.claude-plugin/marketplace.json", json.dumps(entry))
    assert asked_of_the_plugin(case) == (True, True)


def test_plugin_found_by_its_marketplace(case: Case) -> None:
    """A record of another project says nothing of this one. The marketplace, here given as a file, names the
    folder."""
    installed(case, record={"projectPath": "/elsewhere", "installPath": str(case.small.home)})
    market = case.small.home / "claude/plugins/m"
    shutil.copytree(case.small.home / "p", market / "p")
    (market / ".claude-plugin/marketplace.json").rename(market.with_name("dev.json"))
    source = {"source": "file", "path": str(market.with_name("dev.json"))}
    held = {"m": {"installLocation": str(market), "source": source}}
    case.at("claude/plugins/known_marketplaces.json", json.dumps(held))
    assert asked_of_the_plugin(case) == (True, True)


def test_plugin_installed_for_the_main_checkout(case: Case) -> None:
    installed(case, listed=False, record={"projectPath": str(case.small.root)})
    case.small.git("worktree", "add", "-q", str(case.small.home / "tree"))
    case.small.root = case.small.home / "tree"
    assert asked_of_the_plugin(case) == (True, False)


@pytest.mark.parametrize(
    ("path", "text", "reason"),
    [
        ("p/hooks/hooks.json", "[]", "its hooks.json holds no JSON object"),
        ("p/.claude-plugin/plugin.json", "[]", "its plugin.json holds no JSON object"),
        (
            "p/.claude-plugin/plugin.json",
            '{"hooks": [3]}',
            "its plugin.json holds a `hooks` of another form than Claude Code's",
        ),
        ("claude/plugins/installed_plugins.json", "[]", "the list of plugins holds no JSON object"),
        ("claude/plugins/known_marketplaces.json", "[]", "the list of marketplaces holds no JSON object"),
        ("claude/plugins/m/.claude-plugin/marketplace.json", "[]", "its marketplace holds no JSON object"),
        ("claude/plugins/installed_plugins.json", "{}", "no install folder is on record"),
    ],
)
def test_plugin_that_cannot_be_read(case: Case, path: str, text: str, reason: str) -> None:
    installed(case)
    if "plugin.json" in path:
        case.at("p/hooks/hooks.json", "{}")  # else the answer is known before that file is read
    case.at(path, text)
    assert case.refused(lambda project: claude.plugin_can_answer(project, "p@m", STOP)) == reason
