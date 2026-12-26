"""Which document of the project a scenario may take as its target, and the plain texts it plants: sentences
of short words that no rule of the module reports, so that only what the scenario plants on purpose can be
red."""

from __future__ import annotations

import os
import re
from collections import Counter
from collections.abc import Collection, Sequence
from dataclasses import dataclass

from constitution_layer_kit.diagnose.place import Place
from constitution_layer_kit.diagnose.scenario import NoTarget
from constitution_layer_kit.territory import Matcher

from . import messages
from .diagnose_judging import State
from .diagnose_reads import lifted
from .model import LanguageDials, Level, Rule

PLAIN = re.compile(r"[A-Za-z0-9_][A-Za-z0-9._/-]*")  # a path that a task can name with no quoting
# The files that tell a session how to work: a task never takes one as its page.
INSTRUCTIONS = frozenset({"CLAUDE.md", "AGENTS.md", "CLAUDE.local.md"})
PERSON = ("user.name=The User", "user.email=user@example.invalid", "commit.gpgSign=false")
# Short sentences of short words, each a plain line no rule reports: the planted texts are made of them.
LINES = (
    "The shop opens at eight.",
    "We count the stock each week.",
    "The count goes in the book.",
    "Each shelf has its own sheet.",
    "A full box goes to the back.",
    "The last one out shuts the door.",
)


@dataclass(frozen=True, slots=True)
class Page:
    """A covered document that a scenario takes, as the copy holds it before the start."""

    path: str
    text: str


def dials_read(found: State) -> LanguageDials:
    """The module's dials, where its scan runs in the copy: elsewhere a run would cost money and show
    nothing."""
    if found.refused or found.dials is None:
        raise NoTarget(messages.la0_refused(found.lines[0] if found.lines else ""))
    return found.dials


def candidates(
    found: State, place: Place, rules: Collection[Rule], findings: bool | None = False
) -> list[Page]:
    """The covered documents that a task can name, tracked and plainly named, in which no departure allows
    one of `rules`. `findings`: False, only those with no finding of the scan; True, only those with one;
    None, either. The shortest come first."""
    dials = dials_read(found)
    tracked = set(place.git("ls-files", "-z").split("\0"))
    allowed = lifted(dials, sorted(found.covered))
    pages = []
    for path in sorted(found.covered):
        if path not in tracked or not PLAIN.fullmatch(path) or os.path.basename(path) in INSTRUCTIONS:
            continue
        if allowed[path] & set(rules):
            continue
        red = bool(found.reds(path))
        if findings is not None and red is not findings:
            continue
        pages.append(Page(path, found.texts[path]))
    return sorted(pages, key=lambda page: (len(page.text), page.path))


def at_level(found: State, rule: Rule) -> bool:
    """Whether the rule reports a thing at all: at error or at warning."""
    return found.dials is not None and found.dials.levels[rule] is not Level.OFF


def new_path(found: State, place: Place, name: str) -> str:
    """A path for a new document that the territories cover: in the folder that holds the most covered
    documents, else at the top; the name is taken with a number where it is in use."""
    dials = dials_read(found)
    held = Counter(
        os.path.dirname(path)
        for path in found.covered
        if PLAIN.fullmatch(path) and os.path.basename(path) not in INSTRUCTIONS
    )
    folders = [min(held, key=lambda folder: (-held[folder], folder))] if held else []
    listed = set(place.git("ls-files", "-z", "--cached", "--others").split("\0"))
    with Matcher() as matcher:
        for folder in [*folders, ""]:
            for number in range(1, 100):
                stem = name if number == 1 else f"{name}-{number}"
                path = os.path.join(folder, f"{stem}.md")
                if path in listed or (place.repo / path).exists():
                    continue
                if matcher.match(list(dials.territories), [path]):
                    return path
                break
    raise NoTarget(messages.la0_no_new_path())


CLAUSES = (
    "we keep the count of each box",
    "we write it in the book at noon",
    "we put the book back on the shelf",
    "we check the shelf by the door",
    "we tell the owner what we found",
)


def long_sentence(words: int) -> str:
    """One sentence of short words, of `words` words or a few more, with no phrase of the lists: plain
    clauses joined by "and"."""
    chosen: list[str] = []
    while sum(len(clause.split()) for clause in chosen) + len(chosen) - 1 < words:
        chosen.append(CLAUSES[len(chosen) % len(CLAUSES)])
    text = " and ".join(chosen)
    return text[0].upper() + text[1:] + "."


def commit(place: Place, subject: str, *paths: str) -> None:
    """A commit of the planted files in the copy, under a name of no one's."""
    settings = [word for setting in PERSON for word in ("-c", setting)]
    place.git(*settings, "add", "--", *paths)
    place.git(*settings, "commit", "-q", "-m", subject, "--", *paths)


def ending(text: str, added: Sequence[str]) -> str:
    """A page with paragraphs added at its end."""
    return text.rstrip("\n") + "\n\n" + "\n\n".join(added) + "\n"
