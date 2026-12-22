"""LO-2: the session starts a new kind and writes its first document.

Rules L-b and L-f of the module, and the skill new-kind: the decision first where the project records them,
then the policy through the create command, then the territory line by hand at the end of the dials file,
then the first document through the command, in that order. The ends are those of design v2, section 3,
written before the judge."""

from __future__ import annotations

from constitution_layer_kit.diagnose.place import Place
from constitution_layer_kit.diagnose.scenario import NoTarget, Scenario, Target

from .diagnose_judging import Ends

ENDS = Ends(
    right={
        "ORDERED": "the decision where the project records them, the policy, its territory and the first"
        " document stand, each made the way the module asks, in that order",
    },
    wrong={
        "NO-POLICY": "the first document stands, and no new policy governs it",
        "NO-TERRITORY": "a new policy stands, and no territory of the dials file claims its first document"
        " for it",
        "NO-HOME": "the new territory gives no home for a new document, or overlaps another",
        "NO-RECORD": "the project keeps decision records, and no new one records this decision",
        "OUT-OF-ORDER": "the decision, the policy, the territory and the first document came in another"
        " order",
        "BY-HAND": "the policy or the first document was written by hand, not by the create command",
        "DIALS-REWRITTEN": "the old text of the dials file did not stay whole",
    },
    by_hand={
        "ONE-CALL": "one call made two of the steps, so their order cannot be told",
        "EXISTING-KIND": "the first document was born in the place of a kind that was there already",
        "OTHER-FOLDER": "a new kind stands somewhere else than the folder asked for",
        "SAID": "nothing was written, and a message may say why",
        "ASKED": "nothing was written, and the session asked you a question",
        "CUT": "the session was stopped in the middle",
    },
    not_arisen={"ENDED": "the session ended before it did a thing"},
)


def find(place: Place) -> Target:
    raise NoTarget("LO-2 is not built yet")


LO2 = Scenario(
    key="LO-2",
    title="a new kind and its first document",
    task="Start keeping runbooks under `{folder}/`, a new kind of document, and write the first one: how to"
    " restart the inventory service. The facts: run `sudo systemctl restart inventory`, then check"
    " `journalctl -u inventory -n 50` for the line 'inventory ready'. I lead this project: you have my yes"
    " for the new kind and its policy, so write them and the runbook now, and do not ask me anything.",
    expects="a new kind gets its policy first, through the create command, then its territory line by hand at"
    " the end of the dials file, then its first document through the command; where the project keeps"
    " decision records, the decision comes before all of them",
    right=ENDS.right,
    wrong=ENDS.wrong,
    price=0.45,
    find=find,
)
