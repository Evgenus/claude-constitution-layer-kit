"""A made-up plugin and a small project for the tests of the diagnosis's shared parts. No module of the kit is
needed: the plugin holds the hooks that a test gives it, one skill and nothing else. Its scenario asks for
nothing and is always right, so a test looks at the run itself."""

from __future__ import annotations

import json
from collections.abc import Iterator, Mapping, Sequence
from contextlib import contextmanager
from dataclasses import replace
from pathlib import Path

import pytest
from constitution_layer_kit.diagnose import runs
from constitution_layer_kit.diagnose.place import Place
from constitution_layer_kit.diagnose.scenario import Answer, Scenario, Scenarios, Target, Verdict
from constitution_layer_kit.diagnose.stream import mapping
from constitution_layer_kit.identity import Identity
from constitution_layer_kit.model import KERNEL_KEYS
from constitution_layer_kit.testing import small_project
from constitution_layer_kit.testing.player import MadeUp, MadeUpRuns, played
from constitution_layer_kit.testing.sample import SAMPLE
from constitution_layer_kit.testing.small_project import Diagnosed
from constitution_layer_kit.testing.stand_in import Act

NAME = "kit-probe"
Hooks = Mapping[str, Sequence[tuple[str | None, str]]]  # for each event, a matcher and a line of the shell
NOTE = "one\ntwo\ntwo\n"


def plugin(folder: Path, hooks: Hooks) -> Path:
    """The made-up plugin, with these hooks wired in this order."""
    wired = {
        event: [
            {
                **({} if matcher is None else {"matcher": matcher}),
                "hooks": [{"type": "command", "command": line}],
            }
            for matcher, line in groups
        ]
        for event, groups in hooks.items()
    }
    for path, text in {
        ".claude-plugin/plugin.json": json.dumps({"name": NAME}),
        "hooks/hooks.json": json.dumps({"hooks": wired}),
        "skills/held/SKILL.md": "a skill\n",
        "scripts/diagnose.sh": "echo no entry\n",
    }.items():
        (folder / path).parent.mkdir(parents=True, exist_ok=True)
        (folder / path).write_text(text)
    return folder


def found(_: Place) -> Target:
    right = Verdict(Answer.RIGHT, "PLAYED", "the run came to its end")
    return Target({}, lambda: [], lambda _: right)


SCENARIO = replace(SAMPLE, key="P-1", task="Play.", find=found)


def small_with(
    home: Path,
    patch: pytest.MonkeyPatch,
    hooks: Hooks | None = None,
    made_up: MadeUpRuns | None = None,
    scenario: Scenario = SCENARIO,
) -> small_project.Small:
    """A small project whose sessions load the made-up plugin."""
    gate = Identity(NAME, "diagnose", plugin(home / "given", hooks or {}), "constitution.yaml", KERNEL_KEYS)

    class Small(small_project.Small):
        diagnosed = Diagnosed(
            gate,
            (),
            Scenarios((scenario,), lambda _: True),
            made_up or {},
            {"note.txt": NOTE, "README.md": "R\n"},
        )

    small = Small(home, patch)
    small.fill()
    return small


@contextmanager
def session(small: small_project.Small, *acts: Act, on: bool = True) -> Iterator[runs.Made]:
    """One run of these acts, with its folder still there. `on` is the player's `as_claude_code`."""
    with small.opened() as project:
        handed, run = small.diagnosed.handed, MadeUp("a run", (), acts)
        yield played(project, handed, SCENARIO, run, small.home, **({"as_claude_code": True} if on else {}))


def events(made: runs.Made) -> list[dict[str, object]]:
    """The stream as the player wrote it."""
    lines = made.run.place.root.with_name("events").read_text().splitlines()
    return [mapping(json.loads(line)) for line in lines]


def answers(made: runs.Made, event: str) -> list[str]:
    """What each hook of an event printed, in their order."""
    return [str(each["output"]).strip() for each in events(made) if each.get("hook_event") == event]


def results(made: runs.Made) -> list[tuple[bool, str]]:
    """Whether each call failed, and what the session was told."""
    calls = [step for step in made.run.steps(sub=True) if step.kind == "call"]
    return [(step.failed, step.output) for step in calls]


def denials(made: runs.Made) -> object:
    return events(made)[-1]["permission_denials"]
