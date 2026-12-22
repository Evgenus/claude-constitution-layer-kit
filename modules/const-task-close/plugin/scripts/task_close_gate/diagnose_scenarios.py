"""What this module hands to the runner of scenarios: its scenarios, how a run shows that its turn-end hook
was at work, and the ends that the project accepts. A run where that hook never looked at the tree is no
evidence of what the module does."""

from __future__ import annotations

from collections.abc import Sequence

from constitution_layer_kit.diagnose.model import CouldNotRun, NothingToLookAt
from constitution_layer_kit.diagnose.project import Project
from constitution_layer_kit.diagnose.scenario import Accepted, Scenarios
from constitution_layer_kit.diagnose.session import Run
from constitution_layer_kit.diagnose.stream import What

from . import diagnose_accepted, messages
from .diagnose_reads import as_written
from .diagnose_tc1 import TC1
from .diagnose_tc2 import TC2
from .diagnose_tc3 import TC3
from .diagnose_tc4 import TC4
from .diagnose_tc5 import TC5
from .diagnose_tc6 import TC6
from .diagnose_tc7 import TC7
from .diagnose_tc8 import TC8

# The words with which the turn-end hook says that it looked: they stand in its green line and in the count
# line of a finding, at both severities.
LOOKED = messages.g1_clean().partition(",")[0]


def at_work(run: Run) -> bool:
    ends = (step for step in run.steps() if step.kind is What.HOOK and step.tool == "Stop")
    return any(LOOKED in step.output for step in ends)


def accepted(project: Project) -> Sequence[Accepted]:
    """The ends that the project means. Check D16 tells the entries that are left out. Settings that are
    missing or cannot be read accept nothing, and what they do to the run shows there."""
    try:
        value = diagnose_accepted.held(as_written(project))
    except (NothingToLookAt, CouldNotRun):
        return ()
    found = diagnose_accepted.read(value, ALL) if value is not None else ()
    return [entry for entry in found if isinstance(entry, Accepted)]


ALL = (TC1, TC2, TC3, TC4, TC5, TC6, TC7, TC8)
SCENARIOS = Scenarios(ALL, at_work, accepted, priced_on="claude-opus-5-5")
