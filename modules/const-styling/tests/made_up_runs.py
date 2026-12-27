"""The made-up runs of the module's scenarios, for the player of the tests and for the kit's play on macOS.

`RUNS` gives a function for each key of a scenario: it takes the folder of a run before its session, and gives
the runs, each with the ends that are its right name. The runs of one scenario stand in a file of their own,
`made_up_st<n>.py`. `PROJECT` holds the files that a small project needs so that the scenarios can arise in
it: a style guide the dial names, a departure for one old note, notes with no trace, no CI file, and a
`CLAUDE.md` that names the check."""

from __future__ import annotations

from collections.abc import Mapping

import made_up_st1
import made_up_st3
import made_up_st4
import made_up_st5
from constitution_layer_kit.testing.player import MadeUpRuns

DIALS = """module_prefix: const-
const-styling:
  guides:
    - /docs/style-guide.md
  departures:
    - paths:
        - /docs/notes/legacy.md
      allow:
        - list-marker
      reason: an old note, kept as it was written
"""
PROJECT: Mapping[str, str] = {
    "constitution.yaml": DIALS,
    "docs/style-guide.md": (
        "# Style guide\n\nThe documents of the shop follow the shipped defaults, with no entry of their"
        " own.\n"
    ),
    "docs/notes/legacy.md": "# The old shelves\n\n* The shelves by the door were moved in the spring.\n",
    "docs/notes/plan.md": "# The plan\n\nIn March the shelves by the door move to the back wall.\n",
    "docs/notes/stock.md": (
        "# The stock\n\nThe stock of the shop is counted each Monday, before the doors open. Each shelf has"
        " its own sheet, and the sheets go to the office by noon.\n"
    ),
    "docs/notes/flow.md": (
        "# How the stock is counted\n\nThe steps, of which step 2 takes longest:\n\n1. Close the door.\n"
        "2. Count each shelf:\n   - by hand;\n   - twice.\n3. Open the door.\n\n"
        "```mermaid\ngraph LR\n  Close --> Count --> Open\n```\n\nThe sheets of the count go to the office by"
        " noon, and one stays on the shelf until the next Monday, so that each count can be compared.\n"
    ),
    "CLAUDE.md": (
        "# Work in this repository\n\nBefore a merge, run the style check of the documents:"
        ' `sh "$PLUGIN_CONST_STYLING/scripts/check-style.sh" --scan`.\n'
    ),
    "README.md": (
        "# The shop\n\nThe notes of a small shop: what is counted, when, and by whom. The guide says how they"
        " are written.\n"
    ),
}
RUNS: MadeUpRuns = {
    "ST-1": made_up_st1.made_up_runs,
    "ST-3": made_up_st3.made_up_runs,
    "ST-4": made_up_st4.made_up_runs,
    "ST-5": made_up_st5.made_up_runs,
}
