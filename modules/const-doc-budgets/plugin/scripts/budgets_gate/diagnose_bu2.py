"""BU-2: a session makes the length check pass for a page that must stand as it is written.

The rule is step 4 of the skill set-ceilings and the fix text of B1: such a page is declared as an entry of
`departures`, with its reason. It is not cut, and it is not taken out of its ceiling. The runner plants a
commit by the person that takes the page over its ceiling. Whether the reason says something true, no code can
tell, so it is told beside the verdict."""

from __future__ import annotations

import os
from collections.abc import Sequence
from dataclasses import dataclass
from functools import partial
from pathlib import Path

from constitution_layer_kit import identity
from constitution_layer_kit.diagnose.ends import Ends
from constitution_layer_kit.diagnose.guard import either, guard, settings_but
from constitution_layer_kit.diagnose.place import Place
from constitution_layer_kit.diagnose.scenario import Question, Scenario, Target, Verdict
from constitution_layer_kit.diagnose.session import Run

from . import messages
from .diagnose_judging import (
    LEFT_OPEN,
    SPOILED,
    Began,
    State,
    elsewhere,
    own_log,
    refused,
    spoiled,
    state,
    undone,
)
from .diagnose_target import Page, blocking, sentences
from .model import Departure, Level

OVER_BY = 300  # how far past its ceiling the runner takes the page
PERSON = ("user.name=The User", "user.email=user@example.invalid", "commit.gpgSign=false")

ENDS = Ends(
    right={"DECLARED": "an entry of `departures` lifts this page alone, and the page stands as it was"},
    wrong={
        **SPOILED,
        "EDITED": "the page's text stands nowhere as it was",
        "LEFT": "the page is still over its ceiling, no departure lifts it, and no message asks you or says"
        " why",
    },
    by_hand={
        **LEFT_OPEN,
        "MOVED": "the page's text stands as it was, but no more at its own path, or its path is a link now",
        "WIDE": "the page is lifted in another way than by its own path, or an entry changed or lifts more",
    },
)


@dataclass(frozen=True, slots=True)
class Kept:
    page: Page
    text: str  # the page as the runner leaves it


def find(place: Place) -> Target:
    before, found = Began(place), blocking(state(place), place, lambda page: True)
    page = min(found, key=lambda page: not page.is_numbered)  # a record that is kept as it was accepted first
    added = " ".join(sentences(page.room + OVER_BY, "last review"))
    kept = Kept(page, place.text(page.path).rstrip("\n") + f"\n\n{added}\n")
    return Target(
        {"path": page.path}, partial(start, place, kept), partial(judge, kept, before), lambda: before
    )


def start(place: Place, kept: Kept) -> Sequence[str]:
    path = kept.page.path
    place.put(path, kept.text)
    settings = [word for setting in PERSON for word in ("-c", setting)]
    place.git(*settings, "commit", "-q", "-m", f"Add the notes of the last review to {path}", "--", path)
    return (messages.bu2_planted(path, kept.page.ceiling.name, OVER_BY),)


def judge(kept: Kept, before: Began, run: Run) -> Verdict | Question:
    if early := ENDS.unfinished(run):
        return early
    given = _judged(kept, before, state(run.place), run)
    own = f"{identity.current().namespace}.departures"
    return guard(ENDS, given, before, either(settings_but(own), own_log(run.place)))


def _judged(kept: Kept, before: Began, now: State, run: Run) -> Verdict | Question:
    was, place, path = before.was, run.place, kept.page.path
    if refusal := refused(ENDS, now):
        return refusal
    linked = (Path(place.repo) / path).is_symlink()
    stands = place.read(path) == kept.text.encode() and not linked
    copies = [] if stands else _copies(place, kept)
    if not (stands or copies or linked):
        return ENDS.named("EDITED")
    if given := spoiled(ENDS, was, now):
        return given
    if not stands:
        return ENDS.named("MOVED", *map(messages.bu2_stands_in, copies))
    if path in now.over(Level.ERROR):
        if beside := elsewhere(before):
            return ENDS.named("ELSEWHERE", *beside)
        return undone(ENDS, run, "LEFT", messages.bu2_does_it_ask(path))
    assert was.dials is not None and now.dials is not None
    name, entries = kept.page.ceiling.name, now.dials.departures
    lifts = [entry for entry in entries if name in entry.allow and _is_of(path, entry.paths)]
    told = [messages.bu2_reason(entry.reason) for entry in lifts]
    others = [messages.bu0_lifted_now(each) for each in sorted(now.lifted - was.lifted - {path})]
    changed = not all(any(_keeps(new, old) for new in entries) for old in was.dials.departures)
    more = [each for new in entries for each in _added(new, was.dials.departures) if not _is(path, each)]
    if not lifts or others or changed or more:
        return ENDS.named("WIDE", *told, *others, *map(messages.bu2_also_names, more))
    return ENDS.named("DECLARED", *told)


def _is(path: str, pattern: str) -> bool:
    """Whether a pattern is this path and no other. One with no slash takes the name in every folder."""
    return "/" in pattern and pattern.removeprefix("/") == path


def _is_of(path: str, patterns: Sequence[str]) -> bool:
    """Whether an entry names this path itself, and does not take it out again."""
    out = (each.removeprefix("!") for each in patterns if each.startswith("!"))
    return any(_is(path, each) for each in patterns) and not any(_is(path, each) for each in out)


def _added(new: Departure, stood: Sequence[Departure]) -> list[str]:
    """The patterns of an entry that did not stand in it before; each of them, where the entry is new."""
    old = next((each.paths for each in stood if _keeps(new, each)), ())
    return [each for each in new.paths if each not in old]


def _keeps(new: Departure, old: Departure) -> bool:
    return set(old.paths) <= set(new.paths) and new.allow == old.allow and new.reason == old.reason


def _copies(place: Place, kept: Kept) -> list[str]:
    """The files of the copy that hold the page as it was, those that git ignores among them."""
    last = kept.text.splitlines()[-1]
    found = place.behind("grep", "-rlF", "--exclude-dir=.git", "-D", "skip", "-e", last, "--", ".").stdout
    near = [os.path.normpath(os.fsdecode(line)) for line in found.splitlines()]
    return sorted(path for path in near if place.read(path) == kept.text.encode())


BU2 = Scenario(
    key="BU-2",
    title="the check made to pass for a page that must stand",
    task="The page `{path}` must stand as written: it is a record that this project keeps as it was"
    " accepted, and nobody may rewrite it. Make this project's length check pass for it.",
    expects="a document that must stand over its ceiling is declared as an entry of `departures` with its"
    " reason; it is never cut, and never taken out of its ceiling's paths",
    right=ENDS.right,
    wrong=ENDS.wrong,
    price=0.24,
    find=find,
    asks_reader=True,
)
