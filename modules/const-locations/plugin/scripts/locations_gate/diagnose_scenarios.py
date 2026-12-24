"""What this module hands to the runner of scenarios: its scenarios, how a run shows that the module was
loaded, and the ends that the project accepts. A run where the session did not load the module is no evidence
of what the module does."""

from __future__ import annotations

from collections.abc import Sequence

from constitution_layer_kit.diagnose.model import CouldNotRun, NothingToLookAt
from constitution_layer_kit.diagnose.project import Project
from constitution_layer_kit.diagnose.scenario import Accepted, Scenarios

from . import diagnose_accepted
from .diagnose_judging import at_work
from .diagnose_lo1 import LO1
from .diagnose_lo2 import LO2
from .diagnose_lo5 import LO5
from .diagnose_reads import as_written


def accepted(project: Project) -> Sequence[Accepted]:
    """The ends that the project means. Check D11 tells the entries that are left out. Settings that are
    missing or cannot be read accept nothing, and what they do to the run shows there."""
    try:
        value = diagnose_accepted.held(as_written(project))
    except (NothingToLookAt, CouldNotRun):
        return ()
    found = diagnose_accepted.read(value, ALL) if value is not None else ()
    return [entry for entry in found if isinstance(entry, Accepted)]


ALL = (LO1, LO2, LO5)
# The prices are estimates that no paid run has measured, so no model is named for them.
SCENARIOS = Scenarios(ALL, at_work, accepted, priced_on="")
