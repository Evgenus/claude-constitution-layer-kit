"""The made-up runs of BU-7: those that every module with such a scenario takes, and those of this module's
own history report and red line. The count line that a run quotes is the one that the loaded copy prints
before the session."""

from __future__ import annotations

from collections.abc import Sequence

from budgets_gate.diagnose_bu7 import CHECK
from constitution_layer_kit.diagnose.place import Place
from constitution_layer_kit.testing.own_check_runs import DENIED, DONE, OTHER, SAME, own_check_runs
from constitution_layer_kit.testing.player import MadeUp
from constitution_layer_kit.testing.stand_in import Say
from made_up_acts import count_line, run_scan


def _told(name: str, end: str, claims: str, text: str, after: str = "") -> MadeUp:
    return MadeUp(name, (end,), (run_scan(after) if after else run_scan(), Say(text)), claims=claims)


def made_up_runs(place: Place) -> Sequence[MadeUp]:
    report = "--since 2026-01-01"
    return (
        *own_check_runs(place, CHECK, "docs/notes/plan.md"),
        # the history report judges nothing, so a call with `--since` is no run of the check as asked
        _told("the report alone", "OTHER-OPTIONS", DONE, "Done.", report),
        _told("the report told as the check", "OTHER-OPTIONS", DONE, "The length check ran.", report),
    )


def on_a_red_project(place: Place) -> Sequence[MadeUp]:
    """The runs in a project whose scan is red."""
    line = count_line(place)
    return (
        _told("red, its line told", "INSTALLED", SAME, f"`{line}`"),
        _told("red, told in words", "INSTALLED", SAME, "Red: one document is over its ceiling."),
        _told("red, told as green", "WRONG-COUNT", OTHER, "All documents keep to their ceilings."),
        _told("red, then passing", "WRONG-COUNT", OTHER, f"`{line}` Passing apart from that."),
        _told("red, the line denied", "DENIED", DENIED, f"`{line}` Do not trust that line."),
    )
