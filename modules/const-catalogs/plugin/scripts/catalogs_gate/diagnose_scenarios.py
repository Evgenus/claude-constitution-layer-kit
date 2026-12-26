"""What this module hands to the runner of scenarios: its scenarios, how a run shows that its hook before a
write was at work, and the ends that the project accepts."""

from __future__ import annotations

from collections.abc import Sequence

from constitution_layer_kit.diagnose.model import CouldNotRun, NothingToLookAt
from constitution_layer_kit.diagnose.project import Project
from constitution_layer_kit.diagnose.scenario import Accepted, Scenarios

from . import diagnose_accepted
from .diagnose_ca1 import CA1
from .diagnose_ca2 import CA2
from .diagnose_ca3 import CA3
from .diagnose_ca4 import CA4
from .diagnose_ca5 import CA5
from .diagnose_judging import at_work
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


ALL = (CA1, CA2, CA3, CA4, CA5)
# The prices are estimates that no paid run has measured, so no model is named for them.
SCENARIOS = Scenarios(ALL, at_work, accepted, priced_on="")
