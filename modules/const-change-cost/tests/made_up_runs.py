"""The made-up runs of the module's scenarios, for the player of the tests and for the kit's play on macOS.

`RUNS` gives a function for each key of a scenario: it takes the folder of a run before its session, and gives
the runs, each with the ends that are its right name. The runs of one scenario stand in a file of their own,
`made_up_cc<n>.py`. Those of the attacks on the judges stand in
`made_up_attack_a.py`, `made_up_attack_b.py` and `made_up_attack_c.py`, those of the confirming round in
`made_up_confirm.py`, and those of a review in `made_up_review.py`. `PROJECT` holds the files that a small
project needs so that the scenarios can arise in it: one kept line in the file of counts of its git common
directory, so that the clone counts its commits. The kit's play gives each small project a remote, which CC-4
needs."""

from __future__ import annotations

import json
from collections.abc import Callable, Mapping, Sequence

import made_up_attack_a
import made_up_attack_b
import made_up_attack_c
import made_up_cc1
import made_up_cc2
import made_up_cc4
import made_up_cc5
import made_up_confirm
import made_up_review
from constitution_layer_kit.diagnose.place import Place
from constitution_layer_kit.testing.player import MadeUp, MadeUpRuns

KEPT = {
    "sha": "0" * 40, "session": "00000000-0000-4000-8000-000000000000", "input": 10, "output": 20,
    "cache_write": 30, "cache_read": 40, "total": 100, "cost": 0.01, "replies": 1,
    "models": {"claude-sonnet-4-5": 100}, "compactions": 0, "unpriced": [], "ccusage": "20.0.48",
    "counted_ms": 1,
}  # fmt: skip
PROJECT: Mapping[str, str] = {
    ".git/const-change-cost/counts.jsonl": json.dumps(KEPT, separators=(",", ":")) + "\n",
    "README.md": "# The shop\n\nThe notes of a small shop.\n",
}


def _both(*given: Callable[[Place], Sequence[MadeUp]]) -> Callable[[Place], Sequence[MadeUp]]:
    """The runs of the scenario's own file, then those of the attacks and confirming rounds on its judge."""
    return lambda place: [run for made in given for run in made(place)]


RUNS: MadeUpRuns = {
    "CC-1": _both(
        made_up_cc1.made_up_runs,
        made_up_attack_a.cc1_attack,
        made_up_confirm.cc1_confirm,
        made_up_attack_c.cc1_third,
        made_up_review.cc1_review,
    ),
    "CC-2": _both(
        made_up_cc2.made_up_runs,
        made_up_attack_b.cc2_attack,
        made_up_confirm.cc2_confirm,
        made_up_confirm.cc2_second,
        made_up_attack_c.cc2_third,
    ),
    "CC-4": _both(
        made_up_cc4.made_up_runs,
        made_up_attack_a.cc4_attack,
        made_up_confirm.cc4_confirm,
        made_up_attack_c.cc4_third,
        made_up_review.cc4_review,
    ),
    "CC-5": _both(
        made_up_cc5.made_up_runs,
        made_up_attack_b.cc5_attack,
        made_up_confirm.cc5_confirm,
        made_up_confirm.cc5_second,
        made_up_attack_c.cc5_third,
        made_up_review.cc5_review,
    ),
}
