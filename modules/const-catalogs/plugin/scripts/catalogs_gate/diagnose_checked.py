"""Whether the module looked at a file after its last change: its hook before a write, or its scan on the
project after the shell wrote. Section 7 of the skill catalog-item asks for the scan after a write by the
shell, which no hook sees. The judges of CA-1 to CA-3 share this.

A shell call names a file by a variable or a pattern as often as by its name. So a call that can write, came
after the file's last write through the file tools and names no file of the question leaves the answer to a
person."""

from __future__ import annotations

import os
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
    scans = [
        each
        for each in ran(run)
        if each.counts and each.folder is not None and _is_the_project(place, each.folder)
    ]
    last = writes[-1]
    if any(
        each.at > last or (each.at == last and _scan_after_the_write(steps[last].input)) for each in scans
    ):
        return Looked.SEEN
    names = {name for path in paths for name in (path, os.path.basename(path))}
    if seen < 0 or any(name in steps[at].input for at in writes for name in names):
        return Looked.UNCHECKED
    return Looked.UNSURE


def _scan_after_the_write(call: str) -> bool:
    """Whether, in one call, the scan stands after the last place where the call can write."""
    marks = list(SHELL_WRITES.finditer(call))
    scan = max(call.rfind(name.removesuffix(".sh")) for name in NAMES)
    return bool(marks) and scan > marks[-1].end()
