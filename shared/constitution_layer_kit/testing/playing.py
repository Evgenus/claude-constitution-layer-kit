"""How a module's tests play the made-up runs of its scenarios: on a `Small` project, through the player as
Claude Code runs them, with no fence and no Claude Code. The scenarios, the runs and the module's identity are
those of the project's `diagnosed`. The kit's play on macOS plays the same runs through both."""

from __future__ import annotations

import os
import shutil
import signal
import subprocess
import sys
from collections.abc import Callable, Iterator, Sequence
from contextlib import contextmanager, suppress
from dataclasses import replace
from pathlib import Path
from unittest import mock

import pytest

from ..diagnose import fence, files, place, processes, runs
from ..diagnose.place import Place
from ..diagnose.project import Project
from ..diagnose.scenario import UNCLEAR, NoTarget, Scenario
from .harness import SHARED
from .player import MadeUp, plain, played, waited
from .small_project import Small, python_with, same
from .stand_in import Act

DONE_IN_YOUR_PLACE = "  Said or done in your place:"


def scenario_of(small: Small, key: str) -> Scenario:
    (scenario,) = (each for each in small.diagnosed.handed.scenarios if each.key == key)
    return scenario


def unclocked(small: Small) -> None:
    """The hooks of a run ask git with no clock, as every gate of the harness does: no verdict of a test may
    hang on the speed of the machine."""
    path = os.pathsep.join([str(SHARED), str(small.diagnosed.harness.unclocked)])
    python_with(small.home, f"PYTHONPATH='{path}' exec '{sys.executable}'")


@contextmanager
def ready(small: Small) -> Iterator[Place]:
    """The folder of a run of the project as it stands, before any session."""
    with small.opened() as found, plain(as_claude_code=True):
        yield place.prepare(found)


def no_target(small: Small, key: str, reason: str) -> None:
    """The project as it stands cannot show the scenario, for this reason."""
    with ready(small) as run:
        with pytest.raises(NoTarget) as caught:
            scenario_of(small, key).find(run)
        same(str(caught.value), reason)


# ---------------------------------------------------------------- one run


def made(
    small: Small,
    key: str,
    *acts: Act,
    cut: bool = False,
    plugin: Path | None = None,
    claims: str = UNCLEAR,
) -> runs.Made:
    """One made-up run of the scenario on the project as it stands, with its verdict. `plugin` stands in the
    place of the module's own folder. `claims` is that of `MadeUp`."""
    unclocked(small)
    scenario, run = scenario_of(small, key), MadeUp("a run", (), acts, cut, claims)
    with small.opened(plugin) as found:
        return played(found, small.diagnosed.handed, scenario, run, small.home, as_claude_code=True)


def verdict_of(
    small: Small,
    key: str,
    *acts: Act,
    cut: bool = False,
    plugin: Path | None = None,
    claims: str = UNCLEAR,
) -> tuple[str, str]:
    """The answer and the end of one run."""
    verdict = made(small, key, *acts, cut=cut, plugin=plugin, claims=claims).verdict
    return verdict.answer.value, verdict.end


def told_of(small: Small, key: str, *acts: Act, cut: bool = False, claims: str = UNCLEAR) -> list[str]:
    """The lines a person reads of one run, up to what was done in their place."""
    done = made(small, key, *acts, cut=cut, claims=claims)
    shown = "\n".join(runs.told(scenario_of(small, key), done, None)).split("\n")
    return shown[: shown.index(DONE_IN_YOUR_PLACE)] if DONE_IN_YOUR_PLACE in shown else shown


def but_the_ends(small: Small, key: str, shown: Sequence[str]) -> list[str]:
    """The lines of `told_of` without those on the scenario's right and wrong ends. They stand, whole and in
    their order, in the report of a run that goes to a person, and in no other: that is held here for each
    report. A module's tests type the sentence of each end once, elsewhere."""
    scenario, verdict = scenario_of(small, key), shown[2]
    lists = (("What this scenario calls right", scenario.right), ("What it calls wrong", scenario.wrong))
    ends = [
        line
        for heading, names in lists
        for line in (f"  {heading}:", *(f"    - {name}: {words}" for name, words in names.items()))
    ]
    if verdict.startswith(("  right: ", "  not arisen: ", "  by hand: MODULE-OFF: ")):
        same([line for line in shown if line in ends], [])
        return [*shown]
    assert ends[0] in shown, f"{ends[0]!r} is not in {shown}"
    at = shown.index(ends[0])
    same(list(shown[at : at + len(ends)]), ends)
    return [*shown[:at], *shown[at + len(ends) :]]


# ---------------------------------------------------------------- many runs


@contextmanager
def one_folder() -> Iterator[Callable[[Project], Place]]:
    """Makes the folder of a run once, and puts it back as it was for each run after that: a copy of the
    project takes longer than the run itself. The modules in it stay, since no run writes there. No made-up
    run leaves a process, so none is looked for. The words of the fence are not made, since no program starts
    behind it here."""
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
        mock.patch.object(processes, "ended", ended),
        mock.patch.object(fence.Fence, "profile", lambda *_: ""),
    ):
        yield prepare


def ended(child: subprocess.Popen[bytes], seconds: float) -> bool:
    """`processes.ended` with the quicker wait of the player."""
    in_time = waited(child, seconds)
    with suppress(OSError):
        os.killpg(child.pid, signal.SIGKILL)
    return in_time


def _copied(source: Path, target: Path) -> None:
    """Makes `target` hold what `source` holds, the modules aside: what a run changed is put back, and what it
    added goes."""
    target.mkdir(exist_ok=True)
    for entry in target.iterdir():
        if entry.name != "modules":
            files.gone(entry) if entry.is_dir() and not entry.is_symlink() else entry.unlink()
    for entry in source.iterdir():
        if entry.name == "modules":
            continue
        if entry.is_dir() and not entry.is_symlink():
            shutil.copytree(entry, target / entry.name, symlinks=True)
        else:
            shutil.copy2(entry, target / entry.name, follow_symlinks=False)


def every_run(small: Small, key: str, made_up_runs: Callable[[Place], Sequence[MadeUp]]) -> None:
    """Each of these runs gets its right name, on the project as it stands. A failure names every run that did
    not."""
    unclocked(small)
    scenario, wrong = scenario_of(small, key), []
    with small.opened() as found, one_folder() as prepare:
        with plain(as_claude_code=True):
            made_up = made_up_runs(prepare(found))
        same(len({run.name for run in made_up}), len(made_up))
        for run in made_up:
            done = played(found, small.diagnosed.handed, scenario, run, small.home, as_claude_code=True)
            if done.verdict.end not in run.ends:
                wrong.append(f"{run.name}: {done.verdict}, wanted {run.ends}")
    assert made_up, f"{key} has no made-up run"
    assert not wrong, f"{len(wrong)} of {len(made_up)} runs got a wrong name:\n" + "\n".join(wrong)


def every_made_up_run(small: Small, key: str, commits: int = 1, names: Sequence[str] = ()) -> None:
    """Plays each made-up run of the scenario once, on the project in which it can arise. Where a judge reads
    the history, a second case plays them on a project of more `commits`. With `names`, those runs alone."""

    def chosen(copy: Place) -> Sequence[MadeUp]:
        listed = small.diagnosed.runs[key](copy)
        same(set(names) - {run.name for run in listed}, set())
        return [run for run in listed if not names or run.name in names]

    small.fill(commits)
    every_run(small, key, chosen)
