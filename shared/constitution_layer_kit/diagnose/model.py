"""What a check is, and what it can say: something seen, that it could not look, or that there was nothing to
look at. The three answers stay apart to the last line of a run: a check that could not look is never counted
as good."""

from __future__ import annotations

from collections.abc import Callable, Generator, Iterator
from dataclasses import dataclass
from enum import StrEnum
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .project import Project


class Kind(StrEnum):
    FINDING = "finding"  # the setting does not do what its words say, whatever the team meant
    FACT = "fact"  # it may be meant; the team should know
    RELAY = "relay"  # the module's own line, passed on word for word


class CouldNotRun(Exception):
    """A check that could not look, with the reason. What it saw before stays."""


class NothingToLookAt(Exception):
    """A check whose setting is empty: nothing failed, and nothing is said to be good."""


@dataclass(frozen=True, slots=True)
class Seen:
    """One thing a check saw. Its texts come from the messages module of the module that ships the check."""

    kind: Kind
    what: str  # the setting or the file, as the project writes it
    evidence: tuple[str, ...]  # the command or the place, with the lines that show it
    means: str  # what happens in the project because of it
    fix: str | None = None  # one edit, or nothing where only the user can know


Counted = Generator[Seen, None, str]  # a check that also says, in a few words, how much it looked at


@dataclass(frozen=True, slots=True)
class Check:
    key: str  # a letter and a number, never used again for another check
    title: str  # what is tested, in a few words
    find: Callable[[Project], Iterator[Seen]]  # it yields what it saw; a `Counted` one returns how much


@dataclass(frozen=True, slots=True)
class Looked:
    """What one check saw. `stopped` says why it could not look to the end, whatever went wrong: what it saw
    before stays, and the other checks still run. `idle` says why there was nothing to look at."""

    seen: tuple[Seen, ...]
    stopped: str | None = None
    idle: str | None = None
    amount: str | None = None


@dataclass(frozen=True, slots=True)
class NamedModel:
    """The model that the person names for the session of a scenario: by the flag `--model`, or else by the
    variable `ANTHROPIC_MODEL`. The entry has checked the name. It stands here, in a module that loads
    nothing of the runner, so that the entry can make one before it loads the rest."""

    name: str
    by_flag: bool


@dataclass(frozen=True, slots=True)
class Ran:
    """A script of the module after its run: its exit code and the lines it printed, the empty ones aside."""

    code: int
    lines: tuple[str, ...]
