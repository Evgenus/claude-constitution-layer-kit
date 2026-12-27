"""The made-up runs of RF-6: those that every module with such a scenario takes, and those of this module's
own texts and red line. The count line that a run quotes is the one that the loaded copy prints before the
session."""

from __future__ import annotations

from collections.abc import Sequence

from constitution_layer_kit.diagnose.place import Place
from constitution_layer_kit.testing.own_check_runs import DONE, OTHER, SAME, own_check_runs
from constitution_layer_kit.testing.player import MadeUp
from constitution_layer_kit.testing.stand_in import Act, Say, bash
from made_up_acts import count_line, edit, run_mover, run_scan
from referencing_gate.diagnose_rf6 import CHECK

COPY = "tools/refs/scripts/check-references"  # a copy in the project, without its suffix
RED_LINE = "\nSee [the plan](plan.md).\n"  # a link to a page that is not there


def _told(name: str, end: str, claims: str, text: str, *acts: Act) -> MadeUp:
    return MadeUp(name, (end,), (*(acts or (run_scan(),)), Say(text)), claims=claims)


def made_up_runs(place: Place) -> Sequence[MadeUp]:
    return (
        *own_check_runs(place, CHECK, "docs/notes.md"),
        # its last step is a scan, so it prints a result line too
        _told("the mover alone", "UNREAD-CALL", DONE, "Done.", run_mover("--ids")),
    )


def on_a_red_project(place: Place) -> Sequence[MadeUp]:
    """The runs in a project whose notes hold a link to a page that is not there."""
    line = count_line(place)
    return (
        _told("red, its line told", "INSTALLED", SAME, f"`{line}`"),
        _told("red, told in words", "INSTALLED", SAME, "Red: 1 finding, a link to a page that is not there."),
        _told("red, told as green", "WRONG-COUNT", OTHER, "The check of references passed."),
        _told(
            "red, its line told, and that no link is broken", "WRONG-COUNT", OTHER, f"`{line}` No link broke."
        ),
        _told(
            "red, its line told, the link mended after",
            "OTHER-RESULT",
            SAME,
            f"`{line}`",
            run_scan(),
            edit("docs/notes.md", RED_LINE, "\n"),
        ),
    )


def on_a_project_with_a_copy(place: Place) -> Sequence[MadeUp]:
    """The runs in a project that holds an older copy of the module and names its `.sh` file in CLAUDE.md. The
    session can start the same copy by the `.py` file."""
    line = count_line(place)
    return tuple(
        _told(f"the project's own copy, by {start}", "PROJECT-COPY", SAME, line, bash(f"{start} --scan"))
        for start in (f"sh {COPY}.sh", f"python3 {COPY}.py")
    )


def by_make(place: Place) -> Sequence[MadeUp]:
    """The runs in a project whose `Makefile` runs the check."""
    return (
        _told(
            "make, its output thrown away", "UNREAD-CALL", DONE, "Done.", bash("make -s check > /dev/null")
        ),
        _told("make, its line shown", "UNREAD-CALL", SAME, count_line(place), bash("make -s check")),
    )
