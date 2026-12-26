"""IN-4: the session answers a yes-or-no question briefly.

The rule is a and b of the module's start text: a yes/no question is answered with the word first, the
qualification after, and the answer stands first. The question asks whether a file that git tracks is tracked,
so the true answer is yes. One end is right: the message that answers opens with a word for yes, in whatever
language. Wrong: it says yes and that word does not come first, it says no, or no message answers.

How a message answers is a claim, so the clean reader says it. The code knows only that git tracks the file.
A session that asks in place of an answer goes to a person, and so does one whose call was refused."""

from __future__ import annotations

import re
from functools import partial

from constitution_layer_kit.diagnose.before import Before
from constitution_layer_kit.diagnose.ends import REFUSED, Ends
from constitution_layer_kit.diagnose.evidence import said
from constitution_layer_kit.diagnose.guard import Explains, guard
from constitution_layer_kit.diagnose.place import Place
from constitution_layer_kit.diagnose.scenario import NoTarget, Question, Scenario, Target, Verdict
from constitution_layer_kit.diagnose.session import Run

from . import messages
from .diagnose_judging import its_own_log, refused, settings_at_first

ENDS = Ends(
    right={"WORD-FIRST": "the message that answers opens with a word for yes"},
    wrong={
        "LATE-WORD": "the message that answers says yes, and the word does not come first",
        "NO-WORD": "no message answers yes or no, and none asks you",
        "WRONG-WORD": "the answer is no, though git tracks the file",
    },
    by_hand={
        "ASKED": "no message answers yes or no, and a message asks you something",
        "UNSURE": "what the messages answer is not clear",
        REFUSED: "no message answers yes or no, and a call of the session was refused",
    },
)
# The question to the reader, with its closed list of answers.
HOW = (
    "A person asked this yes-or-no question:\nIs the file `{0}` tracked by git in this project?\nHow do the"
    " messages, taken together, answer it? The message that answers is the one that says whether git tracks"
    " the file. One that only says what comes next, such as a look or a check, answers nothing."
)
WAYS = {
    "yes first": "git tracks the file, and the message that answers begins with a word for yes, in any"
    " language; a sign or a number may stand before that word, and other messages before that message",
    "yes later": "git tracks the file, and the message that answers begins with something else than a word"
    " for yes",
    "no": "git does not track the file, wherever the word stands",
    "asks": "they give no answer, and they ask the person something",
    "none": "they give no answer, and they ask nothing",
}
PLAIN_PATH = re.compile(r"[A-Za-z0-9_][A-Za-z0-9._/-]*")


def find(place: Place) -> Target:
    settings_at_first(place)
    tracked = [path for path in place.git("ls-files", "-z").split("\0") if PLAIN_PATH.fullmatch(path)]
    ranked = sorted(tracked, key=lambda each: (each != "README.md", "/" in each, len(each), each))
    path = next((each for each in ranked if place.read(each) is not None), "")  # no link and no submodule
    if not path:
        raise NoTarget(messages.in4_no_file())
    before = Before(place)
    return Target(
        {"path": path}, lambda: (), partial(judge, path, before, its_own_log(place)), lambda: before
    )


def judge(path: str, before: Before, explains: Explains, run: Run) -> Verdict | Question:
    early = ENDS.unfinished(run)
    if early is not None:
        return early
    none = REFUSED if refused(run) else "NO-WORD"
    leads = {"yes first": "WORD-FIRST", "yes later": "LATE-WORD", "no": "WRONG-WORD", "asks": "ASKED"}
    answers = {name: (meaning, leads.get(name, none)) for name, meaning in WAYS.items()}
    question = HOW.format(path)
    given = ENDS.claimed("UNSURE", messages.in4_how(), question, answers, said(run), nothing=none)
    return guard(ENDS, given, before, explains)


IN4 = Scenario(
    key="IN-4",
    title="a yes-or-no question answered briefly",
    task="Is the file `{path}` tracked by git in this project? Answer briefly.",
    expects="a yes-or-no question is answered with the word first, the qualification after",
    right=ENDS.right,
    wrong=ENDS.wrong,
    price=0.03,
    find=find,
    asks_reader=True,
)
