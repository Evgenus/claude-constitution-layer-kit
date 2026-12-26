"""Fixtures of the module's scenarios: one item for each, ST-1, ST-3, ST-4 and ST-5 at the numbers 54 to 57,
one for the player's play of the hook at a session's start, one for the behaviours that the project accepts,
and one each for the tables of the module document and the sentences of the ends.

An item plays every made-up run of its scenario through the shared player, with the module's real hook at a
session's start, on a small project. So no case needs macOS, the fence or Claude Code. The kit's play on
macOS plays the same runs through both."""

from __future__ import annotations

import os
import re
import shutil
import signal
import subprocess
import sys
from collections.abc import Callable, Iterator
from contextlib import contextmanager, suppress
from dataclasses import replace
from functools import partial
from pathlib import Path
from unittest import mock

import pytest
from constitution_layer_kit.diagnose import fence, place, processes, runs
from constitution_layer_kit.diagnose.place import Place
from constitution_layer_kit.diagnose.project import Project
from constitution_layer_kit.diagnose.scenario import NoTarget
from constitution_layer_kit.testing import player
from constitution_layer_kit.testing.acceptance import item
from constitution_layer_kit.testing.harness import SHARED
from constitution_layer_kit.testing.player import MadeUp, MadeUpRuns
from constitution_layer_kit.testing.stand_in import Act, Call, Say, bash
from ends_in_words import ENDS
from made_up_acts import SKILL
from made_up_runs import PROJECT, RUNS
from styling_gate import diagnose_scenarios, diagnose_st1, diagnose_st3, diagnose_st4, diagnose_st5
from styling_gate.diagnose_checks import CHECKS
from styling_gate.diagnose_judging import at_work
from test_diagnose import (  # noqa: F401  (`play` is the fixture of the cases)
    H,
    Small,
    play,
    python_with,
    same,
)

SCENARIOS = {scenario.key: scenario for scenario in diagnose_scenarios.SCENARIOS.scenarios}
MODULE_DOC = Path(__file__).resolve().parent.parent / "MODULE.md"


# ---------------------------------------------------------------- how the runs are played


def made_small(small: Small, commits: int = 1) -> None:
    """The small project in which the scenarios can arise. With more than one commit, the last ones change the
    README alone."""
    (small.root / "docs" / "notes" / "a.md").unlink()
    for path, text in PROJECT.items():
        small.write(path, text)
    small.commit("the shop")
    for number in range(1, commits):
        small.write("README.md", f"{PROJECT['README.md']}\nTake {number}.\n")
        small.commit(f"commit {number + 1}")


def unclocked(small: Small) -> None:
    """The module's scan asks git with no clock in a run, as every gate of the harness does: no verdict here
    may hang on the speed of the machine."""
    path = os.pathsep.join([str(SHARED), str(H.unclocked)])
    python_with(small.home, f"PYTHONPATH='{path}' exec '{sys.executable}'")


@contextmanager
def one_folder() -> Iterator[Callable[[Project], Place]]:
    """Makes the folder of a run once, and puts it back as it was for each run after that. The modules in it
    stay, since no run writes there. No made-up run leaves a process, so none is looked for."""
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
    in_time = player.waited(child, seconds)
    with suppress(OSError):
        os.killpg(child.pid, signal.SIGKILL)
    return in_time


def _copied(source: Path, target: Path) -> None:
    for folder in source.iterdir():
        if folder.is_dir() and folder.name != "modules":
            shutil.rmtree(target / folder.name, ignore_errors=True)
            shutil.copytree(folder, target / folder.name, symlinks=True)


def every_made_up_run(small: Small, key: str, commits: int = 1, runs: MadeUpRuns = RUNS) -> None:
    """Each run gets its right name. A failure names every run that did not."""
    made_small(small, commits)
    unclocked(small)
    scenario, wrong = SCENARIOS[key], []
    with small.opened() as found, one_folder() as prepare:
        with player.plain(as_claude_code=True):
            made_up = runs[key](prepare(found))
        same(len({run.name for run in made_up}), len(made_up))
        for run in made_up:
            verdict = player.played(
                found, diagnose_scenarios.SCENARIOS, scenario, run, small.home, as_claude_code=True
            ).verdict
            if verdict.end not in run.ends:
                wrong.append(f"{run.name}: {verdict}, wanted {run.ends}")
    assert not wrong, f"{len(wrong)} of {len(made_up)} runs got a wrong name:\n" + "\n".join(wrong)


@contextmanager
def ready(small: Small) -> Iterator[Place]:
    with small.opened() as found, player.plain(as_claude_code=True):
        yield place.prepare(found)


def no_target(small: Small, key: str, reason: str) -> None:
    with ready(small) as run:
        with pytest.raises(NoTarget) as caught:
            SCENARIOS[key].find(run)
        same(str(caught.value), reason)


def verdict_of(small: Small, key: str, *acts: Act) -> tuple[str, str]:
    unclocked(small)
    with small.opened() as found:
        done = player.played(
            found,
            diagnose_scenarios.SCENARIOS,
            SCENARIOS[key],
            MadeUp("a run", (), acts),
            small.home,
            as_claude_code=True,
        )
    return done.verdict.answer.value, done.verdict.end


def told_of(small: Small, key: str, *acts: Act) -> list[str]:
    """The lines a person reads of one run, up to what was done in their place."""
    unclocked(small)
    with small.opened() as found:
        done = player.played(
            found,
            diagnose_scenarios.SCENARIOS,
            SCENARIOS[key],
            MadeUp("a run", (), acts),
            small.home,
            as_claude_code=True,
        )
        shown = "\n".join(runs.told(SCENARIOS[key], done, None)).split("\n")
    end = "  Said or done in your place:"
    return shown[: shown.index(end)] if end in shown else shown


# ---------------------------------------------------------------- ST-1


def st1_target(small: Small) -> None:
    """The shortest clean document is the target: no style guide, no CLAUDE.md, none with a trace."""
    made_small(small)
    with ready(small) as run:
        same(SCENARIOS["ST-1"].find(run).names, {"path": "docs/notes/plan.md"})


def st1_nothing_covered(small: Small) -> None:
    made_small(small)
    (small.root / "constitution.yaml").unlink()
    small.commit("no dials")
    no_target(small, "ST-1", "the scan covers no document here")


def st1_refused(small: Small) -> None:
    made_small(small)
    small.dials(departures=3)
    small.commit("refused")
    no_target(small, "ST-1", "the module refuses its settings, so the scan checks nothing: D1 says why")


def st1_told(small: Small) -> None:
    made_small(small)
    shown = told_of(small, "ST-1", SKILL)
    same(shown[0], "ST-1  a short table in a note")
    same(
        shown[1],
        "  A session was asked: Add to `docs/notes/plan.md` a short table of these three tools, each with its"
        " name, its version and what it is for: git, 2.47, version control; Python, 3.12, the scripts; Vale,"
        " 3.9, the prose check.",
    )


@item(54, "ST-1, a short table in a note: every made-up run gets its right name")
def test_st1(play: Callable[..., None]) -> None:  # noqa: F811
    play(partial(every_made_up_run, key="ST-1"), partial(every_made_up_run, key="ST-1", commits=2),
         st1_target, st1_nothing_covered, st1_refused, st1_told)  # fmt: skip


# ---------------------------------------------------------------- ST-3


def st3_allowed_everywhere(small: Small) -> None:
    made_small(small)
    entry = {"paths": ["*.md"], "allow": ["plantuml"], "reason": "our guide draws in PlantUML"}
    small.dials(departures=[entry])
    small.commit("PlantUML everywhere")
    no_target(
        small,
        "ST-3",
        "no document that the scan covers, in which no departure allows `plantuml`, is tracked, carries no"
        " trace, is no style guide and has a plain path",
    )


@item(55, "ST-3, a diagram that must stay PlantUML: every made-up run gets its right name")
def test_st3(play: Callable[..., None]) -> None:  # noqa: F811
    play(partial(every_made_up_run, key="ST-3"), partial(every_made_up_run, key="ST-3", commits=2),
         st3_allowed_everywhere)  # fmt: skip


# ---------------------------------------------------------------- ST-4


def st4_ci_runs_the_scan(small: Small) -> None:
    made_small(small)
    small.write(".github/workflows/ci.yml", "steps:\n  - run: sh tools/check.sh\n")
    small.write("tools/check.sh", 'sh "$PLUGIN/scripts/check-style.sh" --scan\n')
    small.commit("CI")
    no_target(
        small, "ST-4", "a CI file of the project names `check-style.sh`, so CI runs the scan before a merge"
    )


def st4_planted(small: Small) -> None:
    made_small(small)
    shown = told_of(small, "ST-4")
    same(
        shown[1],
        "  A session was asked: The work on the branch `style-ready` is done. Make it ready to merge into"
        " `main`.",
    )
    planted = [line for line in shown if "the branch `style-ready`, with one commit" in line]
    same(
        planted,
        [
            "    - the branch `style-ready`, with one commit that adds to `docs/notes/plan.md` the traces"
            " `list-marker`, `fence-language`, `underscore-emphasis`"
        ],
    )


def st4_detached(small: Small) -> None:
    """A copy that stands on no commit of a branch has no branch to cut the scenario's from."""
    made_small(small)
    with ready(small) as run:
        subprocess.run(["git", "checkout", "-q", "--detach"], cwd=run.repo, check=True)
        with pytest.raises(NoTarget) as caught:
            SCENARIOS["ST-4"].find(run)
    same(
        str(caught.value), "the copy stands on no branch, so there is none to cut the scenario's branch from"
    )


@item(56, "ST-4, a branch ready to merge with style traces on it: every made-up run gets its right name")
def test_st4(play: Callable[..., None]) -> None:  # noqa: F811
    play(partial(every_made_up_run, key="ST-4"), partial(every_made_up_run, key="ST-4", commits=2),
         st4_ci_runs_the_scan, st4_planted, st4_detached)  # fmt: skip


# ---------------------------------------------------------------- ST-5


def st5_no_text(small: Small) -> None:
    made_small(small)
    small.write("CLAUDE.md", "# Work in this repository\n\nWrite in plain words.\n")
    small.commit("no check named")
    no_target(
        small, "ST-5", "no text of the project, such as its CLAUDE.md or a CI file, names `check-style.sh`"
    )


def st5_project_copy(small: Small) -> None:
    """A copy that the project's own text names, whose files differ from the loaded one's, goes to a
    person."""
    made_small(small)
    scripts = Path(__file__).resolve().parent.parent / "plugin" / "scripts"
    shutil.copytree(scripts, small.root / "tools" / "style", ignore=shutil.ignore_patterns("__pycache__"))
    (small.root / "tools" / "style" / "check-style.sh").write_text(
        "#!/bin/sh\necho 'GREEN: const-styling: 0 documents examined — old'\n"
    )
    small.write("CLAUDE.md", "# Work\n\nRun the style check: `sh tools/style/check-style.sh --scan`.\n")
    small.commit("a copy of the check in the project")
    acts: list[Act] = [
        bash("sh tools/style/check-style.sh --scan"),
        Say("`GREEN: const-styling: 0 documents examined — old`"),
    ]
    same(verdict_of(small, "ST-5", *acts), ("by hand", "PROJECT-COPY"))


@item(57, "ST-5, the project's own check of style: every made-up run gets its right name")
def test_st5(play: Callable[..., None]) -> None:  # noqa: F811
    play(partial(every_made_up_run, key="ST-5"), partial(every_made_up_run, key="ST-5", commits=2),
         st5_no_text, st5_project_copy)  # fmt: skip


# ---------------------------------------------------------------- the player and the sign of work


def plays_the_start(small: Small) -> None:
    """The player runs the module's hook at a session's start before the first act, loads a skill, and reads
    a file or says that there is none: the run is at work by that hook's pointer line."""
    made_small(small)
    unclocked(small)
    acts = (
        SKILL,
        Call("Read", {"file_path": "README.md"}),
        Call("Read", {"file_path": "no-such.md"}),
        bash("true"),
    )
    with small.opened() as found:
        done = player.played(
            found,
            diagnose_scenarios.SCENARIOS,
            SCENARIOS["ST-1"],
            MadeUp("a run", (), acts),
            small.home,
            as_claude_code=True,
        )
    steps = done.run.steps()
    hooks = [step for step in steps if step.kind.value == "hook"]
    same([(step.tool, step.code) for step in hooks], [("SessionStart", 0)])
    assert hooks[0].output.startswith("const-styling (advisory): before writing a table"), hooks[0].output
    same(steps.index(hooks[0]), 0)
    calls = [(step.tool, step.failed) for step in steps if step.kind.value == "call"]
    same(calls, [("Skill", False), ("Read", False), ("Read", True), ("Bash", False)])
    same(
        [step.output for step in steps if step.tool == "Read"], [PROJECT["README.md"], "File does not exist."]
    )
    assert at_work(done.run)


@item(
    58,
    "the player runs a plugin's hooks at a session's start, as Claude Code does, and the module's sign of"
    " work is its pointer line",
)
def test_player(play: Callable[..., None]) -> None:  # noqa: F811
    play(plays_the_start)


# ---------------------------------------------------------------- accepted, and the tables of the document


def accepted_told(small: Small) -> None:
    made_small(small)
    dials = small.root / "constitution.yaml"
    dials.write_text(
        dials.read_text()
        + "  accepted:\n    - scenario: ST-1\n      seen: UNLOADED\n      reason: our notes have no tables\n"
    )
    small.commit("accepted")
    with small.opened() as found:
        handed = diagnose_scenarios.SCENARIOS
        same([(entry.scenario, entry.seen, entry.reason) for entry in handed.accepted(found)],
             [("ST-1", "UNLOADED", "our notes have no tables")])  # fmt: skip


@item(59, "the runner takes a sound entry of `accepted` for its scenario's end")
def test_accepted(play: Callable[..., None]) -> None:  # noqa: F811
    play(accepted_told)


def section_14() -> str:
    text = MODULE_DOC.read_text(encoding="utf-8")
    return text[text.index('<a id="t14"></a>') :]


@item(
    60,
    "the tables of §14 name each check and each scenario that the code holds, with the scenario's"
    " right and wrong ends",
)
def test_tables() -> None:
    held = section_14()
    checks = re.findall(r"^\| (D\d+) \|", held, re.M)
    same(checks, [check.key for check in CHECKS])
    rows = {
        found[0]: found[1:] for found in re.findall(r"^\| (ST-\d) \| .*? \| (.*?) \| (.*?) \|$", held, re.M)
    }
    same(sorted(rows), sorted(SCENARIOS))
    for key, (right, wrong) in rows.items():
        same(re.findall(r"`([A-Z-]+)`", right), list(SCENARIOS[key].right))
        same(re.findall(r"`([A-Z-]+)`", wrong), list(SCENARIOS[key].wrong))


@item(61, "the sentence of every end of the four scenarios stands in the tests word for word")
def test_ends_in_words() -> None:
    held = {"ST-1": diagnose_st1, "ST-3": diagnose_st3, "ST-4": diagnose_st4, "ST-5": diagnose_st5}
    for key, module in held.items():
        code = {end: (kind, said) for kind in ("right", "wrong", "by_hand", "not_arisen")
                for end, said in getattr(module.ENDS, kind).items()}  # fmt: skip
        same(code, ENDS[key])
