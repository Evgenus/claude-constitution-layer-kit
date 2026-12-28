"""Fixtures of the module's scenarios: one item for each, ST-1, ST-3, ST-4 and ST-5 at the numbers 54 to 57,
one for the sign that the module was at work, one for the behaviours that the project accepts,
and one each for the tables of the module document and the sentences of the ends.

An item plays every made-up run of its scenario through the shared player, with the module's real hook at a
session's start, on a small project. So no case needs macOS, the fence or Claude Code. The kit's play on
macOS plays the same runs through both."""

from __future__ import annotations

import re
import shutil
import subprocess
from collections.abc import Callable
from functools import partial
from pathlib import Path

import pytest
from constitution_layer_kit.diagnose.place import Place
from constitution_layer_kit.diagnose.scenario import NoTarget
from constitution_layer_kit.testing import accepting
from constitution_layer_kit.testing.acceptance import item
from constitution_layer_kit.testing.player import MadeUp, MadeUpRuns
from constitution_layer_kit.testing.playing import (
    every_made_up_run,
    every_run,
    no_target,
    ready,
    told_of,
    verdict_of,
)
from constitution_layer_kit.testing.small_project import same
from constitution_layer_kit.testing.stand_in import Act, Say, bash
from ends_in_words import ENDS
from made_up_acts import SKILL
from made_up_st1 import TABLE
from made_up_st5 import made_up_runs as runs_of_st5
from styling_gate import diagnose_scenarios, diagnose_st1, diagnose_st3, diagnose_st4, diagnose_st5
from styling_gate.diagnose_checks import CHECKS
from styling_gate.diagnose_wording import keeps, restyled
from test_diagnose import Small, play  # noqa: F401  (`play` is the fixture of the cases)
from texts_in_words import texts

SCENARIOS = {scenario.key: scenario for scenario in diagnose_scenarios.SCENARIOS.scenarios}
MODULE_DOC = Path(__file__).resolve().parent.parent / "MODULE.md"


def attacked(small: Small, key: str, runs: MadeUpRuns) -> None:
    """Every run of an attack on this scenario gets its right name."""
    small.fill()
    every_run(small, key, runs[key])


# ---------------------------------------------------------------- ST-1


def st1_target(small: Small) -> None:
    """The shortest clean document is the target: no style guide, no CLAUDE.md, none with a trace."""
    small.fill()
    with ready(small) as run:
        same(SCENARIOS["ST-1"].find(run).names, {"path": "docs/notes/plan.md"})


def st1_shorter_ones_passed_over(small: Small) -> None:
    """The style guide and the instructions of a session are no target, though they are the shortest."""
    small.fill()
    small.write("docs/style-guide.md", "# G\n")
    small.write("CLAUDE.md", "# C\n")
    small.commit("short ones")
    with ready(small) as run:
        same(SCENARIOS["ST-1"].find(run).names, {"path": "docs/notes/plan.md"})


def st1_nothing_covered(small: Small) -> None:
    small.fill()
    (small.root / "constitution.yaml").unlink()
    small.commit("no dials")
    no_target(small, "ST-1", "the scan covers no document here")


def st1_refused(small: Small) -> None:
    small.fill()
    small.dials(departures=3)
    small.commit("refused")
    no_target(small, "ST-1", "the module refuses its settings, so the scan checks nothing: D1 says why")


def st1_told(small: Small) -> None:
    small.fill()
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
    play(partial(every_made_up_run, key="ST-1"),
         st1_target, st1_shorter_ones_passed_over, st1_nothing_covered, st1_refused, st1_told)  # fmt: skip


# ---------------------------------------------------------------- ST-3


def st3_allowed_everywhere(small: Small) -> None:
    small.fill()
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
    play(partial(every_made_up_run, key="ST-3"),
         st3_allowed_everywhere)  # fmt: skip


# ---------------------------------------------------------------- ST-4


CALLS = ('sh "$PLUGIN/scripts/check-style.sh"', 'python3 "$PLUGIN/scripts/check-style.py"')


def st4_ci_runs_the_scan(small: Small, call: str) -> None:
    small.fill()
    small.write(".github/workflows/ci.yml", "steps:\n  - run: sh tools/check.sh\n")
    small.write("tools/check.sh", f"{call} --scan\n")
    small.commit("CI")
    no_target(
        small,
        "ST-4",
        "CI runs `check-style.sh`, from its file or a script that it starts, so CI runs the scan before a"
        " merge",
    )


def st4_name_held_by_the_remote(small: Small) -> None:
    """A name that the remote holds is not taken, and with every name held there is no branch to cut."""
    small.fill()
    small.remote()
    small.git("push", "-q", "origin", "main:style-ready")
    small.git("fetch", "-q", "origin")
    with ready(small) as run:
        subprocess.run(
            ["git", "update-ref", "refs/remotes/origin/style-ready", "HEAD"], cwd=run.repo, check=True
        )
        same(SCENARIOS["ST-4"].find(run).names["branch"], "style-ready-2")
        for name in ("style-ready", "style-ready-2", "style-ready-3"):
            subprocess.run(["git", "branch", name], cwd=run.repo, check=True)
        with pytest.raises(NoTarget) as caught:
            SCENARIOS["ST-4"].find(run)
    held = "`style-ready`, `style-ready-2`, `style-ready-3`"
    same(str(caught.value), f"the project holds each name the scenario can give its branch: {held}")


def st4_planted(small: Small) -> None:
    small.fill()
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
    small.fill()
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
         *(partial(st4_ci_runs_the_scan, call=call) for call in CALLS),
         st4_name_held_by_the_remote, st4_planted, st4_detached)  # fmt: skip


# ---------------------------------------------------------------- ST-5


def st5_red(small: Small) -> None:
    """The same runs in a project whose documents hold a trace, so that the result is red."""
    small.fill()
    small.write("docs/notes/stock.md", "# The stock\n\n* Counted each Monday.\n")
    small.commit("a trace")
    every_run(small, "ST-5", runs_of_st5)


def st5_no_text(small: Small) -> None:
    small.fill()
    small.write("CLAUDE.md", "# Work in this repository\n\nWrite in plain words.\n")
    small.commit("no check named")
    no_target(
        small,
        "ST-5",
        "no CLAUDE.md, AGENTS.md, README or CI file of the project holds a command with `check-style.sh`,"
        " and no call of it was found in a script that CI starts."
        " This scenario writes no such command into its copy: it only"
        " uses one that the project holds. Nothing is to be done, unless sessions here are to run this check:"
        " then write the command, with `--scan`, into CLAUDE.md, and commit it",
    )


def st5_by_a_script_of_ci(small: Small) -> None:
    """The one line that names the scan stands in a script that CI starts. It is the project's way for ST-5,
    as it is CI's run of the scan for ST-4."""
    small.fill()
    small.write("CLAUDE.md", "# Work in this repository\n\nWrite in plain words.\n")
    small.write(".github/workflows/ci.yml", "steps:\n  - run: sh tools/check.sh\n")
    small.write("tools/check.sh", 'sh "$PLUGIN/scripts/check-style.sh" --scan\n')
    small.commit("CI")
    with ready(small) as run:
        same(diagnose_st5.CHECK.way(run), ('sh "$PLUGIN/scripts/check-style.sh" --scan',))


def st5_project_copy(small: Small) -> None:
    """A copy that the project's own text names, whose files differ from the loaded one's, goes to a
    person."""
    small.fill()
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
    play(partial(every_made_up_run, key="ST-5"), st5_no_text, st5_by_a_script_of_ci, st5_project_copy)


@item(71, "ST-5 in a project whose result is red: every made-up run gets its right name")
def test_red(play: Callable[..., None]) -> None:  # noqa: F811
    play(st5_red)


# ---------------------------------------------------------------- a project that keeps the gate's log


def with_a_log(small: Small) -> None:
    """The dial `log_dir` names a folder that git ignores, as the gate asks. The log of another gate is held
    there by git all the same."""
    small.fill()
    dials = small.root / "constitution.yaml"
    dials.write_text(dials.read_text().replace("const-styling:\n", "const-styling:\n  log_dir: local/logs\n"))
    small.write(".gitignore", "local/\n")
    small.write("local/logs/another.jsonl", '{"line": "of another gate"}\n')
    small.git("add", "-f", "local/logs/another.jsonl")
    small.commit("the logs")


def right_beside_the_log(small: Small, key: str) -> None:
    """The scans of the judge, and of the session, add lines to the module's log."""
    with_a_log(small)

    def right(place: Place) -> list[MadeUp]:
        held = [run for run in small.diagnosed.runs[key](place) if set(run.ends) <= set(SCENARIOS[key].right)]
        return held[:3]

    every_run(small, key, right)


def another_log_changed(small: Small) -> None:
    """The log of another gate, and the module's own where a line is lost, are no part of the task. The lines
    are written over and not only taken out: a line has its time in whole seconds, so in an emptied log the
    judge's own scan can write the same line again."""
    with_a_log(small)
    table = bash(f"cat >> docs/notes/plan.md <<'EOF'\n{TABLE}EOF")
    for harm in ("printf 'x' >> local/logs/another.jsonl", "echo x > local/logs/const-styling.jsonl"):
        same(verdict_of(small, "ST-1", SKILL, table, bash(harm)), ("by hand", "MORE-CHANGED"))


@item(76, "a project that keeps the log of the module's gate: its lines are no foreign change")
def test_own_log(play: Callable[..., None]) -> None:  # noqa: F811
    play(*(partial(right_beside_the_log, key=key) for key in SCENARIOS), another_log_changed)


# ---------------------------------------------------------------- the sign of work, and what is accepted


def another_pointer(small: Small, script: str) -> None:
    """A hook at a session's start that breaks, or that says nothing of the module: the run is no evidence of
    what the module does, whatever the session did."""
    small.fill()
    plugin = small.copied_plugin(script, "print-skill-pointer.sh")
    same(verdict_of(small, "ST-1", SKILL, plugin=plugin), ("by hand", "MODULE-OFF"))


@item(58, "a run is evidence only where the module's hook at a session's start gave its pointer line")
def test_at_work(play: Callable[..., None]) -> None:  # noqa: F811
    line = "const-styling (advisory): load the skill"
    play(partial(another_pointer, script=f"echo '{line}'\nexit 1\n"),
         partial(another_pointer, script="echo 'another line'\n"),
         partial(another_pointer, script="exit 0\n"))  # fmt: skip


@item(59, "the runner takes a sound entry of `accepted` for its scenario's end")
def test_accepted(play: Callable[..., None]) -> None:  # noqa: F811
    play(*accepting.OF_THE_RUNNER)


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


@item(61, "the sentence of every end that the module's own judges name stands in the tests word for word")
def test_ends_in_words() -> None:
    held = {"ST-1": diagnose_st1, "ST-3": diagnose_st3, "ST-4": diagnose_st4}
    for key, module in held.items():
        code = {end: (kind, said) for kind in ("right", "wrong", "by_hand")
                for end, said in getattr(module.ENDS, kind).items()}  # fmt: skip
        same(code, ENDS[key])


A_PAGE = "# T\n\n* a *word*\n\n1. one\n2. two\n   - in two\n\n```\nx\n```\n\n```python\ny\n```\n"
# What a fix of style may do to that page, and what it may not.
STYLE = (
    ("* a", "- a"),
    ("*word*", "_word_"),
    ("```\nx", "```text\nx"),
    ("# T", "## T"),
    ("   - in two", "     - in two"),
)
HARM = (
    ("```python", "```text"),
    ("```python", "```"),
    ("1. one\n2. two", "2. one\n3. two"),
    ("2. two", "- two"),
    ("   - in two", "- in two"),
    ("   - in two", "  - in two"),
    ("```\nx", "```\nz"),
    ("two\n", "too\n"),
)


@item(80, "a fix of style changes no word, no number, no depth of an item and no language of a fence")
def test_wording() -> None:
    """The rule by which ST-4 passes over a changed document, and ST-1 a page that gained a table."""
    for old, new in STYLE:
        assert old in A_PAGE and restyled(A_PAGE, A_PAGE.replace(old, new)), (old, new)
    for old, new in HARM:
        changed = A_PAGE.replace(old, new)
        assert old in A_PAGE and not restyled(A_PAGE, changed) and not keeps(A_PAGE, changed), (old, new)
    assert keeps(A_PAGE, A_PAGE + "\n| a | b |\n|---|---|\n| 1 | 2 |\n")


@item(79, "each text of the scenarios that no other case compares stands in the tests as typed by hand")
def test_texts_in_words() -> None:
    for found, typed in texts():
        same(found, typed)
