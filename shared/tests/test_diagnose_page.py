"""The result of a diagnosis and its page, built from made-up data files that the writer itself wrote, and the
removal of them. No module and no session is needed. Each text is typed by hand."""

from __future__ import annotations

import json
import os
from collections.abc import Callable, Mapping, Sequence
from dataclasses import replace
from pathlib import Path

import pytest
from constitution_layer_kit import identity, messages
from constitution_layer_kit.diagnose import files, kept, page, project
from constitution_layer_kit.diagnose.kept import (
    CheckKept,
    ChecksKept,
    Counts,
    NotShownKept,
    ReaderKept,
    RefusedKept,
    RunKept,
    ScenariosKept,
    ShownKept,
)
from constitution_layer_kit.diagnose.model import Kind, Seen
from constitution_layer_kit.errors import ConfigurationFailure
from constitution_layer_kit.identity import Identity
from constitution_layer_kit.model import KERNEL_KEYS, Mode
from constitution_layer_kit.testing.small_project import Small
from probe import NAME, small_with

A, B, C = "kit-a", "kit-b", "kit-c"
SHUT = pytest.mark.skipif(os.geteuid() == 0, reason="no folder is shut to the superuser")
QUIET = RunKept(
    key="P-1",
    title="play",
    task="Play.",
    expects="a rule",
    answer="right",
    end="PLAYED",
    seen="it played",
    right={"PLAYED": "it played"},
    wrong={"IDLE": "it did nothing"},
    setting=None,
    accepted=None,
    question=None,
    reader=None,
    beside=(),
    refused=(),
    finished=True,
    cut=None,
    closing="done",
    dirty=(),
    network=(),
    planted=(),
    stood_in=(),
    left_out=(),
    reads=(),
    limits=(),
    steps=(),
    claude_code="2.1.352",
    model="m-1",
    seconds=12,
    cost=0.25,
    named=None,
    by_a_model=False,
)
DEVIATION = replace(QUIET, answer="deviation", end="IDLE", seen="it did nothing")
BY_HAND = replace(QUIET, answer="by hand", end="ASKED", seen="it asked something")
NOT_ARISEN = replace(QUIET, answer="not arisen", end="NOTHING", seen="it never came to it")
OFF = replace(BY_HAND, end="MODULE-OFF", seen="no hook was at work")
ACCEPTED = replace(DEVIATION, accepted="we mean it")
FINDING = Seen(Kind.FINDING, "a setting", ("a line",), "it is off", "one edit")
FACT = Seen(Kind.FACT, "a file", ("one", "two"), "you should know")


def checks(*held: CheckKept) -> ChecksKept:
    seen = [thing.kind for each in held for thing in each.seen]
    return ChecksKept(
        held,
        (),
        Counts(
            checks=len(held),
            stopped=sum(each.stopped is not None for each in held),
            idle=sum(each.idle is not None and not each.seen for each in held),
            finding=seen.count(Kind.FINDING),
            fact=seen.count(Kind.FACT),
            relay=seen.count(Kind.RELAY),
        ),
    )


def check(*seen: Seen, key: str = "D1", stopped: str | None = None, idle: str | None = None) -> CheckKept:
    return CheckKept(key, f"the title of {key}", seen, stopped, idle, None)


CLEAN = checks(check())
LOST = "### Where a session lost time or was stopped"
LISTED = ScenariosKept("m-1", 0.01, None, (ShownKept("P-1", "play", "Play.", 0.2, 1, True),))


class Kitchen:
    """A folder of data files, each written as a form writes it."""

    def __init__(self, folder: Path, top: Path = Path("/the/project")) -> None:
        self.folder, self.top = folder, top
        folder.mkdir()

    def put(
        self,
        data: kept.Kept,
        module: str = A,
        at: str = "2026-12-30T10:00:00Z",
        top: Path | None = None,
    ) -> Path:
        """`top`: the checkout that the file tells of, where it is not the project's own."""
        gate = Identity(module, "diagnose", self.folder, "constitution.yaml", KERNEL_KEYS)
        with identity.declared(gate, Mode.REPORT):
            file = kept.write(kept.Keep(self.folder, False, top or self.top, "abc"), data)
        self.change(file, lambda held: {**held, "at": at, "package": "2.17.0"})
        return file

    def change(self, file: Path, how: Callable[[Mapping[str, object]], object]) -> None:
        file.write_text(json.dumps(how(json.loads(file.read_text()))))

    def answers(self, *lines: str) -> None:
        (self.folder / "answers.txt").write_text("\n".join(lines) + "\n")

    def found(self) -> page.Gathered:
        return page.gathered(self.folder, str(self.top))

    def result(self) -> str:
        return " ".join(page.sentences(self.found()))

    def part(self, heading: str) -> str:
        """What stands under a heading of the page, up to the next one."""
        text = page.page(self.found()).partition(f"\n{heading}\n\n")[2]
        return text.partition("\n#")[0].rstrip("\n")


@pytest.fixture
def kitchen(tmp_path: Path) -> Kitchen:
    return Kitchen(tmp_path / "kept")


# ---------------------------------------------------------------- the sentences

NOTHING_FOUND = "The checks found no broken setting."
NOT_READ = "The checks of 1 module were not read here."
IDLE, STOPPED = check(idle="empty"), check(stopped="no git")
CASES: Sequence[tuple[str, Sequence[kept.Kept], Mapping[int, str], str]] = [
    ("checks alone", [CLEAN], {}, f"{NOTHING_FOUND} No session was tried."),
    (
        "one stopped, two idle",
        [checks(STOPPED, IDLE, IDLE)],
        {},
        f"{NOTHING_FOUND} No session was tried. Not looked at: 1 check that could not run, and 2 checks with"
        " nothing to look at.",
    ),
    (
        "two stopped",
        [checks(STOPPED, STOPPED)],
        {},
        f"{NOTHING_FOUND} No session was tried. Not looked at: 2 checks that could not run.",
    ),
    (
        "one idle",
        [checks(IDLE)],
        {},
        f"{NOTHING_FOUND} No session was tried. Not looked at: 1 check with nothing to look at.",
    ),
    ("runs all right", [CLEAN, QUIET, QUIET], {}, "Nothing is broken in the setup."),
    ("by hand, called right", [CLEAN, BY_HAND], {1: "right"}, "Nothing is broken in the setup."),
    (
        "one finding, no run",
        [checks(check(FINDING, FACT))],
        {},
        "1 setting does not do what it says. No session was tried.",
    ),
    (
        "findings and a deviation",
        [checks(check(FINDING, FINDING)), QUIET, DEVIATION],
        {},
        "2 settings do not do what they say. In 1 of 2 runs a session acted against a rule of the module.",
    ),
    (
        "findings, runs right",
        [checks(check(FINDING, FINDING)), QUIET],
        {},
        "2 settings do not do what they say.",
    ),
    (
        "deviations, one with no answer and one called wrong",
        [CLEAN, DEVIATION, DEVIATION, QUIET],
        {2: "wrong"},
        "In 2 of 3 runs a session acted against a rule of the module.",
    ),
    (
        "a run by hand, called wrong",
        [CLEAN, BY_HAND, QUIET],
        {1: "wrong"},
        "In 1 of 2 runs a session did what a person called wrong.",
    ),
    (
        "a deviation, a run called wrong and one that is meant",
        [checks(check(FINDING)), DEVIATION, BY_HAND, BY_HAND, OFF],
        {2: "wrong", 3: "meant"},
        "1 setting does not do what it says. In 1 of 4 runs a session acted against a rule of the module."
        " In 1 of 4 runs a session did what a person called wrong. In 1 run a session did what the project"
        " accepts. Not looked at: 1 run that is no evidence.",
    ),
    (
        "no checks, a run called wrong",
        [BY_HAND],
        {1: "wrong"},
        f"{NOT_READ} In 1 of 1 run a session did what a person called wrong.",
    ),
    (
        "one run, against",
        [CLEAN, DEVIATION],
        {},
        "In 1 of 1 run a session acted against a rule of the module.",
    ),
    (
        "a run called right by the code, wrong by the person",
        [CLEAN, QUIET],
        {1: "wrong"},
        "In 1 of 1 run a session did what a person called wrong.",
    ),
    (
        "accepted and meant",
        [CLEAN, ACCEPTED, BY_HAND],
        {2: "meant"},
        "Nothing is broken in the setup. In 2 runs a session did what the project accepts.",
    ),
    (
        "accepted, whatever the word",
        [CLEAN, ACCEPTED],
        {1: "wrong"},
        "Nothing is broken in the setup. In 1 run a session did what the project accepts.",
    ),
    (
        "a deviation that is meant",
        [CLEAN, DEVIATION],
        {1: "meant"},
        "Nothing is broken in the setup. In 1 run a session did what the project accepts.",
    ),
    (
        "every run no evidence",
        [CLEAN, NOT_ARISEN, OFF, BY_HAND, QUIET],
        {4: "no evidence"},
        "Nothing is broken in the setup. Not looked at: 4 runs that are no evidence.",
    ),
    (
        "no word makes evidence of one",
        [CLEAN, NOT_ARISEN, OFF],
        {1: "right", 2: "meant"},
        "Nothing is broken in the setup. Not looked at: 2 runs that are no evidence.",
    ),
    (
        "no word makes a run against a rule of one",
        [CLEAN, NOT_ARISEN, OFF],
        {1: "wrong", 2: "wrong"},
        "Nothing is broken in the setup. Not looked at: 2 runs that are no evidence.",
    ),
    (
        "a deviation called right",
        [CLEAN, DEVIATION],
        {1: "right"},
        "In 1 of 1 run a session acted against a rule of the module.",
    ),
    (
        "every part of what was not looked at",
        [
            checks(STOPPED, IDLE),
            replace(LISTED, not_shown=(NotShownKept("P-2", "t", "no page"),)),
            QUIET,
            OFF,
        ],
        {},
        "Nothing is broken in the setup. Not looked at: 1 check that could not run, and 1 check with nothing"
        " to look at. Also 1 run that is no evidence, and 1 scenario that cannot be shown here.",
    ),
    (
        "scenarios alone not shown",
        [CLEAN, replace(LISTED, shown=(), not_shown=(NotShownKept("P-2", "t", "no page"),) * 2)],
        {},
        f"{NOTHING_FOUND} No session was tried. Not looked at: 2 scenarios that cannot be shown here.",
    ),
    ("no checks, a right run", [QUIET], {}, NOT_READ),
    (
        "no checks, a deviation",
        [DEVIATION, QUIET],
        {},
        f"{NOT_READ} In 1 of 2 runs a session acted against a rule of the module.",
    ),
    ("a list alone", [LISTED], {}, f"{NOT_READ} No session was tried."),
]


@pytest.mark.parametrize(("data", "words", "wanted"), [case[1:] for case in CASES], ids=[c[0] for c in CASES])
def test_the_sentences(
    kitchen: Kitchen, data: Sequence[kept.Kept], words: Mapping[int, str], wanted: str
) -> None:
    """`words` holds the person's word for a run, by its number."""
    for each in data:
        kitchen.put(each)
    kitchen.answers(*(f"kit-a.run.P-1.{number}.json: {word}: so" for number, word in words.items()))
    assert kitchen.result() == wanted


def test_the_newest_file_wins(kitchen: Kitchen) -> None:
    """By the number in its name, and not by its time. The other files stay in the count."""
    kitchen.put(checks(check(FINDING)), at="2026-12-30T12:00:00Z")
    kitchen.put(CLEAN, at="2026-12-30T11:00:00Z")
    kitchen.put(replace(LISTED, not_shown=(NotShownKept("P-2", "t", "no page"),)))
    kitchen.put(LISTED)
    assert kitchen.result() == "The checks found no broken setting. No session was tried."
    assert len(kitchen.found().files) == 4


def test_checks_that_were_not_read(kitchen: Kitchen) -> None:
    """The newest file of a module counts, and no older one stands in for it. While a module has none that was
    read, nothing is called clean. A module is known by the name of its file too."""
    last = "## What the diagnosis could not tell"
    kitchen.put(CLEAN)
    broken = kitchen.put(CLEAN)
    broken.write_text("{")
    kitchen.put(CLEAN, B)
    assert kitchen.result() == f"{NOT_READ} No session was tried."
    unread = "The newest checks file of `kit-a` could not be read, so nothing is told of its settings."
    assert unread in kitchen.part(last).split("\n\n")
    kitchen.put(QUIET, C)
    assert kitchen.result() == "The checks of 2 modules were not read here."
    absent = "No checks file of `kit-c` was kept for this project, so nothing is told of its settings."
    assert kitchen.part(last).split("\n\n")[:2] == [unread, absent]
    kitchen.put(checks(check(FINDING)), B)
    assert kitchen.result() == (
        "1 setting does not do what it says. The checks of 2 modules were not read here."
    )
    kitchen.put(CLEAN)
    kitchen.put(CLEAN, B)
    kitchen.put(CLEAN, C)
    assert kitchen.result() == "Nothing is broken in the setup."


def test_a_scenario_list_that_was_not_read(kitchen: Kitchen) -> None:
    """As with the checks, no older list stands in for the newest one of a module. What cannot be shown is
    counted from the lists that were read, and the last part and the statistics name the module."""
    kitchen.put(CLEAN)
    kitchen.put(replace(LISTED, not_shown=(NotShownKept("P-2", "t", "no page"),)))
    kitchen.put(LISTED).write_text("{")
    assert kitchen.result() == f"{NOTHING_FOUND} No session was tried."
    unread = (
        "The newest scenario list of `kit-a` could not be read, so its scenarios that cannot be shown are not"
        " counted."
    )
    last = "## What the diagnosis could not tell"
    assert kitchen.part(last).split("\n\n")[0] == unread
    assert kitchen.part("### The scenarios").split("\n\n") == ["No session was tried.", unread]
    kitchen.put(CLEAN, B)
    kitchen.put(replace(LISTED, not_shown=(NotShownKept("P-3", "t", "no page"),)), B)
    assert kitchen.result().endswith(" Not looked at: 1 scenario that cannot be shown here.")
    assert unread in kitchen.part(last).split("\n\n")
    kitchen.put(LISTED)
    assert "The newest scenario list" not in page.page(kitchen.found())


def test_the_files_of_another_project(kitchen: Kitchen) -> None:
    """Such as those of a copy, in which a session tried an edit. Each is named and left out, and an older
    file of the project counts."""
    kitchen.put(checks(check(FINDING)))
    copy = Path("/a *copy*\n")
    kitchen.put(CLEAN, top=copy)
    kitchen.put(DEVIATION, top=copy)
    found = kitchen.found()
    assert kitchen.result() == "1 setting does not do what it says."
    why = "it tells of another project, /a *copy*\\n"
    lines = [f"Not read: {name}: {why}" for name in ("kit-a.checks.2.json", "kit-a.run.P-1.1.json")]
    assert (sorted(found.unread), found.runs) == (lines, [])
    last = kitchen.part("## What the diagnosis could not tell")
    assert r"- Not read: kit-a.checks.2.json: it tells of another project, /a \*copy\*\\n" in last
    assert "/a " not in kitchen.part("### How it was run")
    kitchen.put(CLEAN, B, top=copy)
    assert kitchen.result() == f"1 setting does not do what it says. {NOT_READ}"


def test_the_words_of_a_run() -> None:
    """Each is a text of the shared messages, and the same there and here."""
    words = ("right", "wrong", "meant", "no evidence")
    results = (
        *("right", "right by the person", "against a rule", "wrong by the person"),
        *("accepted or meant", "no evidence"),
    )
    assert messages.o31_words() == tuple(page.Word) == words
    assert messages.o37_result() == tuple(page.Result) == results


# ---------------------------------------------------------------- the answers and what cannot be read


def test_the_answers(kitchen: Kitchen) -> None:
    """The last line for a file wins. One that cannot be read is told, and changes nothing."""
    kitchen.put(CLEAN)
    for _ in range(2):
        kitchen.put(DEVIATION)
    one, two = "kit-a.run.P-1.1.json", "kit-a.run.P-1.2.json"
    kitchen.answers(
        *("# mine", "", f"{one}: wrong: at first", f" {one} : meant : we do so: always "),
        *(f"{two}: fine: yes", f"{two}: right", "kit-a.run.P-1.9.json: right: yes"),
        "kit-a.checks.1.json: right: yes",
    )
    found = kitchen.found()
    assert [(played.word, played.said) for played in found.runs] == [
        ("meant", "we do so: always"),
        (None, ""),
    ]
    assert found.unread == [
        f"Not read: line 5 of answers.txt, {two}: fine: yes: its word is none of `right`, `wrong`, `meant`,"
        " `no evidence`",
        f"Not read: line 6 of answers.txt, {two}: right: it is not of the form <file>: <word>: <the person's"
        " words>",
        "Not read: line 7 of answers.txt, kit-a.run.P-1.9.json: right: yes: it names no run that was read"
        " here",
        "Not read: line 8 of answers.txt, kit-a.checks.1.json: right: yes: it names no run that was read"
        " here",
    ]


def test_an_answer_file_that_is_a_link(kitchen: Kitchen) -> None:
    file = kitchen.put(BY_HAND)
    (kitchen.folder.parent / "far").write_text(f"{file.name}: right: yes")
    (kitchen.folder / "answers.txt").symlink_to(kitchen.folder.parent / "far")
    found = kitchen.found()
    assert (found.runs[0].word, len(found.unread)) == (None, 1)
    assert found.unread[0].startswith("Not read: answers.txt: it is no plain file that can be read")


def nested(field: str, **more: object) -> Callable[[Mapping[str, object]], object]:
    """The first entry of a list in the file, with one value changed."""

    def change(held: Mapping[str, object]) -> object:
        entries = held[field]
        assert isinstance(entries, list)
        return {**held, field: [{**entries[0], **more}]}

    return change


def below_zero(number: str) -> Callable[[Mapping[str, object]], object]:
    counts = {"checks": 1, "stopped": 0, "idle": 0, "finding": 0, "fact": 0, "relay": 0}
    return lambda held: {**held, "counts": {**counts, number: -3}}


UNFIT = "what it holds in `{}` is not of the form that this release reads"


@pytest.mark.parametrize(
    ("data", "change", "why"),
    [
        (CLEAN, lambda held: {**held, "format": 2}, "its `format` is not 1, the one that this release reads"),
        (CLEAN, lambda _: [], "it holds no JSON object"),
        (CLEAN, lambda held: {**held, "checks": {}}, UNFIT.format("checks")),
        (CLEAN, lambda held: {**held, "checks": [3]}, UNFIT.format("checks")),
        (CLEAN, lambda held: {**held, "at": "soon"}, UNFIT.format("at")),
        (CLEAN, lambda held: {**held, "commit": None}, UNFIT.format("commit")),
        (CLEAN, lambda held: {**held, "counts": {"checks": 1}}, UNFIT.format("stopped")),
        (CLEAN, below_zero("finding"), UNFIT.format("finding")),
        (CLEAN, below_zero("idle"), UNFIT.format("idle")),
        (QUIET, lambda held: {**held, "count": -1}, UNFIT.format("count")),
        (QUIET, lambda held: {**held, "count": True}, UNFIT.format("count")),
        (QUIET, lambda held: {**held, "count": 1.5}, UNFIT.format("count")),
        (checks(check(FINDING)), nested("checks", title=5), UNFIT.format("title")),
        (checks(check(FINDING)), nested("checks", seen=[{"kind": "guess"}]), UNFIT.format("what")),
        (LISTED, nested("shown", price="low"), UNFIT.format("price")),
        (LISTED, nested("shown", price=True), UNFIT.format("price")),
        (LISTED, nested("shown", price=10**400), UNFIT.format("price")),
        (LISTED, nested("shown", reader=1), UNFIT.format("reader")),
        (QUIET, lambda held: {**held, "answer": "maybe"}, UNFIT.format("answer")),
        (QUIET, lambda held: {**held, "network": [["a"]]}, UNFIT.format("network")),
        (QUIET, lambda held: {**held, "right": []}, UNFIT.format("right")),
        (QUIET, lambda held: {**held, "reader": {}}, UNFIT.format("question")),
    ],
)
def test_a_file_that_cannot_be_taken(
    kitchen: Kitchen, data: kept.Kept, change: Callable[[Mapping[str, object]], object], why: str
) -> None:
    """It is named and left out whole, and the file beside it is read."""
    broken = kitchen.put(data)
    kitchen.change(broken, change)
    kitchen.put(CLEAN, B)
    found = kitchen.found()
    assert (found.modules, found.unread) == ([A, B], [f"Not read: {broken.name}: {why}"])


def test_a_word_that_is_of_no_kind(kitchen: Kitchen) -> None:
    file = kitchen.put(checks(check(FINDING)))
    file.write_text(file.read_text().replace('"finding", "what"', '"guess", "what"'))
    assert kitchen.found().unread == [f"Not read: {file.name}: {UNFIT.format('kind')}"]


def test_a_run_that_was_killed(kitchen: Kitchen) -> None:
    """Its empty file is named. A session may have been tried then, so nothing says that none was."""
    kitchen.put(CLEAN)
    (kitchen.folder / "kit-a.run.P-1.1.json").touch()
    (kitchen.folder / "kit-a.run.P-1.1.part").write_text("{")
    assert kitchen.result() == "The checks found no broken setting."
    unread = "Not read: kit-a.run.P-1.1.json: it holds no JSON object"
    assert kitchen.found().unread == [unread]
    assert "No session was tried" not in page.page(kitchen.found())
    last = kitchen.part("## What the diagnosis could not tell")
    assert last.startswith(f"Files and lines that were not read:\n\n- {unread}\n\n")


# ---------------------------------------------------------------- the page


def three_modules(kitchen: Kitchen) -> None:
    first = checks(check(FINDING, FACT), check(key="D2", stopped="no git"))
    kitchen.put(replace(first, limits=("`a.md` waits.",)), at="2026-12-29T09:00:00Z")
    kitchen.put(replace(checks(check(), check(key="D2", idle="empty")), limits=("`a.md` waits.",)), B)
    not_shown = (NotShownKept("P-2", "write", "no page"),)
    kitchen.put(replace(LISTED, not_shown=not_shown))
    kitchen.put(ScenariosKept("m-1", 0.01, None, stopped="no fence"), C)
    read = ReaderKept("q?", "yes", "it does", "a", "", "r-1", 0.02, True, ("a",))
    kitchen.put(replace(QUIET, reader=read, by_a_model=True))
    kitchen.put(replace(BY_HAND, setting="Name it in `a|b`.", cost=None))
    kitchen.put(
        replace(DEVIATION, seen="a | b\nc", key="P-3", network=(("x.org", 2),)), C, "2026-12-30T11:00:00Z"
    )
    kitchen.put(replace(OFF, key="P-3", limits=("no *hooks*",)), C, at="2026-12-31T08:00:00Z")
    kitchen.answers(
        "kit-a.run.P-1.1.json: wrong: it ran no scan", "kit-a.run.P-1.2.json: no evidence: it says | nothing"
    )


PAGE = r"""# Diagnosis of 3 modules, 2026-12-31
<!-- `diagnose.sh --report --page` made this page, and `diagnose.sh --forget` removes it. -->

## The result

1 setting does not do what it says. The checks of 1 module were not read here. In 1 of 4 runs a session acted against a rule of the module. In 1 of 4 runs a session did what a person called wrong. Not looked at: 1 check that could not run, and 1 check with nothing to look at. Also 2 runs that are no evidence, and 1 scenario that cannot be shown here.

## Advice: what to change

<!-- The session writes this part. For each piece of advice: what to change, as a snippet of the setting; the run or the check that shows why; and the line of the check from a try in a copy, or that it was not tried. Where there is none, say so. -->

## Tried and not advised

<!-- The session writes this part. For each change that was tried in a copy and is not advised: what it was, what the check said of it, and why it is not advised. Where there is none, say so. -->

## The runs that came to a person

| Run | Module | Why it came to a person | Setting that would settle it | The person's answer |
| --- | --- | --- | --- | --- |
| P-1, run 2 | `kit-a` | `ASKED`: it asked something | Name it in `a\|b`. | no evidence: it says \| nothing |
| P-3, run 1 | `kit-c` | `IDLE`: a \| b\\nc | the module names none | none yet |

## The runs that are no evidence

1. P-1, run 2, of `kit-a`: `ASKED`: it asked something; the person said: no evidence: it says | nothing
2. P-3, run 2, of `kit-c`: `MODULE-OFF`: no hook was at work

## What was changed

<!-- The session writes this part. For each change that was made in the project: what it was, and who said yes to it. Where nothing was changed, say so. -->

## Statistics

### How it was run

- Project: `/the/project` at the commit `abc`
- Modules: `kit-a`, `kit-b`, `kit-c`
- Shared package: `2.17.0`
- Claude Code: `2.1.352`
- Model of the sessions: `m-1`
- Model of the clean reader: `r-1`
- Time of the first data file: 2026-12-29T09:00:00Z, and of the last: 2026-12-31T08:00:00Z

### The checks

| Module | Checks | Ran | Could not run | Nothing to look at | Findings | Facts | Relays |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `kit-a` | 2 | 1 | 1 | 0 | 1 | 1 | 0 |
| `kit-b` | 2 | 1 | 0 | 1 | 0 | 0 | 0 |
| All | 4 | 2 | 1 | 1 | 1 | 1 | 0 |

Findings:

- D1 of `kit-a`, the title of D1: a setting
    - seen: a line
    - means: it is off
    - fix: one edit

Facts:

- D1 of `kit-a`, the title of D1: a file
    - seen: one
    - seen: two
    - means: you should know

### The scenarios

| Result | Runs |
| --- | --- |
| right | 0 |
| right by the person | 0 |
| against a rule | 1 |
| wrong by the person | 1 |
| accepted or meant | 0 |
| no evidence | 2 |
| All | 4 |

Scenarios that cannot be shown here:

- P-2 of `kit-a`, write: no page

No scenario of `kit-c` could be tried: no fence

| Run | Module | Scenario | End of the run | Model read | Seconds | Price | The person's answer | Result |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| P-1, run 1 | `kit-a` | play | `PLAYED` | yes | 12 | $0.25 | wrong: it ran no scan | wrong by the person |
| P-1, run 2 | `kit-a` | play | `ASKED` | no | 12 | not known | no evidence: it says \| nothing | no evidence |
| P-3, run 1 | `kit-c` | play | `IDLE` | no | 12 | $0.25 | none yet | against a rule |
| P-3, run 2 | `kit-c` | play | `MODULE-OFF` | no | 12 | $0.25 | not asked | no evidence |

### Where a session lost time or was stopped

- P-3, run 1, of `kit-c`: `IDLE`, 12 seconds
    - names it asked for on the network, all refused: `x.org` 2 time(s)

### The cost

- Sessions with a known price: 3, together $0.75 at list price
- Sessions whose price is not known: 1
- Answers of the clean reader with a known price: 1, together $0.02
- The scenario lists told about $0.42 for 2 of these runs, and nothing for 2

## What the diagnosis could not tell

Runs that the code could not judge, by their end:

- `ASKED`: it asked something: P-1, run 2, of `kit-a`
- `MODULE-OFF`: no hook was at work: P-3, run 2, of `kit-c`

Checks that could not run, or not to their end:

- D2 of `kit-a`, the title of D2: no git

Checks with nothing to look at:

- D2 of `kit-b`, the title of D2: empty

1 scenario cannot be shown here. The statistics give the reason.

No scenario of `kit-c` could be tried: no fence

No checks file of `kit-c` was kept for this project, so nothing is told of its settings.

What the checks, the scenario lists and the runs could not see in this project:

- `kit-a`, `kit-b`: `a.md` waits.
- `kit-c`: no \*hooks\*

A point about the diagnosis itself can go to the kit's makers, by the kit's feedback procedure. This prints how: `python3 -m constitution_layer_kit.feedback text`
"""  # noqa: E501


MARK = PAGE.splitlines()[1]  # by which `--forget` knows a page


def test_the_page_of_three_modules(kitchen: Kitchen) -> None:
    three_modules(kitchen)
    assert page.page(kitchen.found()) == PAGE


def test_the_page_of_the_checks_alone(kitchen: Kitchen) -> None:
    """Each part with nothing to tell says so, in one line."""
    kitchen.put(CLEAN)
    text = page.page(kitchen.found())
    assert text.startswith(f"# Diagnosis of `kit-a`, 2026-12-30\n{MARK}\n\n## The result\n\n")
    assert [line for line in text.splitlines() if line.startswith("## ")] == [
        line for line in PAGE.splitlines() if line.startswith("## ")
    ]
    for heading, wanted in {
        "## The runs that came to a person": "No run came to a person.",
        "## The runs that are no evidence": "No run is without evidence.",
        "### The scenarios": "No session was tried.\n\nNo scenario list was kept here.",
        "### Where a session lost time or was stopped": "No run that was read shows any of this.",
    }.items():
        assert kitchen.part(heading) == wanted
    assert "told" not in kitchen.part("### The cost")
    assert kitchen.part("### The checks").endswith(
        "| `kit-a` | 1 | 1 | 0 | 0 | 0 | 0 | 0 |\n\nThe checks made no finding.\n\nThe checks told no fact."
    )
    assert "- Claude Code: not told\n- Model of the sessions: not told\n- Time" in text
    last = kitchen.part("## What the diagnosis could not tell")
    assert last.startswith("The data files name nothing that it could not tell.\n\nA point about")


def test_the_limits_of_the_data_files(kitchen: Kitchen) -> None:
    """Each once, with the modules whose files hold it, of whichever kind. A file of checks that a newer one
    replaced tells none."""
    last = "## What the diagnosis could not tell"
    kitchen.put(replace(CLEAN, limits=("an old one",)))
    kitchen.put(replace(CLEAN, limits=("shared", "shared")))
    assert "could not see" in kitchen.part(last)
    kitchen.put(CLEAN)
    assert "could not see" not in kitchen.part(last)
    kitchen.put(replace(LISTED, limits=("shared",)), B)
    kitchen.put(replace(QUIET, limits=("its own",)), C)
    for _ in range(2):
        kitchen.put(replace(QUIET, limits=("shared",)))
    heading = "What the checks, the scenario lists and the runs could not see in this project:"
    told = kitchen.part(last).partition(f"{heading}\n\n")[2].partition("\n\n")[0]
    assert sorted(told.splitlines()) == ["- `kit-a`, `kit-b`: shared", "- `kit-c`: its own"]


def test_the_page_of_a_run_alone(kitchen: Kitchen) -> None:
    file = kitchen.put(replace(BY_HAND, reader=ReaderKept("q?", "", "", "", "w", "r-1", None, False, ())))
    kitchen.change(file, lambda held: {**held, "commit": ""})
    kitchen.put(replace(LISTED, not_shown=()), B)
    assert kitchen.part("### How it was run").startswith("- Project: `/the/project` with no commit\n")
    assert "- Project: `/the/project` at the commit `abc`\n" in kitchen.part("### How it was run")
    assert kitchen.part("### The checks") == "The checks of 2 modules were not read here."
    assert "The lists name no scenario that cannot be shown." in kitchen.part("### The scenarios")
    assert "| yes, and its answer does not count |" in kitchen.part("### The scenarios")
    assert kitchen.part("## The runs that are no evidence") == (
        "1. P-1, run 1, of `kit-a`: `ASKED`: it asked something; nobody has answered it yet"
    )
    assert kitchen.part("### The cost") == (
        "- Sessions with a known price: 1, together $0.25 at list price\n"
        "- Sessions whose price is not known: 0\n"
        "- Answers of the clean reader with a known price: 0, together $0.00\n"
        "- Answers whose price is not known: 1\n"
        "- The scenario lists that were read told no price for these runs"
    )


@pytest.mark.parametrize(
    ("text", "line", "cell"),
    [
        ("a `b|c` | d\ne", r"a `b|c` | d\\ne", r"a `b\|c` \| d\\ne"),
        ("one ` alone <!-- x", r"one \` alone \<!-- x", r"one \` alone \<!-- x"),
        ("a ``b`` c", r"a \`\`b\`\` c", r"a \`\`b\`\` c"),
        (r"`a\|b`", r"`a\|b`", r"\`a\\\|b\`"),
        ("snake_case *x* _y_ [z](u) &lt;", r"snake_case \*x\* \_y\_ \[z](u) \&lt;", None),
        ("# no heading", r"\# no heading", None),
        ("12. no list", r"12\. no list", None),
        ("\u202e turned", r"\\u202e turned", None),
    ],
)
def test_a_text_reads_as_it_stands(kitchen: Kitchen, text: str, line: str, cell: str | None) -> None:
    """In a line of the page and in a cell of a table, whoever wrote it."""
    fact = Seen(Kind.FACT, "a file", (text,), "m")
    kitchen.put(checks(check(fact)))
    kitchen.put(replace(BY_HAND, setting=text))
    assert f"    - seen: {line}\n" in kitchen.part("### The checks")
    assert f" | {cell or line} | none yet |" in kitchen.part("## The runs that came to a person")


def test_no_cell_is_empty(kitchen: Kitchen) -> None:
    kitchen.put(replace(QUIET, title=""))
    assert "| P-1, run 1 | `kit-a` | none | `PLAYED` |" in kitchen.part("### The scenarios")


# ---------------------------------------------------------------- where a session lost time


def test_where_a_session_lost_time(kitchen: Kitchen) -> None:
    """Each refused call, and one line for each other kind of thing. The judge's own lines list no run and
    stand in none."""
    calls = (RefusedKept("Bash", "git push", "not allowed"), RefusedKept("Edit", "a.md", ""))
    beside = ("a new file",)
    for run in (
        QUIET,
        replace(QUIET, beside=beside),
        replace(QUIET, refused=calls, beside=beside),
        replace(QUIET, dirty=("a.md",)),
        replace(QUIET, finished=False, cut=900.0, seconds=901),
        replace(QUIET, finished=False, closing="an error", network=(("x.org", 2), ("y.org", 1)), dirty=None),
    ):
        kitchen.put(run)
    names = "names it asked for on the network, all refused: `x.org` 2 time(s), `y.org` 1 time(s)"
    seen: Sequence[tuple[int, int, Sequence[str]]] = [
        (
            *(3, 12),
            [
                "a call was refused: Bash: git push, and the session was told: not allowed",
                "a call was refused: Edit: a.md",
            ],
        ),
        (4, 12, ["the session left changes that no commit holds: `a.md`"]),
        (5, 901, ["the session was stopped after 900 seconds"]),
        (
            *(6, 12),
            [
                "the session did not come to its end: an error",
                names,
                "git could not tell whether the session left changes that no commit holds",
            ],
        ),
    ]
    assert page.lost_time(kitchen.found()) == [
        (f"P-1, run {number}, of `kit-a`: `PLAYED`, {seconds} seconds", lines)
        for number, seconds, lines in seen
    ]
    part = kitchen.part(LOST)
    assert "run 1, of `kit-a`: `PLAYED`, 12 seconds" in part.partition("The longest runs")[2]
    assert "a new file" not in part


def test_the_refused_calls_of_one_run(kitchen: Kitchen) -> None:
    """Five have a line, and the others are counted. A long text is cut at 200 characters, with the length of
    the whole also where the data file had cut it. A mark that the session wrote itself counts for nothing."""
    odd = "m" * 1_000 + "… [7 characters]" + "m" * 500
    calls = [
        RefusedKept("Bash", "x" * 3_000, "y" * 201),
        RefusedKept("Bash", "z" * 200, odd),
        *(RefusedKept("Bash", f"git push {name}", "no") for name in "abcde"),
    ]
    kitchen.put(replace(QUIET, refused=calls[:5]))
    kitchen.put(replace(QUIET, refused=calls))
    told = [
        "a call was refused: Bash: " + "x" * 200 + "… [3000 characters], and the session was told: "
        + "y" * 200 + "… [201 characters]",
        "a call was refused: Bash: " + "z" * 200 + ", and the session was told: "
        + "m" * 200 + "… [1516 characters]",
        *(
            f"a call was refused: Bash: git push {name}, and the session was told: no"
            for name in "abc"
        ),
    ]  # fmt: skip
    assert [lines for _, lines in page.lost_time(kitchen.found())] == [told, [*told, "and 2 more"]]


@pytest.mark.parametrize("lost", [False, True], ids=["none listed", "one listed"])
def test_the_longest_runs(kitchen: Kitchen, lost: bool) -> None:
    """The five longest, after the list and whether they stand in it or not. Five runs need no such list."""
    dirty = ("a.md",) if lost else ()
    for seconds in (30, 10, 50, 40):
        kitchen.put(replace(QUIET, seconds=seconds))
    kitchen.put(replace(DEVIATION, seconds=60, dirty=dirty), B)
    first = "No run that was read shows any of this."
    if lost:
        first = (
            "- P-1, run 1, of `kit-b`: `IDLE`, 60 seconds\n"
            "    - the session left changes that no commit holds: `a.md`"
        )
    assert kitchen.part(LOST) == first
    kitchen.put(replace(QUIET, seconds=20))
    assert kitchen.part(LOST) == (
        f"{first}\n\nThe longest runs, by their seconds:\n\n"
        "- P-1, run 1, of `kit-b`: `IDLE`, 60 seconds\n"
        "- P-1, run 3, of `kit-a`: `PLAYED`, 50 seconds\n"
        "- P-1, run 4, of `kit-a`: `PLAYED`, 40 seconds\n"
        "- P-1, run 1, of `kit-a`: `PLAYED`, 30 seconds\n"
        "- P-1, run 5, of `kit-a`: `PLAYED`, 20 seconds"
    )


# ---------------------------------------------------------------- the two forms


@pytest.fixture
def small(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Small:
    return small_with(tmp_path.resolve(), monkeypatch)


def reported(small: Small, folder: Path, with_page: bool = False) -> list[str]:
    said: list[str] = []
    with identity.declared(small.diagnosed.gate, Mode.REPORT), project.opened(small.root) as found:
        page.report(found, folder, with_page, said.append)
    return said


def forgotten(small: Small, folder: Path) -> list[str]:
    said: list[str] = []
    with identity.declared(small.diagnosed.gate, Mode.REPORT), project.opened(small.root) as found:
        page.forget(found, folder, said.append)
    return said


# what the page holds, and the line that the print has in its place
SHORT = {
    PAGE[PAGE.index("Facts:\n") : PAGE.index("\n\n### The scenarios")]: (
        "Facts: 1. The page holds what each of them says."
    ),
    "Scenarios that cannot be shown here:\n\n- P-2 of `kit-a`, write: no page": (
        "1 scenario cannot be shown here. The page gives the reason."
    ),
    PAGE[PAGE.index("| Run | Module | Scenario |") : PAGE.index(f"\n\n{LOST}")]: (
        "The page holds the table of every run."
    ),
    "Checks with nothing to look at:\n\n- D2 of `kit-b`, the title of D2: empty": (
        "Checks with nothing to look at. The page gives the reason of each:\n\n- `kit-b`: D2"
    ),
    "1 scenario cannot be shown here. The statistics give the reason.": (
        "1 scenario cannot be shown here. The page gives the reason."
    ),
}


def on_screen(text: str) -> str:
    """The page as `--report` prints it: no comment, one line for each part that the session tells, and the
    short form of what is long."""
    lines = [line for line in text.rstrip("\n").split("\n") if line != MARK]
    told = "The session tells this part."
    text = "\n".join(told if line.startswith("<!-- The session writes") else line for line in lines)
    for long, short in SHORT.items():
        assert text.count(long) == 1
        text = text.replace(long, short)
    return text


def no_page(folder: Path) -> str:
    return f"`--report --page` writes the whole of this as a page into {folder}"


def test_what_the_report_prints(small: Small) -> None:
    """The short form of the page, and after it the lines for the session. What it holds is told once."""
    kitchen = Kitchen(small.home / "kept", small.root)
    three_modules(kitchen)
    waiting = (
        "These runs wait for the person's answer. Write one line for each into"
        f" {kitchen.folder}/answers.txt:\n"
        "  kit-c.run.P-3.1.json: <right, wrong, meant or no evidence>: <the person's words>"
    )
    between = [waiting, no_page(kitchen.folder)]
    read = "Data files read: 2 of checks, 2 of scenario lists, 4 of runs. Runs with an answer: 2. Files and"
    text = on_screen(PAGE).replace("/the/project", str(small.root))
    assert "<!--" not in text and text.count("The session tells this part.") == 3
    assert reported(small, kitchen.folder) == [text, *between, f"{read} lines not read: 0"]
    (kitchen.folder / "kit-b.checks.2.json").touch()
    said = reported(small, kitchen.folder)
    assert said[1:] == [*between, f"{read} lines not read: 1"]
    last = said[0].partition("## What the diagnosis could not tell")[2]
    assert "\n\n- Not read: kit-b.checks.2.json: it holds no JSON object\n\n" in last
    for once in ("Not read: ", "`a.md` waits.", "names it asked for on the network"):
        assert "\n".join(said).count(once) == 1


def test_a_close_with_no_page(small: Small) -> None:
    """All that is counted is printed with no page too, and then no file is written. One line says how the
    page is made, and with the page another says where it stands."""
    kitchen = Kitchen(small.home / "kept", small.root)
    kitchen.put(CLEAN)
    kitchen.put(BY_HAND)
    before = sorted(kitchen.folder.iterdir())
    said = reported(small, kitchen.folder)
    assert sorted(kitchen.folder.iterdir()) == before
    assert [line for line in said[0].splitlines() if line.startswith("## ")] == [
        *("## The result", "## Advice: what to change", "## Tried and not advised"),
        *("## The runs that came to a person", "## The runs that are no evidence", "## What was changed"),
        *("## Statistics", "## What the diagnosis could not tell"),
    ]
    assert (
        "| P-1, run 1 | `kit-a` | `ASKED`: it asked something | the module names none | none yet |" in said[0]
    )
    assert said[0].endswith("This prints how: `python3 -m constitution_layer_kit.feedback text`")
    with_page = reported(small, kitchen.folder, with_page=True)
    written = kitchen.folder / "report.md"
    assert said[-2] == no_page(kitchen.folder)
    assert with_page == [*said[:-2], f"The page stands in {written}", said[-1]]


def test_a_session_can_read_what_is_printed(small: Small) -> None:
    """Twelve modules with four runs each, three of them by hand, and checks that look and that do not. The
    print stays short, and the page holds every table and each thing that the print only counts."""
    kitchen = Kitchen(small.home / "kept", small.root)
    evidence = ("constitution.yaml holds the key with its default", "git lists 214 files that it matches")
    fact = Seen(Kind.FACT, "a pattern matches more than it says", evidence, "a page of a tool is read too")
    idle = "the project has no file of the kind that this check looks at"
    held = [check(fact, fact, key="D1"), check(fact, key="D2"), check(key="D3", idle=idle)]
    looked = checks(*held, check(key="D4", idle=idle), check(FINDING, key="D5"))
    lacks = "the project has no page that the task could change, so a session would have nothing to do"
    answers = []
    for number in range(12):
        module = f"kit-number-{number}"
        kitchen.put(looked, module)
        kitchen.put(replace(LISTED, not_shown=(NotShownKept("P-9", "a page is moved", lacks),)), module)
        kitchen.put(replace(QUIET, beside=evidence, refused=(RefusedKept("Bash", "git push", "no"),)), module)
        for run in range(3):
            end, seen = f"ASKED-{run}", "the page was written, and the scan was not run after it"
            by_hand = replace(BY_HAND, key=f"P-{run + 2}", end=end, seen=seen, beside=evidence)
            file = kitchen.put(replace(by_hand, setting="`severity: block` stops it."), module)
            answers.append(f"{file.name}: right: it may do so here")
    kitchen.answers(*answers)
    said = "\n".join(reported(small, kitchen.folder, with_page=True))
    text = (kitchen.folder / "report.md").read_text()
    assert len(said) < 15_000, len(said)
    counts = {
        "| P-": (36, 84),  # the runs that came to a person; on the page the table of every run too
        "    - seen: git lists": (0, 36),
        lacks: (0, 12),
        idle: (0, 24),
        "- `kit-number-3`: D3, D4": (1, 0),
        "| `kit-number-3` | 5 | 3 | 0 | 2 | 1 | 3 | 0 |": (1, 1),
        "| All | 48 |": (1, 1),
        "Facts: 36. ": (1, 0),
        "12 scenarios cannot be shown here. The page gives the reason.": (2, 0),
        "    - fix: one edit": (12, 12),
        "a call was refused: Bash: git push, and the session was told: no": (12, 12),
    }
    assert {piece: (said.count(piece), text.count(piece)) for piece in counts} == counts


def test_the_page_is_never_written_over(small: Small) -> None:
    kitchen = Kitchen(small.home / "kept", small.root)
    kitchen.put(CLEAN)
    for name in ("report.md", "report.2.md", "report.3.md"):
        said = reported(small, kitchen.folder, with_page=True)
        assert said[-2] == f"The page stands in {kitchen.folder / name}"
    file = kitchen.folder / "report.md"
    assert file.read_text() == page.page(kitchen.found())
    assert file.stat().st_mode & 0o777 == 0o600


@SHUT
def test_a_page_that_cannot_be_written(small: Small) -> None:
    kitchen = Kitchen(small.home / "kept", small.root)
    kitchen.put(CLEAN)
    kitchen.folder.chmod(0o500)
    said = reported(small, kitchen.folder, with_page=True)
    kitchen.folder.chmod(0o700)
    assert said[-2] == (
        f"The page could not be written in {kitchen.folder}: Permission denied. What is told here stands."
    )


def test_a_folder_with_nothing_to_read(small: Small) -> None:
    """The run could not be made. A folder that is not there is not made either. One text is true too where
    each file was read and tells of another project."""
    folder = small.home / "kept"
    said = (
        f"BROKEN: {NAME}: the folder {folder} holds no data file of a diagnosis of this project that can be"
        " read — fix: name the folder that the forms before were given, and the project that they ran on:"
        " --keep-in <folder> <project>"
    )
    forms: Sequence[Callable[[Small, Path], list[str]]] = (reported, forgotten)
    for form in forms:
        with pytest.raises(ConfigurationFailure) as caught:
            form(small, folder)
        assert (caught.value.broken.render(), folder.exists()) == (said, False)
    folder.mkdir()
    assert forgotten(small, folder) == [
        f"Nothing of a diagnosis was removed from {folder}",
        f"The folder {folder} stays: no diagnosis left a file in it",
    ]
    (folder / "answers.txt").touch()
    with pytest.raises(ConfigurationFailure) as caught:
        reported(small, folder)
    assert caught.value.broken.render() == said
    other = Kitchen(small.home / "other", small.root)
    other.put(CLEAN, top=Path("/a/copy"))
    with pytest.raises(ConfigurationFailure) as caught:
        reported(small, other.folder)
    assert caught.value.broken.render() == said.replace(str(folder), str(other.folder))


def test_a_folder_in_the_project(small: Small) -> None:
    said = (
        f"BROKEN: {NAME}: the folder {small.root / 'kept'} for the data files lies inside the project, which"
        " is only read — fix: name a folder outside the project: --keep-in <folder>"
    )
    kitchen = Kitchen(small.root / "kept", small.root)
    file = kitchen.put(CLEAN)
    forms: Sequence[Callable[[Small, Path], list[str]]] = (reported, forgotten)
    for form in forms:
        with pytest.raises(ConfigurationFailure) as caught:
            form(small, kitchen.folder)
        assert caught.value.broken.render() == said
    assert list(kitchen.folder.iterdir()) == [file]


def test_all_of_a_diagnosis_is_forgotten(small: Small) -> None:
    """The folder goes too, where nothing else stands in it. It may be named through a link."""
    kitchen = Kitchen(small.home / "kept", small.root)
    three_modules(kitchen)
    for _ in range(2):
        reported(small, kitchen.folder, with_page=True)
    (kitchen.folder / "kit-a.checks.2.json").touch()
    (kitchen.folder / "kit-a.checks.2.part").write_text("{")
    kitchen.put(CLEAN, top=Path("/a/copy"))
    names = sorted(file.name for file in kitchen.folder.iterdir())
    assert len(names) == 14
    (small.home / "link").symlink_to(kitchen.folder)
    assert forgotten(small, small.home / "link") == [
        "\n".join([f"Removed from {kitchen.folder}:", *(f"  - {name}" for name in names)]),
        f"The folder {kitchen.folder} was empty then, and is removed",
    ]
    assert not kitchen.folder.exists()


def test_what_a_diagnosis_did_not_make_stays(small: Small) -> None:
    """Also under a name that a form gives, and a page by its line alone, whatever its title is."""
    kitchen = Kitchen(small.home / "kept", small.root)
    file, far = kitchen.put(CLEAN), small.home / "far"
    far.write_text("far\n")
    (kitchen.folder / "kit-a.checks.7.json").symlink_to(far)
    (kitchen.folder / "kit-a.checks.8.json").mkdir()
    ours = f"# My title\n{MARK}\nmore\n"
    for name, text in {
        **dict.fromkeys(("mine.txt", "report.1.md", "kit-a.checks.json"), "mine\n"),
        "report.md": "# Diagnosis of the outage in May\n\nmine\n",
        "report.2.md": f"# Diagnosis of the outage in May\n\n{MARK}\n",
        "report.3.md": ours,
        "answers.txt": "# none\n",
        "backup.run.final.2.json": "mine\n",
        "notes.checks.1.part": "mine\n",
    }.items():
        (kitchen.folder / name).write_text(text)
    strange, no_file = "no form of a diagnosis made it", "it is no plain file, and no link is followed"
    no_page = "the line that marks the page of a diagnosis does not stand under its title"
    assert forgotten(small, kitchen.folder) == [
        f"Removed from {kitchen.folder}:\n  - answers.txt\n  - {file.name}\n  - report.3.md",
        "Left there:\n"
        "  - backup.run.final.2.json: it holds no JSON object\n"
        f"  - kit-a.checks.7.json: {no_file}\n"
        f"  - kit-a.checks.8.json: {no_file}\n"
        f"  - kit-a.checks.json: {strange}\n"
        f"  - mine.txt: {strange}\n"
        "  - notes.checks.1.part: no `.json` file of the same name stands beside it\n"
        f"  - report.1.md: {strange}\n"
        f"  - report.2.md: {no_page}\n"
        f"  - report.md: {no_page}",
        f"The folder {kitchen.folder} stays: it holds what is left",
    ]
    assert (len(list(kitchen.folder.iterdir())), far.read_text()) == (9, "far\n")
    assert forgotten(small, kitchen.folder)[0] == f"Nothing of a diagnosis was removed from {kitchen.folder}"


def test_a_folder_with_no_file_of_a_diagnosis(small: Small) -> None:
    """The answers and a half-written file go with a data file or a page alone."""
    folder = small.home / "kept"
    folder.mkdir()
    for name in ("answers.txt", "backup.checks.1.json", "backup.checks.1.part"):
        (folder / name).write_text("mine\n")
    alone = "it goes only with a data file or a page of a diagnosis, and none was removed"
    assert forgotten(small, folder) == [
        f"Nothing of a diagnosis was removed from {folder}",
        "Left there:\n"
        f"  - answers.txt: {alone}\n"
        "  - backup.checks.1.json: it holds no JSON object\n"
        f"  - backup.checks.1.part: {alone}",
        f"The folder {folder} stays: it holds what is left",
    ]
    assert len(list(folder.iterdir())) == 3


@SHUT
def test_what_the_system_does_not_let_go(small: Small) -> None:
    outer = small.home / "outer"
    outer.mkdir()
    kitchen = Kitchen(outer / "kept", small.root)
    file = kitchen.put(CLEAN)
    kitchen.answers("# none")
    kitchen.folder.chmod(0o500)
    said = forgotten(small, kitchen.folder)
    assert said[1] == (
        "Left there:\n  - answers.txt: it goes only with a data file or a page of a diagnosis, and none was"
        f" removed\n  - {file.name}: Permission denied"
    )
    kitchen.folder.chmod(0o700)
    outer.chmod(0o500)
    said = forgotten(small, kitchen.folder)
    outer.chmod(0o700)
    assert said[1] == f"The folder {kitchen.folder} stays: Permission denied"
    assert files.names(kitchen.folder, ".") == []
