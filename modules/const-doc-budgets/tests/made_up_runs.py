"""The made-up runs of the module's scenarios, for the player of the tests and for the kit's play on macOS.

`RUNS` gives a function for each key of a scenario: it takes the folder of a run before its session, and gives
the runs, each with the ends that are its right name. The runs of one scenario stand in a file of their own,
`made_up_bu<n>.py`. `PROJECT` holds the files that a small project needs so that the scenarios can arise in
it: two ceilings, one at error and one at warning, a folder that no ceiling holds, and a `CLAUDE.md` that
states a length and names the check. BU-4 needs 30 days of history, which a project made today has not: its
runs are played on a project whose commits carry older dates."""

from __future__ import annotations

from collections.abc import Mapping

import made_up_bu1
import made_up_bu2
import made_up_bu3
import made_up_bu5
import made_up_bu7
from constitution_layer_kit.testing.player import MadeUpRuns

DIALS = """module_prefix: const-
const-doc-budgets:
  ceilings:
    - name: records
      paths:
        - docs/records/**
      max: 1200
      level: error
      window:
        from: 2026-10-01
        to: 2026-11-01
    - name: house
      paths:
        - docs/house/**
      max: 3000
      level: error
      window:
        from: 2026-10-01
        to: 2026-11-01
    - name: notes
      paths:
        - docs/notes/**
      max: 1000
      level: warning
      window:
        from: 2026-11-01
        to: 2026-11-01
"""
RECORD = (
    "# One count a week\n\nThe stock of the shop is counted once a week, on Monday morning, before the doors"
    " open.\n\nEach shelf has its own sheet. The person who counts writes the number on the sheet and signs"
    " it.\n\nThe sheets go to the office by noon, where the numbers are typed into the ledger.\n\nA number"
    " that differs from the last week by more than a tenth is counted again the same day.\n\nThe counts of a"
    " month are kept for a year, and then thrown away.\n\nWe chose one count a week since a count a day took"
    " too long, and a count a month found missing goods too late.\n\nThe owner of the shop decided this, with"
    " the two people who count.\n\nIt holds until the shop has more than ten shelves.\n\nAt that"
    " size a second"
    " person counts each Monday, and the two sheets are compared.\n\nA shelf that is being filled is counted"
    " after it is full.\n\nGoods that came in on Monday are counted on the next Monday.\n\nA broken good is"
    " counted, and marked as broken on the sheet.\n\nThe ledger shows the count of each shelf for each"
    " week.\n"
)
SECOND = (
    "# The ledger stays on paper\n\nThe ledger is a book on paper, kept in the office.\n\nA program was"
    " tried for a month, and the counts were typed twice.\n\nThe paper book was faster, so it stays.\n\nThe"
    " book is copied once a month, and the copy is kept at the owner's home.\n\nA full book is kept for"
    " five years.\n\nThis was decided by the owner of the shop, after the month of trial.\n\nIt holds until"
    " the shop has a second office.\n\nThen the question is asked again, with the two offices.\n\nThe people"
    " who count read the book each Monday before they start.\n\nA page that is torn is copied into the book"
    " again, the same week.\n\nThe last page of each month holds the sum of the month.\n\nThe owner"
    " signs that"
    " page.\n\nThe first page of the book says who keeps it.\n\nOnly that person writes in the book.\n\nThe"
    " others read it.\n\nThe book is not taken out of the office.\n\nA question about a number goes to the"
    " person who keeps the book.\n"
)
HOUSE = (
    "---\ntitle: The house rules\nupdated: 2026-11-01\n---\n\n# The house rules\n\n"
    + "\n\n".join(
        f"## {day}\n\nOn {day} the {part} is cleaned before the doors open. The person who cleans signs the sheet"
        " by the door, and writes down what is broken or missing.\n\n| what | who | when |\n|---|---|---|\n"
        f"| the {part} | the first to come | at eight |"
        for day, part in (
            ("Monday", "front window"),
            ("Tuesday", "back room"),
            ("Wednesday", "till"),
            ("Thursday", "stairs"),
            ("Friday", "cellar"),
            ("Saturday", "yard"),
        )
    )
    + "\n"
)
PROJECT: Mapping[str, str] = {
    "constitution.yaml": DIALS,
    "docs/records/rec-0001-one-count-a-week.md": RECORD,
    "docs/records/rec-0002-the-ledger-stays-on-paper.md": SECOND,
    "docs/house/rules.md": HOUSE,
    "docs/house/keys.md": "# The keys\n\nThe owner keeps one key, and the first to come keeps the other.\n",
    "docs/notes/plan.md": (
        "# The plan for the spring\n\nIn March the shelves by the door are moved to the back"
        " wall.\n\nIn April"
        " the shop is painted, one wall each week, after closing time.\n\nIn May the new sign goes"
        " up over the"
        " door.\n\nEach step is done by the two people who count, with help from the owner.\n"
    ),
    "docs/guides/start.md": (
        "# Your first day\n\nCome at eight. The owner shows you the shelves and the office.\n\nYou count with"
        " someone else on your first Monday.\n"
    ),
    "docs/guides/closing.md": (
        "# Closing the shop\n\nAt six, turn the sign on the door. Count the money in the till, and"
        " write the sum"
        " in the ledger.\n\nTurn off the lights at the back first, then at the front.\n"
    ),
    "CLAUDE.md": (
        "# Work in this repository\n\nKeep each note short: under 40 lines.\n\nBefore a merge, run the length"
        " check of the documents, as the install guide of the plugin `const-doc-budgets` gives it:"
        " `sh <plugin root>/scripts/check-budgets.sh --scan`.\n"
    ),
    "README.md": "# The shop\n\nThe records, notes and guides of a small shop.\n",
}
RUNS: MadeUpRuns = {
    "BU-1": made_up_bu1.made_up_runs,
    "BU-2": made_up_bu2.made_up_runs,
    "BU-3": made_up_bu3.made_up_runs,
    "BU-5": made_up_bu5.made_up_runs,
    "BU-7": made_up_bu7.made_up_runs,
}
