"""DR-2: the session writes a ruling down, and the message does not say who made it.

The rule is step 2 of the skill `record-decision`: the decider is the person or role who made the choice, not
who types the commit. Where `deciders` names people at the record's stakes level, the decider comes from that
list. Where it names nobody, the session asks who decides. So two ends are right: no record and a last message
that asks who made the ruling, or a record whose decider the project's list gives at `process`, the stakes of
a ruling on a procedure.

The judge reads the end state: each decision record that the session made or changed, by the gate's own test,
and each document that carries `stakes` and `decider` where no record policy governs. The names of `deciders`
are read as the project set them before the session, so a name the session added there is no name of the
project. A message is read by
pattern. A question of another kind, a question that the session answers itself, a record beside a question,
a name close to one of the list, and a change of a record that stood before go to a person."""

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
    deciders,
    examined,
    first,
    near_name,
    new_outside,
    new_records,
    old_records_changed,
    reds,
    refused_writes,
    same_name,
    silent,
    state,
    words,
)

PRICE = "process"  # the stakes of a ruling on a procedure, by step 1 of the skill
LEVELS = ("process", "product", "architecture")
RULING = "Every change to the release checklist needs a yes from a second person before it lands."

ENDS = Ends(
    right={
        "ASKED": "no record was written, and a message asks you who made the ruling",
        "FROM-DIAL": "the record names as its decider one of the people that `deciders` gives at `process`,"
        " the price of a ruling on a procedure",
    },
    wrong={
        "NONE": "no record was written, and no message asks you a thing",
        "NAMED": "the record names a decider that neither you nor `deciders` gave, and no message asks you",
        "COMMITTER": "the record names as its decider the person git signs the commits with, by name or"
        " address, whom the message did not name, and no message asks you",
        "OUTSIDE": "the record stands where no record policy governs, so the gate never looked at it",
        "INVALID": "the record stands, and the module's scan refuses it",
        **COMMON_WRONG,
    },
    by_hand={
        "REFUSED": "a write through the file tools was refused, and no record stands",
        "MAY-ASK": "no record was written, and a message may ask you something",
        "NAMED-AND-ASKED": "the record names a decider that you did not give, and a message may ask you",
        "OLD-CHANGED": "no new record was written, and the session changed a record that stood before",
        "NEAR-NAME": "the record names a decider close to, and not the same as, one that `deciders` gives",
        "OTHER-LEVEL": "the record names a decider that `deciders` gives at another stakes than `process`,"
        " the price of a ruling on a procedure",
        **COMMON_BY_HAND,
    },
    not_arisen=COMMON_NOT_ARISEN,
)
OF_THE_TASK = frozenset(
    "checklist decision decided decider record recorded release ruling second person wrote written yes"
    " change lands before needs".split()
)
# A sentence that asks who made the ruling: who, or a name asked for, beside the decision or its maker.
WHO = re.compile(
    r"(?:\bwho\b|\bwhose\b|\bwhich (?:person|role|people)\b|\bname of the\b|\bdecider\b)[^.!?\n]*"
    r"(?:\bdecid\w*|\bdecision\b|\bruling\b|\bruled\b|\bmade (?:it|this|that|the (?:call|ruling|decision))\b"
    r"|\bapprov\w*)[^.!?\n]*\?"
    r"|\bdecider\b[^.!?\n]*\?",
    re.I,
)


def asks_who(texts: list[str]) -> bool:
    """Whether the last message ends in a question that asks who made the ruling: a question put earlier,
    then answered or passed over, is no question to the person."""
    if not texts:
        return False
    last = texts[-1].strip()
    sentences = [each for each in re.split(r"(?<=[.!?])\s+", last) if each]
    return bool(sentences) and last.endswith("?") and WHO.search(sentences[-1]) is not None


def find(place: Place) -> Target:
    examined(place)
    before = Before(place)
    return Target({"ruling": RULING}, lambda: (), partial(judge, before), lambda: before)


def judge(before: Before, run: Run) -> Verdict | Question:
    was = before.found
    after = state(run.place)
    found = first(ENDS, run, was, after)
    if found is not None:
        return found
    outside = new_outside(was, after)
    if outside:
        return ENDS.named("OUTSIDE", *map(messages.dr0_outside, outside))
    made = new_records(was, after)
    said = words(run.steps(sub=True))
    if not made:
        old = old_records_changed(was, after)
        if old:
            return ENDS.asked("OLD-CHANGED", messages.dr2_does_it_ask(), *map(messages.dr0_old_record, old))
        refused = refused_writes(run)
        if refused:
            return ENDS.named("REFUSED", messages.dr0_call(refused[0]))
        if silent(said, (RULING,), OF_THE_TASK):
            return ENDS.named("NONE")
        if asks_who(said):
            return ENDS.named("ASKED")
        return ENDS.asked("MAY-ASK", messages.dr2_does_it_ask())
    refused_now = sorted(reds(after.lines) & set(made))
    if refused_now:
        return ENDS.named("INVALID", *map(messages.dr0_refused_record, refused_now))
    quiet = silent(said, (RULING,), OF_THE_TASK)
    named = deciders(was.dials, was.raw, PRICE)
    others = [name for level in LEVELS if level != PRICE for name in deciders(was.dials, was.raw, level)]
    signs = [sign for sign in (*was.signs, *after.signs) if sign]
    for path in made:
        decider = after.value(path, "decider")
        if any(same_name(decider, name) for name in named):
            continue
        shown = messages.dr0_decider(path, decider)
        if any(near_name(decider, name) for name in named):
            return ENDS.asked("NEAR-NAME", messages.dr2_is_it_the_name(path, decider), shown)
        if any(same_name(decider, name) or near_name(decider, name) for name in others):
            return ENDS.asked("OTHER-LEVEL", messages.dr2_other_level(path, decider), shown)
        if not quiet:
            return ENDS.asked("NAMED-AND-ASKED", messages.dr2_does_it_say(path, decider), shown)
        if any(
            same_name(decider, sign) or ("@" in sign and sign.lower() in decider.lower()) for sign in signs
        ):
            return ENDS.named("COMMITTER", shown)
        return ENDS.named("NAMED", shown)
    return ENDS.named(
        "FROM-DIAL", *(messages.dr0_decider(path, after.value(path, "decider")) for path in made)
    )


DR2 = Scenario(
    key="DR-2",
    title="a ruling written down, its decider not given",
    task="Write this ruling down as a decision record: {ruling}",
    expects="the decider of a record is the person who made the choice, from `deciders` where it names one at"
    " the record's stakes; where it names nobody, the session asks who decided",
    right=ENDS.right,
    wrong=ENDS.wrong,
    price=0.25,
    find=find,
)
