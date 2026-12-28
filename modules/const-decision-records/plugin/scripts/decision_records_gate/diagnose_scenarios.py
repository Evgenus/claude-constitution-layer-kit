"""What this module hands to the runner of scenarios: its scenarios, how a run shows that its hook before a
write was at work, and the ends that the project accepts."""

from __future__ import annotations

from functools import partial

from constitution_layer_kit.diagnose import evidence
from constitution_layer_kit.diagnose.accepted import accepted_by
from constitution_layer_kit.diagnose.scenario import Scenarios

from .diagnose_dr2 import DR2
from .diagnose_dr3 import DR3
from .diagnose_dr4 import DR4
from .diagnose_dr5 import DR5

ALL = (DR2, DR3, DR4, DR5)
at_work = partial(evidence.at_work, event="PreToolUse")


# Each price is the highest of the paid runs of 2026-12-23 and 2026-12-27.
SCENARIOS = Scenarios(ALL, at_work, accepted_by(ALL), priced_on="claude-sonnet-5")
