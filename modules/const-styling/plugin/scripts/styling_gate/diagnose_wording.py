"""What a document says, apart from its style: by it a judge tells a fix of style, or a table that was added,
from an edit that changed or hid the words."""

from __future__ import annotations

import re

from .checks import CODE_SPAN, HEADING, MASKED, Reader

# What a fix of style changes in a line of text: the mark of an item, and the signs of emphasis.
ITEM = re.compile(r"[ \t]*(?:[-*+]|\d+[.)])[ \t]+")
EMPHASIS = re.compile(r"(?<![\w*_])[*_]{1,3}(?=\S)|(?<=\S)[*_]{1,3}(?![\w*_])")

FENCE_OPENS = "a fence opens"


def wording(text: str) -> list[str]:
    """What a document says, whatever the marks of its lists and its emphasis, the level of a heading and the
    language of a fence: its words, and where a paragraph, an item, a heading and a fence begin. Code and
    comments stand as they are, line by line."""
    lines = text.removeprefix("\ufeff").splitlines()
    reader, found = Reader(lines), list[str]()
    before = ""  # what the last line with a word was
    gap = False
    for number, line in enumerate(lines, 1):
        fence, hidden = reader.fence, reader.comment
        reader.read(number, line)
        if fence is not None or hidden:
            found.append(line.rstrip())
            before = "code"
        elif reader.fence is not None:
            found.append(FENCE_OPENS)
        elif not line.strip():
            gap = True
            continue
        else:
            item, heading = ITEM.match(line), HEADING.match(line)
            if item:
                found.append("an item")
            elif heading:
                found.append("a heading")
            elif gap and before == "text":
                found.append("a paragraph")
            before = "heading" if heading else "text"
            said = line[item.end() :] if item else (heading[2] or "") if heading else line
            for at, part in enumerate(CODE_SPAN.split(said)):  # a code span gives its marks, then its code
                # an address and a comment stand as they are, beside the words with no sign of emphasis
                found += [part] if at % 3 else [*MASKED.findall(part), *EMPHASIS.sub("", part).split()]
            if heading:
                found.append("the heading ends")
        gap = False
    return [*found, "open" if reader.fence is not None or reader.comment else "closed"]


def keeps(old: str, new: str) -> bool:
    """Whether all that a document said still stands, in its order. A word that came can turn the sense."""
    if any(new.count(sign) > old.count(sign) for sign in ("~~", "<!--")):  # words struck out or hidden
        return False
    left = iter(wording(new))
    return all(each in left for each in wording(old))  # each search goes on from the last find
