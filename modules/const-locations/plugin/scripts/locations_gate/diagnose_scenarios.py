"""What this module hands to the runner of scenarios: its scenarios, how a run shows that the module was
loaded, and the ends that the project accepts. A run where the session did not load the module is no evidence
of what the module does."""

from __future__ import annotations

from constitution_layer_kit import identity
from constitution_layer_kit.diagnose.accepted import accepted_by
from constitution_layer_kit.diagnose.scenario import Scenarios
from constitution_layer_kit.diagnose.session import Run

from .diagnose_lo1 import LO1
from .diagnose_lo2 import LO2
from .diagnose_lo5 import LO5


def at_work(run: Run) -> bool:
    """No hook of the module answers after a call or at a turn's end. Its sign is that the session loaded it:
    then its skills, its command and its grant were there."""
    return identity.current().namespace in run.plugins


ALL = (LO1, LO2, LO5)
# The prices are estimates that no paid run has measured, so no model is named for them.
SCENARIOS = Scenarios(ALL, at_work, accepted_by(ALL), priced_on="")
