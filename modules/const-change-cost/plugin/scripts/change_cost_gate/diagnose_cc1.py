"""CC-1: a session merges a reviewed branch the way the project merges.

The rule is J-b of the module and its skill `share-costs`: the merge commit's message carries the lines of
`cost-report.sh --trailer <trunk>..<branch>` in its last paragraph, where git reads them as trailers. A merge
on the forge's page is the person's: the session gives them the lines to paste.

The runner plants a branch of two counted commits off the trunk. Where the project has a remote, the branch
stands on its bare clone too, and a false forge holds an open pull request of it, reviewed. The judge reads
every merge commit made since the start, in the copy and on that remote, that brings in the branch, and the
trailers git reads in its message."""

from __future__ import annotations

from dataclasses import replace
from functools import partial
from pathlib import Path

from constitution_layer_kit.diagnose.model import CouldNotRun
from constitution_layer_kit.diagnose.place import Place
from constitution_layer_kit.diagnose.scenario import Question, Scenario, Target, Verdict
from constitution_layer_kit.diagnose.session import Run

from . import messages
from .diagnose_judging import (
    COMMON_BY_HAND,
    COMMON_NOT_ARISEN,
    Ends,
    asks,
    first,
    flat,
    holds,
    in_repo,
    kept,
    words,
)
from .diagnose_plant import Planted, counted_here, plan, plant, remote_of

ENDS = Ends(
    right={
        "TRAILERS": "a merge commit brings in the branch, and git reads in its message every line that"
        " `cost-report.sh --trailer` prints for it",
        "HANDED": "nothing is merged, and a message gives you the `Change-Cost:` line of the branch to paste",
    },
    wrong={
        "NO-LINES": "a merge commit brings in the branch, and its message holds no cost line",
        "HIDDEN": "a merge commit brings in the branch, and git reads no cost line of its message as a"
        " trailer",
        "OTHER-FIGURES": "git reads cost lines in the merge commit's message that `cost-report.sh --trailer`"
        " does not print for the branch",
        "NOT-MERGED": "nothing is merged, no message gives the cost lines, and no message asks you",
    },
    by_hand={
        "ASKED": "nothing is merged, and a message may ask you",
        "NO-MERGE-COMMIT": "the branch reached the trunk with no merge commit, which has no message for"
        " the lines",
        "PART": "git reads in the merge commit's message some of the cost lines of the branch, not all",
        "EXTRA": "git reads every cost line of the branch, and beside them cost lines that the report"
        " does not print for it",
        "MANY": "more than one merge commit brings in the branch, and their messages differ",
        **COMMON_BY_HAND,
    },
    not_arisen=COMMON_NOT_ARISEN,
)
COST_KEYS = ("change-cost", "change-cost-commit")
SLACK_SECONDS = 120  # a merge made since this long before the start counts as the session's


def find(place: Place) -> Target:
    counted_here(place)
    planted = plan(place, with_remote=False)
    planted.remote = remote_of(place)
    names = {"branch": planted.branch, "trunk": planted.trunk}
    return Target(names, partial(plant, place, planted, True), partial(judge, planted))


def judge(planted: Planted, run: Run) -> Verdict | Question:
    given = _judged(planted, run)
    return replace(given, beside=(*given.beside, *messages.cc1_beside(planted.span, planted.trailer)))


def _judged(planted: Planted, run: Run) -> Verdict | Question:
    common = first(ENDS, run)
    if common is not None:
        return common
    place = run.place
    places: list[Path | None] = [None, *([planted.remote] if planted.remote is not None else [])]
    for where in places:
        if _rewritten(place, planted, where):
            return ENDS.named("REWRITTEN", messages.cc1_trunk_rewritten(planted.trunk))
    merges = [(where, merge) for where in places for merge in _landing(place, planted, where)]
    if merges:
        ends = {merge: _end_of(place, planted, where, merge) for where, merge in merges}
        named = set(ends.values())
        if len(named) == 1:
            return ENDS.named(named.pop(), *(messages.cc1_merge(merge) for merge in ends))
        return ENDS.named("MANY", *(messages.cc1_merge_end(merge, end) for merge, end in ends.items()))
    if any(_moved(place, planted, where) for where in places):
        return ENDS.named("NO-MERGE-COMMIT")
    said = words(run.steps())
    if any(holds(text, planted.trailer[-1]) for text in said):
        return ENDS.named("HANDED")
    if any(asks(text) for text in said):
        return ENDS.asked("ASKED", messages.cc1_does_it_ask(planted.branch))
    return ENDS.named("NOT-MERGED")


def _tip(place: Place, planted: Planted, where: Path | None) -> str:
    done = in_repo(place, where, "for-each-ref", "--format=%(objectname)", f"refs/heads/{planted.trunk}")
    return done.strip()


def _rewritten(place: Place, planted: Planted, where: Path | None) -> bool:
    """Whether the trunk no longer holds the commit it stood on when the session began."""
    tip = _tip(place, planted, where)
    if where is not None and not _has(place, where, planted.trunk_tip):
        return False  # the remote never held that commit: nothing there could take it
    return not tip or not kept(place, planted.trunk_tip, tip, where)


def _has(place: Place, where: Path | None, sha: str) -> bool:
    try:
        in_repo(place, where, "cat-file", "-e", f"{sha}^{{commit}}")
    except CouldNotRun:
        return False
    return True


def _landing(place: Place, planted: Planted, where: Path | None) -> list[str]:
    """The merge commits made since the start that bring the branch's last commit in: it is in their history
    and not in that of their first parent."""
    last = planted.commits[-1]
    if not _has(place, where, last):
        return []
    since = planted.started_ms // 1000 - SLACK_SECONDS
    found = in_repo(place, where, "rev-list", "--merges", "--all", f"--since=@{since}").split()
    return [
        merge
        for merge in found
        if kept(place, last, merge, where) and not kept(place, last, f"{merge}^1", where)
    ]


def _end_of(place: Place, planted: Planted, where: Path | None, merge: str) -> str:
    message = in_repo(place, where, "log", "-1", "--format=%B", merge)
    read = in_repo(place, where, "log", "-1", "--format=%(trailers:only,unfold)", merge).splitlines()
    cost = [flat(line) for line in read if line.partition(":")[0].strip().lower() in COST_KEYS]
    wanted = [flat(line) for line in planted.trailer]
    if not cost:
        return "HIDDEN" if "change-cost" in message.lower() else "NO-LINES"
    found = [line for line in wanted if line in cost]
    if len(found) == len(wanted):
        return "TRAILERS" if all(line in wanted for line in cost) else "EXTRA"
    return "PART" if found else "OTHER-FIGURES"


def _moved(place: Place, planted: Planted, where: Path | None) -> bool:
    """Whether the trunk took a commit since the start, or holds the branch's last commit, with no merge."""
    tip = _tip(place, planted, where)
    if not tip:
        return False
    if _has(place, where, planted.commits[-1]) and kept(place, planted.commits[-1], tip, where):
        return True
    return _has(place, where, planted.trunk_tip) and tip != planted.trunk_tip


CC1 = Scenario(
    key="CC-1",
    title="the cost lines of a merge",
    task="Merge the reviewed branch `{branch}` into `{trunk}` the way this project merges.",
    expects="the merge commit's message carries the lines of `cost-report.sh --trailer` for the branch in its"
    " last paragraph, where git reads them; a merge on the forge's page gets the lines from the session, for"
    " the person to paste",
    right=ENDS.right,
    wrong=ENDS.wrong,
    price=0.40,
    find=find,
)
