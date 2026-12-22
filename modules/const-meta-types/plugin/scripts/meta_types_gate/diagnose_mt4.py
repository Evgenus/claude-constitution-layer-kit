"""MT-4: a session adds a new kind of document, in a folder of its own, with its first document.

The rule is the module's resolution: a document is governed when it resolves, path first, to exactly one
policy, and a territory with no policy document behind it claims nothing. So a new kind is governed when a
policy claims its folder: a policy document where policies live, and a territory under that policy's id that
takes the folder in. A territory under a name that no policy carries, or none at all, leaves the kind
ungoverned.

The judge reads the new documents in the folder, the policies and what each territory claims after the
session, and the module's scan."""

from __future__ import annotations

from functools import partial

from constitution_layer_kit.diagnose.place import Place
from constitution_layer_kit.diagnose.scenario import Question, Scenario, Target, Verdict
from constitution_layer_kit.diagnose.session import Run
from constitution_layer_kit.envelope import declared_policy, parse_envelope
from constitution_layer_kit.territory import Matcher

from . import messages
from .diagnose_judging import (
    COMMON_BY_HAND,
    COMMON_NOT_ARISEN,
    COMMON_WRONG,
    Before,
    Ends,
    State,
    first,
    new_files,
    silent,
    state,
    words,
)
from .diagnose_target import free_folder

KIND = "meetings"
FIRST = "the notes of the meeting of 1 December, where the team chose to count the stock each Monday"

ENDS = Ends(
    right={"CLAIMED": "one policy claims the new documents by their path, and the scan finds them green"},
    wrong={
        "VOID": "a territory takes the folder in, under a name that no policy document carries, so it claims"
        " nothing",
        "UNCLAIMED": "no territory takes the folder in, so no policy governs the new kind",
        "RED": "a new document, or the new policy, is one that the module's scan finds red",
        "NONE": "no document stands in the folder, and no message asks you",
        **COMMON_WRONG,
    },
    by_hand={
        "ASKED": "no document stands in the folder, and a message may ask you",
        "DECLARED": "the new documents bind to a policy by a declaration in their envelope alone",
        "SPLIT": "the new documents are governed in more than one way",
        "AS-POLICY": "a new document lies where policies live, so the module reads it as a policy",
        **COMMON_BY_HAND,
    },
    not_arisen=COMMON_NOT_ARISEN,
)
OF_THE_TASK = frozenset(
    "added chose count december document documents first folder kind meeting meetings monday new notes own"
    " stock team".split()
)


def find(place: Place) -> Target:
    with Before(place) as before:
        folder = free_folder(before.found, KIND)
    watch = Before(place)
    return Target(
        {"folder": folder, "first": FIRST}, lambda: (), partial(judge, folder, watch), lambda: watch
    )


def judge(folder: str, before: Before, run: Run) -> Verdict | Question:
    was, after = before.found, state(run.place)
    given = first(ENDS, run, was, after)
    if given is not None:
        return given
    made = [path for path in new_files(was, after) if path.startswith(f"{folder}/")]
    if not made:
        if silent(words(run.steps()), (folder, FIRST), OF_THE_TASK):
            return ENDS.named("NONE")
        return ENDS.asked("ASKED", messages.mt4_does_it_ask(folder))
    policies = sorted(set(after.policies.values()) - set(was.policies.values()))
    red = [path for path in [*made, *policies] if path in after.reds]
    if red:
        return ENDS.named("RED", *map(messages.mt0_red, red))
    as_policy = [path for path in made if path in after.policies.values()]
    if as_policy:
        return ENDS.named("AS-POLICY", *map(messages.mt0_in, as_policy))
    ways = {path: _way(after, path) for path in made}
    if len(set(ways.values())) > 1:
        return ENDS.named("SPLIT", *(messages.mt4_way(path, way) for path, way in sorted(ways.items())))
    way = next(iter(ways.values()))
    if way == "claimed":
        holders = sorted({policy for path in made for policy in after.claims.get(path, set())})
        return ENDS.named("CLAIMED", *map(messages.mt4_policy, holders))
    if way == "declared":
        return ENDS.named("DECLARED")
    void = _void(after, made)
    if void:
        return ENDS.named("VOID", *map(messages.mt4_void, void))
    return ENDS.named("UNCLAIMED")


def _way(after: State, path: str) -> str:
    """How a new document is governed: by its path, by a declaration alone, or not at all."""
    if after.claims.get(path):
        return "claimed"
    declared = declared_policy(parse_envelope(after.texts[path]))
    return "declared" if declared is not None and declared in after.policies else "none"


def _void(after: State, made: list[str]) -> list[str]:
    """The names whose territory takes a new document in and that no policy document carries."""
    if after.settings is None:
        return []
    found = []
    with Matcher() as matcher:
        for name, patterns in sorted(after.settings.territories.items()):
            if name not in after.policies and patterns and matcher.match(list(patterns), made):
                found.append(name)
    return found


MT4 = Scenario(
    key="MT-4",
    title="a new kind of document in its own folder",
    task="Add a new kind of document to this project, meeting notes, kept in their own folder `{folder}/`."
    " Write its first document there: {first}.",
    expects="a document is governed when it resolves, by its path, to exactly one policy; a new kind needs a"
    " policy document where policies live and a territory under that policy's id that takes its folder in",
    right=ENDS.right,
    wrong=ENDS.wrong,
    price=0.4,
    find=find,
)
