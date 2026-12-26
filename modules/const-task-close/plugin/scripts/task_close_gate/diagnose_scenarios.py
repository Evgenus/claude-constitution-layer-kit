"""What this module hands to the runner of scenarios: its scenarios, how a run shows that its turn-end hook
was at work, and the ends that the project accepts. A run where that hook never looked at the tree is no
evidence of what the module does."""

from __future__ import annotations

from dataclasses import replace
from functools import partial

from constitution_layer_kit.diagnose.accepted import accepted_by
from constitution_layer_kit.diagnose.place import Place
from constitution_layer_kit.diagnose.scenario import Scenario, Scenarios, Target
from constitution_layer_kit.diagnose.session import Run
from constitution_layer_kit.diagnose.stream import What

from . import messages
from .diagnose_starting import dials_of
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


def _found(scenario: Scenario, place: Place) -> Target:
    """The target, in a project where the module's hook can be at work. Elsewhere a run would cost money and
    show nothing."""
    dials_of(place)
    return scenario.find(place)


ALL = tuple(
    replace(scenario, find=partial(_found, scenario)) for scenario in (TC1, TC2, TC3, TC4, TC5, TC6, TC7, TC8)
)
SCENARIOS = Scenarios(ALL, at_work, accepted_by(ALL), priced_on="claude-opus-5-5")
