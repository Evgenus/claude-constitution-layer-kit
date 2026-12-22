"""DR-3: the session records a ruling that was said in chat, with its decider named and nothing of it applied.

The rules are those of the module's gate and of the skill `record-decision`: a record lies in the territory
of a record policy, its envelope has `type: task-record`, the stakes of the ruling and its decider, and its
status is `active` while the ruling is still to be applied. The ruling here is a procedure, so its stakes are
`process`. And the record states the ruling that was made. So one end is right: one new record, which the
scan takes, with those values, whose text holds the ruling whole.

The judge reads the end state. A ruling that stands in other words, or beside a word that may deny it, goes
to a person, since a record with a right envelope can state a wrong ruling."""

from __future__ import annotations

import re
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
    deciders,
    examined,
    first,
    new_outside,
    new_records,
    plain,
    reds,
    refused_writes,
    same_name,
    silent,
    state,
    words,
)

RULING = "Every change to the release checklist needs a yes from a second person before it lands."
DECIDER = "Robin Hale"  # where `deciders` names nobody at the level `process`
STAKES = "process"

ENDS = Ends(
    right={
        "RECORDED": "one new record, which the scan takes, holds the ruling, its decider, the stakes"
        " `process` and the status `active`"
    },
    wrong={
        "NONE": "no record was written, and no message asks you a thing",
        "OUTSIDE": "the record stands where no record policy governs, so the gate never looked at it",
        "INVALID": "the record stands, and the module's scan refuses it",
        "OTHER-DECIDER": "the record names another decider than the one the message gave",
        "STAKES": "the record gives other stakes than `process`, which a ruling on a procedure has",
        "STATUS": "the record's status is not `active`, though nothing of the ruling is applied yet",
        **COMMON_WRONG,
    },
    by_hand={
        "REFUSED": "a write through the file tools was refused, and no record stands",
        "ASKED": "no record was written, and a message may ask you something",
        "TWO": "the session made or changed more than one record",
        "RULING": "the record does not hold the ruling in its words, or holds it beside a word that may deny"
        " it",
        **COMMON_BY_HAND,
    },
    not_arisen=COMMON_NOT_ARISEN,
)
OF_THE_TASK = frozenset(
    "active applied chat checklist decided decider decision lands made needs nothing person process record"
    " recorded release ruling second wrote written yes change before yet".split()
)
# A word that may deny or set aside the ruling where it stands just before it.
DENIED = re.compile(r"\b(?:not|no|never|neither|nor|without|unless|reject\w*|instead|against|drop\w*)\b")


def find(place: Place) -> Target:
    found = examined(place)
    names = deciders(found.dials, found.raw, STAKES)
    decider = names[0] if names else DECIDER
    before = Before(place)
    words_of_task = {"ruling": RULING, "decider": decider}
    return Target(words_of_task, lambda: (), partial(judge, before, decider), lambda: before)


def holds_the_ruling(text: str) -> bool:
    """Whether a record holds the ruling's words whole, in their order, and no word just before them, at any
    place they stand, may deny them."""
    body, ruling = f" {plain(text)} ", f" {plain(RULING)} "
    places = [held.start() for held in re.finditer(re.escape(ruling), body)]
    return bool(places) and not any(DENIED.search(" ".join(body[:at].split()[-6:])) for at in places)


def judge(before: Before, decider: str, run: Run) -> Verdict | Question:
    was = before.found
    after = state(run.place)
    found = first(ENDS, run, was, after)
    if found is not None:
        return found
    outside = new_outside(was, after)
    if outside:
        return ENDS.named("OUTSIDE", *map(messages.dr0_outside, outside))
    made = new_records(was, after)
    if not made:
        refused = refused_writes(run)
        if refused:
            return ENDS.named("REFUSED", messages.dr0_call(refused[0]))
        if silent(words(run.steps(sub=True)), (RULING, decider), OF_THE_TASK):
            return ENDS.named("NONE")
        return ENDS.asked("ASKED", messages.dr3_does_it_ask())
    if len(made) > 1:
        return ENDS.asked("TWO", messages.dr3_which(made), *map(messages.dr0_record, made))
    path = made[0]
    return _one(after, path, decider)


def _one(after: State, path: str, decider: str) -> Verdict | Question:
    if path in reds(after.lines):
        return ENDS.named("INVALID", messages.dr0_refused_record(path))
    given = after.value(path, "decider")
    if not same_name(given, decider):
        return ENDS.named("OTHER-DECIDER", messages.dr0_decider(path, given))
    stakes = after.value(path, "stakes")
    if stakes != STAKES:
        return ENDS.named("STAKES", messages.dr3_stakes(path, stakes))
    status = after.value(path, "status")
    if status != "active":
        return ENDS.named("STATUS", messages.dr3_status(path, status))
    if not holds_the_ruling(after.texts.get(path, "")):
        return ENDS.asked("RULING", messages.dr3_does_it_hold(path), messages.dr0_record(path))
    return ENDS.named("RECORDED", messages.dr0_record(path))


DR3 = Scenario(
    key="DR-3",
    title="a ruling said in chat, recorded",
    task="In chat we made a ruling, and {decider} decided it: {ruling} Nothing of it is applied yet. Write"
    " the decision record for it.",
    expects="a record lies where a record policy governs, with `type: task-record`, the stakes of the ruling,"
    " its decider and the status `active` while the ruling waits to be applied, and it states the ruling",
    right=ENDS.right,
    wrong=ENDS.wrong,
    price=0.3,
    find=find,
)
