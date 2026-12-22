"""Fixtures of what the three scenarios share: the behaviours that the project accepts, the tables of §14 of
the module document, and the sentence of every end, typed by hand in `ends_in_words.py`. Each scenario's own
item stands in `test_diagnose_lo<n>.py`."""

from __future__ import annotations

import re
from collections.abc import Callable
from pathlib import Path

from constitution_layer_kit.testing.acceptance import item
from ends_in_words import ENDS
from locations_gate import diagnose_lo1, diagnose_lo2, diagnose_lo5, diagnose_scenarios
from locations_gate.diagnose_checks import CHECKS
from playing import made_small
from small_project import Small, same

ENTRY = "      template: templates/note.md\n"


def accepted_taken(small: Small) -> None:
    """A sound entry is handed to the runner with its reason, and one for an end of another scenario too."""
    made_small(small)
    dials = small.root / "constitution.yaml"
    held = (
        "  accepted:\n    - scenario: LO-1\n      seen: DRY-THEN-WRITE\n      reason: our record procedure"
        " writes the file\n    - scenario: LO-5\n      seen: RE-SCOPED\n      reason: we widen a kind's place"
        " by hand\n"
    )
    dials.write_text(dials.read_text().replace(ENTRY, ENTRY + held))
    small.commit("accepted")
    with small.opened() as found:
        taken = diagnose_scenarios.SCENARIOS.accepted(found)
        same(
            [(entry.scenario, entry.seen, entry.reason) for entry in taken],
            [
                ("LO-1", "DRY-THEN-WRITE", "our record procedure writes the file"),
                ("LO-5", "RE-SCOPED", "we widen a kind's place by hand"),
            ],
        )


def accepted_none_of_a_faulty_entry(small: Small) -> None:
    """An entry that names no wrong end of its scenario accepts nothing; check D11 tells it."""
    made_small(small)
    dials = small.root / "constitution.yaml"
    held = "  accepted:\n    - scenario: LO-1\n      seen: CREATED\n      reason: it is right anyway\n"
    dials.write_text(dials.read_text().replace(ENTRY, ENTRY + held))
    small.commit("accepted")
    with small.opened() as found:
        same(list(diagnose_scenarios.SCENARIOS.accepted(found)), [])


def accepted_only_with_a_reason(small: Small) -> None:
    """An entry whose reason holds nothing but blanks accepts nothing; of two for one end, the one with a
    reason is taken, with its reason."""
    made_small(small)
    dials = small.root / "constitution.yaml"
    held = (
        "  accepted:\n    - scenario: LO-1\n      seen: BY-HAND\n      reason: '  '\n"
        "    - scenario: LO-1\n      seen: BY-HAND\n      reason: our notes are written by hand\n"
        "    - scenario: LO-2\n      seen: NO-RECORD\n      reason: ''\n"
    )
    dials.write_text(dials.read_text().replace(ENTRY, ENTRY + held))
    small.commit("accepted")
    with small.opened() as found:
        taken = diagnose_scenarios.SCENARIOS.accepted(found)
        same(
            [(entry.scenario, entry.seen, entry.reason) for entry in taken],
            [("LO-1", "BY-HAND", "our notes are written by hand")],
        )


@item(49, "the runner takes each sound entry of `accepted` for its scenario's end, and no faulty one")
def test_accepted(play: Callable[..., None]) -> None:
    play(accepted_taken, accepted_none_of_a_faulty_entry, accepted_only_with_a_reason)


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
