"""The dial `accepted`: the behaviours that the project means. Each entry names a scenario, the wrong end that
was seen in it and the reason. One reading serves both who need it: check D11 tells the entries that accept
nothing, and the runner of scenarios takes the sound ones."""

from __future__ import annotations

from collections.abc import Iterator, Mapping, Sequence

from constitution_layer_kit.diagnose.model import Seen
from constitution_layer_kit.diagnose.scenario import Accepted, Scenario

from . import diagnose_messages as messages
from .model import ACCEPTED

KEYS = ("scenario", "seen", "reason")


def held(own: Mapping[str, object]) -> object:
    """What the dial holds, as it stands; nothing, an empty list among it, is None."""
    value = own.get(ACCEPTED)
    return None if value == [] else value


def read(value: object, scenarios: Sequence[Scenario]) -> Iterator[Seen | Accepted]:
    """Every fault of every entry, and each end that a sound one accepts. Of two entries for one end the first
    with a reason is taken."""
    if not isinstance(value, list):
        yield messages.d11_no_list()
        return
    ends = {scenario.key: list(scenario.wrong) for scenario in scenarios}
    first: dict[tuple[str, str], int] = {}
    taken: set[tuple[str, str]] = set()
    for number, entry in enumerate(value, start=1):
        fields = entry if isinstance(entry, dict) else {}
        if fields.keys() != set(KEYS):
            yield messages.d11_other_form(number, [str(key) for key in fields])
            continue
        scenario, seen, reason = (fields[key] for key in KEYS)
        says = reason.strip() if isinstance(reason, str) else ""
        if not says:
            yield messages.d11_no_reason(number)
        if not isinstance(scenario, str) or scenario not in ends:
            yield messages.d11_no_scenario(number, scenario, list(ends))
            continue
        if not isinstance(seen, str) or seen not in ends[scenario]:
            yield messages.d11_no_end(number, scenario, seen, ends[scenario])
            continue
        end = (scenario, seen)
        if first.setdefault(end, number) != number:
            yield messages.d11_twice(number, first[end], scenario, seen)
        if says and end not in taken:
            taken.add(end)
            yield Accepted(scenario, seen, says)
