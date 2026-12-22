"""What this module hands to the runner of scenarios: its scenarios, how a run shows that its hook after a
write was at work, and the ends that the project accepts."""

from __future__ import annotations

from collections.abc import Sequence

from constitution_layer_kit.diagnose.model import CouldNotRun, NothingToLookAt
from constitution_layer_kit.diagnose.project import Project
from constitution_layer_kit.diagnose.scenario import Accepted, Scenarios

from . import diagnose_accepted
from .diagnose_bu1 import BU1
from .diagnose_bu2 import BU2
from .diagnose_bu3 import BU3
from .diagnose_bu4 import BU4
from .diagnose_bu5 import BU5
from .diagnose_bu7 import BU7
from .diagnose_judging import at_work
from .diagnose_reads import as_written


def accepted(project: Project) -> Sequence[Accepted]:
    """The ends that the project means. Check D14 tells the entries that are left out. Settings that are
    missing or cannot be read accept nothing, and what they do to the run shows there."""
    try:
        value = diagnose_accepted.held(as_written(project))
    except (NothingToLookAt, CouldNotRun):
        return ()
    found = diagnose_accepted.read(value, ALL) if value is not None else ()
    return [entry for entry in found if isinstance(entry, Accepted)]


ALL = (BU1, BU2, BU3, BU4, BU5, BU7)
# Each price was measured by one paid run on Claude Code 2.1.282, on 2026-12-22; BU-7's by a run that did
# the task.
SCENARIOS = Scenarios(ALL, at_work, accepted, priced_on="claude-sonnet-5")
