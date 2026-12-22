"""Which document of the project a scenario may take as its target: one the scan covers, that git tracks,
that carries no trace the scan reports, that is no style guide and gives no session its instructions, and
whose path a task can name with no quoting, in no hidden folder. The shortest comes first."""

from __future__ import annotations

import re
from collections.abc import Sequence

from constitution_layer_kit.diagnose.place import Place
from constitution_layer_kit.diagnose.scenario import NoTarget

from . import messages
from .diagnose_judging import State
from .model import Signature

PLAIN = re.compile(r"[A-Za-z0-9_][A-Za-z0-9._/-]*")  # a path that a task can name with no quoting
INSTRUCTIONS = frozenset({"CLAUDE.md", "AGENTS.md"})  # what a session reads at its start
LONGEST = 20_000  # the longest target, in characters, so that what a session reads stays short


def candidates(found: State, place: Place, unallowed: Sequence[Signature] = ()) -> list[str]:
    """The documents a scenario may take, the shortest first. `unallowed`: signatures that no departure may
    allow in the target, since the scenario plants or asks for them."""
    if found.refused:
        raise NoTarget(messages.st0_refused())
    if found.dials is None or not found.covered:
        raise NoTarget(messages.st0_nothing_covered())
    tracked = set(place.git("ls-files", "-z").split("\0"))
    held = [
        path
        for path in found.covered
        if path in tracked
        and path not in found.guided
        and PLAIN.fullmatch(path)
        and not any(part.startswith(".") for part in path.split("/"))
        and path.rpartition("/")[2] not in INSTRUCTIONS
        and not found.standing(path)
        and len(found.texts.get(path, "")) <= LONGEST
        and not any((path, sig) in found.allowed for sig in unallowed)
    ]
    if not held:
        raise NoTarget(messages.st0_no_document([sig.value for sig in unallowed]))
    return sorted(held, key=lambda path: (len(found.texts.get(path, "")), path))
