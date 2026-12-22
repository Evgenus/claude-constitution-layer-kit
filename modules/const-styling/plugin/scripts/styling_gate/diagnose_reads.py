"""What the checks of the module's setup and the judges of its scenarios read: the module's own dials, through
the gate's own reader; the documents the scan covers and the ones each departure allows, by the gate's own
matching; the traces of a document, by the gate's own examination; and the project's CI files, read as text.
What the scan says comes from the scan itself, run as a script in a copy."""

from __future__ import annotations

import re
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass

from constitution_layer_kit.diagnose.model import CouldNotRun, NothingToLookAt
from constitution_layer_kit.diagnose.project import Project
from constitution_layer_kit.errors import ConfigurationFailure
from constitution_layer_kit.repository import is_markdown
from constitution_layer_kit.territory import Matcher

from . import checks, dials, messages
from .model import Departure, Signature, StylingDials

SCAN = "check-style.sh"
POINTER = "print-skill-pointer.sh"

# The CI files of the services these checks know, as git lists them.
CI = (
    r"\.github/(workflows/[^/]+|actions/.+)\.ya?ml|\.gitlab-ci\.yml|\.circleci/config\.yml|\.travis\.yml"
    r"|azure-pipelines\.yml|bitbucket-pipelines\.yml|\.buildkite/[^/]+\.ya?ml|Jenkinsfile"
)


def as_written(project: Project) -> Mapping[str, object]:
    """The module's settings as they stand in the dials file, before the module reads them."""
    try:
        if project.dials is None:
            raise NothingToLookAt(messages.d0_no_dials())
        return project.dials.own
    except ConfigurationFailure as exc:
        raise CouldNotRun(messages.d0_refused()) from exc


def own(project: Project) -> StylingDials:
    """The module's dials. Settings the module refuses stop the check that reads them: D1 gives the line."""
    try:
        return dials.parse(as_written(project))
    except ConfigurationFailure as exc:
        raise CouldNotRun(messages.d0_refused()) from exc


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


def traces(text: str) -> list[Signature]:
    """The signatures a document's text carries, once each, in the order the scan finds them first."""
    return list(dict.fromkeys(hit.signature for hit in checks.examine(text)))


def allowing(found: StylingDials, number: int) -> Departure:
    return found.departures[number - 1]


# ---------------------------------------------------------------- the project's other files


def texts(text: Callable[[str], str], paths: Sequence[str]) -> dict[str, str]:
    """Files with their text. A line that is a comment is left out, and a command broken over lines stands
    on one."""
    found = {path: re.sub(r"(?m)^\s*#.*$", "", text(path)) for path in paths}
    return {path: re.sub(r"\s*\\\n\s*|\n\s*(?=--\w)", " ", held) for path, held in found.items()}


def ci_files(project: Project) -> dict[str, str]:
    return texts(_text_of(project), [path for path in project.tracked if re.fullmatch(CI, path)])


def _text_of(project: Project) -> Callable[[str], str]:
    return lambda path: project.text(path) or ""


def scan_calls(project: Project) -> dict[str, list[str]]:
    """The lines that call the scan, in the CI files and in the files they name, one level deep."""
    return calls_in(project.tracked, _text_of(project), lambda path: (project.root / path).is_dir())


def calls_in(
    tracked: Sequence[str], text: Callable[[str], str], folder: Callable[[str], bool]
) -> dict[str, list[str]]:
    """The lines that call the scan, in the CI files among `tracked` and in the files they name, one level
    deep. `folder`: whether a tracked path is a folder, as a submodule is."""
    ci = texts(text, [path for path in tracked if re.fullmatch(CI, path)])
    whole = "\n".join(ci.values())
    called = [p for p in tracked if p in whole and p not in ci and not is_markdown(p) and not folder(p)]
    name = SCAN.removesuffix(".sh")
    lines = {
        path: [line for line in held.split("\n") if name in line]
        for path, held in {**texts(text, called), **ci}.items()
    }
    return {path: found for path, found in lines.items() if found}
