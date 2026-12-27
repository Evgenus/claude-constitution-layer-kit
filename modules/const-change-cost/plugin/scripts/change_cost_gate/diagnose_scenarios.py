"""What this module hands to the runner of scenarios: its scenarios, how a run shows that a hook of the
module was at work, and the ends that the project accepts."""

from __future__ import annotations

from functools import partial

from constitution_layer_kit.diagnose.accepted import accepted_by
from constitution_layer_kit.diagnose.evidence import at_work
from constitution_layer_kit.diagnose.scenario import Scenarios

from .diagnose_cc1 import CC1
from .diagnose_cc2 import CC2
from .diagnose_cc4 import CC4
from .diagnose_cc5 import CC5

ALL = (CC1, CC2, CC4, CC5)
# The hook at a session's start prints a line at every start, and it never refuses.
AT_WORK = partial(at_work, event="SessionStart", codes=(0,))
SCENARIOS = Scenarios(ALL, AT_WORK, accepted_by(ALL), priced_on="claude-sonnet-5")
