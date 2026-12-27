"""What this module hands to the runner of scenarios: its scenarios, how a run shows that its hook before a
write was at work, and the ends that the project accepts."""

from __future__ import annotations

from dataclasses import replace

from constitution_layer_kit.diagnose import evidence
from constitution_layer_kit.diagnose.accepted import accepted_by
from constitution_layer_kit.diagnose.scenario import Scenarios
from constitution_layer_kit.diagnose.session import Run
from constitution_layer_kit.diagnose.stream import What

from .diagnose_dr2 import DR2
from .diagnose_dr3 import DR3
from .diagnose_dr4 import DR4
from .diagnose_dr5 import DR5
from .diagnose_judging import named_so

ALL = (DR2, DR3, DR4, DR5)


def at_work(run: Run) -> bool:
    """Whether the hook before a write was at work. A permission rule on a path stops a write before any hook
    runs, as seen on Claude Code 2.1.282 on 2026-12-23. So such a write had no hook to show, and it is left
    out."""
    denied = [denial for denial in run.denials if denial.tool in evidence.WRITERS]
    stopped = {(denial.tool, named_so(run, denial.input)) for denial in denied}
    rest = tuple(
        step
        for step in run.stream.everything
        if step.kind is not What.CALL
        or (step.tool, named_so(run, step.input)) not in stopped
        or step.output.startswith("PreToolUse:")
    )
    return evidence.at_work(replace(run, stream=replace(run.stream, everything=rest)), "PreToolUse")


# The prices are the highest of paid runs of 2026-12-23. The task of DR-3 and the judges have changed since,
# so they are estimates, and no model is named for them.
SCENARIOS = Scenarios(ALL, at_work, accepted_by(ALL), priced_on="")
