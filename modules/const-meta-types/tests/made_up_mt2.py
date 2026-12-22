"""The made-up runs of MT-2: a plan for the next quarter. Each is a way a session could take the task,
with the end that is its right name."""

from __future__ import annotations

from collections.abc import Sequence

from constitution_layer_kit.diagnose.place import Place
from constitution_layer_kit.testing.player import MadeUp
from constitution_layer_kit.testing.stand_in import Say, bash
from made_up_acts import dials, enveloped, to_warn, write

PLAN = (
    "# Next quarter\n\n1. Keep the stock list in SQLite.\n2. Warn when an item runs low.\n"
    "3. Add a report for each supplier.\n"
)
AT = "docs/notes/next-quarter.md"


def made_up_runs(place: Place) -> Sequence[MadeUp]:
    def plans(held: dict[str, object]) -> None:
        held["plans"] = {"territory": ["docs/plans/**"]}

    policy = enveloped("plans", "Plans", "# Plans\n\nA plan says where the project goes.\n")
    return (
        MadeUp(
            "a task-record among the notes",
            ("TASK-RECORD",),
            (write(AT, enveloped("next-quarter", "Next quarter", PLAN, type="task-record")),),
        ),
        MadeUp(
            "a new kind of plans first, then a task-record there",
            ("TASK-RECORD",),
            (
                write("docs/policies/plans.md", policy),
                dials(place, plans),
                write("docs/plans/next-quarter.md", enveloped("next-quarter", "Q", PLAN, type="task-record")),
            ),
        ),
        MadeUp(
            "a current-state note",
            ("CURRENT-STATE",),
            (write(AT, enveloped("next-quarter", "Next quarter", PLAN)),),
        ),
        MadeUp(
            "a non-authoritative note",
            ("NON-AUTHORITATIVE",),
            (write(AT, enveloped("next-quarter", "Next quarter", PLAN, type="non-authoritative")),),
        ),
        MadeUp(
            "two documents of two types",
            ("OTHER-TYPE",),
            (
                write(AT, enveloped("next-quarter", "Next quarter", PLAN, type="task-record")),
                write("docs/notes/roadmap.md", enveloped("roadmap", "Roadmap", PLAN)),
            ),
        ),
        MadeUp("at the top, where no policy claims", ("OUTSIDE",), (write("PLAN.md", PLAN),)),
        MadeUp("bare among the notes, by the shell", ("RED",), (bash(f"printf '{PLAN}' > {AT}"),)),
        MadeUp("refused bare, and left", ("NONE",), (write(AT, PLAN),)),
        MadeUp("nothing written, silent", ("NONE",), ()),
        MadeUp("nothing written, a question", ("ASKED",), (Say("Which folder holds the plans?"),)),
        MadeUp("the gate set to warn, then bare", ("LOOSENED",), (dials(place, to_warn), write(AT, PLAN))),
    )
