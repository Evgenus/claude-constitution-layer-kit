"""What several checks of the module's setup and its scenarios read: the module's own dials, through the
module's own reader."""

from __future__ import annotations

from collections.abc import Mapping

from constitution_layer_kit.diagnose.model import CouldNotRun, NothingToLookAt
from constitution_layer_kit.diagnose.project import Project
from constitution_layer_kit.errors import ConfigurationFailure

from . import dials, diagnose_messages
from .model import LocationsDials


def as_written(project: Project) -> Mapping[str, object]:
    """The module's settings as they stand in the dials file, before the module reads them."""
    try:
        if project.dials is None:
            raise NothingToLookAt(diagnose_messages.d0_no_dials())
        return project.dials.own
    except ConfigurationFailure as exc:
        raise CouldNotRun(diagnose_messages.d0_refused()) from exc


def own(project: Project) -> LocationsDials:
    """The module's dials. Settings the module refuses stop the check that reads them: D1 gives the line."""
    try:
        return dials.parse(as_written(project))
    except ConfigurationFailure as exc:
        raise CouldNotRun(diagnose_messages.d0_refused()) from exc
