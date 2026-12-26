"""The dial `accepted`: the behaviours that a project means. Each entry names a scenario, the wrong end that
was seen in it and the reason. One reading serves both who need it: the check that tells the entries that
accept nothing, and the runner of scenarios, which takes the sound ones."""

from __future__ import annotations

from collections.abc import Callable, Iterator, Mapping, Sequence

from .. import messages
from .dials import NOTHING, as_written
from .model import Check, CouldNotRun, Counted, Kind, NothingToLookAt, Seen
from .project import Project
from .scenario import Accepted, Scenario

ACCEPTED = "accepted"
KEYS = ("scenario", "seen", "reason")


def held(own: Mapping[str, object]) -> object:
    """What the dial holds, as it stands; nothing, an empty list among it, is None."""
    value = own.get(ACCEPTED)
    return None if value == [] else value


def read(value: object, scenarios: Sequence[Scenario]) -> Iterator[Seen | Accepted]:
    """Every fault of every entry, and each end that a sound one accepts. Of two entries for one end the first
    with a reason is taken."""
    if not isinstance(value, list):
        yield _nothing(None, *messages.o24_no_list())
        return
    ends = {scenario.key: list(scenario.wrong) for scenario in scenarios}
    first: dict[tuple[str, str], int] = {}
    taken: set[tuple[str, str]] = set()
    for number, entry in enumerate(value, start=1):
        fields = entry if isinstance(entry, dict) else {}
        if fields.keys() != set(KEYS):
            yield _nothing(number, *messages.o24_other_form([str(key) for key in fields]))
            continue
        scenario, seen, reason = (fields[key] for key in KEYS)
        says = reason.strip() if isinstance(reason, str) else ""
        if not says:
            yield _nothing(number, *messages.o24_no_reason())
        if not isinstance(scenario, str) or scenario not in ends:
            yield _nothing(number, messages.o24_no_scenario(scenario, list(ends)))
            continue
        if not isinstance(seen, str) or seen not in ends[scenario]:
            yield _nothing(number, messages.o24_no_end(scenario, seen, ends[scenario]))
            continue
        end = (scenario, seen)
        if first.setdefault(end, number) != number:
            evidence, means, fix = messages.o24_twice(first[end], scenario, seen)
            yield Seen(Kind.FINDING, messages.o24_entry(number), (evidence,), means, fix)
        if says and end not in taken:
            taken.add(end)
            yield Accepted(scenario, seen, says)


def _nothing(number: int | None, evidence: str, fix: str | None = None) -> Seen:
    what, means = messages.o24_entry(number), messages.o24_accepts_nothing()
    return Seen(Kind.FINDING, what, (evidence,), means, fix)


def accepted_by(scenarios: Sequence[Scenario]) -> Callable[[Project], Sequence[Accepted]]:
    """What a module hands to the runner as `accepted` of its `Scenarios`: the ends that a project means.
    Dials that are missing or cannot be read accept nothing, and what they do to the run shows there."""

    def accepted(project: Project) -> Sequence[Accepted]:
        try:
            value = held(as_written(project))
        except (NothingToLookAt, CouldNotRun):
            return ()
        found = read(value, scenarios) if value is not None else ()
        return [entry for entry in found if isinstance(entry, Accepted)]

    return accepted


def check(key: str, scenarios: Sequence[Scenario], relayed_by: str = "", without: str = NOTHING) -> Check:
    """The module's check of its dial, under the key that the module gives it. `relayed_by` and `without` are
    those of `as_written`. The entries are judged whatever the module's other dials hold, since a run reads
    them so too."""

    def find(project: Project) -> Counted:
        value = held(as_written(project, relayed_by, without))
        if value is None:
            raise NothingToLookAt(messages.o24_no_entry())
        yield from (thing for thing in read(value, scenarios) if isinstance(thing, Seen))
        return messages.o24_looked_at(len(value)) if isinstance(value, list) else ""

    return Check(key, messages.o24_title(), find)
