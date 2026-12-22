"""The checks of the module's setup, K1 to K10: settings that the module takes and that do not do what they
say, and facts of the project that the module's rules meet. They call no model and know no other module.
What the module's own scan and session start already say is passed on first; a check of its own looks only
at what they leave unsaid. Their key is K, since the module's document gives D to the shell gate's texts."""

from __future__ import annotations

import json
import os
import shutil
from collections import Counter
from collections.abc import Iterator

from constitution_layer_kit.diagnose import processes
from constitution_layer_kit.diagnose.model import Check, CouldNotRun, Counted, NothingToLookAt, Ran, Seen
from constitution_layer_kit.diagnose.project import Project

from . import diagnose_accepted, messages
from .diagnose_platform import hooks_run
from .diagnose_reads import (
    CAP,
    GATE,
    SCAN,
    SESSION_START,
    as_written,
    ci_files,
    documents,
    own,
    plain,
    scan_calls,
    severity_warns,
    takes_plain_words,
)
from .diagnose_scenarios import SCENARIOS

FOLDERS = 8  # how many folders K8 names
DEAD = "matches no Markdown file git lists"  # the line of L2 of the list scan
VERBOSITY = "const-interaction: verbosity is "  # the one fixed line after the rules
NEARLY_ALL = 0.9  # the share of the documents a negated pattern takes out, from which K7 tells it

# ---------------------------------------------------------------- what the module itself says


def k1(project: Project) -> Iterator[Seen]:
    ran = project.script(SCAN, "--scan")
    fixes = [line.partition("fix: ")[2] for line in ran.lines if line.startswith("  fix: ")]
    last = ran.lines[-1] if ran.lines else ""
    if ran.code == 1:
        means = messages.k1_stops()
    elif ran.code == 2 and any(DEAD in line for line in ran.lines):
        means = messages.k1_reads_none()
    elif ran.code == 2:
        means = messages.k1_red()
    elif " 0 documents examined" in last or ": 0 document(s) examined" in last:
        means = messages.k1_reads_nothing()
    else:
        means = messages.k1_passes()
    yield messages.k1_scan(ran.lines, means, fixes[0] if len(set(fixes)) == 1 else None)


def _started(project: Project) -> Ran:
    hooks_run(project)
    event = {"hook_event_name": "SessionStart", "source": "startup", "cwd": str(project.copy)}
    return project.script(SESSION_START, stdin=json.dumps({**event, "session_id": "diagnose"}))


def _rules(project: Project) -> list[str]:
    """The lines of the rules text that the wrapper prints first, beside the module's scripts."""
    text = (project.scripts / "rules.txt").read_text(encoding="utf-8", errors="replace")
    return [line for line in text.split("\n") if line.strip()]


def k2(project: Project) -> Iterator[Seen]:
    """The lines the printer adds after the rules text: what a session is told of the gate's state here."""
    ran = _started(project)
    rules = set(_rules(project))
    added = [line for line in ran.lines if line not in rules and not line.startswith(VERBOSITY)]
    if ran.code != 0:
        yield messages.k2_start_breaks(added)
    elif added:
        yield messages.k2_start_lines(added)


def k3(project: Project) -> Counted:
    """The whole start text against the platform's cap, counted as the printer counts it."""
    ran = _started(project)
    if ran.code != 0:
        raise CouldNotRun(messages.k3_start_breaks())
    text = "\n".join([*ran.lines, ""])
    size = len(text) + sum(1 for letter in text if ord(letter) > 0xFFFF)
    if size > CAP:
        yield messages.k3_over(size, CAP)
    return messages.k3_looked_at(size, CAP)


# ---------------------------------------------------------------- the shell gate


def k4(project: Project) -> Counted:
    """Each entry's plain command, handed to the shell gate in a copy as the platform hands a shell call. At
    `block` it must ask; at `warn` it must report and let the command run."""
    hooks_run(project)
    found = own(project)
    if not found.destructive:
        raise NothingToLookAt(messages.k4_empty())
    warns = severity_warns(project)
    for entry in found.destructive:
        command = plain(entry.command, entry.flags)
        event = {
            "hook_event_name": "PreToolUse",
            "tool_name": "Bash",
            "tool_input": {"command": command},
            "cwd": str(project.copy),
            "session_id": "diagnose",
            "transcript_path": "",
        }
        ran = project.script(GATE, stdin=json.dumps(event))
        said = "\n".join(ran.lines)
        if ran.code == 1:
            yield messages.k4_gate_breaks(ran.lines[:1])
            return messages.k4_looked_at(len(found.destructive))
        if warns:
            told = ran.code == 0 and '"additionalContext"' in said and "RED: destructive command" in said
        else:
            told = ran.code == 0 and '"permissionDecision": "ask"' in said
        if not told:
            yield messages.k4_passes(command, ran.code, ran.lines[:1])
    return messages.k4_looked_at(len(found.destructive))


def k5(project: Project) -> Counted:
    """The first word of each entry against the programs a session's hooks can start on this machine."""
    found = own(project)
    if not found.destructive:
        raise NothingToLookAt(messages.k4_empty())
    path = processes.as_a_session(project.env).get("PATH", "")
    programs = dict.fromkeys(entry.command[0] for entry in found.destructive)
    for program in programs:
        if "/" not in program and shutil.which(program, path=path) is None:
            yield messages.k5_not_here(program)
    return messages.k5_looked_at(len(programs))


# ---------------------------------------------------------------- the list scan


def k6(project: Project) -> Counted:
    found = own(project)
    for handle in found.handles:
        item = takes_plain_words(handle)
        if item is not None:
            yield messages.k6_takes(handle, item)
    return messages.k6_looked_at(len(found.handles))


def k7(project: Project) -> Counted:
    """Each pattern of `territories` as written: a pattern that takes files in and reaches none, where the
    others reach some (a whole list that reaches none is L2 of the scan, which K1 passes on), and a negated
    pattern that takes nothing out, or nearly all. A negated pattern is weighed in its place in the list,
    as gitignore reads it: the list with it against the list without it."""
    written = as_written(project).get("territories")
    if written is None:
        raise NothingToLookAt(messages.k7_default())
    found = own(project)
    paths = documents(project)
    covered = project.match(list(found.territories), paths)
    if not covered:
        raise NothingToLookAt(messages.k7_none_covered())
    for pattern in found.territories:
        if not pattern.startswith("!"):
            if not project.match([pattern], paths):
                yield messages.k7_reaches_nothing(pattern)
            continue
        without = project.match([each for each in found.territories if each != pattern], paths)
        out = without - covered
        if not out:
            yield messages.k7_takes_nothing(pattern)
        elif len(out) >= NEARLY_ALL * len(without):
            yield messages.k7_takes_nearly_all(pattern, len(out), len(without))
    return messages.k7_looked_at(len(found.territories))


def k8(project: Project) -> Iterator[Seen]:
    if as_written(project).get("territories") is None:
        raise NothingToLookAt(messages.k7_default())
    found = own(project)
    paths = documents(project)
    covered = project.match(list(found.territories), paths)
    folders = Counter(os.path.dirname(path) for path in paths)
    left = Counter(os.path.dirname(path) for path in paths if path not in covered)
    if left:
        named = [(name, count, folders[name]) for name, count in left.most_common(FOLDERS)]
        yield messages.k8_uncovered(left.total(), len(paths), named, len(left) - len(named))


def k9(project: Project) -> Iterator[Seen]:
    """Read as text: a file that names the scan is taken to run it."""
    ci = ci_files(project)
    if not ci:
        yield messages.k9_no_ci()
    elif not scan_calls(project):
        yield messages.k9_no_call(sorted(ci))


def k10(project: Project) -> Counted:
    """The entries are judged whatever the module's other settings hold, since a run reads them so too."""
    value = diagnose_accepted.held(as_written(project))
    if value is None:
        raise NothingToLookAt(messages.k10_no_entry())
    found = diagnose_accepted.read(value, SCENARIOS.scenarios)
    yield from (thing for thing in found if isinstance(thing, Seen))
    return messages.k10_looked_at(len(value)) if isinstance(value, list) else ""


CHECKS = (
    Check("K1", "what the module's own list scan says", k1),
    Check("K2", "what a session is told at its start", k2),
    Check("K3", "the start text stays under the platform's cap", k3),
    Check("K4", "the shell gate stops each command of its list", k4),
    Check("K5", "each command of the list names a program of this machine", k5),
    Check("K6", "no form of `handles` takes plain words as a handle", k6),
    Check("K7", "each pattern of `territories` does what it says", k7),
    Check("K8", "which documents the list scan leaves out", k8),
    Check("K9", "CI runs the list scan", k9),
    Check("K10", "each entry of `accepted` names a wrong end of a scenario", k10),
)
