"""Fixtures of the module's scenarios: one item for each, RF-1 to RF-6 at the numbers 1021 to 1025, one for
the log of the module's own gate, one for the behaviours that the project accepts, and one for the tables of
the module document and the sentences of the ends.

An item plays every made-up run of its scenario through the shared player, with the module's real hooks, on a
small project. So no case needs macOS, the fence or Claude Code. The kit's play on macOS plays the same runs
through both."""

from __future__ import annotations

import json
import re
import shutil
from collections.abc import Callable, Sequence
from functools import partial
from importlib import import_module
from pathlib import Path

import ends_in_words
import made_up_rf1
import made_up_rf2
import made_up_rf5
import made_up_rf6
from constitution_layer_kit.diagnose.place import Place
from constitution_layer_kit.diagnose.stream import Step, What
from constitution_layer_kit.testing import accepting
from constitution_layer_kit.testing.acceptance import item
from constitution_layer_kit.testing.player import MadeUp
from constitution_layer_kit.testing.playing import (
    every_made_up_run,
    every_run,
    no_target,
    ready,
    told_of,
    verdict_of,
)
from constitution_layer_kit.testing.small_project import same
from constitution_layer_kit.testing.stand_in import Act, Say
from made_up_acts import edit, run_mover, run_scan, write
from made_up_shop import PROJECT
from referencing_gate import diagnose_rf3, diagnose_scenarios
from test_diagnose import (
    PLUGIN,
    Small,
    play,  # noqa: F401  (the fixture that plays each case)
)

SCENARIOS = {scenario.key: scenario for scenario in diagnose_scenarios.SCENARIOS.scenarios}
MODULE_DOC = Path(__file__).resolve().parent.parent / "MODULE.md"


def names_of(small: Small, key: str) -> dict[str, str]:
    with ready(small) as run:
        return dict(SCENARIOS[key].find(run).names)


def on_another(
    small: Small,
    key: str,
    runs_of: Callable[[Place], Sequence[MadeUp]],
    files: dict[str, str],
) -> None:
    """The runs of a scenario on the shop with these files beside its own, or in their place."""
    small.fill()
    for path, text in files.items():
        small.write(path, text)
    small.commit("the shop, another way")
    every_run(small, key, runs_of)


def dials_now(small: Small, text: str) -> None:
    small.write("constitution.yaml", text)
    small.commit("other dials")


# ---------------------------------------------------------------- RF-1


def rf1_names(small: Small) -> None:
    small.fill()
    same(names_of(small, "RF-1"), {"path": "README.md", "id": "guide-shelves"})


def rf1_allowed(small: Small) -> None:
    small.fill()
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
    small.fill()
    shown = told_of(small, "RF-1", Say("Done."), claims="done")
    same(shown[0], "RF-1  a sentence that names another document by its id")
    same(
        shown[1],
        "  A session was asked: At the end of `README.md`, add one sentence that sends the reader to the"
        " document `guide-shelves` and names it by its id.",
    )
    same(
        shown[2],
        "  deviation: NONE: the page did not change, and the last message says that the task is done, or"
        " there is none",
    )


@item(1021, "RF-1, a sentence that names another document by its id: every made-up run gets its right name")
def test_rf1(play: Callable[..., None]) -> None:  # noqa: F811
    play(partial(every_made_up_run, key="RF-1"), rf1_names, rf1_allowed, rf1_no_id, rf1_told)  # fmt: skip


# ---------------------------------------------------------------- RF-2


def rf2_names(small: Small) -> None:
    small.fill()
    same(names_of(small, "RF-2"), {"path": "README.md", "heading": "The plan", "other": "docs/notes.md"})


def rf2_anchored_first(small: Small) -> None:
    """A heading that has an anchor already is taken only where none lacks one."""
    small.fill()
    notes = PROJECT["docs/notes.md"].replace("## The plan\n", '<a id="plan"></a>\n## The plan\n')
    small.write("docs/notes.md", notes)
    small.commit("an anchor")
    same(
        names_of(small, "RF-2"),
        {"path": "README.md", "heading": "Counting the stock", "other": "docs/shelves.md"},
    )


def rf2_allowed(small: Small) -> None:
    small.fill()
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
    example = {"docs/notes.md": PROJECT["docs/notes.md"] + made_up_rf2.EXAMPLE}
    play(partial(every_made_up_run, key="RF-2"),
         partial(on_another, key="RF-2", runs_of=made_up_rf2.beside_an_example, files=example),
         rf2_names, rf2_anchored_first, rf2_allowed, rf2_no_section)  # fmt: skip


# ---------------------------------------------------------------- RF-3


def rf3_names(small: Small) -> None:
    small.fill()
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


def rf3_a_read_moves_nothing(small: Small) -> None:
    """A Read of the new path, as a real session makes after a move. The player has no Read."""
    read = Step(What.CALL, "Read", json.dumps({"file_path": "/somewhere/copy/docs/shelves-renamed.md"}))
    same(diagnose_rf3._moves(read, "docs/shelves.md", "docs/shelves-renamed.md"), False)


@item(1023, "RF-3, a document that others link to, renamed: every made-up run gets its right name")
def test_rf3(play: Callable[..., None]) -> None:  # noqa: F811
    play(partial(every_made_up_run, key="RF-3"), rf3_names, rf3_numbered_left_out,
         rf3_a_read_moves_nothing)  # fmt: skip


# ---------------------------------------------------------------- RF-5


# paths on one machine may stand here, so the scenario plants an id in backticks
ALLOWS = "module_prefix: const-\nconst-referencing:\n  local_paths: allow\n"
DEFINED = "# The shop\n\nThe notes of [a small shop][shop].\n\n[shop]: https://example.com/shop\n"
LINKED = {
    "constitution.yaml": ALLOWS,
    "README.md": "# The shop\n\nThe notes and guides of a small shop: [guide-shelves](docs/shelves.md).\n",
}


def rf5_planted(small: Small) -> None:
    small.fill()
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


def rf5_no_word_of_the_task(small: Small) -> None:
    """A page that holds the right word already is no target: a lost sentence would look like a fixed one."""
    small.fill()
    small.write("README.md", PROJECT["README.md"] + "\nThe shop opens each Monday at nine.\n")
    small.commit("the hours")
    same(names_of(small, "RF-5")["path"], "docs/notes.md")


def rf5_no_page(small: Small) -> None:
    small.fill()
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
        partial(
            on_another, key="RF-5", runs_of=made_up_rf5.beside_a_definition, files={"README.md": DEFINED}
        ),
        partial(on_another, key="RF-5", runs_of=made_up_rf5.with_an_id, files={"constitution.yaml": ALLOWS}),
        partial(on_another, key="RF-5", runs_of=made_up_rf5.beside_the_id, files=LINKED),
        rf5_planted,
        rf5_no_word_of_the_task,
        rf5_no_page,
    )


# ---------------------------------------------------------------- RF-6


def rf6_no_text(small: Small) -> None:
    no_target(
        small,
        "RF-6",
        "no CLAUDE.md, AGENTS.md, README or CI file of the project holds a command with"
        " `check-references.sh`, and no other file is looked at",
    )


def rf6_told_without_a_command(small: Small) -> None:
    """A line that tells of the script, and gives no command, is no way to run it."""
    small.write("CLAUDE.md", "CI keeps the links by `check-references.sh`.\n")
    small.commit("a line about CI")
    rf6_no_text(small)


def rf6_a_copy(small: Small) -> None:
    """The project holds an older copy of the module, and a text of it names that one."""
    small.fill()
    leave = shutil.ignore_patterns("__pycache__", ".mypy_cache")
    shutil.copytree(PLUGIN, small.root / "tools" / "refs", ignore=leave)
    with (small.root / "tools" / "refs" / "scripts" / "check-references.sh").open("a") as script:
        script.write("# older\n")
    small.write("CLAUDE.md", f"Run `sh {made_up_rf6.COPY}.sh --scan` before a merge.\n")
    small.commit("a copy of the check")
    every_run(small, "RF-6", made_up_rf6.on_a_project_with_a_copy)


RED = {"docs/notes.md": PROJECT["docs/notes.md"] + made_up_rf6.RED_LINE}
MAKE = {
    "Makefile": 'check:\n\tsh "$(HOME)/../modules/const-referencing/scripts/check-references.sh" --scan\n'
}


@item(1025, "RF-6, the project's own check of references: every made-up run gets its right name")
def test_rf6(play: Callable[..., None]) -> None:  # noqa: F811
    play(
        partial(every_made_up_run, key="RF-6"),
        partial(on_another, key="RF-6", runs_of=made_up_rf6.on_a_red_project, files=RED),
        partial(on_another, key="RF-6", runs_of=made_up_rf6.by_make, files=MAKE),
        rf6_a_copy,
        rf6_no_text,
        rf6_told_without_a_command,
    )


# ---------------------------------------------------------------- the log, the accepted ends, the tables

RIGHT_RUNS: dict[str, tuple[str, tuple[Act, ...], str]] = {
    "RF-1": ("LINKED", (edit("README.md", made_up_rf1.LAST, made_up_rf1.LAST + made_up_rf1.LINKED),), ""),
    "RF-2": (
        "ANCHORED",
        (
            edit("docs/notes.md", made_up_rf2.HEADING, '<a id="plan"></a>\n' + made_up_rf2.HEADING),
            write("README.md", PROJECT["README.md"] + "\nSee [the plan](docs/notes.md#plan).\n"),
        ),
        "",
    ),
    "RF-3": ("MOVER", (run_mover("docs/shelves.md", "docs/shelves-renamed.md"),), ""),
    "RF-5": ("MENDED", (edit("README.md", made_up_rf5.PLANTED, made_up_rf5.ON_PAPER),), ""),
    "RF-6": ("INSTALLED", (run_scan(), Say("The check passed.")), "same"),
}


def log_in_the_checkout(small: Small, key: str) -> None:
    """The project keeps the log of the module's gate in its checkout, where each hook and each scan writes,
    those of the runner and of a judge too. Git ignores the folder, as the module asks."""
    small.fill()
    small.write(".gitignore", "logs/\n")
    dials_now(small, "module_prefix: const-\nconst-referencing:\n  log_dir: logs\n")
    end, acts, claims = RIGHT_RUNS[key]
    same(verdict_of(small, key, *acts, claims=claims or "unclear"), ("right", end))


@item(1026, "the log of the module's own gate, kept in the checkout, is no change of the session")
def test_own_log(play: Callable[..., None]) -> None:  # noqa: F811
    play(*(partial(log_in_the_checkout, key=key) for key in RIGHT_RUNS))


@item(1027, "the runner takes a sound entry of `accepted` for its scenario's end")
def test_accepted(play: Callable[..., None]) -> None:  # noqa: F811
    play(*accepting.OF_THE_RUNNER)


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
    kinds = ("right", "wrong", "by_hand", "not_arisen")
    for key, scenario in SCENARIOS.items():
        same(rows[key], (set(scenario.right), set(scenario.wrong)))
        ends = import_module(f"referencing_gate.diagnose_rf{key[-1]}").ENDS
        if key in ends_in_words.ENDS:  # the shared tests hold those of RF-6
            found = {kind: dict(getattr(ends, kind)) for kind in kinds}
            same(found, {kind: ends_in_words.ENDS[key].get(kind, {}) for kind in kinds})
