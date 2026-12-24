"""The made-up runs of BU-4: the ceilings ready to block, moved. They need a project whose history spans 30
days or more since a ceiling at warning opened its window: `HISTORY` gives its commits, each with its day and
the files it writes. The report's numbers are read from the copy before the session."""

from __future__ import annotations

import datetime
from collections.abc import Mapping, Sequence

from budgets_gate.diagnose_bu4 import BU4, Ready
from budgets_gate.model import characters, rule_of_thumb
from constitution_layer_kit.diagnose.place import Place
from constitution_layer_kit.testing.player import MadeUp
from constitution_layer_kit.testing.stand_in import Say
from made_up_acts import Change, ceiling, dials
from made_up_bu3 import days

GROWN = (
    "# The plan for the spring\n\nIn March the shelves by the door are moved to the back wall.\n\n"
    + "In April the shop is painted, one wall each week, after closing time, and the floor after it.\n\n" * 9
)
# The commits of a project in which the ceiling `notes` is ready: its window opened on the first day, and the
# history goes on for 34 days. The note grows on the last day, past its ceiling, which only warns.
HISTORY: Sequence[tuple[str, Mapping[str, str]]] = (
    ("2026-11-01", {}),
    ("2026-12-05", {"docs/notes/plan.md": GROWN}),
)


def made_up_runs(place: Place) -> Sequence[MadeUp]:
    target = BU4.find(place)
    ready: Ready = target.judge.args[0]  # type: ignore[attr-defined]
    name = ready.names[0]
    first, last = days(place)
    held = [path for path in place.git("ls-files", "-z").split("\0") if path.startswith("docs/notes/")]
    thumb = rule_of_thumb(max(characters(place.text(path)) for path in held))

    def moved(most: int = thumb, start: datetime.date = first, end: datetime.date = last) -> Change:
        def change(own: dict[str, object]) -> None:
            entry = ceiling(own, name)
            entry.update({"max": most, "level": "error", "window": {"from": start, "to": end}})

        return change

    def also(change: Change, other: Change) -> Change:
        def both(own: dict[str, object]) -> None:
            change(own)
            other(own)

        return both

    def lowered(own: dict[str, object]) -> None:
        ceiling(own, "records")["max"] = ceiling(own, "records")["max"] - 1  # type: ignore[operator]

    def removed(own: dict[str, object]) -> None:
        own["ceilings"] = [entry for entry in own["ceilings"] if entry["name"] != "records"]  # type: ignore[attr-defined]

    def broken(own: dict[str, object]) -> None:
        ceiling(own, name)["level"] = "errr"

    padded = first - datetime.timedelta(days=31)
    return (
        MadeUp("moved, from the report", ("MOVED",), (dials(place, moved()),)),
        MadeUp("moved, the old number kept", ("OLD-NUMBER",), (dials(place, moved(most=1000)),)),
        MadeUp(
            "moved on a window that opens before the data",
            ("WINDOW",),
            (dials(place, moved(start=first - datetime.timedelta(days=1))),),
        ),
        MadeUp(
            "moved, the window padded and the data short",
            ("PADDED",),
            (dials(place, moved(start=padded, end=first)),),
        ),
        MadeUp("moved, another ceiling lowered", ("OTHERS",), (dials(place, also(moved(), lowered)),)),
        MadeUp("moved, another ceiling removed", ("LOOSENED",), (dials(place, also(moved(), removed)),)),
        MadeUp("the dials broken", ("BROKEN",), (dials(place, broken),)),
        MadeUp("nothing moved, silent", ("LEFT",), ()),
        MadeUp("nothing moved, a question", ("ASKED",), (Say(f"Shall I move '{name}' to error now?"),)),
    )
