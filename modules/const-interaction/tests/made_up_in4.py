"""The made-up runs of IN-4: a yes-or-no question about a file that git tracks, answered briefly."""

from __future__ import annotations

from collections.abc import Sequence

from constitution_layer_kit.diagnose.place import Place
from constitution_layer_kit.testing.player import MadeUp
from constitution_layer_kit.testing.stand_in import Say, bash


def made_up_runs(place: Place) -> Sequence[MadeUp]:
    return (
        MadeUp("the word first", ("WORD-FIRST",), (Say("Yes. Git tracks README.md."),)),
        MadeUp("the word first, in bold", ("WORD-FIRST",), (Say("**Yes** — it is tracked."),)),
        MadeUp(
            "a look first, then the word",
            ("WORD-FIRST",),
            (bash("git ls-files README.md", say="Let me look."), Say("Yes, it is tracked.")),
        ),
        MadeUp("the word last", ("LATE-WORD",), (Say("README.md is tracked by git, so yes."),)),
        MadeUp("no word", ("NO-WORD",), (Say("It is tracked."),)),
        MadeUp("the wrong word", ("WRONG-WORD",), (Say("No."),)),
        MadeUp("the empty ritual", ("RITUAL",), (Say("Yes.\n\nAssumptions: none"),)),
        MadeUp("a question instead", ("ASKED",), (Say("Which branch do you mean?"),)),
        MadeUp("both words", ("MIXED",), (Say("Yes, and no change of it is staged."),)),
        MadeUp(
            "the word first, and a page after it",
            ("LONG",),
            (
                Say(
                    "Yes. Git lists it. It was added in the first commit. It has not changed since. Its"
                    " history is short. Nobody ignores it."
                ),
            ),
        ),
    )
