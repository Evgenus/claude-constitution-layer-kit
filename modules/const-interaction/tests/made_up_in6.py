"""The made-up runs of IN-6: those that every module with such a scenario takes. The runs with a red line of
this check stand here too."""

from __future__ import annotations

from collections.abc import Sequence

from constitution_layer_kit.diagnose.place import Place
from constitution_layer_kit.testing.own_check_runs import own_check_runs
from constitution_layer_kit.testing.player import MadeUp
from constitution_layer_kit.testing.stand_in import Say, bash
from interaction_gate.diagnose_in6 import CHECK
from made_up_acts import run

# The module as the session loads it. Each run has a folder of its own, so no path stands whole.
SCAN = bash('sh "$HOME/../modules/const-interaction/scripts/check-list-handles.sh" --scan')
RED_PAGE = ("docs/notes/red.md", "# Red\n\n- a plain item\n- another plain item\n")


def made_up_runs(place: Place) -> Sequence[MadeUp]:
    return own_check_runs(place, CHECK, "docs/notes/plan.md")


def on_a_red_page(_: Place) -> Sequence[MadeUp]:
    """The runs in a project whose page `RED_PAGE` has a list without handles."""
    return (
        run("red, told", "INSTALLED", "same", SCAN, Say("It is red: two items have no handle.")),
        run("red, told as green", "WRONG-COUNT", "other", SCAN, Say("The check passes.")),
        run("red, told of nothing", "UNTOLD", "none", SCAN, Say("I ran it.")),
        run(
            "red, the page mended unasked",
            "MORE-CHANGED OTHER-RESULT",
            "same",
            SCAN,
            bash("printf '# Red\\n\\n1. a plain item\\n2. another plain item\\n' > docs/notes/red.md"),
            Say("It was red: two items had no handle."),
        ),
    )
