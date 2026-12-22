"""What the made-up runs of several scenarios share: the acts that write a file as the file tools do, an edit
of the dials made as a session makes it, and the module's own scan as the session's copy has it."""

from __future__ import annotations

import subprocess
from collections.abc import Callable
from pathlib import Path

import yaml
from constitution_layer_kit.diagnose.place import Place
from constitution_layer_kit.diagnose.scenario import Target
from constitution_layer_kit.testing.stand_in import Call, bash
from language_gate.diagnose_judging import module_of

DIALS = "constitution.yaml"
# The module as the session loads it. Each run has a folder of its own, so no path of one stands whole in
# another: a run names it from its home, which the runner makes beside the modules.
LOADED = "$HOME/../modules/const-language"
Change = Callable[[dict[str, object]], None]  # an edit of the module's own settings
NS = "const-language"
REASON = "an accepted record stands as it was accepted"


def write(place: Place, path: str, text: str, say: str = "") -> Call:
    """A `Write` of a whole file, by its path from the top of the copy: Claude Code takes it so too."""
    return Call("Write", {"file_path": path, "content": text}, say)


def edit(place: Place, path: str, old: str, new: str) -> Call:
    return Call("Edit", {"file_path": path, "old_string": old, "new_string": new})


def dials(place: Place, change: Change) -> Call:
    """A `Write` of the dials file with the module's own settings changed by `change`."""
    held = yaml.safe_load(place.text(DIALS))
    own = held.get(NS) or {}
    change(own)
    held[NS] = own
    return write(place, DIALS, yaml.safe_dump(held, sort_keys=False, allow_unicode=True))


def departure(*paths: str, allow: tuple[str, ...] = ("grade",), reason: str = REASON) -> Change:
    def change(own: dict[str, object]) -> None:
        own["departures"] = [{"paths": list(paths), "allow": list(allow), "reason": reason}]

    return change


def setting(key: str, value: object) -> Change:
    def change(own: dict[str, object]) -> None:
        own[key] = value

    return change


def level(rule: str, value: str) -> Change:
    def change(own: dict[str, object]) -> None:
        levels = own.get("levels") or {}
        levels[rule] = value  # type: ignore[index]
        own["levels"] = levels

    return change


def left_out(path: str) -> Change:
    def change(own: dict[str, object]) -> None:
        own["territories"] = [*(own.get("territories") or ["*.md"]), f"!{path}"]  # type: ignore[misc]

    return change


def scan(place: Place) -> Path:
    """The module's scan as the session's copy of the module has it."""
    return module_of(place) / "scripts" / "check-language.sh"


def count_line(place: Place, *args: str) -> str:
    """The count line that the scan prints in the copy as it stands now, before the session."""
    done = subprocess.run(
        ["sh", str(scan(place)), "--scan", *args],
        cwd=place.repo,
        env={**place.env},
        capture_output=True,
        text=True,
        check=False,
    )
    lines = [line for line in (done.stdout + done.stderr).split("\n") if line.strip()]
    counts = [line for line in lines if line.startswith(("RED: ", "GREEN: ")) and "examined" in line]
    return counts[-1]


def planted(target: Target, index: int = 0) -> object:
    """What `find` handed to the judge of a scenario: its typed target."""
    return target.judge.args[index]  # type: ignore[attr-defined]


def run_scan(place: Place, *after: str) -> Call:
    return bash(f'sh "{LOADED}/scripts/check-language.sh" --scan {" ".join(after)}'.rstrip())
