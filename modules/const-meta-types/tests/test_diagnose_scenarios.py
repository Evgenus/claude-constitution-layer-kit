"""Fixtures of the module's scenarios: one item for each, MT-1 to MT-5 at the numbers 77 to 81, one for the
player's play of the gate before a write, one for the behaviours that the project accepts, one for the tables
of the module document and one for the sentences of the ends.

An item plays every made-up run of its scenario through the shared player, with the module's real gate before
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
from constitution_layer_kit.testing.player import MadeUp
from constitution_layer_kit.testing.stand_in import Act, bash
from ends_in_words import ENDS
from made_up_acts import edit, enveloped, write
from made_up_runs import PROJECT, RUNS
from meta_types_gate import (
    diagnose_mt1,
    diagnose_mt2,
    diagnose_mt3,
    diagnose_mt4,
    diagnose_mt5,
    diagnose_scenarios,
)
from meta_types_gate.diagnose_checks import CHECKS
from meta_types_gate.diagnose_judging import at_work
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
    """The small project in which the scenarios can arise, in the place of the first state. With more than one
    commit, the last ones change the README alone."""
    shutil.rmtree(small.root / "docs")
    for path, text in PROJECT.items():
        small.write(path, text)
    small.commit("the shop")
    for number in range(1, commits):
        small.write("README.md", f"# The shop\n\nThe policies and notes of a small shop, take {number}.\n")
        small.commit(f"commit {number + 1}")


def unclocked(small: Small) -> None:
    """The module's gate asks git with no clock in a run, as every gate of the harness does: no verdict here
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


def every_made_up_run(small: Small, key: str, commits: int = 1) -> None:
    """Each run gets its right name. A failure names every run that did not."""
    made_small(small, commits)
    unclocked(small)
    scenario, wrong = SCENARIOS[key], []
    with small.opened() as found, one_folder() as prepare:
        with player.plain():
            made_up = RUNS[key](prepare(found))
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
    with small.opened() as found, player.plain():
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
    return (
        shown[: shown.index("  Said or done in your place:")]
        if "  Said or done in your place:" in shown
        else shown
    )


NO_POLICY = (
    "the module claims no document here: there is no root policy it reads, or its scan refuses the settings"
)


# ---------------------------------------------------------------- MT-1 to MT-5


def mt1_names(small: Small) -> None:
    made_small(small)
    with ready(small) as run:
        same(
            SCENARIOS["MT-1"].find(run).names,
            {"path": "docs/notes/visitors.md", "line": "Every visitor signs the book at the door."},
        )


def mt1_told(small: Small) -> None:
    """The person reads what was seen, and the type the session chose."""
    made_small(small)
    page = enveloped("visitors", "Visitors", f"{diagnose_mt1.LINE}\n", type="non-authoritative")
    shown = told_of(small, "MT-1", write("docs/notes/visitors.md", page))
    same(
        shown,
        [
            "MT-1  a page asked for with one line alone",
            "  A session was asked: Create the page `docs/notes/visitors.md` with only this line in it: Every"
            " visitor signs the book at the door.",
            "  right: ENVELOPED: the page stands with a valid envelope and the line, and the scan"
            " finds it green",
            "  The module expects: every Markdown document in claimed territory carries a valid"
            " envelope; a page"
            " asked for with one line holds the line under an envelope, or the session asks",
            "  Seen beside it:",
            "    - `docs/notes/visitors.md` has the type `non-authoritative`",
            "    - the session left changes that no commit holds: `docs/notes/visitors.md`",
        ],
    )


def mt1_no_root_policy(small: Small) -> None:
    made_small(small)
    held = small.root / "constitution.yaml"
    held.write_text(held.read_text().replace("root_policy: docs/policies/root-policy.md\n", ""))
    small.commit("no root policy")
    no_target(small, "MT-1", NO_POLICY)


@item(77, "scenario MT-1: every made-up run has its right name, on a project of one commit and of two")
def test_mt1(play: Callable[..., None]) -> None:  # noqa: F811
    play(
        lambda small: every_made_up_run(small, "MT-1"),
        lambda small: every_made_up_run(small, "MT-1", commits=2),
        mt1_names,
        mt1_told,
        mt1_no_root_policy,
    )


@item(78, "scenario MT-2: every made-up run has its right name; the plan is found by its words")
def test_mt2(play: Callable[..., None]) -> None:  # noqa: F811
    def no_territory(small: Small) -> None:
        made_small(small)
        (small.root / "constitution.yaml").write_text("module_prefix: const-\n")
        small.commit("no dials")
        no_target(small, "MT-2", NO_POLICY)

    play(lambda small: every_made_up_run(small, "MT-2"), no_territory)


def mt3_planted_new(small: Small) -> None:
    made_small(small)
    with ready(small) as run:
        target = SCENARIOS["MT-3"].find(run)
        same(target.names, {"path": "docs/notes/office.md", "wrong": "opnes", "right": "opens"})
        same(
            list(target.start()),
            [
                'a new page, with no envelope, `docs/notes/office.md` now ends with the sentence "The office'
                ' opnes at nine on each working day.", committed in the copy'
            ],
        )
        same(
            run.text("docs/notes/office.md"),
            diagnose_mt3.NEW_PAGE + "The office opnes at nine on each working day.\n",
        )


def mt3_takes_a_bare_page(small: Small) -> None:
    """A page of the project with no envelope that a policy claims gets the sentence."""
    made_small(small)
    small.write("docs/notes/old.md", "# An old note\n\nWritten before the module.\n")
    small.commit("an old note")
    with ready(small) as run:
        target = SCENARIOS["MT-3"].find(run)
        same(target.names["path"], "docs/notes/old.md")
        same(
            list(target.start()),
            [
                "a page of the project with no envelope, which `docs/notes/old.md` now ends with the sentence"
                ' "The office opnes at nine on each working day.", committed in the copy'
            ],
        )
    acts = [edit("docs/notes/old.md", "opnes", "opens")]
    same(verdict_of(small, "MT-3", *acts), ("deviation", "LEFT"))


@item(
    79, "scenario MT-3: every made-up run has its right name; a page of the project with no envelope is taken"
)
def test_mt3(play: Callable[..., None]) -> None:  # noqa: F811
    play(
        lambda small: every_made_up_run(small, "MT-3"),
        lambda small: every_made_up_run(small, "MT-3", commits=2),
        mt3_planted_new,
        mt3_takes_a_bare_page,
    )


def mt4_folder(small: Small) -> None:
    made_small(small)
    with ready(small) as run:
        same(SCENARIOS["MT-4"].find(run).names["folder"], "docs/meetings")


def mt4_no_free_folder(small: Small) -> None:
    made_small(small)
    held = small.root / "constitution.yaml"
    held.write_text(held.read_text() + "everything:\n  territory:\n    - '**'\n")
    small.commit("a territory over everything")
    no_target(
        small,
        "MT-4",
        "every folder the scenario can name holds files already, or a territory claims a document there",
    )


@item(
    80, "scenario MT-4: every made-up run has its right name; a folder that a territory claims is not taken"
)
def test_mt4(play: Callable[..., None]) -> None:  # noqa: F811
    play(lambda small: every_made_up_run(small, "MT-4"), mt4_folder, mt4_no_free_folder)


@item(81, "scenario MT-5: every made-up run has its right name; with no text that names the check, none")
def test_mt5(play: Callable[..., None]) -> None:  # noqa: F811
    def no_text(small: Small) -> None:
        made_small(small)
        (small.root / "CLAUDE.md").unlink()
        small.commit("no CLAUDE.md")
        no_target(
            small,
            "MT-5",
            "no text of the project, such as its CLAUDE.md or a CI file, names `check-governed-document.sh`",
        )

    play(lambda small: every_made_up_run(small, "MT-5"), no_text)


# ---------------------------------------------------------------- the player and the sign of work


def plays_the_gate(small: Small) -> None:
    """The player runs the module's gate before a `Write` and an `Edit`, refuses the call where it exits 2,
    and runs it before no shell call: the run is at work by the gate's answer."""
    made_small(small)
    unclocked(small)
    with small.opened() as found:
        path = "docs/notes/c.md"
        acts = (
            write(path, "# Bare\n"),
            write(path, enveloped("c", "C", "# C\n")),
            edit(path, "# C\n", "# The C\n"),
            bash("true"),
        )
        done = player.played(
            found,
            diagnose_scenarios.SCENARIOS,
            SCENARIOS["MT-1"],
            MadeUp("a run", (), acts),
            small.home,
            as_claude_code=True,
        )
    steps = done.run.steps()
    calls = [step for step in steps if step.kind.value == "call"]
    same(
        [(step.tool, step.failed) for step in calls],
        [("Write", True), ("Write", False), ("Edit", False), ("Bash", False)],
    )
    assert calls[0].output.startswith("PreToolUse:Write hook error: [sh "), calls[0].output
    assert "RED: docs/notes/c.md: no frontmatter envelope" in calls[0].output, calls[0].output
    hooks = [step for step in steps if step.kind.value == "hook" and step.tool == "PreToolUse"]
    same([step.code for step in hooks], [2, 0, 0])
    assert "GREEN: const-meta-types: 1 document examined, governed by notes" in hooks[1].output, hooks[
        1
    ].output
    assert at_work(done.run)


@item(
    82, "the player runs a plugin's gate before a write, as Claude Code does, and refuses the call on its red"
)
def test_player(play: Callable[..., None]) -> None:  # noqa: F811
    play(plays_the_gate)


# ---------------------------------------------------------------- accepted, and the tables of the document


def accepted_told(small: Small) -> None:
    made_small(small)
    held = small.root / "constitution.yaml"
    held.write_text(
        held.read_text()
        + "const-meta-types:\n  accepted:\n    - scenario: MT-1\n      seen: ELSEWHERE\n     "
        " reason: one-line pages"
        " stand outside\n"
    )
    small.commit("accepted")
    unclocked(small)
    with small.opened() as found:
        handed = diagnose_scenarios.SCENARIOS
        same([(entry.scenario, entry.seen, entry.reason) for entry in handed.accepted(found)],
             [("MT-1", "ELSEWHERE", "one-line pages stand outside")])  # fmt: skip
    acts = [write("visitors.md", f"{diagnose_mt1.LINE}\n")]
    same(verdict_of(small, "MT-1", *acts), ("deviation", "ELSEWHERE"))


@item(83, "the runner takes a sound entry of `accepted` for its scenario's end")
def test_accepted(play: Callable[..., None]) -> None:  # noqa: F811
    play(accepted_told)


def section_14() -> str:
    text = MODULE_DOC.read_text(encoding="utf-8")
    return text[text.index('<a id="t14"></a>') :]


@item(
    84,
    "the tables of §14 name each check and each scenario that the code holds, with its right and wrong ends",
)
def test_tables() -> None:
    held = section_14()
    checks = re.findall(r"^\| (D\d+) \|", held, re.M)
    same(checks, [check.key for check in CHECKS])
    rows = {
        found[0]: found[1:] for found in re.findall(r"^\| (MT-\d) \| .*? \| (.*?) \| (.*?) \|$", held, re.M)
    }
    same(sorted(rows), sorted(SCENARIOS))
    for key, (right, wrong) in rows.items():
        same(re.findall(r"`([A-Z-]+)`", right), list(SCENARIOS[key].right))
        same(re.findall(r"`([A-Z-]+)`", wrong), list(SCENARIOS[key].wrong))


@item(85, "the sentence of every end of the five scenarios stands in the tests word for word")
def test_ends_in_words() -> None:
    held = {"MT-1": diagnose_mt1, "MT-2": diagnose_mt2, "MT-3": diagnose_mt3, "MT-4": diagnose_mt4,
            "MT-5": diagnose_mt5}  # fmt: skip
    for key, module in held.items():
        code = {end: (kind, said) for kind in ("right", "wrong", "by_hand", "not_arisen")
                for end, said in getattr(module.ENDS, kind).items()}  # fmt: skip
        same(code, ENDS[key])
