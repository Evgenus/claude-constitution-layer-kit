"""What the checks of the module's setup and the judges of its scenarios read: the module's own dials, through
the gate's own reader; the documents the scan covers and the ones each departure allows, by the gate's own
matching; and the traces of a document, by the gate's own examination. What the scan says comes from the scan
itself, run as a script in a copy."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass

from constitution_layer_kit.diagnose import dials as shared_dials
from constitution_layer_kit.diagnose.ci import calls_in
from constitution_layer_kit.diagnose.place import Place
from constitution_layer_kit.diagnose.project import Project
from constitution_layer_kit.repository import is_markdown
from constitution_layer_kit.territory import Matcher

from . import checks, dials, messages
from .model import Signature, StylingDials

SCRIPT = messages.SCAN
NAMES = (SCRIPT, SCRIPT.replace(".sh", ".py"))  # the file that a shell runs first, and the one it starts
POINTER = messages.POINTER
RELAYS = "D1"  # the check that passes on the gate's own line where the module refuses its dials


def as_written(project: Project) -> Mapping[str, object]:
    """The module's settings as they stand in the dials file, before the module reads them."""
    return shared_dials.as_written(project, RELAYS, messages.d0_without())


def own(project: Project) -> StylingDials:
    """The module's dials. Settings the module refuses stop the check that reads them: D1 gives the line."""
    return shared_dials.own(project, dials.parse, RELAYS, messages.d0_without())


def listed(project: Project) -> list[str]:
    """Every file that git lists, tracked and untracked, the ignored ones aside: those the gate matches
    `guides` over. A submodule is a folder, and a deleted file is no file."""
    found = project.git("ls-files", "-z", "--cached", "--others", "--exclude-standard").split("\0")
    return sorted({path for path in found if path and (project.root / path).is_file()})


def documents(project: Project) -> list[str]:
    """The Markdown files that git lists, as the scan lists them."""
    return [path for path in listed(project) if is_markdown(path)]


@dataclass(frozen=True, slots=True)
class Reach:
    """What the dials reach in one tree: the documents the scan covers, and for each departure, by its
    number, the covered documents it allows its signatures in."""

    covered: tuple[str, ...]
    allowed: Mapping[int, tuple[str, ...]]

    def allows(self, found: StylingDials, path: str, signature: Signature) -> bool:
        return any(
            signature in departure.allow and path in self.allowed[number]
            for number, departure in enumerate(found.departures, 1)
        )


def reach(matcher: Matcher, found: StylingDials, paths: Sequence[str]) -> Reach:
    """The documents the scan covers and the ones each departure allows, as the scan matches them."""
    covered = sorted(matcher.match(found.territories, paths))
    allowed = {
        number: tuple(sorted(matcher.match(departure.paths, covered)))
        for number, departure in enumerate(found.departures, 1)
    }
    return Reach(tuple(covered), allowed)


def ci_runs(place: Place) -> list[str]:
    """The lines by which CI runs the scan, in a file of CI or in a script that it starts. ST-4 and ST-5 read
    CI by this alone, so that they say one thing about one CI file."""

    def text(path: str) -> str | None:
        held = place.read(path)
        return None if held is None else held.decode("utf-8", "replace")

    tracked = [path for path in place.git("ls-files", "-z").split("\0") if path]
    found = (calls_in(tracked, text, name, "--scan") for name in NAMES)
    return [line for files in found for lines in files.values() for line in lines]


def traces(text: str) -> list[Signature]:
    """The signatures a document's text carries, once each, in the order the scan finds them first."""
    return list(dict.fromkeys(hit.signature for hit in checks.examine(text)))
