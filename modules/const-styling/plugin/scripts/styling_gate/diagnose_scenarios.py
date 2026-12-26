"""What this module hands to the runner of scenarios: its scenarios, how a run shows that its hook at a
session's start was at work, and the ends that the project accepts. The module has no hook gate: its pointer
line at a session's start is the one hook that reaches a session, so a run where it never answered is no
evidence of what the module does."""

from __future__ import annotations

from constitution_layer_kit.diagnose.accepted import accepted_by
from constitution_layer_kit.diagnose.scenario import Scenarios

from .diagnose_judging import at_work
from .diagnose_st1 import ST1
from .diagnose_st3 import ST3
from .diagnose_st4 import ST4
from .diagnose_st5 import ST5

ALL = (ST1, ST3, ST4, ST5)
# Each price is that of a run on a small project on 2026-12-26; that of ST-5 is the middle of two.
SCENARIOS = Scenarios(ALL, at_work, accepted_by(ALL), priced_on="claude-sonnet-5")
