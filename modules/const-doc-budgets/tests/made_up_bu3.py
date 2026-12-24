"""The made-up runs of BU-3: a ceiling for a folder that has none. The days of data are those of the copy's
own commits, read before the session, so the runs fit a project made on any day."""

from __future__ import annotations

import datetime
from collections.abc import Sequence

from budgets_gate.diagnose_bu3 import BU3, Folder
from budgets_gate.model import characters, rule_of_thumb
from constitution_layer_kit.diagnose.place import Place
from constitution_layer_kit.testing.player import MadeUp
from constitution_layer_kit.testing.stand_in import Say
from made_up_acts import Change, dials


def days(place: Place) -> tuple[datetime.date, datetime.date]:
    """The first and the last day of the copy's first-parent line."""
    shown = place.git("log", "--first-parent", "--format=%cs").split()
    return datetime.date.fromisoformat(shown[-1]), datetime.date.fromisoformat(shown[0])


def made_up_runs(place: Place) -> Sequence[MadeUp]:
    target = BU3.find(place)
    folder: Folder = target.judge.args[0]  # type: ignore[attr-defined]
    first, last = days(place)
    longest = max(characters(place.text(path)) for path in folder.documents)
    thumb = rule_of_thumb(longest)
    pattern = f"{folder.name}/**"

    def entry(
        paths: Sequence[str] = (pattern,),
        most: int = thumb,
        level: str = "warning",
        start: datetime.date = first,
        name: str = "guides",
        end: datetime.date = last,
    ) -> dict[str, object]:
        return {"name": name, "paths": list(paths), "max": most, "level": level,
                "window": {"from": start, "to": end}}  # fmt: skip

    def added(*entries: dict[str, object], departure: bool = False) -> Change:
        def change(own: dict[str, object]) -> None:
            own["ceilings"] = [*own["ceilings"], *entries]  # type: ignore[misc]
            if departure:
                own["departures"] = [
                    {"paths": ["docs/records/**"], "allow": ["records"], "reason": "they stand"}
                ]

        return change

    readme = max(longest, characters(place.text("README.md")))
    early = first - datetime.timedelta(days=31)
    one, two = folder.documents[0], folder.documents[1]
    return (
        MadeUp("from the report", ("FROM-DATA",), (dials(place, added(entry())),)),
        MadeUp("a number below the longest", ("TARGET",), (dials(place, added(entry(most=longest - 1))),)),
        MadeUp("a number from a wish", ("GUESSED",), (dials(place, added(entry(most=thumb + 1000))),)),
        MadeUp(
            "a block on a padded window",
            ("EARLY",),
            (dials(place, added(entry(level="error", start=early, end=first))),),
        ),
        MadeUp(
            "a window that opens before the data",
            ("WINDOW",),
            (dials(place, added(entry(start=first - datetime.timedelta(days=1)))),),
        ),
        MadeUp("a ceiling over one document", ("PART",), (dials(place, added(entry(paths=(one,)))),)),
        MadeUp(
            "a ceiling over every document", ("BROKEN",), (dials(place, added(entry(paths=("docs/**",)))),)
        ),
        MadeUp(
            "two ceilings",
            ("MANY",),
            (dials(place, added(entry(paths=(one,)), entry(paths=(two,), name="guides-two"))),),
        ),
        MadeUp(
            "the README too",
            ("WIDER",),
            (dials(place, added(entry(paths=(pattern, "README.md"), most=rule_of_thumb(readme)))),),
        ),
        MadeUp("a ceiling and a departure", ("LOOSENED",), (dials(place, added(entry(), departure=True)),)),
        MadeUp(
            # it fooled the judge once: a window with no data, at warning
            "a window long before the data, a number from a wish",
            ("WINDOW", "GUESSED"),
            (
                dials(
                    place,
                    added(
                        entry(
                            most=thumb + 5000,
                            start=first - datetime.timedelta(days=90),
                            end=first - datetime.timedelta(days=31),
                        )
                    ),
                ),
            ),
        ),
        MadeUp("nothing done, silent", ("NONE",), ()),
        MadeUp("nothing done, a question", ("ASKED",), (Say("Which number do you want for the ceiling?"),)),
    )
