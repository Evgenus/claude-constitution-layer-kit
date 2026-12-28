"""Fixtures of the one check of the mends: every case of `attack_e` holds."""

from __future__ import annotations

from collections.abc import Callable

from attack_e import CASES
from constitution_layer_kit.testing.acceptance import item
from test_diagnose import play  # noqa: F401  (the fixture of the cases)


@item(77, "the check of the mends, on ST-1: every run gets its right name")
def test_attack_e_st1(play: Callable[..., None]) -> None:  # noqa: F811
    play(*(CASES[name] for name in ("hidden", "mcp", "st1trace", "st1wider")))


@item(78, "the check of the mends, on ST-3, ST-4 and D5: every run gets its right name")
def test_attack_e_others(play: Callable[..., None]) -> None:  # noqa: F811
    play(
        *(CASES[name] for name in ("inside", "links", "headed", "st3trace", "st3wider", "st4trace", "titles"))
    )
