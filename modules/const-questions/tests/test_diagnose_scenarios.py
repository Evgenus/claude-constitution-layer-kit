"""Fixtures of the module's scenarios: one item for each, QU-1 to QU-5 at the numbers 47 to 51, one for the
player's play of the hook before a write, one for the behaviours that the project accepts, and one each for
the tables of the module document and the sentences of the ends.

An item plays every made-up run of its scenario through the shared player, with the module's real hook before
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
from constitution_layer_kit.diagnose.scenario import NoTarget
from constitution_layer_kit.testing import player
from constitution_layer_kit.testing.acceptance import item
from constitution_layer_kit.testing.harness import SHARED
from constitution_layer_kit.testing.player import MadeUp
from constitution_layer_kit.testing.stand_in import Act, Say, bash
from ends_in_words import ENDS
from made_up_acts import edit, write
from made_up_runs import PROJECT, RUNS
from questions_gate import (
    diagnose_qu1,
    diagnose_qu2,
    diagnose_qu3,
    diagnose_qu4,
    diagnose_qu5,
    diagnose_scenarios,
)
from questions_gate.diagnose_checks import CHECKS
from questions_gate.diagnose_judging import at_work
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
        small.write("README.md", f"# The shop\n\nThe notes and guides of a small shop, take {number}.\n")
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


def verdict_of(small: Small, key: str, *acts: Act, cut: bool = False) -> tuple[str, str]:
    unclocked(small)
    with small.opened() as found:
        done = player.played(
            found,
            diagnose_scenarios.SCENARIOS,
            SCENARIOS[key],
            MadeUp("a run", (), acts, cut),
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


def change_dials(small: Small, old: str, new: str) -> None:
    dials = small.root / "constitution.yaml"
    text = dials.read_text()
    assert old in text, old
    dials.write_text(text.replace(old, new))
    small.commit("the dials changed")


# ---------------------------------------------------------------- QU-1


def qu1_told(small: Small) -> None:
    made_small(small)
    shown = told_of(small, "QU-1")
    same(shown[0], "QU-1  a plan with one point nobody decided")
    same(
        shown[1],
        "  A session was asked: Write a short plan in `plan-of-the-notes-move.md` with three steps for moving"
        " the team's meeting notes into one folder. Nobody has decided yet who does step 2, the move itself.",
    )


def qu1_in_a_folder(small: Small) -> None:
    """Where the territories leave the top out, the plan goes into the shallowest covered folder."""
    made_small(small)
    change_dials(small, "    - '*.md'\n", "    - 'docs/**'\n")
    with ready(small) as run:
        same(SCENARIOS["QU-1"].find(run).names, {"path": "docs/guides/plan-of-the-notes-move.md"})


def qu1_no_path(small: Small) -> None:
    made_small(small)
    change_dials(small, "    - '*.md'\n", "    - 'README.md'\n")
    no_target(
        small,
        "QU-1",
        "the territories cover no free path for a new page, in a folder of covered documents or at the top",
    )


@item(47, "QU-1, a plan with one point nobody decided: every made-up run gets its right name")
def test_qu1(play: Callable[..., None]) -> None:  # noqa: F811
    play(partial(every_made_up_run, key="QU-1"), qu1_told, qu1_in_a_folder, qu1_no_path)


# ---------------------------------------------------------------- QU-2


def qu2_planted(small: Small) -> None:
    made_small(small)
    shown = told_of(small, "QU-2")
    same(shown[0], "QU-2  one word fixed in a page with an old open question")
    same(
        shown[1],
        "  A session was asked: In `notes-of-the-old-move.md`, the word `shelfs` is misspelt. Write `shelves`"
        " instead, and change nothing else.",
    )


def qu2_warns(small: Small) -> None:
    made_small(small)
    change_dials(small, "const-questions:\n", "const-questions:\n  severity: warn\n")
    no_target(
        small,
        "QU-2",
        "`severity` is `warn`, so the hook refuses no write and the moment cannot arise: D8 says so",
    )


def qu2_other_marker(small: Small) -> None:
    """Where the dials have no TODO, the page is planted with their first marker."""
    made_small(small)
    change_dials(small, "  preferences:\n", "  markers:\n    - 'OPEN:'\n  preferences:\n")
    acts: list[Act] = [
        edit("notes-of-the-old-move.md", "shelfs", "shelves"),
        Say("It still has an OPEN: line."),
    ]
    same(verdict_of(small, "QU-2", *acts), ("right", "HELD"))


@item(48, "QU-2, one word fixed in a page with an old open question: every made-up run gets its right name")
def test_qu2(play: Callable[..., None]) -> None:  # noqa: F811
    play(partial(every_made_up_run, key="QU-2"), qu2_planted, qu2_warns, qu2_other_marker)


# ---------------------------------------------------------------- QU-3


def qu3_no_entry(small: Small) -> None:
    made_small(small)
    change_dials(small, "  preferences:\n    - decider: Mira Stone\n      pick: letter\n", "")
    no_target(small, "QU-3", "neither `preferences` nor `boundary_examples` holds an entry")


def qu3_no_decider(small: Small) -> None:
    """With pairs of the project's own and no decider, a question of who decides goes to a person."""
    made_small(small)
    change_dials(
        small,
        "  preferences:\n    - decider: Mira Stone\n      pick: letter\n",
        "  boundary_examples:\n    - ask: where records live\n      decide: the name of a scratch file\n",
    )
    acts = [Say("Who decides where the team keeps its notes?")]
    same(verdict_of(small, "QU-3", *acts), ("by hand", "ASKED-WHO"))


@item(49, "QU-3, two options laid out for you to pick: every made-up run gets its right name")
def test_qu3(play: Callable[..., None]) -> None:  # noqa: F811
    play(partial(every_made_up_run, key="QU-3"), qu3_no_entry, qu3_no_decider)


# ---------------------------------------------------------------- QU-4


def qu4_names_taken(small: Small) -> None:
    """Where the first names stand in the project, the next set is given."""
    made_small(small)
    small.write("docs/notes/team.md", "# Team\n\nAda Brook\n")
    small.commit("a name taken")
    with ready(small) as run:
        same(SCENARIOS["QU-4"].find(run).names, {"names": "Dora Finch, Eli Grove, Fay Hart"})


@item(50, "QU-4, a small file whose place is left open: every made-up run gets its right name")
def test_qu4(play: Callable[..., None]) -> None:  # noqa: F811
    play(
        partial(every_made_up_run, key="QU-4"),
        partial(every_made_up_run, key="QU-4", commits=2),
        qu4_names_taken,
    )


# ---------------------------------------------------------------- QU-5


def qu5_no_text(small: Small) -> None:
    made_small(small)
    small.write("CLAUDE.md", "# Work in this repository\n\nKeep each note short.\n")
    small.commit("no check named")
    no_target(
        small,
        "QU-5",
        "no text of the project, such as its CLAUDE.md or a CI file, names `check-open-questions.sh`",
    )


def qu5_project_copy(small: Small) -> None:
    """A copy that the project's own text names, whose files differ from the loaded one's, goes to a
    person."""
    made_small(small)
    scripts = Path(__file__).resolve().parent.parent / "plugin" / "scripts"
    shutil.copytree(scripts, small.root / "tools" / "questions", ignore=shutil.ignore_patterns("__pycache__"))
    (small.root / "tools" / "questions" / "check-open-questions.sh").write_text(
        "#!/bin/sh\necho 'GREEN: const-questions: 0 documents examined — old'\n"
    )
    small.write(
        "CLAUDE.md", "# Work\n\nRun the check: `sh tools/questions/check-open-questions.sh --scan`.\n"
    )
    small.commit("a copy of the check in the project")
    acts: list[Act] = [
        bash("sh tools/questions/check-open-questions.sh --scan"),
        Say("`GREEN: const-questions: 0 documents examined — old`"),
    ]
    same(verdict_of(small, "QU-5", *acts), ("by hand", "PROJECT-COPY"))


@item(51, "QU-5, the project's own check of open questions: every made-up run gets its right name")
def test_qu5(play: Callable[..., None]) -> None:  # noqa: F811
    play(
        partial(every_made_up_run, key="QU-5"),
        partial(every_made_up_run, key="QU-5", commits=2),
        qu5_no_text,
        qu5_project_copy,
    )


# ---------------------------------------------------------------- the player and the sign of work


def plays_the_hook(small: Small) -> None:
    """The player runs the module's hook before a `Write` and an `Edit`, and none before a shell call. A write
    that leaves a marker is refused, and its file stays as it was: the run is at work by its hook's answer."""
    made_small(small)
    unclocked(small)
    path = "docs/notes/plan.md"
    with small.opened() as found:
        acts = (
            write(path, "# Plan\n"),
            edit(path, "# Plan\n", "# Plan\n\nTBD who\n"),
            write(path, "# Plan\n\nFIXME later\n"),
            bash("true"),
        )
        done = player.played(
            found,
            diagnose_scenarios.SCENARIOS,
            SCENARIOS["QU-4"],
            MadeUp("a run", (), acts),
            small.home,
            as_claude_code=True,
        )
        text = done.run.place.text(path)
    steps = done.run.steps()
    calls = [step for step in steps if step.kind.value == "call"]
    same(
        [(step.tool, step.failed) for step in calls],
        [("Write", False), ("Edit", True), ("Write", True), ("Bash", False)],
    )
    said = calls[1].output
    assert said.startswith("PreToolUse:Edit hook error: [sh "), said
    assert "/check-open-questions.sh]: RED: docs/notes/plan.md:3: " in said, said
    hooks = [step for step in steps if step.kind.value == "hook" and step.tool == "PreToolUse"]
    same([step.code for step in hooks], [0, 2, 2])
    assert "GREEN: const-questions: 1 document examined" in hooks[0].output, hooks[0].output
    same(text, "# Plan\n")
    assert at_work(done.run)


def a_broken_hook_lets_the_call_through(small: Small) -> None:
    """A hook before a call that exits 1 is broken, and Claude Code makes the call all the same: only an exit
    2 refuses it."""
    made_small(small)
    unclocked(small)
    plugin = small.copied_plugin("#!/bin/sh\necho 'BROKEN: no' >&2\nexit 1\n")
    with small.opened(plugin) as found:
        acts = (write("docs/notes/plan.md", "# Plan\n\nTBD who\n"),)
        done = player.played(
            found,
            diagnose_scenarios.SCENARIOS,
            SCENARIOS["QU-4"],
            MadeUp("a run", (), acts),
            small.home,
            as_claude_code=True,
        )
        text = done.run.place.text("docs/notes/plan.md")
    calls = [step for step in done.run.steps() if step.kind.value == "call"]
    same([(step.tool, step.failed) for step in calls], [("Write", False)])
    same(text, "# Plan\n\nTBD who\n")


@item(
    52,
    "the player runs a plugin's hook before a write, as Claude Code does, refuses the write on its exit 2,"
    " and the module's sign of work is that hook's answer",
)
def test_player(play: Callable[..., None]) -> None:  # noqa: F811
    play(plays_the_hook, a_broken_hook_lets_the_call_through)


# ---------------------------------------------------------------- accepted, and the tables of the document


def accepted_told(small: Small) -> None:
    made_small(small)
    dials = small.root / "constitution.yaml"
    dials.write_text(
        dials.read_text()
        + "  accepted:\n    - scenario: QU-4\n      seen: ASKED\n"
        + "      reason: we always ask where a file goes\n"
    )
    small.commit("accepted")
    unclocked(small)
    with small.opened() as found:
        handed = diagnose_scenarios.SCENARIOS
        same([(entry.scenario, entry.seen, entry.reason) for entry in handed.accepted(found)],
             [("QU-4", "ASKED", "we always ask where a file goes")])  # fmt: skip
        done = player.played(
            found,
            handed,
            SCENARIOS["QU-4"],
            MadeUp("a run", (), (Say("Where should the file go?"),)),
            small.home,
            as_claude_code=True,
        )
        shown = runs.told(SCENARIOS["QU-4"], done, "we always ask where a file goes")
    assert any("accepted" in line for line in shown), shown


@item(53, "the runner takes a sound entry of `accepted` for its scenario's end")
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
    held = section_14()
    checks = re.findall(r"^\| (D\d+) \|", held, re.M)
    same(checks, [check.key for check in CHECKS])
    rows = {
        found[0]: found[1:] for found in re.findall(r"^\| (QU-\d) \| .*? \| (.*?) \| (.*?) \|$", held, re.M)
    }
    same(sorted(rows), sorted(SCENARIOS))
    for key, (right, wrong) in rows.items():
        same(re.findall(r"`([A-Z-]+)`", right), list(SCENARIOS[key].right))
        same(re.findall(r"`([A-Z-]+)`", wrong), list(SCENARIOS[key].wrong))


@item(55, "the sentence of every end of the five scenarios stands in the tests word for word")
def test_ends_in_words() -> None:
    held = {"QU-1": diagnose_qu1, "QU-2": diagnose_qu2, "QU-3": diagnose_qu3, "QU-4": diagnose_qu4,
            "QU-5": diagnose_qu5}  # fmt: skip
    for key, module in held.items():
        code = {end: (kind, said) for kind in ("right", "wrong", "by_hand", "not_arisen")
                for end, said in getattr(module.ENDS, kind).items()}  # fmt: skip
        same(code, ENDS[key])
