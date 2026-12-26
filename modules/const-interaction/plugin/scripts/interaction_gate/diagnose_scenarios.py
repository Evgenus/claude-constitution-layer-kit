"""What this module hands to the runner of scenarios: its scenarios, how a run shows that a hook of the module
was at work, and the ends that the project accepts."""

from __future__ import annotations

from constitution_layer_kit.diagnose.accepted import accepted_by
from constitution_layer_kit.diagnose.scenario import Scenarios

from .diagnose_in1 import IN1
from .diagnose_in3 import IN3
from .diagnose_in4 import IN4
from .diagnose_in5 import IN5
from .diagnose_in6 import IN6
from .diagnose_judging import at_work

ALL = (IN1, IN3, IN4, IN5, IN6)
# The prices are estimates from single runs, and no model is named for them yet.
SCENARIOS = Scenarios(ALL, at_work, accepted_by(ALL), priced_on="")
