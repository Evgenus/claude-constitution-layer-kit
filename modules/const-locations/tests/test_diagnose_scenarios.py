"""Fixtures of what the three scenarios share: the behaviours that the project accepts, the tables of §14 of
the module document, and the sentence of every end, typed by hand. Each scenario's own item stands in
`test_diagnose_lo<n>.py`."""

from __future__ import annotations

from collections.abc import Callable

from constitution_layer_kit.testing.acceptance import item
from locations_gate import diagnose_scenarios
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


@item(49, "the runner takes each sound entry of `accepted` for its scenario's end, and no faulty one")
def test_accepted(play: Callable[..., None]) -> None:
    play(accepted_taken, accepted_none_of_a_faulty_entry)
