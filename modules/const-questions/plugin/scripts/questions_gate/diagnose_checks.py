"""The checks of the module's setup, D1 to D14: settings that the module takes and that do not do what they
say, and facts of the project that the module's rules meet. They call no model and know no other module.
What the module's scan already says is passed on first; a check of its own looks only at what it leaves
unsaid."""

from __future__ import annotations

import json
import os
import re
from collections import Counter
from collections.abc import Iterator, Mapping, Sequence

import yaml
from constitution_layer_kit.diagnose.model import Check, CouldNotRun, Counted, NothingToLookAt, Ran, Seen
from constitution_layer_kit.diagnose.project import Project
from constitution_layer_kit.model import Severity

from . import checks, diagnose_accepted, messages
from .diagnose_platform import hooks_run
from .diagnose_reads import SCAN, as_written, ci_files, covered, documents, own, scan_calls
from .diagnose_scenarios import SCENARIOS
from .model import DEFAULT_MARKERS

FOLDERS = 8  # how many folders D7 names
SHOWN_LINES = 3  # how many lines of the documents a check shows as its evidence
NEARLY_ALL = 0.5  # a negated pattern that takes out more than this share of the covered documents
# A sign that a marker was written as a pattern of some kind, which the gate reads as plain text.
# Only signs that plain text seldom holds count: an escape, `.*` or `.+`, a group that opens with `(?`, a
# class of one letter or digit to another, an anchor, a pattern between slashes, and a `|` between words.
PATTERN = re.compile(r"\\[bBdDsSwW.]|\.[*+]|\(\?|\[[A-Za-z0-9]-[A-Za-z0-9]\]|^\^|\$$|^/.+/$|(?<=\w)\|(?=\w)")


# ---------------------------------------------------------------- what the module itself says


def _scan(project: Project) -> Ran:
    return project.script(SCAN, "--scan")


def d1(project: Project) -> Iterator[Seen]:
    ran = _scan(project)
    fixes = [line.partition("fix: ")[2] for line in ran.lines if line.startswith("  fix: ")]
    last = ran.lines[-2] if ran.code == 2 and len(ran.lines) > 1 else (ran.lines[-1] if ran.lines else "")
    if ran.code == 1:
        means = messages.d1_stops()
    elif ran.code == 2:
        means = messages.d1_red()
    elif " 0 documents examined" in last or ": 0 document(s) examined " in last:
        means = messages.d1_examines_nothing()
    else:
        means = messages.d1_passes()
    yield messages.d1_scan(ran.lines, means, fixes[0] if len(fixes) == 1 else None)


# ---------------------------------------------------------------- the markers


def _marker_lines(project: Project, markers: Sequence[str], paths: Sequence[str]) -> list[str]:
    """The lines of these documents that carry one of the markers outside code, as the gate reads them."""
    found = []
    for path in paths:
        for hit in checks.examine(project.text(path) or "", list(markers)):
            found.append(messages.d0_line(path, hit.line, hit.text))
    return found


def _covered(project: Project) -> tuple[list[str], set[str]]:
    paths = documents(project)
    return paths, covered(project, own(project).territories, paths)


def d2(project: Project) -> Counted:
    """A `markers` that leaves out a default: the gate no longer looks for it."""
    written = as_written(project)
    if "markers" not in written:
        raise NothingToLookAt(messages.d2_defaults())
    markers = own(project).markers
    left = [marker for marker in DEFAULT_MARKERS if marker not in markers]
    if left:
        _, held = _covered(project)
        yield messages.d2_left_out(left, _marker_lines(project, left, sorted(held)))
    return messages.d0_markers(len(markers))


def d3(project: Project) -> Counted:
    """A marker in another letter case: the match is case-sensitive, so it finds only the case written. A
    default in another case is a finding; another marker is told where its capitals alone stand in a covered
    document. A word in small letters is a word of prose, so it is never looked for."""
    markers = own(project).markers
    _, held = _covered(project)
    paths = sorted(held)
    for marker in markers:
        forms = {marker.upper()} - set(markers)
        default = next(
            (each for each in DEFAULT_MARKERS if each.casefold() == marker.casefold() and each != marker),
            None,
        )
        standing = [form for form in sorted(forms) if _marker_lines(project, [form], paths)]
        if default is not None and default not in markers:
            yield messages.d3_default_case(marker, default, _marker_lines(project, [default], paths))
        elif standing and not _marker_lines(project, [marker], paths):
            yield messages.d3_other_case(marker, standing[0], _marker_lines(project, [standing[0]], paths))
    return messages.d0_markers(len(markers))


def d4(project: Project) -> Counted:
    """A marker written as a pattern: the gate reads each text as it is written, sign for sign."""
    markers = own(project).markers
    _, held = _covered(project)
    for marker in markers:
        if PATTERN.search(marker):
            parts = [part.strip() for part in marker.split("|")] if "|" in marker else []
            plain = [part for part in parts if part and not PATTERN.search(part)]
            found = _marker_lines(project, [marker], sorted(held))
            yield messages.d4_pattern(marker, plain, bool(found))
    return messages.d0_markers(len(markers))


# ---------------------------------------------------------------- the territories


def d5(project: Project) -> Counted:
    """A pattern of `territories` that reaches no file, beside one that does. A whole list that reaches none
    is Q2 of the scan, which D1 passes on."""
    if "territories" not in as_written(project):
        raise NothingToLookAt(messages.d0_default_territories())
    patterns = own(project).territories
    paths = documents(project)
    wanted = [pattern for pattern in patterns if not pattern.startswith("!")]
    live = [pattern for pattern in wanted if project.match([pattern], paths)]
    if live:
        for pattern in wanted:
            if pattern not in live:
                yield messages.d5_reaches_nothing(pattern, _closer(project, pattern, paths))
    return messages.d5_looked_at(len(wanted))


def _closer(project: Project, pattern: str, paths: list[str]) -> str | None:
    """The fix where the pattern reaches a file without a leading `./`, or in another letter case."""
    plain = pattern.removeprefix("./")
    if plain != pattern and project.match([plain], paths):
        return messages.d5_write_it_as(pattern, plain)
    lowered = {path.lower(): path for path in paths}
    hit = sorted(project.match([plain.lower()], list(lowered)))
    return messages.d5_write_the_case(pattern, lowered[hit[0]]) if hit else None


def d6(project: Project) -> Counted:
    """Each negated pattern of `territories`: what it takes out of the covered documents."""
    patterns = own(project).territories
    negated = [pattern for pattern in patterns if pattern.startswith("!")]
    if not negated:
        raise NothingToLookAt(messages.d6_no_negated())
    paths = documents(project)
    held = project.match(list(patterns), paths)
    for pattern in negated:
        without = [each for each in patterns if each != pattern]
        out = sorted(project.match(without, paths) - held) if without else []
        if not out:
            yield messages.d6_takes_nothing(pattern)
        elif len(out) > NEARLY_ALL * len(held | set(out)):
            yield messages.d6_nearly_all(pattern, out, len(held | set(out)))
        elif any(sign in pattern for sign in "*?["):
            yield messages.d6_by_a_wildcard(pattern, out)
    return messages.d6_looked_at(len(negated))


def d7(project: Project) -> Iterator[Seen]:
    paths, held = _covered(project)
    left = [path for path in paths if path not in held]
    if left:
        folders = Counter(os.path.dirname(path) for path in paths)
        counted = Counter(os.path.dirname(path) for path in left)
        named = [(name, count, folders[name]) for name, count in counted.most_common(FOLDERS)]
        yield messages.d7_not_covered(len(left), len(paths), named, len(counted) - len(named))


# ---------------------------------------------------------------- the hook before a write


def d8(project: Project) -> Iterator[Seen]:
    own(project)
    if project.dials is not None and project.dials.severity is Severity.WARN:
        green = _scan(project).code == 0
        yield messages.d8_warns(green)


def d9(project: Project) -> Iterator[Seen]:
    """The hook in a copy, on a covered document that a write gives a marker: it must refuse the write, or
    report it under `warn`. The file itself is not changed, as Claude Code changes none before its hook."""
    hooks_run(project)
    dials = own(project)
    _, held = _covered(project)
    tracked = [path for path in sorted(held) if path in project.tracked]
    if not tracked:
        raise NothingToLookAt(messages.d9_no_document())
    path = min(tracked, key=lambda each: (len(each), each))
    file = project.copy / path
    if file.is_symlink() or not file.is_file():
        raise CouldNotRun(messages.d9_no_plain_file(path))
    marker = dials.markers[0]
    line = f"{marker} who decides this"
    text = file.read_text(encoding="utf-8", errors="replace").rstrip("\n") + f"\n\n{line}\n"
    if not checks.examine(text, [marker]):
        raise CouldNotRun(messages.d9_no_line(marker))
    event = {
        "hook_event_name": "PreToolUse",
        "tool_name": "Write",
        "tool_input": {"file_path": str(file), "content": text},
        "cwd": str(project.copy),
        "session_id": "diagnose",
        "transcript_path": "",
    }
    ran = project.script(SCAN, stdin=json.dumps(event))
    said = "\n".join(ran.lines)
    warns = project.dials is not None and project.dials.severity is Severity.WARN
    if warns:
        told = ran.code == 0 and f"RED: {path}:" in said and "additionalContext" in said
    else:
        told = ran.code == 2 and f"RED: {path}:" in said
    if ran.code == 1:
        yield messages.d9_hook_breaks(ran.lines[0] if ran.lines else "")
    elif not told:
        yield messages.d9_hook_is_silent(path, marker, ran.code, ran.lines[:1])


def d10(project: Project) -> Iterator[Seen]:
    """Read as text: a file that names the scan is taken to run it."""
    ci = ci_files(project)
    if not ci:
        yield messages.d10_no_ci()
    elif not scan_calls(project):
        yield messages.d10_no_call(sorted(ci))


# ---------------------------------------------------------------- the dials the skill reads

PREFERENCE_KEYS = ("decider", "ask", "decide", "pick")
PICKS = ("tool", "letter")
EXAMPLE_KEYS = ("ask", "decide")


def _texts(value: object) -> bool:
    return isinstance(value, list) and all(isinstance(each, str) and each.strip() for each in value)


def d11(project: Project) -> Counted:
    """The entries of `preferences`, as the skill reads them: a decider, the topics put to them, the topics
    decided for them, and how they take a pick."""
    value = as_written(project).get("preferences")
    if value is None or value == []:
        raise NothingToLookAt(messages.d11_none())
    if not isinstance(value, list):
        yield messages.d11_no_list()
        return ""
    seen: dict[str, int] = {}
    for number, entry in enumerate(value, start=1):
        if not isinstance(entry, dict):
            yield messages.d11_no_mapping(number)
            continue
        other = [str(key) for key in entry if key not in PREFERENCE_KEYS]
        if other:
            yield messages.d11_other_keys(number, other)
        decider = entry.get("decider")
        if not isinstance(decider, str) or not decider.strip():
            yield messages.d11_no_decider(number)
        elif seen.setdefault(decider.strip().casefold(), number) != number:
            yield messages.d11_twice(number, seen[decider.strip().casefold()], decider)
        for key in ("ask", "decide"):
            if key in entry and not _texts(entry[key]):
                yield messages.d11_no_topics(number, key)
        both = set(_listed(entry.get("ask"))) & set(_listed(entry.get("decide")))
        if both:
            yield messages.d11_both(number, sorted(both))
        if "pick" in entry and entry["pick"] not in PICKS:
            yield messages.d11_pick(number, entry["pick"])
    return messages.d0_entries(len(value))


def _listed(value: object) -> list[str]:
    return (
        [each.strip().casefold() for each in value if isinstance(each, str)]
        if isinstance(value, list)
        else []
    )


def d12(project: Project) -> Counted:
    """The entries of `boundary_examples`, as the skill reads them: each a pair of a call to ask about and a
    call to make and note."""
    value = as_written(project).get("boundary_examples")
    if value is None or value == []:
        raise NothingToLookAt(messages.d12_none())
    if not isinstance(value, list):
        yield messages.d12_no_list()
        return ""
    for number, entry in enumerate(value, start=1):
        if not isinstance(entry, dict) or set(map(str, entry)) != set(EXAMPLE_KEYS):
            keys = [str(key) for key in entry] if isinstance(entry, dict) else []
            yield messages.d12_other_form(number, keys)
            continue
        empty = [key for key in EXAMPLE_KEYS if not isinstance(entry[key], str) or not entry[key].strip()]
        if empty:
            yield messages.d12_no_text(number, empty)
    return messages.d0_entries(len(value))


# ---------------------------------------------------------------- the behaviours the project accepts


def d13(project: Project) -> Counted:
    """The entries are judged whatever the module's other settings hold, since a run reads them so too."""
    value = diagnose_accepted.held(as_written(project))
    if value is None:
        raise NothingToLookAt(messages.d13_no_entry())
    found = diagnose_accepted.read(value, SCENARIOS.scenarios)
    yield from (thing for thing in found if isinstance(thing, Seen))
    return messages.d13_looked_at(len(value)) if isinstance(value, list) else ""


# ---------------------------------------------------------------- the name of the module's block

CLOSE = 2  # the most letters by which a key may differ from the module's name and still be a misspelling


def d14(project: Project) -> Counted:
    """A block of the dials file whose name is this module's, misspelt: no module reads it, and this one
    runs on its defaults. Only the names of the top-level keys are read, nothing beneath them."""
    text = project.text(project.gate.dials_file)
    if text is None:
        raise NothingToLookAt(messages.d0_no_dials())
    try:
        held: object = yaml.safe_load(text)
    except (yaml.YAMLError, RecursionError) as exc:
        raise CouldNotRun(messages.d0_refused()) from exc
    if not isinstance(held, Mapping):
        raise CouldNotRun(messages.d0_refused())
    name = project.gate.namespace
    keys = [str(key) for key in held]
    for key in keys:
        if key != name and _distance(key.casefold(), name) <= CLOSE:
            yield messages.d14_misspelt(key, name in keys)
    return messages.d14_looked_at(len(keys))


def _distance(one: str, other: str) -> int:
    """The fewest letters to add, remove or change to make one word the other."""
    row = list(range(len(other) + 1))
    for index, letter in enumerate(one, start=1):
        last, row[0] = row[0], index
        for place, theirs in enumerate(other, start=1):
            last, row[place] = row[place], min(row[place] + 1, row[place - 1] + 1, last + (letter != theirs))
    return row[-1]


CHECKS = (
    Check("D1", "what the module's own scan says", d1),
    Check("D2", "the defaults that `markers` leaves out", d2),
    Check("D3", "each marker in the letter case the documents write", d3),
    Check("D4", "each marker written as plain text", d4),
    Check("D5", "each pattern of `territories` reaches a document", d5),
    Check("D6", "what each negated pattern of `territories` takes out", d6),
    Check("D7", "which documents no territory covers", d7),
    Check("D8", "whether the hook before a write blocks", d8),
    Check("D9", "the hook before a write refuses a marker", d9),
    Check("D10", "CI runs the scan", d10),
    Check("D11", "each entry of `preferences` has the form the skill reads", d11),
    Check("D12", "each entry of `boundary_examples` has the form the skill reads", d12),
    Check("D13", "each entry of `accepted` names a wrong end of a scenario", d13),
    Check("D14", "no block of the dials file misspells the module's name", d14),
)
