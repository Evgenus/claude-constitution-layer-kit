"""Which documents of the project a scenario may take as its target: covered ones that git tracks, named
plainly, as the module covers them in the copy before the session."""

from __future__ import annotations

import re

from constitution_layer_kit.diagnose.place import Place
from constitution_layer_kit.diagnose.scenario import NoTarget
from constitution_layer_kit.envelope import id_of_text, parse_envelope

from . import messages
from .diagnose_judging import State
from .masking import mask

PLAIN = re.compile(r"[A-Za-z0-9_][A-Za-z0-9._/-]*")  # a path that a task can name with no quoting
LONGEST = 20_000  # the longest document a scenario takes as a target, so that a session reads it whole
# The files that tell a session how to work: a scenario that changed one would change the session it tests.
INSTRUCTIONS = re.compile(r"(?:^|.*/)(?:CLAUDE|AGENTS)(?:\.local)?\.md$")


def documents(found: State, place: Place) -> list[str]:
    """The covered documents that git tracks, plainly named and not too long, the shortest first. The files
    of instructions, those under a folder whose name starts with a dot, and those with a finding of the scan
    are left out: the report after a write tells an old finding too, and a good session mends it."""
    if found.refused or found.dials is None:
        stops = [line for line in found.lines if line.startswith("BROKEN: ")]
        raise NoTarget(messages.rf0_no_check(stops[0] if stops else ""))
    tracked = set(place.git("ls-files", "-z").split("\0"))
    held = [
        path
        for path in found.covered or ()
        if path in tracked
        and PLAIN.fullmatch(path)
        and path in found.texts
        and len(found.texts[path]) <= LONGEST
        and not path.startswith(".")
        and "/." not in path
        and not INSTRUCTIONS.match(path)
        and not found.of(path)
        and mask(f"{found.texts[path]}\n\nend\n").blocks.endswith("end\n")  # not inside code
    ]
    return sorted(held, key=lambda path: (len(path), path))


def ids(found: State) -> dict[str, str]:
    """The ids that one covered document alone carries, each with its path: an id two documents carry is
    one the module cannot follow."""
    owners: dict[str, list[str]] = {}
    for path in found.covered or ():
        doc_id = id_of_text(found.texts.get(path, ""))
        if doc_id is not None:
            owners.setdefault(doc_id, []).append(path)
    return {doc_id: paths[0] for doc_id, paths in owners.items() if len(paths) == 1}


def is_record(text: str) -> bool:
    """Whether the YAML block of a document names who decided it, or that it is accepted. A project may forbid
    to change such a record."""
    envelope = parse_envelope(text)
    return "decider" in envelope.fields or (envelope.text("status") or "").lower() == "accepted"
