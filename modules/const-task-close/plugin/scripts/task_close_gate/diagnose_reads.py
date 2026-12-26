"""What several checks of the module's setup read: the module's own dials, through the gate's own reader."""

from __future__ import annotations

from constitution_layer_kit.diagnose import dials as shared_dials
from constitution_layer_kit.diagnose.model import NothingToLookAt
from constitution_layer_kit.diagnose.project import Project

from . import dials, messages
from .model import Pair, TaskCloseDials

RELAYS = "D1"  # the check that passes on the gate's own line where the module refuses its dials


def own(project: Project) -> TaskCloseDials:
    """The module's dials. Settings the module refuses stop the check that reads them: D1 gives the line."""
    return shared_dials.own(project, dials.parse, RELAYS)


def pairs(project: Project) -> tuple[Pair, ...]:
    found = own(project).coverage
    if not found:
        raise NothingToLookAt(messages.d0_empty_map())
    return found
