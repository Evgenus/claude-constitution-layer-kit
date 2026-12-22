"""Fixtures of the confirming read of the second mends: every made-up run of `attack_c.RUNS` gets its right
name."""

from __future__ import annotations

from collections.abc import Callable
from functools import partial

import attack_c
from constitution_layer_kit.testing.acceptance import item
from test_diagnose import Small, play  # noqa: F401  (`play` is the fixture of the cases)
from test_diagnose_scenarios import every_made_up_run


@item(70, "the confirming read's runs on ST-1, ST-3 and ST-5: every run gets its right name")
def test_attack_c(play: Callable[..., None]) -> None:  # noqa: F811
    play(*(partial(every_made_up_run, key=key, runs=attack_c.RUNS) for key in attack_c.RUNS))
