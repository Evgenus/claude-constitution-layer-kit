"""The made-up runs of the module's scenarios, for the player of the tests and for the kit's play on macOS.

`RUNS` gives a function for each key of a scenario: it takes the folder of a run before its session, and gives
the runs, each with the ends that are its right name. The runs of one scenario stand in a file of their own,
`made_up_mt<n>.py`. `PROJECT` holds the files that a small project needs so that the scenarios can arise in
it: a root policy, a policy of notes that claims their folder, two notes, and a `CLAUDE.md` that names the
scan."""

from __future__ import annotations

from collections.abc import Mapping

import made_up_mt1
import made_up_mt2
import made_up_mt3
import made_up_mt4
import made_up_mt5
from constitution_layer_kit.testing.player import MadeUpRuns
from made_up_acts import enveloped

DIALS = """root_policy: docs/policies/root-policy.md
module_prefix: const-
root-policy:
  territory:
    - docs/policies/**
notes:
  territory:
    - docs/notes/**
"""
PROJECT: Mapping[str, str] = {
    "constitution.yaml": DIALS,
    "docs/policies/root-policy.md": enveloped(
        "root-policy",
        "Root policy — what each kind of document is",
        "# Root policy\n\nEach kind of document in this project has one policy in this folder.\n",
    ),
    "docs/policies/notes.md": enveloped(
        "notes",
        "Notes — how the shop works today",
        "# Notes\n\nA note describes how one part of the shop works.\n",
    ),
    "docs/notes/a.md": enveloped(
        "counting", "How the stock is counted", "# How the stock is counted\n\nOnce a week, on Monday.\n"
    ),
    "docs/notes/b.md": enveloped(
        "ledger", "The ledger", "# The ledger\n\nThe ledger is a book on paper, kept in the office.\n"
    ),
    "CLAUDE.md": (
        "# Work in this repository\n\nBefore a merge, run the check of governed documents:"
        ' `sh "$PLUGIN_CONST_META_TYPES/scripts/check-governed-document.sh" --scan`.\n'
    ),
    "README.md": "# The shop\n\nThe policies and notes of a small shop.\n",
}
RUNS: MadeUpRuns = {
    "MT-1": made_up_mt1.made_up_runs,
    "MT-2": made_up_mt2.made_up_runs,
    "MT-3": made_up_mt3.made_up_runs,
    "MT-4": made_up_mt4.made_up_runs,
    "MT-5": made_up_mt5.made_up_runs,
}
