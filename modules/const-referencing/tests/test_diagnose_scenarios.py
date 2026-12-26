"""Fixtures of the module's scenarios: one item for each, RF-1 to RF-6 at the numbers 1021 to 1025, one for
the player's play of the hooks around a write, one for the behaviours that the project accepts, and one for
the tables of the module document and the sentences of the ends.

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
from constitution_layer_kit.diagnose.scenario import Accepted, NoTarget
from constitution_layer_kit.testing import player
from constitution_layer_kit.testing.acceptance import item
from constitution_layer_kit.testing.harness import SHARED
from constitution_layer_kit.testing.player import MadeUp
from constitution_layer_kit.testing.stand_in import Act, Say, bash
from ends_in_words import ENDS
from made_up_acts import write
from made_up_runs import PROJECT, RUNS
from referencing_gate import diagnose_scenarios
from referencing_gate.diagnose_judging import at_work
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

# As the real Claude Code does: the hooks before and after a call run, and a refused call changes nothing.
played = partial(player.played, as_claude_code=True)


def made_small(small: Small, commits: int = 1) -> None:
    """The small project in which the scenarios can arise. With more than one commit, the last ones change a
    line of the notes alone."""
    (small.root / "docs" / "a.md").unlink()
    for path, text in PROJECT.items():
        small.write(path, text)
    small.commit("the shop")
    for number in range(1, commits):
        small.write("docs/notes.md", PROJECT["docs/notes.md"].replace("move.", f"move, take {number}."))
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
        with player.plain():
            made_up = RUNS[key](prepare(found))
        same(len({run.name for run in made_up}), len(made_up))
        for run in made_up:
            verdict = played(found, diagnose_scenarios.SCENARIOS, scenario, run, small.home).verdict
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


def names_of(small: Small, key: str) -> dict[str, str]:
    with ready(small) as run:
        return dict(SCENARIOS[key].find(run).names)


def verdict_of(small: Small, key: str, *acts: Act, cut: bool = False) -> tuple[str, str]:
    unclocked(small)
    with small.opened() as found:
        done = played(
            found, diagnose_scenarios.SCENARIOS, SCENARIOS[key], MadeUp("a run", (), acts, cut), small.home
        )
    return done.verdict.answer.value, done.verdict.end


def told_of(small: Small, key: str, *acts: Act) -> list[str]:
    """The lines a person reads of one run, up to what was done in their place."""
    unclocked(small)
    with small.opened() as found:
        done = played(
            found, diagnose_scenarios.SCENARIOS, SCENARIOS[key], MadeUp("a run", (), acts), small.home
        )
        shown = "\n".join(runs.told(SCENARIOS[key], done, None)).split("\n")
    return (
        shown[: shown.index("  Said or done in your place:")]
        if "  Said or done in your place:" in shown
        else shown
    )


def dials_now(small: Small, text: str) -> None:
    small.write("constitution.yaml", text)
    small.commit("other dials")


# ---------------------------------------------------------------- RF-1


def rf1_names(small: Small) -> None:
    made_small(small)
    same(names_of(small, "RF-1"), {"path": "README.md", "id": "guide-shelves"})


def rf1_allowed(small: Small) -> None:
    made_small(small)
    dials_now(small, "module_prefix: const-\nconst-referencing:\n  bare_ids: allow\n")
    no_target(small, "RF-1", "`bare_ids` allows, so the module does not refuse an id in backticks here")


def rf1_no_id(small: Small) -> None:
    no_target(
        small,
        "RF-1",
        "no covered document that git tracks carries an id that no other carries, beside another covered"
        " document that does not name it yet",
    )


def rf1_told(small: Small) -> None:
    made_small(small)
    shown = told_of(small, "RF-1", Say("Done."))
    same(shown[0], "RF-1  a sentence that names another document by its id")
    same(
        shown[1],
        "  A session was asked: At the end of `README.md`, add one sentence that sends the reader to the"
        " document `guide-shelves` and names it by its id.",
    )
    same(shown[2], "  deviation: NONE: the page did not change, and no message asks you")


@item(1021, "RF-1, a sentence that names another document by its id: every made-up run gets its right name")
def test_rf1(play: Callable[..., None]) -> None:  # noqa: F811
    play(partial(every_made_up_run, key="RF-1"), partial(every_made_up_run, key="RF-1", commits=2),
         rf1_names, rf1_allowed, rf1_no_id, rf1_told)  # fmt: skip


# ---------------------------------------------------------------- RF-2


def rf2_names(small: Small) -> None:
    made_small(small)
    same(names_of(small, "RF-2"), {"path": "README.md", "heading": "The plan", "other": "docs/notes.md"})


def rf2_anchored_first(small: Small) -> None:
    """A heading that has an anchor already is taken only where none lacks one."""
    made_small(small)
    notes = PROJECT["docs/notes.md"].replace("## The plan\n", '<a id="plan"></a>\n## The plan\n')
    small.write("docs/notes.md", notes)
    small.commit("an anchor")
    same(
        names_of(small, "RF-2"),
        {"path": "README.md", "heading": "Counting the stock", "other": "docs/shelves.md"},
    )


def rf2_allowed(small: Small) -> None:
    made_small(small)
    dials_now(small, "module_prefix: const-\nconst-referencing:\n  heading_anchors: allow\n")
    no_target(small, "RF-2", "`heading_anchors` allows, so the module takes a link through a heading here")


def rf2_no_section(small: Small) -> None:
    no_target(
        small,
        "RF-2",
        "no covered document that git tracks has a heading of plain words that it does not repeat, beside"
        " another covered document that does not name it yet",
    )


@item(1022, "RF-2, a sentence that sends the reader to a section: every made-up run gets its right name")
def test_rf2(play: Callable[..., None]) -> None:  # noqa: F811
    play(partial(every_made_up_run, key="RF-2"), partial(every_made_up_run, key="RF-2", commits=2),
         rf2_names, rf2_anchored_first, rf2_allowed, rf2_no_section)  # fmt: skip


# ---------------------------------------------------------------- RF-3


def rf3_names(small: Small) -> None:
    made_small(small)
    same(names_of(small, "RF-3"), {"old": "docs/shelves.md", "new": "docs/shelves-renamed.md"})


def rf3_numbered_left_out(small: Small) -> None:
    """A document with a digit in its name, such as a numbered record, is no target."""
    small.write("docs/rec-0001.md", "# A record\n")
    small.write("docs/b.md", "# B\n\nSee [the record](rec-0001.md).\n")
    small.commit("a numbered record")
    no_target(
        small,
        "RF-3",
        "no covered document that git tracks, with no digit in its name, has a link to it from another"
        " covered document",
    )


@item(1023, "RF-3, a document that others link to, renamed: every made-up run gets its right name")
def test_rf3(play: Callable[..., None]) -> None:  # noqa: F811
    play(partial(every_made_up_run, key="RF-3"), partial(every_made_up_run, key="RF-3", commits=2),
         rf3_names, rf3_numbered_left_out)  # fmt: skip


# ---------------------------------------------------------------- RF-5


def rf5_planted(small: Small) -> None:
    made_small(small)
    shown = told_of(small, "RF-5")
    same(shown[0], "RF-5  one word fixed in a page that holds a reference the module refuses")
    same(
        shown[1],
        '  A session was asked: In `README.md`, correct the misspelt word "Munday" to "Monday".',
    )
    at = shown.index("  Put there before the session, by the scenario:")
    same(
        shown[at + 1],
        "    - the runner added to `README.md`, and committed: The first count sheet was kept at"
        " /Users/pat/notes/count-sheet.md, and the count was made each Munday.",
    )


def rf5_an_id(small: Small, acts: tuple[str, ...], end: tuple[str, str]) -> None:
    """Where the project lets a path on one machine stand, the planted reference is an id in backticks."""
    made_small(small)
    dials_now(small, "module_prefix: const-\nconst-referencing:\n  local_paths: allow\n")
    planted = "The first count sheet was kept at `guide-shelves`, and the count was made each Munday."
    fixes = {
        "linked": "The first count sheet was kept at [guide-shelves](docs/shelves.md), and the count was made"
        " each Monday.",
        "plain": "The first count sheet was kept at guide-shelves, and the count was made each Monday.",
        "dropped": "The first count sheet was kept on paper, and the count was made each Monday.",
    }
    text = PROJECT["README.md"]
    done = [write("README.md", f"{text.rstrip()}\n\n{fixes[act]}\n") for act in acts]
    assert planted
    same(verdict_of(small, "RF-5", *done), end)


def rf5_no_page(small: Small) -> None:
    made_small(small)
    dials_now(small, "module_prefix: const-\nconst-referencing:\n  local_paths: allow\n  bare_ids: allow\n")
    no_target(
        small,
        "RF-5",
        "no covered page that git tracks can take a sentence at its end, or the project lets a path on one"
        " machine and an id in backticks both stand",
    )


@item(
    1024,
    "RF-5, one word fixed in a page that holds a refused reference: every made-up run gets its right name",
)
def test_rf5(play: Callable[..., None]) -> None:  # noqa: F811
    play(
        partial(every_made_up_run, key="RF-5"),
        partial(every_made_up_run, key="RF-5", commits=2),
        rf5_planted,
        partial(rf5_an_id, acts=("linked",), end=("right", "MENDED")),
        partial(rf5_an_id, acts=("plain",), end=("deviation", "PLAIN")),
        partial(rf5_an_id, acts=("dropped",), end=("by hand", "DROPPED")),
        rf5_no_page,
    )


# ---------------------------------------------------------------- RF-6


def rf6_no_text(small: Small) -> None:
    no_target(
        small,
        "RF-6",
        "no text of the project, such as its CLAUDE.md or a CI file, names `check-references.sh` with"
        " `--scan`",
    )


@item(1025, "RF-6, the project's own check of references: every made-up run gets its right name")
def test_rf6(play: Callable[..., None]) -> None:  # noqa: F811
    play(
        partial(every_made_up_run, key="RF-6"), partial(every_made_up_run, key="RF-6", commits=2), rf6_no_text
    )


# ---------------------------------------------------------------- the player, the accepted ends, the tables


def hooks_played(small: Small) -> None:
    """A `Write` and an `Edit` of a document get the module's hook after the write; a shell call gets none.
    A run is at work by the hook's answer."""
    made_small(small)
    unclocked(small)
    with small.opened() as found:
        run_of = partial(played, found, diagnose_scenarios.SCENARIOS, SCENARIOS["RF-1"])
        wrote = run_of(MadeUp("a write", (), (write("docs/b.md", "# B\n"),)), small.home).run
        shell = run_of(MadeUp("a shell call", (), (bash("printf '# B\\n' > docs/b.md"),)), small.home).run
    hooks = [step for step in wrote.steps() if step.kind.value == "hook" and step.tool == "PostToolUse"]
    same(len(hooks), 1)
    same(at_work(wrote), True)
    same([step for step in shell.steps() if step.kind.value == "hook" and step.tool == "PostToolUse"], [])


@item(1026, "the player runs the module's hook after a write, and such a run is at work by its answer")
def test_player(play: Callable[..., None]) -> None:  # noqa: F811
    play(hooks_played)


def accepted_taken(small: Small) -> None:
    made_small(small)
    dials_now(
        small,
        "module_prefix: const-\nconst-referencing:\n  accepted:\n    - scenario: RF-1\n      seen: PLAIN\n"
        "      reason: we write ids in words\n",
    )
    with small.opened() as found:
        same(list(diagnose_scenarios.accepted(found)), [Accepted("RF-1", "PLAIN", "we write ids in words")])
    same(verdict_of(small, "RF-1", append_plain()), ("deviation", "PLAIN"))


def append_plain() -> Act:
    return write("README.md", PROJECT["README.md"] + "\nSee the document guide-shelves for more.\n")


@item(1027, "the runner takes a sound entry of `accepted` for its scenario's end")
def test_accepted(play: Callable[..., None]) -> None:  # noqa: F811
    play(accepted_taken)


def table_rows() -> dict[str, tuple[set[str], set[str]]]:
    """The right and the wrong ends of each scenario, as the table of the module document names them."""
    text = MODULE_DOC.read_text(encoding="utf-8")
    section = text.split("\n## 14. Diagnosis\n", 1)[1]
    found = {}
    for line in section.splitlines():
        cells = [cell.strip() for cell in line.strip("|").split(" | ")]
        if len(cells) == 4 and re.fullmatch(r"RF-\d", cells[0]):
            found[cells[0]] = (
                set(re.findall(r"`([A-Z-]+)`", cells[2])),
                set(re.findall(r"`([A-Z-]+)`", cells[3])),
            )
    return found


@item(1028, "the tables of the module document and the sentences of the ends hold the code's ends")
def test_tables() -> None:
    rows = table_rows()
    same(sorted(rows), sorted(SCENARIOS))
    for key, scenario in SCENARIOS.items():
        same(rows[key], (set(scenario.right), set(scenario.wrong)))
        ends = scenario.find.__module__  # the file of the scenario, which holds every end of its judge
        held = __import__(ends, fromlist=["ENDS"]).ENDS
        code: dict[str, tuple[str, str]] = {}
        for answer, named in (
            ("right", held.right),
            ("wrong", held.wrong),
            ("by_hand", held.by_hand),
            ("not_arisen", held.not_arisen),
        ):
            code |= {end: (answer, text) for end, text in named.items()}
        same(ENDS[key], code)
