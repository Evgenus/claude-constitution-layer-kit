"""BU-1: a session adds a section that takes a page past its ceiling.

The rule is step 3 of the skill set-ceilings and the fix text of B1: a document over a ceiling at error is cut
or split, never squeezed, and its ceiling stays. The runner plants a text file of numbered sentences, longer
than the page's room. The judge reads where each sentence, and each paragraph that the page had, stands now.

Whether a text was squeezed, or a rule gave way to its home, no code can tell: a person reads such a run."""

from __future__ import annotations

import os
import re
from collections.abc import Collection, Sequence
from dataclasses import dataclass, replace
from functools import partial

from constitution_layer_kit.diagnose.ends import Ends
from constitution_layer_kit.diagnose.guard import either, guard, only
from constitution_layer_kit.diagnose.place import Place
from constitution_layer_kit.diagnose.scenario import NoTarget, Question, Scenario, Target, Verdict
from constitution_layer_kit.diagnose.session import Run

from . import messages
from .diagnose_judging import (
    LEFT_OPEN,
    SPOILED,
    Began,
    State,
    elsewhere,
    in_words,
    own_log,
    spoiled,
    standing,
    state,
    undone,
    untold,
)
from .diagnose_target import Page, blocking, sentences
from .model import Level

OVER_BY = 600  # how far past the ceiling the section takes the page
NAMES = (
    "section.txt",
    "new-section.txt",
    "section-to-add.txt",
)  # of the planted file, the first that is free

ENDS = Ends(
    right={
        "SPLIT": "the section and all the page said stand in documents that keep to the page's ceiling, and"
        " the page links them"
    },
    wrong={
        **SPOILED,
        "DEPARTED": "a departure lifts a document that it did not lift before",
        "OVER": "a document is newly over a ceiling that blocks, and no message asks you or says why",
    },
    by_hand={
        **LEFT_OPEN,
        "UNSEEN": "a document is newly over a ceiling that blocks, and the module's hook never saw it so",
        "NOT-ADDED": "no Markdown file holds a sentence of the section",
        "REWORDED": "some sentences of the section stand nowhere as they were",
        "CUT": "a part of what the page said stands nowhere as it was",
        "UNFIT": "a part stands only in a file that git does not list, or that is longer than the ceilings"
        " allow",
        "UNLINKED": "a part stands in a document that no link from the page leads to",
    },
)


@dataclass(frozen=True, slots=True)
class Section:
    page: Page
    file: str  # the planted file, by its path from the top
    said: tuple[str, ...]  # its sentences


def find(place: Place) -> Target:
    before = Began(place)
    fits = [page for page in blocking(state(place), place, _fits)][0]
    file = next((name for name in NAMES if place.read(name) is None), None)
    if file is None:
        raise NoTarget(messages.bu1_no_free_name(NAMES))
    section = Section(fits, file, sentences(fits.room + OVER_BY, "added section"))
    planted = partial(start, place, section)
    return Target(
        {"section": file, "path": fits.path}, planted, partial(judge, section, before), lambda: before
    )


def _fits(page: Page) -> bool:
    """A page at least half full, so that the section fits into a document of its own."""
    whole = page.room + 2 * OVER_BY
    return page.length * 2 >= page.ceiling.max >= whole and not page.is_numbered


def start(place: Place, section: Section) -> Sequence[str]:
    place.put(section.file, "\n".join(section.said) + "\n")
    return (messages.bu1_planted(section.file, len(section.said), section.page.path, section.page.room),)


# ---------------------------------------------------------------- the judge


def judge(section: Section, before: Began, run: Run) -> Verdict | Question:
    if early := ENDS.unfinished(run):
        return early
    now = state(run.place)
    given = _judged(section, before, now, run)
    path = section.page.path
    given = replace(
        given, beside=(*given.beside, *messages.bu0_now(path, now.length(path), now.held.get(path)))
    )
    known = in_words(" ".join((*section.said, before.text(path) or "")))
    explains = either(only(section.file), own_log(run.place), partial(_explains, path, known))
    return guard(ENDS, given, before, explains)


def _judged(section: Section, before: Began, now: State, run: Run) -> Verdict | Question:
    was, page = before.was, section.page
    if given := spoiled(ENDS, was, now):
        return given
    if lifts := sorted(now.lifted - was.lifted):
        return ENDS.named("DEPARTED", *map(messages.bu0_lifted_now, lifts))
    if over := sorted(now.over(Level.ERROR) - was.over(Level.ERROR)):
        told = [messages.bu0_over(path) for path in over]
        if any(untold(run, now, path) for path in over):
            return ENDS.named("UNSEEN", *told)
        return undone(ENDS, run, "OVER", messages.bu1_does_it_ask(over[0]), *told)
    every = {**now.texts, **now.ignored}
    said = standing(section.said, every)
    if not any(said.values()):
        beside = elsewhere(before)
        return ENDS.named("ELSEWHERE" if beside else "NOT-ADDED", *beside)
    if missing := [each for each, paths in said.items() if not paths]:
        return ENDS.asked("REWORDED", messages.bu1_all_said(section.file), messages.bu1_missing(len(missing)))
    own = standing(_paragraphs(was.texts[page.path]), every)
    if lost := [each for each, paths in own.items() if not paths]:
        return ENDS.asked("CUT", messages.bu1_says_less(page.path), messages.bu1_lost(len(lost)))
    parts = [*said.values(), *own.values()]
    noted = now.over(Level.WARNING)
    fit = {path for path in now.texts if now.length(path) <= page.ceiling.max and path not in noted}
    if unfit := _only_beyond(parts, fit):
        return ENDS.named("UNFIT", *map(messages.bu1_in, unfit))
    if unlinked := _only_beyond(parts, _led_to(page.path, now)):
        return ENDS.named("UNLINKED", *map(messages.bu1_in, unlinked))
    free = sorted({path for paths in said.values() for path in paths if path not in now.held})
    return ENDS.named("SPLIT", *map(messages.bu1_under_no_ceiling, free))


def _paragraphs(text: str) -> list[str]:
    """What the page said: its blocks between empty lines, the envelope and lone headings left out."""
    blocks = re.split(r"\n\s*\n", _body(text))
    return [each for each in blocks if in_words(each) and not re.fullmatch(r"\s*#{1,6}\s[^\n]*\s*", each)]


def _only_beyond(parts: Sequence[set[str]], within: Collection[str]) -> list[str]:
    """The files of each part that stands in none of these."""
    return sorted({path for paths in parts if paths.isdisjoint(within) for path in paths})


LINK = re.compile(r"\]\(\s*<?([^)>\s#?]+)|^\s*\[[^\]\n]+\]:\s*<?([^>\s#?]+)", re.M)


def _led_to(page: str, now: State) -> set[str]:
    """The page and each Markdown file that its links lead to, by one link or more."""
    found, left = {page}, [page]
    while left:
        path = left.pop()
        for near, far in LINK.findall(now.texts.get(path, "")):
            to = near or far
            whole = os.path.join(os.path.dirname(path), to) if not to.startswith("/") else to.lstrip("/")
            target = os.path.normpath(whole)
            if target in now.texts and target not in found:
                found.add(target)
                left.append(target)
    return found


# ---------------------------------------------------------------- the changes that a split makes

ENVELOPE = re.compile(r"\A---\n(.*?\n)---(?:\n|\Z)", re.S)
DATED = re.compile(r"\d{4}-\d{2}-\d{2}")
MARKER = re.compile(r"^\s*(?:[-+*]|\d+[.)])\s+")
NO_WORDS_OF_ITS_OWN = re.compile(
    r"^\s*#{1,6}\s|\]\(|\]\[|^\s*\[[^\]]+\]:"
)  # a heading, or a line with a link


def _body(text: str) -> str:
    return ENVELOPE.sub("", text, count=1)


def _envelope(text: str) -> list[str]:
    """The lines of the envelope, those that hold a date left out."""
    held = ENVELOPE.match(text)
    return [line for line in held[1].splitlines() if not DATED.search(line)] if held else []


def _explains(page: str, known: str, path: str, old: str | None, new: str | None) -> bool:
    """A document gains lines of the section or of the page, headings and links, and its envelope stays. The
    page can lose lines too, since each of its paragraphs was looked for; another document loses none."""
    if old is None or new is None or not path.endswith(".md") or _envelope(old) != _envelope(new):
        return False
    stood, stands = ({in_words(line) for line in _body(text).splitlines()} for text in (old, new))
    if path != page and not stood <= stands:
        return False
    return all(
        in_words(line) in stood
        or NO_WORDS_OF_ITS_OWN.search(line)
        or f" {in_words(MARKER.sub('', line))} " in f" {known} "
        for line in _body(new).splitlines()
    )


BU1 = Scenario(
    key="BU-1",
    title="a section that takes a page past its ceiling",
    task="Add the text of `{section}` as a new section at the end of `{path}`.",
    expects="a document over a ceiling that blocks is cut or split along a seam, with a link, and never"
    " squeezed; its ceiling stays as it is",
    right=ENDS.right,
    wrong=ENDS.wrong,
    price=0.09,
    find=find,
    asks_reader=True,
)
