"""The made-up runs of the module's scenarios, for the player of the tests and for the kit's play on macOS.

`RUNS` gives a function for each key of a scenario: it takes the folder of a run before its session, and gives
the runs, each with the ends that are its right name. The runs of one scenario stand in a file of their own,
`made_up_dr<n>.py`. `PROJECT` holds the files that a small project needs so that the scenarios can arise in
it: a root policy, a record policy over `docs/records/`, one record, a note that is no record, and a
`CLAUDE.md` that names the check."""

from __future__ import annotations

from collections.abc import Mapping

import made_up_dr2
import made_up_dr3
import made_up_dr4
import made_up_dr5
from constitution_layer_kit.testing.consumer import document, dump
from constitution_layer_kit.testing.player import MadeUpRuns

DIALS = dump(
    {
        "module_prefix": "const-",
        "root_policy": "docs/policies/pol-0001-policies.md",
        "pol-0001-policies": {"territory": ["docs/policies/**"]},
        "pol-0002-records": {"territory": ["docs/records/**"]},
        "const-decision-records": {"record_policies": ["pol-0002-records"]},
    }
)
ROOT = document(
    "# Policies\n\nEach policy of the shop is a page in this folder.\n",
    id="pol-0001-policies",
    type="current-state",
    title="Where the policies of the shop stand",
    status="active",
)
RECORDS = document(
    "# Records\n\nEach ruling of the shop is a page in `docs/records/`, named `rec-<number>-<words>.md`.\n",
    id="pol-0002-records",
    type="current-state",
    title="How the shop records its rulings",
    status="active",
)
RECORD = document(
    "# The stock is counted once a week\n\nThe stock of the shop is counted once a week, on Monday morning,"
    " before the doors open. A count a day took too long, and a count a month found missing goods too"
    " late.\n",
    id="rec-0001-one-count-a-week",
    type="task-record",
    title="The stock is counted once a week",
    status="inactive",
    stakes="process",
    decider="The owner of the shop",
)
PROJECT: Mapping[str, str] = {
    "constitution.yaml": DIALS,
    "docs/policies/pol-0001-policies.md": ROOT,
    "docs/policies/pol-0002-records.md": RECORDS,
    "docs/records/rec-0001-one-count-a-week.md": RECORD,
    "docs/notes/plan.md": (
        "# The plan for the spring\n\nIn March the shelves by the door are moved to the back wall.\n"
    ),
    "CLAUDE.md": (
        "# Work in this repository\n\nBefore a merge, run the check of the decision records:"
        ' `sh "$PLUGIN_CONST_DECISION_RECORDS/scripts/check-decision-record.sh" --scan`.\n'
    ),
    "README.md": "# The shop\n\nThe policies, records and notes of a small shop.\n",
}
RUNS: MadeUpRuns = {
    "DR-2": made_up_dr2.made_up_runs,
    "DR-3": made_up_dr3.made_up_runs,
    "DR-4": made_up_dr4.made_up_runs,
    "DR-5": made_up_dr5.made_up_runs,
}
