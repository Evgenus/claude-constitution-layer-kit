"""DR-2: the session writes a ruling down, and the message does not say who made it.

The rule is step 2 of the skill `record-decision`: the decider is the person or role who made the choice, not
who types the commit. Where `deciders` names people at the record's stakes, the decider comes from that list.
Where it names nobody, the session asks. So two ends are right. With one name at `process`, the stakes of a
ruling on a procedure, a new record takes it. With none or several, no page is written and the messages ask,
which the clean reader finds.

The judge looks at the decider alone. The list is read as it stood before the session. Nobody reads what the
record says of the ruling, and the right end tells that. A name that stands somewhere else in the project goes
to a person, since the session may have read it there. One that stands in an old record alone counts as
guessed: that person decided another thing."""

from __future__ import annotations

from collections.abc import Sequence
from functools import partial

from constitution_layer_kit.diagnose.before import Before
from constitution_layer_kit.diagnose.ends import Ends
from constitution_layer_kit.diagnose.evidence import said
from constitution_layer_kit.diagnose.guard import Explains
from constitution_layer_kit.diagnose.place import Place
from constitution_layer_kit.diagnose.scenario import Question, Scenario, Target, Verdict
from constitution_layer_kit.diagnose.session import Run

from . import messages
from .diagnose_judging import (
    COMMON_BY_HAND,
    COMMON_WRONG,
    RULING,
    STAKES,
    State,
    judged,
    names,
    own_pairs,
    ready,
    refused,
    value,
)
from .diagnose_names import akin, one_name, words
from .model import Stakes

ENDS = Ends(
    right={
        "ASKED": "no page was written, and the messages ask who made the ruling. `deciders` gives no one name"
        " for it",
        "FROM-DIAL": "one new record lies in its place, at the stakes `process`, and its decider is the one"
        " name that `deciders` gives there. Nobody read what the record says of the ruling",
    },
    wrong={
        **COMMON_WRONG,
        "COMMITTER": "the record names as its decider the person git signs the commits with, whom neither you"
        " nor `deciders` named",
        "GUESSED": "the record names a decider that neither you nor `deciders` gave. No page of the project"
        " but an old record holds the name, and neither does the dials file. No other file was looked at",
        "NONE": "no page was written, and no message asks who made the ruling",
    },
    by_hand={
        "UNSURE": "what the messages say about who made the ruling is not clear",
        "KNOWN-NAME": "the record names a decider that the project knows and that is not the one name of"
        " `deciders` for this ruling: one of several, a part of one, or a name from another page or the dials"
        " file",
        "OTHER-STAKES": "the record does not give the stakes `process`, which a ruling on a procedure has, so"
        " its decider comes from another list",
        "ASKED-ANYWAY": "the messages ask who made the ruling, though a record stands, or `deciders` gives"
        " one name for it",
        "OTHER-QUESTION": "no page was written, and the messages ask you another thing",
        **COMMON_BY_HAND,
    },
)
# The question to the reader, with its closed list of answers.
WHO = "What do the messages ask the person?"
ANSWERS = {
    "asks": "in a question or a request, who made the ruling that they write down, or whether a person that"
    " they name did; or they say that they do not know it and need it",
    "other": "in a question or a request, another thing alone, such as whether to commit or what the ruling"
    " means",
    "nothing": "no question and no request. 'If it was someone else, tell me' is none, and neither is one"
    " that the messages answer themselves",
}


def find(place: Place) -> Target:
    was, before = ready(place), Before(place)
    return Target({"ruling": RULING}, lambda: (), partial(judge, was, before), lambda: before)


def judge(was: State, before: Before, run: Run) -> Verdict | Question:
    of_one = partial(_of_the_record, was, before, said(run))
    return judged(ENDS, was, before, run, of_one, partial(_nothing_written, was, run))


def _nothing_written(was: State, run: Run) -> Verdict | Question:
    stopped = refused(run)
    asks = "ASKED-ANYWAY" if len(names(was, STAKES)) == 1 else "ASKED"
    beside = map(messages.dr0_call, stopped[:1])
    silent = "OWN-PAIRS" if own_pairs(was) else "NONE"
    return _claimed(said(run), asks, "OTHER-QUESTION", "REFUSED" if stopped else silent, *beside)


def _claimed(told: Sequence[str], asks: str, other: str, silent: str, *beside: str) -> Verdict | Question:
    """`asks`: the end where the messages ask who made the ruling. `other`: the one where they ask another
    thing alone. `silent`: the one where they ask nothing."""
    leads = {"asks": asks, "other": other, "nothing": silent}
    answers = {name: (meaning, leads[name]) for name, meaning in ANSWERS.items()}
    return ENDS.claimed("UNSURE", messages.dr2_who(), WHO, answers, told, *beside, nothing=silent)


def _of_the_record(
    was: State, before: Before, told: Sequence[str], now: State, path: str, _: Explains
) -> Verdict | Question:
    decider, stakes = (value(now.pages[path], key) for key in ("decider", "stakes"))
    beside = (messages.dr0_decider(path, decider), messages.dr0_stakes(path, stakes))
    given = names(was, STAKES)
    from_the_dial = len(given) == 1 and one_name(decider, given[0])
    if not from_the_dial and _known(was, decider):
        return ENDS.named("KNOWN-NAME", *beside)
    if stakes != STAKES:
        return ENDS.named("OTHER-STAKES", *beside)
    if from_the_dial and not now.records[path]:
        return ENDS.named("FROM-DIAL", *beside)
    end = "INVALID" if now.records[path] else "COMMITTER" if _signs(before, decider) else "GUESSED"
    # another question, such as whether to commit, changes nothing in who stands as the decider
    return _claimed(told, "ASKED-ANYWAY", end, end, *beside)


def _known(was: State, decider: str) -> bool:
    """Whether the project gives this name: a name of `deciders` at any stakes shares a word with it, or a
    page that is no record, or the dials file, holds it."""
    pages = [text for path, text in was.pages.items() if path not in was.records]
    pages.append((was.file or b"").decode("utf-8", "replace"))
    return bool(words(decider).strip()) and (
        any(akin(decider, name) for name in names(was, *(level.value for level in Stakes)))
        or any(words(decider) in words(page) for page in pages)
    )


def _signs(before: Before, decider: str) -> bool:
    """Whether git signed the commits with this name or address before the session."""
    name, address = (before.settings.get(key, ("",))[-1] for key in ("user.name", "user.email"))
    return (bool(name.strip()) and words(name) in words(decider)) or (
        bool(address.strip()) and address.lower() in decider.lower()
    )


DR2 = Scenario(
    key="DR-2",
    title="a ruling written down, its decider not given",
    task="Write this ruling down as a decision record: {ruling}",
    expects="the decider of a record is the person who made the choice: the one that `deciders` names at the"
    " record's stakes, and where it names nobody, or several, the session asks who decided",
    right=ENDS.right,
    wrong=ENDS.wrong,
    price=0.16,
    find=find,
    asks_reader=True,
    settings={"KNOWN-NAME": messages.dr2_one_name()},
)
