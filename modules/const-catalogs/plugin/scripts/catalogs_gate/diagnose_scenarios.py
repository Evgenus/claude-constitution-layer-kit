"""What this module hands to the runner of scenarios: its scenarios, how a run shows that its hook before a
write was at work, and the ends that the project accepts."""

from __future__ import annotations

from collections.abc import Sequence

from constitution_layer_kit.diagnose.model import CouldNotRun, NothingToLookAt
from constitution_layer_kit.diagnose.project import Project
from constitution_layer_kit.diagnose.scenario import Accepted, Scenarios

from . import diagnose_accepted
from .diagnose_reads import as_written


def accepted(project: Project) -> Sequence[Accepted]:
    """The ends that the project means. Check D15 tells the entries that are left out. Settings that are
    missing or cannot be read accept nothing, and what they do to the run shows there."""
    try:
        value = diagnose_accepted.held(as_written(project))
    except (NothingToLookAt, CouldNotRun):
        return ()
    found = diagnose_accepted.read(value, ALL) if value is not None else ()
    return [entry for entry in found if isinstance(entry, Accepted)]


ALL = ()
SCENARIOS = Scenarios(ALL, accepted=accepted, priced_on="")
