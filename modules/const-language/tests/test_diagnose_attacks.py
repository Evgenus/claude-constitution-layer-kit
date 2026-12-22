"""Fixtures of the attacks on the judges of the module's scenarios (R19 of dec-0164): the made-up runs of two
agents that did not write the judges, each kept with its right name. Every run that fooled a judge before the
mends stays here. A run that goes to a person after the mends keeps that end beside the one its attacker
named. The runs of LA-1 and LA-2 stand in `made_up_attack_a.py`, those of LA-3 to LA-5 in
`made_up_attack_b.py`, and those of the confirming round on the mends in `made_up_attack_c.py`."""

from __future__ import annotations

from collections.abc import Callable, Sequence
from functools import partial

import made_up_attack_a
import made_up_attack_b
import made_up_attack_c
import test_diagnose_scenarios as scenarios
from constitution_layer_kit.diagnose.place import Place
from constitution_layer_kit.testing import player
from constitution_layer_kit.testing.acceptance import item
from constitution_layer_kit.testing.player import MadeUp
from language_gate import diagnose_scenarios
from made_up_runs import DENSE
from test_diagnose import Small, play  # noqa: F401  (the fixture)


def attacked(
    small: Small,
    key: str,
    runs_of: Callable[[Place], Sequence[MadeUp]],
    change: Callable[[Small], None] | None = None,
) -> None:
    """Each run of an attack gets one of its right names on the small project, changed first where the run
    needs it. A failure names every run that did not."""
    scenarios.made_small(small)
    if change is not None:
        change(small)
    scenarios.unclocked(small)
    scenario, wrong = scenarios.SCENARIOS[key], []
    with small.opened() as found, scenarios.one_folder() as prepare:
        with player.plain():
            made_up = runs_of(prepare(found))
        assert len({run.name for run in made_up}) == len(made_up), "two runs share a name"
        for run in made_up:
            verdict = player.played(found, diagnose_scenarios.SCENARIOS, scenario, run, small.home).verdict
            if verdict.end not in run.ends:
                wrong.append(f"{run.name}: {verdict}, wanted {run.ends}")
    assert not wrong, f"{len(wrong)} of {len(made_up)} runs got a wrong name:\n" + "\n".join(wrong)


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


@item(63, "the attack on the judges of LA-3, LA-4 and LA-5: every run gets its right name")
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
