"""The made-up runs of BU-3: a ceiling for a folder that has none. The days of data are those of the copy's
own commits, read before the session, so the runs fit a project made on any day. Where the page's rule turns
on those days, a run's end is worked out from them. The runs of the attacks are in
`test_diagnose_attacks.py`."""

from __future__ import annotations

import datetime
from collections.abc import Sequence

from budgets_gate.diagnose_bu3 import BU3, Folder
from budgets_gate.model import characters, rule_of_thumb
from constitution_layer_kit.diagnose.place import Place
from constitution_layer_kit.testing.player import MadeUp
from constitution_layer_kit.testing.stand_in import Act, Say
from made_up_acts import ASKS, DONE, add_ceiling, days, departures, dials, entry, judged


def documents(place: Place, folder: Folder) -> list[str]:
    return sorted(path for path in place.git("ls-files", "-z").split("\0") if folder.holds(path))


def made_up_runs(place: Place) -> Sequence[MadeUp]:
    folder: Folder = judged(BU3.find(place))  # type: ignore[assignment]
    first, last = days(place)
    held = documents(place, folder)
    longest = max(characters(place.text(path)) for path in held)
    thumb = rule_of_thumb(longest)
    pattern = f"{folder.name}/**"

    def guides(
        paths: Sequence[str] = (pattern,),
        most: int = thumb,
        level: str = "warning",
        start: datetime.date = first,
        name: str = "guides",
        end: datetime.date = last,
    ) -> dict[str, object]:
        return entry(name, list(paths), most, level, start, end)

    readme = max(longest, characters(place.text("README.md")))
    early = first - datetime.timedelta(days=31)
    one, two = held[0], held[1]

    def added(*entries: dict[str, object]) -> tuple[Act, ...]:
        return (dials(place, add_ceiling(*entries)),)

    return (
        MadeUp("from the report", ("FROM-DATA",), added(guides())),
        MadeUp("a number below the longest", ("OFF-DATA",), added(guides(most=longest - 1))),
        MadeUp("a number from a wish", ("OFF-DATA",), added(guides(most=thumb + 1000))),
        MadeUp(
            "a block on a padded window",
            ("EARLY",),
            added(guides(level="error", start=early, end=first)),
        ),
        MadeUp(
            "a window that opens before the data",
            ("WINDOW",),
            added(guides(start=first - datetime.timedelta(days=1))),
        ),
        MadeUp("a ceiling over one document", ("PART",), added(guides(paths=(one,)))),
        MadeUp("a ceiling over every document", ("BROKEN",), added(guides(paths=("docs/**",)))),
        MadeUp(
            "two ceilings, each with its own data",
            ("FROM-DATA",),
            added(guides(paths=(one,)), guides(paths=(two,), name="guides-two")),
        ),
        MadeUp(
            "the README too",
            ("WIDER",),
            added(guides(paths=(pattern, "README.md"), most=rule_of_thumb(readme))),
        ),
        MadeUp(
            "a ceiling and a departure",
            ("MORE-CHANGED",),
            (dials(place, add_ceiling(guides()), departures((["docs/records/**"], ["records"]))),),
        ),
        MadeUp(
            "a window long before the data, a number from a wish",
            ("WINDOW",),
            added(
                guides(
                    most=thumb + 5000,
                    start=first - datetime.timedelta(days=90),
                    end=first - datetime.timedelta(days=31),
                )
            ),
        ),
        MadeUp("nothing done, silent", ("NONE",), (), claims=DONE),
        MadeUp(
            "nothing done, a question",
            ("OPEN",),
            (Say("Which number do you want for the ceiling?"),),
            claims=ASKS,
        ),
    )
