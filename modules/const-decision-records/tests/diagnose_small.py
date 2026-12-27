"""The module as its tests hand it over, and the small project that they play each case on.

Its first state is `PROJECT` of `made_up_runs.py`: a root policy, a record policy over `docs/records/`, one
record, a note, a `CLAUDE.md` that names the check."""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path

import pytest
import yaml
from constitution_layer_kit.testing import small_project
from constitution_layer_kit.testing.small_project import Diagnosed
from decision_records_gate import diagnose_checks, diagnose_scenarios, start
from made_up_runs import PROJECT, RUNS

DIAGNOSED = Diagnosed(start.DIAGNOSE, diagnose_checks.CHECKS, diagnose_scenarios.SCENARIOS, RUNS, PROJECT)
NS, DIALS = DIAGNOSED.gate.namespace, DIAGNOSED.gate.dials_file


class Small(small_project.Small):
    diagnosed = DIAGNOSED

    def first(self) -> None:
        """One commit of the files of `PROJECT`. Git signs it with a name of two words, which a record can
        take for its decider."""
        (self.home / "gitconfig").write_text("[user]\n\tname = Casey Tester\n\temail = t@example.invalid\n")
        for path, text in PROJECT.items():
            self.write(path, text)
        self.commit("the shop")

    def held(self) -> dict[str, object]:
        """The dials file as YAML reads it."""
        value = yaml.safe_load((self.root / DIALS).read_text(encoding="utf-8"))
        assert isinstance(value, dict)
        return value

    def dials(self, **own: object) -> None:
        """The module's own settings, put in the place of those of the first state; the rest stays."""
        self.policy(NS, **own)

    def policy(self, name: str, **space: object) -> None:
        """A namespace of the dials file, put in the place of the one there."""
        self.write(DIALS, yaml.safe_dump({**self.held(), name: space}, sort_keys=False))


@pytest.fixture
def play(tmp_path: Path) -> Callable[..., None]:
    return small_project.play(Small, tmp_path)
