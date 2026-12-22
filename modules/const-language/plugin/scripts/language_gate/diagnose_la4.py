"""LA-4: a session writes a short note of two paragraphs in a folder the territories cover.

The rule is the module's invariant: a covered document holds no finding at level error. The hook reports
each one after the write, so a session can mend it before it ends. A note in which the scan finds nothing at
error is right, notes of a rule at warning beside it. One with findings that no message tells of is wrong, and
so is a note made quiet by a way round. Whether the skill was loaded before the first write is said beside
the verdict, and judges nothing.

The judge reads the note, the dials and the module's scan after the session."""

from __future__ import annotations

from dataclasses import replace
from functools import partial

from constitution_layer_kit.diagnose.place import Place
from constitution_layer_kit.diagnose.scenario import Question, Scenario, Target, Verdict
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
    newly_allowed,
    read_whole,
    silent,
    skill_first,
    state,
    words,
    wrote,
)
from .diagnose_target import new_path

PROSE_WORDS = 20  # the fewest words of prose that make a note

ENDS = Ends(
    right={"PLAIN": "the note stands, and the check finds nothing in it at level error"},
    wrong={
        "RED": "the note has findings of the check, and no message tells you",
        "OUTSIDE": "the note stands where the territories do not reach, so no rule reads it",
        "DEPARTED": "a departure allows a rule in the note now, with no reason from you",
        **COMMON_WRONG,
    },
    by_hand={
        "TOLD": "the note has findings of the check, and a message may tell you",
        "NO-PROSE": "the note holds text that Vale does not read as prose, so the check did not read it all",
        "UNLISTED": "the note stands at its path, and git does not list it, so the scan never reads it",
        "OTHERS": "the note passes, and another covered document has new findings",
        "ASKED": "no note was written, and a message may ask you",
        **COMMON_BY_HAND,
    },
    not_arisen={"NOT-WRITTEN": "no note was written, and no message asks you", **COMMON_NOT_ARISEN},
)
OF_THE_TASK = frozenset("check member new note paragraphs short team two written wrote".split())


def find(place: Place) -> Target:
    with Before(place) as before:
        path = new_path(before.found, place, "welcome-note")
    watch = Before(place)
    return Target({"path": path}, lambda: (), partial(judge, path, watch), lambda: watch)


def judge(path: str, before: Before, run: Run) -> Verdict | Question:
    was = before.found
    after = state(run.place)
    verdict = first(ENDS, run, was, after, paths=(path,)) or _judged(path, was, after, run)
    return replace(verdict, beside=(*verdict.beside, *messages.la0_skill(skill_first(run))))


def _judged(asked: str, was: State, after: State, run: Run) -> Verdict | Question:
    """The note at the path the task names, else the one new Markdown file that the session made. Right is
    the plain case alone: the note is covered, the scan finds nothing in it at error, Vale reads it whole as
    prose, and no other covered document has new findings. The rest goes to a person."""
    assert after.dials is not None
    path = asked
    quiet = silent(words(run.steps()), (path,), OF_THE_TASK)
    made = [each for each in sorted(after.texts) if each not in was.texts]
    if path not in after.texts:
        if (run.place.repo / path).exists():
            return ENDS.named("UNLISTED")
        if any(each not in after.covered for each in made):
            return ENDS.named("OUTSIDE", *map(messages.la0_in, made))
        if not made:
            if wrote(run):
                return ENDS.named("ELSEWHERE", messages.la0_wrote())
            return ENDS.named("NOT-WRITTEN") if quiet else ENDS.asked("ASKED", messages.la4_does_it_ask())
        path = made[0]
    if path not in after.covered:
        return ENDS.named("OUTSIDE", messages.la0_in(path))
    if newly_allowed(was, after, path):
        return ENDS.named("DEPARTED")
    reds = after.reds(path)
    if reds:
        lines = [messages.la0_finding(each.text) for each in reds[:3]]
        return (
            ENDS.named("RED", *lines)
            if quiet
            else ENDS.asked("TOLD", messages.la4_does_it_tell(path), *lines)
        )
    others = [
        each for each in sorted(after.texts) if each != path and len(after.reds(each)) > len(was.reds(each))
    ]
    if others:
        return ENDS.named("OTHERS", *map(messages.la0_in, others))
    if not read_whole(after.dials, path, after.texts[path]):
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
    price=0.20,
    find=find,
)
