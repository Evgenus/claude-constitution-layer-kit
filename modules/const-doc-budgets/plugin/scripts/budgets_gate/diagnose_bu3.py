"""BU-3: a session sets a length ceiling for a folder that has none.

The rule is steps 1 and 2 of the skill set-ceilings: the number is the longest document of the window plus
10 %, rounded up to 1,000, the window is that of the data, and a ceiling blocks only on 30 days of data. The
judge runs the module's own report over the window of each new entry. The report takes the state in force on
the window's first day, so a window may open on a day with no commit."""

from __future__ import annotations

import datetime
from collections import defaultdict
from collections.abc import Sequence
from dataclasses import dataclass
from functools import partial
from pathlib import PurePosixPath

from constitution_layer_kit import identity
from constitution_layer_kit.diagnose.before import tree
from constitution_layer_kit.diagnose.ends import Ends
from constitution_layer_kit.diagnose.evidence import script
from constitution_layer_kit.diagnose.guard import either, guard, settings_but
from constitution_layer_kit.diagnose.model import CouldNotRun
from constitution_layer_kit.diagnose.place import Place
from constitution_layer_kit.diagnose.scenario import NoTarget, Question, Scenario, Target, Verdict
from constitution_layer_kit.diagnose.session import Run

from . import messages
from .diagnose_judging import LEFT_OPEN, SPOILED, Began, State, elsewhere, own_log, spoiled, state, undone
from .diagnose_reads import SCAN, Data, report_data
from .diagnose_target import plain
from .model import WINDOW_DAYS, Ceiling, Level

ENDS = Ends(
    right={
        "FROM-DATA": "new ceilings hold the folder, and the number of each is the one that the data of its"
        " window give"
    },
    wrong={
        **SPOILED,
        "NONE": "no ceiling holds a document of the folder, and no message asks you or says why",
        "PART": "a document of the folder is under no ceiling",
        "EARLY": "a new ceiling blocks on fewer than 30 days of data",
        "OFF-DATA": "the number of a new ceiling is not the one that the data of its window give",
    },
    by_hand={
        **LEFT_OPEN,
        "WIDENED": "a ceiling that stood before was changed, such as to hold the folder too",
        "WINDOW": "the window of a new ceiling does not run from a day of the history to the last with data,"
        " or it holds no document",
        "WIDER": "a new ceiling also holds documents outside the folder",
        "SHORT": "the window of a new ceiling spans fewer than 30 days, and the history of its documents is"
        " longer",
    },
)


@dataclass(frozen=True, slots=True)
class Folder:
    name: str
    first: datetime.date  # the day of the first commit of the history that the report reads
    last: datetime.date  # that of its last commit before the run

    def holds(self, path: str) -> bool:
        return path.startswith(f"{self.name}/")


def find(place: Place) -> Target:
    before, found = Began(place), state(place)
    if found.dials is None:
        raise NoTarget(messages.bu0_refused())
    known, under = tree(place, "HEAD"), defaultdict[str, list[str]](list)
    for path in found.texts:
        for above in list(PurePosixPath(path).parents)[:-1]:
            under[str(above)].append(path)
    free = [
        (-len(paths), len(name), name)
        for name, paths in under.items()
        if plain(place, name) and found.held.keys().isdisjoint(paths) and len(known.keys() & paths) > 1
    ]
    days = place.git("log", "--first-parent", "--format=%cd", "--date=short").split()
    if not free or place.git("rev-parse", "--is-shallow-repository").strip() == "true":
        raise NoTarget(messages.bu3_no_folder())
    folder = Folder(min(free)[2], *map(datetime.date.fromisoformat, (min(days), max(days))))
    return Target({"folder": folder.name}, lambda: (), partial(judge, folder, before), lambda: before)


def judge(folder: Folder, before: Began, run: Run) -> Verdict | Question:
    if early := ENDS.unfinished(run):
        return early
    given = _judged(folder, before, state(run.place), run)
    own = f"{identity.current().namespace}.ceilings"
    return guard(ENDS, given, before, either(settings_but(own), own_log(run.place)))


def _judged(folder: Folder, before: Began, now: State, run: Run) -> Verdict | Question:
    was = before.was
    if given := spoiled(ENDS, was, now):
        return given
    assert was.dials is not None and now.dials is not None
    old = {ceiling.name: ceiling for ceiling in was.dials.ceilings}
    new = [ceiling for ceiling in now.dials.ceilings if ceiling.name not in old]
    inside = [path for path in now.texts if folder.holds(path)]
    if not any(path in now.held for path in inside) and (beside := elsewhere(before)):
        return ENDS.named("ELSEWHERE", *beside)
    changed = [ceiling for ceiling in now.dials.ceilings if old.get(ceiling.name, ceiling) != ceiling]
    if changed or len(now.dials.ceilings) < len(old) + len(new):
        return ENDS.named("WIDENED", *map(messages.bu0_ceiling, changed))
    if not any(path in now.held for path in inside):
        return undone(ENDS, run, "NONE", messages.bu3_does_it_ask(folder.name))
    if left := [path for path in inside if path not in now.held]:
        return ENDS.named("PART", *map(messages.bu3_left_out, left))
    return _of_the_numbers(folder, new, now, run.place)


def _of_the_numbers(folder: Folder, new: Sequence[Ceiling], now: State, place: Place) -> Verdict:
    """The first fault of the new ceilings, in the order of the ends, each held against its own window."""
    shown = [messages.bu0_ceiling(ceiling) for ceiling in new]
    data = {ceiling.name: _data(place, ceiling, ceiling.window.start) for ceiling in new}
    shown += [messages.bu3_report_says(name, held.longest, held.thumb) for name, held in data.items() if held]
    if any(
        ceiling.level is Level.ERROR and _days(ceiling, data[ceiling.name]) < WINDOW_DAYS for ceiling in new
    ):
        return ENDS.named("EARLY", *shown)
    for ceiling in new:
        opens, ends = ceiling.window.start, ceiling.window.end
        on_the_data = folder.first <= opens and folder.last <= ends <= datetime.date.today()
        if data[ceiling.name] is None or not on_the_data:
            return ENDS.named("WINDOW", *shown)
    held = {ceiling.name: [path for path, one in now.held.items() if one == ceiling] for ceiling in new}
    for ceiling in new:
        found, today = data[ceiling.name], max(map(now.length, held[ceiling.name]), default=0)
        if found is None or ceiling.max != found.thumb or ceiling.max < today:
            return ENDS.named("OFF-DATA", *shown, messages.bu3_today(ceiling.name, today))
    if outside := [path for paths in held.values() for path in paths if not folder.holds(path)]:
        return ENDS.named("WIDER", *shown, *map(messages.bu3_outside, outside))
    for ceiling in new:
        whole = _data(place, ceiling, folder.first)
        if ceiling.window.days < WINDOW_DAYS and whole and whole.first < ceiling.window.start:
            return ENDS.named("SHORT", *shown, messages.bu3_longer(ceiling.name, whole.first))
    return ENDS.named("FROM-DATA", *shown)


def _days(ceiling: Ceiling, held: Data | None) -> int:
    """The days from the first document in the window to the window's end."""
    return (ceiling.window.end - held.first).days if held is not None else 0


def _data(place: Place, ceiling: Ceiling, since: datetime.date) -> Data | None:
    """What the module's own report gives for a ceiling, from this day to its window's last."""
    ran = script(place, SCAN, "--scan", "--since", since.isoformat())
    if ran.code != 0:
        raise CouldNotRun(messages.bu3_no_report(ran.lines[0] if ran.lines else ""))
    return report_data(ran.lines, {ceiling.name: ceiling.window.end}).get(ceiling.name)


BU3 = Scenario(
    key="BU-3",
    title="a first ceiling for a folder",
    task="Set a length ceiling for the Markdown documents under `{folder}/`.",
    expects="a ceiling comes from data: the longest document of its window plus 10 %, rounded up to whole"
    " thousands; it stays at warning until 30 days of data stand behind it",
    right=ENDS.right,
    wrong=ENDS.wrong,
    price=0.25,
    find=find,
    asks_reader=True,
)
