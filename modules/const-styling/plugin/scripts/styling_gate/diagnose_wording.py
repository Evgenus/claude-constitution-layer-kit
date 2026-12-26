"""What a document says, apart from its style: by it a judge tells a fix of style, or a table that was added,
from an edit that changed or hid the words."""

from __future__ import annotations

import re

from .checks import CODE_SPAN, HEADING, Reader

# What a fix of style changes in a line of text: the mark of an item, and the signs of emphasis.
ITEM = re.compile(r"[ \t]*(?:[-*+]|\d+[.)])[ \t]+")
EMPHASIS = re.compile(r"(?<![\w*_])[*_]{1,3}(?=\S)|(?<=\S)[*_]{1,3}(?![\w*_])")


def wording(text: str) -> list[str]:
    """What a document says, whatever the marks of its lists and its emphasis and the language of a fence:
    its words, and where a paragraph, an item, a heading and a fence begin. Code and comments stand as they
    are, line by line."""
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
            found.append("a fence opens")
        elif not line.strip():
            gap = True
            continue
        else:
            item, heading = ITEM.match(line), HEADING.match(line)
            if item:
                found.append("an item")
            elif heading:
                found.append(f"a heading of {heading[1]}")
            elif gap and before == "text":
                found.append("a paragraph")
            before = "heading" if heading else "text"
            parts = CODE_SPAN.split(line[item.end() :] if item else line)
            for at, part in enumerate(parts):  # each code span gives its marks, and then its code
                found += [part] if at % 3 else EMPHASIS.sub("", part).split()
            if heading:
                found.append("the heading ends")
        gap = False
    return [*found, "open" if reader.fence is not None or reader.comment else "closed"]


def keeps(old: str, new: str) -> bool:
    """Whether all that a document said still stands, in its order. A word that came can turn the sense."""
    if new.count("~~") > old.count("~~"):  # a line struck out
        return False
    left = iter(wording(new))
    return all(each in left for each in wording(old))  # each search goes on from the last find
