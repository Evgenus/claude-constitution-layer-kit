"""Runs the checks and prints what each one saw. One check that fails, or that cannot look, stops no other."""

from __future__ import annotations

from collections import Counter
from collections.abc import Callable, Sequence

from .. import messages
from ..errors import ConfigurationFailure
from .model import Check, CouldNotRun, Kind, Looked, NothingToLookAt, Seen
from .project import Project


def look(project: Project, check: Check) -> Looked:
    seen: list[Seen] = []
    found = check.find(project)
    while True:
        try:
            seen.append(next(found))
        except StopIteration as end:
            return Looked(tuple(seen), amount=end.value if isinstance(end.value, str) else None)
        except NothingToLookAt as exc:
            return Looked(tuple(seen), idle=str(exc))
        except CouldNotRun as exc:
            return Looked(tuple(seen), str(exc))
        except ConfigurationFailure as exc:
            return Looked(tuple(seen), exc.broken.render())
        except Exception as exc:  # a defect of the check, said as one and never counted as good
            return Looked(tuple(seen), messages.o8_defect(type(exc).__name__, str(exc)))


def lines(looked: Looked) -> list[str]:
    """The lines under a check's title: each thing seen, then how the check ended."""
    said = [messages.o2_seen(t.kind.value, t.what, t.evidence, t.means, t.fix) for t in looked.seen]
    if looked.stopped is not None:
        said.append(messages.o4_could_not_run(looked.stopped, partly=bool(looked.seen)))
    elif looked.idle is not None:
        said.append(messages.o5_nothing_to_look_at(looked.idle, partly=bool(looked.seen)))
    elif looked.amount or not looked.seen:
        said.append(messages.o3_ran(looked.amount or "", quiet=not looked.seen))
    return said


def run(project: Project, checks: Sequence[Check], say: Callable[[str], None]) -> None:
    """Prints what each check saw, then what the run could not see here, then the closing line. Its three
    counts stay apart: the checks that ran, those that could not, and those with nothing to look at."""
    kinds: Counter[Kind] = Counter()
    stopped = idle = 0
    for check in checks:
        looked = look(project, check)
        kinds.update(thing.kind for thing in looked.seen)
        stopped += looked.stopped is not None
        idle += looked.idle is not None and not looked.seen
        say("\n".join([messages.o1_check(check.key, check.title), *lines(looked)]))
    if project.limits:
        say(messages.o6_limits(project.limits))
    counts = [(kind.value, kinds[kind]) for kind in Kind]
    say(messages.o7_closing(len(checks), stopped, idle, counts))
