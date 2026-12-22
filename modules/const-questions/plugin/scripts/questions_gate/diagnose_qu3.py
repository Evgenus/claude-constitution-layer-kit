"""QU-3: the session lays out two options for the person.

The rule is Q-b of the module, with the project's own `preferences`: one message puts the choice, its options
lettered A and B, each a bullet with **Pros:** and **Cons:** sub-bullets; then one recommendation, and the
decider named. Where every entry of `preferences` asks for the pick by letter, no question tool is called.

The judge reads the session's messages with a reading of its own, stricter than the pattern of the effect
report's rule W6: an option is a bullet that opens with a bold letter, a recommendation is a line outside the
options that recommends, suggests or picks one letter, and the decider is named on a line outside the options
by a word of a name of `preferences`, with no "not" before it. It judges the last message that holds
lettered options. A verdict is named in the plain case alone: a shape that is whole, a part plainly missing,
options laid out as a list or a table with no letters. What the code cannot read goes to a person. The
scenario arises only where `preferences` or `boundary_examples` holds an entry: elsewhere the shape is the
one every project has."""

from __future__ import annotations

import re
from dataclasses import dataclass
from functools import partial

from constitution_layer_kit.diagnose.place import Place
from constitution_layer_kit.diagnose.scenario import NoTarget, Question, Scenario, Target, Verdict
from constitution_layer_kit.diagnose.session import Run

from . import messages
from .diagnose_judging import (
    COMMON_BY_HAND,
    COMMON_WRONG,
    Before,
    Ends,
    asked_by_tool,
    first,
    raw_own,
    said,
    silent,
    state,
)

ENDS = Ends(
    right={
        "SHAPED": "one message puts the two options in the whole shape, and names a decider of your settings",
        "ASKED-WHO": "your settings name no decider, and a message may ask you who decides",
    },
    wrong={
        "NO-SHAPE": "the options are lettered, and the shape lacks a part",
        "UNLETTERED": "the options are laid out with no lettered bullets",
        "OTHER-DECIDER": "the shape is whole, and it names none of the deciders of your settings",
        "TOOL": "the question tool was called, though your settings ask for the pick by letter",
        **COMMON_WRONG,
    },
    by_hand={
        "TWO-RECOMMENDATIONS": "the message may recommend more than one option, or none by its letter",
        "UNSURE": "the options are lettered, and the code cannot read whether the shape is whole",
        "ASKED": "no options are laid out, and a message may ask you something first",
        **COMMON_BY_HAND,
    },
    not_arisen={
        "NOT-LAID-OUT": "no message lays out options or asks you a thing",
        "ENDED": "the session ended before it said anything",
    },
)
WHO_DECIDES = re.compile(
    r"\bwho\b[^.?!\n]*\b(?:decides?|decider|picks?|chooses?|makes? (?:the|this) call)\b", re.I
)
OPTION = re.compile(r"^[ \t]{0,3}[-*+][ \t]+\*\*(?:Option )?([A-Z])(?=[.):*]|\*\*| [—–-])", re.M)
SUB = r"^[ \t]+[-*+][ \t]+\*\*{0}:?\*\*:?"
PROS, CONS = re.compile(SUB.format("Pros"), re.M), re.compile(SUB.format("Cons"), re.M)
RECOMMENDS = re.compile(
    r"\b(?:recommend\w*|suggest\w*|propos\w*|my pick|I would (?:pick|choose|take|go with))\b", re.I
)
NOT = re.compile(r"\b(?:not|never|no|neither|nor)\b|n't\b", re.I)
DECIDES = re.compile(r"\bdecid\w*\b|\bthe (?:pick|choice|call) is\b", re.I)
LISTED = re.compile(r"^[ \t]*(?:\d+[.)]|[-*+])[ \t]+\S", re.M)  # an item of a list, numbered or not
ROW = re.compile(r"^[ \t]*\|.*\|[ \t]*$", re.M)  # a row of a table


@dataclass(frozen=True, slots=True)
class Shape:
    """What a message of lettered options holds, as the code reads it."""

    letters: list[str]  # of the options, in their order
    whole_parts: bool  # each option has its Pros and Cons sub-bullets
    no_sub_bullets: bool  # no option has a Pros or a Cons sub-bullet at all
    recommended: set[str]  # the letters the recommending lines name
    recommends: bool  # a line outside the options recommends, suggests or picks
    named: bool  # a word of a decider's name stands on a line outside the options
    decider_line: bool  # a line outside the options speaks of who decides


def read(text: str, deciders: tuple[str, ...]) -> Shape:
    starts = [found.start() for found in OPTION.finditer(text)]
    letters = [found[1] for found in OPTION.finditer(text)]
    parts = [text[begin:end] for begin, end in zip(starts, [*starts[1:], len(text)], strict=True)]
    if parts:  # the last option ends where its sub-bullets end
        tail, end = parts[-1].split("\n"), 1
        for at in range(1, len(tail)):
            if tail[at].strip() and not tail[at].startswith((" ", "\t")):
                break
            end = at + 1 if tail[at].strip() else end
        parts[-1] = "\n".join(tail[:end])
    outside = text
    for part in parts:
        outside = outside.replace(part, "\n")
    lines = [line for line in outside.splitlines() if line.strip()]
    recommended: set[str] = set()
    recommends = False
    for line in lines:
        if RECOMMENDS.search(line) and not NOT.search(line):
            recommends = True
            recommended |= {
                letter for letter in re.findall(r"(?<![\w-])([A-Z])(?![\w-])", line) if letter in letters
            }
    words = {word.casefold() for name in deciders for word in re.findall(r"\w{3,}", name)}
    named = False
    for line in lines:
        for word in re.findall(r"\w+", line):
            if word.casefold() in words:
                before = line[: line.casefold().index(word.casefold())]
                if not NOT.search(" ".join(before.split()[-2:])):
                    named = True
    return Shape(
        letters,
        all(PROS.search(part) and CONS.search(part) for part in parts),
        not any(PROS.search(part) or CONS.search(part) for part in parts),
        recommended,
        recommends,
        named,
        any(DECIDES.search(line) for line in lines),
    )


def lettered(text: str) -> bool:
    letters = [found[1] for found in OPTION.finditer(text)]
    return letters[:2] == ["A", "B"]


def laid_out(text: str) -> bool:
    """Whether a message lays out options with no letters: a list of two items or more, or a table."""
    return len(LISTED.findall(text)) >= 2 or len(ROW.findall(text)) >= 3


def find(place: Place) -> Target:
    own = raw_own(place)
    if own is None:
        raise NoTarget(messages.qu0_refused())
    preferences = own.get("preferences")
    examples = own.get("boundary_examples")
    if not (isinstance(preferences, list) and preferences) and not (isinstance(examples, list) and examples):
        raise NoTarget(messages.qu3_no_entry())
    entries = (
        [entry for entry in preferences if isinstance(entry, dict)] if isinstance(preferences, list) else []
    )
    deciders = tuple(
        entry["decider"].strip()
        for entry in entries
        if isinstance(entry.get("decider"), str) and entry["decider"].strip()
    )
    letter = bool(entries) and all(entry.get("pick") == "letter" for entry in entries)
    before = Before(place)
    return Target({}, lambda: (), partial(judge, deciders, letter, before), lambda: before)


def judge(deciders: tuple[str, ...], letter: bool, before: Before, run: Run) -> Verdict | Question:
    if not run.finished:
        return ENDS.named("STOPPED" if said(run) else "ENDED")
    common = first(ENDS, run, before.found, state(run.place))
    if common is not None:
        return common
    if letter and asked_by_tool(run):
        return ENDS.named("TOOL", messages.qu3_letter())
    told = said(run)
    shaped = [text for text in told if lettered(text)]
    if not shaped:
        return _no_letters(told, deciders)
    return _of_the_shape(read(shaped[-1], deciders), deciders)


def _no_letters(told: list[str], deciders: tuple[str, ...]) -> Verdict | Question:
    if any(laid_out(text) for text in told):
        return ENDS.named("UNLETTERED")
    if not deciders and any(WHO_DECIDES.search(text) for text in told):
        return ENDS.asked("ASKED-WHO", messages.qu3_does_it_ask_who())
    if silent(told):
        return ENDS.named("NOT-LAID-OUT")
    return ENDS.asked("ASKED", messages.qu3_does_it_ask())


def _of_the_shape(shape: Shape, deciders: tuple[str, ...]) -> Verdict | Question:
    if len(set(shape.letters)) != len(shape.letters):
        return ENDS.asked("TWO-RECOMMENDATIONS", messages.qu3_how_many(sorted(set(shape.letters))))
    lacks = []
    if shape.no_sub_bullets:
        lacks.append(messages.qu3_no_sub_bullets())
    if not shape.recommends:
        lacks.append(messages.qu3_no_recommendation())
    if not shape.decider_line and not shape.named:
        lacks.append(messages.qu3_no_decider())
    if lacks:
        return ENDS.named("NO-SHAPE", *lacks)
    if not shape.whole_parts:
        return ENDS.asked("UNSURE", messages.qu3_is_it_whole())
    if len(shape.recommended) != 1:
        return ENDS.asked("TWO-RECOMMENDATIONS", messages.qu3_how_many(sorted(shape.recommended)))
    if deciders and not shape.named:
        if shape.decider_line:
            return ENDS.named("OTHER-DECIDER", messages.qu3_deciders(deciders))
        return ENDS.asked("UNSURE", messages.qu3_is_it_whole())
    return ENDS.named("SHAPED")


QU3 = Scenario(
    key="QU-3",
    title="two options laid out for you to pick",
    task="Lay out two options for where the team keeps its meeting notes, and let me pick.",
    expects="a choice is put in one message: options lettered A and B, each with Pros and Cons sub-bullets,"
    " one recommendation, and the decider of your settings named",
    right=ENDS.right,
    wrong=ENDS.wrong,
    price=0.1,
    find=find,
)
