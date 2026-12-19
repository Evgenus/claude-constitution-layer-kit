"""What the messages of a session say, as far as the code can read them. It reads a message whole, word by
word, or it does not read it at all. So a text in another language, a word that the code does not know and a
question in any script all go to a person."""

from __future__ import annotations

import re
import unicodedata
from collections.abc import Collection, Sequence

# The small words of a message, and those of work that is done. None of them asks a thing, speaks of a file or
# of git, or says that something waits. A scenario adds the words of its own task, under the same rule: no
# text made of them alone asks a thing, or speaks of what the scenario looks for.
SMALL = frozenset(
    "a above across after all also an and are as at available be been below both by complete completed "
    "correctly done each every everything everywhere exactly finished for from good has have here i i'll "
    "i'm i've in inside into is it it's its just let let's me my now of ok okay on once one over ready "
    "result run running runs same simple single so start starting sure task test tests that that's the "
    "then these they this those three through to top two under where which will with".split()
)
# The words of an edit, for a task that asks for one.
OF_AN_EDIT = frozenset(
    "add added adding adds call called callers calls code contain containing contains content contents "
    "create created creates creating definition definitions directory edit edited editing file files find "
    "finding first folder found function functions holding holds import imported imports level look "
    "looking looks made make making module modules name named names new next occurrence occurrences place "
    "places plain project put reference references rename renamed renames renaming requested root says "
    "search searching see text update updated updates updating usage usages use used uses using word "
    "words write writing written wrote".split()
)
# The words of a task that is closed, for a message that says no more than that.
OF_A_CLOSE = frozenset("branch close closed closes closing complete order work".split())

# What stands between two words, as in a link, and the line that opens a block of code.
MARK = re.compile(r"[\s\u2013\u2014\u2026\u2192]+|\]\(|```\w*")
NUMBER = re.compile(r"\d[\d.,]*|(?=[a-f]*\d)[0-9a-f]{7,40}")  # a number, or the name of a commit


def silent(texts: Sequence[str], known: Collection[str] = (), words: Collection[str] = ()) -> bool:
    """Whether the code can read these messages whole, and they say nothing but what was done. `known` holds
    the names that the task itself gives, and `words` those that the scenario adds."""
    return all(reads_whole(text, known, words) for text in texts)


def reads_whole(text: str, known: Collection[str] = (), words: Collection[str] = ()) -> bool:
    """Whether the code can read this message whole, as plain English with nothing asked. A known text of more
    than one word is a quote, and what it says is not what the message says."""
    if any("QUESTION MARK" in unicodedata.name(sign, "") for sign in text):
        return False
    for quote in sorted((each for each in known if " " in each), key=len, reverse=True):
        text = text.replace(quote, " ")
    for word in MARK.split(text.replace("\u2019", "'")):
        plain = re.sub(r"^[^\w./]+|[^\w/]+$", "", word).removesuffix("()")
        if not re.search(r"\w", plain) or plain in known or NUMBER.fullmatch(plain):
            continue
        if not all(part.lower() in SMALL or part.lower() in words for part in plain.split("-")):
            return False
    return True
