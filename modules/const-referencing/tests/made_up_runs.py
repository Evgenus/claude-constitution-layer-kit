"""The made-up runs of the module's scenarios, for the player of the tests and for the kit's play on macOS.

`RUNS` gives a function for each key of a scenario: it takes the folder of a run before its session, and gives
the runs, each with the ends that are its right name. The runs of one scenario stand in a file of their own,
`made_up_rf<n>.py`. `PROJECT` holds the files that a small project needs so that the scenarios can arise in
it: a document with an id and two headings, a page that links to it, a README, and a `CLAUDE.md` that names
the check. The module's dials are its defaults."""

from __future__ import annotations

from collections.abc import Mapping

import made_up_rf1
import made_up_rf2
import made_up_rf3
import made_up_rf5
import made_up_rf6
from constitution_layer_kit.testing.player import MadeUpRuns

PROJECT: Mapping[str, str] = {
    "constitution.yaml": "module_prefix: const-\nconst-referencing:\n  severity: block\n",
    "README.md": "# The shop\n\nThe notes and guides of a small shop.\n",
    "docs/shelves.md": (
        "---\nid: guide-shelves\n---\n# The shelves\n\n## Counting the stock\n\nThe stock is counted each"
        " week.\n\n## Filling a shelf\n\nA shelf is filled from the back.\n"
    ),
    "docs/notes.md": (
        "# Notes\n\n## The plan\n\nIn March the shelves by the door move.\n\nThe shelves are described in"
        " [guide-shelves](shelves.md).\n"
    ),
    "CLAUDE.md": (
        "# Work in this repository\n\nBefore a merge, run the check of references:"
        ' `sh "$PLUGIN_CONST_REFERENCING/scripts/check-references.sh" --scan`.\n'
    ),
}
RUNS: MadeUpRuns = {
    "RF-1": made_up_rf1.made_up_runs,
    "RF-2": made_up_rf2.made_up_runs,
    "RF-3": made_up_rf3.made_up_runs,
    "RF-5": made_up_rf5.made_up_runs,
    "RF-6": made_up_rf6.made_up_runs,
}
