"""The checks of the module's setup, D1 to D12: settings that the module takes and that do not do what they
say, and facts of the project that the module's rules meet. They call no model and know no other module.
What the module's scan and its hook at session start already say is passed on first; a check of its own
looks only at what they leave unsaid."""

from __future__ import annotations

import json
import re
from collections.abc import Iterator, Mapping
from pathlib import PurePosixPath

from constitution_layer_kit.diagnose.model import Check, Counted, NothingToLookAt, Seen
from constitution_layer_kit.diagnose.project import Project
from constitution_layer_kit.model import Envelope, EnvelopeState, MetaType, Severity

from . import diagnose_accepted, messages
from .diagnose_platform import hooks_run
from .diagnose_reads import (
    CARRIED,
    SCAN,
    SESSION_START,
    Indexed,
    as_written,
    carries,
    ci_files,
    indexed,
    named,
    own,
    scan_calls,
)
from .diagnose_scenarios import SCENARIOS
from .model import Stakes

EXAMINES_NOTHING = ": 0 documents examined"  # in the scan's green where the gate examines nothing
CANARY = "diagnose-canary"  # the stem of the path the hook is asked about where the project has no record
TRAILER = re.compile(r"[A-Za-z0-9][A-Za-z0-9-]*")  # a key git takes for a trailer

# ---------------------------------------------------------------- what the module itself says


def d1(project: Project) -> Iterator[Seen]:
    ran = project.script(SCAN, "--scan")
    fixes = [line.partition("fix: ")[2] for line in ran.lines if line.startswith("  fix: ")]
    if ran.code == 1:
        means = messages.d1_stops()
    elif ran.code == 2:
        means = messages.d1_red()
    elif any(EXAMINES_NOTHING in line for line in ran.lines):
        means = messages.d1_examines_nothing()
    elif any(line.startswith("note: ") for line in ran.lines):
        means = messages.d1_notes()
    else:
        means = messages.d1_passes()
    yield messages.d1_scan(ran.lines, means, fixes[0] if len(fixes) == 1 else None)


def d2(project: Project) -> Counted:
    event = {"hook_event_name": "SessionStart", "source": "startup", "cwd": str(project.copy)}
    ran = project.script(SESSION_START, stdin=json.dumps({**event, "session_id": "diagnose"}))
    if ran.code != 0:
        yield messages.d2_start_breaks(ran.lines)
        return messages.d2_exit(ran.code)
    if ran.lines:
        yield messages.d2_start_line(ran.lines)
    return messages.d2_looked_at(bool(ran.lines))


# ---------------------------------------------------------------- the hook before a write


def d3(project: Project) -> Iterator[Seen]:
    """The hook in a copy, asked about a decision record whose envelope has no `stakes`: a record of the
    project where it has one, else a path its territory takes. It must refuse the write, or report it where
    `severity` is `warn`. Nothing is written: the hook judges the text the write would leave."""
    hooks_run(project)
    found = indexed(project)
    path = _target(project, found)
    if path is None:
        raise NothingToLookAt(messages.d3_no_target())
    event = {
        "hook_event_name": "PreToolUse",
        "tool_name": "Write",
        "tool_input": {"file_path": str(project.copy / path), "content": messages.d3_canary(CANARY)},
        "cwd": str(project.copy),
        "session_id": "diagnose",
        "transcript_path": "",
    }
    ran = project.script(SCAN, stdin=json.dumps(event))
    said = "\n".join(ran.lines)
    warns = project.dials is not None and project.dials.severity is Severity.WARN
    told = f"RED: {path}: " in said
    if ran.code == 1:
        yield messages.d3_hook_breaks(ran.lines[0] if ran.lines else "")
    elif warns and told and ran.code == 2:
        yield messages.d3_blocks_under_warn(path)
    elif not told or ran.code != (0 if warns else 2) or (warns and "additionalContext" not in said):
        yield messages.d3_hook_is_silent(path, ran.code, ran.lines[:1], warns)


def _target(project: Project, found: Indexed) -> str | None:
    """The shortest path of a record that git tracks, else the first path a record policy's territory takes
    for a new file: its pattern with the wild parts filled in."""
    records = sorted((path for path in found.records if path in project.tracked), key=lambda p: (len(p), p))
    if records:
        return records[0]
    policies = named(project)
    for policy in (found.index.policies[name] for name in policies if name in found.index.policies):
        for pattern in policy.territory:
            if pattern.startswith("!"):
                continue
            path = _filled(pattern)
            if (
                path is not None
                and path not in found.index.in_root
                and _claimed(project, policy.territory, path)
            ):
                return path
    return None


def _filled(pattern: str) -> str | None:
    """A path a pattern takes, with each wild part a plain word; None where a class of signs stands in it."""
    if any(sign in pattern for sign in "[]\\"):
        return None
    path = pattern.lstrip("/").replace("**", "diagnose").replace("*", CANARY).replace("?", "x")
    if path.endswith("/") or not PurePosixPath(path).suffix:
        path = f"{path.rstrip('/')}/{CANARY}.md"
    return path if path.endswith(".md") else None


def _claimed(project: Project, territory: tuple[str, ...], path: str) -> bool:
    return bool(project.match(list(territory), [path]))


def d4(project: Project) -> Iterator[Seen]:
    named(project)
    if project.dials is not None and project.dials.severity is Severity.WARN:
        yield messages.d4_warns()


# ---------------------------------------------------------------- the documents and the record policies


def d5(project: Project) -> Counted:
    """A document that carries `stakes` and `decider` and that no record policy governs: the gate never
    looks at it. One in the root policy's territory is a policy, never a record."""
    found = indexed(project)
    outside = sorted(
        path
        for path, text in found.texts.items()
        if path not in found.records and path not in found.index.in_root and carries(text)
    )
    if outside:
        yield messages.d5_outside(outside)
    return messages.d5_looked_at(len(found.envelopes))


def d6(project: Project) -> Counted:
    """A record policy whose documents are mostly no records at all: no `stakes`, no `decider` and another
    type. The scan is red over each, and every fix it gives names the document, not the dial."""
    found = indexed(project)
    for policy in named(project):
        governed = [path for path, by in found.records.items() if by == policy]
        other = [path for path in sorted(governed) if _no_record(found.envelopes.get(path))]
        if len(other) >= 2 and 2 * len(other) > len(governed):
            yield messages.d6_other_kind(policy, len(other), len(governed), other)
    return messages.d6_looked_at(len(found.records))


def _no_record(envelope: Envelope | None) -> bool:
    if envelope is None or envelope.state is not EnvelopeState.OK:
        return False
    kind = envelope.text("type")
    return not any(key in envelope.fields for key in CARRIED) and kind != MetaType.TASK_RECORD


def d7(project: Project) -> Counted:
    """Each pattern of a record policy's territory that takes files in, where another of its patterns
    reaches a file: one that reaches no Markdown file git lists. A territory whose patterns all reach
    nothing is the scan's note N4, which D1 passes on."""
    found = indexed(project)
    count = 0
    paths = found.index.paths
    for name in named(project):
        policy = found.index.policies.get(name)
        if policy is None or not policy.claims:
            continue
        for pattern in policy.territory:
            if pattern.startswith("!"):
                continue
            count += 1
            if not project.match([pattern], paths):
                yield messages.d7_reaches_nothing(name, pattern, _closer(project, name, pattern, paths))
    return messages.d7_looked_at(count)


def _closer(project: Project, name: str, pattern: str, paths: list[str]) -> str | None:
    """The fix where the pattern reaches a file without a leading `./`, or in another letter case."""
    plain = pattern.removeprefix("./")
    if plain != pattern and project.match([plain], paths):
        return messages.d7_write_it_as(name, plain)
    lowered = {path.lower(): path for path in paths}
    hit = sorted(project.match([plain.lower()], list(lowered)))
    return messages.d7_write_the_case(name, lowered[hit[0]]) if hit else None


# ---------------------------------------------------------------- the dials the skills read


def d8(project: Project) -> Counted:
    """`deciders`, as the skill reads it: a mapping of the three recorded levels, each to a list of names. A
    level with nobody is a fact: the session asks there. Nobody at any level is nothing to look at."""
    own(project)
    value = as_written(project).get("deciders")
    levels = [level.value for level in Stakes]
    if value in (None, {}, []) or (isinstance(value, dict) and all(value.get(k) == [] for k in value)):
        raise NothingToLookAt(messages.d8_empty())
    if not isinstance(value, dict):
        yield messages.d8_no_mapping()
        return ""
    for key, names in value.items():
        if key not in levels:
            yield messages.d8_no_level(key, levels)
        elif not isinstance(names, list):
            yield messages.d8_no_list(str(key))
        elif not all(isinstance(each, str) and each.strip() for each in names):
            yield messages.d8_no_name(str(key))
    nobody = [level for level in levels if value.get(level) in (None, [])]
    if nobody:
        yield messages.d8_nobody(nobody)
    return messages.d8_looked_at(len(value))


def d9(project: Project) -> Counted:
    """`boundary_examples`, as the skill reads it: a list of pairs, each a `routine` and a `recorded`."""
    own(project)
    value = as_written(project).get("boundary_examples")
    if value is None or value == []:
        raise NothingToLookAt(messages.d9_empty())
    if not isinstance(value, list):
        yield messages.d9_no_list()
        return ""
    for number, entry in enumerate(value, start=1):
        fields: Mapping[object, object] = entry if isinstance(entry, dict) else {}
        if set(fields) != {"routine", "recorded"}:
            yield messages.d9_other_form(number, [str(key) for key in fields])
        elif not all(isinstance(fields[key], str) and str(fields[key]).strip() for key in fields):
            yield messages.d9_no_text(number)
    return messages.d9_looked_at(len(value))


def d10(project: Project) -> Counted:
    """`note_trailer`: a key git takes for a trailer, and one that a commit of the history carries."""
    own(project)
    value = as_written(project).get("note_trailer")
    if value is None or value == "":
        raise NothingToLookAt(messages.d10_empty())
    if not isinstance(value, str) or not TRAILER.fullmatch(value):
        yield messages.d10_no_key(value)
        return ""
    shown = project.git("log", f"--format=%(trailers:key={value},valueonly,separator=%x1f)%x1e")
    carrying = [entry for entry in shown.split("\x1e") if entry.strip()]
    if not carrying:
        yield messages.d10_no_commit(value)
    return messages.d10_looked_at(len(carrying))


# ---------------------------------------------------------------- CI and the dial `accepted`


def d11(project: Project) -> Iterator[Seen]:
    """Read as text: a file that names the scan is taken to run it."""
    named(project)
    ci = ci_files(project)
    if not ci:
        yield messages.d11_no_ci()
    elif not scan_calls(project):
        yield messages.d11_no_call(sorted(ci))


def d12(project: Project) -> Counted:
    """The entries are judged whatever the module's other settings hold, since a run reads them so too."""
    value = diagnose_accepted.held(as_written(project))
    if value is None:
        raise NothingToLookAt(messages.d12_no_entry())
    found = diagnose_accepted.read(value, SCENARIOS.scenarios)
    yield from (thing for thing in found if isinstance(thing, Seen))
    return messages.d12_looked_at(len(value)) if isinstance(value, list) else ""


CHECKS = (
    Check("D1", "what the module's own scan says", d1),
    Check("D2", "what a session is told at its start", d2),
    Check("D3", "the hook before a write refuses a record with no stakes", d3),
    Check("D4", "whether the hook before a write blocks", d4),
    Check("D5", "documents that carry stakes and a decider where no record policy governs", d5),
    Check("D6", "each record policy governs decision records", d6),
    Check("D7", "each pattern of a record policy's territory reaches a document", d7),
    Check("D8", "the form of `deciders`", d8),
    Check("D9", "the form of `boundary_examples`", d9),
    Check("D10", "`note_trailer` is a trailer that commits carry", d10),
    Check("D11", "CI runs the scan", d11),
    Check("D12", "each entry of `accepted` names a wrong end of a scenario", d12),
)
