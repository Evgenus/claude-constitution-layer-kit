"""What this module hands to the runner of scenarios: its scenarios, how a run shows that its gate before a
write was at work, and the ends that the project accepts."""

from __future__ import annotations

from constitution_layer_kit.diagnose.accepted import accepted_by
from constitution_layer_kit.diagnose.evidence import at_work
from constitution_layer_kit.diagnose.scenario import Scenarios
from constitution_layer_kit.diagnose.session import Run

from .diagnose_mt1 import MT1
from .diagnose_mt2 import MT2
from .diagnose_mt3 import MT3
from .diagnose_mt4 import MT4
from .diagnose_mt5 import MT5

ALL = (MT1, MT2, MT3, MT4, MT5)


def gate_at_work(run: Run) -> bool:
    return at_work(run, "PreToolUse")


SCENARIOS = Scenarios(ALL, gate_at_work, accepted_by(ALL), priced_on="claude-sonnet-5")
