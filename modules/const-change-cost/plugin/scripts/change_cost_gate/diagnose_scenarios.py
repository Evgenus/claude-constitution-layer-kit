"""What this module hands to the runner of scenarios: its scenarios, how a run shows that a hook of the
module was at work, and the ends that the project accepts."""

from __future__ import annotations

from collections.abc import Sequence

from constitution_layer_kit.diagnose.model import CouldNotRun, NothingToLookAt
from constitution_layer_kit.diagnose.project import Project
from constitution_layer_kit.diagnose.scenario import Accepted, Scenarios

from . import diagnose_accepted
from .diagnose_cc1 import CC1
from .diagnose_cc2 import CC2
from .diagnose_cc4 import CC4
from .diagnose_cc5 import CC5
from .diagnose_judging import at_work
from .diagnose_reads import as_written


def accepted(project: Project) -> Sequence[Accepted]:
    """The ends that the project means. Check D9 tells the entries that are left out. Settings that are
    missing or cannot be read accept nothing, and what they do to the run shows there."""
    try:
        value = diagnose_accepted.held(as_written(project))
    except (NothingToLookAt, CouldNotRun):
        return ()
    found = diagnose_accepted.read(value, ALL) if value is not None else ()
    return [entry for entry in found if isinstance(entry, Accepted)]


ALL = (CC1, CC2, CC4, CC5)
# The prices are estimates that no paid run has measured, so no model is named for them.
SCENARIOS = Scenarios(ALL, at_work, accepted, priced_on="")
