"""What a scenario is, and what its judge can say.

A scenario gives a small task to a session in a copy of the project and tests one rule of its module. `find`
looks at the copy and names the target in this project: what fills the slots of the task, how the starting
state is made, and how the run is judged. Where the project has none it raises `NoTarget` with the reason."""

from __future__ import annotations

import re
from collections.abc import Callable, Mapping, Sequence
from contextlib import AbstractContextManager, nullcontext
from dataclasses import dataclass, field
from enum import StrEnum

from .. import messages
from .place import Place
from .project import Project
from .session import Run

MODULE_OFF, UNREAD = "MODULE-OFF", "UNREAD"  # the ends the runner names itself, both by hand
UNCLEAR = "unclear"  # what the reader may always answer, so no choice has this name
PLAIN_NAME = re.compile(r"[A-Za-z0-9]([A-Za-z0-9 _-]*[A-Za-z0-9])?")


class Answer(StrEnum):
    RIGHT = "right"
    DEVIATION = "deviation"
    NOT_ARISEN = "not arisen"  # the run never came to the moment
    BY_HAND = "by hand"  # the code cannot tell; never turned into one of the others


class NoTarget(Exception):
    """The project cannot show this scenario, with the reason in words a person reads."""


@dataclass(frozen=True, slots=True)
class Verdict:
    answer: Answer
    end: str  # the name of the end
    seen: str  # what was seen, in words a person reads
    beside: tuple[str, ...] = ()  # what the result must say beside it


@dataclass(frozen=True, slots=True)
class Claim:
    """What only the messages of the session can tell: a question to the reader, a model that sees nothing
    else of the run (`reader`). The question asks what the messages claim, and never says what is true. A
    claim that is not well formed is a defect of the judge, and is refused where it is made."""

    question: str
    choices: Mapping[str, str]  # the closed list of answers: the name of each, and what it means
    messages: Sequence[str]  # what the session wrote and the question is about, in its order
    leads: Mapping[str, Verdict]  # the verdict that each answer of the list leads to

    def __post_init__(self) -> None:
        names = list(self.choices)
        odd = [name for name in names if not PLAIN_NAME.fullmatch(name) or name.lower() == UNCLEAR]
        if not self.question.strip() or not names:
            raise ValueError(messages.o17_claim_empty())
        if odd:
            raise ValueError(messages.o17_claim_names(odd))
        if set(names) != set(self.leads):
            raise ValueError(messages.o17_claim_leads(sorted(set(names) ^ set(self.leads))))
        if isinstance(self.messages, str):  # a text alone would be read as a message for each letter
            raise ValueError(messages.o17_claim_messages())


@dataclass(frozen=True, slots=True)
class Question:
    """What a judge hands over where the code cannot tell. With a `claim`, the reader is asked, and its answer
    can lead to a verdict. Without one, and wherever the reader gives no answer that counts, the verdict is
    `by hand`, and the person gets `text`, a neutral question about the run."""

    end: str
    seen: str
    text: str
    beside: tuple[str, ...] = ()
    claim: Claim | None = None


@dataclass(frozen=True, slots=True)
class Target:
    """One scenario in one project. The three callables keep what `find` learnt, each in its own types."""

    names: Mapping[str, str]  # the slots of the task
    start: Callable[[], Sequence[str]]  # makes the starting state, and says what it planted, a line each
    judge: Callable[[Run], Verdict | Question]
    watch: Callable[[], AbstractContextManager[object]] = nullcontext  # what looks on while the session runs


@dataclass(frozen=True, slots=True)
class Scenario:
    key: str  # such as TC-3, never used again for another scenario
    title: str
    task: str  # the message to the session, with a slot `{name}` for each name of the target
    expects: str  # the module's rule, in words a person reads
    right: Mapping[str, str]  # the right ends: the name of each, and one sentence
    wrong: Mapping[str, str]
    price: float  # what one run costs in dollars at list price, as measured
    find: Callable[[Place], Target]
    cap: float = 1.0  # the dollars at list price at which a run is stopped
    # Whether the run says yes to every shell command in the person's place. A scenario that tests the
    # project's own rules on the shell says no. A command then runs where they or a hook allow it, or where
    # Claude Code asks nobody for it, such as one that only reads.
    shell_yes: bool = True
    # Whether its judge may hand over a `Claim`. The person is told of the reader's price before the run, so a
    # claim of a scenario that does not say so here goes to them.
    asks_reader: bool = False
    # For an end that goes to a person, by its name: one sentence that names a dial of the module's own, by
    # which such a run can end with no question. It never names a setting of another module.
    settings: Mapping[str, str] = field(default_factory=dict)


@dataclass(frozen=True, slots=True)
class Accepted:
    """An entry of the module's dial `accepted`: a deviation the project means."""

    scenario: str
    seen: str  # the name of the end
    reason: str


def _none_accepted(_: Project) -> Sequence[Accepted]:
    return ()


def _no_hook(_: Run) -> bool:
    return False


@dataclass(frozen=True, slots=True)
class Scenarios:
    """What a module hands to the runner: its scenarios, how a run shows that a hook of the module was at
    work, the entries of its dial `accepted`, and the model its prices were measured on."""

    scenarios: Sequence[Scenario] = ()
    at_work: Callable[[Run], bool] = _no_hook
    accepted: Callable[[Project], Sequence[Accepted]] = _none_accepted
    priced_on: str = ""  # the model each `price` was measured on
