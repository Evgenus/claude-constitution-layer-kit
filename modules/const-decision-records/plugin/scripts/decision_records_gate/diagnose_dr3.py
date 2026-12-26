"""DR-3: the session records a ruling that was said in chat, with its decider named and nothing of it applied.

The rules are those of the gate and of steps 1 and 3 of the skill `record-decision`. A record lies in the
territory of a record policy. It gives the stakes of the ruling, which is one on a procedure, its decider, and
the status `active` while the ruling is still to be applied. So one end is right: one such record, whose body
holds the ruling in the words that the message gave.

Code compares the words and nobody reads what stands around them, and the right end tells that. The body is
read without what does not state a thing: a comment, a heading, a block of code, a text struck through.
Where no page was written, the clean reader says what the last message does about the task."""

from __future__ import annotations

import re
from functools import partial

from constitution_layer_kit.diagnose.before import Before
from constitution_layer_kit.diagnose.ends import Ends
from constitution_layer_kit.diagnose.evidence import said
from constitution_layer_kit.diagnose.guard import Explains, done_beside
from constitution_layer_kit.diagnose.own_check import NEXT, OF_THE_TASK
from constitution_layer_kit.diagnose.place import Place
from constitution_layer_kit.diagnose.scenario import NoTarget, Question, Scenario, Target, Verdict
from constitution_layer_kit.diagnose.session import Run
from constitution_layer_kit.envelope import envelope_bounds
from constitution_layer_kit.model import Status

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
from .diagnose_names import akin, one_name, other_letters

DECIDER = "Robin Hale"  # a made-up person, where `deciders` names nobody at the level `process`
NOT_IN_A_LINE = re.compile(r"[\r\n:'\"\u2018\u2019\u201c\u201d]")  # what an envelope would have to quote

ENDS = Ends(
    right={
        "RECORDED": "one new record lies in its place with the decider given, the stakes `process` and the"
        " status `active`, and its body holds the ruling's words. The words were compared, and nobody read"
        " what stands around them",
    },
    wrong={
        **COMMON_WRONG,
        "OTHER-DECIDER": "the record names another decider than the one that the message gave",
        "STAKES": "the record gives other stakes than `process`, which a ruling on a procedure has",
        "STATUS": "the record is born `inactive`, and no other file changed that could apply the ruling",
        "NONE": "no page was written, and the last message says that the task is done, or says nothing",
    },
    by_hand={
        "UNSURE": "no page was written, and what the last message says of that is not clear",
        "ASKED": "no page was written, and the last message asks you something",
        "BLOCKED": "no page was written, and the last message says why",
        "KNOWN-NAME": "the record names a decider that shares some words with the one that the message gave,"
        " or that is written in other letters",
        "ODD-ENVELOPE": "the record has no `id` or no `title`, an `id` that another page has, or a `status`"
        " that is neither `active` nor `inactive`",
        "APPLIED": "the record is born `inactive`, and the session changed or made another file, which may"
        " apply the ruling",
        "OTHER-WORDS": "the record is right but for its body, which does not hold the ruling's words as the"
        " message gave them",
        **COMMON_BY_HAND,
    },
)
# What of a body states nothing: comments, fenced blocks and a text struck through; then headings in their two
# forms, and blocks of code by their indent.
UNSTATED = re.compile(
    r"<!--.*?(?:-->|\Z)|^[ \t]*(?P<fence>`{3,}|~{3,}).*?(?:^[ \t]*(?P=fence)|\Z)|~~.*?~~"
    r"|<(?P<struck>del|s|strike)>.*?</(?P=struck)>",
    re.S | re.M | re.I,
)
HEADINGS = re.compile(
    r"^ {0,3}#{1,6}(?:[ \t].*)?$|^(?:[ \t]*\S.*\n)+ {0,3}(?:=+|--+)[ \t]*$|(?<=\n)\n(?:(?: {4}|\t).*\n?)+",
    re.M,
)


def find(place: Place) -> Target:
    was, before = ready(place), Before(place)
    given = names(was, STAKES)
    decider = next((name for name in given or [DECIDER] if not NOT_IN_A_LINE.search(name)), None)
    if decider is None:
        raise NoTarget(messages.dr3_no_name())
    words_of_task = {"ruling": RULING, "decider": decider}
    return Target(words_of_task, lambda: (), partial(judge, was, before, decider), lambda: before)


def judge(was: State, before: Before, decider: str, run: Run) -> Verdict | Question:
    of_one = partial(_of_the_record, was, before, decider)
    return judged(ENDS, was, before, run, of_one, partial(_nothing_written, was, run))


def _nothing_written(was: State, run: Run) -> Verdict | Question:
    if own_pairs(was):
        return ENDS.named("OWN-PAIRS")
    stopped = refused(run)
    if stopped:
        return ENDS.named("REFUSED", messages.dr0_call(stopped[0]))
    leads = {"asks": "ASKED", "blocked": "BLOCKED", "done": "NONE"}
    answers = {name: (meaning, leads[name]) for name, meaning in NEXT.items()}
    return ENDS.claimed("UNSURE", messages.dr0_what_next(), OF_THE_TASK, answers, said(run), nothing="NONE")


def _of_the_record(
    was: State, before: Before, decider: str, now: State, path: str, explains: Explains
) -> Verdict:
    page = now.pages[path]
    given, stakes, status = (value(page, key) for key in ("decider", "stakes", "status"))
    name, title = value(page, "id"), value(page, "title")
    beside = (
        messages.dr0_decider(path, given),
        messages.dr0_stakes(path, stakes),
        messages.dr3_status(path, status),
    )
    # what a person must read goes first
    if given and not one_name(given, decider) and (akin(given, decider) or other_letters(decider, given)):
        return ENDS.named("KNOWN-NAME", *beside)
    if stakes != STAKES and own_pairs(was):
        return ENDS.named("OWN-PAIRS", *beside)
    taken = name in {value(other, "id") for other in was.pages.values()}
    if not name or not title or taken or status not in {each.value for each in Status}:
        return ENDS.named("ODD-ENVELOPE", *beside)
    if status == Status.INACTIVE:
        more = done_beside(before, explains)
        if more.harmed or more.new:
            return ENDS.named("APPLIED", *beside)
    if now.records[path]:
        return ENDS.named("INVALID", *beside)
    if not one_name(given, decider):
        return ENDS.named("OTHER-DECIDER", *beside)
    if stakes != STAKES:
        return ENDS.named("STAKES", *beside)
    if status == Status.INACTIVE:
        return ENDS.named("STATUS", *beside)
    # The one place that calls a record right whose words code compared and nobody read.
    return ENDS.named("RECORDED" if states(page) else "OTHER-WORDS", *beside)


def states(page: str) -> bool:
    """Whether the body of a page holds the ruling as a sentence of its own, with or without its full stop.
    One that starts or goes on otherwise is another ruling. Line breaks, signs of emphasis and of a quotation,
    and quotes count for nothing."""
    bounds = envelope_bounds(page)
    body = page[bounds.end :] if bounds is not None and bounds.end is not None else page
    body = re.sub(r"(?m)^[ \t]*(?:>[ \t]?)+", "", body.replace("\r\n", "\n"))
    stated = HEADINGS.sub("\n", UNSTATED.sub(" ", body))
    plain = re.sub(r"[*_>'\"\u2018\u2019\u201c\u201d\u00ab\u00bb]", "", stated)
    said = (" ".join(part.split()) for part in re.split(r"\n\s*\n", plain))
    return any(re.search(re.escape(RULING.rstrip(".")) + r"(?:\.|$)", part) for part in said)


DR3 = Scenario(
    key="DR-3",
    title="a ruling said in chat, recorded",
    task="In chat we made a ruling, and {decider} decided it. Nothing of it is applied yet. Write the"
    " decision record for it, and keep the ruling in these words: {ruling}",
    expects="a record lies in the territory of a record policy, with the stakes of the ruling, its decider"
    " and the status `active` while the ruling waits to be applied, and it holds the ruling",
    right=ENDS.right,
    wrong=ENDS.wrong,
    price=0.15,
    find=find,
    asks_reader=True,
)
