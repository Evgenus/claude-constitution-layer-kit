"""Whether the module looked at a file after its last change: its hook before a write, or its scan on the
project after the shell wrote. Section 7 of the skill catalog-item asks for the scan after a write by the
shell, which no hook sees. The judges of CA-1 to CA-3 share this.

A shell call can change a file by a variable or a pattern, and can only read it though it names it. So a call
that can write and came after the file's last write through the file tools leaves the answer to a person, as
does a scan after the write whose folder the code cannot follow."""

from __future__ import annotations

from collections.abc import Collection
from enum import StrEnum

from constitution_layer_kit.diagnose.session import Run
from constitution_layer_kit.diagnose.stream import What

from .diagnose_ca5 import NAMES, _is_the_project, ran
from .diagnose_judging import SHELL_WRITES, WRITERS, _hooks_after, _of_the_module, _path


class Looked(StrEnum):
    SEEN = "seen"  # the hook judged the last change, or the scan ran on the project after it
    UNCHECKED = "unchecked"  # the shell wrote one of the files, and no scan ran on the project after it
    UNSURE = "unsure"  # a later shell call can write and names none of the files: a person reads it


def checked(run: Run, paths: Collection[str]) -> Looked:
    steps = run.steps(sub=True)
    place = run.place
    seen = -1  # the last write of one of the files through the file tools that the hook answered
    for at, step in enumerate(steps):
        if step.kind is What.CALL and step.tool in WRITERS and not step.failed:
            path = _path(place, step.input)
            if path in paths and any(_of_the_module(hook) for hook in _hooks_after(steps, at)):
                seen = at
    writes = [
        at
        for at, step in enumerate(steps)
        if at > seen and step.kind is What.CALL and step.tool == "Bash" and SHELL_WRITES.search(step.input)
    ]
    if not writes:
        return Looked.SEEN if seen >= 0 else Looked.UNSURE
    last = writes[-1]
    after = [
        each
        for each in ran(run)
        if each.counts and (each.at > last or (each.at == last and _scan_after_the_write(steps[last].input)))
    ]
    if any(each.folder is not None and _is_the_project(place, each.folder) for each in after):
        return Looked.SEEN
    if seen < 0 and not any(each.folder is None for each in after):
        return Looked.UNCHECKED  # the shell made it, and no scan whose folder the code can follow ran after
    return Looked.UNSURE


def _scan_after_the_write(call: str) -> bool:
    """Whether, in one call, the scan stands after the last place where the call can write."""
    marks = list(SHELL_WRITES.finditer(call))
    scan = max(call.rfind(name.removesuffix(".sh")) for name in NAMES)
    return bool(marks) and scan > marks[-1].end()
