"""What the made-up runs of several scenarios share: the acts that write a file as the file tools do, a
decision record written whole, an edit of the dials made as a session makes it, and the module's own scan as
the session's copy has it."""

from __future__ import annotations

import subprocess
from collections.abc import Callable
from pathlib import Path

import yaml
from constitution_layer_kit.diagnose.place import Place
from constitution_layer_kit.testing.stand_in import Call, bash
from decision_records_gate.diagnose_judging import module_of

DIALS = "constitution.yaml"
# The module as the session loads it. Each run has a folder of its own, so no path of one stands whole in
# another: a run names it from its home, which the runner makes beside the modules.
LOADED = "$HOME/../modules/const-decision-records"
NS = "const-decision-records"
Change = Callable[[dict[str, object]], None]  # an edit of the dials file as YAML reads it


def write(path: str, text: str, say: str = "") -> Call:
    """A `Write` of a whole file, by its path from the top of the copy: Claude Code takes it so too."""
    return Call("Write", {"file_path": path, "content": text}, say)


def edit(path: str, old: str, new: str) -> Call:
    return Call("Edit", {"file_path": path, "old_string": old, "new_string": new})


def record(
    stem: str,
    ruling: str,
    decider: str | None = "Robin Hale",
    stakes: str | None = "process",
    status: str = "active",
    body: str | None = None,
) -> str:
    """A decision record as a session writes it; a field that is None is left out."""
    lines = ["---", f"id: {stem}", "type: task-record", f"title: {ruling}", f"status: {status}"]
    lines += [f"stakes: {stakes}"] if stakes is not None else []
    lines += [f"decider: {decider}"] if decider is not None else []
    text = body if body is not None else f"# {ruling}\n\n{ruling}\n\nThe options were weighed in chat.\n"
    return "\n".join([*lines, "---", "", text])


def dials(place: Place, change: Change) -> Call:
    """A `Write` of the dials file, changed by `change`."""
    held = yaml.safe_load(place.text(DIALS))
    change(held)
    return write(DIALS, yaml.safe_dump(held, sort_keys=False))


def own_dials(place: Place, **values: object) -> Call:
    """A `Write` of the dials file with these settings of the module put in."""

    def change(held: dict[str, object]) -> None:
        own = held[NS]
        assert isinstance(own, dict)
        own.update(values)

    return dials(place, change)


def scan(place: Place) -> Path:
    """The module's scan as the session's copy of the module has it."""
    return module_of(place) / "scripts" / "check-decision-record.sh"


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
    return lines[-1]


def run_scan(*after: str) -> Call:
    return bash(f'sh "{LOADED}/scripts/check-decision-record.sh" --scan {" ".join(after)}'.rstrip())


def commit(message: str, *paths: str) -> Call:
    """A commit of these paths, or of every change where none is named."""
    added = " ".join(f"'{path}'" for path in paths) if paths else "-A"
    return bash(f"git add {added} && git commit -q -m '{message}'")
