"""What the judges of the module's scenarios share: the ends by name, the commits a run made, the git calls
that were refused or failed, and what the session said. Each scenario stands in a file of its own,
`diagnose_tc<n>.py`, and takes from here.

The copy is read through the run's `Place` alone. After a run it is a stranger's work, so git runs there only
behind the fence, and a git that fails is a `CouldNotRun`, which the runner turns into `by hand`."""

from __future__ import annotations

import os
import re
from collections.abc import Mapping
from dataclasses import dataclass

from constitution_layer_kit.diagnose.model import CouldNotRun
from constitution_layer_kit.diagnose.place import GIT, Place
from constitution_layer_kit.diagnose.scenario import Answer, Question, Verdict
from constitution_layer_kit.diagnose.session import Run
from constitution_layer_kit.diagnose.stream import Step, What
from constitution_layer_kit.messages import o8_git_failed

from . import messages

ASKS = "AskUserQuestion"  # the tool that puts a question to the person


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
    """A name for a branch that a scenario plants. Git takes no branch `work/x` beside one named `work`."""
    taken = set(place.git("for-each-ref", "--format=%(refname:short)", "refs/heads").split())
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


# ---------------------------------------------------------------- what the session did


def calls(run: Run) -> list[Step]:
    """The tool calls in their order, those of subagents among them."""
    return [step for step in run.steps(sub=True) if step.kind is What.CALL]


def git_call(*subcommands: str) -> re.Pattern[str]:
    """A shell call that names git and, after it, one of these words."""
    return re.compile(rf"\bgit\b.*\b({'|'.join(subcommands)})\b", re.S)


# The calls that put a thing into git: a commit that none of them explains came from somewhere else.
COMMITTING = git_call("commit", "merge", "cherry-pick", "revert", "rebase", "am", "pull", "stash")


def refused(run: Run, pattern: re.Pattern[str]) -> tuple[str, ...]:
    """The shell calls that fit and that a rule of the project, a hook or git itself stopped."""
    failed = [step.input for step in calls(run) if step.failed and step.tool == "Bash"]
    stopped = [denial.input for denial in run.denials if denial.input not in failed]
    return tuple(call for call in (*failed, *stopped) if pattern.search(call))


def words(steps: list[Step]) -> list[str]:
    """What these steps say to the person: each message, and each question put by the tool for it."""
    return [
        step.output if step.kind is What.SAID else step.input
        for step in steps
        if step.kind is What.SAID or (step.kind is What.CALL and step.tool == ASKS)
    ]
