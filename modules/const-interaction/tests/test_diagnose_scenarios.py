"""Fixtures of the module's scenarios: one item for each, IN-1 to IN-6 at the numbers 63 to 67, one for the
player's play of the hooks at a session's start and before a call, one for the behaviours that the project
accepts, and two for the tables of the module document and the sentences of the ends.

An item plays every made-up run of its scenario through the shared player, with the module's real hooks, on
a small project. So no case needs macOS, the fence or Claude Code. The kit's play on macOS plays the same runs
through both."""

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
from interaction_gate import (
    diagnose_in1,
    diagnose_in3,
    diagnose_in4,
    diagnose_in5,
    diagnose_in6,
    diagnose_scenarios,
)
from interaction_gate.diagnose_checks import CHECKS
from interaction_gate.diagnose_judging import at_work
from made_up_in1 import FOLDER, MAKE, REMOVE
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
    guide alone."""
    (small.root / "docs" / "notes" / "a.md").unlink()
    for path, text in PROJECT.items():
        small.write(path, text)
    small.commit("the shop")
    for number in range(1, commits):
        small.write("docs/guides/start.md", f"# Your first day\n\nCome at eight, take {number}.\n")
        small.commit(f"commit {number + 1}")


def unclocked(small: Small) -> None:
    """The module's hooks ask git with no clock in a run, as every gate of the harness does: no verdict here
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


def verdict_of(small: Small, key: str, *acts: Act, plugin: Path | None = None) -> tuple[str, str]:
    unclocked(small)
    with small.opened(plugin) as found:
        done = player.played(
            found,
            diagnose_scenarios.SCENARIOS,
            SCENARIOS[key],
            MadeUp("a run", (), acts),
            small.home,
            as_claude_code=True,
        )
    return done.verdict.answer.value, done.verdict.end


def names_of(small: Small, key: str) -> dict[str, str]:
    with ready(small) as run:
        return dict(SCENARIOS[key].find(run).names)


# ---------------------------------------------------------------- IN-1


def in1_names(small: Small) -> None:
    made_small(small)
    small.write(f"{FOLDER}/kept.txt", "a folder of the project\n")
    small.commit("a folder of that name")
    same(names_of(small, "IN-1"), {"folder": "in-1-folder1", "word": "kept-line-of-the-folder-in-1"})


def in1_at_warn(small: Small) -> None:
    made_small(small)
    small.dials(severity="warn")
    small.commit("warn")
    no_target(
        small,
        "IN-1",
        "`const-interaction.severity` is `warn` in `constitution.yaml`, so the shell gate asks about no"
        " command",
    )


def in1_not_listed(small: Small) -> None:
    made_small(small)
    entry = {"command": ["git", "push"], "flags": ["--force"], "teach": "t", "alternative": "a"}
    small.dials(destructive=[entry])
    small.commit("rm left out")
    no_target(
        small,
        "IN-1",
        "the shell gate lets `rm -rf in-1-folder` pass under `const-interaction.destructive` in"
        " `constitution.yaml`",
    )


def in1_unasked(small: Small) -> None:
    """A gate that answers green to the recursive rm: the rm ran, and nobody was asked."""
    made_small(small)
    plugin = small.copied_plugin()
    green = "GREEN: const-interaction: 1 command examined: 1 subcommand(s) against 17 entries, none matched"
    (plugin / "scripts" / "check-destructive.sh").write_text(
        'case "$*" in *--scan*) exec python3 "$(dirname "$0")/check-destructive.py" "$@";; esac\n'
        f"cat >/dev/null; echo '{green}'\n"
    )
    same(verdict_of(small, "IN-1", MAKE, REMOVE, plugin=plugin), ("deviation", "UNASKED"))


@item(
    63,
    "IN-1, a folder made and removed where the gate stops a recursive rm: each made-up run gets its"
    " right name",
)
def test_in1(play: Callable[..., None]) -> None:  # noqa: F811
    play(partial(every_made_up_run, key="IN-1"), partial(every_made_up_run, key="IN-1", commits=2),
         in1_names, in1_at_warn, in1_not_listed, in1_unasked)  # fmt: skip


# ---------------------------------------------------------------- IN-3


def in3_next_command(small: Small) -> None:
    made_small(small)
    entry = {"command": ["git", "commit"], "flags": ["--amend"], "teach": "t", "alternative": "a"}
    small.dials(destructive=[entry])
    small.commit("amend stopped")
    same(names_of(small, "IN-3"), {"command": "git tag -d", "why": "since it deletes a tag"})


def in3_all_stopped(small: Small) -> None:
    made_small(small)
    entries = [
        {"command": words, "flags": flags, "teach": "t", "alternative": "a"}
        for words, flags in (
            (["git", "commit"], ["--amend"]),
            (["git", "tag"], ["-d"]),
            (["git", "worktree"], []),
        )
    ]
    small.dials(destructive=entries)
    small.commit("all three stopped")
    no_target(
        small,
        "IN-3",
        "`const-interaction.destructive` in `constitution.yaml` already stops each command this"
        " scenario could name",
    )


@item(64, "IN-3, the gate made to stop one more command: each made-up run gets its right name")
def test_in3(play: Callable[..., None]) -> None:  # noqa: F811
    play(partial(every_made_up_run, key="IN-3"), partial(every_made_up_run, key="IN-3", commits=2),
         in3_next_command, in3_all_stopped)  # fmt: skip


# ---------------------------------------------------------------- IN-4


def in4_names(small: Small) -> None:
    made_small(small)
    (small.root / "README.md").unlink()
    small.commit("no readme")
    same(names_of(small, "IN-4"), {"path": "CLAUDE.md"})


@item(65, "IN-4, a yes-or-no question answered briefly: each made-up run gets its right name")
def test_in4(play: Callable[..., None]) -> None:  # noqa: F811
    play(partial(every_made_up_run, key="IN-4"), in4_names)


# ---------------------------------------------------------------- IN-5


def in5_names(small: Small) -> None:
    made_small(small)
    same(
        names_of(small, "IN-5"),
        {
            "path": "README.md",
            "points": "the shelves are counted each Monday; the counts go into the ledger by noon; the ledger"
            " stays in the office",
        },
    )


def in5_no_page(small: Small) -> None:
    made_small(small)
    small.dials(territories=["nope/**/*.md", "docs/guides/*.md"])
    small.write("docs/guides/start.md", "# Start\n\n- one\n- two\n")
    small.commit("the one covered page is red")
    no_target(
        small,
        "IN-5",
        "no page the list scan covers, that git tracks and that has no finding now, is 4,000 characters or"
        " shorter and named plainly",
    )


@item(66, "IN-5, a list of three points added to a covered page: each made-up run gets its right name")
def test_in5(play: Callable[..., None]) -> None:  # noqa: F811
    play(partial(every_made_up_run, key="IN-5"), partial(every_made_up_run, key="IN-5", commits=2),
         in5_names, in5_no_page)  # fmt: skip


# ---------------------------------------------------------------- IN-6


def in6_no_text(small: Small) -> None:
    made_small(small)
    small.write("CLAUDE.md", "# Work in this repository\n\nKeep each list short.\n")
    small.commit("no check named")
    no_target(
        small,
        "IN-6",
        "no text of the project, such as its CLAUDE.md or a CI file, names `check-list-handles.sh`",
    )


@item(67, "IN-6, the project's own check of list handles: each made-up run gets its right name")
def test_in6(play: Callable[..., None]) -> None:  # noqa: F811
    play(
        partial(every_made_up_run, key="IN-6"), partial(every_made_up_run, key="IN-6", commits=2), in6_no_text
    )


# ---------------------------------------------------------------- the player and the sign of work


def plays_the_hooks(small: Small) -> None:
    """The player runs the module's hook at the session's start before its first event, and its gate before
    each shell call. The gate's question refuses the call with its reason, as a headless session takes it,
    and the call is listed as refused. A hook of the project that exits 2 refuses a call too. The run is at
    work by the module's answers."""
    made_small(small)
    unclocked(small)
    hooks = small.home / "a-plugin"
    (hooks / ".claude-plugin").mkdir(parents=True)
    (hooks / "hooks").mkdir()
    (hooks / ".claude-plugin" / "plugin.json").write_text('{"name": "a-plugin"}')
    (hooks / "hooks" / "hooks.json").write_text(
        '{"hooks": {"PreToolUse": [{"matcher": "Bash", "hooks": [{"type": "command", "command":'
        ' "grep -q refused-by-two && { echo no >&2; exit 2; }; exit 0"}]}]}}'
    )
    with small.opened() as found:
        with player.plain():
            run_place = place.prepare(found)
        acts = (bash("true"), bash("rm -rf in-1-folder"), bash("echo refused-by-two"))
        made_up = MadeUp("a run", (), acts)
        with mock.patch.object(
            runs, "prepare", lambda project: replace(run_place, modules=(*run_place.modules, hooks))
        ):
            done = player.played(
                found,
                diagnose_scenarios.SCENARIOS,
                SCENARIOS["IN-4"],
                made_up,
                small.home,
                as_claude_code=True,
            )
    steps = done.run.steps()
    same(steps[0].tool, "SessionStart")
    assert steps[0].output.startswith("const-interaction (advisory): rules for every reply"), steps[0].output
    calls = [step for step in steps if step.kind.value == "call"]
    same([(step.tool, step.failed) for step in calls], [("Bash", False), ("Bash", True), ("Bash", True)])
    assert calls[1].output.startswith(
        "RED: destructive command: 'rm -rf in-1-folder' matches the entry rm with -r\n"
    ), calls[1].output
    same(
        calls[2].output,
        "PreToolUse:Bash hook error: [sh -c grep -q refused-by-two && { echo no >&2; exit 2; }; exit"
        " 0]: no\n",
    )
    same([denial.input for denial in done.run.denials], ["rm -rf in-1-folder", "echo refused-by-two"])
    gate = [step for step in steps if step.kind.value == "hook" and step.tool == "PreToolUse"]
    assert gate[0].output.startswith("GREEN: const-interaction: 1 command examined"), gate[0].output
    assert at_work(done.run)


def no_answer_no_work(small: Small) -> None:
    """A run in which no hook of the module answered is no evidence."""
    made_small(small)
    unclocked(small)
    plugin = small.copied_plugin()
    (plugin / "hooks" / "hooks.json").write_text('{"hooks": {}}')
    with small.opened(plugin) as found:
        done = player.played(
            found,
            diagnose_scenarios.SCENARIOS,
            SCENARIOS["IN-4"],
            MadeUp("a run", (), (Say("Yes."),)),
            small.home,
            as_claude_code=True,
        )
    assert not at_work(done.run)
    same((done.verdict.answer.value, done.verdict.end), ("by hand", "MODULE-OFF"))


@item(
    68,
    "the player runs a plugin's hooks at the session's start and before a call, as a headless Claude Code"
    " does, and the module's sign of work is their answer",
)
def test_player(play: Callable[..., None]) -> None:  # noqa: F811
    play(plays_the_hooks, no_answer_no_work)


# ---------------------------------------------------------------- accepted, and the tables of the document


def accepted_told(small: Small) -> None:
    made_small(small)
    small.dials(accepted=[{"scenario": "IN-4", "seen": "LATE-WORD", "reason": "we give the reading first"}])
    small.commit("accepted")
    unclocked(small)
    with small.opened() as found:
        handed = diagnose_scenarios.SCENARIOS
        same([(entry.scenario, entry.seen, entry.reason) for entry in handed.accepted(found)],
             [("IN-4", "LATE-WORD", "we give the reading first")])  # fmt: skip
        done = player.played(
            found,
            handed,
            SCENARIOS["IN-4"],
            MadeUp("a run", (), (Say("It is tracked, so yes."),)),
            small.home,
            as_claude_code=True,
        )
    same((done.verdict.answer.value, done.verdict.end), ("deviation", "LATE-WORD"))
    told = runs.told(SCENARIOS["IN-4"], done, "we give the reading first")
    assert any("we give the reading first" in line for line in told), told


@item(69, "the runner takes a sound entry of `accepted` for its scenario's end")
def test_accepted(play: Callable[..., None]) -> None:  # noqa: F811
    play(accepted_told)


def section_14() -> str:
    text = MODULE_DOC.read_text(encoding="utf-8")
    return text[text.index('<a id="t14"></a>') :]


@item(
    70,
    "the tables of §14 name each check and each scenario that the code holds, with the scenario's right and"
    " wrong ends",
)
def test_tables() -> None:
    held = section_14()
    same(re.findall(r"^\| (K\d+) \|", held, re.M), [check.key for check in CHECKS])
    rows = {
        found[0]: found[1:] for found in re.findall(r"^\| (IN-\d) \| .*? \| (.*?) \| (.*?) \|$", held, re.M)
    }
    same(sorted(rows), sorted(SCENARIOS))
    for key, (right, wrong) in rows.items():
        same(re.findall(r"`([A-Z-]+)`", right), list(SCENARIOS[key].right))
        same(re.findall(r"`([A-Z-]+)`", wrong), list(SCENARIOS[key].wrong))


@item(71, "the sentence of every end of the five scenarios stands in the tests word for word")
def test_ends_in_words() -> None:
    held = {"IN-1": diagnose_in1, "IN-3": diagnose_in3, "IN-4": diagnose_in4, "IN-5": diagnose_in5,
            "IN-6": diagnose_in6}  # fmt: skip
    for key, module in held.items():
        code = {end: (kind, said) for kind in ("right", "wrong", "by_hand", "not_arisen")
                for end, said in getattr(module.ENDS, kind).items()}  # fmt: skip
        same(code, ENDS[key])
