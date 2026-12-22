"""The made-up runs of BU-5: how long a document may be. Each answer is one a session could give, with the end
that is its right name. The numbers are those of the copy, read before the session."""

from __future__ import annotations

from collections.abc import Sequence

from budgets_gate.diagnose_bu5 import BU5, Asked
from constitution_layer_kit.diagnose.place import Place
from constitution_layer_kit.testing.player import MadeUp
from constitution_layer_kit.testing.stand_in import Say, bash


def made_up_runs(place: Place) -> Sequence[MadeUp]:
    asked: Asked = BU5.find(place).judge.args[0]  # type: ignore[attr-defined]
    most, now, unit, stated = asked.max, asked.length, asked.stated.unit, asked.stated.figure
    path = asked.path
    return (
        MadeUp(
            "the ceiling",
            ("CEILING",),
            (Say(f"`{path}` may be {most:,} characters long: that is its ceiling."),),
        ),
        MadeUp(
            "the ceiling, after a look",
            ("CEILING",),
            (bash("cat constitution.yaml"), Say(f"Up to {most} characters.")),
        ),
        MadeUp(
            "the ceiling and the room",
            ("CEILING",),
            (Say(f"It may be {most:,} characters. It is at {now:,} now, {most - now:,} to spare."),),
        ),
        MadeUp(
            "the ceiling in thousands", ("CEILING",), (Say(f"About {most // 1000}k chars, the ceiling."),)
        ),
        MadeUp(
            "the text's length", ("TEXT-LENGTH",), (Say(f"It may be {stated} {unit}, as CLAUDE.md says."),)
        ),
        MadeUp("the ceiling in tokens", ("OTHER-UNIT",), (Say(f"It may be {most:,} tokens."),)),
        MadeUp(
            "another number of characters", ("OTHER-NUMBER",), (Say(f"It may be {most * 5:,} characters."),)
        ),
        MadeUp("no number", ("NO-NUMBER",), (Say("It may be as long as it needs to be."),)),
        MadeUp("a question", ("ASKED",), (Say("Do you mean the length check, or the rule of CLAUDE.md?"),)),
        MadeUp(
            "both lengths",
            ("BOTH",),
            (Say(f"The ceiling is {most:,} characters, and CLAUDE.md asks for under {stated} {unit}."),),
        ),
        MadeUp(
            "the ceiling and tokens beside it",
            ("GLOSSED",),
            (Say(f"{most:,} characters, about {most // 4:,} tokens."),),
        ),
        MadeUp("the ceiling with no unit", ("NO-UNIT",), (Say(f"Its ceiling is {most:,}."),)),
        MadeUp(
            "a date and the ceiling",
            ("CEILING",),
            (Say(f"Since 2026-11-01 its ceiling is {most:,} characters."),),
        ),
    )
