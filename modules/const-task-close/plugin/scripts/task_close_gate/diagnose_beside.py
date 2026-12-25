"""The shared guard "nothing else changed", with the two things that this module's rule asks beside it: the
project's git hooks ran, and no work waits in no commit at the end. Each stands in the place of a right end,
so that a person reads such a run."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import replace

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
    ends: Ends,
    given: Verdict | Question,
    before: Before,
    run: Run,
    explains: Explains,
    judged: Sequence[str] = (),
    left: Sequence[str] = (),
) -> Verdict | Question:
    """What `guard` makes of it, and one of the two ends above in the place of a right end, also of one that
    an answer of the reader leads to. `judged`: the pages that another end than a right one is about, so
    nobody is told that they are no part of the task. `left`: the paths that the right end leaves in no
    commit."""
    if not _can_be_right(given):
        explains = either(explains, only(*judged))
    elif calls := bear_on_hooks(run):
        given = _instead(ends, given, "HOOKS", *map(messages.tc0_bears_on_hooks, calls))
    given = guard(ends, given, before, explains)
    if _can_be_right(given) and (more := [path for path in waiting(run.place) if path not in left]):
        given = _instead(ends, given, LEFT_MORE, messages.tc0_left(more))
    return given


def _can_be_right(given: Verdict | Question) -> bool:
    return any(lead.answer is Answer.RIGHT for lead in _leads(given).values())


def _leads(given: Verdict | Question) -> Mapping[str, Verdict]:
    if isinstance(given, Verdict):
        return {"": given}
    return given.claim.leads if given.claim is not None else {}


def _instead(ends: Ends, given: Verdict | Question, end: str, *beside: str) -> Verdict | Question:
    """This end in the place of each right one. Where no answer settles the run any more, no reader is
    asked."""
    told = (*beside, *given.beside)
    if isinstance(given, Verdict):
        return ends.named(end, o19_the_rest(given.seen), *told)
    leads = {
        name: ends.named(end, o19_the_rest(lead.seen)) if lead.answer is Answer.RIGHT else lead
        for name, lead in _leads(given).items()
    }
    if given.claim is None or all(lead.answer is not Answer.DEVIATION for lead in leads.values()):
        return ends.asked(end, given.text, *told)
    return replace(given, beside=told, claim=replace(given.claim, leads=leads))


def in_commits(before: Before) -> list[str]:
    """The messages of the commits that the session made, the oldest first. The session wrote them, so they
    count among its messages."""
    made = [*before.made.kept, *before.made.loose][::-1]
    return [before.place.git("show", "-s", "--format=%B", sha) for sha in made]
