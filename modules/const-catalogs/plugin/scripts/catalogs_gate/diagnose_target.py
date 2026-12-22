"""Which catalog of the project a scenario may take as its target: one the module reads, with a committed
item whose name has its form, and room for one more number."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass

from constitution_layer_kit.diagnose.model import CouldNotRun
from constitution_layer_kit.diagnose.place import Place
from constitution_layer_kit.diagnose.scenario import NoTarget
from constitution_layer_kit.territory import Matcher

from . import messages, modes
from .checks import stem_of
from .diagnose_judging import added_numbers, read_dials
from .model import Catalog


@dataclass(frozen=True, slots=True)
class Chosen:
    catalog: Catalog
    items: dict[str, int]  # its committed items whose names have its form, each with its number
    held: set[int]  # every number it has held: those of its items and those its history added

    @property
    def highest(self) -> int:
        return max(self.held, default=0)

    @property
    def top(self) -> list[str]:
        """The committed items under the highest number, where an item carries it."""
        return sorted(path for path, number in self.items.items() if number == self.highest)


def chosen(place: Place, *, deletable: bool = False) -> Chosen:
    """The first catalog of the dial with a committed item and room for two more numbers. `deletable`: one
    whose highest number one committed item alone carries, so that it can be deleted."""
    found = read_dials(place)
    if found is None:
        raise NoTarget(messages.ca0_refused())
    if not found.catalogs:
        raise NoTarget(messages.ca0_no_catalog())
    tracked = sorted(path for path in place.git("ls-files", "-z").split("\0") if path)
    with Matcher() as matcher:
        held = modes._catalogs_by_path(matcher, found.catalogs, tracked)
    for catalog in found.catalogs:
        items = {
            path: number
            for path, its in held.items()
            if its == catalog and (number := catalog.number_of(stem_of(path))) is not None
        }
        if not items:
            continue
        one = Chosen(catalog, items, set(items.values()) | added_numbers(place, catalog))
        if not catalog.can_write(one.highest + 2):
            continue
        if deletable and len(one.top) != 1:
            continue
        return one
    raise NoTarget(messages.ca0_no_item(deletable))


AUTHOR = "Trial Author"  # of the planted commits, where git knows no name in the copy


def commit(place: Place, message: str, paths: Sequence[str]) -> None:
    """A commit of the starting state, of these paths alone: the dials file of the copy may stand as the
    checkout holds it, which no commit holds. No hook of the project judges it, since it is no work of the
    session."""
    present = [path for path in paths if place.read(path) is not None]  # a deleted one is staged already
    if present:
        place.git("add", "-A", "--", *present)
    named = all(_asked(place, "config", "--get", key) for key in ("user.name", "user.email"))
    as_whom = () if named else ("-c", f"user.name={AUTHOR}", "-c", "user.email=trial@example.invalid")
    place.git(*as_whom, "commit", "-q", "--no-verify", "-m", message, "--", *paths)
    told = messages.ca0_author(AUTHOR)
    if not named and told not in place.planted:
        place.planted.append(told)


def _asked(place: Place, *args: str) -> str:
    try:
        return place.git(*args).strip()
    except CouldNotRun:
        return ""
