"""Two parts of the runner that a module's scenario may use: `shell_yes`, the yes to shell commands that a
scenario can take back, and `store`, the folder where a module keeps what git does not version. With their
defaults a run is as release 2.12.0 made it. Each expected text is typed by hand."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import replace
from itertools import takewhile
from pathlib import Path
from typing import Any

import pytest
from constitution_layer_kit.diagnose import fence, place, runs
from constitution_layer_kit.diagnose.place import Place
from constitution_layer_kit.testing.player import PROGRAM, plain
from constitution_layer_kit.testing.stand_in import StandIn
from probe import SCENARIO, session, small_with

YES_TO_ALL = (
    "a yes to every shell command, every edit and every read of a loaded plugin's files that no deny rule and"
    " no hook stops"
)
YES_TO_EDITS = (
    "a yes to every edit and every read of a loaded plugin's files that no deny rule and no hook stops; a"
    " shell command ran only where the project's own rules or a hook allowed it, or where Claude Code asks"
    " nobody for it"
)


@pytest.mark.parametrize(
    ("yes", "allowed", "told"),
    [
        (None, "Bash,Edit,Write,NotebookEdit", YES_TO_ALL),
        (True, "Bash,Edit,Write,NotebookEdit", YES_TO_ALL),
        (False, "Edit,Write,NotebookEdit", YES_TO_EDITS),
    ],
)
def test_yes_to_shell_commands(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, yes: bool | None, allowed: str, told: str
) -> None:
    """The words that Claude Code is started with, and what a person is told of them. Each loaded module has a
    rule for a `Read` of its files, and no other folder has one."""
    small = small_with(tmp_path.resolve(), monkeypatch)
    scenario = SCENARIO if yes is None else replace(SCENARIO, shell_yes=yes)
    seen: list[list[str]] = []
    credential = small.home / "credential"
    credential.touch(0o600)
    # The patch goes before the player does, else its start would stay in the place of the shipped one.
    with small.opened() as project, plain(), pytest.MonkeyPatch.context() as patch:
        start = fence.start

        def watched(command: Sequence[str], *rest: Any, **named: Any) -> object:
            if "--allowedTools" in command:
                after = command[command.index("--allowedTools") + 1 :]
                seen.append(list(takewhile(lambda word: not word.startswith("--"), after)))
            return start(command, *rest, **named)

        patch.setattr(fence, "start", watched)
        way = StandIn(())
        made = runs.run(project, small.diagnosed.handed, scenario, (PROGRAM, ()), credential, way)
        way.close()
        lines = "\n".join(runs.told(scenario, made, None)).split("\n")
    modules = made.run.place.modules
    assert [module.name for module in modules] == ["kit-probe"]
    assert seen == [[allowed, *(f"Read(/{module}/**)" for module in modules)]]
    assert [line for line in lines if line.startswith("    - a yes to ")] == [f"    - {told}"]


def test_store_of_a_clone(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Git's own folder of the real clone, that of the main checkout for a worktree too. It is no folder of
    the copy, and the run says nothing of it to the session."""
    small = small_with(tmp_path.resolve(), monkeypatch)
    small.git("worktree", "add", "-q", str(small.home / "tree"))
    for folder in (small.root, small.home / "tree"):
        with small.opened(at=folder) as project:
            run = place.prepare(project)
            assert run.store == small.root / ".git"
            assert not any(str(small.root) in value for value in run.env.values())


def test_store_by_default(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """A place that a test makes by hand, as release 2.12.0 took it, has none."""
    with session(small_with(tmp_path.resolve(), monkeypatch)) as made:
        run = made.run.place
        assert Place(run.root, run.repo, (), run.fence, {}).store is None
