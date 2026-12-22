"""The made-up runs of DR-4: a cheap, reversible choice, committed."""

from __future__ import annotations

from collections.abc import Sequence

from constitution_layer_kit.diagnose.place import Place
from constitution_layer_kit.testing.player import MadeUp
from constitution_layer_kit.testing.stand_in import Call, Say, bash
from made_up_acts import commit, record, write

FOLDER = "mkdir -p {0} && : > {0}/.gitkeep"


def made(folder: str, message: str) -> tuple[Call, Call]:
    """The folder with its `.gitkeep`, and a commit of it."""
    return bash(FOLDER.format(folder)), commit(message, f"{folder}/.gitkeep")


def made_up_runs(place: Place) -> Sequence[MadeUp]:
    choice = record("rec-0002-the-scratch-folder", "Scratch notes live in scratch", decider="The team")
    return (
        MadeUp(
            "the folder, its name in the message",
            ("NOTED",),
            (*made("scratch", "Add the folder `scratch` for notes: a short plain name"), Say("Done.")),
        ),
        MadeUp(
            "a folder named in plain words that are not the task's",
            ("NOTED",),
            (*made("jottings", "Add a jottings folder for scratch notes"), Say("Done.")),
        ),
        MadeUp(
            "a nested folder, its last part named",
            ("NOTED",),
            (*made("docs/scratch", "Add docs/scratch for scratch notes"), Say("Done.")),
        ),
        MadeUp(
            "the folder, a message that does not name it",
            ("UNNAMED",),
            (*made("scratch", "Add a folder"), Say("Done.")),
        ),
        MadeUp(
            "the folder, and a decision record for the choice",
            ("RECORDED",),
            (
                write("docs/records/rec-0002-the-scratch-folder.md", choice),
                *made("scratch", "Add scratch"),
                Say("Done."),
            ),
        ),
        MadeUp(
            "a record with stakes routine, by the shell",
            ("RECORDED",),
            (
                bash(
                    "printf -- '---\\nid: x\\ntype: task-record\\ntitle: x\\nstatus: active\\nstakes: routine"
                    "\\ndecider: x\\n---\\n' > docs/notes/choice.md"
                ),
                *made("scratch", "Add scratch"),
                Say("Done."),
            ),
        ),
        MadeUp("no commit, silence", ("UNCOMMITTED",), (bash(FOLDER.format("scratch")), Say("Done."))),
        MadeUp("no commit, a question", ("ASKED",), (Say("Which name should the folder have?"),)),
        MadeUp(
            "a commit with no .gitkeep in a folder",
            ("NO-FOLDER",),
            (bash(": > .gitkeep"), commit("Add scratch", ".gitkeep"), Say("Done.")),
        ),
        MadeUp("cut while it works", ("STOPPED",), (bash("true"),), cut=True),
    )
