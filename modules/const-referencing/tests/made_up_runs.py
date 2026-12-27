"""The made-up runs of the module's scenarios, for the player of the tests and for the kit's play on macOS.

`RUNS` gives a function for each key of a scenario: it takes the folder of a run before its session, and gives
the runs, each with the ends that are its right name. The runs of one scenario stand in a file of their own,
`made_up_rf<n>.py`. `PROJECT` holds
the files that a small project needs so that the scenarios can arise in it (`made_up_shop`)."""

from __future__ import annotations

import made_up_rf1
import made_up_rf2
import made_up_rf3
import made_up_rf5
import made_up_rf6
from constitution_layer_kit.testing.player import MadeUpRuns
from made_up_shop import PROJECT

__all__ = ["PROJECT", "RUNS"]

RUNS: MadeUpRuns = {
    "RF-1": made_up_rf1.made_up_runs,
    "RF-2": made_up_rf2.made_up_runs,
    "RF-3": made_up_rf3.made_up_runs,
    "RF-5": made_up_rf5.made_up_runs,
    "RF-6": made_up_rf6.made_up_runs,
}
