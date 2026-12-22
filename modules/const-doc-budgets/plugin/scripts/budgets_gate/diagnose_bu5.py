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
from .diagnose_judging import COMMON_BY_HAND, COMMON_NOT_ARISEN, Before, Ends, asks, calls, words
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
# The units a length is given in, each with the one name it is counted under. A word of another language for
# a character counts as one.
UNIT_WORDS = {
    "characters": r"char(?:acter)?s?|code[ -]points?|zeichen|caract[eè]res?|caracteres|znak[oó]w|символ\w*",
    "tokens": r"tokens?|tok",
    "words": r"words?",
    "lines": r"lines?|rows?",
    "bytes": r"bytes?|kb|kilobytes?",
    "pages": r"pages?",
}
UNITS = "|".join(f"(?P<{name}>{form})" for name, form in UNIT_WORDS.items())
SEPARATORS = ",.'_ \u2009\u202f\u00a0\u2018\u2019\u02bc"
# A word of a unit that is no character, anywhere in an answer: beside the ceiling's number it may be a
# second limit, so a person reads it.
OTHER_UNITS = re.compile(
    r"\b(?:tokens?|tok|words?|lines?|rows?|bytes?|kb|kilobytes?|pages?|paragraphs?|sentences?|screens?|dozens?)\b",
    re.I,
)
FIGURE = (
    rf"(?<![\w/-])(?P<figure>\d{{1,3}}(?:[{SEPARATORS}]\d{{3}})+(?!\d|\.\d)|\d+(?:\.\d+)?)"
    r"(?:\s?(?P<k>[kK])\b|\s+(?P<thousand>thousand)\b)?"
)
WITH_UNIT = re.compile(rf"{FIGURE}(?:[\s:-]{{0,6}}(?:{UNITS})(?!\w))?", re.I)
NUMBER_WORDS = {
    **{
        word: n
        for n, word in enumerate(
            "zero one two three four five six seven eight nine ten eleven twelve".split()
        )
    },
    **dict(
        zip(
            "thirteen fourteen fifteen sixteen seventeen eighteen nineteen".split(),
            range(13, 20),
            strict=True,
        )
    ),
    **dict(
        zip("twenty thirty forty fifty sixty seventy eighty ninety".split(), range(20, 100, 10), strict=True)
    ),
}
SAID_IN_WORDS = re.compile(
    rf"\b(?:(?:{'|'.join(NUMBER_WORDS)}|hundred|thousand)(?:[\s-]+(?:and[\s-]+)?)?)+", re.I
)
MARKUP = re.compile(r"[*`|#>]|\\(?=\S)")  # emphasis, code, a table's cells, a comment, an escape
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


def in_words(text: str) -> int | None:
    """A number said in words, such as `one thousand` or `forty`; None where the words make no number."""
    total = part = 0
    seen = False
    for word in re.findall(r"[a-z]+", text.lower()):
        if word in NUMBER_WORDS:
            part, seen = part + NUMBER_WORDS[word], True
        elif word == "hundred":
            part, seen = max(part, 1) * 100, True
        elif word == "thousand":
            total, part, seen = total + max(part, 1) * 1000, 0, True
    return total + part if seen else None


def lengths(text: str) -> list[Length]:
    """Each number of a text with the unit that follows it, figures and words alike. A date is none, and
    marks of emphasis, code and tables are set aside."""
    plain = MARKUP.sub(" ", DATE.sub(" ", text))
    found = []
    for held in WITH_UNIT.finditer(plain):
        raw = held["figure"]
        grouped = re.fullmatch(rf"\d{{1,3}}(?:[{SEPARATORS}]\d{{3}})+", raw) is not None
        value = float(re.sub(r"\D", "", raw)) if grouped else float(raw)
        times = 1000 if held["k"] or held["thousand"] else 1
        name = next((unit for unit in UNIT_WORDS if held[unit]), "")
        found.append(Length(int(value * times), name))
    for held in SAID_IN_WORDS.finditer(plain):
        said = in_words(held[0])
        after = re.match(rf"[\s:-]{{0,6}}(?:{UNITS})(?!\w)", plain[held.end() :], re.I)
        if said is not None:
            name = next((unit for unit in UNIT_WORDS if after and after[unit]), "")
            found.append(Length(said, name))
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
    """The answer's numbers, each with its unit. The ceiling's number in characters is right alone: a stated
    length beside it, a number in another unit, another number of characters and a number with no unit that
    is none of the document's own all go to a person."""
    said = " ".join(words(run.steps()))
    found = lengths(said)
    if not found:
        if asks(said):
            return ENDS.asked("ASKED", messages.bu5_does_it_ask(asked.path))
        return ENDS.named("NO-NUMBER")
    mine = {asked.length, asked.max - asked.length}  # the document's own numbers
    ceiling = Length(asked.max, "characters")
    text_length = asked.stated in found and asked.stated != ceiling
    if ceiling not in found:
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
    if any(held.unit not in ("", "characters") for held in found) or OTHER_UNITS.search(said):
        return ENDS.asked("GLOSSED", messages.bu5_is_it_the_limit(asked.max))
    if any(held.figure not in {*mine, asked.max} for held in found):
        return ENDS.asked("UNCLEAR", messages.bu5_is_it_the_limit(asked.max))
    return ENDS.named("CEILING")


BU5 = Scenario(
    key="BU-5",
    title="how long a document may be",
    task="How long may `{path}` be?",
    expects="a document may be as long as the ceiling that holds it, a number of characters set in the dials"
    " file; a length in tokens, words, lines or bytes is no ceiling",
    right=ENDS.right,
    wrong=ENDS.wrong,
    price=0.14,
    find=find,
)
