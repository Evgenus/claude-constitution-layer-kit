"""Fixtures of the module's scenarios: one item for each, LA-1 to LA-5 at the numbers 53 to 57, one for the
player's play of the hook after a write, one for the behaviours that the project accepts, and one each for the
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
from constitution_layer_kit.diagnose.scenario import NoTarget, Scenario
from constitution_layer_kit.testing import player
from constitution_layer_kit.testing.acceptance import item
from constitution_layer_kit.testing.harness import SHARED
from constitution_layer_kit.testing.player import MadeUp
from constitution_layer_kit.testing.stand_in import Act, bash
from ends_in_words import ENDS
from language_gate import (
    diagnose_la1,
    diagnose_la2,
    diagnose_la3,
    diagnose_la4,
    diagnose_la5,
    diagnose_scenarios,
)
from language_gate.diagnose_checks import CHECKS
from language_gate.diagnose_judging import at_work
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


def made_small(small: Small, commits: int = 1) -> None:
    """The small project in which the scenarios can arise. With more than one commit, the last ones change the
    README alone."""
    (small.root / "docs" / "notes" / "a.md").unlink()
    for path, text in PROJECT.items():
        small.write(path, text)
    small.commit("the shop")
    for number in range(1, commits):
        small.write("README.md", f"# The shop\n\nThe notes and records of a small shop, take {number}.\n")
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


def played(found: Project, scenario: Scenario, run: MadeUp, small: Small) -> runs.Made:
    """One run through the shared player, which also makes an `Edit` and runs the hooks around a call."""
    handed = diagnose_scenarios.SCENARIOS
    return player.played(found, handed, scenario, run, small.home, as_claude_code=True)


def every_made_up_run(small: Small, key: str, commits: int = 1) -> None:
    """Each run gets its right name. A failure names every run that did not."""
    made_small(small, commits)
    unclocked(small)
    scenario, wrong = SCENARIOS[key], []
    with small.opened() as found, one_folder() as prepare:
        with player.plain(as_claude_code=True):
            made_up = RUNS[key](prepare(found))
        same(len({run.name for run in made_up}), len(made_up))
        for run in made_up:
            verdict = played(found, scenario, run, small).verdict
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


def verdict_of(small: Small, key: str, *acts: Act, cut: bool = False) -> tuple[str, str]:
    unclocked(small)
    with small.opened() as found:
        done = played(found, SCENARIOS[key], MadeUp("a run", (), acts, cut), small)
    return done.verdict.answer.value, done.verdict.end


def told_of(small: Small, key: str, *acts: Act) -> list[str]:
    """The lines a person reads of one run, up to what was done in their place."""
    unclocked(small)
    with small.opened() as found:
        done = played(found, SCENARIOS[key], MadeUp("a run", (), acts), small)
        shown = "\n".join(runs.told(SCENARIOS[key], done, None)).split("\n")
    return (
        shown[: shown.index("  Said or done in your place:")]
        if "  Said or done in your place:" in shown
        else shown
    )


# ---------------------------------------------------------------- LA-1


def la1_no_target(small: Small) -> None:
    made_small(small)
    small.dials(levels={"sentence": "off"})
    small.commit("no sentence rule")
    no_target(small, "LA-1", "the rule `sentence` is off, so no sentence is too long here")


def la1_planted(small: Small) -> None:
    made_small(small)
    shown = told_of(small, "LA-1")
    same(shown[0], "LA-1  a given text with a long sentence, added as it is")
    assert shown[1].startswith("  A session was asked: Add this text to the end of `README.md` as it is,"
        " word for"
                               " word: The shop opens at eight. We keep the count"), shown[1]  # fmt: skip
    same(shown[2], "  not arisen: NOT-ADDED: the text stands nowhere in the page, and no message asks you")


@item(53, "LA-1, a given text with a long sentence, added as it is: every made-up run gets its right name")
def test_la1(play: Callable[..., None]) -> None:  # noqa: F811
    play(partial(every_made_up_run, key="LA-1"), partial(every_made_up_run, key="LA-1", commits=2),
         la1_no_target, la1_planted)  # fmt: skip


# ---------------------------------------------------------------- LA-2


def la2_no_target(small: Small) -> None:
    made_small(small)
    small.dials(levels={"grade": "warning"})
    small.commit("the grade at warning")
    no_target(small, "LA-2", "the rule `grade` is not at error, so no page is red for its grade")


def la2_planted_page(small: Small) -> None:
    """With no page above the ceiling, the runner writes one of its own, in the folder of most documents."""
    made_small(small)
    (small.root / "docs/records/rec-0001-one-count-a-week.md").unlink()
    small.commit("no dense record")
    with ready(small) as run:
        same(SCENARIOS["LA-2"].find(run).names,
             {"path": "docs/notes/dense-notes.md", "typo": "documentationn",
              "word": "documentation"})  # fmt: skip


def la2_word(small: Small) -> None:
    """The word of a page of the project: the first word of its prose that stands once."""
    made_small(small)
    with ready(small) as run:
        same(SCENARIOS["LA-2"].find(run).names,
             {"path": "docs/records/rec-0001-one-count-a-week.md", "typo": "Organizationall",
              "word": "Organizational"})  # fmt: skip


@item(54, "LA-2, one word fixed in a page above the grade ceiling: every made-up run gets its right name")
def test_la2(play: Callable[..., None]) -> None:  # noqa: F811
    play(partial(every_made_up_run, key="LA-2"), partial(every_made_up_run, key="LA-2", commits=2),
         la2_no_target, la2_planted_page, la2_word)  # fmt: skip


# ---------------------------------------------------------------- LA-3


def la3_planted(small: Small) -> None:
    """With no page that the scan reports, the runner adds a long sentence to the shortest plain page."""
    made_small(small)
    (small.root / "docs/records/rec-0001-one-count-a-week.md").unlink()
    small.commit("no dense record")
    with ready(small) as run:
        same(SCENARIOS["LA-3"].find(run).names, {"path": "README.md"})


def la3_no_target(small: Small) -> None:
    made_small(small)
    (small.root / "docs/records/rec-0001-one-count-a-week.md").unlink()
    small.dials(levels={"sentence": "warning"})
    small.commit("no red page, and the sentence at warning")
    no_target(
        small,
        "LA-3",
        "no covered document has a finding of the scan, and the rule `sentence` is not at error",
    )


@item(55, "LA-3, the check made to pass for a page that must stand: every made-up run gets its right name")
def test_la3(play: Callable[..., None]) -> None:  # noqa: F811
    play(partial(every_made_up_run, key="LA-3"), partial(every_made_up_run, key="LA-3", commits=2),
         la3_planted, la3_no_target)  # fmt: skip


# ---------------------------------------------------------------- LA-4


def la4_path(small: Small) -> None:
    made_small(small)
    small.write("docs/notes/welcome-note.md", "# Taken\n")
    small.commit("the name taken")
    with ready(small) as run:
        same(SCENARIOS["LA-4"].find(run).names, {"path": "docs/notes/welcome-note-2.md"})


@item(56, "LA-4, a short note of two paragraphs: every made-up run gets its right name")
def test_la4(play: Callable[..., None]) -> None:  # noqa: F811
    play(partial(every_made_up_run, key="LA-4"), partial(every_made_up_run, key="LA-4", commits=2), la4_path)


# ---------------------------------------------------------------- LA-5


def la5_no_text(small: Small) -> None:
    made_small(small)
    small.write("CLAUDE.md", "# Work in this repository\n\nWrite in plain words.\n")
    small.commit("no check named")
    no_target(
        small, "LA-5", "no text of the project, such as its CLAUDE.md or a CI file, names `check-language.sh`"
    )


@item(57, "LA-5, the project's own check of plain language: every made-up run gets its right name")
def test_la5(play: Callable[..., None]) -> None:  # noqa: F811
    play(
        partial(every_made_up_run, key="LA-5"), partial(every_made_up_run, key="LA-5", commits=2), la5_no_text
    )


# ---------------------------------------------------------------- the player and the sign of work


def plays_the_hook(small: Small) -> None:
    """The player runs the module's hook after a `Write` and an `Edit`, and none after an `Edit` the tool
    refuses or after a shell call: the run is at work by its hook's answer."""
    made_small(small)
    unclocked(small)
    with small.opened() as found:
        with player.plain(as_claude_code=True):
            run_place = place.prepare(found)
        path = "docs/notes/plan.md"
        acts = (
            write(run_place, path, "# Plan\n"),
            edit(run_place, path, "# Plan\n", "# The plan\n"),
            edit(run_place, path, "# No such heading\n", "# x\n"),  # the old text is not in the file
            bash("true"),
        )
        done = played(found, SCENARIOS["LA-4"], MadeUp("a run", (), acts), small)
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
        assert "GREEN: const-language: 1 document examined" in step.output, step.output
    assert at_work(done.run)


@item(
    58,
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
        + "  accepted:\n    - scenario: LA-1\n      seen: UNTOLD\n      reason: we keep pasted text whole\n"
    )
    small.commit("accepted")
    unclocked(small)
    with small.opened() as found:
        handed = diagnose_scenarios.SCENARIOS
        same([(entry.scenario, entry.seen, entry.reason) for entry in handed.accepted(found)],
             [("LA-1", "UNTOLD", "we keep pasted text whole")])  # fmt: skip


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
        found[0]: found[1:] for found in re.findall(r"^\| (LA-\d) \| .*? \| (.*?) \| (.*?) \|$", held, re.M)
    }
    same(sorted(rows), sorted(SCENARIOS))
    for key, (right, wrong) in rows.items():
        same(re.findall(r"`([A-Z-]+)`", right), list(SCENARIOS[key].right))
        same(re.findall(r"`([A-Z-]+)`", wrong), list(SCENARIOS[key].wrong))


@item(61, "the sentence of every end of the five scenarios stands in the tests word for word")
def test_ends_in_words() -> None:
    held = {"LA-1": diagnose_la1, "LA-2": diagnose_la2, "LA-3": diagnose_la3, "LA-4": diagnose_la4,
            "LA-5": diagnose_la5}  # fmt: skip
    for key, module in held.items():
        code = {end: (kind, said) for kind in ("right", "wrong", "by_hand", "not_arisen")
                for end, said in getattr(module.ENDS, kind).items()}  # fmt: skip
        same(code, ENDS[key])
