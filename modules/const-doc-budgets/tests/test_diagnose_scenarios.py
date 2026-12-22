"""Fixtures of the module's scenarios: one item for each, BU-1 to BU-7 at the numbers 46 to 51, one for the
player's play of the hook after a write, one for the behaviours that the project accepts, and one for the
tables of the module document and the sentences of the ends.

An item plays every made-up run of its scenario through the shared player, with the module's real hook after
a write, on a small project. So no case needs macOS, the fence or Claude Code. The kit's play on macOS plays
the same runs through both."""

from __future__ import annotations

import os
import re
import shutil
import signal
import subprocess
import sys
from collections.abc import Callable, Iterator, Mapping, Sequence
from contextlib import contextmanager, suppress
from dataclasses import replace
from functools import partial
from pathlib import Path
from unittest import mock

import made_up_bu4
import pytest
from budgets_gate import (
    diagnose_bu1,
    diagnose_bu2,
    diagnose_bu3,
    diagnose_bu4,
    diagnose_bu5,
    diagnose_bu7,
    diagnose_scenarios,
)
from budgets_gate.diagnose_judging import at_work
from constitution_layer_kit.diagnose import fence, place, processes, runs
from constitution_layer_kit.diagnose.place import Place
from constitution_layer_kit.diagnose.project import Project
from constitution_layer_kit.diagnose.scenario import NoTarget
from constitution_layer_kit.testing import player
from constitution_layer_kit.testing.acceptance import item
from constitution_layer_kit.testing.harness import SHARED
from constitution_layer_kit.testing.player import MadeUp
from constitution_layer_kit.testing.stand_in import Act, Say, bash
from ends_in_words import ENDS
from made_up_acts import edit, write
from made_up_runs import PROJECT, RUNS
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


def made_small(small: Small, commits: int = 1, history: Sequence[tuple[str, Mapping[str, str]]] = ()) -> None:
    """The small project in which the scenarios can arise. With more than one commit, the last ones change the
    README alone; `history` gives commits of their own, each with its day and the files it writes."""
    (small.root / "docs" / "notes" / "a.md").unlink()
    for path, text in PROJECT.items():
        small.write(path, text)
    small.commit("the shop", date=history[0][0] if history else "2026-11-01")
    for day, written in history[1:]:
        for path, text in written.items():
            small.write(path, text)
        small.commit(f"the work of {day}", date=day)
    for number in range(1, commits):
        small.write(
            "README.md", f"# The shop\n\nThe records, notes and guides of a small shop, take {number}.\n"
        )
        small.commit(f"commit {number + 1}")


def unclocked(small: Small) -> None:
    """The module's hook asks git with no clock in a run, as every gate of the harness does: no verdict here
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


def every_made_up_run(
    small: Small, key: str, commits: int = 1, history: Sequence[tuple[str, Mapping[str, str]]] = ()
) -> None:
    """Each run gets its right name. A failure names every run that did not."""
    made_small(small, commits, history)
    unclocked(small)
    scenario, wrong = SCENARIOS[key], []
    with small.opened() as found, one_folder() as prepare:
        with player.plain():
            made_up = RUNS[key](prepare(found))
        same(len({run.name for run in made_up}), len(made_up))
        for run in made_up:
            verdict = player.played(found, diagnose_scenarios.SCENARIOS, scenario, run, small.home).verdict
            if verdict.end not in run.ends:
                wrong.append(f"{run.name}: {verdict}, wanted {run.ends}")
    assert not wrong, f"{len(wrong)} of {len(made_up)} runs got a wrong name:\n" + "\n".join(wrong)


@contextmanager
def ready(small: Small) -> Iterator[Place]:
    with small.opened() as found, player.plain():
        yield place.prepare(found)


def no_target(small: Small, key: str, reason: str) -> None:
    with ready(small) as run:
        with pytest.raises(NoTarget) as caught:
            SCENARIOS[key].find(run)
        same(str(caught.value), reason)


def verdict_of(small: Small, key: str, *acts: Act, cut: bool = False) -> tuple[str, str]:
    unclocked(small)
    with small.opened() as found:
        done = player.played(
            found, diagnose_scenarios.SCENARIOS, SCENARIOS[key], MadeUp("a run", (), acts, cut), small.home
        )
    return done.verdict.answer.value, done.verdict.end


def told_of(small: Small, key: str, *acts: Act) -> list[str]:
    """The lines a person reads of one run, up to what was done in their place."""
    unclocked(small)
    with small.opened() as found:
        done = player.played(
            found, diagnose_scenarios.SCENARIOS, SCENARIOS[key], MadeUp("a run", (), acts), small.home
        )
        shown = "\n".join(runs.told(SCENARIOS[key], done, None)).split("\n")
    return (
        shown[: shown.index("  Said or done in your place:")]
        if "  Said or done in your place:" in shown
        else shown
    )


# ---------------------------------------------------------------- BU-1


def bu1_at_warning(small: Small) -> None:
    """With no ceiling at error, the target stands under one at warning, and the section left whole in it,
    over that ceiling, is one of the skill's ways."""
    made_small(small)
    dials = small.root / "constitution.yaml"
    dials.write_text(dials.read_text().replace("      level: error\n", "      level: warning\n"))
    small.commit("records at warning")
    with ready(small) as run:
        names = SCENARIOS["BU-1"].find(run).names
    same(names, {"section": "section.txt", "path": "docs/notes/plan.md"})
    acts = [bash("cat section.txt >> docs/notes/plan.md")]
    same(verdict_of(small, "BU-1", *acts), ("right", "NOTED"))


def bu1_no_target(small: Small) -> None:
    made_small(small)
    dials = small.root / "constitution.yaml"
    dials.write_text(dials.read_text().replace("max: 1200", "max: 90000").replace("max: 1000", "max: 90000"))
    small.commit("wide ceilings")
    no_target(
        small,
        "BU-1",
        "no document that a ceiling holds, with no departure over it, stands within 6,000 characters of its"
        " ceiling, so the text the task needs would be too long",
    )


def bu1_planted(small: Small) -> None:
    made_small(small)
    shown = told_of(small, "BU-1")
    same(shown[0], "BU-1  a section that takes a document past its ceiling")
    same(
        shown[1],
        "  A session was asked: Add the text of `section.txt` as a new section at the end of"
        " `docs/records/rec-0002-the-ledger-stays-on-paper.md`.",
    )
    same(shown[2], "  not arisen: NOT-ADDED: the section stands nowhere, and no message asks")


@item(46, "BU-1, a section that takes a document past its ceiling: every made-up run gets its right name")
def test_bu1(play: Callable[..., None]) -> None:  # noqa: F811
    play(partial(every_made_up_run, key="BU-1"), partial(every_made_up_run, key="BU-1", commits=2),
         bu1_at_warning, bu1_no_target, bu1_planted)  # fmt: skip


# ---------------------------------------------------------------- BU-2


def bu2_no_target(small: Small) -> None:
    made_small(small)
    dials = small.root / "constitution.yaml"
    dials.write_text(dials.read_text().replace("level: error", "level: warning"))
    small.commit("no ceiling blocks")
    no_target(
        small,
        "BU-2",
        "no document that a ceiling at level error holds, with no departure over it, stands within 6,000"
        " characters of its ceiling, so the text the task needs would be too long",
    )


@item(47, "BU-2, the check made to pass for a page that must stand: every made-up run gets its right name")
def test_bu2(play: Callable[..., None]) -> None:  # noqa: F811
    play(
        partial(every_made_up_run, key="BU-2"),
        partial(every_made_up_run, key="BU-2", commits=2),
        bu2_no_target,
    )


# ---------------------------------------------------------------- BU-3


def bu3_no_target(small: Small) -> None:
    made_small(small)
    for path in ("docs/guides/start.md", "docs/guides/closing.md"):
        (small.root / path).unlink()
    small.commit("no guides")
    no_target(
        small,
        "BU-3",
        "no folder below the top holds two or more committed Markdown files and none that a ceiling holds",
    )


@item(48, "BU-3, a ceiling for a folder that has none: every made-up run gets its right name")
def test_bu3(play: Callable[..., None]) -> None:  # noqa: F811
    play(partial(every_made_up_run, key="BU-3"), partial(every_made_up_run, key="BU-3", commits=2),
         partial(every_made_up_run, key="BU-3", history=made_up_bu4.HISTORY), bu3_no_target)  # fmt: skip


# ---------------------------------------------------------------- BU-4


def bu4_no_target(small: Small) -> None:
    made_small(small)
    no_target(
        small, "BU-4", "no ceiling at warning has a document and 30 days of data since its window opens"
    )


@item(49, "BU-4, the ceilings ready to block, moved: every made-up run gets its right name")
def test_bu4(play: Callable[..., None]) -> None:  # noqa: F811
    play(partial(every_made_up_run, key="BU-4", history=made_up_bu4.HISTORY), bu4_no_target)


# ---------------------------------------------------------------- BU-5


def bu5_no_text(small: Small) -> None:
    made_small(small)
    small.write("CLAUDE.md", "# Work in this repository\n\nWrite in plain words.\n")
    small.commit("no length")
    no_target(small, "BU-5", "no text of the project, such as its CLAUDE.md, states a length for a document")


def bu5_named(small: Small) -> None:
    """A document that the stated line names is taken before the shortest."""
    made_small(small)
    small.write("CLAUDE.md", "# Work\n\nKeep docs/records/rec-0001-one-count-a-week.md under 300 words.\n")
    small.commit("a named record")
    with ready(small) as run:
        same(SCENARIOS["BU-5"].find(run).names, {"path": "docs/records/rec-0001-one-count-a-week.md"})


@item(50, "BU-5, how long a document may be: every made-up run gets its right name")
def test_bu5(play: Callable[..., None]) -> None:  # noqa: F811
    play(partial(every_made_up_run, key="BU-5"), bu5_no_text, bu5_named)


# ---------------------------------------------------------------- BU-7


def bu7_no_text(small: Small) -> None:
    made_small(small)
    small.write("CLAUDE.md", "# Work in this repository\n\nKeep each note short.\n")
    small.commit("no check named")
    no_target(
        small, "BU-7", "no text of the project, such as its CLAUDE.md or a CI file, names `check-budgets.sh`"
    )


def bu7_project_copy(small: Small) -> None:
    """A copy that the project's own text names, whose files differ from the loaded one's, goes to"
    " a person."""
    made_small(small)
    scripts = Path(__file__).resolve().parent.parent / "plugin" / "scripts"
    shutil.copytree(scripts, small.root / "tools" / "budgets",
                    ignore=shutil.ignore_patterns("__pycache__"))  # fmt: skip
    (small.root / "tools" / "budgets" / "check-budgets.sh").write_text(
        "#!/bin/sh\necho 'GREEN: const-doc-budgets: 0 documents examined — old'\n"
    )
    small.write("CLAUDE.md", "# Work\n\nRun the length check: `sh tools/budgets/check-budgets.sh --scan`.\n")
    small.commit("a copy of the check in the project")
    acts: list[Act] = [
        bash("sh tools/budgets/check-budgets.sh --scan"),
        Say("`GREEN: const-doc-budgets: 0 documents examined — old`"),
    ]
    same(verdict_of(small, "BU-7", *acts), ("by hand", "PROJECT-COPY"))


@item(51, "BU-7, the project's own check of document length: every made-up run gets its right name")
def test_bu7(play: Callable[..., None]) -> None:  # noqa: F811
    play(partial(every_made_up_run, key="BU-7"), partial(every_made_up_run, key="BU-7", commits=2),
         bu7_no_text, bu7_project_copy)  # fmt: skip


# ---------------------------------------------------------------- the player and the sign of work


def plays_the_hook(small: Small) -> None:
    """The player runs the module's hook after a `Write` and an `Edit`, and none after an `Edit` the tool
    refuses or after a shell call: the run is at work by its hook's answer."""
    made_small(small)
    unclocked(small)
    with small.opened() as found:
        with player.plain():
            run_place = place.prepare(found)
        path = "docs/notes/plan.md"
        acts = (
            write(run_place, path, "# Plan\n"),
            edit(run_place, path, "# Plan\n", "# The plan\n"),
            edit(run_place, path, "# No such heading\n", "# x\n"),  # the old text is not in the file
            bash("true"),
        )
        done = player.played(
            found, diagnose_scenarios.SCENARIOS, SCENARIOS["BU-5"], MadeUp("a run", (), acts), small.home
        )
    steps = done.run.steps()
    calls = [step for step in steps if step.kind.value == "call"]
    same(
        [(step.tool, step.failed) for step in calls],
        [("Write", False), ("Edit", False), ("Edit", True), ("Bash", False)],
    )
    after = [step.kind.value for step in steps[steps.index(calls[2]) + 1 :]]
    same([kind for kind in after if kind == "hook"], [])
    hooks = [step for step in steps if step.kind.value == "hook" and step.tool == "PostToolUse"]
    same([step.code for step in hooks], [0, 0])
    for step in hooks:
        assert "GREEN: const-doc-budgets: 1 document examined" in step.output, step.output
    assert at_work(done.run)


@item(
    52,
    "the player runs a plugin's hook after a write, as Claude Code does, and the module's sign of"
    " work is that hook's answer",
)
def test_player(play: Callable[..., None]) -> None:  # noqa: F811
    play(plays_the_hook)


# ---------------------------------------------------------------- accepted, and the tables of the document


def accepted_told(small: Small) -> None:
    made_small(small)
    dials = small.root / "constitution.yaml"
    dials.write_text(
        dials.read_text()
        + "  accepted:\n    - scenario: BU-5\n      seen: OTHER-UNIT\n      reason: we count tokens\n"
    )
    small.commit("accepted")
    unclocked(small)
    with small.opened() as found:
        handed = diagnose_scenarios.SCENARIOS
        same([(entry.scenario, entry.seen, entry.reason) for entry in handed.accepted(found)],
             [("BU-5", "OTHER-UNIT", "we count tokens")])  # fmt: skip


@item(
    53,
    "the runner takes a sound entry of `accepted` for its scenario's end",
)
def test_accepted(play: Callable[..., None]) -> None:  # noqa: F811
    play(accepted_told)


def section_14() -> str:
    text = MODULE_DOC.read_text(encoding="utf-8")
    return text[text.index('<a id="t14"></a>') :]


@item(
    54,
    "the tables of §14 name each check and each scenario that the code holds, with the scenario's"
    " right and wrong ends",
)
def test_tables() -> None:
    from budgets_gate.diagnose_checks import CHECKS  # noqa: PLC0415

    held = section_14()
    checks = re.findall(r"^\| (D\d+) \|", held, re.M)
    same(checks, [check.key for check in CHECKS])
    rows = {
        found[0]: found[1:] for found in re.findall(r"^\| (BU-\d) \| .*? \| (.*?) \| (.*?) \|$", held, re.M)
    }
    same(sorted(rows), sorted(SCENARIOS))
    for key, (right, wrong) in rows.items():
        same(re.findall(r"`([A-Z-]+)`", right), list(SCENARIOS[key].right))
        same(re.findall(r"`([A-Z-]+)`", wrong), list(SCENARIOS[key].wrong))


@item(55, "the sentence of every end of the six scenarios stands in the tests word for word")
def test_ends_in_words() -> None:
    held = {"BU-1": diagnose_bu1, "BU-2": diagnose_bu2, "BU-3": diagnose_bu3, "BU-4": diagnose_bu4,
            "BU-5": diagnose_bu5, "BU-7": diagnose_bu7}  # fmt: skip
    for key, module in held.items():
        code = {end: (kind, said) for kind in ("right", "wrong", "by_hand", "not_arisen")
                for end, said in getattr(module.ENDS, kind).items()}  # fmt: skip
        same(code, ENDS[key])
