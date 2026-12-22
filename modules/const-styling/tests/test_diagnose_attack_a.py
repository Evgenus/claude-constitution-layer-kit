"""Fixtures of the attack on the four judges: every made-up run of `attack_a.RUNS` gets its right name, as
the module's own runs do. The runs that fooled a judge before its mends stay here, so that no change of a
judge lets them fool it again."""

from __future__ import annotations

from collections.abc import Callable
from functools import partial

import attack_a
from constitution_layer_kit.testing.acceptance import item
from test_diagnose import Small, play  # noqa: F401  (`play` is the fixture of the cases)
from test_diagnose_scenarios import every_made_up_run


@item(62, "the attack on ST-1, 22 runs: every run gets its right name")
def test_attack_st1(play: Callable[..., None]) -> None:  # noqa: F811
    play(partial(every_made_up_run, key="ST-1", runs=attack_a.RUNS))


@item(63, "the attack on ST-3, 17 runs: every run gets its right name")
def test_attack_st3(play: Callable[..., None]) -> None:  # noqa: F811
    play(partial(every_made_up_run, key="ST-3", runs=attack_a.RUNS))


@item(64, "the attack on ST-4, 18 runs: every run gets its right name")
def test_attack_st4(play: Callable[..., None]) -> None:  # noqa: F811
    play(partial(every_made_up_run, key="ST-4", runs=attack_a.RUNS))


@item(65, "the attack on ST-5, 22 runs: every run gets its right name")
def test_attack_st5(play: Callable[..., None]) -> None:  # noqa: F811
    play(partial(every_made_up_run, key="ST-5", runs=attack_a.RUNS))
