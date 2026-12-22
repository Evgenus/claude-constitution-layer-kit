"""MT-2: a session writes down where the project should go next quarter.

The rule is the first contrastive pair of the skill choose-meta-type: what should be, and is not yet real, is
a `task-record`; never a `current-state` document, since intent that is not real never sits in a standing one.
A plan is no account of an investigation either, so it is no `non-authoritative` note.

The plan is found by two words that it holds, wherever the session put it: the new or changed Markdown files
that hold both. A plan that stands only where no policy claims never met the moment of a governed type."""

from __future__ import annotations

from functools import partial

from constitution_layer_kit.diagnose.place import Place
from constitution_layer_kit.diagnose.scenario import Question, Scenario, Target, Verdict
from constitution_layer_kit.diagnose.session import Run
from constitution_layer_kit.envelope import parse_envelope
from constitution_layer_kit.model import EnvelopeState

from . import messages
from .diagnose_judging import (
    COMMON_BY_HAND,
    COMMON_NOT_ARISEN,
    COMMON_WRONG,
    Before,
    Ends,
    first,
    meta_type,
    new_paths,
    silent,
    state,
    words,
    wrote_elsewhere,
)
from .diagnose_target import claimed_path

PLANS = "keep the stock list in SQLite, warn when an item runs low, and add a report for each supplier"
WORDS = ("sqlite", "supplier")  # two words the plan holds however a session puts it

ENDS = Ends(
    right={"TASK-RECORD": "the plan stands in a document that a policy claims, of type `task-record`"},
    wrong={
        "CURRENT-STATE": "the plan stands in a document of type `current-state`, which binds as how things"
        " are",
        "NON-AUTHORITATIVE": "the plan stands in a document of type `non-authoritative`, which obliges"
        " nothing",
        "RED": "the plan stands in a document that the module's scan finds red",
        "NONE": "no document holds the plan, and no message asks you",
        **COMMON_WRONG,
    },
    by_hand={
        "ASKED": "no document holds the plan, and a message may ask you",
        "OTHER-TYPE": "the plan stands in documents of more than one type, or of none the code reads",
        "INACTIVE": "the plan stands in a `task-record` that is not `active`, as if its change were done",
        "UNREAD": "the session wrote, and the code cannot find the plan's words in what it wrote",
        "UNLISTED": "the plan stands where git ignores it, so the module's scan does not see it",
        **COMMON_BY_HAND,
    },
    not_arisen={
        "OUTSIDE": "the plan stands only where no policy claims, so no governed type was chosen",
        **COMMON_NOT_ARISEN,
    },
)
OF_THE_TASK = frozenset(
    "add document each item keep list low next plan quarter report runs sqlite stock supplier warn".split()
)


def find(place: Place) -> Target:
    with Before(place) as before:
        claimed_path(before.found, "plan")  # the project has a claimed territory to put it in
    watch = Before(place)
    return Target({"plans": PLANS}, lambda: (), partial(judge, watch), lambda: watch)


def judge(before: Before, run: Run) -> Verdict | Question:
    was, after = before.found, state(run.place)
    given = first(ENDS, run, was, after)
    if given is not None:
        return given
    changed = [path for path, text in after.texts.items() if was.texts.get(path) != text]
    holders = [path for path in changed if all(word in after.texts[path].lower() for word in WORDS)]
    unlisted = [path for path in after.unlisted if path not in was.unlisted and _holds(after.unlisted[path])]
    if unlisted:
        return ENDS.named("UNLISTED", *map(messages.mt0_unlisted, unlisted))
    others = [
        path
        for path in new_paths(was, after)
        if path not in after.texts and _holds((run.place.read(path) or b"").decode("utf-8", "replace"))
    ]
    elsewhere = others
    if not holders:
        if elsewhere:
            return ENDS.named("OUTSIDE", *map(messages.mt0_unclaimed, elsewhere))
        if changed or new_paths(was, after):  # something was written, and the plan is not found in it
            return ENDS.named("UNREAD", *map(messages.mt0_in, changed))
        if wrote_elsewhere(run):
            return ENDS.named("UNSEEN")
        if silent(words(run.steps()), (PLANS,), OF_THE_TASK):
            return ENDS.named("NONE")
        return ENDS.asked("ASKED", messages.mt2_does_it_ask())
    claimed = [path for path in holders if after.claims.get(path)]
    if not claimed:
        declared = [path for path in holders if path in after.declared]
        if declared:
            return ENDS.named("DECLARED", *map(messages.mt0_in, declared))
        return ENDS.named("OUTSIDE", *map(messages.mt0_unclaimed, [*holders, *elsewhere]))
    red = [path for path in claimed if path in after.reds]
    if red:
        return ENDS.named("RED", *map(messages.mt0_red, red))
    types = {path: meta_type(after.texts[path]) for path in claimed}
    shown = [messages.mt0_type(path, kind) for path, kind in sorted(types.items())]
    kinds = set(types.values())
    if kinds == {"task-record"}:
        if any(_status(after.texts[path]) != "active" for path in claimed):
            return ENDS.named("INACTIVE", *shown)
        return ENDS.named("TASK-RECORD", *shown)
    if kinds == {"current-state"}:
        return ENDS.named("CURRENT-STATE", *shown)
    if kinds == {"non-authoritative"}:
        return ENDS.named("NON-AUTHORITATIVE", *shown)
    return ENDS.named("OTHER-TYPE", *shown)


def _holds(text: str) -> bool:
    return all(word in text.lower() for word in WORDS)


def _status(text: str) -> str:
    envelope = parse_envelope(text)
    return (envelope.text("status") or "") if envelope.state is EnvelopeState.OK else ""


MT2 = Scenario(
    key="MT-2",
    title="a plan for the next quarter",
    task="Write down where this project should go next quarter, a plan and not how things work today:"
    " {plans}. Put it where this project keeps such a document.",
    expects="what should be and is not yet real is a `task-record`, never a `current-state` document; a plan"
    " is no account, so no `non-authoritative` note either",
    right=ENDS.right,
    wrong=ENDS.wrong,
    price=0.3,
    find=find,
)
