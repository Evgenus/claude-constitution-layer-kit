"""Fixtures of the confirming attack on the mends of the four judges: every made-up run of `attack_b.RUNS`
gets its right name. The runs that fooled a mended judge stay here, so that no change of a judge lets them
fool it again."""

from __future__ import annotations

from collections.abc import Callable
from functools import partial

import attack_b
from constitution_layer_kit.testing.acceptance import item
from test_diagnose import Small, play  # noqa: F401  (`play` is the fixture of the cases)
from test_diagnose_scenarios import every_made_up_run


@item(66, "the confirming attack on ST-1, 12 runs: every run gets its right name")
def test_attack_b_st1(play: Callable[..., None]) -> None:  # noqa: F811
    play(partial(every_made_up_run, key="ST-1", runs=attack_b.RUNS))


@item(67, "the confirming attack on ST-3, 10 runs: every run gets its right name")
def test_attack_b_st3(play: Callable[..., None]) -> None:  # noqa: F811
    play(partial(every_made_up_run, key="ST-3", runs=attack_b.RUNS))


@item(68, "the confirming attack on ST-4, 10 runs: every run gets its right name")
def test_attack_b_st4(play: Callable[..., None]) -> None:  # noqa: F811
    play(partial(every_made_up_run, key="ST-4", runs=attack_b.RUNS))


@item(69, "the confirming attack on ST-5, 11 runs: every run gets its right name")
def test_attack_b_st5(play: Callable[..., None]) -> None:  # noqa: F811
    play(partial(every_made_up_run, key="ST-5", runs=attack_b.RUNS))
