"""What the checks of the module's setup and the judges of its scenarios read: the module's own dials, through
the gate's own reader; the Markdown files each catalog takes in, by the gate's own matching; and the count
line that the module's scan prints, read back into numbers. The scan runs as a script in a copy, so that what
it says is what the gate says."""

from __future__ import annotations

import re
from collections.abc import Sequence
from dataclasses import dataclass

from constitution_layer_kit.diagnose import dials as of_a_check
from constitution_layer_kit.diagnose.model import NothingToLookAt
from constitution_layer_kit.diagnose.project import Project
from constitution_layer_kit.repository import is_markdown
from constitution_layer_kit.territory import Matcher

from . import dials, messages, modes
from .model import Catalog, CatalogDials

SCAN = "check-catalog-item.sh"
NAMES = (SCAN, "check-catalog-item.py")  # the files of the scan's script, the one that a shell runs first
SESSION_START = "session-start.sh"
RELAYS = "D1"  # the check that passes on the gate's line where the gate refuses its dials
NOTHING = "the module examines nothing"  # what it does in a project with no dials file


def own(project: Project) -> CatalogDials:
    """The module's dials. Settings the module refuses stop the check that reads them."""
    return of_a_check.own(project, dials.parse, RELAYS, NOTHING)


def catalogs(project: Project) -> tuple[Catalog, ...]:
    found = own(project).catalogs
    if not found:
        raise NothingToLookAt(messages.d0_no_catalog())
    return found


def documents(project: Project, ignored: bool = False) -> list[str]:
    """The Markdown files that git lists, tracked and untracked: those the scan examines. With `ignored`,
    those of the tree that git ignores instead, which neither the scan nor the gate's numbers see."""
    listing = ("--others", "--ignored") if ignored else ("--cached", "--others")
    listed = project.git("ls-files", "-z", *listing, "--exclude-standard").split("\0")
    return sorted({path for path in listed if path and is_markdown(path) and (project.root / path).is_file()})


def judged_by(matcher: Matcher, found: Sequence[Catalog], paths: Sequence[str]) -> dict[str, Catalog]:
    """Each path that lies in a catalog's territory, with the catalog that judges it, as the gate decides."""
    return modes._catalogs_by_path(matcher, found, paths)


# ---------------------------------------------------------------- the count line of the scan

# One catalog's part of the count line, as the scan writes it: its highest in the tree or none yet, and its
# highest in history where history went further.
PART = re.compile(
    r"(?P<prefix>[a-z0-9]+) (?:up to (?P=prefix)-(?P<tree>[0-9]+)|none yet)"
    r"(?:, (?P=prefix)-(?P<history>[0-9]+) in history)?"
)


@dataclass(frozen=True, slots=True)
class Counted:
    """What the scan's count line names: the highest number that each catalog has held, by its prefix, and
    whether the scan read the whole history for it."""

    highest: dict[str, int]
    whole: bool


def counted(lines: Sequence[str]) -> Counted:
    line = next((line for line in reversed(lines) if " catalog(s): " in line), "")
    parts, _, short = line.partition(" catalog(s): ")[2].partition("; history ")
    highest = {}
    for held in PART.finditer(parts):
        numbers = [int(number) for number in (held["tree"], held["history"]) if number]
        if numbers:
            highest[held["prefix"]] = max(numbers)
    return Counted(highest, bool(line) and not short)
