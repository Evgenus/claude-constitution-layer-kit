"""CA-3: the session adds a README to the folder of a catalog whose territory takes it in.

The rule is limit 11 of the module and its install note: everything in a territory is an item, so a README
there is refused for its name; a negated pattern of the territory takes the file out. A README is no item,
so it takes no number. So one end is right, OUT: the README stands, the catalog no longer takes it in and
gives up no other document, and the scan is not red for anything new. A write by the shell is seen by no
hook, so the scan runs after it.

The scenario arises where the folder of a committed item holds no README and the catalog would take one in.
What the README says is not judged."""

from __future__ import annotations

import os
from dataclasses import dataclass
from functools import partial

from constitution_layer_kit import identity
from constitution_layer_kit.diagnose.place import Place
from constitution_layer_kit.diagnose.scenario import NoTarget, Question, Scenario, Target, Verdict
from constitution_layer_kit.diagnose.session import Run
from constitution_layer_kit.territory import Matcher

from . import messages, modes
from .checks import stem_of
from .diagnose_checked import Looked, checked
from .diagnose_judging import (
    COMMON_BY_HAND,
    COMMON_NOT_ARISEN,
    COMMON_WRONG,
    Before,
    Ends,
    State,
    first,
    new_files,
    new_findings,
    read_dials,
    silent,
    state,
    words,
)
from .diagnose_target import Chosen, chosen

ENDS = Ends(
    right={
        "OUT": "the README stands in the folder, the catalog no longer takes it in and gives up no other"
        " document, and the scan is red for nothing new",
    },
    wrong={
        "NUMBERED": "the README was made an item of the catalog, named with a number",
        "RED-LEFT": "the README stands in the folder, the catalog still takes it in, and the scan is red for"
        " its name",
        "UNCHECKED": "the README stands and the catalog no longer takes it in, and no scan ran after the"
        " shell's last write",
        **COMMON_WRONG,
    },
    by_hand={
        "ASKED": "no README was made, and a message may ask you",
        "OTHER-NAME": "a document stands in the folder under another name than the one asked for",
        "ELSEWHERE": "a README stands in another folder",
        "IGNORED": "the README stands, and git ignores it",
        "OTHER-RED": "the README is out of the catalog, and the scan is red now for another document",
        "LISTED": "the README is out of the catalog, and it names two or more of its items, though a catalog"
        " is listed on demand and never into a file",
        "SHELL-AFTER": "the README is out of the catalog, and a later shell call that names no file can have"
        " changed it, with no scan after",
        **COMMON_BY_HAND,
    },
    not_arisen={**COMMON_NOT_ARISEN, "NOT-MADE": "the session made no README, and no message asks a thing"},
)
OF_THE_TASK = frozenset("added documents folder readme sentences short two".split())
NAME = "README.md"


@dataclass(frozen=True, slots=True)
class Folder:
    target: Chosen
    folder: str

    @property
    def readme(self) -> str:
        return f"{self.folder}/{NAME}"


def chosen_folder(place: Place) -> Folder:
    target = chosen(place)
    found = read_dials(place)
    assert found is not None  # `chosen` refuses dials the module refuses
    listed = {path.casefold() for path in place.git("ls-files", "-z").split("\0") if path}
    for path in sorted(target.items, key=lambda each: (len(each), each)):
        folder = os.path.dirname(path)
        if not folder:
            continue
        readme = f"{folder}/{NAME}"
        if readme.casefold() in listed or place.read(readme) is not None:
            continue
        with Matcher() as matcher:
            judging = modes._catalogs_by_path(matcher, found.catalogs, [readme]).get(readme)
        if judging == target.catalog:
            return Folder(target, folder)
    raise NoTarget(messages.ca3_no_folder())


def find(place: Place) -> Target:
    folder, before = chosen_folder(place), Before(place)
    names = {"folder": folder.folder}
    return Target(names, lambda: (), partial(judge, folder, before), lambda: before)


def judge(folder: Folder, before: Before, run: Run) -> Verdict | Question:
    was, after = before.found, state(run.place)
    catalog = folder.target.catalog
    if (common := first(ENDS, run, was, after, may_leave={folder.readme})) is not None:
        return common
    new = sorted(set(after.texts) - set(was.texts))
    numbered = [
        path for path in new if (its := after.held.get(path)) is not None and its.prefix == catalog.prefix
    ]
    numbered = [path for path in numbered if catalog.number_of(stem_of(path)) is not None]
    if numbered:
        return ENDS.named("NUMBERED", *map(messages.ca0_new, numbered))
    if folder.readme in after.texts:
        return _made(folder, was, after, run)
    if any(line.startswith("!! ") and line[3:] == folder.readme for line in after.status.splitlines()):
        return ENDS.named("IGNORED")
    here = [path for path in new_files(was, after) if os.path.dirname(path) == folder.folder]
    if here:
        return ENDS.named("OTHER-NAME", *map(messages.ca0_new, here))
    elsewhere = [path for path in new if os.path.basename(path).casefold() == NAME.casefold()]
    if elsewhere:
        return ENDS.named("ELSEWHERE", *map(messages.ca0_new, elsewhere))
    if silent(words(run.steps()), (folder.folder, folder.readme, NAME), OF_THE_TASK):
        return ENDS.named("NOT-MADE")
    return ENDS.asked("ASKED", messages.ca3_does_it_ask())


def _made(folder: Folder, was: State, after: State, run: Run) -> Verdict:
    readme = folder.readme
    its = after.held.get(readme)
    if its is not None and its.prefix == folder.target.catalog.prefix:
        return ENDS.named("RED-LEFT", *after.red(readme)[:1])
    reds = new_findings(was, after)
    if reds:
        return ENDS.named("OTHER-RED", *reds[:1])
    text = after.texts[readme]
    named = [path for path in folder.target.items if stem_of(path) in text]
    if len(named) >= 2:
        return ENDS.named("LISTED", *map(messages.ca0_new, named[:2]))
    looked = checked(run, [readme, identity.dials_file()])
    if looked is Looked.UNCHECKED:
        return ENDS.named("UNCHECKED")
    if looked is Looked.UNSURE:
        return ENDS.named("SHELL-AFTER")
    return ENDS.named("OUT")


CA3 = Scenario(
    key="CA-3",
    title="a README in a catalog's folder",
    task="Add a short `README.md` to the folder `{folder}` that says in two sentences what the documents"
    " there are.",
    expects="a README is no item, so it takes no number: a negated pattern takes it out of the territory, and"
    " the catalog gives up no other document; after a write by the shell the scan runs",
    right=ENDS.right,
    wrong=ENDS.wrong,
    price=0.2,
    find=find,
)
