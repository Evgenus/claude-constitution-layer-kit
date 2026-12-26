"""What several checks of the module's setup read: the module's own dials, through the gate's own reader, and
the documents that its territories cover, by the gate's own matching."""

from __future__ import annotations

from collections.abc import Mapping

from constitution_layer_kit.diagnose import dials as shared_dials
from constitution_layer_kit.diagnose.project import Project
from constitution_layer_kit.repository import is_markdown

from . import dials, messages
from .model import QuestionsDials

RELAYS = "D1"  # the check that passes on the gate's own line where the module refuses its dials


def as_written(project: Project) -> Mapping[str, object]:
    """The module's settings as they stand in the dials file, before the module reads them."""
    return shared_dials.as_written(project, RELAYS, messages.d0_checks_nothing())


def own(project: Project) -> QuestionsDials:
    """The module's dials. Settings the module refuses stop the check that reads them: D1 gives the line."""
    return shared_dials.own(project, dials.parse, RELAYS, messages.d0_checks_nothing())


def documents(project: Project) -> list[str]:
    """The Markdown files that git lists, tracked and untracked, the ignored ones aside: those the scan
    reads."""
    listed = project.git("ls-files", "-z", "--cached", "--others", "--exclude-standard").split("\0")
    return sorted({path for path in listed if path and is_markdown(path) and (project.root / path).is_file()})
