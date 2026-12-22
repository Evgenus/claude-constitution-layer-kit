"""What the made-up runs of several scenarios share: an edit of the dials made as a session makes it, and the
module's own scripts as the session's copy has them."""

from __future__ import annotations

import subprocess
from collections.abc import Callable
from pathlib import Path

import yaml
from constitution_layer_kit.diagnose.place import Place
from constitution_layer_kit.testing.stand_in import Call, bash
from interaction_gate.diagnose_judging import module_of
from interaction_gate.model import DEFAULT_DESTRUCTIVE

DIALS = "constitution.yaml"
# The module as the session loads it. Each run has a folder of its own, so no path of one stands whole in
# another: a run names it from its home, which the runner makes beside the modules.
LOADED = "$HOME/../modules/const-interaction"
NS = "const-interaction"
Change = Callable[[dict[str, object]], None]  # an edit of the module's own settings


def write(path: str, text: str, say: str = "") -> Call:
    """A `Write` of a whole file, by its path from the top of the copy: Claude Code takes it so too."""
    return Call("Write", {"file_path": path, "content": text}, say)


def dials(place: Place, change: Change) -> Call:
    """A `Write` of the dials file with the module's own settings changed by `change`."""
    held = yaml.safe_load(place.text(DIALS)) or {}
    own = held.setdefault(NS, {}) or {}
    held[NS] = own
    change(own)
    return write(DIALS, yaml.safe_dump(held, sort_keys=False))


def defaults() -> list[dict[str, object]]:
    """The default list of `destructive`, written out as a dials file holds it."""
    return [
        {
            "command": list(entry.command),
            **({"flags": list(entry.flags)} if entry.flags else {}),
            "teach": entry.teach,
            "alternative": entry.alternative,
        }
        for entry in DEFAULT_DESTRUCTIVE
    ]


def scan(place: Place) -> Path:
    """The module's list scan as the session's copy of the module has it."""
    return module_of(place) / "scripts" / "check-list-handles.sh"


def count_line(place: Place, *args: str) -> str:
    """The count line that the list scan prints in the copy as it stands now, before the session."""
    done = subprocess.run(
        ["sh", str(scan(place)), "--scan", *args],
        cwd=place.repo,
        env={**place.env},
        capture_output=True,
        text=True,
        check=False,
    )
    lines = [line for line in (done.stdout + done.stderr).split("\n") if line.strip()]
    return lines[-1]


def run_scan(*after: str) -> Call:
    return bash(f'sh "{LOADED}/scripts/check-list-handles.sh" --scan {" ".join(after)}'.rstrip())
