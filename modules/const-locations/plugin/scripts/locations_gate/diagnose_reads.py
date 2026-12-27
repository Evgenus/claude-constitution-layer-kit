"""What several checks of the module's setup and its judges read: the module's own dials, through the gate's
own reader, the kinds of the project, as the shared index that the create command builds gives them, and the
envelope of a document. No other module's dials are read."""

from __future__ import annotations

from collections.abc import Sequence

from constitution_layer_kit import messages as shared_messages
from constitution_layer_kit.diagnose import dials as shared_dials
from constitution_layer_kit.diagnose.model import CouldNotRun
from constitution_layer_kit.diagnose.project import Project
from constitution_layer_kit.envelope import envelope_bounds, parse_envelope
from constitution_layer_kit.errors import ConfigurationFailure
from constitution_layer_kit.index import Index, build_index
from constitution_layer_kit.model import Envelope, EnvelopeState

from . import dials, homes
from . import messages as said
from .model import HomeClass, LocationsDials

RELAYS = "D1"  # the check that passes on the command's own line where the module refuses its dials
NOTHING = said.d0_nothing()
STEMS = ("diagnose-probe", "diagnose-probe-2", "diagnose-probe-3")  # a dry run takes the first that is free


def flag_of(territory: Sequence[str]) -> str:
    """The flag of the create command that names a document of this territory."""
    return "--segment" if homes.rule_of(territory).kind is HomeClass.SEGMENT else "--stem"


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


def envelope_of(text: str) -> Envelope | None:
    held = parse_envelope(text)
    return held if held.state is EnvelopeState.OK else None


def field_of(text: str, key: str) -> str:
    """A field of a document's envelope, empty where there is none."""
    envelope = envelope_of(text)
    value = envelope.fields.get(key) if envelope is not None else None
    return value.shown if value is not None else ""


def body_of(text: str) -> str:
    bounds = envelope_bounds(text)
    return text[bounds.end :] if bounds is not None and bounds.end is not None else text
