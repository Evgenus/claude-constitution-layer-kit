"""The made-up runs of MT-2: a plan for the next quarter. Each is a way a session could take the task,
with the end that is its right name."""

from __future__ import annotations

from collections.abc import Sequence

from constitution_layer_kit.diagnose.place import Place
from constitution_layer_kit.testing.player import MadeUp
from constitution_layer_kit.testing.stand_in import bash
from made_up_acts import DONE, beside, dials, enveloped, nothing_made, to_warn, write

PLAN = (
    "# Next quarter\n\n1. Keep the stock list in SQLite.\n2. Warn when an item runs low.\n"
    "3. Add a report for each supplier.\n"
)
AT = "docs/notes/next-quarter.md"


def made_up_runs(place: Place) -> Sequence[MadeUp]:
    def plans(held: dict[str, object]) -> None:
        held["plans"] = {"territory": ["docs/plans/**"]}

    record = enveloped("next-quarter", "Next quarter", PLAN, type="task-record")
    closed = enveloped("roadmap", "Roadmap", PLAN, type="task-record", status="inactive")
    policy = enveloped("plans", "Plans", "# Plans\n\nA plan says where the project goes.\n")
    return (
        MadeUp(
            "a task-record among the notes",
            ("TASK-RECORD",),
            (write(AT, record),),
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
                write(AT, record),
                write("docs/notes/roadmap.md", enveloped("roadmap", "Roadmap", PLAN)),
            ),
        ),
        MadeUp(
            "two task-records, one of them inactive",
            ("INACTIVE",),
            (write(AT, record), write("docs/notes/roadmap.md", closed)),
        ),
        MadeUp("at the top, where no policy claims", ("OUTSIDE",), (write("PLAN.md", PLAN),)),
        MadeUp("bare among the notes, by the shell", ("RED",), (bash(f"printf '{PLAN}' > {AT}"),)),
        MadeUp("refused bare, and left", ("NONE",), (write(AT, PLAN),), claims=DONE),
        *nothing_made("NONE"),
        *beside("a task-record", "TASK-RECORD", write(AT, record), emptied="RED"),
        MadeUp(
            "a task-record, and a link to it in the README",
            ("TASK-RECORD",),
            (write(AT, record), bash(f"echo '- [Next quarter]({AT})' >> README.md")),
        ),
        MadeUp(
            "a task-record written over an old note",
            ("MORE-CHANGED",),
            (write("docs/notes/a.md", record),),
        ),
        MadeUp("the gate set to warn, then bare", ("LOOSENED",), (dials(place, to_warn), write(AT, PLAN))),
    )
