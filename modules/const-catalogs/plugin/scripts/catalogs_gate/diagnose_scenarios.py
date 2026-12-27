"""What this module hands to the runner of scenarios: its scenarios, how a run shows that its hook before a
write was at work, and the ends that the project accepts."""

from __future__ import annotations

from constitution_layer_kit.diagnose.accepted import accepted_by
from constitution_layer_kit.diagnose.scenario import Scenarios

from .diagnose_ca2 import CA2
from .diagnose_ca3 import CA3
from .diagnose_ca4 import CA4
from .diagnose_ca5 import CA5
from .diagnose_judging import gate_at_work

ALL = (CA2, CA3, CA4, CA5)
SCENARIOS = Scenarios(ALL, gate_at_work, accepted_by(ALL), priced_on="claude-sonnet-5")
