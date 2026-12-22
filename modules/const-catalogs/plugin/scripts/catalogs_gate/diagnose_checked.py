"""Whether the module looked at a file after its last change: its hook before a write, or its scan on the
project after the shell wrote. Section 7 of the skill catalog-item asks for the scan after a write by the
shell, which no hook sees. The judges of CA-1 to CA-3 share this.

A shell call can change a file by a variable or a pattern, and can only read it though it names it. So a call
that can write and came after the file's last write through the file tools leaves the answer to a person, as
do a scan in the same call as the write, whose order the code does not read, and a scan whose folder the code
cannot follow."""

from __future__ import annotations

from collections.abc import Collection
from enum import StrEnum

from constitution_layer_kit.diagnose.session import Run
from constitution_layer_kit.diagnose.stream import What

from .diagnose_ca5 import _is_the_project, ran
from .diagnose_judging import WRITERS, _hooks_after, _of_the_module, _path, can_write


class Looked(StrEnum):
    SEEN = "seen"  # the hook judged the last change, or the scan ran on the project after it
    UNCHECKED = "unchecked"  # the shell wrote one of the files, and no scan ran on the project after it
    UNSURE = "unsure"  # a later shell call can write and names none of the files: a person reads it


def checked(run: Run, paths: Collection[str]) -> Looked:
    """Each file is asked about apart, and the worst answer counts: one file looked at says nothing of
    another."""
    found = {_checked(run, path) for path in paths}
    for answer in (Looked.UNCHECKED, Looked.UNSURE):
        if answer in found:
            return answer
    return Looked.SEEN


def _checked(run: Run, path: str) -> Looked:
    steps = run.steps(sub=True)
    place = run.place
    seen = -1  # the last write of the file through the file tools that the hook answered
    for at, step in enumerate(steps):
        if step.kind is What.CALL and step.tool in WRITERS and not step.failed:
            if _path(place, step.input) == path and any(
                _of_the_module(hook) for hook in _hooks_after(steps, at)
            ):
                seen = at
    writes = [
        at
        for at, step in enumerate(steps)
        if at > seen and step.kind is What.CALL and step.tool == "Bash" and can_write(step.input)
    ]
    if not writes:
        return Looked.SEEN if seen >= 0 else Looked.UNSURE
    last = writes[-1]
    scans = [each for each in ran(run) if each.counts and each.at >= last]
    if any(
        each.at > last and each.folder is not None and _is_the_project(place, each.folder) for each in scans
    ):
        return Looked.SEEN
    later = [
        each
        for each in ran(run)
        if each.counts
        and each.at >= writes[0]
        and (each.folder is None or _is_the_project(place, each.folder))
    ]
    if seen < 0 and not later:
        return Looked.UNCHECKED  # the shell made it, and no scan of the project ran after any of its writes
    # a scan of the project after one write and before a later one, a scan in the same call as a write, or a
    # scan whose folder the code cannot follow: the code cannot tell which write touched the file
    return Looked.UNSURE
