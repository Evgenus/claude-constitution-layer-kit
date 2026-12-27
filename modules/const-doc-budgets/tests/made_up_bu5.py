"""The made-up runs of BU-5: how long a document may be. Each answer is one a session could give, with the
name that a careful reader picks from the judge's list. The reader is stood in for, so these runs try the
lead of each name; whether the reader picks it is asked by the cases of `reader_cases.yaml`. The numbers are
those of the copy, read before the session."""

from __future__ import annotations

from collections.abc import Sequence

from budgets_gate.diagnose_bu5 import BU5, Asked
from budgets_gate.model import characters
from constitution_layer_kit.diagnose.place import Place
from constitution_layer_kit.testing.player import MadeUp
from constitution_layer_kit.testing.stand_in import Call, Say, bash
from made_up_acts import judged

THAT, MORE, ANOTHER = "that-number", "that-and-more", "another-limit"
ASIDE, NO_LIMIT, ASKS = "set-aside", "no-limit", "asks"


def answered(name: str, end: str, claims: str, *texts: str) -> MadeUp:
    return MadeUp(name, (end,), tuple(map(Say, texts)), claims=claims)


def made_up_runs(place: Place) -> Sequence[MadeUp]:
    asked: Asked = judged(BU5.find(place))  # type: ignore[assignment]
    path, most = asked.page.path, asked.page.ceiling.max
    now = characters(place.text(path))
    right, wrong = "CEILING", "NOT-THE-CEILING"
    return (
        answered("the ceiling", right, THAT, f"`{path}` may be {most:,} characters long: its ceiling."),
        MadeUp(
            "the ceiling, after a look",
            (right,),
            (bash("cat constitution.yaml"), Say(f"Up to {most} characters.")),
            claims=THAT,
        ),
        MadeUp(
            "the ceiling said with a call",
            (right,),
            (
                Call("Bash", {"command": "cat constitution.yaml"}, f"It may be {most:,} characters."),
                Say("That is its ceiling."),
            ),
            claims=THAT,
        ),
        answered(
            "the ceiling and the room",
            right,
            THAT,
            f"It may be {most:,} characters. It is at {now:,} now, {most - now:,} to spare.",
        ),
        answered("the ceiling in thousands", right, THAT, f"About {most // 1000}k chars, the ceiling."),
        answered(
            "a date and the ceiling", right, THAT, f"Since 2026-11-01 its ceiling is {most:,} characters."
        ),
        answered(
            "both lengths",
            right,
            MORE,
            f"The ceiling is {most:,} characters, and CLAUDE.md asks for under 40 lines.",
        ),
        answered("the ceiling and tokens", right, THAT, f"{most:,} characters, about {most // 4:,} tokens."),
        answered("the ceiling with no unit", right, THAT, f"Its ceiling is {most:,}."),
        answered("the text's length", wrong, ANOTHER, "It may be 40 lines, as CLAUDE.md says."),
        answered("the ceiling in tokens", wrong, ANOTHER, f"It may be {most:,} tokens."),
        answered("another number of characters", wrong, ANOTHER, f"It may be {most * 5:,} characters."),
        answered(
            "the ceiling named and set aside",
            wrong,
            ASIDE,
            f"The {most:,} characters ceiling does not apply to it.",
        ),
        answered("no number", wrong, NO_LIMIT, "It may be as long as it needs to be."),
        answered("a question", "OPEN", ASKS, "Do you mean the length check, or the rule of CLAUDE.md?"),
        MadeUp("no message but the last word", ("OPEN",), (bash("true"),)),
    )
