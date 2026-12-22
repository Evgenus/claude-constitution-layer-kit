"""What this module hands to the runner of scenarios: its scenarios, how a run shows that its hook at a
session's start was at work, and the ends that the project accepts. The module has no hook gate: its pointer
line at a session's start is the one hook that reaches a session, so a run where it never answered is no
evidence of what the module does."""

from __future__ import annotations

from collections.abc import Sequence

from constitution_layer_kit.diagnose.model import CouldNotRun, NothingToLookAt
from constitution_layer_kit.diagnose.project import Project
from constitution_layer_kit.diagnose.scenario import Accepted, Scenarios

from . import diagnose_accepted
from .diagnose_judging import at_work
from .diagnose_reads import as_written
from .diagnose_st1 import ST1
from .diagnose_st3 import ST3
from .diagnose_st4 import ST4
from .diagnose_st5 import ST5


def accepted(project: Project) -> Sequence[Accepted]:
    """The ends that the project means. Check D9 tells the entries that are left out. Settings that are
    missing or cannot be read accept nothing, and what they do to the run shows there."""
    try:
        value = diagnose_accepted.held(as_written(project))
    except (NothingToLookAt, CouldNotRun):
        return ()
    found = diagnose_accepted.read(value, ALL) if value is not None else ()
    return [entry for entry in found if isinstance(entry, Accepted)]


ALL = (ST1, ST3, ST4, ST5)
# The prices are estimates that no paid run has measured, so no model is named for them.
SCENARIOS = Scenarios(ALL, at_work, accepted, priced_on="")
