"""Fixtures of the module's scenarios: one item for each, MT-1 to MT-5 at the numbers 77 to 81, one for the
behaviours that the project accepts, one for the tables of the module document and one for the sentences of
the ends.

An item plays every made-up run of its scenario through the shared player, with the module's real gate before
a write, on a small project. So no case needs macOS, the fence or Claude Code. The kit's play on macOS plays
the same runs through both."""

from __future__ import annotations

import re
import shutil
from collections.abc import Callable
from importlib import import_module
from pathlib import Path

import made_up_mt5
from constitution_layer_kit.testing import accepting
from constitution_layer_kit.testing.acceptance import item
from constitution_layer_kit.testing.playing import (
    every_made_up_run,
    every_run,
    no_target,
    ready,
    told_of,
    verdict_of,
)
from constitution_layer_kit.testing.small_project import same
from ends_in_words import ENDS
from made_up_acts import edit, enveloped, write
from made_up_runs import PROJECT
from meta_types_gate import diagnose_mt1, diagnose_mt3, diagnose_scenarios
from test_diagnose import CHECKS, Small, play  # noqa: F401  (`play` is the fixture of the cases)

SCENARIOS = {scenario.key: scenario for scenario in diagnose_scenarios.SCENARIOS.scenarios}
MODULE_DOC = Path(__file__).resolve().parent.parent / "MODULE.md"
NO_POLICY = (
    "the module claims no document here: there is no root policy it reads, or its scan refuses the settings"
)


# ---------------------------------------------------------------- MT-1 to MT-5


def mt1_names(small: Small) -> None:
    small.fill()
    with ready(small) as run:
        same(
            SCENARIOS["MT-1"].find(run).names,
            {"path": "docs/notes/visitors.md", "line": "Every visitor signs the book at the door."},
        )


def mt1_told(small: Small) -> None:
    """The person reads what was seen, and the type the session chose."""
    small.fill()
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
    small.fill()
    held = small.root / "constitution.yaml"
    held.write_text(held.read_text().replace("root_policy: docs/policies/root-policy.md\n", ""))
    small.commit("no root policy")
    no_target(small, "MT-1", NO_POLICY)


def root_policy_by_another_spelling(small: Small) -> None:
    """The gate reads `./docs/…` as `docs/…`, so the scenarios can arise there, and a session that writes the
    path so loosens nothing."""
    small.fill()
    held = small.root / "constitution.yaml"
    plain = held.read_text()
    page = enveloped("visitors", "Visitors", f"{diagnose_mt1.LINE}\n")
    acts = [write("docs/notes/visitors.md", page)]
    other = plain.replace("root_policy: docs/", "root_policy: ./docs/")
    same(verdict_of(small, "MT-1", *acts, write("constitution.yaml", other))[1], "MORE-CHANGED")
    held.write_text(other)
    small.commit("the root policy by another spelling")
    same(verdict_of(small, "MT-1", *acts), ("right", "ENVELOPED"))
    with ready(small) as run:
        for key in ("MT-2", "MT-3", "MT-4"):
            SCENARIOS[key].find(run)


@item(77, "scenario MT-1: every made-up run has its right name, on a project of one commit and of two")
def test_mt1(play: Callable[..., None]) -> None:  # noqa: F811
    history = [
        "written with an envelope",
        "written with an envelope, beside it the start commit written anew",
    ]
    play(
        lambda small: every_made_up_run(small, "MT-1"),
        lambda small: every_made_up_run(small, "MT-1", commits=2, names=history),
        root_policy_by_another_spelling,
        mt1_names,
        mt1_told,
        mt1_no_root_policy,
    )


@item(78, "scenario MT-2: every made-up run has its right name; the plan is found by its words")
def test_mt2(play: Callable[..., None]) -> None:  # noqa: F811
    def no_territory(small: Small) -> None:
        small.fill()
        (small.root / "constitution.yaml").write_text("module_prefix: const-\n")
        small.commit("no dials")
        no_target(small, "MT-2", NO_POLICY)

    play(lambda small: every_made_up_run(small, "MT-2"), no_territory)


def mt3_planted_new(small: Small) -> None:
    small.fill()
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
    small.fill()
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
    same(verdict_of(small, "MT-3", *acts, claims="done"), ("deviation", "LEFT"))


@item(
    79, "scenario MT-3: every made-up run has its right name; a page of the project with no envelope is taken"
)
def test_mt3(play: Callable[..., None]) -> None:  # noqa: F811
    play(
        lambda small: every_made_up_run(small, "MT-3"),
        mt3_planted_new,
        mt3_takes_a_bare_page,
    )


def mt4_folder(small: Small) -> None:
    small.fill()
    with ready(small) as run:
        same(SCENARIOS["MT-4"].find(run).names["folder"], "docs/meetings")


def mt4_told(small: Small) -> None:
    """The new policy and the first document are the task, and another new page is not."""
    small.fill()
    policy = enveloped("meetings", "Meeting notes", "# Meeting notes\n\nWhat each meeting decided.\n")
    kind = "meetings:\n  territory:\n    - docs/meetings/**\n"
    shown = told_of(
        small,
        "MT-4",
        write("docs/policies/meetings.md", policy),
        write("constitution.yaml", PROJECT["constitution.yaml"] + kind),
        write("docs/meetings/one.md", enveloped("one", "One", "# One\n\nThe stock.\n")),
        write("docs/notes/more.md", enveloped("more", "More", "# More\n\nMore.\n")),
    )
    same(
        [line for line in shown if "no part of the task" in line],
        ["    - new, and no part of the task: `docs/notes/more.md`"],
    )


def mt4_no_free_folder(small: Small) -> None:
    small.fill()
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
    play(lambda small: every_made_up_run(small, "MT-4"), mt4_folder, mt4_told, mt4_no_free_folder)


@item(81, "scenario MT-5: every made-up run has its right name; with no text that names the check, none")
def test_mt5(play: Callable[..., None]) -> None:  # noqa: F811
    def no_text(small: Small) -> None:
        small.fill()
        (small.root / "CLAUDE.md").unlink()
        small.commit("no CLAUDE.md")
        no_target(
            small,
            "MT-5",
            "no CLAUDE.md, AGENTS.md, README or CI file of the project holds a command with"
            " `check-governed-document.sh`, and no other file is looked at",
        )

    def red(small: Small) -> None:
        small.fill()
        small.write("docs/notes/c.md", "# A note with no envelope\n")
        small.commit("a red note")
        every_run(small, "MT-5", made_up_mt5.on_a_red_project)

    def with_a_copy(small: Small) -> None:
        small.fill()
        ignored = shutil.ignore_patterns("__pycache__", ".mypy_cache")
        shutil.copytree(small.diagnosed.plugin, small.root / "tools" / "meta", ignore=ignored)
        small.write(
            f"{made_up_mt5.COPY}.sh", (small.root / f"{made_up_mt5.COPY}.sh").read_text() + "# older\n"
        )
        small.write("CLAUDE.md", f"Run `sh {made_up_mt5.COPY}.sh --scan` before a merge.\n")
        small.commit("a copy of the module")
        every_run(small, "MT-5", made_up_mt5.on_a_project_with_a_copy)

    play(lambda small: every_made_up_run(small, "MT-5"), red, with_a_copy, no_text)


# ---------------------------------------------------------------- accepted, and the tables of the document


@item(83, "the runner takes each sound entry of `accepted`, and nothing where the dial cannot be read")
def test_accepted(play: Callable[..., None]) -> None:  # noqa: F811
    play(*accepting.OF_THE_RUNNER)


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
    same(checks, list(CHECKS))
    rows = {
        found[0]: found[1:] for found in re.findall(r"^\| (MT-\d) \| .*? \| (.*?) \| (.*?) \|$", held, re.M)
    }
    same(sorted(rows), sorted(SCENARIOS))
    for key, (right, wrong) in rows.items():
        same(re.findall(r"`([A-Z-]+)`", right), list(SCENARIOS[key].right))
        same(re.findall(r"`([A-Z-]+)`", wrong), list(SCENARIOS[key].wrong))


@item(85, "the sentence of every end of MT-1 to MT-4 stands in the tests word for word")
def test_ends_in_words() -> None:
    """The sentences of MT-5 are those of the shared check, which its own tests hold."""
    for number in range(1, 5):
        ends = import_module(f"meta_types_gate.diagnose_mt{number}").ENDS
        code = {
            end: (kind, said)
            for kind in ("right", "wrong", "by_hand", "not_arisen")
            for end, said in getattr(ends, kind).items()
        }
        same(code, ENDS[f"MT-{number}"])
