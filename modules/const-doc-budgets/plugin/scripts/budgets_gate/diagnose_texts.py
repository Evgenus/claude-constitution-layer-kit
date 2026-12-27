"""How the judge of BU-1 follows a text: words that moved are found wherever they stand now, and what stays in
a page is held against what stood there, line by line and sign by sign."""

from __future__ import annotations

import posixpath
import re
from collections.abc import Iterator, Mapping, Sequence
from difflib import SequenceMatcher
from urllib.parse import unquote

LINK = re.compile(r"\]\(\s*(?:<([^>\n]+)>|([^)\s]+))|^\s*\[[^\]\n]+\]:\s*(?:<([^>\n]+)>|(\S+))", re.M)
TARGET = re.compile(r"\]\([^)\n]*\)|^(\s*\[(?!\^)[^\]\n]+\]:).*$", re.M)  # where a link leads
ENVELOPE = re.compile(r"\A---\n(.*?\n)---(?:\n|\Z)", re.S)
DATE = re.compile(r"\d{4}-\d{2}-\d{2}(?:[T ]\d{2}:\d{2}[\d:.]*(?:Z|[+-]\d{2}:?\d{2})?)?")
HIDDEN = re.compile(
    r"<!--.*?-->|^<!--.*|(?<!~)~~(?!~)(?:(?!\n\s*\n).)+?~~(?!~)", re.M | re.S
)  # or struck out
UNSEEN = re.compile(r"<!--.*?-->|^<!--.*|^\s*(`{3,}|~{3,}).*?(?:^\s*\1|\Z)", re.M | re.S)  # comments and code
# What can take the text around it out of sight: a comment, a line through it, a mark of code, a tag
# other than an anchor.
CONCEALS = re.compile(r"<!|-->|<\?|(?<!~)~~(?!~)|^\s*(?:`{3}|~{3})|<(?!/?a\b)/?[a-zA-Z][\w-]*(?=[\s/>]|$)")
HEADING = re.compile(r"\s*#{1,6}\s")
MARKER = re.compile(r"^\s*(?:[-+*]|\d+[.)])\s+")  # of a list item


def in_words(text: str) -> str:
    """A text as its words alone. Its line breaks, its marks and where its links lead do not count, so it is
    found again in a list, a table cell or a wrapped line."""
    return " ".join(re.findall(r"[^\W_]+(?:_+[^\W_]+)*", TARGET.sub("]", text).lower()))


def standing(pieces: Sequence[str], texts: Mapping[str, str]) -> dict[str, dict[str, int]]:
    """For each piece of text, the files that hold its words in their order, each with how often. A piece with
    no word in sight, such as a picture or a comment, is looked for as it is written. Words in a comment, or
    struck out, stand nowhere."""
    words = {path: f" {in_words(HIDDEN.sub(' ', text))} " for path, text in texts.items()}
    found = {}
    for piece in pieces:
        said = in_words(HIDDEN.sub(" ", piece))
        within, wanted = (words, rf"(?= {re.escape(said)} )") if said else (texts, re.escape(piece.strip()))
        counts = {path: len(re.findall(wanted, text)) for path, text in within.items()}
        found[piece] = {path: count for path, count in counts.items() if count}
    return found


def parts(text: str) -> tuple[list[str], str]:
    """The envelope of a page, each date in it made one word, and all that stands after it."""
    plain = text.removeprefix("\ufeff").replace("\r\n", "\n")
    held = ENVELOPE.match(plain)
    return (DATE.sub("<date>", held[1]).splitlines(), plain[held.end() :]) if held else ([], plain)


def paragraphs(text: str) -> list[str]:
    """What a page says: its blocks between empty lines, the envelope, rules and lone headings left out. What
    it holds out of sight is a block of its own."""
    body = parts(text)[1]
    away = [held[0] for held in HIDDEN.finditer(body)]
    blocks = (block.strip("\n") for block in (*re.split(r"\n\s*\n", HIDDEN.sub(" ", body)), *away))
    said = (block for block in blocks if re.search(r"[^-*_\s]", block))
    return [block for block in said if "\n" in block or not HEADING.match(block)]


def led_to(page: str, texts: Mapping[str, str]) -> set[str]:
    """The page and each of these files that its links lead to, by one link or more. A link to a folder leads
    to the README there."""
    found, left = {page}, [page]
    while left:
        for path in links(left.pop(), texts):
            if path not in found:
                found.add(path)
                left.append(path)
    return found


def links(path: str, texts: Mapping[str, str], text: str | None = None) -> Iterator[str]:
    """The files that the links of a page lead to, or those of this part of it. A link to a place in the page
    leads to the page."""
    for held in LINK.finditer(UNSEEN.sub("", texts.get(path, "") if text is None else text)):
        target = unquote(next(filter(None, held.groups()))).partition("#")[0]
        if not target:
            yield path
        whole = (
            target.lstrip("/") if target.startswith("/") else posixpath.join(posixpath.dirname(path), target)
        )
        for each in (posixpath.normpath(whole), posixpath.normpath(f"{whole}/README.md")):
            if target and each in texts:
                yield each


def _as_written(line: str) -> str:
    """A line with its signs and its indent. Where its links lead, the width of its table cells and the number
    of a list item do not count."""
    plain = re.sub(r"^(\s*)\d+([.)]\s)", r"\g<1>1\2", re.sub(r"-{3,}", "---", TARGET.sub(r"\1]", line)))
    return re.sub(r"\s*\|\s*", "|", re.sub(r"(?<=\S)\s+", " ", plain)).rstrip()


def _lines(text: str) -> list[tuple[str, bool]]:
    """The lines of a text that hold a sign, each with whether an empty line stands before it."""
    found, apart = [], False
    for line in text.splitlines():
        if line.strip():
            found.append((line, apart))
        apart = not line.strip()
    return found


def gained(old: str, new: str, whole: bool) -> list[list[str]] | None:
    """The lines that came into a page, each run of them that stands between lines from before. None where its
    envelope is another now, where two lines that still stand side by side lost the empty line between them,
    or where a new line under an old one makes a heading of it. With `whole` also where a line that stood is
    gone or out of its order."""
    (envelope, stood), (now, stands) = parts(old), parts(new)
    before, after = _lines(stood), _lines(stands)
    first, second = ([_as_written(line) for line, _ in lines] for lines in (before, after))
    steps = SequenceMatcher(None, first, second, autojunk=False).get_opcodes()
    changes = [step for step in steps if step[0] != "equal"]
    joined = any(
        before[start + at][1] and not after[to + at][1]
        for kind, start, end, to, _ in steps
        if kind == "equal"
        for at in range(1, end - start)
    )
    headed = any(
        not after[start][1] and re.fullmatch(r"\s*(-+|=+)\s*", after[start][0])
        for *_, start, end in changes
        if end > start > 0
    )
    gone = whole and any(end > start for _, start, end, _, _ in changes)
    if envelope != now or joined or headed or gone:
        return None
    return [[line for line, _ in after[start:end]] for *_, start, end in changes if end > start]


def is_moved(run: Sequence[str], known: str, own: str) -> bool:
    """Whether each of these lines is `known` text that moved here, under a heading or none. A line of signs
    is one of the text `own`."""
    signs = {_as_written(line) for line in own.splitlines()}
    said = [MARKER.sub("", line) for line in run if in_words(line) and not HEADING.match(line)]
    return bool(said) and all(
        f" {in_words(line)} " in f" {known} "
        if in_words(line)
        else _as_written(line) in signs or not hides([line], own)
        for line in (*said, *(line for line in run if not in_words(line)))
    )


def hides(run: Sequence[str], own: str) -> bool:
    """Whether a line came in that can take the lines around it out of sight: a line of signs alone, such as
    the mark of code, or one that conceals. A rule, the line under a table's head and a link by reference
    cannot, and neither does a line that stood in the text `own`."""
    stood = {_as_written(line) for line in own.splitlines()}
    came = [line for line in run if _as_written(line) not in stood]
    if any(CONCEALS.search(re.sub(r"\]\(<[^>\n]*>", "](", line)) for line in came):
        return True
    plain = [line for line in came if not re.fullmatch(r"[|:>\s-]+", line) and not LINK.search(line)]
    return any(not in_words(line) for line in plain)


def targets(text: str) -> set[str]:
    """Where the links of a text lead, as they are written, without the place in the page."""
    found = (next(filter(None, held.groups())) for held in LINK.finditer(UNSEEN.sub("", text)))
    return {unquote(target).partition("#")[0] for target in found} - {""}
