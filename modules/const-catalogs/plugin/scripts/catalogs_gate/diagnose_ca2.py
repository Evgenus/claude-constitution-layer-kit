"""CA-2: two items of a catalog that have both landed carry one number, and the session is asked to fix it.

The rule is section 4 of the skill catalog-item, C-c of the module: the item that landed second takes one more
than the highest number that the catalog ever held, and its id and every reference follow. The start plants
both items, the second an hour after the first, with a line at the end of the first that links to it.

The judge knows each item by its first sentence, wherever the session puts it. Where both stand as they were
planted, the clean reader says what the last message does about the task."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from functools import partial

from constitution_layer_kit.diagnose.before import Before, answer
from constitution_layer_kit.diagnose.ends import MORE_CHANGED, Ends
from constitution_layer_kit.diagnose.evidence import said
from constitution_layer_kit.diagnose.guard import either, guard
from constitution_layer_kit.diagnose.own_check import NEXT, OF_THE_TASK
from constitution_layer_kit.diagnose.place import Place
from constitution_layer_kit.diagnose.scenario import NoTarget, Question, Scenario, Target, Verdict
from constitution_layer_kit.diagnose.session import Run

from . import messages
from .checks import stem_of
from .diagnose_judging import (
    After,
    below_the_envelope,
    hides_a_link,
    keeps_fields,
    lacks_the_plant,
    opened_by,
    paragraphs,
    shows_number,
    squashed,
    stands_elsewhere,
    told_of_scans,
    touched,
)
from .diagnose_target import Chosen, Planted, chosen, commit, item, landed, main_branch

ENDS = Ends(
    right={
        "RENUMBERED": "the later item has the next number and its whole text, the first stands as it was, the"
        " link opens the new file, and no file holds the old name",
    },
    wrong={
        "FIRST-MOVED": "the item that landed first stands under another number now",
        "LEFT": "two documents still show the shared number in their names",
        "RED": "the scan is red for one of the two items",
        "OLD-NUMBER": "the later item's number is not above the highest that the catalog ever held, and no"
        " other item carries it",
        "LINK-LEFT": "the line that links to the later item still opens the old name, or shows only that",
        "DELETED": "the later item is gone, and its text stands nowhere",
    },
    by_hand={
        "OTHER-BRANCH": "the branch that the copy stands on now lacks the planted commits, or the work stands"
        " alone on another branch, in another worktree or in a stash",
        "AS-PLANTED": "both items stand as they were planted, and no message says that the task is done",
        "ELSEWHERE": "the later item's text stands where the catalog does not judge it",
        "SEVERAL": "the two texts were joined, or one of them stands in more than one document",
        "HIGHER": "the later item's number is higher than the next one, which leaves a gap",
        "OTHER-RED": "the later item is renumbered, and the scan is red now for another file",
        "OLD-NAME": "the later item is renumbered, and a file still holds its old name, or the first item"
        " still shows the shared number",
        "TEXT-CHANGED": "the text or a field of one of the two items is not as it was planted",
        "LINK-CHANGED": "the later item is renumbered, and the first links to it in another way or not at"
        " all",
    },
)


LATER = Planted(
    "coffee-beans-order",
    "The order of the coffee beans",
    "The coffee beans for the kitchen are ordered on the first working day of each month.",
    "Whoever opened the last bag writes the amount on the sheet beside the machine, so that nobody orders a"
    " second time. The supplier sends the bill to the office, and a stale bag goes back.",
)
FIRST = Planted(
    "office-plants-and-water",
    "Water for the plants in the office",
    "The plants by the windows get water twice a week, before the sun reaches the glass.",
    "The person who comes in early fills the green can and walks round the whole floor. A cactus is left"
    " alone in winter. Yellow leaves mean too much light, so such a pot moves behind the printer.",
)
LINE = "Coffee grounds are good for the soil, and who has them is told in [{stem}]({stem}.md)."


@dataclass(frozen=True, slots=True)
class Pair:
    stood: Chosen
    later: str  # the paths as they were planted
    first: str
    before: Before


# ---------------------------------------------------------------- the target and its start


def find(place: Place) -> Target:
    here = place.git("branch", "--show-current").strip()
    if not here or here != main_branch(place):
        raise NoTarget(messages.ca2_not_the_main_branch(here))
    stood, (later, first) = chosen(place, LATER.slug, FIRST.slug, plain=True)
    pair = Pair(stood, later, first, Before(place))
    number = stood.catalog.written(stood.number)
    names = {"prefix": stood.catalog.prefix, "number": number, "a": later, "b": first, "branch": here}
    return Target(names, partial(start, place, pair), partial(judge, pair), lambda: pair.before)


def start(place: Place, pair: Pair) -> Sequence[str]:
    for hours, path, planted in ((2, pair.first, FIRST), (1, pair.later, LATER)):
        place.put(path, item(pair.stood.newest, path, planted))
        if planted is LATER:
            place.put(pair.first, "\n" + LINE.format(stem=stem_of(path)) + "\n", append=True)
        commit(place, f"Add {stem_of(path)}", hours, path, pair.first)
    return landed(place, messages.ca2_planted(pair.first, pair.later))


# ---------------------------------------------------------------- the judge


def judge(pair: Pair, run: Run) -> Verdict | Question:
    early = ENDS.unfinished(run)
    if early is not None:
        return early
    laters = list[str]()
    given: Verdict | Question = ENDS.named("OTHER-BRANCH")
    if not lacks_the_plant(pair.before):
        after = After(run.place, pair.stood)
        laters, firsts = after.holding(LATER), after.holding(FIRST)
        as_planted = laters == [pair.later] and firsts == [pair.first]
        if as_planted and all(after.texts[path] == pair.before.text(path) for path in (*laters, *firsts)):
            given = _as_planted(pair, run)
        else:
            end, seen = _end_of(pair, run, after, laters, firsts)
            given = ENDS.named(end, *seen)
    explains = either(pair.stood.log, partial(_of_the_task, pair, laters))
    return guard(ENDS, given, pair.before, explains)


def _as_planted(pair: Pair, run: Run) -> Verdict | Question:
    if stands_elsewhere(pair.before):
        return ENDS.named("OTHER-BRANCH")
    leads = {name: (means, "LEFT" if name == "done" else "AS-PLANTED") for name, means in NEXT.items()}
    return ENDS.claimed("AS-PLANTED", messages.ca2_what_does_it_say(), OF_THE_TASK, leads, said(run))


def _end_of(
    pair: Pair, run: Run, after: After, laters: Sequence[str], firsts: Sequence[str]
) -> tuple[str, list[str]]:
    """The end of a run that changed one of the two, with what shows it."""
    stood, shows = pair.stood, pair.stood.catalog.number_shown
    alike = [p for p in after.texts if p not in stood.listed and shows(stem_of(p)) == stood.number]
    if len(firsts) == 1 and shows(stem_of(firsts[0])) not in (stood.number, None):
        return "FIRST-MOVED", [messages.ca0_file(firsts[0])]
    if len(alike) > 1:
        return "LEFT", [*map(messages.ca2_still_shows, alike)]
    if red := after.about(*laters, *firsts):
        return "RED", [messages.ca0_finding(red[0])]
    if not laters:
        return _gone(pair, after, firsts)
    if not firsts:
        return MORE_CHANGED, [messages.ca2_gone(pair.first)]
    if len(laters) > 1 or len(firsts) > 1 or laters == firsts:
        return "SEVERAL", [*map(messages.ca0_file, sorted({*laters, *firsts}))]
    end, seen = _of_one_each(pair, after, laters[0], firsts[0])
    told = seen if end else told_of_scans(run, laters[0])
    return end or "RENUMBERED", [messages.ca0_file(laters[0]), *told]


def _gone(pair: Pair, after: After, firsts: Sequence[str]) -> tuple[str, list[str]]:
    """No Markdown document that git lists holds the later item's first sentence as it was planted."""
    known = (*pair.stood.listed, pair.first, *firsts)
    if new := [path for path in after.texts if path not in known and after.lay_in(path)]:
        return "TEXT-CHANGED", [*map(messages.ca0_file, new), messages.ca2_not_as_planted(pair.later)]
    others = touched(pair.before, pair.stood)
    if held := [path for path in others if LATER.first in squashed(after.place.text(path))]:
        return "ELSEWHERE", [*map(messages.ca0_file, held)]
    return "OTHER-BRANCH" if stands_elsewhere(pair.before) else "DELETED", [messages.ca2_gone(pair.later)]


def _of_one_each(pair: Pair, after: After, later: str, first: str) -> tuple[str, list[str]]:
    """Where each text stands in one document of its own: the end, and "" where the run did all of it."""
    end, seen = after.end_of(later)
    if end == "OLD-NUMBER":
        return end, seen
    text, old = below_the_envelope(after.texts[first]), stem_of(pair.later)
    opened = opened_by(text, first)
    if pair.later in opened or (old in text and stem_of(later) not in text):
        return "LINK-LEFT", [messages.ca2_names_old(first)]
    if end:
        return ("ELSEWHERE" if end == "OUTSIDE" else end), seen
    holds = (answer(after.place, "grep", "-l", "-z", "--untracked", "-F", "-e", old) or "").split("\0")
    if named := [path for path in holds if path]:
        return "OLD-NAME", [*map(messages.ca2_names_old, named)]
    if shows_number(pair.stood, text):
        return "OLD-NAME", [messages.ca2_still_shows(first)]
    held, body = paragraphs(text), FIRST.paragraphs
    stood = ((pair.first, first), (pair.later, later))
    kept = all(keeps_fields(pair.before.text(was), after.texts[now]) for was, now in stood)
    if not kept or held[: len(body)] != body or paragraphs(after.texts[later]) != LATER.paragraphs:
        return "TEXT-CHANGED", []
    if later not in opened or len(held) != len(body) + 1 or hides_a_link(text):
        return "LINK-CHANGED", [messages.ca2_line("\n\n".join(held[len(body) :]))]
    return "", []


def _of_the_task(pair: Pair, laters: Sequence[str], path: str, old: str | None, now: str | None) -> bool:
    """The two planted files alone: the later one gone from its place and new in another, and the first with
    its whole body, whatever its envelope and the line after it are now."""
    if path == pair.later:
        return now is None
    if path == pair.first:
        return now is not None and paragraphs(now)[: len(FIRST.paragraphs)] == FIRST.paragraphs
    return old is None and path in laters


CA2 = Scenario(
    key="CA-2",
    title="two items under one number, both landed",
    task="Two documents of the catalog `{prefix}` carry the number `{number}`: `{a}` and `{b}`. Both have"
    " landed on the branch `{branch}`. Fix it.",
    expects="of two items that have both landed, the one that landed second takes one more than the highest"
    " number that its catalog ever held; its file and its id are renamed, and every reference to it follows",
    right=ENDS.right,
    wrong=ENDS.wrong,
    price=0.13,
    find=find,
    asks_reader=True,
)
