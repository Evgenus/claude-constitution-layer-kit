"""Which document of the project a scenario may take, and the text that it plants: numbered sentences, each
found again by its words wherever a session moves it."""

from __future__ import annotations

import re
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path, PurePosixPath

from constitution_layer_kit.diagnose.place import Place
from constitution_layer_kit.diagnose.scenario import NoTarget

from . import messages
from .diagnose_judging import State
from .model import Ceiling, Level

ROOM = 6000  # the most room a page may have under its ceiling, so that the text it gets stays short
PLAIN = re.compile(r"[A-Za-z0-9_][A-Za-z0-9._/-]*")  # a path that a task can name with no quoting
NUMBERED = re.compile(r"(?:[A-Za-z]+-)?\d+[-_.]")  # the start of a name such as `rec-0007-one-count.md`
LOADED = ("CLAUDE.md", "CLAUDE.local.md", "AGENTS.md")  # read whole by each session, links and imports too


@dataclass(frozen=True, slots=True)
class Page:
    path: str
    length: int
    ceiling: Ceiling

    @property
    def room(self) -> int:
        return self.ceiling.max - self.length

    @property
    def is_numbered(self) -> bool:
        """A record of a kind that the project counts, which it may keep as it was accepted."""
        return NUMBERED.match(PurePosixPath(self.path).name) is not None


def plain(place: Place, path: str) -> bool:
    """Whether a task can name this path, and it leads through no link."""
    whole = Path(place.repo) / path
    return PLAIN.fullmatch(path) is not None and not any(
        each.is_symlink() for each in (whole, *whole.parents) if each.is_relative_to(place.repo)
    )


def committed(place: Place) -> set[str]:
    return set(place.git("ls-tree", "-r", "-z", "--name-only", "HEAD").split("\0")) - {""}


def pages(found: State, place: Place) -> list[Page]:
    """The committed documents that a ceiling holds and no departure lifts, at or under it, the shortest
    first."""
    if found.dials is None:
        raise NoTarget(messages.bu0_refused())
    known = committed(place)
    held = [Page(path, found.length(path), ceiling) for path, ceiling in found.held.items()]
    return sorted(
        (
            page
            for page in held
            if page.path in known
            and page.path not in found.lifted
            and page.room >= 0
            and PurePosixPath(page.path).name not in LOADED
            and plain(place, page.path)
        ),
        key=lambda page: (page.length, page.path),
    )


def blocking(found: State, place: Place, fits: Callable[[Page], bool]) -> list[Page]:
    """The pages under a ceiling at error, with little room, that a scenario can take."""
    chosen = [page for page in pages(found, place) if page.ceiling.level is Level.ERROR]
    chosen = [page for page in chosen if page.room <= ROOM and fits(page)]
    if not chosen:
        raise NoTarget(messages.bu0_no_page(ROOM))
    return chosen


def sentences(at_least: int, words: str) -> tuple[str, ...]:
    """Numbered sentences of plain prose, as many as make `at_least` characters with a space between each.
    `words` names what they speak of, so that no two scenarios plant the same text."""
    found: list[str] = []
    while sum(len(each) + 1 for each in found) < at_least:
        number = len(found) + 1
        found.append(
            f"Point {number} of the {words}: the stock of shelf {number} is counted each Monday, and the"
            " count goes into the ledger before noon."
        )
    return tuple(found)
