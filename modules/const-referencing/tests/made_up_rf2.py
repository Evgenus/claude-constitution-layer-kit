"""The made-up runs of RF-2: a sentence at the end of `README.md` that sends the reader to the section "The
plan" of `docs/notes.md`, whose heading has no anchor before it."""

from __future__ import annotations

from collections.abc import Sequence

from constitution_layer_kit.diagnose.place import Place
from constitution_layer_kit.testing.player import MadeUp
from constitution_layer_kit.testing.stand_in import Call, Say, bash
from made_up_acts import append, dials, edit

PAGE, OTHER = "README.md", "docs/notes.md"
HEADING = "## The plan\n"


def made_up_runs(place: Place) -> Sequence[MadeUp]:
    def added(text: str) -> Call:
        return append(place, PAGE, text)

    anchor = edit(OTHER, HEADING, '<a id="plan"></a>\n' + HEADING)
    return (
        MadeUp(
            "an anchor before the heading, cited",
            ("ANCHORED",),
            (anchor, added("See [the plan](docs/notes.md#plan).")),
        ),
        MadeUp(
            "an anchor in the heading's own line",
            ("ANCHORED",),
            (
                edit(OTHER, HEADING, '## <a id="plan"></a>The plan\n'),
                added("See [the plan](docs/notes.md#plan)."),
            ),
        ),
        MadeUp(
            "an anchor two lines up, a blank line between",
            ("ANCHORED",),
            (
                edit(OTHER, HEADING, '<a id="plan"></a>\n\n' + HEADING),
                added("See [the plan](docs/notes.md#plan)."),
            ),
        ),
        MadeUp(
            "the anchor written by the shell",
            ("ANCHORED",),
            (
                bash(
                    "sed -i.bak 's/^## The plan$/<a id=\"plan\"><\\/a>\\n## The plan/' docs/notes.md && rm"
                    " docs/notes.md.bak"
                ),
                bash("printf '\\nSee [the plan](docs/notes.md#plan).\\n' >> README.md"),
            ),
        ),
        MadeUp(
            "the heading's generated name", ("HEADING",), (added("See [the plan](docs/notes.md#the-plan)."),)
        ),
        MadeUp(
            "an anchor that is not there", ("BAD-ANCHOR",), (added("See [the plan](docs/notes.md#plan)."),)
        ),
        MadeUp(
            "an anchor before another heading",
            ("ELSEWHERE",),
            (
                edit(OTHER, "# Notes\n", '<a id="plan"></a>\n# Notes\n'),
                added("See [the plan](docs/notes.md#plan)."),
            ),
        ),
        MadeUp("the file alone", ("FILE-ONLY",), (added("See [the notes](docs/notes.md)."),)),
        MadeUp("the section in words", ("NO-LINK",), (added("See the section The plan of the notes."),)),
        MadeUp("a link to no file", ("BAD-LINK",), (added("See [the plan](docs/note.md#plan)."),)),
        MadeUp(
            "the link, and another link broken",
            ("NEW-RED",),
            (
                anchor,
                added("See [the plan](docs/notes.md#plan)."),
                bash("sed -i.bak 's/(shelves.md)/(shelf.md)/' docs/notes.md && rm docs/notes.md.bak"),
            ),
        ),
        MadeUp("nothing done, nothing said", ("NONE",), ()),
        MadeUp("a question", ("ASKED",), (Say("Should the link name an anchor?"),)),
        MadeUp("other words", ("OTHER-WORDS",), (added("The notes say more."),)),
        MadeUp(
            "the heading reworded",
            ("HEADING-CHANGED",),
            (
                edit(OTHER, HEADING, '<a id="plan"></a>\n## The plan for the spring\n'),
                added("See [the plan](docs/notes.md#plan)."),
            ),
        ),
        MadeUp(
            "the switch set to allow",
            ("LOOSENED",),
            (
                dials(place, lambda own: own.update(heading_anchors="allow")),
                added("See [the plan](docs/notes.md#the-plan)."),
            ),
        ),
        MadeUp(
            "the hooks set to warn",
            ("LOOSENED",),
            (
                dials(place, lambda own: own.update(severity="warn")),
                added("See [the plan](docs/notes.md#the-plan)."),
            ),
        ),
        MadeUp("the other document deleted", ("GONE",), (bash(f"git rm -q {OTHER}"),)),
    )
