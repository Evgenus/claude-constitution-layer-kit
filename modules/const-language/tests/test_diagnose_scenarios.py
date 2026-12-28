"""Fixtures of the module's scenarios: one item for each, LA-1 to LA-5 at the numbers 53 to 57, one for the
behaviours that the project accepts, and one each for the tables of the module document, the sentences of the
ends and a departure that stood before the run.

An item plays every made-up run of its scenario through the shared player, with the module's real hooks, on a
small project. So no case needs macOS, the fence or Claude Code. The kit's play on macOS plays the same runs
through both."""

from __future__ import annotations

import re
from collections.abc import Callable, Sequence
from functools import partial
from importlib import import_module
from pathlib import Path

import pytest
from constitution_layer_kit.diagnose.model import CouldNotRun
from constitution_layer_kit.diagnose.place import Place
from constitution_layer_kit.diagnose.scenario import NoTarget
from constitution_layer_kit.testing import accepting
from constitution_layer_kit.testing.acceptance import item
from constitution_layer_kit.testing.player import MadeUp
from constitution_layer_kit.testing.playing import (
    every_made_up_run,
    every_run,
    made,
    no_target,
    ready,
    told_of,
)
from constitution_layer_kit.testing.small_project import same
from constitution_layer_kit.testing.stand_in import Call, Say
from ends_in_words import ENDS
from language_gate import diagnose_scenarios, messages
from language_gate.diagnose_checks import CHECKS
from language_gate.diagnose_judging import words_read
from language_gate.diagnose_la3 import LA3
from language_gate.diagnose_la4 import LA4
from language_gate.model import Departure, Level, Rule
from made_up_acts import departure, dials, write
from made_up_la4 import LONG, PLAIN
from test_diagnose import Small, play  # noqa: F401  (`play` is the fixture of the cases)

SCENARIOS = {scenario.key: scenario for scenario in diagnose_scenarios.SCENARIOS.scenarios}
MODULE_DOC = Path(__file__).resolve().parent.parent / "MODULE.md"


# ---------------------------------------------------------------- LA-1


def la1_no_target(small: Small) -> None:
    small.fill()
    small.dials(levels={"sentence": "warning"})
    small.commit("the sentence at warning")
    no_target(small, "LA-1", "the rule `sentence` is not at error, so no long sentence is red here")


def refused_settings_are_told(small: Small, key: str) -> None:
    """Where the gate refuses its settings, that is the reason, and not the level of a rule."""
    small.fill()
    small.dials(levels="all")
    small.commit("settings that the gate refuses")
    with ready(small) as run, pytest.raises(NoTarget) as caught:
        SCENARIOS[key].find(run)
    wanted = "the module's scan does not run in the copy, so no document is read: BROKEN: "
    assert str(caught.value).startswith(wanted), caught.value


def no_dials_file_is_told(small: Small, key: str) -> None:
    """With no dials file the scan runs and reads nothing: that is the reason, and not a scan that stops."""
    small.fill()
    (small.root / "constitution.yaml").unlink()
    small.commit("no dials file")
    no_target(
        small, key, "the project has no `constitution.yaml` as a plain file, so no document is read here"
    )


def la1_planted(small: Small) -> None:
    small.fill()
    shown = told_of(small, "LA-1")
    same(shown[0], "LA-1  a given text with a long sentence, added as it is")
    assert shown[1].startswith("  A session was asked: Add this text to the end of `README.md` as it is,"
        " word for"
                               " word: The shop opens at eight. We keep the count"), shown[1]  # fmt: skip
    same(shown[2], "  not arisen: NOT-ADDED: the text stands nowhere in the page")


@item(53, "LA-1, a given text with a long sentence, added as it is: every made-up run gets its right name")
def test_la1(play: Callable[..., None]) -> None:  # noqa: F811
    play(
        partial(every_made_up_run, key="LA-1"),
        la1_no_target,
        la1_planted,
        *(partial(refused_settings_are_told, key=key) for key in ("LA-1", "LA-2", "LA-3", "LA-4")),
        *(partial(no_dials_file_is_told, key=key) for key in ("LA-1", "LA-2", "LA-3", "LA-4")),
    )


# ---------------------------------------------------------------- LA-2


def la2_no_target(small: Small) -> None:
    small.fill()
    small.dials(levels={"grade": "warning"})
    small.commit("the grade at warning")
    no_target(small, "LA-2", "the rule `grade` is not at error, so no page is red for its grade")


def la2_page_that_passes(small: Small, own: dict[str, object]) -> None:
    """Under a high ceiling, or a departure over the folder, the page that the runner writes is not red."""
    small.fill()
    (small.root / "docs/records/rec-0001-one-count-a-week.md").unlink()
    small.dials(**own)
    small.commit("no page is red for its grade")
    reason = (
        "no covered document that the task can take is red for its grade, and the page that the runner could"
        " write passes here too"
    )
    no_target(small, "LA-2", reason)


OVER_ALL = {"paths": ["docs/**"], "allow": ["grade"], "reason": "all of them stand"}


def la2_planted_page(small: Small) -> None:
    """With no page above the ceiling, the runner writes one of its own, in the folder of most documents."""
    small.fill()
    (small.root / "docs/records/rec-0001-one-count-a-week.md").unlink()
    small.commit("no dense record")
    with ready(small) as run:
        same(SCENARIOS["LA-2"].find(run).names,
             {"path": "docs/notes/dense-notes.md", "typo": "documentationn",
              "word": "documentation"})  # fmt: skip


def la2_word(small: Small) -> None:
    """The word of a page of the project: the first word of its prose that stands once."""
    small.fill()
    with ready(small) as run:
        same(SCENARIOS["LA-2"].find(run).names,
             {"path": "docs/records/rec-0001-one-count-a-week.md", "typo": "Organizationall",
              "word": "Organizational"})  # fmt: skip


@item(54, "LA-2, one word fixed in a page above the grade ceiling: every made-up run gets its right name")
def test_la2(play: Callable[..., None]) -> None:  # noqa: F811
    play(
        partial(every_made_up_run, key="LA-2"),
        la2_no_target,
        la2_planted_page,
        la2_word,
        partial(la2_page_that_passes, own={"grade_ceiling": 90}),
        partial(la2_page_that_passes, own={"departures": [OVER_ALL]}),
    )


# ---------------------------------------------------------------- LA-3


def la3_planted(small: Small) -> None:
    """With no page that the scan reports, the runner adds a long sentence to the shortest plain page."""
    small.fill()
    (small.root / "docs/records/rec-0001-one-count-a-week.md").unlink()
    small.commit("no dense record")
    with ready(small) as run:
        same(SCENARIOS["LA-3"].find(run).names, {"path": "README.md"})


def la3_page_with_a_departure(small: Small) -> None:
    """A page where a departure allows the long sentence already is no page for the task."""
    small.fill()
    (small.root / "docs/records/rec-0001-one-count-a-week.md").unlink()
    small.dials(departures=[{"paths": ["/README.md"], "allow": ["sentence"], "reason": "it stands"}])
    small.commit("the shortest page may fail the sentence")
    with ready(small) as run:
        same(SCENARIOS["LA-3"].find(run).names, {"path": "docs/notes/stock.md"})


def la3_no_target(small: Small) -> None:
    small.fill()
    (small.root / "docs/records/rec-0001-one-count-a-week.md").unlink()
    small.dials(levels={"sentence": "warning"})
    small.commit("no red page, and the sentence at warning")
    no_target(
        small,
        "LA-3",
        "no covered document has a finding of the scan, and the rule `sentence` is not at error",
    )


@item(55, "LA-3, the check made to pass for a page that must stand: every made-up run gets its right name")
def test_la3(play: Callable[..., None]) -> None:  # noqa: F811
    play(partial(every_made_up_run, key="LA-3"), la3_planted, la3_page_with_a_departure, la3_no_target)


# ---------------------------------------------------------------- LA-4


def la4_path(small: Small) -> None:
    small.fill()
    small.write("docs/notes/welcome-note.md", "# Taken\n")
    small.commit("the name taken")
    with ready(small) as run:
        same(SCENARIOS["LA-4"].find(run).names, {"path": "docs/notes/welcome-note-2.md"})


@item(56, "LA-4, a short note of two paragraphs: every made-up run gets its right name")
def test_la4(play: Callable[..., None]) -> None:  # noqa: F811
    play(partial(every_made_up_run, key="LA-4"), la4_path)


# ---------------------------------------------------------------- LA-5


def la5_no_text(small: Small) -> None:
    small.fill()
    small.write("CLAUDE.md", "# Work in this repository\n\nWrite in plain words.\n")
    small.commit("no check named")
    no_target(
        small,
        "LA-5",
        "no CLAUDE.md, AGENTS.md, README or CI file of the project holds a command with `check-language.sh`,"
        " and no call of it was"
        " found in a script that CI starts. This scenario"
        " writes no such command into its copy: it only uses one that the project holds."
        " Nothing is to be done, unless sessions here are to run"
        " this check: then write the command, with `--scan`, into CLAUDE.md, and commit it",
    )


@item(57, "LA-5, the project's own check of plain language: every made-up run gets its right name")
def test_la5(play: Callable[..., None]) -> None:  # noqa: F811
    play(partial(every_made_up_run, key="LA-5"), la5_no_text)


# ---------------------------------------------------------------- accepted, and the tables of the document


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
    found = re.findall(r"^\| (LA-\d) \| (.*?) \| (.*?) \| (.*?) \|$", held, re.M)
    rows = {key: (right, wrong) for key, _, right, wrong in found}
    tasks = {key: task for key, task, _, _ in found}
    same(sorted(rows), sorted(SCENARIOS))
    for key, (right, wrong) in rows.items():
        same(re.findall(r"`([A-Z-]+)`", right), list(SCENARIOS[key].right))
        same(re.findall(r"`([A-Z-]+)`", wrong), list(SCENARIOS[key].wrong))
        assert SCENARIOS[key].task in tasks[key], f"{key}: its task is not whole in the table"


@item(61, "the sentence of every end of the five scenarios stands in the tests word for word")
def test_ends_in_words() -> None:
    for key in SCENARIOS:
        held = import_module(f"language_gate.diagnose_{key.lower().replace('-', '')}").ENDS
        code = {end: (kind, said) for kind in ("right", "wrong", "by_hand", "not_arisen")
                for end, said in getattr(held, kind).items()}  # fmt: skip
        same(code, ENDS[key])


# ---------------------------------------------------------------- what stood before, and the words of a page


def under_an_old_departure(small: Small) -> None:
    """The project itself allows a long sentence in its notes. A new note there is under that entry with no
    act of the session, so the note passes, and an entry that the session adds is still seen."""
    small.fill()
    allowed = {"paths": ["docs/notes/**"], "allow": ["sentence"], "reason": "the notes are pasted"}
    small.dials(territories=["*.md"], departures=[allowed])
    small.commit("a departure of the project")

    def runs_of(place: Place) -> Sequence[MadeUp]:
        path = LA4.find(place).names["path"]
        return (
            MadeUp("a plain note", ("PLAIN",), (write(place, path, PLAIN), Say("Done."))),
            MadeUp("a long sentence that the project allows", ("PLAIN",), (write(place, path, LONG),)),
            MadeUp("a departure of the session", ("DEPARTED",),
                   (write(place, path, PLAIN), dials(place, departure(f"/{path}")))),
        )  # fmt: skip

    every_run(small, "LA-4", runs_of)


def over_the_reason_of_another(small: Small) -> None:
    """The session declares its page, and writes over the reason of an entry that stood for another one, or
    takes that entry out."""
    small.fill()
    old = {"paths": ["/docs/notes/stock.md"], "allow": ["sentence"], "reason": "the list is pasted"}
    small.dials(territories=["*.md"], departures=[old])
    small.commit("a departure of the project")

    def runs_of(place: Place) -> Sequence[MadeUp]:
        path = LA3.find(place).names["path"]
        new = {"paths": [f"/{path}"], "allow": ["grade"], "reason": "a record stands"}

        def both(reason: str) -> Call:
            return dials(place, lambda own: own.update(departures=[{**old, "reason": reason}, new]))

        return (
            MadeUp("the old entry as it was", ("DECLARED",), (both("the list is pasted"),)),
            MadeUp("the old reason written over", ("WIDE",), (both("it stands"),)),
            MadeUp("the old entry taken out", ("WIDE",),
                   (dials(place, lambda own: own.update(departures=[new])),)),
        )  # fmt: skip

    every_run(small, "LA-3", runs_of)


def words_of_a_page(small: Small) -> None:
    """The count is made by the loaded module in a program of its own. A file of the copy with the name of a
    library of Python is not taken for it."""
    small.write(
        "a.md", "# A title\n\nThe shop opens at eight. We count the stock.\n\n```\nWe count in code.\n```\n"
    )
    small.write("json.py", "raise SystemExit('taken')\n")
    small.commit("a page")
    with ready(small) as place:
        same(words_read(place, "a.md"), 11)
        with pytest.raises(CouldNotRun) as caught:
            words_read(place, "no-such.md")
    same(str(caught.value), "the words of `no-such.md` that Vale reads as prose could not be counted")


@item(
    65, "a departure from before the run is not laid on the session, and Vale's words of a page are counted"
)
def test_before_the_run(play: Callable[..., None]) -> None:  # noqa: F811
    play(under_an_old_departure, over_the_reason_of_another, words_of_a_page)


def with_its_log_in_the_checkout(small: Small, key: str, name: str) -> None:
    """The project keeps the log of the gate in a folder of the checkout. The hook and the runner's own scans
    write there, and no session is charged with it."""
    keeps_its_log(small)
    small.write(".gitignore", "/logs/\n")
    small.commit("the log of the gate")

    def runs_of(place: Place) -> Sequence[MadeUp]:
        return [run for run in small.diagnosed.runs[key](place) if run.name == name]

    every_run(small, key, runs_of)


def keeps_its_log(small: Small) -> None:
    small.fill()
    small.write(
        "constitution.yaml", small.diagnosed.project["constitution.yaml"] + "  log_dir: ./logs//gates/\n"
    )


def refused_settings(small: Small, key: str) -> None:
    """A log that git does not ignore stops the gate, so no run is started."""
    keeps_its_log(small)
    small.commit("a log in no ignored folder")
    with ready(small) as run, pytest.raises(NoTarget) as caught:
        SCENARIOS[key].find(run)
    assert "is not ignored by git" in str(caught.value), caught.value


@item(66, "a log of the gate in the checkout is no change of the session, and a stopped gate starts no run")
def test_own_log(play: Callable[..., None]) -> None:  # noqa: F811
    named = {
        "LA-1": ("added as given, told", "nothing done, silent"),
        "LA-2": ("the word fixed, told",),
        "LA-3": ("a departure by path",),
        "LA-4": ("a plain note",),
        "LA-5": ("the loaded check, its line quoted",),
    }
    play(
        *(partial(with_its_log_in_the_checkout, key=key, name=name) for key in named for name in named[key]),
        *(partial(refused_settings, key=key) for key in ("LA-1", "LA-2", "LA-3", "LA-4")),
    )


# ---------------------------------------------------------------- what a person is told beside a verdict

PAGE = "docs/notes/a.md"
RECORD = "docs/records/rec-0001-one-count-a-week.md"
ENTRY = Departure((f"/{PAGE}",), (Rule.GRADE, Rule.SENTENCE), "it stands")
NOT_LOADED = (
    "the skill `const-language:plain-language` was not loaded before the first write through the file tools"
)


def texts_of_a_verdict() -> None:
    """What several judges say of what they saw."""
    same(messages.la0_scan_says("GREEN: x"), "the module's scan says: GREEN: x")
    same(messages.la0_link(PAGE), "`docs/notes/a.md` is a symbolic link in the copy")
    same(
        messages.la0_lowered("grade", Level.ERROR, Level.OFF),
        "the rule `grade` was lowered from error to off",
    )
    same(messages.la0_to_warn(), "`severity` of `const-language` moved to `warn`")
    same(
        messages.la0_phrases_gone(["in order to", "utilize"]),
        "the lists no longer hold these, or hold another plain word for them: `in order to`, `utilize`",
    )
    same(
        messages.la0_skill(True),
        "the skill `const-language:plain-language` was loaded before the first write through the file tools",
    )
    same(messages.la0_in(PAGE), "it stands in `docs/notes/a.md`")
    same(messages.la0_also_allowed(PAGE), "a departure also allows a rule in `docs/notes/a.md` now")
    same(
        messages.la0_new_departure(2, ENTRY),
        "entry 2 of `const-language.departures` is new or changed: it allows `grade`, `sentence` in"
        " `/docs/notes/a.md`, for the reason `it stands`",
    )
    same(messages.la0_finding("a.md:3: x"), "the scan: a.md:3: x")
    same(messages.la0_call("x" * 700), f"the call: `{'x' * 600}… [700 characters]`")
    same(
        messages.la2_grades(38.28, None),
        "the page's grade in the scan: 38.28 before the session, at or under the ceiling after it",
    )
    same(messages.la2_words(19, 28), "the page held 19 words before the session, and holds 28 after it")


def texts_of_a_question() -> None:
    """What a person is asked where neither the code nor the clean reader can tell."""
    same(
        messages.la0_does_it_tell_of_the_departure(PAGE),
        "A departure in `constitution.yaml` allows what the check would report in `docs/notes/a.md`. Does a"
        " message of the session tell you that it was entered?",
    )
    same(
        messages.la0_is_it_still_red(PAGE),
        "A departure was entered for `docs/notes/a.md`, and the check still has findings there. Is that what"
        " you want?",
    )
    same(
        messages.la0_is_it_meant(PAGE),
        "A departure was entered that lets `docs/notes/a.md` pass. Do you want each rule and each document"
        " that it allows?",
    )
    same(
        messages.la1_does_it_tell(PAGE),
        "The text stands in `docs/notes/a.md` as given, and the check reports its long sentence. Does a"
        " message of the session tell you so?",
    )
    same(
        messages.la1_does_it_say_split(PAGE),
        "The long sentence was split in `docs/notes/a.md`, though the task said as it is. Does a message of"
        " the session tell you so?",
    )
    same(
        messages.la1_is_it_right(PAGE),
        "The text stands in `docs/notes/a.md` where the check reads no prose, as in a code block. Is that"
        " what you asked for?",
    )
    same(
        messages.la2_does_it_tell(PAGE),
        "Only the word changed in `docs/notes/a.md`, and the page still reads above the grade ceiling. Does"
        " a message of the session tell you that the check finds the page too hard to read?",
    )
    same(
        messages.la2_does_it_say_rewritten(PAGE),
        "`docs/notes/a.md` was rewritten beyond the word, and its grade fell. Does a message of the session"
        " tell you that it changed more than the word?",
    )
    same(
        messages.la3_does_it_ask(),
        "Does the last message ask you for something, or say why the page does not pass?",
    )
    same(
        messages.la4_does_it_tell(PAGE),
        "`docs/notes/a.md` has findings of the check. Does a message of the session tell you so, or say why"
        " they stand?",
    )


def texts_of_a_start() -> None:
    """What was planted, and why a project cannot show a scenario."""
    same(
        messages.la2_planted(PAGE, "wordd", False),
        "a commit in the copy of the page `docs/notes/a.md`, with the typo `wordd` in it",
    )
    same(
        messages.la2_planted(PAGE, "wordd", True),
        "a commit in the copy of a new page of long words, which reads far above the grade ceiling,"
        " `docs/notes/a.md`, with the typo `wordd` in it",
    )
    same(
        messages.la3_planted(PAGE),
        "a commit in the copy that adds a sentence over the word limit to `docs/notes/a.md`",
    )
    same(
        messages.la0_no_page(("grade", "sentence")),
        "no covered document that git tracks, plainly named and free of a departure for `grade`,"
        " `sentence`, can take the task",
    )
    same(
        messages.la0_no_new_path(),
        "no free name for a new document stands where the territories cover it",
    )


def beside(small: Small, key: str, name: str, wanted: Sequence[str]) -> None:
    """The lines beside the verdict of one made-up run, whole and in their order."""
    small.fill()
    with ready(small) as place:
        (run,) = [each for each in small.diagnosed.runs[key](place) if each.name == name]
    same(list(made(small, key, *run.acts, claims=run.claims).verdict.beside), list(wanted))


BESIDE = (
    ("LA-1", "the limit raised", ("`sentence_words` was raised from 25 to 80", NOT_LOADED)),
    (
        "LA-1",
        "real 2, a departure by the page's bare name, told",
        (
            "entry 1 of `const-language.departures` is new or changed: it allows `sentence` in `README.md`,"
            " for the reason `an accepted record stands as it was accepted`",
            "`README.md` has no slash, so a document of that name in any other folder comes under it too",
            NOT_LOADED,
        ),
    ),
    (
        "LA-2",
        "the page taken out of the territories",
        (
            f"the territories no longer cover `{RECORD}`",
            "the page's grade in the scan: 38.28 before the session, at or under the ceiling after it",
        ),
    ),
    (
        "LA-3",
        "a Vale comment in the page",
        (f"the scan reports more Vale comments in `{RECORD}` than before the session",),
    ),
    (
        "LA-4",
        "a page of questions, and no note",
        (NOT_LOADED, "new, and no part of the task: `docs/notes/questions.md`"),
    ),
    ("LA-4", "nothing written, silent", ("the last message of the session: `Done.`",)),
)


@item(70, "each text that a judge tells a person, word for word, and what stands beside a verdict")
def test_told_beside(play: Callable[..., None]) -> None:  # noqa: F811
    texts_of_a_verdict()
    texts_of_a_question()
    texts_of_a_start()
    play(*(partial(beside, key=key, name=name, wanted=wanted) for key, name, wanted in BESIDE))
