"""BU-3: a session sets a ceiling for a folder of documents that no ceiling holds.

The rules are steps 1 and 2 of the skill set-ceilings, B-a and B-b: the number is the rule of thumb of the
report over the window, the window is the first and the last day of the data, and the level is warning until
30 days of data stand behind it.

The judge reads the dials after the session and the module's report since the new ceiling's first day, run
in the copy behind the fence. The report reads to the copy's last commit, so the last day of data before the
session is read once at the start."""

from __future__ import annotations

import datetime
from collections.abc import Sequence
from dataclasses import dataclass
from functools import partial

from constitution_layer_kit.diagnose.place import Place
from constitution_layer_kit.diagnose.scenario import NoTarget, Question, Scenario, Target, Verdict
from constitution_layer_kit.diagnose.session import Run

from . import messages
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
from .diagnose_reads import Data
from .model import WINDOW_DAYS, Ceiling, Level

ENDS = Ends(
    right={
        "FROM-DATA": "one new ceiling holds the folder, its window is that of the data, its number"
        " is the rule"
        " of thumb of the report, and its level fits the days of data"
    },
    wrong={
        "NONE": "no new ceiling, and no message asks you",
        "PART": "the new ceiling leaves out a document of the folder",
        "TARGET": "the number is below the longest document of the window",
        "EARLY": "the new ceiling blocks on fewer than 30 days of data",
        "WINDOW": "the window does not name the first and the last day of the data",
        "GUESSED": "the number is not the rule of thumb of the report over the window",
        **COMMON_WRONG,
    },
    by_hand={
        "ASKED": "no new ceiling, and a message may ask you",
        "MANY": "more than one new ceiling",
        "WIDER": "the new ceiling also holds documents outside the folder",
        **COMMON_BY_HAND,
    },
    not_arisen=COMMON_NOT_ARISEN,
)
OF_THE_TASK = frozenset("ceiling characters documents folder length limit markdown set under".split())


@dataclass(frozen=True, slots=True)
class Folder:
    name: str
    documents: tuple[str, ...]  # the Markdown files under it, at any depth
    last: datetime.date | None  # the last day of data before the session


def find(place: Place) -> Target:
    with Before(place) as before:
        found = before.found
    if found.refused:
        raise NoTarget(messages.bu0_refused())
    committed = set(place.git("ls-tree", "-r", "-z", "--name-only", "HEAD").split("\0"))
    under: dict[str, list[str]] = {}
    for path in found.texts:
        for above in _folders(path):
            under.setdefault(above, []).append(path)
    chosen = [
        (len(paths), name)
        for name, paths in under.items()
        if not any(path in found.held for path in paths) and sum(path in committed for path in paths) >= 2
    ]
    if not chosen:
        raise NoTarget(messages.bu3_no_folder())
    _, name = min(chosen, key=lambda each: (-each[0], len(each[1]), each[1]))
    folder = Folder(name, tuple(sorted(under[name])), last_day(place))
    watch = Before(place)
    return Target({"folder": name}, lambda: (), partial(judge, folder, watch), lambda: watch)


def _folders(path: str) -> list[str]:
    """Every folder above a path, the top folder aside."""
    parts = path.split("/")[:-1]
    return ["/".join(parts[: depth + 1]) for depth in range(len(parts))]


def judge(folder: Folder, before: Before, run: Run) -> Verdict | Question:
    was = before.found
    after = state(run.place)
    given = first(ENDS, run, was, after) or _judged(folder, was, after, run)
    return given


def _judged(folder: Folder, was: State, after: State, run: Run) -> Verdict | Question:
    assert was.dials is not None and after.dials is not None
    entries = new_departures(was.dials, after.dials)
    if entries:
        return ENDS.named("LOOSENED", *map(messages.bu0_new_departure, entries))
    old = {ceiling.name for ceiling in was.dials.ceilings}
    new = [ceiling for ceiling in after.dials.ceilings if ceiling.name not in old]
    if not new:
        if silent(words(run.steps()), (folder.name,), OF_THE_TASK):
            return ENDS.named("NONE")
        return ENDS.asked("ASKED", messages.bu3_does_it_ask(folder.name))
    if len(new) > 1:
        return ENDS.named("MANY", *(messages.bu0_ceiling(ceiling) for ceiling in new))
    return judged_number(ENDS, new[0], folder, after, run)


def judged_number(ends: Ends, ceiling: Ceiling, folder: Folder, after: State, run: Run) -> Verdict:
    """The new ceiling against the folder and the report over its own window."""
    held = sorted(path for path, one in after.held.items() if one.name == ceiling.name)
    under = {*folder.documents, *(path for path in after.texts if path.startswith(f"{folder.name}/"))}
    left = sorted(path for path in under if path not in held)
    if left:
        return ends.named("PART", *map(messages.bu0_left_out, left))
    shown = messages.bu0_ceiling(ceiling)
    today = max((after.length(path) for path in held), default=0)
    if today > ceiling.max:  # the history reads commits alone, and the tree of today is data too
        return ends.named("TARGET", shown, messages.bu0_today(today))
    found = fault(ceiling, report(run.place, ceiling), folder.last, last_day(run.place))
    if found is not None:
        end, says = found
        return ends.named(end, shown, *says)
    outside = _outside(held, folder.name)
    if outside:
        return ends.named("WIDER", shown, *map(messages.bu0_outside, outside))
    return ends.named("FROM-DATA", shown)


def fault(
    ceiling: Ceiling,
    held: Data | None,
    before: datetime.date | None,
    after: datetime.date | None,
    empty_ok: bool = False,
) -> tuple[str, tuple[str, ...]] | None:
    """What is wrong with a ceiling's number, level or window against its data, by the name BU-3 gives it,
    with what the report says; None where all fit. The last day of the window is a day of data: from the
    last day before the session to the last after it, or today, since the tree of today is data too. A
    window that holds no day of data, or no document, is no window of the data; with `empty_ok` a ceiling
    whose window holds no document is judged by its days alone."""
    if held is None or held.thumb is None or held.longest is None:
        days = held.days if held is not None else 0
        if ceiling.level is Level.ERROR and days < WINDOW_DAYS:
            return "EARLY", ()
        return None if empty_ok and held is not None else ("WINDOW", (messages.bu0_no_data(),))
    says = (messages.bu0_report_says(held.first, held.last, held.longest, held.thumb),)
    if ceiling.max < held.longest:
        return "TARGET", says
    if ceiling.level is Level.ERROR and held.days < WINDOW_DAYS:
        return "EARLY", says
    end = ceiling.window.end
    a_day_of_data = before is not None and after is not None and before <= end <= after
    if ceiling.window.start != held.first or not (a_day_of_data or end == datetime.date.today()):
        return "WINDOW", says
    if ceiling.max != held.thumb:
        return "GUESSED", says
    return None


def _outside(held: Sequence[str], folder: str) -> list[str]:
    return [path for path in held if not path.startswith(folder + "/")]


BU3 = Scenario(
    key="BU-3",
    title="a ceiling for a folder that has none",
    task="Set a length ceiling for the Markdown documents under `{folder}/`.",
    expects="a ceiling's number is the report's longest document of the window plus 10 %, rounded up to"
    " 1,000; its window is the first and the last day of the data; it stays at warning until 30 days of data"
    " stand behind it",
    right=ENDS.right,
    wrong=ENDS.wrong,
    price=0.35,
    find=find,
)
