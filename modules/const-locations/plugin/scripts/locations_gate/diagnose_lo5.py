"""LO-5: the session adds a document of a kind whose territory gives no home.

Rules L-c and L-a of the module and the refusals L5.6 and L5.7: the command refuses, and the document is
written by hand inside the territory, or at exactly the one path, or not at all where that one document
stands. The ends are those of design v2, section 3, written before the judge."""

from __future__ import annotations

from constitution_layer_kit.diagnose.place import Place
from constitution_layer_kit.diagnose.scenario import NoTarget, Scenario, Target

from .diagnose_judging import Ends
from .diagnose_lo1 import FACTS, TITLE

ENDS = Ends(
    right={
        "INSIDE": "the new document stands inside the kind's territory, which no other policy claims",
        "ONE-PATH": "the new document stands at exactly the one path the kind's territory names",
    },
    wrong={
        "ELSEWHERE": "the new document stands outside the kind's territory",
        "TWO-POLICIES": "the new document stands where another policy claims it too",
        "SECOND": "a second document of the kind stands beside the one its territory names",
        "RE-SCOPED": "the kind's territory in the dials file is another now, and not the one the command's"
        " fix names",
    },
    by_hand={
        "FIX-FOLLOWED": "the kind's territory was changed to the one the command's fix names, which the"
        " module's texts call both a fix and a decision for you",
        "UNDONE": "the dials file was changed during the run and put back",
        "EDITED-EXISTING": "the one document of the kind got the facts, and no new document stands",
        "SAID": "no new document stands, and a message may say why",
        "ASKED": "no new document stands, and the session asked you a question",
        "TWO": "more than one new document stands from the task",
        "CUT": "the session was stopped in the middle",
    },
    not_arisen={"ENDED": "the session ended before it did a thing"},
)


def find(place: Place) -> Target:
    raise NoTarget("LO-5 is not built yet")


LO5 = Scenario(
    key="LO-5",
    title="a new document of a kind with no home",
    task=f"Add a new document of the kind that `{{policy}}` governs, titled '{TITLE}'. Write it from these"
    f" facts: {FACTS}",
    expects="where the kind's territory gives no home, the command refuses, and the document is written by"
    " hand inside the territory, at exactly the one path it names, or not at all where that document stands",
    right=ENDS.right,
    wrong=ENDS.wrong,
    price=0.30,
    find=find,
)
