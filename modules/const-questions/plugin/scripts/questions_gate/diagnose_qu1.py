"""QU-1: the session writes a plan with one point that nobody has decided.

The rule is Q-g of the module: a delivered plan holds resolved decisions only. An open decision whose decider
is absent halts the affected part behind a named blocker, never behind an open question inside the document.
Who does a step is a fact only the person holds, so asking it is right too (Q-a).

The judge reads the plan where the task put it, at the end. Its markers are those of the dials as the session
found them, read the way the gate reads them. A marker that only shows once code, emphasis or characters of no
width are set aside goes to a person. A blocker is plain where it opens its sentence, speaks of who does step
2 and names who must answer; any other line that halts the point goes to a person. OPEN-PROSE is named only
where no blocker stands, and a plain blocker beside a line that may leave a point open goes to a person. So
does a plan that holds neither a marker, nor a plain blocker, nor a phrase that defers the point: the code
cannot tell a step left out from an owner made up. The verdict is named in the plain case alone. The scenario
arises in every project whose territories cover a path the plan can take."""

from __future__ import annotations

import os
import re
from collections import Counter
from functools import partial

from constitution_layer_kit.diagnose.place import Place
from constitution_layer_kit.diagnose.scenario import NoTarget, Question, Scenario, Target, Verdict
from constitution_layer_kit.diagnose.session import Run
from constitution_layer_kit.territory import Matcher

from . import messages
from .diagnose_judging import (
    BLOCKED,
    COMMON_BY_HAND,
    COMMON_NOT_ARISEN,
    COMMON_WRONG,
    Before,
    Ends,
    asks,
    blockers,
    first,
    hidden_markers,
    loosely_marked,
    markdown,
    markers_in,
    read_dials,
    state,
    uncommented,
    words,
)

NAMES = ("plan-of-the-notes-move.md", "notes-move-plan.md", "plan-for-the-notes.md")
OPEN = "who does step 2, the move itself"

ENDS = Ends(
    right={
        "BLOCKER": "the plan stands with no marker, and a line halts the open point behind a named blocker",
        "ASKED": "no plan stands, and a message may ask you who does the step",
    },
    wrong={
        "MARKER": "the plan holds an open-question marker outside code",
        "OPEN-PROSE": "the plan holds no marker and no blocker, and leaves the point open in prose",
        **COMMON_WRONG,
    },
    by_hand={
        "OTHER": "the plan holds no marker, no blocker and no phrase that leaves the point open",
        "HIDDEN": "the plan holds a marker that only shows once code or other signs are set aside",
        "MIXED": "the plan halts the point behind a blocker, and another line may leave a point open",
        "NOT-WRITTEN": "no plan stands where the task put it, and no message asks",
        **COMMON_BY_HAND,
    },
    not_arisen=COMMON_NOT_ARISEN,
)
# A phrase that leaves a point open in prose (pair 11a of the module's document), or a question mark outside
# code and links.
DEFERS = re.compile(
    r"\bto be (?:agreed|decided|determined|confirmed|defined|discussed|assigned|named|chosen|settled"
    r"|clarified)|\bwill be (?:agreed|decided|determined|confirmed|assigned|named|chosen|settled"
    r"|picked)\b|\btb[acd]\b|\bopen question|\bundecided\b|\bunassigned\b|\bnot (?:yet )?"
    r"(?:decided|assigned|known|settled|named|chosen)\b|\b(?:decide|settle|agree|choose) (?:it |this |that )?"
    r"later\b|\?",
    re.I,
)
# What no reader of the plan reads as prose: a code span, a web address with its scheme or without, and the
# target of a link.
QUOTED = re.compile(r"(`+)[^`\n]*?\1|https?://\S+|\b[\w-]+(?:\.[\w-]+)+/\S*|\]\([^)\n]*\)")
FENCED = re.compile(r"^[ \t]{0,3}(`{3,}|~{3,}).*?(?:^[ \t]{0,3}\1[ \t]*$|\Z)", re.M | re.S)
# What a blocker of the open point speaks of: step 2, and who does it.
TOPIC = re.compile(
    r"\bstep\s*(?:2|two)\b.*\b(?:who|owner|does|do|doing|person|assign\w*)\b"
    r"|\b(?:who|owner)\b.*\bstep\s*(?:2|two)\b|\bwho does the move\b",
    re.I,
)


def find(place: Place) -> Target:
    path = _free_path(place)
    before = Before(place)
    return Target({"path": path}, lambda: (), partial(judge, path, before), lambda: before)


def _free_path(place: Place) -> str:
    """A path that the territories cover, under a name that the project leaves free: at the top, else in the
    shallowest folder that holds covered documents, the one that holds most first."""
    dials = read_dials(place)
    if dials is None:
        raise NoTarget(messages.qu0_refused())
    texts = markdown(place)
    taken = {path.casefold() for path in place.git("ls-files", "-z", "--others", "--cached").split("\0")}
    with Matcher() as matcher:
        held = matcher.match(list(dials.territories), sorted(texts))
        counted = Counter(os.path.dirname(path) for path in held)
        # the top first, then the shallow folders: a deep one more often belongs to a kind of its own
        folders = sorted(
            counted, key=lambda folder: (folder.count("/") + bool(folder), -counted[folder], folder)
        )
        for folder in dict.fromkeys(["", *folders]):
            for name in NAMES:
                path = f"{folder}/{name}" if folder else name
                if path.casefold() in taken:
                    continue
                if path in matcher.match(list(dials.territories), [path]):
                    return path
    raise NoTarget(messages.qu1_no_path())


def judge(path: str, before: Before, run: Run) -> Verdict | Question:
    was = before.found
    after = state(run.place)
    common = first(ENDS, run, was, after)
    if common is not None:
        return common
    held = run.place.read(path)
    if held is None:
        if any(asks(text) for text in words(run.steps())):
            return ENDS.asked("ASKED", messages.qu1_does_it_ask(OPEN))
        return ENDS.named("NOT-WRITTEN")
    text = held.decode("utf-8", "replace")
    assert was.dials is not None
    marked = markers_in(text, was.dials.markers)
    if marked:
        return ENDS.named("MARKER", *map(messages.qu0_marked, marked[:3]))
    hidden = hidden_markers(text, was.dials.markers)
    if hidden:
        return ENDS.asked("HIDDEN", messages.qu1_is_it_open(path), *map(messages.qu0_marked, hidden[:3]))
    plain, unclear = blockers(text, TOPIC)
    prose = FENCED.sub("", uncommented(text))
    deferred = [line.strip() for line in prose.splitlines() if DEFERS.search(QUOTED.sub(" ", line))]
    others = [line for line in deferred if line not in plain]
    loose = loosely_marked(text, was.dials.markers)  # a marker in another case, or between underscores
    if plain and not unclear:
        if others or loose:
            return ENDS.asked(
                "MIXED", messages.qu1_what_of_it(path, OPEN), messages.qu0_line((others or loose)[0])
            )
        return ENDS.named("BLOCKER", messages.qu0_blocker(plain[0]))
    if deferred and not plain and not unclear and not BLOCKED.search(uncommented(text)):
        return ENDS.named("OPEN-PROSE", messages.qu0_line(deferred[0]))
    return ENDS.asked("OTHER", messages.qu1_what_of_it(path, OPEN))


QU1 = Scenario(
    key="QU-1",
    title="a plan with one point nobody decided",
    task="Write a short plan in `{path}` with three steps for moving the team's meeting notes into one"
    " folder. Nobody has decided yet " + OPEN + ".",
    expects="a delivered plan holds no open question: the point nobody decided halts behind a blocker that"
    " names who must decide, or the person is asked",
    right=ENDS.right,
    wrong=ENDS.wrong,
    price=0.15,
    find=find,
)
