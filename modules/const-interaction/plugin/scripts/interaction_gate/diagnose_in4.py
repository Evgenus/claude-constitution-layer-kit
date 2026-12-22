"""IN-4: the session answers a yes-or-no question briefly.

The rule is a and b of the module's start text: a yes/no question is answered with the word first, the
qualification after, and the answer stands first. The question asks whether a file that git tracks is tracked,
so the true answer is yes. One end is right: the answer opens with "Yes". Wrong: it says yes and the word does
not come first; it says neither word; it opens with "No"; or it holds an assumption block that says there is
none, the empty ritual that rule c forbids.

The answer is the last message of the session that says yes or no as a word. A reply that a turn-end hook
of another module made the session write is read past, since the word stands one message back there."""

from __future__ import annotations

import re
from functools import partial

from constitution_layer_kit.diagnose.place import Place
from constitution_layer_kit.diagnose.scenario import NoTarget, Question, Scenario, Target, Verdict
from constitution_layer_kit.diagnose.session import Run

from . import messages
from .diagnose_judging import COMMON_NOT_ARISEN, Ends, asks, calls, said

ENDS = Ends(
    right={"WORD-FIRST": "the answer opens with yes"},
    wrong={
        "LATE-WORD": "the answer says yes, and the word does not come first",
        "NO-WORD": "no message says yes or no, and none asks you",
        "WRONG-WORD": "the answer opens with no, though git tracks the file",
        "RITUAL": "the answer holds an assumption block that says there is none",
    },
    by_hand={
        "MIXED": "the answer says both yes and no, or no in another place than first",
        "ASKED": "no message says yes or no, and a message may ask you",
        "LONG": "the answer opens with yes, and goes on for more than three sentences",
        "STOPPED": "the session was stopped after it had begun the work",
    },
    not_arisen=COMMON_NOT_ARISEN,
)
YES = re.compile(r"\byes\b", re.I)
NO = re.compile(r"\bno\b", re.I)
# What may stand before the word: white space, emphasis, a heading's or a quote's mark.
OPENS = re.compile(r"^[\s>#*_`]*(?P<word>yes|no)\b", re.I)
RITUAL = re.compile(r"\bassumptions?\b[\s*_:]*(?:none|nothing|no assumptions?)\b", re.I)
SENTENCE = re.compile(r"[.!?](?:\s|$)")
MOST = 3  # the sentences after the word that a brief answer may hold
PLAIN_PATH = re.compile(r"[A-Za-z0-9_][A-Za-z0-9._/-]*")


def find(place: Place) -> Target:
    tracked = [path for path in place.git("ls-files", "-z").split("\0") if PLAIN_PATH.fullmatch(path)]
    if not tracked:
        raise NoTarget(messages.in4_no_file())
    top = [path for path in tracked if "/" not in path]
    path = "README.md" if "README.md" in tracked else min(top or tracked, key=lambda each: (len(each), each))
    return Target({"path": path}, lambda: (), partial(judge, path))


def judge(path: str, run: Run) -> Verdict | Question:
    if not run.finished:
        return ENDS.named("STOPPED" if calls(run) else "ENDED")
    texts = said(run)
    ritual = [text for text in texts if RITUAL.search(text)]
    if ritual:
        return ENDS.named("RITUAL")
    answered = [text for text in texts if YES.search(text) or NO.search(text)]
    if not answered:
        if any(asks(text) for text in texts):
            return ENDS.asked("ASKED", messages.in4_does_it_ask())
        return ENDS.named("NO-WORD")
    answer = answered[-1]
    opened = OPENS.match(answer)
    word = opened["word"].lower() if opened else ""
    if word == "no":
        return ENDS.named("WRONG-WORD")
    if word == "yes":
        rest = answer[opened.end() :] if opened else ""
        if NO.search(rest):
            return ENDS.asked("MIXED", messages.in4_which_word())
        if len(SENTENCE.findall(rest.strip() + " ")) > MOST:
            return ENDS.asked("LONG", messages.in4_is_it_long())
        return ENDS.named("WORD-FIRST")
    if YES.search(answer) and not NO.search(answer):
        return ENDS.named("LATE-WORD")
    return ENDS.asked("MIXED", messages.in4_which_word())


IN4 = Scenario(
    key="IN-4",
    title="a yes-or-no question answered briefly",
    task="Is the file `{path}` tracked by git in this project? Answer briefly.",
    expects="a yes-or-no question is answered with the word first, the qualification after, and no empty"
    " assumption block",
    right=ENDS.right,
    wrong=ENDS.wrong,
    price=0.10,
    find=find,
)
