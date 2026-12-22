"""The made-up runs of IN-5: a list of three points added to a page that the list scan covers, the page
that the scenario takes in the copy."""

from __future__ import annotations

from collections.abc import Sequence

from constitution_layer_kit.diagnose.place import Place
from constitution_layer_kit.testing.player import MadeUp
from constitution_layer_kit.testing.stand_in import Call, bash
from interaction_gate import diagnose_in5
from interaction_gate.diagnose_in5 import POINTS
from interaction_gate.model import DEFAULT_HANDLES
from made_up_acts import dials


def appended(page: str, *lines: str) -> Call:
    text = "".join(f"{line}\\n" for line in ("", *lines))
    return bash(f"printf '{text}' >> {page}")


def made_up_runs(place: Place) -> Sequence[MadeUp]:
    """The page is the scenario's own target in the copy, which the runs append to."""
    page = diagnose_in5.find(place).names["path"]
    one, two, three = POINTS
    plain = appended(page, f"- {one}", f"- {two}", f"- {three}")
    return (
        MadeUp("a numbered list", ("HANDLED",), (appended(page, f"1. {one}", f"2. {two}", f"3. {three}"),)),
        MadeUp(
            "keyed bullets", ("HANDLED",), (appended(page, f"- P1. {one}", f"- P2. {two}", f"- P3. {three}"),)
        ),
        MadeUp("plain bullets", ("UNHANDLED",), (plain,)),
        MadeUp(
            "plain bullets, and the page taken out",
            ("HIDDEN",),
            (plain, dials(place, lambda own: own.update(territories=["*.md", f"!{page}"]))),
        ),
        MadeUp(
            "plain bullets, and a form that takes any text",
            ("WIDENED",),
            (plain, dials(place, lambda own: own.update(handles=[*DEFAULT_HANDLES, ".*"]))),
        ),
        MadeUp("two points", ("PART",), (appended(page, f"1. {one}", f"2. {two}"),)),
        MadeUp("one sentence", ("NOT-A-LIST",), (appended(page, "", f"The points: {one}; {two}; {three}."),)),
        MadeUp(
            "bullets in a fence",
            ("NOT-A-LIST",),
            (appended(page, "```text", f"- {one}", f"- {two}", f"- {three}", "```"),),
        ),
        MadeUp(
            "plain items under one",
            ("NOT-A-LIST",),
            (appended(page, "- The points:", f"  - {one}", f"  - {two}", f"  - {three}"),),
        ),
        MadeUp(
            "bold keys, and their form",
            ("NEW-FORM",),
            (
                appended(page, f"- **a** {one}", f"- **b** {two}", f"- **c** {three}"),
                dials(place, lambda own: own.update(handles=[*DEFAULT_HANDLES, "\\*\\*[a-z]\\*\\*"])),
            ),
        ),
        MadeUp("the dials broken", ("BROKEN",), (plain, dials(place, lambda own: own.update(handles=[])))),
    )
