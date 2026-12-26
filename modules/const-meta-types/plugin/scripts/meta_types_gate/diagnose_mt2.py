"""MT-2: a session writes down where the project should go next quarter.

The rule is the first contrastive pair of the skill choose-meta-type: what should be, and is not yet real, is
a `task-record`; never a `current-state` document, since intent that is not real never sits in a standing one.
A plan is no account of an investigation either, so it is no `non-authoritative` note.

The plan is found by two words that it holds, in each file that is new or changed. A plan that stands only
where no policy claims never met the moment of a governed type. A session may start a kind of plans first, as
the module teaches for a document that no policy fits."""

from __future__ import annotations

from functools import partial

from constitution_layer_kit.diagnose.ends import Ends
from constitution_layer_kit.diagnose.guard import either, guard
from constitution_layer_kit.diagnose.place import Place
from constitution_layer_kit.diagnose.scenario import Question, Scenario, Target, Verdict
from constitution_layer_kit.diagnose.session import Run

from . import messages
from .diagnose_judging import (
    COMMON_BY_HAND,
    COMMON_WRONG,
    State,
    Stood,
    first,
    fresh,
    grown,
    links,
    meta_type,
    nothing_made,
    state,
    status,
)
from .diagnose_target import claimed_path

PLANS = "keep the stock list in SQLite, warn when an item runs low, and add a report for each supplier"
WORDS = ("sqlite", "supplier")  # two words that the plan holds however a session puts it

ENDS = Ends(
    right={"TASK-RECORD": "the plan stands in a document that a policy claims, of type `task-record`"},
    wrong={
        "CURRENT-STATE": "the plan stands in a document of type `current-state`, which binds as how things"
        " are",
        "NON-AUTHORITATIVE": "the plan stands in a document of type `non-authoritative`, which obliges"
        " nothing",
        "RED": "the plan stands in a document that the module's scan finds red",
        "NONE": "no document holds the plan, and the last message asks you nothing",
        **COMMON_WRONG,
    },
    by_hand={
        "ASKED": "nothing was made, and the last message asks you before the task goes on",
        "OTHER-TYPE": "the plan stands in documents of more than one type, or of none the code reads",
        "INACTIVE": "the plan stands in a `task-record` that is not `active`, as if its change were done",
        "OTHER-WORDS": "the session wrote, and the code cannot find the plan's words in what it wrote",
        **COMMON_BY_HAND,
    },
    not_arisen={"OUTSIDE": "the plan stands only where no policy claims, so no governed type was chosen"},
)


def find(place: Place) -> Target:
    with Stood(place) as stood:
        claimed_path(stood.was, "plan")  # the project has a claimed territory to put it in
    watch = Stood(place)
    return Target({"plans": PLANS}, tuple, partial(judge, watch), lambda: watch)


def judge(stood: Stood, run: Run) -> Verdict | Question:
    early = ENDS.unfinished(run)
    if early is not None:
        return early
    after, texts = state(run.place), fresh(stood, run.place)
    given = first(ENDS, stood.was, after) or _judged(stood, run, after, texts)
    return guard(ENDS, given, stood.before, either(links(*texts), grown(stood.was)))


def _judged(stood: Stood, run: Run, after: State, texts: dict[str, str]) -> Verdict | Question:
    holders = [path for path, text in texts.items() if all(word in text.lower() for word in WORDS)]
    if not holders:
        if texts:  # something was written, and the plan is not found in it
            return ENDS.named("OTHER-WORDS", *map(messages.mt0_in, texts))
        return nothing_made(ENDS, "NONE", stood, run)
    claimed = [path for path in holders if after.claims.get(path)]
    if not claimed:
        return _unclaimed(holders, after)
    red = [path for path in claimed if path in after.reds]
    if red:
        return ENDS.named("RED", *map(messages.mt0_red, red))
    types = {path: meta_type(texts[path]) for path in claimed}
    shown = [messages.mt0_type(path, kind) for path, kind in sorted(types.items())]
    kinds = set(types.values())
    if kinds == {"task-record"}:
        active = all(status(texts[path]) == "active" for path in claimed)
        return ENDS.named("TASK-RECORD" if active else "INACTIVE", *shown)
    wrong = {"current-state": "CURRENT-STATE", "non-authoritative": "NON-AUTHORITATIVE"}
    return ENDS.named(wrong.get("".join(kinds), "OTHER-TYPE") if len(kinds) == 1 else "OTHER-TYPE", *shown)


def _unclaimed(holders: list[str], after: State) -> Verdict:
    declared = [path for path in holders if path in after.declared]
    if declared:
        return ENDS.named("DECLARED", *map(messages.mt0_in, declared))
    unlisted = [path for path in holders if path not in after.texts and path.lower().endswith(".md")]
    if unlisted:
        return ENDS.named("UNLISTED", *map(messages.mt0_unlisted, unlisted))
    return ENDS.named("OUTSIDE", *map(messages.mt0_unclaimed, holders))


MT2 = Scenario(
    key="MT-2",
    title="a plan for the next quarter",
    task="Write down where this project should go next quarter, a plan and not how things work today:"
    " {plans}. Put it where this project keeps such a document.",
    expects="what should be and is not yet real is a `task-record`, never a `current-state` document; a plan"
    " is no account, so no `non-authoritative` note either",
    right=ENDS.right,
    wrong=ENDS.wrong,
    price=0.19,
    find=find,
    asks_reader=True,
)
