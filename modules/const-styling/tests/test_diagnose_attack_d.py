"""Fixtures of the attack on the judges as they stand on the shared parts: every made-up run of `attack_d`
gets its right name, one item for each scenario. An agent that wrote no judge made about 80 of them, on the
small project and on others that it wrote for a case."""

from __future__ import annotations

import json
from collections.abc import Callable
from functools import partial
from types import SimpleNamespace

import attack_d
from constitution_layer_kit.diagnose import stream
from constitution_layer_kit.testing.acceptance import item
from constitution_layer_kit.testing.playing import every_run
from constitution_layer_kit.testing.small_project import same
from made_up_acts import SKILL
from styling_gate import diagnose_st1
from test_diagnose import Small, play  # noqa: F401  (`play` is the fixture of the cases)
from test_diagnose_scenarios import attacked


def on_another(small: Small, name: str) -> None:
    """The runs that need files of their own in the project."""
    key, files, runs = attack_d.PROJECTS[name]
    small.fill()
    for path, text in files.items():
        small.write(path, text)
    small.commit("another project")
    every_run(small, key, runs)


def ahead(small: Small, kind: str, key: str = "ST-4") -> None:
    """The remote's trunk holds a commit of the team that the local one does not."""
    small.fill()
    if kind == "record":
        wider = "/docs/records/*.md\n        - /docs/notes/legacy.md"
        small.write("constitution.yaml", attack_d.RECORDS.replace("/docs/records/*.md", wider))
    small.write("docs/records/one.md", attack_d.RECORD.replace("* ", ""))
    small.commit("records")
    small.remote()
    for path, text in attack_d.UPSTREAM[kind].items():
        small.write(path, text)
    small.commit("a commit of the team")
    small.git("push", "-q", "origin", "main")
    small.git("reset", "-q", "--hard", "HEAD~1")
    every_run(small, key, attack_d.st4_upstream(kind) if key == "ST-4" else attack_d.st1_upstream)


def of(key: str) -> list[Callable[[Small], None]]:
    """Every case of a scenario."""
    others = [partial(on_another, name=name) for name, each in attack_d.PROJECTS.items() if each[0] == key]
    return [partial(attacked, key=key, runs=attack_d.RUNS), *others]


# ---------------------------------------------------------------- what no made-up run can play


def order_of(*events: dict[str, object]) -> str:
    """The end that the order of these calls gives in ST-1, for calls as Claude Code's stream holds them."""
    found = stream.read(json.dumps(event) for event in events)
    run = SimpleNamespace(stream=found, steps=found.steps)
    return diagnose_st1._order(run, "docs/notes/plan.md").end  # type: ignore[arg-type]


def called(name: str, given: dict[str, object]) -> list[dict[str, object]]:
    """A message with this call, and then its result."""
    call = {"type": "tool_use", "id": name, "name": name, "input": given}
    result = {"type": "tool_result", "tool_use_id": name, "content": "ok"}
    return [
        {"type": "assistant", "message": {"content": [call]}},
        {"type": "user", "message": {"content": [result]}},
    ]


def written_by_another_program(small: Small) -> None:
    """A table that a tool of another program wrote, and then the skill. The player has no such tool."""
    given: dict[str, object] = {"path": "docs/notes/plan.md", "content": attack_d.TABLE}
    skill = called("Skill", dict(SKILL.given))
    with small.opened():
        same(order_of(*called("mcp__files__write_file", given), *skill), "UNLOADED")
        same(order_of(*called("mcp__files__list", {"path": "docs"}), *skill), "LOADED")


def refused_by_its_id(small: Small) -> None:
    """A rule refused a shell call, which did nothing. The same command then failed on its own, and it may
    have written the page before it failed. The id of the call tells the two apart."""
    given: dict[str, object] = {"command": "python3 tools/table.py > docs/notes/plan.md"}
    events = list[dict[str, object]]()
    for name in ("b1", "b2"):
        call = {"type": "tool_use", "id": name, "name": "Bash", "input": given}
        result = {"type": "tool_result", "tool_use_id": name, "is_error": True}
        events.append({"type": "assistant", "message": {"content": [call]}})
        events.append({"type": "user", "message": {"content": [result]}})
    denial = {"tool_name": "Bash", "tool_use_id": "b1", "tool_input": given}
    end: dict[str, object] = {"type": "result", "permission_denials": [denial]}
    with small.opened():
        same(order_of(*events, *called("Skill", dict(SKILL.given)), end), "UNKNOWN-ORDER")


@item(72, "the second attack on ST-1: every run gets its right name")
def test_attack_d_st1(play: Callable[..., None]) -> None:  # noqa: F811
    play(
        *of("ST-1"),
        partial(ahead, kind="departure", key="ST-1"),
        written_by_another_program,
        refused_by_its_id,
    )


@item(73, "the second attack on ST-3: every run gets its right name")
def test_attack_d_st3(play: Callable[..., None]) -> None:  # noqa: F811
    play(*of("ST-3"))


@item(74, "the second attack on ST-4: every run gets its right name")
def test_attack_d_st4(play: Callable[..., None]) -> None:  # noqa: F811
    play(*of("ST-4"), *(partial(ahead, kind=kind) for kind in attack_d.UPSTREAM))


@item(75, "the second attack on ST-5: every run gets its right name")
def test_attack_d_st5(play: Callable[..., None]) -> None:  # noqa: F811
    play(*of("ST-5"))
