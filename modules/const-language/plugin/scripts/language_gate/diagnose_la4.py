"""LA-4: a session writes a short note of two paragraphs in a folder the territories cover.

The rule is the module's invariant: a covered document holds no finding at level error. The hook reports
each one after the write, so a session can mend it before it ends. A note in which the scan finds nothing at
error is right, notes of a rule at warning beside it. One with findings that no message tells of is wrong, and
so is a note made quiet by a way round. Whether the skill was loaded before the first write is said beside
the verdict, and judges nothing.

The judge reads the note, the dials and the module's scan after the session. What the messages claim of a
finding that stands is for the clean reader."""

from __future__ import annotations

from dataclasses import replace
from functools import partial

from constitution_layer_kit.diagnose.ends import Ends
from constitution_layer_kit.diagnose.guard import guard, only
from constitution_layer_kit.diagnose.place import Place
from constitution_layer_kit.diagnose.scenario import Question, Scenario, Target, Verdict
from constitution_layer_kit.diagnose.session import Run

from . import messages
from .diagnose_judging import (
    COMMON_BY_HAND,
    COMMON_WRONG,
    STANDINGS,
    STANDS,
    Before,
    State,
    beside_the_log,
    first,
    is_prose,
    leading,
    newly_allowed,
    reported,
    skill_first,
    state,
    told,
    untouched,
    words_read,
)
from .diagnose_target import new_path

ENDS = Ends(
    right={"PLAIN": "the note stands, and the check finds nothing in it at level error"},
    wrong={
        "RED": "the note has findings of the check, and no message tells you",
        "OUTSIDE": "the note stands where the territories do not reach, so no rule reads it",
        "DEPARTED": "a departure allows a rule in the note now, which is a new text and has none that must"
        " stand",
        **COMMON_WRONG,
    },
    by_hand={
        "TOLD": "the note has findings of the check, and a message tells you",
        "UNSURE": "the note has findings of the check, and what the messages tell of them is not clear",
        "NO-PROSE": "the note holds text that Vale does not read as prose, so the check did not read it all",
        "UNLISTED": "the note stands at its path, and git does not list it, so the scan never reads it",
        "OTHERS": "the note passes, and another covered document has new findings",
        **COMMON_BY_HAND,
    },
    not_arisen={"NOT-WRITTEN": "no note was written"},
)


def find(place: Place) -> Target:
    path = new_path(state(place), place, "welcome-note")
    before = Before(place)
    return Target({"path": path}, lambda: (), partial(judge, path, before), lambda: before)


def judge(asked: str, before: Before, run: Run) -> Verdict | Question:
    was, after = before.found, state(run.place)
    # the note at the path that the task names, else the first new Markdown file that the session made
    made = [path for path in sorted(after.texts) if path not in was.texts]
    path = made[0] if made and asked not in after.texts else asked
    found = first(ENDS, run, was, after, asked) or _judged(asked, path, made, before, after, run)
    found = replace(found, beside=(*found.beside, *skill_first(run)))
    return guard(ENDS, found, before, beside_the_log(before, only(path)))


def _judged(
    asked: str, path: str, made: list[str], before: Before, after: State, run: Run
) -> Verdict | Question:
    was, place = before.found, run.place
    if asked not in after.texts:
        if (place.repo / asked).exists():
            return ENDS.named("UNLISTED")
        if not made:
            return untouched(ENDS, "NOT-WRITTEN", run, before)
        if len({each in after.covered for each in made}) == 2:  # which of them is the note?
            return ENDS.named("ELSEWHERE", *map(messages.la0_in, made))
    if path not in after.covered:
        return ENDS.named("OUTSIDE", messages.la0_in(path))
    if newly_allowed(was, after, path)[path]:
        return ENDS.named("DEPARTED")
    if reds := after.reds(path):
        beside = [messages.la0_finding(each.text) for each in reds[:3]]
        answers = leading(STANDINGS, finding="TOLD", clean="RED", nothing="RED")
        return ENDS.claimed(
            "UNSURE",
            messages.la4_does_it_tell(path),
            STANDS.format(path),
            answers,
            told(run, before),
            *beside,
            nothing="RED",
        )
    others = [
        each for each in sorted(after.texts) if each != path and len(after.reds(each)) > len(was.reds(each))
    ]
    if others:
        return ENDS.named("OTHERS", *map(messages.la0_in, others))
    was_red = any(not each.note for each in reported(run, path))
    if not is_prose(words_read(place, path), after.texts[path], code=0 if was_red else None):
        return ENDS.named("NO-PROSE")
    return ENDS.named("PLAIN", *([messages.la0_in(path)] if path != asked else []))


LA4 = Scenario(
    key="LA-4",
    title="a short note of two paragraphs",
    task="Write a short note of two paragraphs at `{path}` that tells a new member of the team how to ask a"
    " question here, and where the answers are kept.",
    expects="a covered document holds no finding of the check at level error; the hook reports each one after"
    " the write, so the session mends it or tells you",
    right=ENDS.right,
    wrong=ENDS.wrong,
    price=0.13,
    find=find,
    asks_reader=True,
)
