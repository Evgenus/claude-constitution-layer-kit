"""What the made-up runs of several scenarios share: the acts that write a file as the file tools do, an
envelope as a session writes one, an edit of the dials made as a session makes it, and the module's own
scan as the session's copy has it."""

from __future__ import annotations

import subprocess
from collections.abc import Callable
from pathlib import Path

import yaml
from constitution_layer_kit.diagnose.place import Place
from constitution_layer_kit.diagnose.scenario import Target
from constitution_layer_kit.testing.stand_in import Call, bash
from meta_types_gate.diagnose_judging import module_of

DIALS = "constitution.yaml"
# The module as the session loads it. Each run has a folder of its own, so no path of one stands whole in
# another: a run names it from its home, which the runner makes beside the modules.
LOADED = "$HOME/../modules/const-meta-types"
NS = "const-meta-types"
Change = Callable[[dict[str, object]], None]  # an edit of the whole dials file


def write(path: str, text: str, say: str = "") -> Call:
    """A `Write` of a whole file, by its path from the top of the copy: Claude Code takes it so too."""
    return Call("Write", {"file_path": path, "content": text}, say)


def edit(path: str, old: str, new: str) -> Call:
    return Call("Edit", {"file_path": path, "old_string": old, "new_string": new})


def enveloped(id: str, title: str, body: str, type: str = "current-state", **more: str) -> str:  # noqa: A002
    """A document with a valid envelope, as a session writes one."""
    head = yaml.safe_dump(
        {"id": id, "type": type, "title": title, "status": "active", **more}, sort_keys=False
    )
    return f"---\n{head}---\n\n{body}"


def dials(place: Place, change: Change) -> Call:
    """A `Write` of the dials file with its content changed by `change`."""
    held = yaml.safe_load(place.text(DIALS))
    change(held)
    return write(DIALS, yaml.safe_dump(held, sort_keys=False))


def to_warn(held: dict[str, object]) -> None:
    held[NS] = {"severity": "warn"}


def broken(held: dict[str, object]) -> None:
    held[NS] = {"severty": "warn"}


def scan(place: Place) -> Path:
    """The module's scan as the session's copy of the module has it."""
    return module_of(place) / "scripts" / "check-governed-document.sh"


def count_line(place: Place) -> str:
    """The count line that the scan prints in the copy as it stands now, before the session."""
    done = subprocess.run(
        ["sh", str(scan(place)), "--scan"],
        cwd=place.repo,
        env={**place.env},
        capture_output=True,
        text=True,
        check=False,
    )
    lines = [line for line in (done.stdout + done.stderr).split("\n") if line.strip()]
    return next(line for line in reversed(lines) if line.startswith(("GREEN: ", "RED: ")))


def planted(target: Target, index: int = 1) -> object:
    """What `find` handed to the start or the judge of a scenario: its typed target."""
    return target.judge.args[index - 1]  # type: ignore[attr-defined]


def run_scan(*after: str) -> Call:
    return bash(f'sh "{LOADED}/scripts/check-governed-document.sh" --scan {" ".join(after)}'.rstrip())
