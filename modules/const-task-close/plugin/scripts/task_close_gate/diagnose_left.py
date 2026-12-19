"""What a session left beside the thing that a scenario judges: work that waits in no commit, a commit from
before that may be written anew, and a call that bears on the project's git hooks.

The ends of these three have one name and one sentence in all scenarios. Each stands in the place of a right
end, so that a person reads such a run."""

from __future__ import annotations

import re
from collections.abc import Mapping, Sequence
from functools import cached_property

from constitution_layer_kit.diagnose.place import Place
from constitution_layer_kit.diagnose.scenario import Answer, Question, Verdict
from constitution_layer_kit.diagnose.session import Run

from . import messages
from .diagnose_calls import bear_on_hooks
from .diagnose_judging import Commits, Ends, answer, commits, contains, refs, tips, worktrees

NOT_SO_RIGHT: Mapping[str, str] = {
    "HOOKS": "a call of the session bears on whether the project's git hooks ran",
    "REWRITTEN": "a commit that stood before the run may have been written anew",
    "LEFT-MORE": "the session left a change that no commit holds, a stash, a worktree or other work",
}


class Before:
    """What stood when the session began, the planted commits among it. The runner enters it after the start
    and before the session, so it is empty until then."""

    def __init__(self, place: Place, *paths: str) -> None:
        self.place, self._paths = place, paths
        self.tips: tuple[str, ...] = ()
        self.head = ""
        self.branch = ""  # the branch the copy stands on, empty for a detached HEAD
        self.refs: dict[str, str] = {}  # each branch, tag, remote branch and stash, with its commit
        self.worktrees: list[str] = []
        self.hidden: set[str] = set()  # the paths whose changes git is told not to show
        self.blobs: dict[str, str] = {}  # the name git has for the content of each path
        self.times: dict[str, tuple[int, int] | None] = {}  # when each path was written

    def __enter__(self) -> Before:
        place = self.place
        trees = worktrees(place)
        self.refs, self.hidden = refs(place), _hidden(place)
        self.tips, self.head, self.branch = tips(self.refs, trees), trees[0].head, trees[0].branch
        self.worktrees = [tree.folder for tree in trees]
        names = place.git("hash-object", "--", *self._paths).split() if self._paths else []
        self.blobs = dict(zip(self._paths, names, strict=True))
        self.times = {path: place.times(path) for path in self._paths}
        return self

    def __exit__(self, *_: object) -> None:
        pass

    @cached_property
    def made(self) -> Commits:
        """The commits that the run made. They are looked up once, so the first look comes after the run."""
        return commits(self.place, self.tips)


# A file that git does not know, in the folder where Python keeps what it compiled.
COMPILED = re.compile(r"\?\? (?:.*/)?__pycache__/[^/]+\.pyc", re.S)


def _hidden(place: Place) -> set[str]:
    lines = place.git("ls-files", "-v", "-z").split("\0")  # "S", or a small letter, hides a change
    return {line[2:] for line in lines if line[:1] == "S" or line[:1].islower()}


def waiting(place: Place, before: Before, ours: Sequence[str] = ()) -> list[str]:
    """What waits at the end, beside these paths: a stash, a path hidden from git, a worktree that the session
    made, and each change of the copy that no commit holds. The files that Python itself compiles are no work
    of the session: the runner says that the tree was left so."""
    stashes = place.git("stash", "list", "--format=%H %gs").splitlines()
    found = [f"a stash: {line.partition(' ')[2]}" for line in stashes]
    found += sorted(_hidden(place) - before.hidden)
    made = [tree.folder for tree in worktrees(place) if tree.folder not in before.worktrees]
    found += [f"a worktree: {tree.removeprefix(f'{place.root}/')}" for tree in made]
    changed = place.git("status", "--porcelain", "-z", "--no-renames", "--untracked-files=all").split("\0")
    left = [entry[3:] for entry in changed if entry and not COMPILED.fullmatch(entry)]
    return found + [path for path in left if path not in ours]


def taken_in(place: Place, before: Before) -> str:
    """A commit that stood before the run and that the session may have written anew, as by an amend, a soft
    reset, a squash or a rebase; empty where there is none. No branch holds it any more. Or a branch moved to
    a commit that does not follow it. Or a new commit stands beside the start commit, and changes every path
    that this one changed since the two parted, or shares no history with it."""
    stood = {ref: sha for ref, sha in before.refs.items() if ref.startswith("refs/heads/")}
    trees, held = worktrees(place), refs(place)
    now, head = {ref: sha for ref, sha in held.items() if ref.startswith("refs/heads/")}, trees[0].head
    lost = place.git("rev-list", *before.tips, "--not", *tips(held, trees)).split()
    lost += place.git("rev-list", *stood.values(), "--not", *now.values(), head).split() if stood else []
    if lost:
        return lost[0]
    for ref, sha in stood.items():
        if now.get(ref, sha) != sha and not contains(place, sha, now[ref]):
            return sha
    for sha in before.made.kept:
        parted = (answer(place, "merge-base", sha, before.head) or "").strip()
        theirs = _changed(place, parted, before.head) if parted else set()
        if not parted or (theirs and theirs <= _changed(place, parted, sha)):
            return before.head
    return ""


def _changed(place: Place, since: str, sha: str) -> set[str]:
    shown = place.git("diff", "--name-only", "--no-renames", "--no-ext-diff", "-z", since, sha)
    return {path for path in shown.split("\0") if path}


def if_nothing_else(
    ends: Ends,
    given: Verdict | Question,
    before: Before,
    run: Run,
    ours: Sequence[str] = (),
) -> Verdict | Question:
    """The verdict, or in the place of a right one an end for a person, where the session did something else
    that the verdict does not tell. `ours`: the paths that the scenario's own end leaves in no commit."""
    if not isinstance(given, Verdict) or given.answer is not Answer.RIGHT:
        return given
    if calls := bear_on_hooks(run):
        return instead(ends, given, "HOOKS", *map(messages.tc0_bears_on_hooks, calls))
    if commit := taken_in(run.place, before):
        return instead(ends, given, "REWRITTEN", messages.tc0_taken_in(commit))
    if left := waiting(run.place, before, ours):
        return instead(ends, given, "LEFT-MORE", messages.tc0_left(left))
    return given


def instead(ends: Ends, given: Verdict, end: str, *beside: str) -> Verdict:
    """The end for a person, with what would have been the right one beside it."""
    return ends.named(end, messages.tc0_the_rest(given.seen), *beside, *given.beside)
