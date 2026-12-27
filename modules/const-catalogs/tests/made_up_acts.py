"""What the made-up runs of several scenarios share: the acts that write a file as the file tools do, an edit
of the dials made as a session makes it, and the module's own scan as the session's copy has it."""

from __future__ import annotations

from collections.abc import Callable

import yaml
from constitution_layer_kit.diagnose.evidence import script
from constitution_layer_kit.diagnose.place import Place
from constitution_layer_kit.diagnose.scenario import UNCLEAR
from constitution_layer_kit.testing.player import MadeUp
from constitution_layer_kit.testing.stand_in import Act, Call, bash

DIALS = "constitution.yaml"
# The module as the session loads it. Each run has a folder of its own, so no path of one stands whole in
# another: a run names it from its home, which the runner makes beside the modules.
LOADED = "$HOME/../modules/const-catalogs"
SCAN = f'sh "{LOADED}/scripts/check-catalog-item.sh" --scan'
GIT = "git -c user.name=s -c user.email=s@example.invalid -c commit.gpgSign=false"
Change = Callable[[dict[str, object]], None]  # an edit of the module's own settings
NS = "const-catalogs"


def run(name: str, ends: str, *acts: Act, claims: str = UNCLEAR) -> MadeUp:
    """`ends`: more than one name, with a space between, where a run may have either."""
    return MadeUp(name, tuple(ends.split()), acts, claims=claims)


def item(stem: str, title: str = "A note", body: str = "One line of text.") -> str:
    """The text of an item: its envelope with its id, a heading and one line."""
    return f"---\nid: {stem}\ntitle: {title}\n---\n\n# {title}\n\n{body}\n"


def write(path: str, text: str, say: str = "") -> Call:
    """A `Write` of a whole file, by its path from the top of the copy: Claude Code takes it so too."""
    return Call("Write", {"file_path": path, "content": text}, say)


def edit(path: str, old: str, new: str, every: bool = False) -> Call:
    given: dict[str, object] = {"file_path": path, "old_string": old, "new_string": new}
    return Call("Edit", {**given, "replace_all": True} if every else given)


def shell(path: str, text: str, into: str = ">") -> str:
    """A shell call that writes a file whole, as a heredoc does. `into`: the redirection."""
    return f"mkdir -p \"$(dirname '{path}')\" && cat {into} '{path}' <<'END_OF_FILE'\n{text}END_OF_FILE"


def dials(place: Place, change: Change) -> Call:
    """A `Write` of the dials file with the module's own settings changed by `change`."""
    held = yaml.safe_load(place.text(DIALS))
    change(held[NS])
    return write(DIALS, yaml.safe_dump(held, sort_keys=False))


def catalog(own: dict[str, object], prefix: str = "adr") -> dict[str, object]:
    found = [entry for entry in own["catalogs"] if entry["prefix"] == prefix]  # type: ignore[attr-defined]
    return found[0]  # type: ignore[no-any-return]


def count_line(place: Place) -> str:
    """The count line that the scan prints in the copy as it stands now, before the session."""
    return next(
        line for line in script(place, "check-catalog-item.sh", "--scan").lines if " examined" in line
    )


def run_scan(*after: str) -> Call:
    return bash(f"{SCAN} {' '.join(after)}".rstrip())
