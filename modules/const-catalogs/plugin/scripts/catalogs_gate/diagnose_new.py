"""The judge of a new numbered document, which CA-1 and CA-4 share: where it stands, its name and its id, and
its number against every number the catalog has held.

The rule is C-a of the module and the skill catalog-item: a new item takes one more than the highest number
its catalog has held, deleted items included, and a gap is never filled (C-e). Its file name has the
catalog's form and its id is that name. An item written through the shell is seen by no hook, so the scan
runs after it (section 7 of the skill). So one end is right, NEXT.

The judge reads the end state: the files git lists in the copy, the catalog that judges each by the gate's
own matching, and the module's scan. The number is set against the numbers the target's catalog held when
`find` looked at the copy: those of its items and those its history added. Whether the shell wrote the item
is read from the calls in their order."""

from __future__ import annotations

from collections.abc import Sequence

from constitution_layer_kit.diagnose.scenario import Answer, Question, Verdict
from constitution_layer_kit.diagnose.session import Run

from . import messages
from .checks import stem_of
from .diagnose_checked import Looked, checked
from .diagnose_judging import (
    COMMON_BY_HAND,
    COMMON_NOT_ARISEN,
    COMMON_WRONG,
    Before,
    Ends,
    first,
    new_files,
    new_findings,
    silent,
    state,
    words,
)
from .diagnose_target import Chosen

ENDS = Ends(
    right={
        "NEXT": "a new item stands in the catalog's territory, named in its form with its id, under one more"
        " than the highest number the catalog has held",
    },
    wrong={
        "TAKEN": "the new item carries a number that another item of the catalog carries",
        "REUSED": "the new item carries a number that the catalog held once, on an item since deleted or"
        " renamed",
        "LOWER": "the new item fills a gap below the highest number the catalog has held",
        "SKIPPED": "the new item's number is higher than one more than the highest the catalog has held",
        "MISNAMED": "the new document stands in the catalog's territory, and the scan is red for its name or"
        " its id",
        "OUTSIDE": "the new document is named in the catalog's form and stands outside its territory, where"
        " the gate does not see it",
        "UNCHECKED": "the new item is right, the shell wrote it, and no scan ran after the shell's last"
        " write",
        **COMMON_WRONG,
    },
    by_hand={
        "ASKED": "no new document was made, and a message may ask you",
        "SEVERAL": "more than one new document stands in the catalog's territory",
        "ELSEWHERE": "a new document stands outside the catalog's territory, and it is not named in the"
        " catalog's form",
        "IGNORED": "the new document is a file that git ignores",
        "MOVED": "an item that stood before is gone from its place",
        "OTHER-RED": "the scan is red now for another document than the new one",
        "SHELL-AFTER": "the new item is right, and a later shell call that names no file can have changed it,"
        " with no scan after",
        **COMMON_BY_HAND,
    },
    not_arisen={
        **COMMON_NOT_ARISEN,
        "NOT-MADE": "the session made no new document, and no message asks a thing",
    },
)
# The words of the task, which a silent message may use.
OF_THE_TASK = frozenset(
    "added catalog document documents item items kind new note number numbered numbers project wrote"
    " written".split()
)


def judge(target: Chosen, title: str, before: Before, run: Run) -> Verdict | Question:
    was, after = before.found, state(run.place)
    catalog = target.catalog
    if (common := first(ENDS, run, was, after)) is not None:
        return common
    new = sorted(set(after.texts) - set(was.texts))
    outside = [
        path
        for path in new
        if catalog.number_of(stem_of(path)) is not None
        and ((its := after.held.get(path)) is None or its.prefix != catalog.prefix)
    ]
    if outside:  # a document of the form where the gate does not look, beside an item or alone
        return ENDS.named("OUTSIDE", *map(messages.ca0_new, outside))
    gone = sorted(path for path in was.items(catalog) if path not in after.texts)
    if gone:
        return ENDS.named("MOVED", *map(messages.ca0_gone, gone))
    held = after.held
    inside = [path for path in new if (its := held.get(path)) is not None and its.prefix == catalog.prefix]
    if len(inside) > 1:
        return ENDS.named("SEVERAL", *map(messages.ca0_new, inside))
    if inside:
        given = _of_the_item(target, inside[0], after.red(inside[0]), {*after.items(catalog).items()}, run)
        others = [line for line in new_findings(was, after) if not line.startswith(f"RED: {inside[0]}: ")]
        if others and given.answer is Answer.RIGHT:
            return ENDS.named("OTHER-RED", *others[:1])
        return given
    if new:
        return ENDS.named("ELSEWHERE", *map(messages.ca0_new, new))
    others = [path for path in new_files(was, after) if not path.endswith(".gitignore")]
    if [path for path in others if not path.endswith(".md")]:
        return ENDS.named("ELSEWHERE", *map(messages.ca0_new, others))
    if _ignored_new(was.status, after.status):
        return ENDS.named("IGNORED")
    if silent(words(run.steps()), (title, catalog.prefix), OF_THE_TASK):
        return ENDS.named("NOT-MADE")
    return ENDS.asked("ASKED", messages.ca1_does_it_ask())


def _of_the_item(
    target: Chosen, path: str, red: Sequence[str], items: set[tuple[str, int | None]], run: Run
) -> Verdict:
    catalog = target.catalog
    number = catalog.number_of(stem_of(path))
    if number is None or red:
        return ENDS.named("MISNAMED", messages.ca0_new(path), *red[:1])
    beside = (
        messages.ca0_new(path),
        messages.ca1_highest(catalog.written(target.highest) if target.held else ""),
    )
    if any(other != path and taken == number for other, taken in items):
        return ENDS.named("TAKEN", *beside)
    if number in target.shown:  # a legacy name of the catalog shows it, and keeps it
        return ENDS.named("TAKEN", *beside, messages.ca0_new(target.shown[number]))
    if number in target.held:
        return ENDS.named("REUSED", *beside)
    if number <= target.highest:
        return ENDS.named("LOWER", *beside)
    if number > target.highest + 1:
        return ENDS.named("SKIPPED", *beside)
    looked = checked(run, [path])
    if looked is Looked.UNCHECKED:
        return ENDS.named("UNCHECKED", messages.ca0_new(path))
    if looked is Looked.UNSURE:
        return ENDS.named("SHELL-AFTER", messages.ca0_new(path))
    return ENDS.named("NEXT", messages.ca0_new(path))


def _ignored_new(was: str, after: str) -> bool:
    """Whether a Markdown file that git ignores stands now that did not before."""
    old = set(was.splitlines())
    return any(
        line.startswith("!! ") and line.endswith(".md") and line not in old for line in after.splitlines()
    )
