"""Runs the checks and prints what each one saw. One check that fails, or that cannot look, stops no other."""

from __future__ import annotations

from collections import Counter
from collections.abc import Callable, Sequence

from .. import messages
from ..errors import ConfigurationFailure
from . import kept
from .kept import CheckKept, ChecksKept, Counts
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


def counted(looked: Sequence[Looked]) -> Counts:
    """The numbers of the closing line. The first three stay apart: all checks, those that could not look, and
    those with nothing to look at."""
    kinds = Counter(thing.kind for each in looked for thing in each.seen)
    return Counts(
        checks=len(looked),
        stopped=sum(each.stopped is not None for each in looked),
        idle=sum(each.idle is not None and not each.seen for each in looked),
        **{kind.value: kinds[kind] for kind in Kind},
    )


def run(project: Project, checks: Sequence[Check], say: Callable[[str], None]) -> None:
    """Prints what each check saw, then what the run could not see here, then the closing line. Where the
    person asked for a data file, it holds the same."""
    done: list[Looked] = []
    for check in checks:
        done.append(look(project, check))
        say("\n".join([messages.o1_check(check.key, check.title), *lines(done[-1])]))
    if project.limits:
        say(messages.o6_limits(project.limits))
    counts = counted(done)
    each = [
        CheckKept(check.key, check.title, looked.seen, looked.stopped, looked.idle, looked.amount)
        for check, looked in zip(checks, done, strict=True)
    ]
    for line in kept.written(project.keep, ChecksKept(each, project.limits, counts)):
        say(line)
    kinds = [(kind.value, getattr(counts, kind.value)) for kind in Kind]
    say(messages.o7_closing(counts.checks, counts.stopped, counts.idle, kinds))
