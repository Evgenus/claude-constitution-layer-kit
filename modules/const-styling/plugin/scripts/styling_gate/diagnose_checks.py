"""The checks of the module's setup, D1 to D9: settings that the module takes and that do not do what they
say, and facts of the project that the module's rules meet. They call no model and know no other module.
What the module's scan already says is passed on first: a list that reaches nothing, a guide not found, a
stale departure. A check of its own looks only at what the scan leaves unsaid."""

from __future__ import annotations

import json
import re
from collections.abc import Iterator, Sequence

import yaml
from constitution_layer_kit.diagnose.model import Check, Counted, NothingToLookAt, Ran, Seen
from constitution_layer_kit.diagnose.project import Project

from . import diagnose_accepted, messages
from .diagnose_platform import hooks_run
from .diagnose_reads import (
    POINTER,
    SCAN,
    as_written,
    ci_files,
    documents,
    listed,
    own,
    reach,
    scan_calls,
    traces,
)
from .diagnose_scenarios import SCENARIOS
from .model import Signature

EXAMINED_NONE = " 0 document(s) examined"  # in the scan's count line where no document is covered
SKIPPED = ": 0 documents examined — "  # in the shared skip, where the scan finds no dials file
POINTED = "const-styling (advisory): "  # how the pointer line opens
TITLED = re.compile(r"style guide\b", re.I)  # a title that the skill takes for the guide's
FRONT_TITLE = re.compile(r"\A---\n(?:(?!---\n).*\n)*?title:[ \t]*(.*)\n(?:(?!---\n).*\n)*?---\n")
FIRST_HEADING = re.compile(r"^ {0,3}#[ \t]+(.+?)[ \t]*#*[ \t]*$", re.M)

# ---------------------------------------------------------------- what the module itself says


def _scan(project: Project) -> Ran:
    return project.script(SCAN, "--scan")


def d1(project: Project) -> Iterator[Seen]:
    ran = _scan(project)
    fixes = [line.partition("fix: ")[2] for line in ran.lines if line.startswith("  fix: ")]
    said = "\n".join(ran.lines)
    if ran.code == 1:
        means = messages.d1_stops()
    elif ran.code == 2:
        means = messages.d1_red()
    elif EXAMINED_NONE in said or SKIPPED in said:
        means = messages.d1_examines_nothing()
    elif any(line.startswith("note: ") for line in ran.lines):
        means = messages.d1_notes()
    else:
        means = messages.d1_passes()
    yield messages.d1_scan(ran.lines, means, fixes[0] if len(fixes) == 1 else None)


# ---------------------------------------------------------------- the patterns of the dials


def _lists(project: Project) -> Iterator[tuple[str, Sequence[str], list[str]]]:
    """Each list of patterns, by its name in a text, with the files it is matched over: `territories` over
    the Markdown files git lists, `guides` over every file git lists, and a departure's `paths` over the
    documents the scan covers."""
    found = own(project)
    paths = documents(project)
    written = as_written(project)
    if "territories" in written:
        yield messages.d0_territories(), found.territories, paths
    if found.guides:
        yield messages.d0_guides(), found.guides, listed(project)
    covered = reach(project.matcher, found, paths).covered
    for number, departure in enumerate(found.departures, 1):
        yield messages.d0_departure(number), departure.paths, list(covered)


def d2(project: Project) -> Counted:
    """A pattern that takes files in and reaches none, where another of its list does. A whole list that
    reaches nothing is the scan's own Y13, Y14 or N2, which D1 passes on."""
    count = 0
    for name, patterns, paths in _lists(project):
        taking = [pattern for pattern in patterns if not pattern.startswith("!")]
        count += len(taking)
        if not project.match(list(patterns), paths):
            continue
        for pattern in taking:
            if not project.match([pattern], paths):
                yield messages.d2_reaches_nothing(name, pattern, _closer(project, name, pattern, paths))
    return messages.d2_looked_at(count)


def _closer(project: Project, name: str, pattern: str, paths: list[str]) -> str | None:
    """The fix where the pattern reaches a file without a leading `./`, or in another letter case."""
    plain = pattern.removeprefix("./")
    if plain != pattern and project.match([plain], paths):
        return messages.d2_write_it_as(name, pattern, plain)
    lowered = {path.lower(): path for path in paths}
    hit = sorted(project.match([plain.lower()], list(lowered)))
    return messages.d2_write_the_case(name, pattern, lowered[hit[0]]) if hit else None


def d3(project: Project) -> Counted:
    """A negated pattern of `territories`, `guides` or a departure's `paths` that takes nothing out of what
    the others reach, or more than half of it. A list that reaches nothing at all is the scan's own Y13, Y14
    or N2, which D1 passes on."""
    count = 0
    for name, patterns, paths in _lists(project):
        dead = not project.match(list(patterns), paths)
        for at, pattern in enumerate(patterns):
            if not pattern.startswith("!"):
                continue
            count += 1
            if dead:
                continue
            rest = [*patterns[:at], *patterns[at + 1 :]]
            without = project.match(rest, paths)
            taken = sorted(without - project.match(list(patterns), paths))
            if not taken:
                yield messages.d3_takes_nothing(name, pattern)
            elif len(taken) * 2 > len(without):
                yield messages.d3_takes_most(name, pattern, taken, len(without))
    if not count:
        raise NothingToLookAt(messages.d3_no_negation())
    return messages.d3_looked_at(count)


# ---------------------------------------------------------------- the departures and the guides


def d4(project: Project) -> Counted:
    """A departure whose documents are every one the scan covers: it withdraws its signatures whole, which
    a project that amends a default of its guide does on purpose (limit 9 of the module's document)."""
    found = own(project)
    if not found.departures:
        raise NothingToLookAt(messages.d0_no_departure())
    covered = reach(project.matcher, found, documents(project))
    for number, departure in enumerate(found.departures, 1):
        if len(covered.covered) > 1 and covered.allowed[number] == covered.covered:
            yield messages.d4_over_every(number, departure, len(covered.covered))
    return messages.d4_looked_at(len(found.departures))


def title(text: str) -> str:
    """A document's title: its envelope's `title`, else its first heading of level one."""
    if held := FRONT_TITLE.match(text):
        try:
            value = yaml.safe_load(held[1])
        except yaml.YAMLError:
            value = held[1]
        return str(value).strip() if value is not None else ""
    heading = FIRST_HEADING.search(text)
    return heading[1].strip() if heading else ""


def d5(project: Project) -> Counted:
    """A document titled as a style guide that the dial `guides` does not name. Where the dial is absent the
    skill looks for such a title, and two of them leave it to choose."""
    found = own(project)
    paths = documents(project)
    titled = [path for path in paths if TITLED.match(title(project.text(path) or ""))]
    if not found.guides:
        if len(titled) == 1:
            yield messages.d5_found_by_title(titled[0])
        elif len(titled) > 1:
            yield messages.d5_two_by_title(titled)
        return messages.d5_looked_at(len(paths))
    named = project.match(list(found.guides), listed(project))
    others = [path for path in titled if path not in named]
    if others:
        yield messages.d5_not_named(others, sorted(named))
    return messages.d5_looked_at(len(paths))


def d6(project: Project) -> Counted:
    """A signature that a departure allows and no document of it carries: a new trace of that signature
    there passes the scan with no word. A departure that reaches no document is N2, which D1 passes on."""
    found = own(project)
    if not found.departures:
        raise NothingToLookAt(messages.d0_no_departure())
    reached = reach(project.matcher, found, documents(project))
    carried: dict[str, list[Signature]] = {}
    for number, departure in enumerate(found.departures, 1):
        held = reached.allowed[number]
        if not held:
            continue
        for path in held:
            if path not in carried:
                carried[path] = traces(project.text(path) or "")
        unneeded = [sig for sig in departure.allow if not any(sig in carried[path] for path in held)]
        if len(unneeded) == len(departure.allow):
            yield messages.d6_none_needed(number, departure, len(held))
        elif unneeded:
            yield messages.d6_not_needed(number, departure, unneeded, len(held))
    return messages.d6_looked_at(len(found.departures))


# ---------------------------------------------------------------- what runs the scan and names the skill


def d7(project: Project) -> Iterator[Seen]:
    """Read as text: a file that names the scan is taken to run it."""
    ci = ci_files(project)
    if not ci:
        yield messages.d7_no_ci()
    elif not scan_calls(project):
        yield messages.d7_no_call(sorted(ci))


def d8(project: Project) -> Iterator[Seen]:
    """The pointer hook in a copy, at a session's start and at a subagent's: the one carrier that names the
    skill before a write."""
    hooks_run(project)
    event = {"hook_event_name": "SessionStart", "source": "startup", "cwd": str(project.copy)}
    started = project.script(POINTER, stdin=json.dumps({**event, "session_id": "diagnose"}))
    if started.code != 0 or len(started.lines) != 1 or not started.lines[0].startswith(POINTED):
        yield messages.d8_start_breaks(started.code, started.lines)
        return
    line = started.lines[0]
    sub = project.script(POINTER, "--subagent", stdin="{}")
    context = _context(sub.lines[0]) if sub.code == 0 and len(sub.lines) == 1 else None
    if context != line:
        yield messages.d8_subagent_breaks(sub.code, sub.lines)
        yield messages.d8_pointer_sessions(line)
        return
    yield messages.d8_pointer(line)


def _context(printed: str) -> str | None:
    try:
        held = json.loads(printed)
    except ValueError:
        return None
    given = held.get("hookSpecificOutput") if isinstance(held, dict) else None
    context = given.get("additionalContext") if isinstance(given, dict) else None
    return context if isinstance(context, str) else None


def d9(project: Project) -> Counted:
    """The entries are judged whatever the module's other settings hold, since a run reads them so too."""
    value = diagnose_accepted.held(as_written(project))
    if value is None:
        raise NothingToLookAt(messages.d9_no_entry())
    found = diagnose_accepted.read(value, SCENARIOS.scenarios)
    yield from (thing for thing in found if isinstance(thing, Seen))
    return messages.d9_looked_at(len(value)) if isinstance(value, list) else ""


CHECKS = (
    Check("D1", "what the module's own scan says", d1),
    Check("D2", "each pattern of a list reaches a file", d2),
    Check("D3", "each negated pattern takes some files out, and not most", d3),
    Check("D4", "no departure stands over every document", d4),
    Check("D5", "every style guide is named in `guides`", d5),
    Check("D6", "each signature a departure allows is carried there", d6),
    Check("D7", "CI runs the scan", d7),
    Check("D8", "each session and subagent is told to load the skill", d8),
    Check("D9", "each entry of `accepted` names a wrong end of a scenario", d9),
)
