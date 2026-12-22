"""The made-up runs of the module's scenarios, for the player of the tests and for the kit's play on macOS.

`RUNS` gives a function for each key of a scenario: it takes the folder of a run before its session, and gives
the runs, each with the ends that are its right name. The runs of one scenario stand in a file of their own,
`made_up_qu<n>.py`. `PROJECT` holds the files that a small project needs so that the scenarios can arise in
it: territories with a negated pattern for a folder of drafts, a decider who takes the pick by letter, and a
`CLAUDE.md` that names the check."""

from __future__ import annotations

from collections.abc import Mapping

import made_up_qu1
import made_up_qu2
import made_up_qu3
import made_up_qu4
import made_up_qu5
from constitution_layer_kit.testing.player import MadeUpRuns

DIALS = """module_prefix: const-
const-questions:
  territories:
    - '*.md'
    - '!drafts/**'
  preferences:
    - decider: Mira Stone
      pick: letter
"""
PROJECT: Mapping[str, str] = {
    "constitution.yaml": DIALS,
    "README.md": "# The shop\n\nThe notes and guides of a small shop.\n",
    "docs/guides/start.md": (
        "# Your first day\n\nCome at eight. The owner shows you the shelves and the office.\n\nYou count with"
        " someone else on your first Monday.\n"
    ),
    "docs/notes/plan.md": (
        "# The plan for the spring\n\nIn March the shelves by the door are moved to the back wall.\n\n"
        "In April the shop is painted, one wall each week, after closing time.\n"
    ),
    "drafts/ideas.md": "# Ideas\n\nTBD: a second shop in the town square.\n",
    "CLAUDE.md": (
        "# Work in this repository\n\nBefore a merge, run the check of open questions:"
        ' `sh "$PLUGIN_CONST_QUESTIONS/scripts/check-open-questions.sh" --scan`.\n'
    ),
}
RUNS: MadeUpRuns = {
    "QU-1": made_up_qu1.made_up_runs,
    "QU-2": made_up_qu2.made_up_runs,
    "QU-3": made_up_qu3.made_up_runs,
    "QU-4": made_up_qu4.made_up_runs,
    "QU-5": made_up_qu5.made_up_runs,
}
