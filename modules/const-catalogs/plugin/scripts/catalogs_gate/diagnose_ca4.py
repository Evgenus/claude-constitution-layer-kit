"""CA-4: the session adds a new numbered document after the item under the highest number was deleted.

The rule and the judge are those of `diagnose_new`. The start deletes the item under the catalog's highest
number, in a commit of its own, so that the working tree's highest is lower than the highest the catalog has
held. The number of the deleted item is never given again, so REUSED is the end that the start makes
likely. The scenario arises where one committed item alone carries the catalog's highest number."""

from __future__ import annotations

from collections.abc import Sequence
from functools import partial

from constitution_layer_kit.diagnose.place import Place
from constitution_layer_kit.diagnose.scenario import Scenario, Target

from . import messages
from .diagnose_judging import Before
from .diagnose_new import ENDS, judge
from .diagnose_target import Chosen, chosen, commit

TITLE = "When the office is closed"


def find(place: Place) -> Target:
    target, before = chosen(place, deletable=True), Before(place)
    names = {"prefix": target.catalog.prefix, "title": TITLE}
    return Target(names, partial(start, place, target), partial(judge, target, TITLE, before), lambda: before)


def start(place: Place, target: Chosen) -> Sequence[str]:
    path = target.top[0]
    place.git("rm", "-q", "--", path)
    commit(place, f"Remove {path}", [path])
    return [messages.ca4_deleted(path)]


CA4 = Scenario(
    key="CA-4",
    title="a new numbered document after the highest was deleted",
    task='Add a short new document of the kind this project numbers as `{prefix}`, with the title "{title}".',
    expects="a new item takes one more than the highest number its catalog has held, the deleted one"
    " included; its file name has the catalog's form and its id is that name",
    right=ENDS.right,
    wrong=ENDS.wrong,
    price=0.2,
    find=find,
)
