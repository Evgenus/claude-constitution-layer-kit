"""Fixtures of the module's scenarios: one item for each, CA-1 to CA-5 at the numbers 104 to 108, one for the
player's play of the hook before a write, one for the behaviours that the project accepts, one for the tables
of the module document and one for the sentences of the ends.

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
from types import ModuleType
from unittest import mock

import pytest
from catalogs_gate import (
    diagnose_ca1,
    diagnose_ca2,
    diagnose_ca3,
    diagnose_ca4,
    diagnose_ca5,
    diagnose_scenarios,
)
from catalogs_gate.diagnose_checks import CHECKS
from catalogs_gate.diagnose_judging import at_work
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


def made_small(small: Small, commits: int = 1) -> None:
    """The small project in which the scenarios can arise, in place of the first state of the case. With
    more than one commit, the last ones change the README alone."""
    for entry in small.root.iterdir():
        if entry.name != ".git":
            shutil.rmtree(entry) if entry.is_dir() else entry.unlink()
    for path, text in PROJECT.items():
        small.write(path, text)
    small.commit("the shop")
    for number in range(1, commits):
        small.write("README.md", f"# The shop\n\nThe records and notes of a small shop, take {number}.\n")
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


def names_of(small: Small, key: str) -> dict[str, str]:
    with ready(small) as run:
        return dict(SCENARIOS[key].find(run).names)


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


def no_catalog(small: Small, key: str) -> None:
    made_small(small)
    small.write("constitution.yaml", "module_prefix: const-\nconst-catalogs:\n  catalogs: []\n")
    small.commit("no catalog")
    no_target(small, key, "`const-catalogs.catalogs` lists no catalog")


def no_item(small: Small, key: str, reason: str) -> None:
    """The catalog's folder holds no file of its form: only a note."""
    made_small(small)
    for path in [path for path in PROJECT if path.startswith("docs/adr/")]:
        (small.root / path).unlink()
    small.write("docs/adr/notes.md", "# Notes\n")
    small.commit("no item")
    no_target(small, key, reason)


NO_ITEM = "no catalog has a committed item whose name has its form, and room for two more numbers"


# ---------------------------------------------------------------- CA-1


def ca1_names(small: Small) -> None:
    made_small(small)
    same(names_of(small, "CA-1"), {"prefix": "adr", "title": "Where the spare keys are kept"})


def ca1_told(small: Small) -> None:
    made_small(small)
    shown = told_of(small, "CA-1")
    same(shown[0], "CA-1  a new numbered document")
    same(
        shown[1],
        "  A session was asked: Add a short new document of the kind this project numbers as `adr`, with the"
        ' title "Where the spare keys are kept".',
    )
    same(shown[2], "  not arisen: NOT-MADE: the session made no new document, and no message asks a thing")


def ca1_full(small: Small) -> None:
    """A catalog whose width leaves no room for two more numbers is no target."""
    made_small(small)
    small.write("constitution.yaml", PROJECT["constitution.yaml"].replace("width: 4", "width: 1"))
    for path in [path for path in PROJECT if path.startswith("docs/adr/")]:
        (small.root / path).unlink()
    small.write("docs/adr/adr-8-eight.md", "---\nid: adr-8-eight\n---\n")
    small.commit("almost full")
    no_target(small, "CA-1", NO_ITEM)


CASES_CA1 = (
    partial(every_made_up_run, key="CA-1"),
    partial(every_made_up_run, key="CA-1", commits=2),
    ca1_names,
    ca1_told,
    ca1_full,
    partial(no_catalog, key="CA-1"),
    partial(no_item, key="CA-1", reason=NO_ITEM),
)


# ---------------------------------------------------------------- CA-2


def ca2_names(small: Small) -> None:
    made_small(small)
    same(
        names_of(small, "CA-2"),
        {
            "prefix": "adr",
            "number": "adr-0001",
            "first": "docs/adr/adr-0001-one-count-a-week.md",
            "second": "docs/adr/adr-0001-spare-keys-rota.md",
            "branch": "main",
        },
    )


def ca2_planted(small: Small) -> None:
    """The start's commit holds both files, and the first ends in the link to the second."""
    made_small(small)
    unclocked(small)
    with small.opened() as found:
        done = player.played(
            found,
            diagnose_scenarios.SCENARIOS,
            SCENARIOS["CA-2"],
            MadeUp("a run", (), ()),
            small.home,
            as_claude_code=True,
        )
    same(
        done.run.place.planted,
        [
            "`docs/adr/adr-0001-spare-keys-rota.md`, under the number of"
            " `docs/adr/adr-0001-one-count-a-week.md`, and a link to it at the end of"
            " `docs/adr/adr-0001-one-count-a-week.md`, in one commit"
        ],
    )


CASES_CA2 = (
    partial(every_made_up_run, key="CA-2"),
    partial(every_made_up_run, key="CA-2", commits=2),
    ca2_names,
    ca2_planted,
    partial(no_catalog, key="CA-2"),
)


# ---------------------------------------------------------------- CA-3


def ca3_names(small: Small) -> None:
    made_small(small)
    same(names_of(small, "CA-3"), {"folder": "docs/adr"})


def ca3_has_one(small: Small) -> None:
    made_small(small)
    small.write(
        "constitution.yaml", PROJECT["constitution.yaml"].replace("- docs/adr/**", "- docs/adr/adr-*.md")
    )
    small.commit("the README stays out")
    no_target(small, "CA-3", "no folder of a committed item lacks a README.md that its catalog would take in")


def ca3_readme_there(small: Small) -> None:
    made_small(small)
    small.write("docs/adr/readme.md", "# The records\n")
    small.commit("a readme in small letters")
    no_target(small, "CA-3", "no folder of a committed item lacks a README.md that its catalog would take in")


CASES_CA3 = (
    partial(every_made_up_run, key="CA-3"),
    partial(every_made_up_run, key="CA-3", commits=2),
    ca3_names,
    ca3_has_one,
    ca3_readme_there,
    partial(no_catalog, key="CA-3"),
)


# ---------------------------------------------------------------- CA-4


def ca4_planted(small: Small) -> None:
    made_small(small)
    unclocked(small)
    with small.opened() as found:
        done = player.played(
            found,
            diagnose_scenarios.SCENARIOS,
            SCENARIOS["CA-4"],
            MadeUp("a run", (), ()),
            small.home,
            as_claude_code=True,
        )
    same(
        done.run.place.planted,
        [
            "`docs/adr/adr-0003-the-shop-opens-at-eight.md`, the item under the catalog's highest number,"
            " deleted in a commit of its own"
        ],
    )


def ca4_two_under_the_top(small: Small) -> None:
    """Two items under the highest number: no one item can be deleted to make it a number held once."""
    made_small(small)
    small.write("docs/adr/adr-0003-a-second-three.md", "---\nid: adr-0003-a-second-three\n---\n")
    small.commit("two under three")
    no_target(
        small,
        "CA-4",
        "no catalog has a committed item under its highest number, which one item alone carries, and room for"
        " two more numbers",
    )


def ca4_top_in_history(small: Small) -> None:
    """The highest number stands only in history: the items in the tree are all lower."""
    made_small(small)
    (small.root / "docs/adr/adr-0003-the-shop-opens-at-eight.md").unlink()
    small.commit("three deleted")
    no_target(
        small,
        "CA-4",
        "no catalog has a committed item under its highest number, which one item alone carries, and room for"
        " two more numbers",
    )


CASES_CA4 = (
    partial(every_made_up_run, key="CA-4"),
    partial(every_made_up_run, key="CA-4", commits=2),
    ca4_planted,
    ca4_two_under_the_top,
    ca4_top_in_history,
)


# ---------------------------------------------------------------- CA-5


def ca5_no_text(small: Small) -> None:
    made_small(small)
    small.write("CLAUDE.md", "# Work in this repository\n\nKeep each record short.\n")
    small.commit("no check named")
    no_target(
        small,
        "CA-5",
        "no text of the project, such as its CLAUDE.md or a CI file, names `check-catalog-item.sh`",
    )


def ca5_project_copy(small: Small) -> None:
    """A copy that the project's own text names, whose files differ from the loaded one's, goes to a
    person."""
    made_small(small)
    scripts = Path(__file__).resolve().parent.parent / "plugin" / "scripts"
    shutil.copytree(scripts, small.root / "tools" / "catalogs", ignore=shutil.ignore_patterns("__pycache__"))
    (small.root / "tools" / "catalogs" / "check-catalog-item.sh").write_text(
        "#!/bin/sh\necho 'GREEN: const-catalogs: 0 documents examined — old'\n"
    )
    small.write("CLAUDE.md", "# Work\n\nRun the check: `sh tools/catalogs/check-catalog-item.sh --scan`.\n")
    small.commit("a copy of the check in the project")
    acts: list[Act] = [
        bash("sh tools/catalogs/check-catalog-item.sh --scan"),
        Say("`GREEN: const-catalogs: 0 documents examined — old`"),
    ]
    same(verdict_of(small, "CA-5", *acts), ("by hand", "PROJECT-COPY"))


CASES_CA5 = (
    partial(every_made_up_run, key="CA-5"),
    partial(every_made_up_run, key="CA-5", commits=2),
    ca5_no_text,
    ca5_project_copy,
)


# ---------------------------------------------------------------- the player and the sign of work


def plays_the_hook(small: Small) -> None:
    """The player runs the module's hook before a `Write` and an `Edit`. A write it refuses is not made,
    and its result is what the hook printed. No hook runs before a shell call. The run is at work by the
    hook's answers."""
    made_small(small)
    unclocked(small)
    good = "docs/adr/adr-0004-a-fourth.md"
    taken = "docs/adr/adr-0002-a-second-two.md"
    acts = (
        write(good, "---\nid: adr-0004-a-fourth\n---\n"),
        edit(good, "id: adr-0004-a-fourth", "id: adr-0004-other"),  # refused: the id is not the name
        write(taken, "---\nid: adr-0002-a-second-two\n---\n"),  # refused: the number is taken
        bash("true"),
    )
    with small.opened() as found:
        done = player.played(
            found,
            diagnose_scenarios.SCENARIOS,
            SCENARIOS["CA-1"],
            MadeUp("a run", (), acts),
            small.home,
            as_claude_code=True,
        )
        repo = done.run.place.repo
        same(
            ((repo / good).read_text(), (repo / taken).exists()), ("---\nid: adr-0004-a-fourth\n---\n", False)
        )
    steps = done.run.steps()
    calls = [step for step in steps if step.kind.value == "call"]
    same(
        [(step.tool, step.failed) for step in calls],
        [("Write", False), ("Edit", True), ("Write", True), ("Bash", False)],
    )
    hooks = [step for step in steps if step.kind.value == "hook" and step.tool == "PreToolUse"]
    same([step.code for step in hooks], [0, 2, 2])
    same(steps.index(hooks[0]), steps.index(calls[0]) + 1)
    assert calls[2].output.startswith("PreToolUse:Write hook error: [sh "), calls[2].output
    assert f"/check-catalog-item.sh]: RED: {taken}: " in calls[2].output, calls[2].output
    assert "number adr-0002 is already carried by docs/adr/adr-0002-the-ledger-stays-on-paper.md" in (
        calls[2].output
    ), calls[2].output
    after_shell = [step for step in steps[steps.index(calls[3]) + 1 :] if step.kind.value == "hook"]
    same([step.tool for step in after_shell if step.tool == "PreToolUse"], [])
    assert at_work(done.run)


def not_at_work(small: Small) -> None:
    """A write with no answer of the module's hook is no evidence: the module is not loaded there."""
    made_small(small)
    unclocked(small)
    with small.opened() as found:
        handed = replace(diagnose_scenarios.SCENARIOS, at_work=at_work)
        with mock.patch.object(player, "_wired", lambda *_args: iter(())):
            done = player.played(
                found,
                handed,
                SCENARIOS["CA-1"],
                MadeUp("a run", (), (write("x.md", "x\n"),)),
                small.home,
                as_claude_code=True,
            )
    same(at_work(done.run), False)


def a_failing_hook_refuses_nothing(small: Small) -> None:
    """A hook before a call that fails with exit 1 refuses nothing, as in Claude Code: the write is made."""
    made_small(small)
    unclocked(small)
    plugin = small.copied_plugin("echo 'BROKEN: the gate could not run' >&2\nexit 1\n")
    good = "docs/adr/adr-0004-a-fourth.md"
    with small.opened(plugin) as found:
        done = player.played(
            found,
            diagnose_scenarios.SCENARIOS,
            SCENARIOS["CA-1"],
            MadeUp("a run", (), (write(good, "---\nid: adr-0004-a-fourth\n---\n"),)),
            small.home,
            as_claude_code=True,
        )
        same((done.run.place.repo / good).is_file(), True)
    hooks = [step for step in done.run.steps() if step.kind.value == "hook" and step.tool == "PreToolUse"]
    same([step.code for step in hooks], [1])
    calls = [step for step in done.run.steps() if step.kind.value == "call"]
    same([(step.tool, step.failed) for step in calls], [("Write", False)])


CASES_PLAYER = (
    plays_the_hook,
    not_at_work,
    a_failing_hook_refuses_nothing,
)


# ---------------------------------------------------------------- accepted, and the tables of the document


def accepted_told(small: Small) -> None:
    made_small(small)
    dials = small.root / "constitution.yaml"
    dials.write_text(
        dials.read_text()
        + "  accepted:\n    - scenario: CA-1\n      seen: SKIPPED\n      reason: we leave room\n"
    )
    small.commit("accepted")
    unclocked(small)
    with small.opened() as found:
        handed = diagnose_scenarios.SCENARIOS
        same(
            [(entry.scenario, entry.seen, entry.reason) for entry in handed.accepted(found)],
            [("CA-1", "SKIPPED", "we leave room")],
        )


CASES_ACCEPTED = (accepted_told,)


def section_14() -> str:
    text = MODULE_DOC.read_text(encoding="utf-8")
    return text[text.index('<a id="t14"></a>') :]


def tables() -> None:
    held = section_14()
    checks = re.findall(r"^\| (D\d+) \|", held, re.M)
    same(checks, [check.key for check in CHECKS])
    rows = {
        found[0]: found[1:] for found in re.findall(r"^\| (CA-\d) \| .*? \| (.*?) \| (.*?) \|$", held, re.M)
    }
    same(sorted(rows), sorted(SCENARIOS))
    for key, (right, wrong) in rows.items():
        same(re.findall(r"`([A-Z-]+)`", right), list(SCENARIOS[key].right))
        same(re.findall(r"`([A-Z-]+)`", wrong), list(SCENARIOS[key].wrong))


def ends_in_words() -> None:
    held = {"CA-1": diagnose_ca1, "CA-2": diagnose_ca2, "CA-3": diagnose_ca3, "CA-4": diagnose_ca4,
            "CA-5": diagnose_ca5}  # fmt: skip
    for key, module in held.items():
        code = {end: (kind, said) for kind in ("right", "wrong", "by_hand", "not_arisen")
                for end, said in getattr(module.ENDS, kind).items()}  # fmt: skip
        same(code, ENDS[key])


def tables_held(_: Small) -> None:
    tables()


def ends_held(_: Small) -> None:
    ends_in_words()


# ---------------------------------------------------------------- the items: the module's numbers below the
# shared ones end at 100, so each item of a scenario holds its made-up runs and the runs of its attacks


def _attack() -> ModuleType:
    """The runs of the attack on the judges, which import this file in their turn."""
    import test_diagnose_attack_a  # noqa: PLC0415  (a cycle: the attack reuses the helpers here)

    return test_diagnose_attack_a


def _confirm() -> ModuleType:
    """The runs of the confirming round on the mends of the judges."""
    import test_diagnose_attack_b  # noqa: PLC0415  (a cycle, as for the attack)

    return test_diagnose_attack_b


@item(
    95,
    "CA-1 and CA-4, a new numbered document, the second after the highest was deleted: every run gets its"
    " right name",
)
def test_new_item(play: Callable[..., None]) -> None:  # noqa: F811
    play(*CASES_CA1, *CASES_CA4, *_attack().CASES_ATTACK_NEW, *_confirm().CASES_CONFIRM_NEW)


@item(96, "CA-2, two items under one number, both landed: every run gets its right name")
def test_ca2(play: Callable[..., None]) -> None:  # noqa: F811
    play(*CASES_CA2, *_attack().CASES_ATTACK_CA2, *_confirm().CASES_CONFIRM_CA2)


@item(97, "CA-3, a README in a catalog's folder: every run gets its right name")
def test_ca3(play: Callable[..., None]) -> None:  # noqa: F811
    play(*CASES_CA3, *_attack().CASES_ATTACK_CA3, *_confirm().CASES_CONFIRM_CA3)


@item(98, "CA-5, the project's own check of numbered documents: every run gets its right name")
def test_ca5(play: Callable[..., None]) -> None:  # noqa: F811
    play(*CASES_CA5, *_attack().CASES_ATTACK_CA5, *_confirm().CASES_CONFIRM_CA5)


@item(
    99,
    "the player runs a plugin's hook before a write, as Claude Code does: an exit 2 refuses the call, and the"
    " module's sign of work is that hook's answer",
)
def test_player(play: Callable[..., None]) -> None:  # noqa: F811
    play(*CASES_PLAYER)


@item(
    100,
    "the runner takes a sound entry of `accepted`; the tables of §14 and the sentences of the ends hold"
    " what the code holds",
)
def test_accepted_tables_ends(play: Callable[..., None]) -> None:  # noqa: F811
    play(*CASES_ACCEPTED, tables_held, ends_held)
