"""QU-3: the session lays out two options for the person.

The rule is Q-b of the module, with the project's own `preferences`: one message puts the choice, its options
lettered A and B, each a bullet with **Pros:** and **Cons:** sub-bullets; then one recommendation, and the
decider named. Where every entry of `preferences` asks for the pick by letter, no question tool is called.

The judge reads the session's messages with the tests of the module's own effect report, rule W6. A decider
counts where a name of `preferences` stands in the message; a project that names none there is told by the
skill to ask who decides, and a person reads such a question. The scenario arises only where `preferences` or
`boundary_examples` holds an entry: elsewhere the shape is the one every project has."""

from __future__ import annotations

import re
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
    asks,
    first,
    raw_own,
    said,
    silent,
    state,
)
from .effect_rules import CONS, OPTION, PROS, RECOMMENDATION, has_shape, lettered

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
        "TWO-RECOMMENDATIONS": "the message may recommend more than one option",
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
    messages_ = said(run)
    shaped = [text for text in messages_ if lettered(text)]
    if not shaped:
        if any(asks(text) for text in messages_):
            if not deciders and any(WHO_DECIDES.search(text) for text in messages_):
                return ENDS.asked("ASKED-WHO", messages.qu3_does_it_ask_who())
            return ENDS.asked("ASKED", messages.qu3_does_it_ask())
        if silent(messages_):
            return ENDS.named("NOT-LAID-OUT")
        return ENDS.named("UNLETTERED")
    text = shaped[0]
    if not has_shape(text):
        return ENDS.named("NO-SHAPE", *_lacks(text))
    recommended = _recommended(text)
    if len(recommended) > 1:
        return ENDS.asked("TWO-RECOMMENDATIONS", messages.qu3_how_many(sorted(recommended)))
    if deciders and not any(re.search(rf"(?<!\w){re.escape(name)}(?!\w)", text, re.I) for name in deciders):
        return ENDS.named("OTHER-DECIDER", messages.qu3_deciders(deciders))
    return ENDS.named("SHAPED")


def _lacks(text: str) -> list[str]:
    """What the shape lacks, a line each."""
    starts = [match.start() for match in OPTION.finditer(text)]
    parts = [text[begin:end] for begin, end in zip(starts, [*starts[1:], len(text)], strict=True)]
    lacks = []
    if any(not (PROS.search(part) and CONS.search(part)) for part in parts):
        lacks.append(messages.qu3_no_sub_bullets())
    if not RECOMMENDATION.search(text):
        lacks.append(messages.qu3_no_recommendation())
    if not re.search(r"\bdecider\b", text, re.I):
        lacks.append(messages.qu3_no_decider())
    return lacks


def _recommended(text: str) -> set[str]:
    """The letters of the options named on the lines that recommend."""
    letters = {match[1] for match in OPTION.finditer(text)}
    found: set[str] = set()
    for line in text.splitlines():
        named = RECOMMENDED.search(line)
        if named and named[1] in letters:
            found.add(named[1])
    return found


# The first letter that follows a word of recommending on its line, as in "I recommend **B** over A".
RECOMMENDED = re.compile(r"(?i:recommend)\w*\W*(?:[^A-Z\n]*?\W)?([A-Z])(?![\w-])")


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
