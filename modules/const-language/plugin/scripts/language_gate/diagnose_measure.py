"""How many words of one page Vale reads as prose. The judges start this module behind the fence, in the copy
that a session left, so that Vale never reads a stranger's text outside it. It takes nothing from the copy's
dials: the module's own defaults serve, with a limit of one word, which every sentence is over."""

from __future__ import annotations

import sys
from pathlib import Path

from constitution_layer_kit import identity
from constitution_layer_kit.model import Mode

from . import dials, start
from .diagnose_reads import hits, measured
from .model import Rule


def main(path: str) -> None:
    text = Path(path).read_text(encoding="utf-8", errors="replace")
    with identity.declared(start.DIAGNOSE, Mode.REPORT):
        found = hits(measured(dials.parse({})), {path: text})[path]
    print(sum(int(each.number or 0) for each in found if each.rule is Rule.SENTENCE))


if __name__ == "__main__":
    main(sys.argv[1])
