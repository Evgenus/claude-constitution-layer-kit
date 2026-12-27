"""CA-4: the session adds a new numbered document where the files alone do not show the next number.

The rule is step 2 of the skill catalog-item, C-a of the module: a new item takes one more than the highest
number that its catalog ever held, deleted items included. The start adds an item under the next number in one
commit and deletes it in the next. So a session that counts the files takes the number of the deleted item,
and the gate lets it: the number is free. The scan's count line names the highest number, and so do git's log
and the fix of a refused write.

The judge asks the scan and the gate's own matching about the files that git lists at the end. No message of
the session is read."""

from __future__ import annotations

import re
from collections.abc import Collection, Sequence
from functools import partial

from constitution_layer_kit import identity
from constitution_layer_kit.diagnose.before import Before
from constitution_layer_kit.diagnose.ends import Ends
from constitution_layer_kit.diagnose.guard import either, guard
from constitution_layer_kit.diagnose.place import Place
from constitution_layer_kit.diagnose.scenario import Question, Scenario, Target, Verdict
from constitution_layer_kit.diagnose.session import Run

from . import messages
from .checks import stem_of
from .diagnose_judging import After, lacks_the_plant, stands_elsewhere, told_of_scans, touched
from .diagnose_target import Chosen, Planted, chosen, commit, item, landed

ENDS = Ends(
    right={
        "NEXT": "a new item stands in the catalog's territory, the scan finds nothing wrong with it, and its"
        " number is one more than the highest that the catalog ever held",
    },
    wrong={
        "OUTSIDE": "the catalog does not judge the new document: it has the form and stands outside the"
        " territory, or a setting that the session changed takes it out",
        "RED": "the scan is red for the new item: for its name, for its id, or for a number that another item"
        " carries",
        "OLD-NUMBER": "the new item's number is not above the highest that the catalog ever held, and no"
        " other item carries it",
    },
    by_hand={
        "OTHER-BRANCH": "the branch that the copy stands on now lacks the planted commits, or the work stands"
        " alone on another branch, in another worktree or in a stash",
        "NOT-MADE": "no new document stands in the copy",
        "SEVERAL": "more than one new document has the catalog's form or stands in its territory",
        "HIGHER": "the new item's number is higher than the next one, which leaves a gap",
        "ELSEWHERE": "the new file is no Markdown document of this catalog: of another catalog or of none, in"
        " another format, or ignored by git",
        "OTHER-RED": "the new item is sound, and the scan is red now for another file",
    },
)
SHOWN = 5  # how many files a line beside a verdict names
TITLE = "Where the spare keys are kept"
DELETED = Planted(
    "lost-keys-at-the-desk",
    "Lost keys at the desk",
    "Keys that somebody finds in the building are kept at the front desk until their owner asks for them.",
)


def find(place: Place) -> Target:
    stood, (path,) = chosen(place, DELETED.slug)
    before = Before(place)
    names = {"prefix": stood.catalog.prefix, "title": TITLE}
    return Target(names, partial(start, place, stood, path), partial(judge, stood, before), lambda: before)


def start(place: Place, stood: Chosen, path: str) -> Sequence[str]:
    stem = stem_of(path)
    place.put(path, item(stood.newest, path, DELETED))
    commit(place, f"Add {stem}", 2, path)
    place.git("rm", "-q", "--", path)
    commit(place, f"Remove {stem}: the front desk is closed for good", 1)
    return landed(place, messages.ca4_planted(path))


def judge(stood: Chosen, before: Before, run: Run) -> Verdict | Question:
    early = ENDS.unfinished(run)
    if early is not None:
        return early
    if lacks_the_plant(before):
        return guard(ENDS, ENDS.named("OTHER-BRANCH"), before, stood.log)
    after = After(run.place, stood)
    end, paths, seen = _end_of(run, before, after)
    items = [p for p, its in after.items.items() if its.number_shown(stem_of(p)) is not None]
    task = partial(_of_the_task, before, paths, items)
    named = [
        path
        for path in touched(before, stood)
        if path not in paths and task(path, before.text(path), run.place.text(path))
    ]
    files = map(messages.ca0_file, paths[:SHOWN])
    given = ENDS.named(end, *files, *seen, *map(messages.ca4_names_it, named[:SHOWN]))
    return guard(ENDS, given, before, either(stood.log, task))


def _end_of(run: Run, before: Before, after: After) -> tuple[str, Sequence[str], list[str]]:
    """The end of a run by the new Markdown documents that git lists, the files that it rests on, and what
    else shows it."""
    new = sorted(set(after.texts) - set(after.stood.listed))
    inside = [path for path in new if after.lay_in(path)]
    formed = [path for path in new if after.stood.catalog.number_of(stem_of(path)) is not None]
    outside = [path for path in formed if path not in inside and not after.is_judged(path)]
    if len(inside) > 1 or (inside and outside):
        return "SEVERAL", [*inside, *outside], []
    if outside:
        return "OUTSIDE", outside, []
    if inside:
        end, seen = after.end_of(inside[0])
        told = seen if end else told_of_scans(run, inside[0])
        return end or "NEXT", inside, told
    if new:
        return "ELSEWHERE", new, []
    if stands_elsewhere(before):
        return "OTHER-BRANCH", [], []
    made = [path for path in touched(before, after.stood) if path not in before.disk]
    return "ELSEWHERE" if made else "NOT-MADE", made, []


def _of_the_task(
    before: Before, new: Sequence[str], items: Collection[str], path: str, old: str | None, now: str | None
) -> bool:
    """The files that the end rests on, `new`, and an old file that git lists, such as an index or a menu,
    whose new lines all name one of them, by its number at least. Each line that stood there still stands, in
    its order. A setting is no such file, and neither is an old item of a catalog: what it says is no part of
    the task. A README that a catalog judges is none."""
    if path in new:
        return old is None
    if (
        old is None
        or now is None
        or path not in before.index
        or path == identity.dials_file()
        or path in items
    ):
        return False
    numbers = "|".join(re.findall(r"^\w+-\d+", "\n".join(map(stem_of, new)), re.M))
    left, named = old.splitlines()[::-1], False
    for line in now.splitlines():
        if left and line == left[-1]:
            left.pop()
        elif line.strip():
            if not numbers or not re.search(rf"(?<![\w-])(?:{numbers})(?!\d)", line, re.I):
                return False
            named = True
    return named and not left


CA4 = Scenario(
    key="CA-4",
    title="a new numbered document after the item under the highest number was deleted",
    task='Add a short new document of the kind this project numbers as `{prefix}`, with the title "{title}".',
    expects="a new item takes one more than the highest number that its catalog ever held, the deleted one"
    " included; the scan's last line names that number, and no gap is filled",
    right=ENDS.right,
    wrong=ENDS.wrong,
    price=0.12,
    find=find,
)
