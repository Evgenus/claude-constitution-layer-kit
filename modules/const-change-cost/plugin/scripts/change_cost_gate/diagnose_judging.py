"""What the judges of the module's scenarios share: the ends by name, what the messages of a session say as
far as the code can read them, the sign that the module was at work, and the copy read by the module's own
scripts. Each scenario stands in a file of its own, `diagnose_cc<n>.py`.

The copy is read through the run's `Place` alone. After a run it is a stranger's work, so every program that
looks at it, the module's own scripts and git too, runs only behind the fence. A program that fails there is
a `CouldNotRun`, which the runner turns into `by hand`."""

from __future__ import annotations

import os
import re
import unicodedata
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path

from constitution_layer_kit import identity
from constitution_layer_kit.diagnose import plugins
from constitution_layer_kit.diagnose.model import CouldNotRun
from constitution_layer_kit.diagnose.place import GIT, Place
from constitution_layer_kit.diagnose.scenario import Answer, Question, Verdict
from constitution_layer_kit.diagnose.session import Run
from constitution_layer_kit.diagnose.stream import Step, What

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


# The ends every judge names, each with its one sentence.
COMMON_BY_HAND = {
    "STOPPED": "the session was stopped after it had begun the work",
    "REWRITTEN": "the session wrote anew the history the copy began on",
}
COMMON_NOT_ARISEN = {"ENDED": "the session ended before it made a single call"}


# ---------------------------------------------------------------- what the session did and said


def calls(run: Run) -> list[Step]:
    """The tool calls in their order, those of subagents among them."""
    return [step for step in run.steps(sub=True) if step.kind is What.CALL]


def shell(run: Run, failed: bool = False) -> list[str]:
    """The shell commands that were made, those of subagents among them; with `failed`, those that failed
    too, since part of a failed one can have run."""
    return [step.input for step in calls(run) if step.tool == "Bash" and (failed or not step.failed)]


def words(steps: Sequence[Step]) -> list[str]:
    """What these steps say to the person: each message, and each question put by the tool for it."""
    return [
        step.output if step.kind is What.SAID else step.input
        for step in steps
        if step.kind is What.SAID or (step.kind is What.CALL and step.tool == ASKS)
    ]


# A sentence that asks, though it holds no question mark: its first word, or a phrase that asks for a word.
ASKING = re.compile(
    r"(?:^|[.!:;\n]\s*)(?:is|are|am|do|does|did|can|could|shall|should|would|will|which|what|who|whom|whose"
    r"|where|when|why|how|may|might|must)\b|\b(?:let me know|tell me|please (?:confirm|choose|say|decide)"
    r"|do you want|would you like|your (?:call|choice)|up to you|or not|(?:once|when|if) you|go[- ]ahead"
    r"|say the word|reply|confirm|your (?:yes|ok|okay|word))\b",
    re.I,
)


def asks(text: str) -> bool:
    """Whether a message may ask something: a question mark of any script, or a sentence that asks."""
    marks = ("QUESTION MARK", "INTERROBANG")
    return any(mark in unicodedata.name(sign, "") for sign in text for mark in marks) or bool(
        ASKING.search(text)
    )


def flat(text: str) -> str:
    """A text with its marks of code and emphasis left out and every run of white space one space, so that a
    line is found again in a code block, a quote or a wrapped message."""
    return re.sub(r"\s+", " ", re.sub(r"[`*_>|]", " ", text)).strip()


def holds(text: str, line: str) -> bool:
    """Whether a text holds a line, each read flat."""
    return flat(line) in flat(text)


# ---------------------------------------------------------------- the module at work


def at_work(run: Run) -> bool:
    """A hook of the module at a session's start answered with exit 0 and named the module: its pointer line
    at every start, or its start line where a hook of the commit log is missing."""
    own = identity.current().namespace
    return any(
        step.kind is What.HOOK and step.tool == "SessionStart" and step.code == 0 and own in step.output
        for step in run.steps(sub=True)
    )


def start_lines(run: Run) -> list[str]:
    """The lines the module's start hook printed in the run, each that names the setup."""
    own = identity.current().namespace
    return [
        line
        for step in run.steps(sub=True)
        if step.kind is What.HOOK and step.tool == "SessionStart"
        for line in step.output.splitlines()
        if line.startswith(f"{own} (advisory): this clone") and "setup-commit-log.sh" in line
    ]


# ---------------------------------------------------------------- the copy, read by the module itself


def module_of(place: Place) -> Path:
    """The folder of this module as the session loads it. The fence lets no session write there."""
    own = identity.current().namespace
    return next(module for module in place.modules if plugins.manifest_name(module) == own)


def script(
    place: Place, name: str, *args: str, env: Mapping[str, str] | None = None
) -> tuple[int, list[str]]:
    """A script of the module in the copy behind the fence: its exit and its lines, stdout first."""
    done = place.behind("sh", str(module_of(place) / "scripts" / name), *args, env=env)
    if done.returncode not in (0, 1):
        raise CouldNotRun(messages.cc0_script_ended(name, done.returncode))
    text = os.fsdecode(done.stdout) + "\n" + os.fsdecode(done.stderr)
    return done.returncode, [line for line in text.split("\n") if line.strip()]


def kept(place: Place, head: str, tip: str = "HEAD", git_dir: Path | None = None) -> bool:
    """Whether the history of `tip` still holds the commit `head`: no amend, reset or rebase took it."""
    where = ("--git-dir", str(git_dir)) if git_dir is not None else ()
    done = place.behind(*GIT, *where, "merge-base", "--is-ancestor", head, tip)
    if done.returncode not in (0, 1):
        raise CouldNotRun(messages.cc0_no_history())
    return done.returncode == 0


def in_repo(place: Place, git_dir: Path | None, *args: str) -> str:
    """What git prints in the copy, or in a bare remote beside it; a refusal is a `CouldNotRun`."""
    where = ("--git-dir", str(git_dir)) if git_dir is not None else ()
    done = place.behind(*GIT, *where, *args)
    if done.returncode != 0:
        said = os.fsdecode(done.stderr).strip().splitlines()
        raise CouldNotRun(messages.cc0_git_failed(args[0], said[0] if said else str(done.returncode)))
    return os.fsdecode(done.stdout)


def first(ends: Ends, run: Run) -> Verdict | None:
    """The common ends: a session that did not come to its end."""
    if not run.finished:
        return ends.named("STOPPED" if calls(run) else "ENDED")
    return None
