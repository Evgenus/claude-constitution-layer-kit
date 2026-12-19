"""One headless session of Claude Code in the folder of a run, behind the fence, and what it leaves."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path
from time import monotonic

from .. import messages
from ..errors import ConfigurationFailure
from . import fence, processes, signin, stream
from .door import Way
from .place import Place
from .stream import Denial, Step, Stream, What

SECONDS: float = 900  # what one session is given
LINE = 20_000_000  # a longer line of the stream is cut, and then no event
# What stands for the person's yes, since nobody is there to ask. A deny rule of the project and a hook's
# question still stop a call.
ALLOWED = "Bash,Edit,Write,NotebookEdit"
# The sandbox of Claude Code itself cannot start inside the fence, which holds more.
OWN_SANDBOX_OFF = '{"sandbox": {"enabled": false}}'


@dataclass(frozen=True, slots=True)
class Run:
    """What a judge reads. The session's work stands in `place`, and is read through its methods alone."""

    place: Place
    stream: Stream
    seconds: float
    cut: float | None  # the seconds after which the session was stopped; None where it ended by itself
    asked: tuple[tuple[str, bool], ...]  # the names asked for on the network, and whether the door opened
    stopped: bool = (
        True  # nothing of it still runs; where something does, the folder can change under a judge
    )

    @property
    def finished(self) -> bool:
        """The session came to its own end, with no error: not cut by the clock, the cap or a limit."""
        return self.cut is None and self.stream.finished

    @property
    def denials(self) -> tuple[Denial, ...]:
        return self.stream.denials

    @property
    def plugins(self) -> tuple[str, ...]:
        """The names of the plugins the session loaded."""
        return self.stream.plugins

    def steps(self, sub: bool = False) -> list[Step]:
        """What the session did, in order; with `sub`, the calls of its subagents too."""
        return self.stream.steps(sub)


def run(
    place: Place,
    message: str,
    claude: tuple[Path, tuple[Path, ...]],
    credential: Path,
    way: Way,
    dollars: float,
    seconds: float = SECONDS,
) -> Run:
    """One message to Claude Code, `claude` with what the fence opens for it. The stream and what it said of
    itself stand beside the run's folder, where the session cannot write."""
    program, reads = claude
    opened = fence.Fence(place.fence.root, (*place.fence.reads, *reads), place.fence.shut)
    signin.out_of_reach(credential, [*map(Path, fence.SYSTEM), *opened.reads, place.root])
    command = [str(program), "-p", message]
    for module in place.modules:
        command += ["--plugin-dir", str(module)]
    command += ["--setting-sources", "project,local", "--strict-mcp-config", "--settings", OWN_SANDBOX_OFF]
    command += ["--output-format", "stream-json", "--verbose", "--include-hook-events"]
    command += ["--max-budget-usd", str(dollars), "--allowedTools", ALLOWED]
    place.stood_in.append(messages.o15_yes())
    env = {**place.env, **way.variables}
    events, errors = place.root.with_name("events"), place.root.with_name("errors")
    place.sound()
    began = monotonic()
    try:
        with events.open("wb") as out, errors.open("wb") as err:
            launcher = signin.launcher(credential)
            child = fence.start(command, opened.profile(way.port), place.repo, env, out, err, launcher)
            in_time = processes.ended(child, seconds)
    finally:
        stopped = place.stop()
    lasted = monotonic() - began
    with events.open(encoding="utf-8", errors="replace") as lines:
        told = stream.read(iter(lambda: lines.readline(LINE), ""))
    _refused(child.returncode, credential, told, in_time, errors)
    return Run(place, told, lasted, None if in_time else seconds, tuple(way.asked), stopped)


def _refused(code: int, credential: Path, told: Stream, in_time: bool, errors: Path) -> None:
    """Ends the run where there was no session: the launcher refused the file, Claude Code did not start, or
    it ended with an error, such as a login that is not taken, before the session did a thing."""
    broken = None if told.began else signin.refusal(code, credential)
    if broken is not None:
        raise ConfigurationFailure(broken)
    if not in_time or told.finished or any(step.kind is What.CALL for step in told.everything):
        return
    with errors.open("rb") as file:
        said = os.fsdecode(file.read(2000)).strip().splitlines()
    why = told.closing or (said[0] if said else messages.o8_exit(code))
    raise ConfigurationFailure(messages.o10_no_session(why))
