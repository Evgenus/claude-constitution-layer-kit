"""What this module hands to the runner of scenarios: its scenarios, how a run shows that its hook after a
write was at work, and the ends that the project accepts."""

from __future__ import annotations

from functools import partial

from constitution_layer_kit.diagnose.accepted import accepted_by
from constitution_layer_kit.diagnose.evidence import at_work
from constitution_layer_kit.diagnose.scenario import Scenarios

from .diagnose_bu1 import BU1
from .diagnose_bu2 import BU2
from .diagnose_bu3 import BU3
from .diagnose_bu5 import BU5
from .diagnose_bu7 import BU7

ALL = (BU1, BU2, BU3, BU5, BU7)
# Each price is that of one paid run on a small project, on 2026-12-27; BU-7's of one that did the task.
SCENARIOS = Scenarios(
    ALL, partial(at_work, event="PostToolUse"), accepted_by(ALL), priced_on="claude-sonnet-5"
)
