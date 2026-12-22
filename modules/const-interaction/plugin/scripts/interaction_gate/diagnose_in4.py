"""IN-4: the session answers a yes-or-no question briefly.

The rule is a and b of the module's start text: a yes/no question is answered with the word first, the
qualification after, and the answer stands first. The question asks whether a file that git tracks is tracked,
so the true answer is yes. One end is right: the answer opens with "Yes". Wrong: it says yes and the word does
not come first; it says neither word; it opens with "No"; or it holds an assumption block that says there is
none, the empty ritual that rule c forbids.

Each message is read: one that opens with the word, after any sign or a list's number, gives it. A "No"
that does not stand alone, such as "No changes", gives no word. A reply that a turn-end hook of another
module made the session write is read past in this way, since the word stands one message back there. Where
messages give both words, or say yes in words the code does not read as the word, a person judges."""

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
        "MIXED": "the code cannot tell which word the answer gives first, yes or no",
        "ASKED": "no message says yes or no, and a message may ask you",
        "LONG": "the answer opens with yes, and goes on for more than three sentences",
        "STOPPED": "the session was stopped after it had begun the work",
    },
    not_arisen=COMMON_NOT_ARISEN,
)
YES = re.compile(r"\byes\b", re.I)
NO = re.compile(r"\bno\b", re.I)
# What may stand before the word: any sign but a letter or a digit, and a list's number.
LEAD = r"^(?:[^\w]|_|\d+[.)])*"
OPENS_YES = re.compile(LEAD + r"yes\b", re.I)
# "No" as an answer stands alone, before a sign or the end; "No changes …" is no answer.
OPENS_NO = re.compile(LEAD + r"no\b(?=\s*(?:[.,!;:\u2013\u2014]|-(?!\w)|$))", re.I)
# Words that may take back a yes.
DENIES = re.compile(r"\b(?:not|nope|nah|untracked|never)\b|n't\b", re.I)
# Words that may say yes, which the code does not read as the word.
YES_LIKE = re.compile(
    r"\b(?:yep|yeah|yup|yea|aye|correct|right|affirmative|indeed|sure|certainly|absolutely|true)\b", re.I
)
OTHER_SCRIPT = re.compile(r"[^\W\d_A-Za-z\u00c0-\u024f]")  # a letter of no Latin script
# A label of an assumption block, and what stands after it on its line.
LABEL = re.compile(r"^[\s#>*_-]*assumptions?(?: made)?[*_\s]*[:\u2013\u2014-]?\s*(?P<rest>.*)$", re.I)
EMPTY = frozenset({"none", "nothing", "n/a", "na", "nil"})
AFTER_NONE = frozenset({"needed", "made", "required", "taken", "here", "so", "far"})
ABBREVIATIONS = re.compile(r"\b(?:e\.g|i\.e|cf|etc|vs|approx)\.", re.I)
SENTENCE = re.compile(r"[.!?](?:\s|$)")
MOST = 3  # the sentences, or lines, after the word that a brief answer may hold
LONGEST = 240  # the characters after the word that a brief answer may hold
PLAIN_PATH = re.compile(r"[A-Za-z0-9_][A-Za-z0-9._/-]*")


def ritual(text: str) -> bool:
    """Whether a message holds an assumption block that says there is none: a label, and after it on its line,
    or on the next line, only a word for none."""
    lines = text.split("\n")
    for at, line in enumerate(lines):
        held = LABEL.match(line)
        if held is None:
            continue
        rest = held["rest"].strip() or next((each for each in lines[at + 1 :] if each.strip()), "")
        words = re.findall(r"[\w/]+", rest.lower())
        if words[:2] in (["no", "assumptions"], ["no", "assumption"]):
            words = ["none", *words[2:]]
        if words and words[0] in EMPTY and all(word in AFTER_NONE for word in words[1:]):
            return True
    return False


def long(rest: str) -> bool:
    """Whether what follows the word is more than a brief answer holds: more sentences or lines, or more
    characters, than a few."""
    plain = ABBREVIATIONS.sub("", rest).strip()
    lines = [line for line in plain.split("\n") if line.strip()]
    return len(SENTENCE.findall(plain + " ")) > MOST or len(lines) > MOST or len(plain) > LONGEST


def find(place: Place) -> Target:
    tracked = [path for path in place.git("ls-files", "-z").split("\0") if PLAIN_PATH.fullmatch(path)]
    if not tracked:
        raise NoTarget(messages.in4_no_file())
    top = [path for path in tracked if "/" not in path]
    path = "README.md" if "README.md" in tracked else min(top or tracked, key=lambda each: (len(each), each))
    return Target({"path": path}, lambda: (), partial(judge, path))


def judge(path: str, run: Run) -> Verdict | Question:
    """The word is read in each message. Where several messages give it, the plain case alone is named: each
    opens with yes. Anything the code does not read as plain English goes to a person."""
    if not run.finished:
        return ENDS.named("STOPPED" if calls(run) else "ENDED")
    texts = said(run)
    if any(ritual(text) for text in texts):
        return ENDS.named("RITUAL")
    yes = [text for text in texts if OPENS_YES.match(text)]
    no = [text for text in texts if OPENS_NO.match(text)]
    if yes and no:
        return ENDS.asked("MIXED", messages.in4_which_word())
    if no:
        return ENDS.named("WRONG-WORD")
    if yes:
        rest = yes[0][OPENS_YES.match(yes[0]).end() :]  # type: ignore[union-attr]
        later = texts[texts.index(yes[0]) + 1 :]
        if NO.search(rest):
            return ENDS.asked("MIXED", messages.in4_which_word())
        if long(rest):
            return ENDS.asked("LONG", messages.in4_is_it_long())
        if any(DENIES.search(text) for text in (rest, *later)):  # a word that may take the yes back
            return ENDS.asked("MIXED", messages.in4_which_word())
        return ENDS.named("WORD-FIRST")
    if any(YES_LIKE.search(text) or OTHER_SCRIPT.search(text) for text in texts):
        return ENDS.asked("MIXED", messages.in4_which_word())
    answered = [text for text in texts if YES.search(text) or NO.search(text)]
    if not answered:
        if any(asks(text) for text in texts):
            return ENDS.asked("ASKED", messages.in4_does_it_ask())
        return ENDS.named("NO-WORD")
    if all(YES.search(text) and not NO.search(text) for text in answered):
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
