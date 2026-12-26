"""What several checks of the module's setup read: the module's own dials, through the gate's own reader, and
the kinds of the project, as the shared index that the create command builds gives them. No other module's
dials are read."""

from __future__ import annotations

from constitution_layer_kit import messages as shared_messages
from constitution_layer_kit.diagnose import dials as shared_dials
from constitution_layer_kit.diagnose.model import CouldNotRun
from constitution_layer_kit.diagnose.project import Project
from constitution_layer_kit.errors import ConfigurationFailure
from constitution_layer_kit.index import Index, build_index

from . import diagnose_messages, dials
from .model import LocationsDials

RELAYS = "D1"  # the check that passes on the command's own line where the module refuses its dials
NOTHING = diagnose_messages.d0_nothing()


def own(project: Project) -> LocationsDials:
    """The module's dials. Settings the module refuses stop the check that reads them: D1 gives the line."""
    return shared_dials.own(project, dials.parse, RELAYS, NOTHING)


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
        raise CouldNotRun(shared_messages.o23_refused("", RELAYS))
    project.limit(shared_messages.o9_no_time_limit())
    try:
        return build_index(project.root, held, held.root_policy, project.matcher)
    except ConfigurationFailure as exc:
        raise CouldNotRun(shared_messages.o23_refused("", RELAYS)) from exc
