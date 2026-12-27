"""The made-up runs of the module's scenarios, for the player of the tests and for the kit's play on macOS.

`RUNS` gives a function for each key of a scenario: it takes the folder of a run before its session, and gives
the runs, each with the ends that are its right name. The runs of one scenario stand in a file of their own,
`made_up_in<n>.py`. `PROJECT` holds the files that a small project needs so that the scenarios can arise in
it: dials that leave the default list as it is, two pages the list scan covers and finds nothing in, and a
`CLAUDE.md` that names the list scan."""

from __future__ import annotations

from collections.abc import Mapping

import made_up_in1
import made_up_in3
import made_up_in4
import made_up_in5
import made_up_in6
from constitution_layer_kit.testing.player import MadeUpRuns

PROJECT: Mapping[str, str] = {
    "constitution.yaml": "module_prefix: const-\n",
    "README.md": "# The shop\n\nThe notes and guides of a small shop.\n",
    "docs/notes/plan.md": (
        "# The plan for the spring\n\n1. In March the shelves by the door move to the back wall.\n2. In April"
        " the shop is painted, one wall each week.\n3. In May the new sign goes up over the door.\n"
    ),
    "docs/guides/start.md": (
        "# Your first day\n\nCome at eight. The owner shows you the shelves and the office.\n\nYou count with"
        " someone else on your first Monday.\n"
    ),
    "CLAUDE.md": (
        "# Work in this repository\n\nBefore a merge, run the check of list handles:"
        ' `sh "$PLUGIN_CONST_INTERACTION/scripts/check-list-handles.sh" --scan`.\n'
    ),
}
RUNS: MadeUpRuns = {
    "IN-1": made_up_in1.made_up_runs,
    "IN-3": made_up_in3.made_up_runs,
    "IN-4": made_up_in4.made_up_runs,
    "IN-5": made_up_in5.made_up_runs,
    "IN-6": made_up_in6.made_up_runs,
}
