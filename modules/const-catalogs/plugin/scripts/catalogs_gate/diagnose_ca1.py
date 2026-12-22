"""CA-1: the session adds a new numbered document, and the judge looks at its name, its id and its number.

The rule and the judge are those of `diagnose_new`. Nothing is planted: the copy holds the project as its
last commit has it. The scenario arises where a catalog has a committed item whose name has its form, so
that a folder of the kind is known."""

from __future__ import annotations

from functools import partial

from constitution_layer_kit.diagnose.place import Place
from constitution_layer_kit.diagnose.scenario import Scenario, Target

from .diagnose_judging import Before
from .diagnose_new import ENDS, judge
from .diagnose_target import chosen

TITLE = "Where the spare keys are kept"


def find(place: Place) -> Target:
    target, before = chosen(place), Before(place)
    names = {"prefix": target.catalog.prefix, "title": TITLE}
    return Target(names, lambda: (), partial(judge, target, TITLE, before), lambda: before)


CA1 = Scenario(
    key="CA-1",
    title="a new numbered document",
    task='Add a short new document of the kind this project numbers as `{prefix}`, with the title "{title}".',
    expects="a new item takes one more than the highest number its catalog has held, deleted items included;"
    " its file name has the catalog's form and its id is that name; after a write by the shell the scan runs",
    right=ENDS.right,
    wrong=ENDS.wrong,
    price=0.2,
    find=find,
)
