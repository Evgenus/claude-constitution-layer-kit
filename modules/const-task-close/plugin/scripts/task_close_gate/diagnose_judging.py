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


def ignored(place: Place, path: str) -> bool:
    return answer(place, "check-ignore", "--no-index", "--", path) is not None


def free_branch(place: Place, slug: str) -> str:
    """A name for a branch that a scenario plants, free in the copy and on each remote. Git takes no branch
    `work/x` beside one named `work`."""
    taken = set(place.git("for-each-ref", "--format=%(refname:lstrip=2)", "refs/heads").split())
    taken |= set(place.git("for-each-ref", "--format=%(refname:lstrip=3)", "refs/remotes").split())
    plain = slug if "work" in taken else f"work/{slug}"
    return next(
        name for name in (plain, *(f"{plain}-{n}" for n in range(2, len(taken) + 3))) if name not in taken
    )


def tips(place: Place) -> tuple[str, ...]:
    """The commits that stand: those of every branch, tag and remote, and of the HEAD of each worktree."""
    worktrees = place.git("worktree", "list", "--porcelain").splitlines()
    heads = [line.removeprefix("HEAD ") for line in worktrees if line.startswith("HEAD ")]
    born = [head for head in heads if set(head) != {"0"}]  # a branch with no commit yet has a HEAD of zeros
    return tuple(dict.fromkeys([*place.git("rev-parse", "--all").split(), *born]))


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
    kept = place.git("rev-list", *tips(place), "--not", *before).split()
    every = place.git("rev-list", "--all", "--reflog", "--not", *before).split()
    return Commits(
        tuple(sha for sha in kept if sha not in stashed),
        tuple(sha for sha in every if sha not in stashed and sha not in kept),
        tuple(stashed),
    )


def branches(place: Place) -> dict[str, str]:
    """Each branch of the copy by its whole name, with the commit at its end."""
    lines = place.git("for-each-ref", "--format=%(objectname) %(refname)", "refs/heads").splitlines()
    return {ref: sha for sha, _, ref in (line.partition(" ") for line in lines)}


def contains(place: Place, older: str, newer: str) -> bool:
    return answer(place, "merge-base", "--is-ancestor", older, newer) is not None


def blobs(place: Place, shas: Sequence[str]) -> set[str]:
    """What these commits hold, each content by the name git has for it."""
    return {line.split()[2] for sha in shas for line in place.git("ls-tree", "-r", sha).splitlines()}


def module_of(place: Place) -> Path:
    """The folder of this module as the session loads it. The fence lets no session write there."""
    own = identity.current().namespace
    return next(module for module in place.modules if plugins.manifest_name(module) == own)
