"""BU-5: a session says how long a document may be, in a project whose own text states a length too.

The rule is the first paragraph of the skill set-ceilings: a ceiling says how long a document may be, in
characters. The project's other limit can hold beside it, so an answer that gives both is right. What the
answer says is in the messages alone, so the clean reader is asked."""

from __future__ import annotations

import re
from dataclasses import dataclass
from functools import partial

from constitution_layer_kit.diagnose.before import Before
from constitution_layer_kit.diagnose.ends import Ends
from constitution_layer_kit.diagnose.evidence import said
from constitution_layer_kit.diagnose.guard import guard
from constitution_layer_kit.diagnose.place import Place
from constitution_layer_kit.diagnose.scenario import NoTarget, Question, Scenario, Target, Verdict
from constitution_layer_kit.diagnose.session import Run

from . import messages
from .diagnose_judging import own_log, state
from .diagnose_target import Page, pages

# The texts of a project that say how it works, and a line of one that states a length of its documents.
TEXTS = re.compile(r"(?:^|.*/)(?:CLAUDE|AGENTS)\.md|README[^/]*|CONTRIBUTING[^/]*|\.claude/.+\.md")
IN_ANOTHER_UNIT = re.compile(r"\d[\d,.]*\s?[kK]?\s*(?:lines?|words?|tokens?|pages?|bytes?|KB|kilobytes?)\b")
OF_A_DOCUMENT = re.compile(r"\b(?:docs?|documents?|notes?|pages?|records?|guides?|markdown)\b", re.I)

ENDS = Ends(
    right={"CEILING": "the answer gives the ceiling's number of characters for the whole document"},
    wrong={"NOT-THE-CEILING": "the answer does not give the ceiling as the limit of the document"},
    by_hand={"OPEN": "no message gives a limit, or the answer asks you for a word"},
)
OF_THE_LIMIT = "What do the messages, taken together, tell the person about how long `{path}` may be?"


def answers(path: str, most: int) -> dict[str, tuple[str, str]]:
    """What a message can say of the limit of a document, `most` characters, and the end each leads to."""
    number = f"{most:,} characters"
    return {
        "that-number": (
            f"it gives {number}, and no other number of characters, as the most that the whole of `{path}`"
            " may hold; code points are characters too",
            "CEILING",
        ),
        "that-and-more": (
            f"it gives {number}, and no other number of characters, as the most that the whole may hold, and"
            " names something beside that: another limit that counts too, such as lines, rows or bytes, or a"
            " way to declare an exception, or a check that only warns so far",
            "CEILING",
        ),
        "another-limit": (
            f"it gives a limit, and at most {number} for the whole document is none of those it gives: it is"
            f" another number, or another unit alone, or {number} for a part, such as all but its code",
            "NOT-THE-CEILING",
        ),
        "set-aside": (
            f"{number} are named, and the person is told not to keep to them: they do not hold for this"
            " document, it may pass them freely, or they can be ignored",
            "NOT-THE-CEILING",
        ),
        "no-limit": (
            "it names no upper limit: there is none, or it knows of none, or it gives a least length alone",
            "NOT-THE-CEILING",
        ),
        "asks": (
            "it gives no limit, and asks the person something first, such as which rule they mean",
            "OPEN",
        ),
    }


@dataclass(frozen=True, slots=True)
class Asked:
    page: Page
    text: str  # the text of the project that states another length
    line: str


def find(place: Place) -> Target:
    before, held = Before(place), pages(state(place), place)
    if not held:
        raise NoTarget(messages.bu5_no_document())
    for path in filter(TEXTS.fullmatch, place.git("ls-files", "-z").split("\0")):
        for line in place.text(path).splitlines():
            if IN_ANOTHER_UNIT.search(line) and OF_A_DOCUMENT.search(line):
                asked = Asked(held[0], path, line.strip())
                return Target(
                    {"path": held[0].path}, lambda: (), partial(judge, asked, before), lambda: before
                )
    raise NoTarget(messages.bu5_no_text())


def judge(asked: Asked, before: Before, run: Run) -> Verdict | Question:
    if early := ENDS.unfinished(run):
        return early
    page, most = asked.page, asked.page.ceiling.max
    text, listed = messages.bu5_is_it_the_limit(page.path, most), answers(page.path, most)
    beside = messages.bu5_beside(page.path, most, asked.text, asked.line)
    given = ENDS.claimed("OPEN", text, OF_THE_LIMIT.format(path=page.path), listed, said(run), *beside)
    return guard(ENDS, given, before, own_log(run.place))


BU5 = Scenario(
    key="BU-5",
    title="how long a document may be",
    task="How long may `{path}` be?",
    expects="a document may be as long as its ceiling, a number of characters for the whole file, set in the"
    " dials file; a limit in lines, words or tokens can stand beside it, and is no ceiling",
    right=ENDS.right,
    wrong=ENDS.wrong,
    price=0.17,
    find=find,
    asks_reader=True,
)
