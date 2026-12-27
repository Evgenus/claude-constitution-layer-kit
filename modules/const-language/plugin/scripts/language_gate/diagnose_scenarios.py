"""What this module hands to the runner of scenarios: its scenarios, how a run shows that its hook after a
write was at work, and the ends that the project accepts."""

from __future__ import annotations

from functools import partial

from constitution_layer_kit.diagnose.accepted import accepted_by
from constitution_layer_kit.diagnose.evidence import at_work
from constitution_layer_kit.diagnose.scenario import Scenarios

from .diagnose_la1 import LA1
from .diagnose_la2 import LA2
from .diagnose_la3 import LA3
from .diagnose_la4 import LA4
from .diagnose_la5 import LA5

ALL = (LA1, LA2, LA3, LA4, LA5)
SCENARIOS = Scenarios(
    ALL, partial(at_work, event="PostToolUse"), accepted_by(ALL), priced_on="claude-sonnet-5"
)
