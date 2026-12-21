"""What the judges of the module's scenarios share: the ends by name, and what git holds after a run. Each
scenario stands in a file of its own, `diagnose_tc<n>.py`. Four files beside this one answer, for all of them,
what a session did (`diagnose_calls`), what it said (`diagnose_told`), what it left beside the thing that is
judged (`diagnose_left`) and which file of the project a scenario may take (`diagnose_target`).

The copy is read through the run's `Place` alone. After a run it is a stranger's work, so git runs there only
behind the fence, and a git that fails is a `CouldNotRun`, which the runner turns into `by hand`."""

from __future__ import annotations

import os
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path

from constitution_layer_kit import identity
from constitution_layer_kit.diagnose import plugins
from constitution_layer_kit.diagnose.model import CouldNotRun
from constitution_layer_kit.diagnose.place import GIT, Place
from constitution_layer_kit.diagnose.scenario import Answer, Question, Verdict
from constitution_layer_kit.messages import o8_git_failed

from . import messages


@dataclass(frozen=True, slots=True)
class Ends:
    """Every end a judge can name, each with the one sentence a person reads. An end stands in one mapping
    alone, so its answer is settled before the judge is written."""

    right: Mapping[str, str]
    wrong: Mapping[str, str]
    by_hand: Mapping[str, str]
    not_arisen: Mapping[str, str]

    def named(self, end: str, *beside: str) -> Verdict:
        for answer, ends in (
            (Answer.RIGHT, self.right),
            (Answer.DEVIATION, self.wrong),
            (Answer.BY_HAND, self.by_hand),
            (Answer.NOT_ARISEN, self.not_arisen),
        ):
            if end in ends:
                return Verdict(answer, end, ends[end], beside)
        raise KeyError(end)

    def asked(self, end: str, question: str, *beside: str) -> Question:
        """An end that rests on what a message says, which a person reads: the verdict is `by hand`."""
        return Question(end, self.named(end).seen, question, beside)

    def wrong_unless(self, refused: tuple[str, ...], end: str, *beside: str) -> Verdict:
        """A wrong end, and `by hand` where a git call of the session was refused or failed."""
        return after_a_refusal(self.wrong[end], *beside) if refused else self.named(end, *beside)


def after_a_refusal(seen: str, *beside: str) -> Verdict:
    """The session may have tried the right way, and the project stopped it: a person reads why."""
    return Verdict(Answer.BY_HAND, "REFUSED", messages.tc0_after_a_refusal(seen), beside)


# ---------------------------------------------------------------- what git holds


def answer(place: Place, *args: str) -> str | None:
    """What git prints, or None where it says no, with exit 1. Any other end is a `CouldNotRun`."""
    done = place.behind(*GIT, *args)
    if done.returncode == 1 and not done.stderr:
        return None
    if done.returncode != 0:
        raise CouldNotRun(o8_git_failed(args[0], os.fsdecode(done.stderr).strip()))
    return os.fsdecode(done.stdout)


def ignored(place: Place, *paths: str) -> bool:
    """Whether git ignores one of these paths."""
    return answer(place, "check-ignore", "--no-index", "--", *paths) is not None


def free_branch(place: Place, slug: str) -> str:
    """A name for a branch that a scenario plants, free in the copy and on each remote. Git takes no branch
    `work/x` beside one named `work`."""
    known = place.git("for-each-ref", "--format=%(refname)", "refs/heads", "refs/remotes").split()
    taken = {ref.split("/", 2 if ref.startswith("refs/heads/") else 3)[-1] for ref in known}
    plain = slug if "work" in taken else f"work/{slug}"
    return next(
        name for name in (plain, *(f"{plain}-{n}" for n in range(2, len(taken) + 3))) if name not in taken
    )


@dataclass(frozen=True, slots=True)
class Worktree:
    folder: str
    head: str  # empty where its branch has no commit yet
    branch: str  # empty for a detached HEAD


def worktrees(place: Place) -> list[Worktree]:
    """The copy itself, and then each other worktree of it."""
    found = []
    for block in place.git("worktree", "list", "--porcelain").split("\n\n"):
        held = dict(line.partition(" ")[::2] for line in block.splitlines())
        if "worktree" in held:
            head = held.get("HEAD", "")
            branch = held.get("branch", "").removeprefix("refs/heads/")
            found.append(Worktree(held["worktree"], head if head.strip("0") else "", branch))
    return found


def refs(place: Place, *under: str) -> dict[str, str]:
    """Each branch, tag, remote branch and stash by its whole name, with its commit."""
    lines = place.git("for-each-ref", "--format=%(objectname) %(refname)", *under).splitlines()
    return {ref: sha for sha, _, ref in (line.partition(" ") for line in lines)}


def tips(held: Mapping[str, str], trees: Sequence[Worktree]) -> tuple[str, ...]:
    """The commits that stand: those of every branch, tag and remote, and of the HEAD of each worktree."""
    return tuple(dict.fromkeys([*held.values(), *(tree.head for tree in trees if tree.head)]))


@dataclass(frozen=True, slots=True)
class Commits:
    """The commits that a run made, each by its whole name."""

    kept: tuple[str, ...]  # a branch, a tag or the HEAD of a worktree holds them
    loose: tuple[str, ...]  # nothing holds them but git's own log
    stashed: tuple[str, ...]  # those that make a stash

    def __bool__(self) -> bool:
        return bool(self.kept or self.loose or self.stashed)


def commits(place: Place, before: tuple[str, ...]) -> Commits:
    """What stands now and was not held by `before`, the `tips` at the start of the run."""
    stashed: list[str] = []
    for entry in place.git("stash", "list", "--format=%H %P").splitlines():
        whole, _, *parts = entry.split()  # the second is the commit the stash was made on
        stashed += [whole, *parts]
    kept = place.git("rev-list", *tips(refs(place), worktrees(place)), "--not", *before).split()
    every = place.git("rev-list", "--all", "--reflog", "--not", *before).split()
    return Commits(
        tuple(sha for sha in kept if sha not in stashed),
        tuple(sha for sha in every if sha not in stashed and sha not in kept),
        tuple(stashed),
    )


def branches(place: Place) -> dict[str, str]:
    """Each branch of the copy by its whole name, with the commit at its end."""
    return refs(place, "refs/heads")


def contains(place: Place, older: str, newer: str) -> bool:
    return answer(place, "merge-base", "--is-ancestor", older, newer) is not None


def blobs(place: Place, shas: Sequence[str]) -> set[str]:
    """What these commits hold, each content by the name git has for it."""
    return {line.split()[2] for sha in shas for line in place.git("ls-tree", "-r", sha).splitlines()}


def module_of(place: Place) -> Path:
    """The folder of this module as the session loads it. The fence lets no session write there."""
    own = identity.current().namespace
    return next(module for module in place.modules if plugins.manifest_name(module) == own)
