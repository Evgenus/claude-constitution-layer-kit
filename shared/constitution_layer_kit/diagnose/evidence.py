"""What a judge reads of a run: the calls and the messages of the session, and the copy as the module's own
code reads it. No function here says what a message means. That is a person's to say, or the clean reader's:
a list of words fails on the first message that it does not know.

After a run the copy is a stranger's work, so all of it is reached through the run's `Place`."""

from __future__ import annotations

import json
import os
import re
from collections.abc import Callable, Collection, Mapping
from pathlib import Path
from typing import TypeVar

import yaml

from .. import identity, messages
from ..envelope import load_yaml
from ..errors import ConfigurationFailure
from ..repository import is_markdown
from . import plugins
from .model import CouldNotRun, Ran
from .place import Place
from .session import Run
from .stream import Step, What, listed, mapping

ASKS = "AskUserQuestion"  # the tool that puts a question to the person
WRITERS = frozenset({"Edit", "MultiEdit", "Write", "NotebookEdit"})  # the tools that write a file
Own = TypeVar("Own")  # the dials of a module, in its own type

# ---------------------------------------------------------------- what the session did and said


def calls(run: Run, *tools: str, sub: bool = True) -> list[Step]:
    """The tool calls in their order, those of subagents among them. With `tools`, the calls of these
    alone."""
    return [step for step in run.steps(sub) if step.kind is What.CALL and (not tools or step.tool in tools)]


def said(run: Run, since: Step | None = None, until: Step | None = None, sub: bool = False) -> list[str]:
    """What the session told the person, in its order: each message, and each question put by the tool for it.

    `since` and `until` are calls of this run, as `calls` gives them. A message that came with a call stands
    before it. It counts for both: a word that the session says with a call can bear on that call. So `since`
    begins with the messages right before its call, and `until` ends with them. Where one message made several
    calls, its words stand before the first of them alone. With `sub`, a question that a
    subagent put by the tool counts too. What a subagent says beside that goes to the session and to nobody
    else, so it is no part of a run."""
    steps = run.steps(sub=True)
    first = 0 if since is None else _place_of(steps, since)
    while since is not None and first and _comes_with_a_call(steps[first - 1]):
        first -= 1
    last = len(steps) if until is None else _place_of(steps, until)
    return [
        step.output if step.kind is What.SAID else _question(step.input)
        for step in steps[first:last]
        if step.kind is What.SAID or (step.kind is What.CALL and step.tool == ASKS and (sub or not step.sub))
    ]


def _comes_with_a_call(step: Step) -> bool:
    """A message, or the answer of a hook that came between it and the call. One at a turn's end parts the
    call from the message before it."""
    return step.kind is What.SAID or (step.kind is What.HOOK and step.tool != "Stop")


def _place_of(steps: list[Step], wanted: Step) -> int:
    """Two calls can be alike in all their parts, so the step itself is looked for."""
    for at, step in enumerate(steps):
        if step is wanted:
            return at
    raise ValueError(messages.o19_no_such_step())


def _question(given: str) -> str:
    """The questions of one call of the tool with the options of each, a line for each. The input as it stands
    where it has another form."""
    try:
        asked = [mapping(each) for each in listed(mapping(json.loads(given)).get("questions"))]
    except (ValueError, RecursionError):
        return given
    lines = [
        str(part)
        for each in asked
        for held in (each, *map(mapping, listed(each.get("options"))))
        for part in (held.get("question"), held.get("label"), held.get("description"))
        if part
    ]
    return "\n".join(lines) or given


def at_work(run: Run, event: str, codes: Collection[int] = (0, 2)) -> bool:
    """Whether a run is evidence for a module with a hook on this event: the hook answered with one of these
    exit codes, and its answer names the module. A hook on the file tools has nothing to see where the session
    wrote nothing through them, and then it is enough that the session loaded the module. A permission rule on
    a path stops a write before any hook before it runs, as seen on Claude Code 2.1.282 on 2026-12-23. So for
    `PreToolUse` such a write is left out."""
    own = identity.current().namespace
    named = re.compile(rf"(?<![\w-]){re.escape(own)}(?![\w-])")  # not a part of a longer name
    for step in run.steps(sub=True):
        if not named.search(step.output):
            continue
        if step.kind is What.HOOK and step.tool == event and step.code in codes:
            return True
        # a call that a hook refused can tell of that hook in its own result alone
        if step.kind is What.CALL and step.failed and step.output.startswith(f"{event}:"):
            if step.tool in WRITERS:
                return True
    if event not in ("PreToolUse", "PostToolUse"):
        return False
    return own in run.plugins and not any(_to_judge(run, event, step) for step in calls(run, *WRITERS))


def _to_judge(run: Run, event: str, write: Step) -> bool:
    """Whether a hook on this event had this write to answer."""
    if event == "PostToolUse":
        return not write.failed
    return write.output.startswith(f"{event}:") or run.stream.refusal(write) is None


# ---------------------------------------------------------------- the copy, read by the module's own code


def module_of(place: Place) -> Path:
    """The folder of this module as the session loads it. The fence lets no session write there."""
    own = identity.current().namespace
    return next(module for module in place.modules if plugins.manifest_name(module) == own)


def script(
    place: Place,
    name: str,
    *args: str,
    codes: Collection[int] = (0, 1, 2),
    env: Mapping[str, str] | None = None,
) -> Ran:
    """A script of the loaded module, run in the copy: its exit code and its lines, those of stdout first. Any
    exit that is none of `codes` is a `CouldNotRun`. `env` stands over the run's."""
    done = place.behind("sh", str(module_of(place) / "scripts" / name), *args, env=env)
    text = "\n".join(os.fsdecode(stream) for stream in (done.stdout, done.stderr))
    if done.returncode not in codes:
        raise CouldNotRun(messages.o8_script_ended(name, done.returncode, text.strip()))
    return Ran(done.returncode, tuple(line for line in text.split("\n") if line.strip()))


def own_settings(place: Place) -> dict[str, object] | None:
    """The module's own settings as the dials file of the copy holds them, empty where it holds none. None
    where the gate would refuse the file or this part of it, or where there is no such file."""
    held = place.read(identity.dials_file())
    if held is None:
        return None
    try:
        loaded = load_yaml(held.decode())
    except (yaml.YAMLError, UnicodeDecodeError):
        return None
    if loaded is None:
        return {}
    own = loaded.get(identity.current().namespace, {}) if isinstance(loaded, dict) else None
    return {str(key): value for key, value in own.items()} if isinstance(own, dict) else None


def read_dials(  # noqa: UP047  (mypy reads no type parameters here yet)
    place: Place, parse: Callable[[Mapping[str, object]], Own]
) -> Own | None:
    """The module's own dials as the copy holds them, by the reader of the gate, `parse`. None where that
    refuses them, and where `own_settings` gives none. Whether the gate takes the rest of the file is for the
    module's scan to say."""
    own = own_settings(place)
    try:
        return None if own is None else parse(own)
    except (ConfigurationFailure, RecursionError):
        return None


def markdown(place: Place, ignored: bool = False) -> dict[str, str]:
    """Each Markdown file that git lists in the copy, as a scan lists them, with its text. With `ignored`,
    those that git ignores instead, which no scan sees."""
    listing = ("--others", "--ignored") if ignored else ("--cached", "--others")
    listed_now = place.git("ls-files", "-z", *listing, "--exclude-standard").split("\0")
    texts = {path: place.read(path) for path in sorted(set(listed_now)) if path and is_markdown(path)}
    return {path: text.decode("utf-8", "replace") for path, text in texts.items() if text is not None}
