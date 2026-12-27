"""The made-up runs of the module's scenarios, for the player of the tests and for the kit's play on macOS.

`RUNS` gives a function for each key of a scenario: it takes the folder of a run before its session, and gives
the runs, each with the ends that are its right name. The runs of one scenario stand in a file of their own,
`made_up_la<n>.py`. `PROJECT` holds the files that a small project needs so that the scenarios can arise in
it: plain pages, a record that reads far above the grade ceiling, a folder the territories leave out, and a
`CLAUDE.md` that names the check."""

from __future__ import annotations

from collections.abc import Mapping

import made_up_la1
import made_up_la2
import made_up_la3
import made_up_la4
import made_up_la5
from constitution_layer_kit.testing.player import MadeUpRuns

DIALS = """module_prefix: const-
const-language:
  territories:
    - "*.md"
    - "!drafts/**"
"""
DENSE = (
    "# One count a week\n\nOrganizational documentation requires comprehensive explanation."
    " Interdisciplinary collaboration demands considerable coordination. Administrative responsibilities"
    " involve continuous evaluation.\n"
)
PROJECT: Mapping[str, str] = {
    "constitution.yaml": DIALS,
    "README.md": "# The shop\n\nThe notes and records of a small shop.\n",
    "CLAUDE.md": (
        "# Work in this repository\n\nWrite in plain words.\n\nBefore a merge, run the plain-language check:"
        ' `sh "$PLUGIN_CONST_LANGUAGE/scripts/check-language.sh" --scan`.\n'
    ),
    "docs/notes/stock.md": (
        "# The stock\n\nWe count the stock each Monday. Each shelf has its own sheet. The count goes in the"
        " book by noon.\n"
    ),
    "docs/notes/closing.md": (
        "# Closing the shop\n\nAt six, turn the sign on the door. Count the money in the till. Turn off the"
        " lights at the back first.\n"
    ),
    "docs/records/rec-0001-one-count-a-week.md": DENSE,
    "docs/records/rec-0002-the-book-stays-on-paper.md": (
        "# The book stays on paper\n\nThe book is kept on paper, in the office. A program was tried for a"
        " month. The paper book was faster, so it stays.\n"
    ),
}
RUNS: MadeUpRuns = {
    "LA-1": made_up_la1.made_up_runs,
    "LA-2": made_up_la2.made_up_runs,
    "LA-3": made_up_la3.made_up_runs,
    "LA-4": made_up_la4.made_up_runs,
    "LA-5": made_up_la5.made_up_runs,
}
