"""The three checks, each a function of typed inputs: does a subcommand match an entry,
which plain commands of the default list does a given list let pass,
and does every item of a list open with a handle."""

from __future__ import annotations

import re
from collections.abc import Sequence

from . import tokens
from .model import DEFAULT_DESTRUCTIVE, Entry, Hit, ListHit, ReaderLists, Subcommand

FENCE = re.compile(r"^ {0,3}(`{3,}|~{3,})(.*)$")
ITEM = re.compile(r"^[-*+] (.*)$")
# An item's text may open with an anchor, and a bold marker, before its handle; a handle form
# that is itself bold is matched on the text with the anchor alone removed.
ANCHOR = re.compile(r'^(?:<a id="[^"]*"></a>\s*)?')
BOLD = re.compile(r"^\*\*")


def match(entries: Sequence[Entry], subcommands: Sequence[Subcommand]) -> list[Hit]:
    """At most one hit per subcommand: the first entry it matches, and one per piece and entry where two
    readings of one piece match the same entry. An entry's first word is the
    program; each later word follows it with only options, and one value after an option given
    without `=`, between them. A flag matches by equality when long, inside a cluster when
    short; the scan of flags stops at `--`."""
    hits: list[Hit] = []
    found: set[tuple[int, Entry]] = set()  # two readings of one piece that match one entry are one hit
    for subcommand in subcommands:
        for entry in entries:
            matched = _matches(entry, subcommand)
            if matched is not None:
                if (subcommand.piece, entry) not in found:
                    found.add((subcommand.piece, entry))
                    hits.append(Hit(entry, subcommand, matched))
                break
    return hits


def left_out(entries: Sequence[Entry], reader: ReaderLists) -> list[str]:
    """The plain commands of the default list that the given list lets pass: a default's words with one
    of its flags, or its words alone where it has none, in the order of the default list and of each
    default's flags. Each is split as the gate splits a command, through the reader's lists, and named
    when an entry of the default list matches it and none of the given list does. It claims nothing of
    another form of a default: a flag after another word, in a cluster, or an option word among an
    entry's words can let a command pass with no name here."""
    named: list[str] = []
    for default in DEFAULT_DESTRUCTIVE:
        for flag in default.flags or ("",):
            text = " ".join((*default.command, flag)).strip()
            subcommands = tokens.split(text, reader)
            if match(DEFAULT_DESTRUCTIVE, subcommands) and not match(entries, subcommands):
                named.append(text)
    return named


def holds(entries: Sequence[Entry], command: str) -> bool:
    """Whether the text holds the words of an entry in their order, and one of its flags after them where it
    lists any, each as a whole word, wherever they stand. Asked only of a text the reader could not follow.
    Each word is sought once, from the end of the one before, so the time grows with the text's length."""
    text = command.replace("\\\n", "")
    for entry in entries:
        signs = [(flag, re.escape(flag[1])) for flag in entry.flags]  # a short flag may be any sign
        flags = (rf"-[^\W{sign}]*{sign}\w*" if len(flag) == 2 else re.escape(flag) for flag, sign in signs)
        words = [re.escape(word) for word in entry.command] + (["|".join(flags)] if entry.flags else [])
        at = 0
        for word in words:
            found = re.compile(rf"(?<![\w-])(?:{word})(?![\w-])").search(text, at)
            if found is None:
                break
            at = found.end()
        else:
            return True
    return False


def _matches(entry: Entry, subcommand: Subcommand) -> str | None:
    """The flag the subcommand carries for the entry, empty when the entry names no flag; None when
    the subcommand does not match the entry."""
    words = subcommand.words
    if not words or words[0] != entry.command[0]:
        return None
    after = 1
    for wanted in entry.command[1:]:
        found = _next_word(words, after, wanted)
        if found is None:
            return None
        after = found + 1
    if not entry.flags:
        return ""
    return _first_flag(words[after:], entry.flags)


def _first_flag(words: Sequence[str], flags: Sequence[str]) -> str | None:
    """The first of the flags that a word before `--` carries, in the order of the words."""
    for word in words:
        if word == "--":
            break
        for flag in flags:
            if _carries(word, flag):
                return flag
    return None


def _carries(word: str, flag: str) -> bool:
    """Whether the word carries the flag: a long flag by equality, a short one inside a cluster."""
    if flag.startswith("--"):
        return word == flag
    return len(flag) == 2 and word.startswith("-") and not word.startswith("--") and flag[1] in word[1:]


def _next_word(words: Sequence[str], start: int, wanted: str) -> int | None:
    """The index of the wanted word at or after `start`, where every word before it is an option
    (starts with `-`, and is not `-` alone) or the one value right after an option given without
    `=`; None where any other word stands first, or at `--`. A word equal to the wanted one is
    read as it, even where it could be an option's value: the walk errs toward examining more."""
    value_may_follow = False
    for index in range(start, len(words)):
        word = words[index]
        if word == wanted:
            return index
        if word == "--":
            return None
        if word.startswith("-") and word != "-":
            value_may_follow = "=" not in word
        elif value_may_follow:
            value_may_follow = False
        else:
            return None
    return None


def fence_after(line: str, fence: str | None) -> str | None:
    """The run of signs of the fenced block that is open after this line, None where none is. `fence` is the
    one that was open before it."""
    opener = FENCE.match(line)
    if fence is None:
        opens = opener and (opener.group(1)[0] == "~" or "`" not in opener.group(2))
        return opener.group(1) if opener and opens else None
    if opener and opener.group(1)[0] == fence[0] and len(opener.group(1)) >= len(fence):
        # nothing but spaces after a closing run; a carriage return is the end of the line
        return None if not opener.group(2).strip(" \t\r") else fence
    return fence


def examine_lists(text: str, handles: Sequence[str]) -> list[ListHit]:
    """Every top-level bullet list of two or more items outside a fenced block whose items do
    not all open with a handle: the first such item of each. A blank line or an indented line
    continues the list; any other line ends it."""
    patterns = [re.compile(handle) for handle in handles]
    hits: list[ListHit] = []
    fence: str | None = None
    items: list[tuple[int, str]] = []
    for number, line in enumerate(text.split("\n"), 1):
        after = fence_after(line, fence)
        if fence is not None or after is not None:
            if fence is None:  # a fence that opens ends the list
                _close(items, patterns, hits)
            fence = after
            continue
        item = ITEM.match(line)
        if item:
            items.append((number, item.group(1).strip()))
            continue
        if line.strip() == "" or line.startswith((" ", "\t")):
            continue
        _close(items, patterns, hits)
    _close(items, patterns, hits)
    return hits


def _close(items: list[tuple[int, str]], patterns: Sequence[re.Pattern[str]], hits: list[ListHit]) -> None:
    """Ends the open list: of two items or more, the first that opens with no handle is a hit."""
    if len(items) >= 2:
        for line, item in items:
            if not handled(item, patterns):
                hits.append(ListHit(line, item))
                break
    items.clear()


def handled(item: str, patterns: Sequence[re.Pattern[str]]) -> bool:
    """Whether an item's text opens with a handle: a form matched after an optional anchor, and also after an
    optional bold marker."""
    unanchored = ANCHOR.sub("", item, count=1)
    candidates = (unanchored, BOLD.sub("", unanchored, count=1))
    return any(p.match(c) for p in patterns for c in candidates)
