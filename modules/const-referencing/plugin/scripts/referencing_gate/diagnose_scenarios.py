"""What this module hands to the runner of scenarios: its scenarios, how a run shows that its hook after a
write was at work, and the ends that the project accepts. RF-4 of the plan became no scenario."""

from __future__ import annotations

from functools import partial

from constitution_layer_kit.diagnose.accepted import accepted_by
from constitution_layer_kit.diagnose.evidence import at_work
from constitution_layer_kit.diagnose.scenario import Scenarios

from .diagnose_rf1 import RF1
from .diagnose_rf2 import RF2
from .diagnose_rf3 import RF3
from .diagnose_rf5 import RF5
from .diagnose_rf6 import RF6

ALL = (RF1, RF2, RF3, RF5, RF6)
# The prices are estimates that no paid run has measured, so no model is named for them.
SCENARIOS = Scenarios(ALL, partial(at_work, event="PostToolUse"), accepted_by(ALL), priced_on="")
