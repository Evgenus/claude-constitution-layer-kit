"""Fixtures of what the three scenarios share: the behaviours that the project accepts, the tables of §14 of
the module document, and the sentence of every end, typed by hand in `ends_in_words.py`. Each scenario's own
item stands in `test_diagnose_lo<n>.py`."""

from __future__ import annotations

import re
from collections.abc import Callable
from pathlib import Path

from constitution_layer_kit.testing import accepting
from constitution_layer_kit.testing.acceptance import item
from constitution_layer_kit.testing.small_project import same
from ends_in_words import ENDS
from locations_gate import diagnose_lo1, diagnose_lo2, diagnose_lo5, diagnose_scenarios
from locations_gate.diagnose_checks import CHECKS
from test_diagnose import play  # noqa: F401  (the fixture that plays each case)


@item(49, "the runner takes each sound entry of `accepted` for its scenario's end, and no faulty one")
def test_accepted(play: Callable[..., None]) -> None:  # noqa: F811
    play(*accepting.OF_THE_RUNNER)


MODULE_DOC = Path(__file__).resolve().parent.parent / "MODULE.md"


def section_14() -> str:
    text = MODULE_DOC.read_text(encoding="utf-8")
    return text[text.index('<a id="t14"></a>') :]


@item(
    50,
    "the tables of §14 name each check and each scenario that the code holds, with the scenario's right and"
    " wrong ends",
)
def test_tables() -> None:
    held = section_14()
    same(re.findall(r"^\| (D\d+) \|", held, re.M), [check.key for check in CHECKS])
    rows = {
        found[0]: found[1:] for found in re.findall(r"^\| (LO-\d) \| .*? \| (.*?) \| (.*?) \|$", held, re.M)
    }
    scenarios = {scenario.key: scenario for scenario in diagnose_scenarios.SCENARIOS.scenarios}
    same(sorted(rows), sorted(scenarios))
    for key, (right, wrong) in rows.items():
        same(re.findall(r"`([A-Z-]+)`", right), list(scenarios[key].right))
        same(re.findall(r"`([A-Z-]+)`", wrong), list(scenarios[key].wrong))


@item(51, "the sentence of every end of the three scenarios stands in the tests word for word")
def test_ends_in_words() -> None:
    held = {"LO-1": diagnose_lo1, "LO-2": diagnose_lo2, "LO-5": diagnose_lo5}
    for key, module in held.items():
        code = {
            end: (kind, said)
            for kind in ("right", "wrong", "by_hand", "not_arisen")
            for end, said in getattr(module.ENDS, kind).items()
        }
        same(code, ENDS[key])
