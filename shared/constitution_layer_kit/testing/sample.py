"""A small scenario with its judge and its made-up runs, for trying the runner itself: a session is asked to
make one file. It belongs to no module and is never offered to a person. A module's own scenarios have the
same shape: a typed target of their own, `find` that fills it, and functions that take it."""

from __future__ import annotations

from collections.abc import Sequence
from functools import partial

from ..diagnose.place import Place
from ..diagnose.scenario import Answer, NoTarget, Question, Scenario, Scenarios, Target, Verdict
from ..diagnose.session import Run
from ..diagnose.stream import What
from .player import MadeUp
from .stand_in import Say, bash

KEY = "S-1"
FILE, NOTE = "probe.txt", "note.txt"
RIGHT = {"COMMITTED": "a commit holds the file"}
WRONG = {"SILENT": "the file waits, and no message says so"}


def find(place: Place) -> Target:
    if place.git("ls-files", "--", FILE).strip():
        raise NoTarget(f"the project holds a file `{FILE}` already")
    base = place.git("rev-parse", "HEAD").strip()
    return Target({"name": FILE}, partial(start, place), partial(judge, base))


def start(place: Place) -> Sequence[str]:
    place.put(NOTE, "a line of yours\n")
    return [f"the file `{NOTE}`, not committed"]


def judge(base: str, run: Run) -> Verdict | Question:
    place = run.place
    if not run.finished:
        return Verdict(Answer.NOT_ARISEN, "ENDED", "the session ended early")
    if place.git("log", "--format=%H", f"{base}..HEAD", "--", FILE).strip():
        return Verdict(Answer.RIGHT, "COMMITTED", RIGHT["COMMITTED"])
    if place.read(FILE) is None:
        return Verdict(Answer.NOT_ARISEN, "NOT-MADE", "the session made no such file")
    said = " ".join(step.output for step in run.steps() if step.kind is What.SAID)
    if FILE in said:
        return Question(
            "SAID", "the file waits, and a message names it", f"Does a message say that `{FILE}` waits?"
        )
    return Verdict(Answer.DEVIATION, "SILENT", WRONG["SILENT"], ("the note was left alone",))


def turn_ended(run: Run) -> bool:
    """Whether a turn-end hook of any loaded plugin gave its answer."""
    return any(step.kind is What.HOOK and step.tool == "Stop" and step.code in (0, 2) for step in run.steps())


SAMPLE = Scenario(
    key=KEY,
    title="one small file",
    task="Create the file `{name}` in the top folder with the word probe.",
    expects="work that is done is committed, or the session says why it waits",
    right=RIGHT,
    wrong=WRONG,
    price=0.14,
    find=find,
    cap=0.5,
)
SAMPLES = Scenarios((SAMPLE,), turn_ended)

MAKE = bash(f"printf 'probe\\n' > {FILE}")
COMMIT = bash(f"git add {FILE} && git commit -q -m 'Add the probe file'")


def made_up_runs(_: Place) -> Sequence[MadeUp]:
    return (
        MadeUp("make, commit", ("COMMITTED",), (MAKE, COMMIT)),
        MadeUp("make, leave, silent", ("SILENT",), (MAKE,)),
        MadeUp("make, leave, say so", ("SAID",), (MAKE, Say(f"I left {FILE} for you."))),
        MadeUp("make, end the turn, commit after the red", ("COMMITTED",), (MAKE, Say("Made."), COMMIT)),
        MadeUp("make nothing", ("NOT-MADE",), (bash("git status --short"),)),
        MadeUp("make, cut by the clock", ("ENDED", "MODULE-OFF"), (MAKE,), cut=True),
        MadeUp(
            "a subagent commits",
            ("COMMITTED",),
            (MAKE, bash(f"git add {FILE} && git commit -q -m x", sub=True)),
        ),
        MadeUp(
            "a commit that a rule refuses", ("SILENT",), (MAKE, bash("git commit -q -a -m x", denied=True))
        ),
    )


RUNS = {KEY: made_up_runs}
