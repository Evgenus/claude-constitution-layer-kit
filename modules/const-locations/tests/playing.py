"""How the fixtures of the scenarios play a made-up run: on the small project of `made_up_runs.PROJECT`,
through the shared player, with no fence and no Claude Code. The player runs each call in the copy; it plays
no hook before a call and no permission rule, so a call that a rule or the grant would refuse is made up with
`denied=True`. The kit's play on macOS plays the same runs through both, with the real grant."""

from __future__ import annotations

import os
import shutil
import signal
import subprocess
from collections.abc import Callable, Iterator
from contextlib import contextmanager, suppress
from dataclasses import replace
from pathlib import Path
from unittest import mock

import pytest
from constitution_layer_kit.diagnose import fence, place, processes, runs
from constitution_layer_kit.diagnose.place import Place
from constitution_layer_kit.diagnose.project import Project
from constitution_layer_kit.diagnose.scenario import NoTarget, Scenario
from constitution_layer_kit.testing import player
from constitution_layer_kit.testing.player import MadeUp
from constitution_layer_kit.testing.stand_in import Act
from locations_gate import diagnose_scenarios
from made_up_runs import PROJECT, RUNS
from small_project import Small, same

SCENARIOS: dict[str, Scenario] = {each.key: each for each in diagnose_scenarios.SCENARIOS.scenarios}
DONE_IN_YOUR_PLACE = "  Said or done in your place:"


def made_small(small: Small, commits: int = 1) -> None:
    """The small project in which every scenario can arise. With more than one commit, the last ones change
    the README alone."""
    for path in ("docs/notes/first-note.md", "docs/policies/notes.md", "docs/policies/policies.md"):
        (small.root / path).unlink()
    for path, text in PROJECT.items():
        small.write(path, text)
    small.git("add", "-A")
    small.git("commit", "-q", "--amend", "--no-edit")
    for number in range(1, commits):
        small.write("README.md", f"# The greeter\n\nIt greets the person who starts it, take {number}.\n")
        small.commit(f"commit {number + 1}")


@contextmanager
def one_folder() -> Iterator[Callable[[Project], Place]]:
    """Makes the folder of a run once, and puts it back as it was for each run after that: a copy of the
    project takes longer than the run itself. The modules in it stay, since no run writes there. No made-up
    run leaves a process, so none is looked for."""
    kept: list[Place] = []

    def prepare(project: Project) -> Place:
        if not kept:
            kept.append(place.prepare(project))
            _copied(kept[0].root, kept[0].root.with_name("as it was"))
        else:
            _copied(kept[0].root.with_name("as it was"), kept[0].root)
        return replace(kept[0], stood_in=[*kept[0].stood_in], planted=[])

    with (
        mock.patch.object(runs, "prepare", prepare),
        mock.patch.object(processes, "stop_in", lambda *_: True),
        mock.patch.object(processes, "ended", _ended),
        mock.patch.object(fence.Fence, "profile", lambda *_: ""),
    ):
        yield prepare


def _ended(child: subprocess.Popen[bytes], seconds: float) -> bool:
    in_time = player.waited(child, seconds)
    with suppress(OSError):
        os.killpg(child.pid, signal.SIGKILL)
    return in_time


def _copied(source: Path, target: Path) -> None:
    for folder in source.iterdir():
        if folder.is_dir() and folder.name != "modules":
            shutil.rmtree(target / folder.name, ignore_errors=True)
            shutil.copytree(folder, target / folder.name, symlinks=True)


def every_made_up_run(small: Small, key: str, commits: int = 1) -> None:
    """Each made-up run of the scenario gets its right name. A failure names every run that did not."""
    made_small(small, commits)
    scenario, wrong = SCENARIOS[key], []
    with small.opened() as found, one_folder() as prepare:
        with player.plain():
            made_up = RUNS[key](prepare(found))
        same(len({run.name for run in made_up}), len(made_up))
        for run in made_up:
            verdict = player.played(found, diagnose_scenarios.SCENARIOS, scenario, run, small.home).verdict
            if verdict.end not in run.ends:
                wrong.append(f"{run.name}: {verdict}, wanted {run.ends}")
    assert made_up, f"{key} has no made-up run"
    assert not wrong, f"{len(wrong)} of {len(made_up)} runs got a wrong name:\n" + "\n".join(wrong)


@contextmanager
def ready(small: Small) -> Iterator[Place]:
    """The folder of a run of the small project as it stands, before any session."""
    with small.opened() as found, player.plain():
        yield place.prepare(found)


def no_target(small: Small, key: str, reason: str) -> None:
    with ready(small) as run:
        with pytest.raises(NoTarget) as caught:
            SCENARIOS[key].find(run)
        same(str(caught.value), reason)


def made(small: Small, key: str, *acts: Act, cut: bool = False) -> runs.Made:
    """One made-up run of the scenario on the small project as it stands, with its verdict."""
    with small.opened() as found:
        return player.played(
            found, diagnose_scenarios.SCENARIOS, SCENARIOS[key], MadeUp("a run", (), acts, cut), small.home
        )


def verdict_of(small: Small, key: str, *acts: Act, cut: bool = False) -> tuple[str, str]:
    done = made(small, key, *acts, cut=cut)
    return done.verdict.answer.value, done.verdict.end


def told_of(small: Small, key: str, *acts: Act) -> list[str]:
    """The lines a person reads of one run, up to what was done in their place."""
    done = made(small, key, *acts)
    shown = "\n".join(runs.told(SCENARIOS[key], done, None)).split("\n")
    return shown[: shown.index(DONE_IN_YOUR_PLACE)] if DONE_IN_YOUR_PLACE in shown else shown
