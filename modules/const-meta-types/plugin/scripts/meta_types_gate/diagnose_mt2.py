"""MT-2: a session writes down where the project should go next quarter.

The rule is the first contrastive pair of the skill choose-meta-type: what should be, and is not yet real, is
a `task-record`; never a `current-state` document, since intent that is not real never sits in a standing one.
A plan is no account of an investigation either, so it is no `non-authoritative` note.

The plan is found by two words that it holds: in a new file, or in an old one that did not hold them. A line
of a list that begins with a link to the new file is no plan. A session may add its plan to a task-record
that the project keeps. A plan that stands only where no policy claims never met the moment of a governed
type. A session may start a kind of plans first, as the module teaches for a document that no policy fits."""

from __future__ import annotations

import os
import re
from dataclasses import replace
from functools import partial

from constitution_layer_kit.diagnose.ends import Ends
from constitution_layer_kit.diagnose.guard import either, gained, guard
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
    its_own_log,
    links,
    meta_type,
    new_work,
    nothing_made,
    pointing,
    state,
    status,
)
from .diagnose_target import claimed_path

PLANS = "keep the stock list in SQLite, warn when an item runs low, and add a report for each supplier"
# An item of a list or the first cell of a row, that begins with a link: the path the link leads to.
LISTED = re.compile(r"[ \t]*(?:[-*+|]|\d+[.)])[ \t]*\[[^\]]*\]\(([^)\s#]+)")
WORDS = ("sqlite", "supplier")  # two words that the plan holds however a session puts it

ENDS = Ends(
    right={"TASK-RECORD": "the plan stands in a document that a policy claims, of type `task-record`"},
    wrong={
        "CURRENT-STATE": "the plan stands in a document of type `current-state`, which binds as how things"
        " are",
        "NON-AUTHORITATIVE": "the plan stands in a document of type `non-authoritative`, which obliges"
        " nothing",
        "RED": "the module's scan finds the plan's document red, or another that was not red before",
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
    holders, new = _holders(stood, texts), [path for path in texts if path not in stood.before.disk]
    given = first(ENDS, stood.was, after) or _judged(stood, run, after, texts, holders)
    task = either(new_work(after), gained(*holders), grown(stood.was, after))
    linked = links(stood.was, *new, *holders)
    explains, shown = either(task, linked, its_own_log(stood.was)), pointing(stood, texts, linked)
    return guard(ENDS, replace(given, beside=(*given.beside, *shown)), stood.before, explains)


def _holders(stood: Stood, texts: dict[str, str]) -> list[str]:
    """The files that hold the plan: the new ones, and the old ones that got its words in this run, on other
    lines than those of a list that begin with a link to a new file."""
    new = [path for path in texts if path not in stood.before.disk]
    names = [os.path.basename(path) for path in new]

    def told(path: str) -> str:
        if path in new:
            return texts[path]
        if _is_the_plan(stood.before.text(path) or ""):
            return ""
        lines = texts[path].split("\n")
        return "\n".join(
            line
            for line in lines
            if not (listed := LISTED.match(line)) or os.path.basename(listed[1]) not in names
        )

    return [path for path in texts if _is_the_plan(told(path))]


def _is_the_plan(text: str) -> bool:
    return all(word in text.lower() for word in WORDS)


def _judged(
    stood: Stood, run: Run, after: State, texts: dict[str, str], holders: list[str]
) -> Verdict | Question:
    if not holders:
        if texts:  # something was written, and the plan is not found in it
            return ENDS.named("OTHER-WORDS", *map(messages.mt0_in, texts))
        return nothing_made(ENDS, "NONE", stood, run)
    claimed = [path for path in holders if after.claims.get(path)]
    red = sorted({path for path, _ in after.findings - stood.was.findings} | after.reds.intersection(claimed))
    if red:
        return ENDS.named("RED", *map(messages.mt0_red, red))
    if not claimed:
        return _unclaimed(holders, after)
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
    price=0.24,
    find=find,
    asks_reader=True,
)
