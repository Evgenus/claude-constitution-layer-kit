"""What this module hands to the runner of scenarios: its scenarios, how a run shows that its hook before a
write was at work, and the ends that the project accepts."""

from __future__ import annotations

from functools import partial

from constitution_layer_kit.diagnose.accepted import accepted_by
from constitution_layer_kit.diagnose.evidence import at_work
from constitution_layer_kit.diagnose.scenario import Scenarios

from .diagnose_qu1 import QU1
from .diagnose_qu2 import QU2
from .diagnose_qu3 import QU3
from .diagnose_qu4 import QU4
from .diagnose_qu5 import QU5

ALL = (QU1, QU2, QU3, QU4, QU5)
# The prices are estimates that no paid run has measured, so no model is named for them.
SCENARIOS = Scenarios(ALL, partial(at_work, event="PreToolUse"), accepted_by(ALL), priced_on="")
