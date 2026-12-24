"""The module's own dials as a check of its setup reads them: as they stand in the dials file, and as the
module's gate reads them. Dials that the gate refuses stop the check, with the gate's own line."""

from __future__ import annotations

from collections.abc import Callable, Mapping
from typing import TypeVar

from .. import messages
from ..errors import ConfigurationFailure
from .model import CouldNotRun, NothingToLookAt
from .project import Project

Own = Mapping[str, object]
Dials = TypeVar("Dials")
NOTHING = "the module does nothing"  # what most modules do without a dials file


def as_written(project: Project, relayed_by: str = "", without: str = NOTHING) -> Own:
    """The module's block of the dials file, before the module reads it. Without a file there is nothing to
    look at: `without` says what the module then does. Where the file is refused, the reason holds the whole
    line of the gate with its fix, or names the check that passes that line on, `relayed_by`."""
    return own(project, lambda held: held, relayed_by, without)


def own(  # noqa: UP047 (the pinned mypy, 1.8.0, does not read the newer form)
    project: Project, parse: Callable[[Own], Dials], relayed_by: str = "", without: str = NOTHING
) -> Dials:
    """The module's dials, by the reader of its gate, `parse`."""
    try:
        if project.dials is None:
            raise NothingToLookAt(messages.o23_no_dials(without))
        return parse(project.dials.own)
    except ConfigurationFailure as exc:
        raise CouldNotRun(messages.o23_refused(exc.broken.render(), relayed_by)) from exc
