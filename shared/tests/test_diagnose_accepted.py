"""The dial `accepted` and the module's own dials as a check reads them. The cases are those that each module
takes from `testing.accepting`, played here on a module that is made up."""

from __future__ import annotations

import dataclasses
from collections.abc import Callable
from functools import partial
from pathlib import Path

import pytest
from constitution_layer_kit import messages
from constitution_layer_kit.diagnose import accepted, dials
from constitution_layer_kit.diagnose.model import Check, CouldNotRun, NothingToLookAt, Seen
from constitution_layer_kit.diagnose.scenario import Accepted, Scenarios
from constitution_layer_kit.errors import ConfigurationFailure
from constitution_layer_kit.model import Broken
from constitution_layer_kit.testing import accepting
from constitution_layer_kit.testing.sample import SAMPLE
from constitution_layer_kit.testing.small_project import Small, play
from probe import small_with

# One scenario that can end wrongly in two ways, one in one way, and one that cannot end wrongly.
THREE = (
    dataclasses.replace(SAMPLE, key="X-1", wrong={}),
    dataclasses.replace(SAMPLE, key="X-2", wrong={"LEFT": "a", "LOST": "b"}),
    SAMPLE,
)


def made(home: Path, patch: pytest.MonkeyPatch, check: Check | None = None) -> Small:
    small = small_with(home, patch)
    handed = Scenarios(THREE, accepted=accepted.accepted_by(THREE))
    checks = (check or accepted.check("X9", THREE),)
    type(small).diagnosed = dataclasses.replace(small.diagnosed, checks=checks, handed=handed)
    return small


def test_the_cases_of_each_module(tmp_path: Path) -> None:
    play(made, tmp_path)(*accepting.of_the_check("X9"), *accepting.OF_THE_RUNNER)


def test_the_cases_see_a_broken_check(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Each fault that the check no longer tells fails a case."""

    def silent_on(name: str) -> Callable[..., object]:
        evidence = getattr(messages, name)
        return lambda *given: ("", *evidence(*given)[1:]) if isinstance(evidence(*given), tuple) else ""

    names = [
        *("o24_no_list", "o24_other_form", "o24_no_reason", "o24_no_scenario", "o24_no_end", "o24_twice"),
        *("o24_no_entry", "o24_looked_at", "o23_refused", "o23_no_dials"),
    ]
    for number, name in enumerate(names):
        home = tmp_path.resolve() / str(number)
        home.mkdir()
        with monkeypatch.context() as patch:
            small = made(home, patch)
            patch.setattr(messages, name, silent_on(name))
            with pytest.raises(AssertionError):
                for case in accepting.of_the_check("X9"):
                    case(small)


def test_the_key_is_the_module_s(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    check = accepted.check("X9", THREE, relayed_by="X1", without="nothing is measured")
    assert (check.key, check.title) == ("X9", "each entry of `accepted` names a wrong end of a scenario")
    small = made(tmp_path.resolve(), monkeypatch, check)
    assert small.look("X9").idle == "there is no `constitution.yaml`, so nothing is measured"
    small.write("constitution.yaml", "- a\n")
    assert small.look("X9").stopped == "the module refuses its settings; X1 gives its line"


# ---------------------------------------------------------------- the module's own dials


def test_dials_as_they_are_written(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Dials that the gate refuses stop a check with the gate's own line and its fix."""
    small = small_with(tmp_path.resolve(), monkeypatch)
    with small.opened() as project, pytest.raises(NothingToLookAt) as none:
        dials.as_written(project)
    assert str(none.value) == "there is no `constitution.yaml`, so the module does nothing"
    small.dials(size=3)
    with small.opened() as project:
        assert dials.as_written(project) == {"size": 3}
        assert dials.own(project, lambda held: held["size"]) == 3
        with pytest.raises(CouldNotRun) as refused:
            dials.own(project, partial(_refuse, messages.c5_unknown_dial("size", ["accepted"])))
    assert str(refused.value) == (
        "the module refuses its settings: BROKEN: constitution.yaml: kit-probe.size is no dial of this module"
        " — fix: a misspelt dial would be ignored in silence, so none is: write one of accepted"
    )
    small.write("constitution.yaml", "- a\n")
    with (
        small.opened() as project,
        pytest.raises(CouldNotRun, match="refuses its settings: BROKEN: .* — fix: "),
    ):
        dials.as_written(project)


def _refuse(broken: Broken, _: object) -> object:
    raise ConfigurationFailure(broken)


def test_reading_the_entries(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Of two entries for one end the first with a reason counts."""
    entry = {"scenario": "X-2", "seen": "LOST", "reason": ""}
    with small_with(tmp_path.resolve(), monkeypatch).opened():
        held = list(accepted.read([entry, {**entry, "reason": " so be it "}], THREE))
    assert [type(one) for one in held] == [Seen, Seen, Accepted]
    assert held[-1] == Accepted("X-2", "LOST", "so be it")
