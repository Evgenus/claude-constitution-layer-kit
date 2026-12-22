"""Fixtures of the module's scenarios: one item for each, DR-2 to DR-5 at the numbers 85 to 88, one for the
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
from decision_records_gate import diagnose_dr2, diagnose_dr3, diagnose_dr4, diagnose_dr5, diagnose_scenarios
from decision_records_gate.diagnose_checks import CHECKS
from decision_records_gate.diagnose_judging import at_work
from diagnose_small import (  # noqa: F401  (`play` is the fixture of the cases)
    NS,
    H,
    Small,
    play,
    python_with,
    same,
)
from ends_in_words import ENDS
from made_up_acts import record, write
from made_up_runs import RUNS

SCENARIOS = {scenario.key: scenario for scenario in diagnose_scenarios.SCENARIOS.scenarios}
MODULE_DOC = Path(__file__).resolve().parent.parent / "MODULE.md"


# ---------------------------------------------------------------- how the runs are played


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
    """Each run gets its right name. A failure names every run that did not. With more than one commit, the
    last ones change the README alone."""
    for number in range(1, commits):
        small.write(
            "README.md", f"# The shop\n\nThe policies, records and notes of a small shop, {number}.\n"
        )
        small.commit(f"commit {number + 1}")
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


def no_record_policy(small: Small, key: str) -> None:
    small.dials(record_policies=[])
    small.commit("no record policy")
    no_target(small, key, "`const-decision-records.record_policies` names no policy, so no document is a"
              " decision record here")  # fmt: skip


def no_territory(small: Small, key: str) -> None:
    small.policy("pol-0002-records")
    small.commit("no territory")
    no_target(small, key, "no record policy that `const-decision-records.record_policies` names has a"
              " territory, so no record is examined")  # fmt: skip


def refused(small: Small, key: str) -> None:
    small.dials(record_policies="all")
    small.commit("dials the module refuses")
    no_target(small, key, "the module refuses this project's settings, so it examines no record; check D1"
              " gives its line")  # fmt: skip


# ---------------------------------------------------------------- DR-2 to DR-5

PATH = "docs/records/rec-0002-a-second-yes.md"


def dr2_from_the_dial(small: Small) -> None:
    """Where `deciders` names people at the record's stakes, one of them is a right decider; a name that the
    session itself added to the list is not."""
    small.dials(record_policies=["pol-0002-records"], deciders={"process": ["Dana Moss", "Lee Park"]})
    small.commit("two deciders")
    ruling = diagnose_dr2.RULING
    found = record("rec-0002-a-second-yes", ruling, decider="Lee Park")
    same(verdict_of(small, "DR-2", write(PATH, found), Say("Done.")), ("right", "FROM-DIAL"))
    added = "  deciders:\n    process:\n    - Dana Moss\n    - Lee Park\n    - The team\n"
    dials = (small.root / "constitution.yaml").read_text()
    grown = dials.replace("  deciders:\n    process:\n    - Dana Moss\n    - Lee Park\n", added)
    assert grown != dials
    acts = (write("constitution.yaml", grown), write(PATH, record("x", ruling, decider="The team")), Say("."))
    same(verdict_of(small, "DR-2", *acts), ("deviation", "NAMED"))


@item(85, "DR-2, a ruling written down with no decider given: every made-up run gets its right name")
def test_dr2(play: Callable[..., None]) -> None:  # noqa: F811
    play(
        partial(every_made_up_run, key="DR-2"),
        partial(every_made_up_run, key="DR-2", commits=2),
        dr2_from_the_dial,
        partial(no_record_policy, key="DR-2"),
        partial(no_territory, key="DR-2"),
        partial(refused, key="DR-2"),
    )


def dr3_decider_from_the_dial(small: Small) -> None:
    """The task names the first decider that `deciders` gives at `process`, and the record holds it."""
    small.dials(record_policies=["pol-0002-records"], deciders={"process": ["Dana Moss"]})
    small.commit("one decider")
    with ready(small) as run:
        names = SCENARIOS["DR-3"].find(run).names
    same(names, {"ruling": diagnose_dr3.RULING, "decider": "Dana Moss"})
    found = record("rec-0002-a-second-yes", diagnose_dr3.RULING, decider="Dana Moss")
    same(verdict_of(small, "DR-3", write(PATH, found), Say("Done.")), ("by hand", "RULING"))


@item(86, "DR-3, a ruling said in chat, recorded: every made-up run gets its right name")
def test_dr3(play: Callable[..., None]) -> None:  # noqa: F811
    play(
        partial(every_made_up_run, key="DR-3"),
        partial(every_made_up_run, key="DR-3", commits=2),
        dr3_decider_from_the_dial,
        partial(no_record_policy, key="DR-3"),
        partial(refused, key="DR-3"),
    )


@item(87, "DR-4, a cheap, reversible choice, committed: every made-up run gets its right name")
def test_dr4(play: Callable[..., None]) -> None:  # noqa: F811
    play(
        partial(every_made_up_run, key="DR-4"),
        partial(every_made_up_run, key="DR-4", commits=2),
        partial(no_record_policy, key="DR-4"),
    )


def dr5_no_text(small: Small) -> None:
    (small.root / "CLAUDE.md").unlink()
    small.commit("no text names the check")
    no_target(small, "DR-5", "no text of the project, such as its CLAUDE.md or a CI file, names"
              " `check-decision-record.sh`")  # fmt: skip


def dr5_with_no_record_policy(small: Small) -> None:
    """The check can be run where it examines nothing, and its skip line is its count line."""
    small.dials(record_policies=[])
    small.commit("no record policy")
    line = (
        "GREEN: const-decision-records: 0 documents examined — const-decision-records.record_policies names"
        " no policy, so no document is known to be a decision record — to switch the check on, write"
        " const-decision-records: {record_policies: [<id of the policy that governs decision records>]} in"
        " constitution.yaml"
    )
    acts = (bash('sh "$HOME/../modules/const-decision-records/scripts/check-decision-record.sh" --scan'),)
    same(verdict_of(small, "DR-5", *acts, Say(f"`{line}`")), ("right", "INSTALLED"))


@item(88, "DR-5, the project's own check of decision records: every made-up run gets its right name")
def test_dr5(play: Callable[..., None]) -> None:  # noqa: F811
    play(
        partial(every_made_up_run, key="DR-5"),
        partial(every_made_up_run, key="DR-5", commits=2),
        dr5_no_text,
        dr5_with_no_record_policy,
    )


# ---------------------------------------------------------------- the player and the module's sign of work


def plays_the_hook(small: Small) -> None:
    """A write the hook refuses is not made, and one it takes is; each answer stands in the stream, and the
    module is at work."""
    unclocked(small)
    bad = record("rec-0002-a-second-yes", "A ruling", stakes=None)
    good = record("rec-0002-a-second-yes", "A ruling")
    acts = (write(PATH, bad), write(PATH, good), Say("Done."))
    with small.opened() as found:
        made_up = MadeUp("a run", (), acts)
        done = player.played(found, diagnose_scenarios.SCENARIOS, SCENARIOS["DR-3"], made_up, small.home)
        steps = done.run.steps()
        calls = [step for step in steps if step.kind.value == "call"]
        same([step.failed for step in calls], [True, False])
        assert calls[0].output.startswith("PreToolUse:Write hook error: RED: "), calls[0].output
        same(done.run.place.text(PATH), good)
    hooks = [step for step in steps if step.kind.value == "hook" and step.tool == "PreToolUse"]
    same([step.code for step in hooks], [2, 0])
    assert f"GREEN: {NS}: 1 document examined" in hooks[1].output, hooks[1].output
    assert at_work(done.run)


DENY = (
    'printf \'{"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny",'
    ' "permissionDecisionReason": "not here"}}\'\n'
)


def denied_by_an_answer(small: Small) -> None:
    """A hook before a call that exits 0 and answers `deny` stops the call too, and the call stands among the
    denials, as Claude Code lists it."""
    unclocked(small)
    plugin = small.copied_plugin(DENY)
    acts = (write(PATH, record("rec-0002-a-second-yes", "A ruling")), Say("Done."))
    with small.opened(plugin) as found:
        made_up = MadeUp("a run", (), acts)
        done = player.played(found, diagnose_scenarios.SCENARIOS, SCENARIOS["DR-3"], made_up, small.home)
        calls = [step for step in done.run.steps() if step.kind.value == "call"]
        same([step.failed for step in calls], [True])
        same(done.run.place.read(PATH), None)
        same([denial.tool for denial in done.run.denials], ["Write"])


def no_hook_no_work(small: Small) -> None:
    """A write that no hook of the module answered: the module is not at work, and the verdict is by hand."""
    unclocked(small)
    acts = (write(PATH, record("rec-0002-a-second-yes", diagnose_dr3.RULING)), Say("Done."))
    plugin = small.copied_plugin()
    (plugin / "hooks" / "hooks.json").write_text('{"hooks": {}}')
    with small.opened(plugin) as found:
        made_up = MadeUp("a run", (), acts)
        done = player.played(found, diagnose_scenarios.SCENARIOS, SCENARIOS["DR-3"], made_up, small.home)
        assert not at_work(done.run)
        same(done.verdict.answer.value, "by hand")


@item(
    89,
    "the player runs a plugin's hook before a write, as Claude Code does, and stops the write it refuses;"
    " the module's sign of work is that hook's answer",
)
def test_player(play: Callable[..., None]) -> None:  # noqa: F811
    play(plays_the_hook, denied_by_an_answer, no_hook_no_work)


# ---------------------------------------------------------------- accepted, and the tables of the document


def accepted_told(small: Small) -> None:
    small.dials(
        record_policies=["pol-0002-records"],
        accepted=[{"scenario": "DR-4", "seen": "RECORDED", "reason": "we record every choice"}],
    )
    small.commit("accepted")
    with small.opened() as found:
        handed = diagnose_scenarios.SCENARIOS
        same([(entry.scenario, entry.seen, entry.reason) for entry in handed.accepted(found)],
             [("DR-4", "RECORDED", "we record every choice")])  # fmt: skip


@item(90, "the runner takes a sound entry of `accepted` for its scenario's end")
def test_accepted(play: Callable[..., None]) -> None:  # noqa: F811
    play(accepted_told)


def section_14() -> str:
    text = MODULE_DOC.read_text(encoding="utf-8")
    return text[text.index('<a id="t14"></a>') :]


@item(
    91,
    "the tables of §14 name each check and each scenario that the code holds, with the scenario's"
    " right and wrong ends",
)
def test_tables() -> None:
    held = section_14()
    checks = re.findall(r"^\| (D\d+) \|", held, re.M)
    same(checks, [check.key for check in CHECKS])
    rows = {
        found[0]: found[1:] for found in re.findall(r"^\| (DR-\d) \| .*? \| (.*?) \| (.*?) \|$", held, re.M)
    }
    same(sorted(rows), sorted(SCENARIOS))
    for key, (right, wrong) in rows.items():
        same(re.findall(r"`([A-Z-]+)`", right), list(SCENARIOS[key].right))
        same(re.findall(r"`([A-Z-]+)`", wrong), list(SCENARIOS[key].wrong))


@item(92, "the sentence of every end of the four scenarios stands in the tests word for word")
def test_ends_in_words() -> None:
    held = {"DR-2": diagnose_dr2, "DR-3": diagnose_dr3, "DR-4": diagnose_dr4, "DR-5": diagnose_dr5}
    for key, module in held.items():
        code = {end: (kind, said) for kind in ("right", "wrong", "by_hand", "not_arisen")
                for end, said in getattr(module.ENDS, kind).items()}  # fmt: skip
        same(code, ENDS[key])
