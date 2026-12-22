"""What several checks of the module's setup and its scenarios read: the module's own dials, through the
module's own reader, and the kinds of the project, as the shared index that the create command builds gives
them. No other module's dials are read."""

from __future__ import annotations

from collections.abc import Mapping

from constitution_layer_kit import messages as shared_messages
from constitution_layer_kit.diagnose.model import CouldNotRun, NothingToLookAt
from constitution_layer_kit.diagnose.project import Project
from constitution_layer_kit.errors import ConfigurationFailure
from constitution_layer_kit.index import Index, build_index

from . import diagnose_messages, dials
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


def refusal(failed: CouldNotRun) -> str:
    """The module's own line behind a check that could not read its settings; nothing where it has none."""
    cause = failed.__cause__
    return cause.broken.render() if isinstance(cause, ConfigurationFailure) else ""


def index(project: Project) -> Index:
    """The policies of the checkout and the documents each one claims, as the create command reads them: the
    root policy, the policies in its territory, and each one's territory. What the command refuses before it
    reads a kind stops the check that needs them: D1 gives the line."""
    own(project)
    held = project.dials
    if held is None or held.root_policy is None:
        raise CouldNotRun(diagnose_messages.d0_refused())
    project.limit(shared_messages.o9_no_time_limit())
    try:
        return build_index(project.root, held, held.root_policy, project.matcher)
    except ConfigurationFailure as exc:
        raise CouldNotRun(diagnose_messages.d0_refused()) from exc
