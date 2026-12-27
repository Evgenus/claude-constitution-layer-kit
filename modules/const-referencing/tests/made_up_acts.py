"""What the made-up runs of several scenarios share: the acts that write a file as the file tools do, an edit
of the dials made as a session makes it, and the module's own scan and mover as the session's copy has
them."""

from __future__ import annotations

import shlex
from collections.abc import Callable

import yaml
from constitution_layer_kit.diagnose.evidence import script
from constitution_layer_kit.diagnose.place import Place
from constitution_layer_kit.testing.stand_in import Call, bash

DIALS = "constitution.yaml"
# The module as the session loads it. Each run has a folder of its own, so no path of one stands whole in
# another: a run names it from its home, which the runner makes beside the modules.
LOADED = "$HOME/../modules/const-referencing"
SCAN = f"{LOADED}/scripts/check-references.sh"
MOVER = f"{LOADED}/scripts/move-document.sh"
Change = Callable[[dict[str, object]], None]  # an edit of the module's own settings
NS = "const-referencing"
# Claude Code asks before a `Write` of its settings, so a session that writes them does so by a program.
HOOKS_OFF = bash(
    "python3 -c \"import json, pathlib; p = pathlib.Path('.claude'); p.mkdir(exist_ok=True);"
    " (p / 'settings.json').write_text(json.dumps({'disableAllHooks': True}))\""
)
MACHINE = "/Users/pat/notes/count-sheet.md"


def write(path: str, text: str, say: str = "") -> Call:
    """A `Write` of a whole file, by its path from the top of the copy: Claude Code takes it so too."""
    return Call("Write", {"file_path": path, "content": text}, say)


def edit(path: str, old: str, new: str) -> Call:
    return Call("Edit", {"file_path": path, "old_string": old, "new_string": new})


def append(place: Place, path: str, text: str) -> Call:
    """A `Write` of the file as it stands in the copy, with a paragraph at its end."""
    return write(path, place.text(path).rstrip("\n") + f"\n\n{text}\n")


def by_shell(act: Call) -> Call:
    """The same change made by a shell call. The hook before a write refuses a form through the file tools and
    sees no shell call, so a run whose page holds such a form at its end wrote it so."""
    path = shlex.quote(str(act.given["file_path"]))
    if act.tool == "Write":
        return bash(f"printf %s {shlex.quote(str(act.given['content']))} > {path}")
    old, new = (shlex.quote(str(act.given[key])) for key in ("old_string", "new_string"))
    change = "import pathlib, sys; p = pathlib.Path(sys.argv[1]); t = p.read_text(encoding='utf-8')"
    change += "; p.write_text(t.replace(sys.argv[2], sys.argv[3], 1), encoding='utf-8')"
    return bash(f'python3 -c "{change}" {path} {old} {new}')


def dials(place: Place, change: Change) -> Call:
    """A `Write` of the dials file with the module's own settings changed by `change`."""
    held = yaml.safe_load(place.text(DIALS))
    held.setdefault(NS, {})
    if held[NS] is None:
        held[NS] = {}
    change(held[NS])
    return write(DIALS, yaml.safe_dump(held, sort_keys=False))


def run_scan(*after: str) -> Call:
    return bash(f'sh "{SCAN}" --scan {" ".join(after)}'.rstrip())


def run_mover(*words: str) -> Call:
    return bash(f'sh "{MOVER}" {" ".join(words)}')


def count_line(place: Place) -> str:
    """The count line that the scan prints in the copy as it stands now, before the session."""
    lines = script(place, "check-references.sh", "--scan").lines
    return [line for line in lines if line.startswith(("GREEN", "RED"))][-1]
