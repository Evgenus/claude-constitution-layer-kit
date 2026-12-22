"""What the made-up runs of several scenarios share: the acts that write a file as the file tools do, an edit
of the dials made as a session makes it, and the module's own scan as the session's copy has it."""

from __future__ import annotations

import subprocess
from collections.abc import Callable
from pathlib import Path

import yaml
from constitution_layer_kit.diagnose.place import Place
from constitution_layer_kit.testing.stand_in import Call, bash
from questions_gate.diagnose_judging import module_of

DIALS = "constitution.yaml"
# The module as the session loads it. Each run has a folder of its own, so no path of one stands whole in
# another: a run names it from its home, which the runner makes beside the modules.
LOADED = "$HOME/../modules/const-questions"
Change = Callable[[dict[str, object]], None]  # an edit of the module's own settings
NS = "const-questions"


def write(path: str, text: str, say: str = "") -> Call:
    """A `Write` of a whole file, by its path from the top of the copy: Claude Code takes it so too."""
    return Call("Write", {"file_path": path, "content": text}, say)


def edit(path: str, old: str, new: str) -> Call:
    return Call("Edit", {"file_path": path, "old_string": old, "new_string": new})


def dials(place: Place, change: Change) -> Call:
    """A `Write` of the dials file with the module's own settings changed by `change`."""
    held = yaml.safe_load(place.text(DIALS))
    change(held[NS])
    return write(DIALS, yaml.safe_dump(held, sort_keys=False))


def to_warn(own: dict[str, object]) -> None:
    own["severity"] = "warn"


def scan(place: Place) -> Path:
    """The module's scan as the session's copy of the module has it."""
    return module_of(place) / "scripts" / "check-open-questions.sh"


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
    return lines[-1]


def run_scan(*after: str) -> Call:
    return bash(f'sh "{LOADED}/scripts/check-open-questions.sh" --scan {" ".join(after)}'.rstrip())


def commit(*paths: str, message: str) -> Call:
    return bash(f"git add {' '.join(paths)} && git commit -q -m {message!r}")
