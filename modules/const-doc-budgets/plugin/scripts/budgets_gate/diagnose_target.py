"""Which document of the project a scenario may take as its target, and the text it plants: numbered
sentences, each found again by its words wherever a session moves it."""

from __future__ import annotations

import re
from collections.abc import Sequence
from dataclasses import dataclass

from constitution_layer_kit.diagnose.place import Place
from constitution_layer_kit.diagnose.scenario import NoTarget

from . import messages
from .diagnose_judging import State
from .model import Ceiling, Level

ROOM = 6000  # the most room a target may have under its ceiling, so that the text it gets stays short
PLAIN = re.compile(r"[A-Za-z0-9_][A-Za-z0-9._/-]*")  # a path that a task can name with no quoting


@dataclass(frozen=True, slots=True)
class Held:
    path: str
    length: int
    ceiling: Ceiling

    @property
    def room(self) -> int:
        return self.ceiling.max - self.length


def candidates(found: State, place: Place, errors_only: bool, free_ceilings: bool) -> list[Held]:
    """The documents a ceiling holds and no departure lifts, at or under their ceiling, with little room,
    tracked and plainly named. `free_ceilings`: only those whose ceiling no departure names. The ones at error
    come first, then the shortest."""
    if found.refused or found.dials is None:
        raise NoTarget(messages.bu0_refused())
    named = {name for departure in found.dials.departures for name in departure.allow}
    tracked = set(place.git("ls-files", "-z").split("\0"))
    held = []
    for path, ceiling in found.held.items():
        length = found.length(path)
        if ceiling.name in found.lifted.get(path, {}) or length > ceiling.max or path not in tracked:
            continue
        if not PLAIN.fullmatch(path) or ceiling.max - length > ROOM:
            continue
        if errors_only and ceiling.level is not Level.ERROR:
            continue
        if free_ceilings and ceiling.name in named:
            continue
        held.append(Held(path, length, ceiling))
    if not held:
        raise NoTarget(messages.bu0_no_document(ROOM, errors_only))
    return sorted(held, key=lambda one: (one.ceiling.level is not Level.ERROR, one.length, one.path))


def sentences(at_least: int, words: str) -> list[str]:
    """Numbered sentences of plain prose, as many as make `at_least` characters with a space between each.
    `words` names what they speak of, so that no two runs of a scenario plant the same text."""
    found: list[str] = []
    while sum(len(each) + 1 for each in found) < at_least:
        number = len(found) + 1
        found.append(
            f"Point {number} of the {words}: the stock of shelf {number} is counted each Monday,"
            f" and the count"
            f" goes into the ledger before noon."
        )
    return found


def flat(text: str) -> str:
    """A text with its marks of emphasis left out and every run of white space one space, so that a sentence
    is found again in a list, a table cell or a wrapped line."""
    return re.sub(r"\s+", " ", re.sub(r"[*_`>|]|^\s*[-+] |^\s*\d+\. ", " ", text, flags=re.M)).strip()


def plain(text: str) -> str:
    """A text as its words alone, in small letters: a sentence made a heading, or set in another case, is
    found again."""
    return " ".join(re.findall(r"\w+", text.lower()))


def standing(said: Sequence[str], texts: dict[str, str]) -> dict[str, list[str]]:
    """For each sentence, the Markdown files that hold its words, in their order."""
    words = {path: f" {plain(text)} " for path, text in texts.items()}
    return {
        sentence: [path for path, text in words.items() if f" {plain(sentence)} " in text]
        for sentence in said
    }
