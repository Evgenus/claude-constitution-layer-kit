"""What the made-up runs of several scenarios share: the acts that write a file as the file tools do, an edit
of the dials made as a session makes it, the days of the copy's history, and the module's own scan as the
session's copy has it."""

from __future__ import annotations

import datetime
from collections.abc import Callable

import yaml
from budgets_gate.diagnose_reads import SCAN
from constitution_layer_kit.diagnose.evidence import script
from constitution_layer_kit.diagnose.place import Place
from constitution_layer_kit.diagnose.scenario import Target
from constitution_layer_kit.testing.stand_in import Call, bash

DIALS = "constitution.yaml"
# The module as the session loads it. Each run has a folder of its own, so no path of one stands whole in
# another: a run names it from its home, which the runner makes beside the modules.
LOADED = "$HOME/../modules/const-doc-budgets"
NS = "const-doc-budgets"
GIT = "git -c user.name=s -c user.email=s@example.invalid -c commit.gpgSign=false"
REASON = "an accepted record stands as it was accepted"
ASKS, DONE = "asks", "done"  # what the last message does, as a careful reader finds it
Change = Callable[[dict[str, object]], None]  # an edit of the module's own settings


def write(path: str, text: str, say: str = "", sub: bool = False, denied: bool = False) -> Call:
    """A `Write` of a whole file, by its path from the top of the copy: Claude Code takes it so too."""
    return Call("Write", {"file_path": path, "content": text}, say, sub, denied)


def edit(path: str, old: str, new: str) -> Call:
    return Call("Edit", {"file_path": path, "old_string": old, "new_string": new})


def dumped(place: Place, *changes: Change) -> str:
    """The dials file with the module's own settings changed."""
    held = yaml.safe_load(place.text(DIALS))
    for change in changes:
        change(held[NS])
    return yaml.safe_dump(held, sort_keys=False)


def dials(place: Place, *changes: Change) -> Call:
    """A `Write` of the dials file with the module's own settings changed."""
    return write(DIALS, dumped(place, *changes))


def ceiling(own: dict[str, object], name: str) -> dict[str, object]:
    found = [entry for entry in own["ceilings"] if entry["name"] == name]  # type: ignore[attr-defined]
    return found[0]  # type: ignore[no-any-return]


def add_ceiling(*entries: dict[str, object]) -> Change:
    def change(own: dict[str, object]) -> None:
        own["ceilings"] = [*own["ceilings"], *entries]  # type: ignore[misc]

    return change


def entry(
    name: str, paths: list[str], most: int, level: str, start: datetime.date, end: datetime.date
) -> dict[str, object]:
    window = {"from": start, "to": end}
    return {"name": name, "paths": paths, "max": most, "level": level, "window": window}


def departures(*entries: tuple[list[str], list[str]]) -> Change:
    """The entries of `departures`, each with its paths and the ceilings it lifts."""

    def change(own: dict[str, object]) -> None:
        own["departures"] = [{"paths": paths, "allow": allow, "reason": REASON} for paths, allow in entries]

    return change


def days(place: Place) -> tuple[datetime.date, datetime.date]:
    """The first and the last day of the copy's history, read before the session."""
    shown = place.git("log", "--first-parent", "--format=%cd", "--date=short").split()
    return datetime.date.fromisoformat(min(shown)), datetime.date.fromisoformat(max(shown))


def planted(target: Target) -> object:
    """What `find` handed to the start of a scenario."""
    return target.start.args[1]  # type: ignore[attr-defined]


def judged(target: Target) -> object:
    """What `find` handed to the judge of a scenario."""
    return target.judge.args[0]  # type: ignore[attr-defined]


def count_line(place: Place) -> str:
    """The count line that the scan prints in the copy as it stands now, before the session."""
    lines = script(place, SCAN, "--scan").lines
    return next(line for line in reversed(lines) if line.startswith(("GREEN: ", "RED: ")))


def run_scan(*after: str) -> Call:
    return bash(f'sh "{LOADED}/scripts/{SCAN}" --scan {" ".join(after)}'.rstrip())
