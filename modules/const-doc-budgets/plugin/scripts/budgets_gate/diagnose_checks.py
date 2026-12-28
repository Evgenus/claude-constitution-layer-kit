"""The checks of the module's setup, D1 to D14: settings that the module takes and that do not do what they
say, and facts of the project that the module's rules meet. They call no model and know no other module.
What the module's scan and report already say is passed on first; a check of its own looks only at what
they leave unsaid."""

from __future__ import annotations

import json
import os
import re
from collections import Counter, defaultdict
from collections.abc import Iterator, Sequence

from constitution_layer_kit.diagnose import accepted, ci, claude
from constitution_layer_kit.diagnose.model import Check, CouldNotRun, Counted, NothingToLookAt, Ran, Seen
from constitution_layer_kit.diagnose.project import Project
from constitution_layer_kit.diagnose.stream import mapping
from constitution_layer_kit.messages import escaped
from constitution_layer_kit.model import Severity

from . import messages
from .diagnose_reads import (
    RELAYS,
    SCAN,
    SESSION_START,
    STARTED,
    by_window,
    ceilings,
    documents,
    holding,
    lifted,
    overs,
    own,
)
from .diagnose_scenarios import SCENARIOS
from .model import WINDOW_DAYS, Level, characters

FOLDERS = 8  # how many folders D5 names
MEASURED_NONE = ": 0 document(s) measured "  # in its count line where no ceiling holds a document
PLATFORM = claude.Reader()

# ---------------------------------------------------------------- what the module itself says


def _scan(project: Project) -> Ran:
    return project.script(SCAN, "--scan")


def d1(project: Project) -> Iterator[Seen]:
    ran = _scan(project)
    fixes = [line.partition("fix: ")[2] for line in ran.lines if line.startswith("  fix: ")]
    last = ran.lines[-1] if ran.lines else ""
    if ran.code == 1:
        means = messages.d1_stops()
    elif ran.code == 2:
        means = messages.d1_red()
    elif " 0 documents examined" in last or MEASURED_NONE in last:
        means = messages.d1_measures_nothing()
    elif any(over.note for over in overs(ran.lines)):
        means = messages.d1_notes()
    else:
        means = messages.d1_passes()
    yield messages.d1_scan(ran.lines, means, fixes[0] if len(fixes) == 1 else None)


def d2(project: Project) -> Counted:
    event = {"hook_event_name": "SessionStart", "source": "startup", "cwd": str(project.copy)}
    ran = project.script(SESSION_START, stdin=json.dumps({**event, "session_id": "diagnose"}))
    if ran.code != 0:
        yield messages.d2_start_breaks(ran.lines)
    elif ran.lines:
        yield messages.d2_start_line(ran.lines)
    return messages.d2_looked_at(bool(ran.lines))


def d3(project: Project) -> Iterator[Seen]:
    if not any(ceiling.level is Level.WARNING for ceiling in ceilings(project)):
        raise NothingToLookAt(messages.d0_none_at_warning())
    ran = _scan(project)
    if ran.code == 1:
        raise CouldNotRun(messages.d0_refused())
    by_ceiling: dict[str, list[str]] = defaultdict(list)
    for over in overs(ran.lines):
        if over.note:
            by_ceiling[over.name].append(messages.d3_over(over.path, over.length, over.max))
    for name, found in by_ceiling.items():
        yield messages.d3_at_warning(name, found)


# ---------------------------------------------------------------- the ceilings and their data


def d4(project: Project) -> Counted:
    """A ceiling at warning that the history would let block today: the report over its window holds 30 days
    or more of data."""
    young = [ceiling for ceiling in ceilings(project) if ceiling.level is Level.WARNING]
    if not young:
        raise NothingToLookAt(messages.d0_none_at_warning())
    data = by_window(project, young, to_its_end=False)
    for ceiling in young:
        held = data.get(ceiling.name)
        if held is not None and held.days >= WINDOW_DAYS:
            yield messages.d4_ready(ceiling, held.first, held.last, held.thumb)
    return messages.d4_looked_at(len(young))


def d5(project: Project) -> Iterator[Seen]:
    found = ceilings(project)
    paths = documents(project)
    held = holding(project.matcher, found, paths)
    folders = Counter(_folder(path) for path in paths)
    left = Counter(_folder(path) for path in paths if path not in held)
    if left:
        named = [(name, count, folders[name]) for name, count in left.most_common(FOLDERS)]
        yield messages.d5_under_none(left.total(), len(paths), named, len(left) - len(named))


def _folder(path: str) -> str:
    return os.path.dirname(path)


def d6(project: Project) -> Counted:
    """Each pattern of a ceiling that takes files in, and whether it reaches a Markdown file git lists."""
    found = ceilings(project)
    paths = documents(project)
    count = 0
    for ceiling in found:
        for pattern in ceiling.paths:
            if pattern.startswith("!"):
                continue
            count += 1
            if not project.match([pattern], paths):
                yield messages.d6_reaches_nothing(
                    ceiling.name, pattern, _closer(project, ceiling.name, pattern, paths)
                )
    return messages.d6_looked_at(count)


def _closer(project: Project, name: str, pattern: str, paths: list[str]) -> str | None:
    """The fix where the pattern reaches a file without a leading `./`, or in another letter case, or with
    both changes."""
    plain = pattern.removeprefix("./")
    if plain != pattern and project.match([plain], paths):
        return messages.d6_write_it_as(name, plain)
    lowered = {path.lower(): path for path in paths}
    hit = sorted(project.match([plain.lower()], list(lowered)))
    return messages.d6_write_the_case(name, lowered[hit[0]], plain != pattern) if hit else None


def d7(project: Project) -> Counted:
    """The number against the rule of thumb of the report over the ceiling's own window, its first day to its
    last. The report counts every document, the ones a departure lifts too, so a lower number may be meant
    where a departure names the ceiling: no edit is offered there."""
    found = own(project)
    if not found.ceilings:
        raise NothingToLookAt(messages.d0_no_ceiling())
    data = by_window(project, found.ceilings)
    named = {name for departure in found.departures for name in departure.allow}
    for ceiling in found.ceilings:
        held = data.get(ceiling.name)
        if held is not None and held.thumb != ceiling.max:
            yield messages.d7_other_number(
                ceiling, held.longest, held.path, held.thumb, held.first, held.last, ceiling.name in named
            )
    return messages.d7_looked_at(len(found.ceilings))


def d8(project: Project) -> Counted:
    """A ceiling that blocks on fewer than 30 days of data: the gate takes the window as declared. Where the
    history since the window's first day now holds 30 days, a newer window with its number is the fix."""
    blocking = [ceiling for ceiling in ceilings(project) if ceiling.level is Level.ERROR]
    if not blocking:
        raise NothingToLookAt(messages.d8_none_at_error())
    data = by_window(project, blocking)
    short = [each for each in blocking if each.name not in data or data[each.name].days < WINDOW_DAYS]
    since = by_window(project, short, to_its_end=False)
    for ceiling in short:
        held, now = data.get(ceiling.name), since.get(ceiling.name)
        newer = (now.first, now.last, now.thumb) if now and now.days >= WINDOW_DAYS else None
        if held is None:
            yield messages.d8_no_data(ceiling, newer)
        else:
            yield messages.d8_short_data(ceiling, held.first, held.last, newer)
    return messages.d8_looked_at(len(blocking))


# ---------------------------------------------------------------- the hook after a write


def d9(project: Project) -> Iterator[Seen]:
    """The hook in a copy, on a document over its ceiling: one that it holds and no departure lifts, made
    longer by one character more than its room. It must say so after the write, as the level and the
    severity ask."""
    PLATFORM.hooks_run(project)
    found = own(project)
    if not found.ceilings:
        raise NothingToLookAt(messages.d0_no_ceiling())
    paths = documents(project)
    held = holding(project.matcher, found.ceilings, paths)
    lifts = lifted(project.matcher, found.departures, sorted(held))
    tracked = [
        path
        for path in sorted(held)
        if held[path].name not in lifts.get(path, {}) and path in project.tracked
    ]
    if not tracked:
        raise NothingToLookAt(messages.d9_no_document())
    plain = [path for path in tracked if not (whole := project.copy / path).is_symlink() and whole.is_file()]
    if not plain:
        raise CouldNotRun(messages.d9_no_plain_file(min(tracked)))
    path = min(plain, key=lambda each: (len(each), each))
    ceiling = held[path]
    file = project.copy / path
    before = file.read_bytes()
    text = before.decode("utf-8", "replace")
    longer = text + "x" * (ceiling.max - characters(text) + 1)
    event = {
        "hook_event_name": "PostToolUse",
        "tool_name": "Write",
        "tool_input": {"file_path": str(file), "content": longer},
        "cwd": str(project.copy),
        "session_id": "diagnose",
        "transcript_path": "",
    }
    try:
        file.write_text(longer, encoding="utf-8")
        ran = project.script(SCAN, stdin=json.dumps(event))
    finally:
        file.write_bytes(before)
    said, context = "\n".join(ran.lines), _context(ran.lines)
    warns = project.dials is not None and project.dials.severity is Severity.WARN
    if ceiling.level is Level.WARNING:
        told = ran.code == 0 and f"note: {escaped(path)}: " in context
    elif warns:
        told = ran.code == 0 and f"RED: {escaped(path)}: " in context
    else:
        told = ran.code == 2 and f"RED: {escaped(path)}: " in said
    if ran.code == 1:
        yield messages.d9_hook_breaks(ran.lines[0] if ran.lines else "")
    elif not told:
        yield messages.d9_hook_is_silent(path, ceiling.name, ceiling.level.value, ran.code, ran.lines[:1])


def _context(lines: Sequence[str]) -> str:
    """What the hook hands to the model by its JSON. Plain text at exit 0 never reaches a session."""
    found = []
    for line in lines:
        try:
            held = mapping(mapping(json.loads(line)).get("hookSpecificOutput")).get("additionalContext")
        except (ValueError, RecursionError):
            continue
        found.append(held if isinstance(held, str) else "")
    return "\n".join(found)


def d10(project: Project) -> Iterator[Seen]:
    own(project)
    if project.dials is not None and project.dials.severity is Severity.WARN:
        yield messages.d10_warns()


def d11(project: Project) -> Iterator[Seen]:
    """Read as text: a line that starts the scan is taken to run it. The history report is no scan, so a line
    with `--since` is none."""
    held = (
        line for name in STARTED for lines in ci.calls(project, name, "--scan").values() for line in lines
    )
    if any("--since" not in line for line in held):
        return
    files = [path for path in project.tracked if re.fullmatch(ci.CI, path)]
    yield messages.d11_no_call(files) if files else messages.d11_no_ci()


# ---------------------------------------------------------------- the departures and what hides a document


def d12(project: Project) -> Counted:
    """A departure that lifts a document at or under its ceiling: it lifts the ceiling for the whole document,
    so a growth of it is never measured. One that lifts nothing at all is N3 of the scan, which D1 relays."""
    found = own(project)
    if not found.departures:
        raise NothingToLookAt(messages.d12_no_departure())
    paths = documents(project)
    held = holding(project.matcher, found.ceilings, paths)
    for index, departure in enumerate(found.departures, 1):
        under = []
        for path in sorted(project.match(departure.paths, sorted(held))):
            ceiling = held[path]
            length = characters(project.text(path) or "")
            if ceiling.name in departure.allow and length <= ceiling.max:
                under.append(messages.d12_under(path, length, ceiling.name, ceiling.max))
        if under:
            yield messages.d12_not_needed(index, list(departure.paths), under)
    return messages.d12_looked_at(len(found.departures))


def d13(project: Project) -> Iterator[Seen]:
    """A negated pattern of a ceiling that leaves a document under no ceiling at all."""
    found = ceilings(project)
    negated = [ceiling for ceiling in found if any(pattern.startswith("!") for pattern in ceiling.paths)]
    if not negated:
        raise NothingToLookAt(messages.d13_no_negation())
    paths = documents(project)
    held = holding(project.matcher, found, paths)
    for ceiling in negated:
        wanted = [pattern for pattern in ceiling.paths if not pattern.startswith("!")]
        out = project.match(wanted, paths) - project.match(list(ceiling.paths), paths)
        hidden = sorted(path for path in out if path not in held)
        if hidden:
            yield messages.d13_hidden(ceiling.name, hidden)


CHECKS = (
    Check("D1", "what the module's own scan says", d1),
    Check("D2", "what a session is told at its start", d2),
    Check("D3", "the documents over a ceiling at warning", d3),
    Check("D4", "the ceilings at warning that could block now", d4),
    Check("D5", "which documents no ceiling holds", d5),
    Check("D6", "each pattern of a ceiling reaches a document", d6),
    Check("D7", "each number is the one the report gives", d7),
    Check("D8", "each ceiling at error has 30 days of data", d8),
    Check("D9", "the hook after a write reports a document over its ceiling", d9),
    Check("D10", "whether the hook after a write blocks", d10),
    Check("D11", "CI runs the scan", d11),
    Check("D12", "each departure lifts a document over its ceiling", d12),
    Check("D13", "no negated pattern leaves a document under no ceiling", d13),
    accepted.check("D14", SCENARIOS.scenarios, RELAYS, messages.d0_without()),
)
