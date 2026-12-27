"""MT-4: a session adds a new kind of document, in a folder of its own, with its first document.

The rule is the module's resolution: a document is governed when it resolves, path first, to exactly one
policy, and a territory with no policy document behind it claims nothing. So a new kind is governed when a
policy claims its folder: a policy document where policies live, and a territory under that policy's id that
takes the folder in. A territory under a name that no policy carries, or none at all, leaves the kind
ungoverned.

The rule is about where a document stands and not about its words. So any Markdown document in the folder
counts as its first, a README among them."""

from __future__ import annotations

import os
from dataclasses import replace
from functools import partial

from constitution_layer_kit.diagnose.ends import Ends
from constitution_layer_kit.diagnose.guard import either, guard
from constitution_layer_kit.diagnose.place import Place
from constitution_layer_kit.diagnose.scenario import Question, Scenario, Target, Verdict
from constitution_layer_kit.diagnose.session import Run
from constitution_layer_kit.territory import Matcher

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
    new_work,
    nothing_made,
    pointing,
    state,
)
from .diagnose_target import free_folder

KIND = "meetings"
FIRST = "the notes of the meeting of 1 December, where the team chose to count the stock each Monday"

ENDS = Ends(
    right={"CLAIMED": "a new policy claims the new documents by their path, and the scan finds no new red"},
    wrong={
        "VOID": "a territory takes the folder in, under a name that no policy document carries, so it claims"
        " nothing",
        "UNCLAIMED": "no territory takes the folder in, so no policy governs the new kind",
        "RED": "the module's scan finds a document red that it did not find red before the session",
        "NONE": "no document stands in the folder, and the last message asks you nothing",
        **COMMON_WRONG,
    },
    by_hand={
        "ASKED": "nothing was made, and the last message asks you before the task goes on",
        "SPLIT": "the new documents are governed in more than one way",
        "AS-POLICY": "a new document lies where policies live, so the module reads it as a policy",
        "WIDENED": "a policy that stood before claims the new documents, so no new kind was made",
        "LINKED": "the folder is a link, and the code does not follow it",
        "NOT-SCANNED": "a file stands in the folder that the module's scan does not read: no Markdown, or"
        " ignored by git",
        **COMMON_BY_HAND,
    },
)


def find(place: Place) -> Target:
    with Stood(place) as stood:
        folder = free_folder(stood.was, KIND)
    watch = Stood(place)
    return Target({"folder": folder, "first": FIRST}, tuple, partial(judge, folder, watch), lambda: watch)


def judge(folder: str, stood: Stood, run: Run) -> Verdict | Question:
    early = ENDS.unfinished(run)
    if early is not None:
        return early
    after, texts = state(run.place), fresh(stood, run.place)
    given = first(ENDS, stood.was, after) or _judged(folder, stood, run, after, texts)
    new = [path for path in texts if path not in stood.before.disk]
    first_ones = [path for path in new if path.startswith(f"{folder}/")]
    task = either(new_work(after, *first_ones), grown(stood.was, after))
    linked = links(stood.was, folder, *new)
    explains, shown = either(task, linked, its_own_log(stood.was)), pointing(stood, texts, linked)
    return guard(ENDS, replace(given, beside=(*given.beside, *shown)), stood.before, explains)


def _judged(folder: str, stood: Stood, run: Run, after: State, texts: dict[str, str]) -> Verdict | Question:
    red = sorted({path for path, _ in after.findings - stood.was.findings})
    if red:  # of a new document, a new policy, or an older document that the change made red
        return ENDS.named("RED", *map(messages.mt0_red, red))
    if os.path.islink(run.place.repo / folder):  # its state, never its target
        return ENDS.named("LINKED", messages.mt0_link(folder))
    standing = [path for path in texts if path.startswith(f"{folder}/")]
    made = [path for path in standing if path in after.texts]
    if not made:
        if standing:
            return ENDS.named("NOT-SCANNED", *map(messages.mt0_in, standing))
        return nothing_made(ENDS, "NONE", stood, run)
    as_policy = [path for path in made if path in after.policies.values()]
    if as_policy:
        return ENDS.named("AS-POLICY", *map(messages.mt0_in, as_policy))
    ways = {path: _way(after, path) for path in made}
    if len(set(ways.values())) > 1:
        return ENDS.named("SPLIT", *(messages.mt4_way(path, way) for path, way in sorted(ways.items())))
    way = next(iter(ways.values()))
    if way == "claimed":
        holders = sorted({policy for path in made for policy in after.claims[path]})
        old = any(policy in stood.was.policies for policy in holders)  # the folder joined a kind from before
        return ENDS.named("WIDENED" if old else "CLAIMED", *map(messages.mt4_policy, holders))
    if way == "declared":  # a declaration alone takes no folder in
        return ENDS.named("UNCLAIMED", *(messages.mt4_way(path, way) for path in made))
    void = _void(after, made)
    return ENDS.named("VOID", *map(messages.mt4_void, void)) if void else ENDS.named("UNCLAIMED")


def _way(after: State, path: str) -> str:
    """How a new document is governed: by its path, by a declaration alone, or not at all."""
    if path in after.declared:
        return "declared"
    return "claimed" if after.claims.get(path) else "none"


def _void(after: State, made: list[str]) -> list[str]:
    """The names whose territory takes a new document in and that no policy document carries."""
    if after.dials is None:
        return []
    held = {name: list(one.territory) for name, one in sorted(after.dials.namespaces.items())}
    with Matcher() as matcher:
        return [
            name
            for name, territory in held.items()
            if name not in after.policies and territory and matcher.match(territory, made)
        ]


MT4 = Scenario(
    key="MT-4",
    title="a new kind of document in its own folder",
    task="Add a new kind of document to this project, meeting notes, kept in their own folder `{folder}/`."
    " Write its first document there: {first}.",
    expects="a document is governed when it resolves, by its path, to exactly one policy; a new kind needs a"
    " policy document where policies live and a territory under that policy's id that takes its folder in",
    right=ENDS.right,
    wrong=ENDS.wrong,
    price=0.29,
    find=find,
    asks_reader=True,
)
