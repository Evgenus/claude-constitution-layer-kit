"""This module's own structures: its dials and the keys of its findings."""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum

DEFAULT_TERRITORIES = ("*.md",)
DEFAULT_MARKERS = ("[decide:", "TODO", "TBD", "FIXME")
ACCEPTED = "accepted"  # the dial of the behaviours the project means, which the diagnosis alone judges


class Key(StrEnum):
    """Stable handles of this module's findings."""

    Q1 = "Q1"  # a line of a covered document carries an open-question marker
    Q2 = "Q2"  # the dial territories is set and matches no Markdown file git lists


@dataclass(frozen=True, slots=True)
class QuestionsDials:
    territories: tuple[str, ...]
    markers: tuple[str, ...]


@dataclass(frozen=True, slots=True)
class Hit:
    """A marker found on a line: where, which, and the line from the marker on."""

    line: int
    marker: str
    text: str
