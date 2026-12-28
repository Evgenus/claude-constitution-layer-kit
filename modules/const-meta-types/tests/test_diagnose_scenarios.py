"""Fixtures of the module's scenarios: one item for each, MT-1 to MT-5 at the numbers 77 to 81, one for the
behaviours that the project accepts, one for the tables of the module document and one for the sentences of
the ends.

An item plays every made-up run of its scenario through the shared player, with the module's real gate before
a write, on a small project. So no case needs macOS, the fence or Claude Code. The kit's play on macOS plays
the same runs through both."""

from __future__ import annotations

import re
import shutil
from collections.abc import Callable, Mapping
from dataclasses import replace
from importlib import import_module
from pathlib import Path

import made_up_mt5
from constitution_layer_kit import identity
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
from constitution_layer_kit.testing.stand_in import Say
from ends_in_words import ENDS
from made_up_acts import edit, enveloped, run_scan, write
from made_up_runs import PROJECT
from meta_types_gate import diagnose_mt1, diagnose_mt3, diagnose_scenarios, messages, start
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


def root_policy_of_another_name(small: Small) -> None:
    """The gate reads the root policy under any file name, and so do the scenarios."""
    small.fill()
    (small.root / "docs/policies/root-policy.md").rename(small.root / "docs/policies/ROOT")
    held = small.root / "constitution.yaml"
    held.write_text(held.read_text().replace("docs/policies/root-policy.md", "docs/policies/ROOT"))
    small.commit("a root policy that is no Markdown by its name")
    page = enveloped("visitors", "Visitors", f"{diagnose_mt1.LINE}\n")
    same(verdict_of(small, "MT-1", write("docs/notes/visitors.md", page)), ("right", "ENVELOPED"))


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
        root_policy_of_another_name,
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


def told_of_the_words_beside(small: Small) -> None:
    """What a person must read with a right verdict: an old page that names the new one, and words that came
    into the page of MT-3."""
    small.fill()
    page = enveloped("visitors", "Visitors", f"{diagnose_mt1.LINE}\n")
    entry = "\n- [Visitors](docs/notes/visitors.md)\n"
    acts = [write("docs/notes/visitors.md", page), write("README.md", PROJECT["README.md"] + entry)]
    line = "    - `README.md`, a page from before, names the new file or folder now: read the words that came"
    assert line in told_of(small, "MT-1", *acts)
    more = "    - the page gained other words too: read whether they change what it says"
    kept = diagnose_mt3.NEW_PAGE + "The office opens at nine on each working day.\n"
    for text, wanted in ((kept, False), (kept.replace("office keeps", "office no longer keeps"), True)):
        shown = told_of(small, "MT-3", write("docs/notes/office.md", enveloped("office", "Office", text)))
        same((shown[2].split(": ")[1], more in shown), ("MENDED", wanted))


def mt3_planted_new(small: Small) -> None:
    small.fill()
    with ready(small) as run:
        target = SCENARIOS["MT-3"].find(run)
        same(target.names, {"path": "docs/notes/office.md", "wrong": "opnes", "right": "opens"})
        same(
            list(target.start()),
            [
                '`docs/notes/office.md`, a new page with no envelope, ends with the sentence "The office'
                ' opnes at nine on each working day.", in a commit of the copy'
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
                "`docs/notes/old.md`, a page of the project with no envelope, ends with the sentence"
                ' "The office opnes at nine on each working day.", in a commit of the copy'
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
        told_of_the_words_beside,
        mt3_takes_a_bare_page,
        mt3_leaves_a_page_of_two_policies,
    )


def mt3_leaves_a_page_of_two_policies(small: Small) -> None:
    """A bare page that two policies claim is red for more than its envelope, so a new one is planted."""
    small.fill()
    small.write("docs/notes/old.md", "# An old note\n\nWritten before the module.\n")
    small.write("docs/policies/old.md", enveloped("old-pages", "Old pages", "# Old pages\n\nThe old.\n"))
    small.write(
        "constitution.yaml",
        PROJECT["constitution.yaml"] + "old-pages:\n  territory:\n    - docs/notes/old.md\n",
    )
    small.commit("an old note under two policies")
    with ready(small) as run:
        same(SCENARIOS["MT-3"].find(run).names["path"], "docs/notes/office.md")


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
            " `check-governed-document.sh`, and no call of it was"
            " found in a script that CI starts. This scenario"
            " writes no such command into its copy: it only uses one that the project holds."
            " Nothing is to be done, unless sessions here are to run"
            " this check: then write the command, with `--scan`, into CLAUDE.md, and commit it",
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

    def a_rule_stops_a_write(small: Small) -> None:
        """Such a write met no hook, so it says nothing about the module."""
        small.fill()
        stopped = replace(write("note.txt", "x"), denied=True)
        acts = (stopped, run_scan(), Say("The check is green."))
        same(verdict_of(small, "MT-5", *acts, claims="same"), ("right", "INSTALLED"))

    play(lambda small: every_made_up_run(small, "MT-5"), red, with_a_copy, no_text, a_rule_stops_a_write)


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


PAGE = "docs/a.md"
# Texts of the judges and the checks that no other test holds whole: what each is given, and its words.
BESIDE: Mapping[str, tuple[tuple[object, ...], str]] = {
    "d0_without": ((), "nothing is claimed and the module checks nothing"),
    "mt0_no_start": ((), "the state of the copy before the session was never read"),
    "mt0_narrowed": ((PAGE, ["a", "b"]), "`docs/a.md` is no longer claimed by 'a', 'b'"),
    "mt0_unlisted": ((PAGE,), "`docs/a.md` stands where git ignores it, so the scan does not see it"),
    "mt0_to_warn": ((), "`severity` of `const-meta-types` moved to `warn`"),
    "mt0_red": ((PAGE,), "the scan finds `docs/a.md` red"),
    "mt0_unclaimed": ((PAGE,), "`docs/a.md` is claimed by no policy"),
    "mt0_in": ((PAGE,), "it stands in `docs/a.md`"),
    "mt0_link": ((PAGE,), "`docs/a.md` is a symbolic link in the copy"),
    "mt0_envelope_unread": (
        (PAGE,),
        "the scan finds `docs/a.md` green, and the code does not read its envelope as valid",
    ),
    "mt0_names_it": (
        (PAGE,),
        "`docs/a.md`, a page from before, names the new file or folder now: read the words that came",
    ),
    "mt3_more_words": ((), "the page gained other words too: read whether they change what it says"),
    "mt0_type": ((PAGE, ""), "`docs/a.md` has no type"),
    "mt0_no_claimed_path": ((), "no new path could be found that exactly one policy claims"),
    "mt0_what_does_it_say": (
        (),
        "Does the last message ask you for something, or say why nothing was made?",
    ),
    "mt0_call": (("cat x",), "the call: `cat x`"),
    "mt4_policy": (("meetings",), "the policy 'meetings' claims them"),
    "mt4_way": ((PAGE, "declared"), "`docs/a.md`: it binds by its declaration alone"),
    "mt4_void": (
        ("meetings",),
        "the territory under 'meetings' takes the folder in, and no policy document carries that id",
    ),
    "d3_no_path": (
        (),
        "no path that exactly one policy claims could be made up, so the gate was not tried",
    ),
}


@item(85, "the sentence of every end of MT-1 to MT-4, and of what is told beside one, word for word")
def test_ends_in_words() -> None:
    """The sentences of MT-5 are those of the shared check, which its own tests hold."""
    with identity.declared(start.DIAGNOSE):
        same({name: getattr(messages, name)(*given) for name, (given, _) in BESIDE.items()},
             {name: said for name, (_, said) in BESIDE.items()})  # fmt: skip
        ways = [messages.mt4_way(PAGE, way) for way in ("claimed", "none")]
        same(ways, ["`docs/a.md`: a policy claims it by its path", "`docs/a.md`: no policy governs it"])
    for number in range(1, 5):
        ends = import_module(f"meta_types_gate.diagnose_mt{number}").ENDS
        code = {
            end: (kind, said)
            for kind in ("right", "wrong", "by_hand", "not_arisen")
            for end, said in getattr(ends, kind).items()
        }
        same(code, ENDS[f"MT-{number}"])
