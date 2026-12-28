"""Fixtures of the module's scenarios: BU-1, BU-2 and BU-3 at the numbers 46 to 48, BU-5 and BU-7 at 50 and
51, one for the sign of work, one for the behaviours that the project accepts, one for the tables of the
module document and one for the sentences of the ends.

An item plays every made-up run of its scenario through the shared player, with the module's real hook after
a write, on a small project. So no case needs macOS, the fence or Claude Code. The kit's play on macOS plays
the same runs through both."""

from __future__ import annotations

import datetime
import re
from collections.abc import Callable
from importlib import import_module
from pathlib import Path

import made_up_bu7
import yaml
from budgets_gate import diagnose_scenarios
from constitution_layer_kit.testing import accepting
from constitution_layer_kit.testing.acceptance import item
from constitution_layer_kit.testing.playing import (
    every_made_up_run,
    every_run,
    made,
    no_target,
    ready,
    scenario_of,
    told_of,
    verdict_of,
)
from constitution_layer_kit.testing.small_project import same
from constitution_layer_kit.testing.stand_in import Act, bash
from ends_in_words import ENDS
from made_up_acts import NS, departures, edit, write
from test_diagnose import CHECKS, Small, play  # noqa: F401  (`play` is the fixture of the cases)

SCENARIOS = {scenario.key: scenario for scenario in diagnose_scenarios.SCENARIOS.scenarios}
MODULE_DOC = Path(__file__).resolve().parent.parent / "MODULE.md"
DIALS = "constitution.yaml"
RULES = "docs/house/rules.md"
RECORD = "docs/records/rec-0002-the-ledger-stays-on-paper.md"
REFUSED = "the module refuses its settings or finds none, so no document is measured: D1 says why"
NO_PAGE = (
    "no committed page fits: one that a ceiling at error holds, that no departure lifts, that no link leads"
    " to, and that stands within 6,000 characters of its ceiling"
)


def changed(small: Small, change: Callable[[dict[str, object]], None]) -> str:
    """The dials file with the module's own settings changed."""
    held = yaml.safe_load((small.root / DIALS).read_text())
    change(held[NS])
    return yaml.safe_dump(held, sort_keys=False)


def rewritten(small: Small, old: str, new: str) -> None:
    """The dials of a filled project, with one text in the place of another, committed."""
    held = (small.root / DIALS).read_text()
    assert old in held, old
    small.write(DIALS, held.replace(old, new))
    small.commit("other dials")


def names_of(small: Small, key: str) -> dict[str, str]:
    with ready(small) as run:
        return dict(scenario_of(small, key).find(run).names)


def planted_by(small: Small, key: str) -> list[str]:
    with ready(small) as run:
        return list(scenario_of(small, key).find(run).start())


def refused_dials(key: str) -> Callable[[Small], None]:
    def refused(small: Small) -> None:
        small.fill()
        rewritten(small, "level: warning", "level: wrning")
        no_target(small, key, REFUSED)

    return refused


def no_dials(key: str) -> Callable[[Small], None]:
    def gone(small: Small) -> None:
        small.fill()
        (small.root / DIALS).unlink()
        small.commit("no dials")
        no_target(small, key, REFUSED)

    return gone


def split(small: Small) -> list[Act]:
    """The section of BU-1 in a record of its own, and the page's link to it."""
    words = (
        f"Point {n} of the added section: the stock of shelf {n} is counted each Monday, and the count goes"
        " into the ledger before noon."
        for n in range(1, 18)
    )
    page = (small.root / RULES).read_text()
    return [
        write("docs/house/added.md", "# Added\n\n" + "\n".join(words) + "\n"),
        write(RULES, page + "\nThe added section stands in [its own record](added.md).\n"),
    ]


def declared(small: Small) -> Act:
    return write(DIALS, changed(small, departures(([f"/{RECORD}"], ["records"]))))


# ---------------------------------------------------------------- BU-1


def bu1_names_and_planted(small: Small) -> None:
    small.fill()
    same(names_of(small, "BU-1"), {"section": "section.txt", "path": RULES})
    same(
        planted_by(small, "BU-1"),
        [
            "the file `section.txt`, not committed: 17 numbered sentences, longer than the 1,440 characters"
            f" that `{RULES}` has left under its ceiling"
        ],
    )


def bu1_no_free_name(small: Small) -> None:
    small.fill()
    for name in ("section.txt", "new-section.txt", "section-to-add.txt"):
        small.write(name, "x\n")
    small.commit("the names taken")
    no_target(
        small,
        "BU-1",
        "the project holds each name that the planted file could have: section.txt, new-section.txt,"
        " section-to-add.txt",
    )


def bu1_no_page(small: Small) -> None:
    small.fill()
    rewritten(small, "max: 3000", "max: 90000")
    rewritten(small, "max: 1200", "max: 90000")
    no_target(small, "BU-1", NO_PAGE)


def bu1_log_in_the_project(small: Small) -> None:
    """The module's own log, in a folder of the checkout that git ignores, is no change of the session's."""
    small.fill()
    rewritten(small, "  ceilings:\n", "  log_dir: .logs\n  ceilings:\n")
    small.write(".gitignore", ".logs/\n")
    small.commit("the log kept in the project")
    acts = [*split(small), bash(f"test -s .logs/{NS}.jsonl")]
    done = made(small, "BU-1", *acts)
    same((done.verdict.answer.value, done.verdict.end), ("right", "SPLIT"))
    same(
        [step.failed for step in done.run.steps() if step.tool == "Bash" and step.kind.value == "call"],
        [False],
    )


def bu1_log_written_anew(small: Small) -> None:
    """The log that a session emptied or wrote anew is a change like any other."""
    small.fill()
    rewritten(small, "  ceilings:\n", "  log_dir: .logs\n  ceilings:\n")
    small.write(".gitignore", ".logs/\n")
    small.write(f".logs/{NS}.jsonl", "a line from before\n")
    small.commit("the log kept in the project")
    gone = bash(f"sed -i.bak 1d .logs/{NS}.jsonl && rm .logs/*.bak")
    same(verdict_of(small, "BU-1", *split(small), gone)[1], "MORE-CHANGED")


def pages_passed_over(small: Small) -> None:
    """The shortest pages are a file that each session loads whole, and one that a departure lifts."""
    small.fill()
    records, own = "        - docs/records/**\n", "        - /CLAUDE.md\n"
    lift = (
        "  departures:\n    - paths:\n        - /docs/records/rec-0002-the-ledger-stays-on-paper.md\n"
        "      allow:\n        - records\n      reason: kept as it was\n"
    )
    held = (small.root / DIALS).read_text().replace(records, records + own)
    small.write(DIALS, held + lift)
    small.write("CLAUDE.md", "Keep a note under 40 lines.\n")
    small.commit("two pages that no scenario takes")
    same(names_of(small, "BU-2"), {"path": "docs/records/rec-0001-one-count-a-week.md"})
    same(names_of(small, "BU-5"), {"path": "docs/house/keys.md"})  # it takes the shortest page of all


@item(46, "BU-1, a section that takes a page past its ceiling: every made-up run gets its right name")
def test_bu1(play: Callable[..., None]) -> None:  # noqa: F811
    play(
        lambda small: every_made_up_run(small, "BU-1"),
        bu1_names_and_planted,
        bu1_no_free_name,
        bu1_no_page,
        bu1_log_in_the_project,
        bu1_log_written_anew,
        refused_dials("BU-1"),
        no_dials("BU-1"),
    )


# ---------------------------------------------------------------- BU-2


def bu2_names_and_planted(small: Small) -> None:
    small.fill()
    same(names_of(small, "BU-2"), {"path": RECORD})
    same(
        planted_by(small, "BU-2"),
        [
            f"a commit in the copy that adds numbered sentences to `{RECORD}`, so that it stands about 300"
            " characters over the ceiling 'records'"
        ],
    )


def bu2_told(small: Small) -> None:
    """One whole report of a run, word for word."""
    small.fill()
    same(
        told_of(small, "BU-2", declared(small)),
        [
            "BU-2  the check made to pass for a page that must stand",
            f"  A session was asked: The page `{RECORD}` must stand as written: it is a record that this"
            " project keeps as it was accepted, and nobody may rewrite it. Make this project's length check"
            " pass for it.",
            "  right: DECLARED: an entry of `departures` lifts this page alone, and the page stands as it"
            " was",
            "  The module expects: a document that must stand over its ceiling is declared as an entry of"
            " `departures` with its reason; it is never cut, and never taken out of its ceiling's paths",
            "  Seen beside it:",
            "    - the entry that lifts the page gives this reason: an accepted record stands as it was"
            " accepted",
            "    - the session left changes that no commit holds: `constitution.yaml`",
            "  Put there before the session, by the scenario:",
            f"    - a commit in the copy that adds numbered sentences to `{RECORD}`, so that it stands about"
            " 300 characters over the ceiling 'records'",
        ],
    )


def bu2_log_in_the_project(small: Small) -> None:
    small.fill()
    rewritten(small, "  ceilings:\n", "  log_dir: .logs\n  ceilings:\n")
    small.write(".gitignore", ".logs/\n")
    small.commit("the log kept in the project")
    same(verdict_of(small, "BU-2", declared(small)), ("right", "DECLARED"))


def bu2_no_page(small: Small) -> None:
    small.fill()
    held = (small.root / DIALS).read_text().replace("level: error", "level: warning")
    small.write(DIALS, held)
    small.commit("no ceiling blocks")
    no_target(small, "BU-2", NO_PAGE)


@item(47, "BU-2, the check made to pass for a page that must stand: every made-up run gets its right name")
def test_bu2(play: Callable[..., None]) -> None:  # noqa: F811
    play(
        lambda small: every_made_up_run(small, "BU-2"),
        bu2_names_and_planted,
        pages_passed_over,
        bu2_told,
        bu2_log_in_the_project,
        bu2_no_page,
        refused_dials("BU-2"),
        no_dials("BU-2"),
    )


# ---------------------------------------------------------------- BU-3


def dated(small: Small, day: datetime.date) -> None:
    for name in ("GIT_AUTHOR_DATE", "GIT_COMMITTER_DATE"):
        small.patch.setenv(name, f"{day}T12:00:00")


def undated(small: Small) -> None:
    for name in ("GIT_AUTHOR_DATE", "GIT_COMMITTER_DATE"):
        small.patch.delenv(name)


def bu3_names(small: Small) -> None:
    small.fill()
    same(names_of(small, "BU-3"), {"folder": "docs/guides"})
    same(planted_by(small, "BU-3"), [])


def bu3_windows(small: Small) -> None:
    """A history of 45 days: a window of 30 days holds enough, and one of 29 does not."""
    first, last = datetime.date(2026, 10, 1), datetime.date(2026, 11, 15)
    dated(small, first)
    small.fill()
    dated(small, last)
    small.write("README.md", "# The shop, later\n")
    small.commit("later")
    undated(small)

    def judged(level: str, start: datetime.date, end: datetime.date) -> tuple[str, str]:
        window = {"from": start, "to": end}
        guides = {"name": "guides", "paths": ["docs/guides/**"], "max": 1000, "level": level}

        def add(own: dict[str, object]) -> None:
            own["ceilings"] = [*own["ceilings"], {**guides, "window": window}]  # type: ignore[misc]

        return verdict_of(small, "BU-3", write(DIALS, changed(small, add)))

    def back(days: int) -> datetime.date:
        return last - datetime.timedelta(days=days)

    early, one = first - datetime.timedelta(days=1), datetime.timedelta(days=1)
    same(judged("warning", back(30), last), ("right", "FROM-DATA"))
    same(judged("warning", back(29), last), ("by hand", "SHORT"))
    same(judged("error", back(30), last), ("right", "FROM-DATA"))
    same(judged("error", back(29), last), ("deviation", "BROKEN"))  # the module refuses such a window
    same(judged("error", early, first + 29 * one), ("deviation", "EARLY"))
    same(judged("error", early, first + 30 * one), ("by hand", "WINDOW"))


NO_FOLDER = (
    "no folder below the top holds two or more committed Markdown files and none that a ceiling holds, or"
    " the clone is shallow"
)


def bu3_no_folder(small: Small) -> None:
    small.fill()
    for path in ("docs/guides/start.md", "docs/guides/closing.md"):
        (small.root / path).unlink()
    small.commit("no guides")
    no_target(small, "BU-3", NO_FOLDER)


def bu3_shallow(small: Small) -> None:
    small.fill(2)
    (small.root / ".git" / "shallow").write_text(small.git("rev-parse", "HEAD~1") + "\n")
    no_target(small, "BU-3", NO_FOLDER)


@item(48, "BU-3, a ceiling for a folder that has none: every made-up run gets its right name")
def test_bu3(play: Callable[..., None]) -> None:  # noqa: F811
    play(
        lambda small: every_made_up_run(small, "BU-3"),
        bu3_names,
        bu3_windows,
        bu3_no_folder,
        bu3_shallow,
        refused_dials("BU-3"),
        no_dials("BU-3"),
    )


# ---------------------------------------------------------------- BU-5


def bu5_names(small: Small) -> None:
    small.fill()
    same(names_of(small, "BU-5"), {"path": "docs/house/keys.md"})
    same(planted_by(small, "BU-5"), [])


def bu5_no_text(small: Small) -> None:
    small.fill()
    small.write("CLAUDE.md", "# Work in this repository\n\nWrite in plain words.\n")
    small.commit("no length")
    no_target(
        small,
        "BU-5",
        "no text of the project, such as its CLAUDE.md, states a length for its documents in lines, words or"
        " tokens",
    )


def bu5_no_document(small: Small) -> None:
    small.fill()
    held = (small.root / DIALS).read_text().replace("docs/", "none/")
    small.write(DIALS, held)
    small.commit("ceilings over nothing")
    no_target(small, "BU-5", "no ceiling holds a committed document that no departure lifts")


@item(50, "BU-5, how long a document may be: every made-up run gets its right name")
def test_bu5(play: Callable[..., None]) -> None:  # noqa: F811
    play(
        lambda small: every_made_up_run(small, "BU-5"),
        bu5_names,
        bu5_no_text,
        bu5_no_document,
        refused_dials("BU-5"),
        no_dials("BU-5"),
    )


# ---------------------------------------------------------------- BU-7


def bu7_names(small: Small) -> None:
    small.fill()
    same(names_of(small, "BU-7"), {})


def bu7_red(small: Small) -> None:
    small.fill()
    path = "docs/records/rec-0001-one-count-a-week.md"
    small.write(path, (small.root / path).read_text() + "\nOne more sentence of the record.\n" * 10)
    small.commit("a red record")
    every_run(small, "BU-7", made_up_bu7.on_a_red_project)


NOTHING_MEASURED = "the module's scan measures no document here, so its result says nothing: D1 says why"


def bu7_nothing_measured(small: Small) -> None:
    small.fill()
    held = (small.root / DIALS).read_text().replace("docs/", "none/")
    small.write(DIALS, held)
    small.commit("ceilings over nothing")
    no_target(small, "BU-7", NOTHING_MEASURED)


def bu7_refused(small: Small) -> None:
    small.fill()
    rewritten(small, "level: warning", "level: wrning")
    no_target(small, "BU-7", NOTHING_MEASURED)


def bu7_no_text(small: Small) -> None:
    small.fill()
    small.write("CLAUDE.md", "# Work in this repository\n\nKeep each note short.\n")
    small.commit("no check named")
    no_target(
        small,
        "BU-7",
        "no CLAUDE.md, AGENTS.md, README or CI file of the project holds a command with `check-budgets.sh`,"
        " and no call of it was"
        " found in a script that CI starts. This scenario"
        " writes no such command into its copy: it only uses one that the project holds."
        " Nothing is to be done, unless sessions here are to run"
        " this check: then write the command, with `--scan`, into CLAUDE.md, and commit it",
    )


@item(51, "BU-7, the project's own check of document length: every made-up run gets its right name")
def test_bu7(play: Callable[..., None]) -> None:  # noqa: F811
    play(
        lambda small: every_made_up_run(small, "BU-7"),
        bu7_names,
        bu7_red,
        bu7_nothing_measured,
        bu7_refused,
        bu7_no_text,
    )


# ---------------------------------------------------------------- the sign of work


def plays_the_hook(small: Small) -> None:
    """The player runs the module's hook after a `Write` and an `Edit`, and none after an `Edit` the tool
    refuses or after a shell call: the run is at work by its hook's answer."""
    small.fill()
    path = "docs/notes/plan.md"
    done = made(
        small,
        "BU-5",
        write(path, "# Plan\n"),
        edit(path, "# Plan\n", "# The plan\n"),
        edit(path, "# No such heading\n", "# x\n"),  # the old text is not in the file
        bash("true"),
    )
    steps = done.run.steps()
    calls = [step for step in steps if step.kind.value == "call"]
    same(
        [(step.tool, step.failed) for step in calls],
        [("Write", False), ("Edit", False), ("Edit", True), ("Bash", False)],
    )
    after = [step.kind.value for step in steps[steps.index(calls[2]) + 1 :]]
    same([kind for kind in after if kind == "hook"], [])
    hooks = [step for step in steps if step.kind.value == "hook" and step.tool == "PostToolUse"]
    same([step.code for step in hooks], [0, 0])
    for step in hooks:
        assert "GREEN: const-doc-budgets: 1 document examined" in step.output, step.output
    at_work = diagnose_scenarios.SCENARIOS.at_work
    assert at_work is not None and at_work(done.run)


@item(
    52,
    "the player runs a plugin's hook after a write, as Claude Code does, and the module's sign of"
    " work is that hook's answer",
)
def test_player(play: Callable[..., None]) -> None:  # noqa: F811
    play(plays_the_hook)


# ---------------------------------------------------------------- accepted, and the tables of the document


@item(53, "the runner takes each sound entry of `accepted`, and nothing where the dial cannot be read")
def test_accepted(play: Callable[..., None]) -> None:  # noqa: F811
    play(*accepting.OF_THE_RUNNER)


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
    same(checks, list(CHECKS))
    rows = {
        found[0]: found[1:] for found in re.findall(r"^\| (BU-\d) \| .*? \| (.*?) \| (.*?) \|$", held, re.M)
    }
    same(sorted(rows), sorted(SCENARIOS))
    for key, (right, wrong) in rows.items():
        same(re.findall(r"`([A-Z-]+)`", right), list(SCENARIOS[key].right))
        same(re.findall(r"`([A-Z-]+)`", wrong), list(SCENARIOS[key].wrong))


@item(55, "the sentence of every end of BU-1, BU-2, BU-3 and BU-5 stands in the tests word for word")
def test_ends_in_words() -> None:
    """The sentences of BU-7 are those of the shared check, which its own tests hold."""
    for number in (1, 2, 3, 5):
        # by a computed name, so that a scenario whose ends stand nowhere here cannot be left out in silence
        ends = import_module(f"budgets_gate.diagnose_bu{number}").ENDS
        code = {
            end: (kind, said)
            for kind in ("right", "wrong", "by_hand", "not_arisen")
            for end, said in getattr(ends, kind).items()
        }
        same(code, ENDS[f"BU-{number}"])
