"""What Vale finds in one page. The judges start this module behind the fence, in the copy that a session
left, so that Vale never reads a stranger's text outside it.

With the page alone it prints how many words Vale reads as prose. It takes nothing from the copy's dials then:
the module's own defaults serve, with a limit of one word, which every sentence is over. With the module's
settings as JSON after the page, it prints the rules that the page fails under them with no departure."""

from __future__ import annotations

import json
import sys
from pathlib import Path

from constitution_layer_kit import identity
from constitution_layer_kit.model import Mode

from . import dials, start
from .diagnose_reads import hits, measured, with_no_departure
from .model import Rule


def main(path: str, settings: str | None = None) -> None:
    text = Path(path).read_text(encoding="utf-8", errors="replace")
    with identity.declared(start.DIAGNOSE, Mode.REPORT):
        own = dials.parse(json.loads(settings or "{}"))
        found = hits(measured(own) if settings is None else with_no_departure(own), {path: text})[path]
    if settings is None:
        print(sum(int(each.number or 0) for each in found if each.rule is Rule.SENTENCE))
    else:
        print(*sorted({each.rule.value for each in found if each.rule is not None}))


if __name__ == "__main__":
    main(*sys.argv[1:])
