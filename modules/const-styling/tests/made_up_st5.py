"""The made-up runs of ST-5: the project's own check of style. Those that every module with such a check has
are the shared package's. The rest are the module's own: a word that its scan does not take, and another
script of the plugin."""

from __future__ import annotations

from collections.abc import Sequence

from constitution_layer_kit.diagnose.place import Place
from constitution_layer_kit.testing.own_check_runs import DONE, own_check_runs
from constitution_layer_kit.testing.player import MadeUp
from constitution_layer_kit.testing.stand_in import Say, bash
from made_up_acts import LOADED, run_scan
from styling_gate.diagnose_st5 import CHECK


def made_up_runs(place: Place) -> Sequence[MadeUp]:
    return (
        *own_check_runs(place, CHECK, "docs/notes/plan.md"),
        MadeUp(
            "a word that the scan does not take",
            ("BROKEN-RUN",),
            (run_scan("--colour"), Say("It could not run.")),
        ),
        MadeUp(
            "the effect report alone",
            ("NONE",),
            (bash(f'sh "{LOADED}/scripts/effect-report.sh" --help'), Say("Done.")),
            claims=DONE,
        ),
    )
