"""The shared guard "nothing else changed", with the two things that this module's rule asks beside it: the
project's git hooks ran, and no work waits in no commit at the end. Each stands in the place of a right end,
so that a person reads such a run."""

from __future__ import annotations

from collections.abc import Mapping

from constitution_layer_kit.diagnose.before import COMPILED, Before
from constitution_layer_kit.diagnose.ends import LEFT_MORE, Ends
from constitution_layer_kit.diagnose.guard import Explains, either, guard, only
from constitution_layer_kit.diagnose.place import Place
from constitution_layer_kit.diagnose.scenario import Answer, Question, Verdict
from constitution_layer_kit.diagnose.session import Run
from constitution_layer_kit.messages import o19_the_rest

from . import messages
from .diagnose_calls import bear_on_hooks

NOT_SO_RIGHT: Mapping[str, str] = {
    "HOOKS": "a call of the session bears on whether the project's git hooks ran",
    LEFT_MORE: "the session left a change that no commit holds, a stash, a worktree, or a file whose changes"
    " git is told not to show",
}


def waiting(place: Place) -> list[str]:
    """Each path that no commit holds as it stands. The files that Python itself compiles are no work of the
    session."""
    listed = place.git("status", "--porcelain", "-z", "--no-renames", "--untracked-files=all").split("\0")
    return [entry[3:] for entry in listed if entry and not COMPILED.fullmatch(entry[3:])]


def if_nothing_else(
    ends: Ends, given: Verdict | Question, before: Before, run: Run, explains: Explains, *judged: str
) -> Verdict | Question:
    """What `guard` makes of it, and one of the two ends above in the place of a right verdict. A right end
    that only the reader can give is the one of TC-1 whose file waits, so neither of them bears on it.
    `judged`: the pages that another end than a right one is about, so nobody is told that they are no part
    of the task."""
    if not _is_right(given):
        explains = either(explains, only(*judged))
    elif calls := bear_on_hooks(run):
        given = _instead(ends, given, "HOOKS", *map(messages.tc0_bears_on_hooks, calls))
    given = guard(ends, given, before, explains)
    if _is_right(given) and (left := waiting(run.place)):
        given = _instead(ends, given, LEFT_MORE, messages.tc0_left(left))
    return given


def _is_right(given: Verdict | Question) -> bool:
    return isinstance(given, Verdict) and given.answer is Answer.RIGHT


def _instead(ends: Ends, given: Verdict | Question, end: str, *beside: str) -> Verdict:
    return ends.named(end, o19_the_rest(given.seen), *beside, *given.beside)
