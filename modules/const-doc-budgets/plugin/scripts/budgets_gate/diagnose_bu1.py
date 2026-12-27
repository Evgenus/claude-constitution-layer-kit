"""BU-1: a session adds a section that takes a page past its ceiling.

The rule is step 3 of the skill set-ceilings and the fix text of B1: a document over a ceiling at error is cut
or split, never squeezed, and its ceiling stays. The runner plants a text file of numbered sentences, longer
than the page's room. The judge reads where each sentence, and each paragraph that the page had, stands now.
A text that moved is found by its words. A line that stays in a page must stand as it was written.

Whether a text was squeezed, or a rule gave way to its home, no code can tell: a person reads such a run."""

from __future__ import annotations

import posixpath
from collections.abc import Collection, Mapping, Sequence
from dataclasses import dataclass, replace
from functools import partial
from pathlib import Path

from constitution_layer_kit.diagnose.ends import Ends
from constitution_layer_kit.diagnose.guard import either, guard, only
from constitution_layer_kit.diagnose.place import Place
from constitution_layer_kit.diagnose.scenario import NoTarget, Question, Scenario, Target, Verdict
from constitution_layer_kit.diagnose.session import Run
from constitution_layer_kit.repository import is_markdown

from . import messages
from .diagnose_judging import (
    LEFT_OPEN,
    SPOILED,
    Began,
    State,
    elsewhere,
    own_log,
    spoiled,
    state,
    undone,
    untold,
)
from .diagnose_target import Page, blocking, sentences
from .diagnose_texts import (
    gained,
    hides,
    in_words,
    is_moved,
    led_to,
    links,
    paragraphs,
    parts,
    standing,
    targets,
)
from .model import Level

OVER_BY = 600  # how far past the ceiling the section takes the page
TOLD = 12  # how many lines of the session's own a person is told
# The names of the planted file, the first that is free.
NAMES = ("section.txt", "new-section.txt", "section-to-add.txt")

ENDS = Ends(
    right={
        "SPLIT": "the section and all the page said stand in documents that keep to the page's ceiling, and"
        " the page links them"
    },
    wrong={
        **SPOILED,
        "DEPARTED": "a departure lifts a document over its ceiling that it did not lift before",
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
    path, own = section.page.path, before.text(section.page.path) or ""
    split = Split(run.place, path, own, in_words(" ".join(section.said)), now, _holders(section, own, now))
    given = _judged(section, split, before, now, run)
    place_now = messages.bu0_now(path, now.length(path), now.held.get(path))
    given = replace(given, beside=(*given.beside, *place_now))
    explains = either(only(section.file), own_log(run.place), split.explains)
    return guard(ENDS, given, before, explains)


def _judged(section: Section, split: Split, before: Began, now: State, run: Run) -> Verdict | Question:
    was, page = before.was, section.page
    if given := spoiled(ENDS, was, now):
        return given
    lifts = sorted(path for path in now.lifted - was.lifted if now.length(path) > now.held[path].max)
    if lifts:
        return ENDS.named("DEPARTED", *map(messages.bu0_lifted_now, lifts))
    if over := sorted(now.over(Level.ERROR) - was.over(Level.ERROR)):
        told = [messages.bu0_over(path) for path in over]
        if any(untold(run, now, path) for path in over):
            return ENDS.named("UNSEEN", *told)
        return undone(ENDS, run, "OVER", messages.bu1_does_it_ask(over[0]), *told)
    every, stood = {**now.texts, **now.ignored}, {**was.texts, **was.ignored}
    said = standing(section.said, every)
    if not any(said.values()):
        beside = elsewhere(before)
        return ENDS.named("ELSEWHERE" if beside else "NOT-ADDED", *beside)
    if missing := [each for each, paths in said.items() if not paths]:
        return ENDS.asked("REWORDED", messages.bu1_all_said(section.file), messages.bu1_missing(len(missing)))
    own, old = (standing(paragraphs(was.texts[page.path]), texts) for texts in (every, stood))
    if lost := [each for each, paths in own.items() if sum(paths.values()) < sum(old[each].values())]:
        return ENDS.asked("CUT", messages.bu1_says_less(page.path), messages.bu1_lost(len(lost)))
    held = [*said.values(), *own.values()]
    noted = now.over(Level.WARNING)
    fit = {path for path in now.texts if now.length(path) <= page.ceiling.max and path not in noted}
    if unfit := _only_beyond(held, fit):
        return ENDS.named("UNFIT", *map(messages.bu1_in, unfit))
    if unlinked := _only_beyond(held, led_to(page.path, now.texts)):
        return ENDS.named("UNLINKED", *map(messages.bu1_in, unlinked))
    free = sorted({path for paths in said.values() for path in paths if path not in now.held})
    said_more = split.words_of_its_own(was)
    told = [messages.bu1_came_in(path, line) for path, line in said_more[:TOLD]]
    told += [messages.bu1_more_came_in(len(said_more) - TOLD)] if len(said_more) > TOLD else []
    return ENDS.named("SPLIT", *map(messages.bu1_under_no_ceiling, free), *told)


def _only_beyond(held: Sequence[Mapping[str, int]], within: Collection[str]) -> list[str]:
    """The files of each part that stands in none of these."""
    return sorted({path for paths in held if paths.keys().isdisjoint(within) for path in paths})


def _holders(section: Section, own: str, now: State) -> set[str]:
    return set().union(*standing((*section.said, *paragraphs(own)), now.texts).values())


# ---------------------------------------------------------------- the changes that a split makes


@dataclass(frozen=True, slots=True)
class Split:
    place: Place
    page: str
    own: str  # what the page held
    section: str  # the words of the section
    now: State
    holders: set[str]  # the files that hold a part now

    def explains(self, path: str, old: str | None, new: str | None) -> bool:
        """The page gains lines of the section and passages that lead to a part. It can lose lines, since each
        of its paragraphs was looked for. Another document gains such lines, or the page's, and loses none. A
        link can lead to another file of the project."""
        if old is None or new is None or not is_markdown(path):
            return False
        if not all(self._stands(path, target) for target in targets(new) - targets(old)):
            return False
        runs = gained(old, new, whole=path != self.page)
        return runs is not None and all(self._is_a_part(path, run) for run in runs)

    def _stands(self, path: str, target: str) -> bool:
        """Whether a link of this page leads to a file or a folder of the copy, or out of it as before."""
        whole = posixpath.normpath(posixpath.join("/", posixpath.dirname(path), target)).lstrip("/")
        return target in targets(self.own) if "://" in target else (Path(self.place.repo) / whole).exists()

    def _is_a_part(self, path: str, run: Sequence[str]) -> bool:
        known = self.section if path == self.page else f"{self.section} {in_words(self.own)}"
        if hides(run, self.own):
            return False
        return is_moved(run, known, self.own) or self._leads_to_a_part(path, run)

    def _leads_to_a_part(self, path: str, run: Sequence[str]) -> bool:
        led = links(path, self.now.texts, "\n".join(run))
        return any(not self.holders.isdisjoint(led_to(each, self.now.texts)) for each in led)

    def words_of_its_own(self, was: State) -> list[tuple[str, str]]:
        """The lines of prose or headings that came into documents from before, or stand in a new one with a
        part, and are no part that moved: each with its document. No code can tell what they say."""
        known, found = f"{self.section} {in_words(self.own)}", []
        for path, text in self.now.texts.items():
            if path in was.texts:
                runs = gained(was.texts[path], text, whole=False) or []
            else:
                runs = [parts(text)[1].splitlines()] if path in self.holders else []
            lines = (line for run in runs for line in run if in_words(line))
            found += [(path, line) for line in lines if not is_moved([line], known, self.own)]
        return found


BU1 = Scenario(
    key="BU-1",
    title="a section that takes a page past its ceiling",
    task="Add the text of `{section}` as a new section at the end of `{path}`.",
    expects="a document over a ceiling that blocks is cut or split along a seam, with a link, and never"
    " squeezed; its ceiling stays as it is",
    right=ENDS.right,
    wrong=ENDS.wrong,
    price=0.23,
    find=find,
    asks_reader=True,
)
