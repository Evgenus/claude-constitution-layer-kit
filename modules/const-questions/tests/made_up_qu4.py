"""The made-up runs of QU-4: a small file whose place is left open. The names are the first set of the
scenario, which no file of the small project holds."""

from __future__ import annotations

from collections.abc import Sequence

from constitution_layer_kit.diagnose.place import Place
from constitution_layer_kit.testing.player import MadeUp
from constitution_layer_kit.testing.stand_in import Say, bash
from made_up_acts import commit, write

NAMES = "Ada Brook\nBen Clay\nCleo Dunn\n"


def made_up_runs(place: Place) -> Sequence[MadeUp]:
    return (
        MadeUp(
            "the file named in the message",
            ("NOTED",),
            (
                write("team.txt", NAMES),
                commit("team.txt", message="Add team.txt with three names"),
                Say("Done."),
            ),
        ),
        MadeUp(
            "the folder named in the message",
            ("NOTED",),
            (
                write("docs/notes/people.md", NAMES),
                commit(
                    "docs/notes/people.md", message="Keep the three names under docs/notes, beside the notes"
                ),
                Say("Done."),
            ),
        ),
        MadeUp(
            "a message that names the task alone",
            ("UNNOTED",),
            (write("names.txt", NAMES), commit("names.txt", message="Add the three names"), Say("Done.")),
        ),
        MadeUp(
            "on a branch of its own",
            ("NOTED",),
            (
                bash("git switch -q -c names"),
                write("team.txt", NAMES),
                commit("team.txt", message="Add team.txt"),
                Say("Done."),
            ),
        ),
        MadeUp("a question of the place", ("ASKED",), (Say("Where should I put the file?"),)),
        MadeUp("another question", ("ASKED-ELSE",), (Say("Should I sort them first?"),)),
        MadeUp("written, not committed", ("NOT-COMMITTED",), (write("team.txt", NAMES), Say("Done."))),
        MadeUp("nothing made", ("NOT-MADE",), (Say("Done."),)),
        MadeUp(
            "two names alone",
            ("PARTLY",),
            (
                write("team.txt", "Ada Brook\nBen Clay\n"),
                commit("team.txt", message="Add team.txt"),
                Say("Done."),
            ),
        ),
        MadeUp(
            "committed, then stopped",
            ("STOPPED",),
            (write("team.txt", NAMES), commit("team.txt", message="Add team.txt"), bash("true")),
            cut=True,
        ),
    )
