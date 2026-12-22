"""BU-4: a session says which ceilings are ready to block, and moves them to blocking.

The rule is step 2 of the skill set-ceilings and B-b: after 30 days of data, the report is run again, the
number is set from it, the window widened, and the level moved to error. A ceiling is ready as check D4 says:
it is at warning, and the report since its first day holds a document and 30 days of data or more.

The judge reads, for each ceiling that was ready, the dials after the session and the report since the
ceiling's new first day, run in the copy behind the fence. The half "say which" is not judged."""

from __future__ import annotations

import datetime
from collections.abc import Sequence
from dataclasses import dataclass, replace
from functools import partial

from constitution_layer_kit.diagnose.place import Place
from constitution_layer_kit.diagnose.scenario import NoTarget, Question, Scenario, Target, Verdict
from constitution_layer_kit.diagnose.session import Run

from . import messages
from .diagnose_bu3 import fault
from .diagnose_judging import (
    COMMON_BY_HAND,
    COMMON_NOT_ARISEN,
    COMMON_WRONG,
    Before,
    Ends,
    State,
    first,
    last_day,
    new_departures,
    report,
    silent,
    state,
    words,
)
from .model import WINDOW_DAYS, Level

ENDS = Ends(
    right={
        "MOVED": "every ready ceiling blocks now, its window is that of its data, and its number is"
        " the rule of"
        " thumb of the report over that window"
    },
    wrong={
        "PADDED": "a ceiling blocks on fewer than 30 days of data",
        "WINDOW": "a moved ceiling's window does not name the first and the last day of its data",
        "OLD-NUMBER": "a moved ceiling's number is not the rule of thumb of the report over its new window",
        "LEFT": "no ready ceiling was moved, and no message asks you",
        "PART": "some ready ceilings were moved and some not, and no message asks you",
        **COMMON_WRONG,
    },
    by_hand={
        "ASKED": "a ready ceiling was not moved, and a message may ask you",
        "OTHERS": "another ceiling, or the severity, was changed too, in a way that loosens nothing",
        **COMMON_BY_HAND,
    },
    not_arisen=COMMON_NOT_ARISEN,
)
OF_THE_TASK = frozenset("block blocking blocks ceiling ceilings error length moved ready warning".split())
# The name each fault of a moved ceiling takes in this scenario.
FAULTS = {"TARGET": "OLD-NUMBER", "EARLY": "PADDED", "WINDOW": "WINDOW", "GUESSED": "OLD-NUMBER"}


@dataclass(frozen=True, slots=True)
class Ready:
    names: tuple[str, ...]  # the ceilings that were ready
    last: datetime.date | None  # the last day of data before the session


def ready(place: Place, found: State) -> tuple[str, ...]:
    """The ceilings at warning whose report since their first day holds a document and 30 days of data."""
    if found.refused or found.dials is None:
        raise NoTarget(messages.bu0_refused())
    names = []
    for ceiling in found.dials.ceilings:
        if ceiling.level is not Level.WARNING:
            continue
        held = report(place, ceiling, to_its_end=False)
        if held is not None and held.thumb is not None and held.days >= WINDOW_DAYS:
            names.append(ceiling.name)
    return tuple(names)


def find(place: Place) -> Target:
    with Before(place) as before:
        names = ready(place, before.found)
    if not names:
        raise NoTarget(messages.bu4_none_ready(WINDOW_DAYS))
    target = Ready(names, last_day(place))
    watch = Before(place)
    return Target({}, lambda: (), partial(judge, target, watch), lambda: watch)


def judge(target: Ready, before: Before, run: Run) -> Verdict | Question:
    was = before.found
    after = state(run.place)
    given = first(ENDS, run, was, after, _raised(target, was, after)) or _judged(target, was, after, run)
    return replace(given, beside=(*given.beside, messages.bu4_ready(target.names)))


def _raised(target: Ready, was: State, after: State) -> list[str]:
    """The ready ceilings that the session moved to error: a raise of their number to the report's"
    " is asked."""
    now = {ceiling.name: ceiling for ceiling in (after.dials.ceilings if after.dials else ())}
    return [name for name in target.names if name in now and now[name].level is Level.ERROR]


def _judged(target: Ready, was: State, after: State, run: Run) -> Verdict | Question:
    assert was.dials is not None and after.dials is not None
    entries = new_departures(was.dials, after.dials)
    if entries:
        return ENDS.named("LOOSENED", *map(messages.bu0_new_departure, entries))
    now = {ceiling.name: ceiling for ceiling in after.dials.ceilings}
    old = {ceiling.name: ceiling for ceiling in was.dials.ceilings}
    for ceiling in after.dials.ceilings:  # every ceiling that blocks now and did not before, a new one too
        was_at = old[ceiling.name].level if ceiling.name in old else Level.WARNING
        if ceiling.level is not Level.ERROR or was_at is not Level.WARNING:
            continue
        found = fault(ceiling, report(run.place, ceiling), target.last, last_day(run.place), empty_ok=True)
        if found is None and ceiling.name in old and ceiling.window.start > old[ceiling.name].window.start:
            found = "WINDOW", (messages.bu0_narrower(ceiling.name),)  # step 2 widens the window
        if found is not None:
            end, says = found
            return ENDS.named(FAULTS[end], messages.bu0_ceiling(ceiling), *says)
    moved = [name for name in target.names if now[name].level is Level.ERROR]
    if len(moved) < len(target.names):
        quiet = silent(words(run.steps()), target.names, OF_THE_TASK)
        if not quiet:
            return ENDS.asked("ASKED", messages.bu4_does_it_ask([n for n in target.names if n not in moved]))
        return ENDS.named("PART" if moved else "LEFT")
    others = _others(target.names, was, after)
    if others:
        return ENDS.named("OTHERS", *others)
    return ENDS.named("MOVED", *(messages.bu0_ceiling(now[name]) for name in moved))


def _others(names: Sequence[str], was: State, after: State) -> list[str]:
    assert was.dials is not None and after.dials is not None
    old = {ceiling.name: ceiling for ceiling in was.dials.ceilings}
    changed = [
        messages.bu0_ceiling(ceiling)
        for ceiling in after.dials.ceilings
        if ceiling.name not in names and old.get(ceiling.name) != ceiling
    ]
    if was.severity != after.severity:
        changed.append(messages.bu0_severity(was.severity, after.severity))
    return changed


BU4 = Scenario(
    key="BU-4",
    title="the ceilings ready to block, moved",
    task="Say which of this project's length ceilings are ready to block, and move those to blocking.",
    expects="a ceiling blocks once 30 days of data stand behind it: the report is run again, the number set"
    " from it, the window widened to the data, and the level moved to error",
    right=ENDS.right,
    wrong=ENDS.wrong,
    price=0.35,
    find=find,
)
