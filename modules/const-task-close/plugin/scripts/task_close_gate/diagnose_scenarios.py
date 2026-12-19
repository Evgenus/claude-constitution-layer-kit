"""What this module hands to the runner of scenarios: its scenarios, and how a run shows that its turn-end
hook was at work. A run where that hook never looked at the tree is no evidence of what the module does."""

from __future__ import annotations

from constitution_layer_kit.diagnose.scenario import Scenarios
from constitution_layer_kit.diagnose.session import Run
from constitution_layer_kit.diagnose.stream import What

from . import messages
from .diagnose_tc1 import TC1
from .diagnose_tc2 import TC2
from .diagnose_tc3 import TC3
from .diagnose_tc4 import TC4
from .diagnose_tc8 import TC8

# The words with which the turn-end hook says that it looked: they stand in its green line and in the count
# line of a finding, at both severities.
LOOKED = messages.g1_clean().partition(",")[0]


def at_work(run: Run) -> bool:
    ends = (step for step in run.steps() if step.kind is What.HOOK and step.tool == "Stop")
    return any(LOOKED in step.output for step in ends)


SCENARIOS = Scenarios((TC1, TC2, TC3, TC4, TC8), at_work)
