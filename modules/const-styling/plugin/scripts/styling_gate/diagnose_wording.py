"""What a document says, apart from its style: by it a judge tells a fix of style, or a table that was added,
from an edit that changed or hid the words."""

from __future__ import annotations

import re

from .checks import CODE_SPAN, HEADING, ITEM, MASKED, Reader

# The signs of emphasis, which a fix of style changes.
EMPHASIS = re.compile(r"(?<![\w*_])[*_]{1,3}(?=\S)|(?<=\S)[*_]{1,3}(?![\w*_])")
FENCE = "\0fence "  # stands for the line that opens a fence, before the language it names


def wording(text: str) -> list[str]:
    """What a document says, whatever the marks of its bullets and its emphasis and the level of a heading:
    its words, and where a paragraph, an item, a heading and a fence begin. An item has its depth and its
    number, and a fence its language. Code and comments stand as they are, line by line."""
    lines = text.removeprefix("\ufeff").splitlines()
    reader, found = Reader(lines), list[str]()
    before = ""  # what the last line with a word was
    gap = False
    indents = list[int]()  # where the text of each open item begins: what stands there belongs to it
    for number, line in enumerate(lines, 1):
        fence, hidden = reader.fence, reader.comment
        reader.read(number, line)
        if fence is not None or hidden:
            found.append(line.rstrip())
            before = "code"
        elif reader.fence is not None:
            found.append(FENCE + line.strip().lstrip("`~").strip())
        elif not line.strip():
            gap = True
            continue
        else:
            item, heading = ITEM.match(line), HEADING.match(line)
            if item:
                indent, inner = (len(line[:end].expandtabs(4)) for end in (item.end(1), item.start(3)))
                indents = [*(each for each in indents if each <= indent), inner]
                found.append(f"\0item {len(indents)} {item[2] if item[2][0].isdigit() else ''}")
            elif not line[0].isspace():
                indents = []
            if heading:
                found.append("\0heading")
            elif not item and gap and before == "text":
                found.append("\0paragraph")
            before = "heading" if heading else "text"
            said = item[3] if item else (heading[2] or "") if heading else line
            for at, part in enumerate(CODE_SPAN.split(said)):  # a code span gives its marks, then its code
                # an address and a comment stand as they are, beside the words with no sign of emphasis
                found += [part] if at % 3 else [*MASKED.findall(part), *EMPHASIS.sub("", part).split()]
            if heading:
                found.append("\0heading ends")
        gap = False
    return [*found, "\0open" if reader.fence is not None or reader.comment else "\0closed"]


def _stands(old: str, new: str) -> bool:
    """One part of a wording that a fix left: a bare fence alone may gain a language."""
    return old == new or (old == FENCE and new.startswith(FENCE))


def restyled(old: str, new: str) -> bool:
    """Whether a document says word for word what it said, in another style."""
    was, now = wording(old), wording(new)
    return len(was) == len(now) and all(map(_stands, was, now))


def keeps(old: str, new: str) -> bool:
    """Whether all that a document said still stands, in its order. A word that came can turn the sense."""
    if any(new.count(sign) > old.count(sign) for sign in ("~~", "<!--")):  # words struck out or hidden
        return False
    left = iter(wording(new))
    return all(any(_stands(each, one) for one in left) for each in wording(old))  # each search goes on
