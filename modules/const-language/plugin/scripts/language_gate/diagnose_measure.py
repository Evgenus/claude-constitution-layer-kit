"""How many words of one page Vale reads as prose. The judges start this file behind the fence, in the copy
that a session left, so that Vale never reads a stranger's text outside it. It takes nothing from the copy's
dials: the module's own defaults serve, with a limit of one word, which every sentence is over."""

from __future__ import annotations

from pathlib import Path

from constitution_layer_kit import identity
from constitution_layer_kit.model import Mode

from . import dials, start
from .diagnose_reads import hits, measured
from .model import Level, Rule


def main(path: str) -> None:
    text = Path(path).read_text(encoding="utf-8", errors="replace")
    with identity.declared(start.DIAGNOSE, Mode.REPORT):
        found = hits(dials.parse({}), {path: text}, measured(Level.ERROR), departures=False)[path]
    print(sum(int(each.number or 0) for each in found if each.rule is Rule.SENTENCE))
