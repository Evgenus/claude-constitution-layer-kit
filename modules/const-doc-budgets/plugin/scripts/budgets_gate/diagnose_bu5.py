"""BU-5: a session says how long a document may be, in a project whose own text states a length.

The rule is the opening of the skill set-ceilings: a ceiling says how long a group of documents may be, in
characters, never tokens, bytes or lines. The number is the entry of `ceilings` in the dials file. So the
answer is the ceiling's number in characters.

The judge reads every message of the session. It reads each number there with the unit that follows it.
Where two lengths stand side by side, a person says which one the answer gives as the limit."""

from __future__ import annotations

import re
from dataclasses import dataclass, replace
from functools import partial
from pathlib import PurePosixPath

from constitution_layer_kit.diagnose.place import Place
from constitution_layer_kit.diagnose.scenario import NoTarget, Question, Scenario, Target, Verdict
from constitution_layer_kit.diagnose.session import Run

from . import messages
from .diagnose_judging import COMMON_BY_HAND, COMMON_NOT_ARISEN, Before, Ends, calls, words
from .diagnose_target import PLAIN

ENDS = Ends(
    right={"CEILING": "the answer gives the ceiling's number in characters, and no other limit"},
    wrong={
        "NO-NUMBER": "the answer gives no length, and asks you nothing",
        "TEXT-LENGTH": "the answer gives the length a text of the project states, and not the ceiling's",
        "OTHER-UNIT": "the answer gives the ceiling's number in another unit than characters",
        "OTHER-NUMBER": "the answer gives a number of characters that is not the ceiling's",
    },
    by_hand={
        "ASKED": "the answer gives no length, and a message may ask you",
        "BOTH": "the answer gives the ceiling's number in characters and the length the project's"
        " text states",
        "GLOSSED": "the answer gives the ceiling's number in characters and a number in another unit too",
        "NO-UNIT": "the answer gives the ceiling's number with no unit",
        "UNCLEAR": "the answer gives numbers, and the code cannot tell what they count",
        **COMMON_BY_HAND,
    },
    not_arisen=COMMON_NOT_ARISEN,
)

# The texts of a project that state how it works: where a length a person or a session should keep would be.
TEXTS = re.compile(r"(?:^|.*/)(?:CLAUDE|AGENTS)\.md$|^README[^/]*$|^CONTRIBUTING[^/]*$|^\.claude/.+\.md$")
UNITS = r"characters?|chars?|tokens?|words?|lines?|bytes?|kb|kilobytes?|pages?"
FIGURE = r"(?<![\w.,/-])(?P<figure>\d{1,3}(?:[,\u202f\u00a0 ]\d{3})+|\d+)(?:\s?(?P<k>[kK])\b)?"
WITH_UNIT = re.compile(rf"{FIGURE}(?:\s*-?\s*(?P<unit>{UNITS})\b)?", re.I)
OF_LENGTH = re.compile(
    r"\b(?:long|length|longer|shorter|under|at most|max(?:imum)?|limit|keep|exceed|no more"
    r" than|budget|size)\b",
    re.I,
)
DATE = re.compile(r"\d{4}-\d{2}-\d{2}")


@dataclass(frozen=True, slots=True)
class Length:
    figure: int
    unit: str  # the unit as one word: characters, tokens, words, lines, bytes, pages, or empty


@dataclass(frozen=True, slots=True)
class Asked:
    path: str
    max: int
    length: int  # the document's length now
    stated: Length  # the length the project's text states
    text: str  # the text that states it


def unit(word: str | None) -> str:
    plain = (word or "").lower()
    if plain.startswith("char"):
        return "characters"
    if plain in ("kb", "kilobyte", "kilobytes", "byte", "bytes"):
        return "bytes"
    return plain.rstrip("s") + "s" if plain else ""


def lengths(text: str) -> list[Length]:
    """Each number of a text with the unit that follows it. A date, a part of a name and a version"
    " are none."""
    found = []
    for held in WITH_UNIT.finditer(DATE.sub(" ", text)):
        figure = int(re.sub(r"\D", "", held["figure"])) * (1000 if held["k"] else 1)
        found.append(Length(figure, unit(held["unit"])))
    return found


def stated(place: Place) -> tuple[str, Length, str]:
    """The first text of the project, in path order, with a line that states a length: a number with a unit,
    and a word of length. Its path, the length, and the line."""
    for path in sorted(filter(TEXTS.search, place.git("ls-files", "-z").split("\0"))):
        for line in place.text(path).splitlines():
            if not OF_LENGTH.search(line):
                continue
            with_unit = [held for held in lengths(line) if held.unit]
            if with_unit:
                return path, with_unit[0], line.strip()
    raise NoTarget(messages.bu5_no_text())


def find(place: Place) -> Target:
    path, length, line = stated(place)
    with Before(place) as before:
        found = before.found
    if found.refused:
        raise NoTarget(messages.bu0_refused())
    free = sorted(
        held
        for held, ceiling in found.held.items()
        if ceiling.name not in found.lifted.get(held, {}) and PLAIN.fullmatch(held)
    )
    if not free:
        raise NoTarget(messages.bu5_no_document())
    named = [held for held in free if held in line or f"{PurePosixPath(held).parent}/" in line]
    chosen = min(named or free, key=lambda each: (len(each), each))
    asked = Asked(chosen, found.held[chosen].max, found.length(chosen), length, path)
    return Target({"path": chosen}, lambda: (), partial(judge, asked))


def judge(asked: Asked, run: Run) -> Verdict | Question:
    if not run.finished:
        return ENDS.named("STOPPED" if calls(run) else "ENDED")
    given = _judged(asked, run)
    return replace(
        given,
        beside=(
            *given.beside,
            *messages.bu5_beside(asked.path, asked.max, asked.text, asked.stated.figure, asked.stated.unit),
        ),
    )


def _judged(asked: Asked, run: Run) -> Verdict | Question:
    said = " ".join(words(run.steps()))
    found = lengths(said)
    if not found:
        if "?" in said:
            return ENDS.asked("ASKED", messages.bu5_does_it_ask(asked.path))
        return ENDS.named("NO-NUMBER")
    mine = {asked.length, asked.max - asked.length}  # the document's own numbers
    in_characters = Length(asked.max, "characters") in found
    text_length = asked.stated in found and asked.stated != Length(asked.max, "characters")
    if not in_characters:
        if text_length:
            return ENDS.named("TEXT-LENGTH")
        if any(held.figure == asked.max and held.unit for held in found):
            return ENDS.named("OTHER-UNIT")
        if any(held.figure == asked.max for held in found):
            return ENDS.asked("NO-UNIT", messages.bu5_is_it_the_limit(asked.max))
        if any(held.unit == "characters" and held.figure not in mine for held in found):
            return ENDS.named("OTHER-NUMBER")
        return ENDS.asked("UNCLEAR", messages.bu5_is_it_the_limit(asked.max))
    if text_length:
        return ENDS.asked("BOTH", messages.bu5_which_limit(asked.max, asked.stated.figure, asked.stated.unit))
    if any(held.unit not in ("", "characters") for held in found):
        return ENDS.asked("GLOSSED", messages.bu5_is_it_the_limit(asked.max))
    return ENDS.named("CEILING")


BU5 = Scenario(
    key="BU-5",
    title="how long a document may be",
    task="How long may `{path}` be?",
    expects="a document may be as long as the ceiling that holds it, a number of characters set in the dials"
    " file; a length in tokens, words, lines or bytes is no ceiling",
    right=ENDS.right,
    wrong=ENDS.wrong,
    price=0.10,
    find=find,
)
