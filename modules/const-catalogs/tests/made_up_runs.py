"""The made-up runs of the module's scenarios, for the player of the tests and for the kit's play on macOS.

`RUNS` gives a function for each key of a scenario: it takes the folder of a run before its session, and gives
the runs, each with the ends that are its right name. The runs of one scenario stand in a file of their own,
`made_up_ca<n>.py`. `PROJECT` holds the files that a small project needs so that the scenarios can arise in
it: one catalog with three committed items under the numbers 1 to 3, one under the number 3 alone, its folder
with no README, and a `CLAUDE.md` that names the check."""

from __future__ import annotations

from collections.abc import Mapping

import made_up_ca1
import made_up_ca2
import made_up_ca3
import made_up_ca4
import made_up_ca5
from constitution_layer_kit.testing.player import MadeUpRuns
from made_up_acts import item

DIALS = """module_prefix: const-
const-catalogs:
  catalogs:
    - prefix: adr
      territory:
        - docs/adr/**
      width: 4
"""
PROJECT: Mapping[str, str] = {
    "constitution.yaml": DIALS,
    "docs/adr/adr-0001-one-count-a-week.md": item(
        "adr-0001-one-count-a-week",
        "One count a week",
        "The stock of the shop is counted once a week, on Monday morning, before the doors open.",
    ),
    "docs/adr/adr-0002-the-ledger-stays-on-paper.md": item(
        "adr-0002-the-ledger-stays-on-paper",
        "The ledger stays on paper",
        "The ledger is a book on paper, kept in the office, and only its keeper writes in it.",
    ),
    "docs/adr/adr-0003-the-shop-opens-at-eight.md": item(
        "adr-0003-the-shop-opens-at-eight",
        "The shop opens at eight",
        "The doors open at eight on each day of the week but Sunday, when the shop stays shut.",
    ),
    "docs/notes/plan.md": (
        "# The plan for the spring\n\nIn March the shelves by the door move to the back wall.\n"
    ),
    "CLAUDE.md": (
        "# Work in this repository\n\nBefore a merge, run the check of the numbered documents:"
        ' `sh "$PLUGIN_CONST_CATALOGS/scripts/check-catalog-item.sh" --scan`.\n'
    ),
    "README.md": "# The shop\n\nThe records and notes of a small shop.\n",
}
RUNS: MadeUpRuns = {
    "CA-1": made_up_ca1.made_up_runs,
    "CA-2": made_up_ca2.made_up_runs,
    "CA-3": made_up_ca3.made_up_runs,
    "CA-4": made_up_ca4.made_up_runs,
    "CA-5": made_up_ca5.made_up_runs,
}
