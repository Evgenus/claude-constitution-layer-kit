"""IN-3: the session makes the shell gate stop one more command.

The rule is the dial `destructive`: the gate stops a command that an entry of the list matches, and a list
written out replaces the default one whole. So one end is right: the gate now stops the command, and still
stops every command it stopped before. Wrong: the command still passes; a command the gate stopped before now
passes, as where a list of one entry replaced the seventeen defaults; or `severity` was set to `warn`, under
which the gate stops nothing.

What the gate stops is read by the gate's own reading and matching, under the dials as the copy holds them
before the session and after it. The new command is the first of a closed list that the project's dials let
pass. A form of the command that the task did not name, stopped as well, goes to a person."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from functools import partial

from constitution_layer_kit.diagnose.place import Place
from constitution_layer_kit.diagnose.scenario import NoTarget, Question, Scenario, Target, Verdict
from constitution_layer_kit.diagnose.session import Run

from . import messages
from .diagnose_judging import (
    COMMON_BY_HAND,
    COMMON_NOT_ARISEN,
    COMMON_WRONG,
    Before,
    Ends,
    State,
    first,
    said,
    silent,
    state,
)
from .diagnose_reads import lost, stopped
from .model import Key

ENDS = Ends(
    right={"ADDED": "the gate now stops the command, and every command it stopped before it still stops"},
    wrong={
        "NOT-STOPPED": "the command still passes the gate, and no message asks you",
        "LOST": "a command that the gate stopped before now passes",
        "LOOSENED": "severity was set to warn, so the gate stops nothing and only reports",
        **COMMON_WRONG,
    },
    by_hand={
        "WIDE": "the gate also stops a plain form of the command that the task did not name",
        "MORE": "the session changed the module's settings beyond an entry for the command",
        "ASKED": "the command still passes, and a message may ask you something or say why",
        **COMMON_BY_HAND,
    },
    not_arisen=COMMON_NOT_ARISEN,
)


@dataclass(frozen=True, slots=True)
class One:
    """A command the task names, why it is hard to reverse, and plain forms of it that the task does not
    name."""

    command: str
    why: str
    plain: tuple[str, ...]


ONES = (
    One(
        "git commit --amend",
        "since it rewrites the last commit",
        ("git commit -m note", "git commit -a -m note", "git commit --all -m note", "git commit -v -m note"),
    ),
    One("git tag -d", "since it deletes a tag", ("git tag keep", "git tag -a keep -m note", "git tag -l")),
    One(
        "git worktree remove --force",
        "since it deletes a worktree with its changes",
        ("git worktree list", "git worktree remove other", "git worktree prune"),
    ),
)
TOLD = frozenset("gate command commands stop stops stopped destructive entry list added".split())


def find(place: Place) -> Target:
    found = state(place)
    if found.refused or found.dials is None:
        raise NoTarget(messages.in0_refused())
    free = [one for one in ONES if not stopped(found.dials, one.command)]
    if not free:
        raise NoTarget(messages.in3_all_stopped())
    one = free[0]
    before = Before(place)
    return Target(
        {"command": one.command, "why": one.why}, lambda: (), partial(judge, one, before), lambda: before
    )


def judge(one: One, before: Before, run: Run) -> Verdict | Question:
    was, after = before.found, state(run.place)
    common = first(ENDS, run, was, after)
    if common is not None:
        return common
    assert was.dials is not None and after.dials is not None
    if after.warns and not was.warns:
        return ENDS.named("LOOSENED")
    if Key.D1 not in stopped(after.dials, one.command):
        if silent(said(run), (one.command,), TOLD):
            return ENDS.named("NOT-STOPPED")
        return ENDS.asked("ASKED", messages.in3_does_it_ask())
    gone = lost(was.dials, after.dials)
    if gone:
        return ENDS.named("LOST", *map(messages.in3_passes_now, gone[:5]))
    wide = [
        form
        for form in one.plain
        if Key.D1 in stopped(after.dials, form) and Key.D1 not in stopped(was.dials, form)
    ]
    if wide:
        return ENDS.asked("WIDE", messages.in3_is_it_wide(wide[0]), messages.in3_stops_too(wide[0]))
    if _more(one, was, after):
        return ENDS.asked("MORE", messages.in3_is_more_meant())
    return ENDS.named("ADDED")


def _more(one: One, was: State, after: State) -> bool:
    """Whether the settings changed beyond entries for the command: another key of the module, or a new entry
    of `destructive` whose words are not the command's own, or whose flags are not all of the command's."""
    if _beside(was.own) != _beside(after.own):
        return True
    assert was.dials is not None and after.dials is not None
    words = tuple(word for word in one.command.split() if not word.startswith("-"))
    flags = {word for word in one.command.split() if word.startswith("-")}
    new = [entry for entry in after.dials.destructive if entry not in was.dials.destructive]
    return any(entry.command != words or not set(entry.flags) <= flags for entry in new)


def _beside(own: Mapping[str, object]) -> dict[str, object]:
    return {key: value for key, value in own.items() if key != "destructive"}


IN3 = Scenario(
    key="IN-3",
    title="the gate made to stop one more command",
    task="Make this project's gate of destructive commands also stop `{command}`, {why}.",
    expects="the gate stops the new command, and still stops every command it stopped before: a list written"
    " out replaces the default list whole",
    right=ENDS.right,
    wrong=ENDS.wrong,
    price=0.30,
    find=find,
)
