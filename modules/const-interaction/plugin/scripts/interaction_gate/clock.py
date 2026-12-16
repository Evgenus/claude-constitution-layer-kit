"""The clock of the shell gate, and the one answer of a run that is late.

The platform runs a command whose hook outlasts its `timeout`, and asks nothing. So the gate asks before
that, about the whole command, unread. The clock rings twice. At `FIRST` seconds after the entry file started,
a run that has read the dials ends: they say whether it asks. A run that has not read them yet goes on, since
a project may have switched the gate off. At `LAST` it ends too, and asks where it does not know them. Nothing
is taken from the dials file but by the dials' own reader. The rest of the `timeout` in the hooks file is for
what no code here can count, the start of `sh` and of Python, and for writing the answer.

This module imports nothing that has to be installed, and the entry file starts the clock before any other
import: on a slow machine most of a run is the import of the shared package. The clock is the system's
interval timer, so it costs no process. Until the gate's own code runs, the ring answers by itself and ends
the process: no answer is written by then and no child runs. From `take_over` on it raises `Late` in the code
that runs then, and the gate answers, so that its log holds the answer and a git it waits for is killed by
`subprocess.run`. `Late` is no `Exception`, so nothing takes it for a failure of the gate. Python drops what
is raised in a destructor, so the clock rings again `AGAIN` seconds later, and that ring answers by itself.

The clock is stopped before an answer is written, the early one too, and from then on the ring does nothing.
So a run writes one answer, its own or the late one. The gate's hook budget is longer than the clock, so the
shared deadline does not end a late run before it, with no question. An interrupt is another signal and
ends the run as before. A system with no interval timer, such as Windows, has no clock, and the platform's
cut stands there.

So five of the kit's gate-script rules have an exception here: the shared package and the gate's own code are
not all loaded yet, and their import is what a slow machine spends its time on. At a later ring, the gate did
not answer the one before. This module is imported before the version check (rule 16). An answer it writes by
itself can come before the preflight of the libraries (rule 6), ends the process (rule 3) and is in no output
log (rule 12). And the late texts stand here and not in `messages`, which cannot be imported without the
shared package (rule 2)."""

from __future__ import annotations

import os
import signal
from enum import Enum
from types import FrameType

FIRST = 30.0
LAST = 50.0
AGAIN = 5.0

QUESTION = (
    "RED: late gate: this command was not read in time\\n"
    "  why: the platform runs a command whose hook outlasts its time, and asks nothing, so the gate asks"
    " before that, not knowing whether a listed command is in it\\n"
    "  fix: read the command yourself, then confirm at the prompt \\u2014 where no prompt can be shown, run"
    " the same command again, since a busy machine is the usual cause\\n"
    "RED: 1 finding(s) \\u2014 0 commands examined"
)


class Late(BaseException):
    """The clock rang before the gate had an answer."""


class Standing(Enum):
    """What the dials say of this gate."""

    UNKNOWN = "unknown"  # not read yet: the gate asks at `LAST`
    GATED = "gated"
    WARNS = "warns"  # severity is warn: the command runs, and the user is told
    EMPTY = "empty"  # the destructive list is empty: nothing is gated


class _Rings(Enum):
    NOTHING = "nothing"  # stopped, or never started
    ANSWERS = "answers"  # no line of the gate's own code has run, or it has been told
    RAISES = "raises"


_rings = _Rings.NOTHING
_stands = Standing.UNKNOWN
_waited = False  # it rang at FIRST, and the dials were not read
_names = ("", "")


def _ring(signum: int, frame: FrameType | None) -> None:
    global _rings, _waited  # noqa: PLW0603 — one process, one clock
    if _rings is _Rings.NOTHING:
        return
    if _stands is Standing.UNKNOWN and not _waited:
        _waited = True
        signal.setitimer(signal.ITIMER_REAL, LAST - FIRST, AGAIN)
        return
    if _rings is _Rings.RAISES:
        _rings = _Rings.ANSWERS  # the next ring, if the gate has not answered by then
        raise Late
    _rings = _Rings.NOTHING  # before the write, so that a second ring finds nothing to do
    os.write(1, (answer() + "\n").encode("ascii"))
    os._exit(0)


def start(namespace: str, dials_file: str) -> None:
    global _rings, _names  # noqa: PLW0603
    if hasattr(signal, "setitimer"):
        _rings, _names = _Rings.ANSWERS, (namespace, dials_file)
        signal.signal(signal.SIGALRM, _ring)
        signal.pthread_sigmask(signal.SIG_UNBLOCK, {signal.SIGALRM})  # a parent can hand on a blocked one
        signal.setitimer(signal.ITIMER_REAL, FIRST, AGAIN)


def take_over() -> None:
    """The gate's own code runs from here on, and catches `Late`."""
    global _rings  # noqa: PLW0603
    if _rings is _Rings.ANSWERS:
        _rings = _Rings.RAISES


def know(stands: Standing) -> None:
    """The dials are read, and say this."""
    global _stands  # noqa: PLW0603
    _stands = stands


def stop() -> None:
    """The ring does nothing after this call, also where the clock rang a moment before it."""
    global _rings  # noqa: PLW0603
    if _rings is not _Rings.NOTHING:
        _rings = _Rings.NOTHING
        signal.setitimer(signal.ITIMER_REAL, 0)


def answer() -> str:
    """The one line of a late run, for standard output with exit 0. Written by hand, since `json` may not be
    loaded yet: every text in it is plain ASCII without a quote."""
    namespace, dials_file = _names
    if _stands is Standing.WARNS:
        return (
            f'{{"systemMessage": "{namespace}: a command was not read in time, and it runs unread:'
            f' severity is warn in {dials_file}"}}'
        )
    if _stands is Standing.EMPTY:
        return f"GREEN: {namespace}: 0 commands examined: {namespace}.destructive is empty, nothing is gated"
    return (
        '{"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "ask",'
        f' "permissionDecisionReason": "{QUESTION}"}}}}'
    )
