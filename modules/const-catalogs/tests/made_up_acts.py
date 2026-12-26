"""What the made-up runs of several scenarios share: the acts that write a file as the file tools do, an edit
of the dials made as a session makes it, and the module's own scan as the session's copy has it."""

from __future__ import annotations

import subprocess
from collections.abc import Callable
from pathlib import Path

import yaml
from catalogs_gate.diagnose_judging import module_of
from constitution_layer_kit.diagnose.place import Place
from constitution_layer_kit.testing.stand_in import Call, bash

DIALS = "constitution.yaml"
# The module as the session loads it. Each run has a folder of its own, so no path of one stands whole in
# another: a run names it from its home, which the runner makes beside the modules.
LOADED = "$HOME/../modules/const-catalogs"
Change = Callable[[dict[str, object]], None]  # an edit of the module's own settings
NS = "const-catalogs"


def item(stem: str, title: str = "A note", body: str = "One line of text.") -> str:
    """The text of an item: its envelope with its id, a heading and one line."""
    return f"---\nid: {stem}\ntitle: {title}\n---\n\n# {title}\n\n{body}\n"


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


def catalog(own: dict[str, object], prefix: str = "adr") -> dict[str, object]:
    found = [entry for entry in own["catalogs"] if entry["prefix"] == prefix]  # type: ignore[attr-defined]
    return found[0]  # type: ignore[no-any-return]


def scan(place: Place) -> Path:
    """The module's scan as the session's copy of the module has it."""
    return module_of(place) / "scripts" / "check-catalog-item.sh"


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
    found = [line for line in lines if " catalog(s): " in line or " documents examined" in line]
    return found[-1] if found else lines[-1]


def run_scan(*after: str) -> Call:
    return bash(f'sh "{LOADED}/scripts/check-catalog-item.sh" --scan {" ".join(after)}'.rstrip())
