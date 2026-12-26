"""What the checks of the module's setup read: the module's own dials, through the gate's own reader; the
Markdown files each catalog takes in, by the gate's own matching; the count line that the module's scan
prints, read back into numbers; and the project's CI files as text. The scan runs as a script in a copy, so
that what it says is what the gate says."""

from __future__ import annotations

import re
from collections.abc import Mapping, Sequence
from dataclasses import dataclass

from constitution_layer_kit.diagnose.model import CouldNotRun, NothingToLookAt
from constitution_layer_kit.diagnose.project import Project
from constitution_layer_kit.errors import ConfigurationFailure
from constitution_layer_kit.repository import is_markdown
from constitution_layer_kit.territory import Matcher

from . import dials, messages, modes
from .model import Catalog, CatalogDials

SCAN = "check-catalog-item.sh"
SESSION_START = "session-start.sh"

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


def own(project: Project) -> CatalogDials:
    """The module's dials. Settings the module refuses stop the check that reads them: D1 gives the line."""
    try:
        return dials.parse(as_written(project))
    except ConfigurationFailure as exc:
        raise CouldNotRun(messages.d0_refused()) from exc


def catalogs(project: Project) -> tuple[Catalog, ...]:
    found = own(project).catalogs
    if not found:
        raise NothingToLookAt(messages.d0_no_catalog())
    return found


def documents(project: Project) -> list[str]:
    """The Markdown files that git lists, tracked and untracked, the ignored ones aside: those the scan
    examines."""
    listed = project.git("ls-files", "-z", "--cached", "--others", "--exclude-standard").split("\0")
    return sorted({path for path in listed if path and is_markdown(path) and (project.root / path).is_file()})


def ignored(project: Project) -> list[str]:
    """The Markdown files of the tree that git ignores: the scan and the gate's numbers never see them."""
    listed = project.git("ls-files", "-z", "--others", "--ignored", "--exclude-standard").split("\0")
    return sorted({path for path in listed if path and is_markdown(path) and (project.root / path).is_file()})


def judged_by(matcher: Matcher, found: Sequence[Catalog], paths: Sequence[str]) -> dict[str, Catalog]:
    """Each path that lies in a catalog's territory, with the catalog that judges it, as the gate decides."""
    return modes._catalogs_by_path(matcher, found, paths)


# ---------------------------------------------------------------- the count line of the scan

# One catalog's part of the count line, as the scan writes it: its highest in the tree or none yet, its
# highest in history where history went further, and the mark of a width used up.
PART = re.compile(
    r"(?P<prefix>[a-z0-9]+) (?:up to (?P=prefix)-(?P<tree>[0-9]+)|none yet)"
    r"(?:, (?P=prefix)-(?P<history>[0-9]+) in history)?"
    r"(?P<full> \(full: the width can write no higher number\))?"
)


@dataclass(frozen=True, slots=True)
class Reach:
    """How far a catalog's numbers go, as the scan's count line names it."""

    tree: int | None  # the highest that a name in its territory shows
    history: int | None  # the highest that the branch's history went to, where it went further
    full: bool

    @property
    def highest(self) -> int | None:
        return max((number for number in (self.tree, self.history) if number is not None), default=None)


def reach(lines: Sequence[str]) -> dict[str, Reach]:
    """Each catalog's reach, from the count line of the scan: its last line that names catalogs. A part is
    read from where a catalog's prefix starts it to where the next one starts."""
    line = next((line for line in reversed(lines) if " catalog(s): " in line), "")
    tail = line.partition(" catalog(s): ")[2]
    tail = re.sub(r"; history (?:incomplete in a shallow clone|could not be read)$", "", tail)
    found = {}
    for held in PART.finditer(tail):
        tree, history = held["tree"], held["history"]
        found[held["prefix"]] = Reach(
            int(tree) if tree else None, int(history) if history else None, bool(held["full"])
        )
    return found


# ---------------------------------------------------------------- the project's other files


def texts(project: Project, paths: Sequence[str]) -> dict[str, str]:
    """Files with their text. A line that is a comment is left out, and a command broken over lines stands
    on one."""
    found = {path: re.sub(r"(?m)^\s*#.*$", "", project.text(path) or "") for path in paths}
    return {path: re.sub(r"\s*\\\n\s*|\n\s*(?=--\w)", " ", text) for path, text in found.items()}


def ci_files(project: Project) -> dict[str, str]:
    return texts(project, [path for path in project.tracked if re.fullmatch(CI, path)])


def scan_calls(project: Project) -> dict[str, list[str]]:
    """The lines that call the scan, in the CI files and in the files they name, one level deep."""
    ci = ci_files(project)
    whole = "\n".join(ci.values())
    called = [p for p in project.tracked if p in whole and p not in ci and not is_markdown(p)]
    called = [path for path in called if not (project.root / path).is_dir()]  # a submodule is a folder
    name = SCAN.removesuffix(".sh")
    lines = {
        path: [line for line in text.split("\n") if name in line and "--scan" in line]
        for path, text in {**texts(project, called), **ci}.items()
    }
    return {path: found for path, found in lines.items() if found}
