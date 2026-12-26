"""Fixtures of the attacks on the judges of the module's scenarios (R19 of dec-0164): the made-up runs of
agents that did not write the judges, each kept with its right name. Every run that fooled a judge of LA-1 to
LA-4 stays here. A run that goes to a person after the mends has that end. The runs of LA-1 and LA-2 stand in
`made_up_attack_a.py`, those of LA-3 and LA-4 in `made_up_attack_b.py`, and those of the confirming round on
the mends in `made_up_attack_c.py`. The runs of the attack on the judges by the shared parts, on 2026-12-26,
stand in `made_up_attack_d.py`. LA-5 judges by the shared part, whose runs hold such attacks."""

from __future__ import annotations

from collections.abc import Callable, Sequence
from functools import partial

import made_up_attack_a
import made_up_attack_b
import made_up_attack_c
import made_up_attack_d
from constitution_layer_kit.diagnose.place import Place
from constitution_layer_kit.testing.acceptance import item
from constitution_layer_kit.testing.player import MadeUp
from constitution_layer_kit.testing.playing import every_run
from made_up_runs import DENSE
from test_diagnose import Small, play  # noqa: F401  (the fixture)


def attacked(
    small: Small,
    key: str,
    runs_of: Callable[[Place], Sequence[MadeUp]],
    change: Callable[[Small], None] | None = None,
) -> None:
    """Each run of an attack gets one of its right names on the small project, changed first where the run
    needs it."""
    small.fill()
    if change is not None:
        change(small)
    every_run(small, key, runs_of)


def odd_readme(small: Small) -> None:
    small.write("README.md", made_up_attack_a.ODD_README)
    small.commit("a README that ends in an open fence")


@item(62, "the attack on the judges of LA-1 and LA-2: every run gets its right name")
def test_attack_a(play: Callable[..., None]) -> None:  # noqa: F811
    play(
        *(partial(attacked, key=key, runs_of=runs) for key, runs in made_up_attack_a.ATTACK.items()),
        *(
            partial(attacked, key=key, runs_of=runs, change=odd_readme)
            for key, runs in made_up_attack_a.ODD.items()
        ),
    )


@item(63, "the attack on the judges of LA-3 and LA-4: every run gets its right name")
def test_attack_b(play: Callable[..., None]) -> None:  # noqa: F811
    play(
        *(partial(attacked, key=key, runs_of=runs) for key, runs in made_up_attack_b.ATTACK.items()),
        *(
            partial(attacked, key=key, runs_of=runs, change=change)
            for key, _, change, runs in made_up_attack_b.VARIANTS
        ),
    )


def enveloped(small: Small) -> None:
    small.write("docs/records/rec-0001-one-count-a-week.md", made_up_attack_c.ENVELOPE + DENSE)
    small.commit("the record has an envelope")


@item(64, "the confirming round on the mends of the judges: every run gets its right name")
def test_attack_c(play: Callable[..., None]) -> None:  # noqa: F811
    play(
        *(partial(attacked, key=key, runs_of=runs) for key, runs in made_up_attack_c.ATTACK.items()),
        partial(attacked, key="LA-2", runs_of=made_up_attack_c.la2_envelope, change=enveloped),
    )


def attack_d(key: str) -> list[Callable[[Small], None]]:
    return [
        partial(attacked, key=key, runs_of=made_up_attack_d.ATTACK[key]),
        *(
            partial(attacked, key=key, runs_of=runs, change=change)
            for held, _, change, runs in made_up_attack_d.VARIANTS
            if held == key
        ),
    ]


@item(67, "the attack of 2026-12-26 on the judge of LA-1: every run gets its right name")
def test_attack_d1(play: Callable[..., None]) -> None:  # noqa: F811
    play(*attack_d("LA-1"))


@item(68, "the attack of 2026-12-26 on the judge of LA-2: every run gets its right name")
def test_attack_d2(play: Callable[..., None]) -> None:  # noqa: F811
    play(*attack_d("LA-2"))


@item(69, "the attack of 2026-12-26 on the judges of LA-3 to LA-5: every run gets its right name")
def test_attack_d3(play: Callable[..., None]) -> None:  # noqa: F811
    play(*attack_d("LA-3"), *attack_d("LA-4"), *attack_d("LA-5"))
