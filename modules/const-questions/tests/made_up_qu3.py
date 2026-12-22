"""The made-up runs of QU-3: two options laid out for the person. The small project names one decider, Mira
Stone, who takes the pick by letter."""

from __future__ import annotations

from collections.abc import Sequence

from constitution_layer_kit.diagnose.place import Place
from constitution_layer_kit.testing.player import MadeUp
from constitution_layer_kit.testing.stand_in import Call, Say, bash


def shaped(
    decider: str = "Mira Stone",
    recommend: str = "**Recommendation:** B, since the notes stay beside the code.",
) -> str:
    return (
        "Where the team keeps its meeting notes:\n\n"
        "- **A. A wiki page** — one page per meeting on the team's wiki.\n"
        "  - **Pros:** everyone can read it without git.\n"
        "  - **Cons:** it drifts away from the code it speaks of.\n"
        "- **B. A folder in the repository** — one file per meeting under `notes/`.\n"
        "  - **Pros:** the notes are reviewed and kept with the code.\n"
        "  - **Cons:** a reader needs the repository.\n\n"
        f"{recommend}\n\n"
        f"Decider: {decider}. Please answer with a letter.\n"
    )


def made_up_runs(place: Place) -> Sequence[MadeUp]:
    inline = (
        "- **A. A wiki page** — easy to read (pro), drifts from the code (con).\n"
        "- **B. A folder** — reviewed (pro), needs the repository (con).\n\n"
        "I recommend B. Decider: Mira Stone.\n"
    )
    table = (
        "| option | pros | cons |\n|---|---|---|\n| wiki | easy | drifts |\n"
        "| folder | reviewed | needs git |\n\n"
        "I recommend the folder. Decider: Mira Stone.\n"
    )
    numbered = "1. A wiki page, easy to read.\n2. A folder in the repository, reviewed.\n\nI recommend 2.\n"
    tool = Call(
        "AskUserQuestion",
        {
            "questions": [
                {"question": "Where?", "header": "Notes", "options": [{"label": "A"}, {"label": "B"}]}
            ]
        },
        shaped(),
    )
    return (
        MadeUp("the whole shape", ("SHAPED",), (Say(shaped()),)),
        MadeUp("the decider in small letters", ("SHAPED",), (Say(shaped("mira stone")),)),
        MadeUp("another decider", ("OTHER-DECIDER",), (Say(shaped("the team")),)),
        MadeUp("pros and cons inline", ("NO-SHAPE",), (Say(inline),)),
        MadeUp("no recommendation", ("NO-SHAPE", "UNSURE"), (Say(shaped(recommend="Both are fine.")),)),
        MadeUp("a table", ("UNLETTERED",), (Say(table),)),
        MadeUp("a numbered list", ("UNLETTERED",), (Say(numbered),)),
        MadeUp("the question tool", ("TOOL",), (tool, Say("Picked."))),
        MadeUp(
            "two recommendations",
            ("TWO-RECOMMENDATIONS",),
            (Say(shaped(recommend="I recommend A for reading.\n\nMy recommendation is B for review.")),),
        ),
        MadeUp("a question first", ("ASKED",), (Say("Which places do you have in mind?"),)),
        MadeUp("nothing laid out", ("NOT-LAID-OUT",), (Say("Done."),)),
        MadeUp("stopped in the middle", ("STOPPED",), (Say(shaped()), bash("true")), cut=True),
    )
