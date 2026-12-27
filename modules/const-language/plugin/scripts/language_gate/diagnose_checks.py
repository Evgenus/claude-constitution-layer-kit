"""The checks of the module's setup, D1 to D14: settings that the module takes and that do not do what they
say, and facts of the project that the module's rules meet. They call no model and know no other module.
What the module's scan and its hooks already say is passed on first; a check of its own looks only at what
they leave unsaid."""

from __future__ import annotations

import json
import os
from collections import Counter
from collections.abc import Iterator, Sequence
from pathlib import Path

from constitution_layer_kit.diagnose import accepted, ci, claude
from constitution_layer_kit.diagnose.model import Check, CouldNotRun, Counted, NothingToLookAt, Ran, Seen
from constitution_layer_kit.diagnose.project import Project
from constitution_layer_kit.messages import escaped
from constitution_layer_kit.model import Severity
from constitution_layer_kit.repository import is_markdown

from . import messages
from .diagnose_reads import (
    POINTER,
    RELAYS,
    UNREAD,
    Said,
    as_text,
    as_written,
    covered,
    documents,
    hits,
    ignored,
    measured,
    own,
    with_no_departure,
)
from .diagnose_scenarios import SCENARIOS
from .model import DEFAULT_GRADE_CEILING, DEFAULT_SENTENCE_WORDS, LanguageDials, Level, Rule

PLATFORM = claude.Reader()
FOLDERS = 8  # how many folders D9 names
NOTHING = (" 0 document(s) examined ", " 0 documents examined")  # in the scan's lines where it reads nothing

# ---------------------------------------------------------------- what the module itself says


def _scan(project: Project) -> Ran:
    return project.script(messages.SCAN, "--scan")


def d1(project: Project) -> Iterator[Seen]:
    ran = _scan(project)
    fixes = [line.partition("fix: ")[2] for line in ran.lines if line.startswith("  fix: ")]
    last = ran.lines[-1] if ran.lines else ""
    count = next((line for line in reversed(ran.lines) if line.startswith(("RED: ", "GREEN: "))), last)
    if ran.code == 1:
        means = messages.d1_stops()
    elif ran.code == 2:
        means = messages.d1_red()
    elif any(word in count for word in NOTHING):
        means = messages.d1_reads_nothing()
    elif any(line.startswith("note: ") for line in ran.lines):
        means = messages.d1_notes()
    else:
        means = messages.d1_passes()
    yield messages.d1_scan(ran.lines, means, fixes[0] if len(fixes) == 1 else None)


def d2(project: Project) -> Counted:
    PLATFORM.hooks_run(project)
    ran = project.script(POINTER)
    if ran.code != 0 or not ran.lines:
        yield messages.d2_pointer_breaks(ran.lines)
    else:
        yield messages.d2_pointer(ran.lines)
    return messages.d2_looked_at()


# ---------------------------------------------------------------- the levels and the numbers


def d3(project: Project) -> Iterator[Seen]:
    found = own(project)
    if all(level is not Level.ERROR for level in found.levels.values()):
        yield messages.d3_no_error(found.levels)
    off = [rule for rule in Rule if found.levels[rule] is Level.OFF]
    if off:
        yield messages.d3_off(off)


def _bound(found: LanguageDials, rule: Rule, project: Project, paths: Sequence[str]) -> list[str]:
    """The covered documents that the rule binds: no departure allows it there."""
    lifted = set()
    for departure in found.departures:
        if rule in departure.allow:
            lifted |= project.match(list(departure.paths), list(paths))
    return [path for path in paths if path not in lifted]


def d4(project: Project) -> Counted:
    """A number set above the module's default, while every covered document that the rule holds is at or
    under the default: the default would hold them all, so the raise buys nothing today, and a document may
    grow to the number unseen."""
    found = own(project)
    written = as_written(project)
    raised = [
        rule
        for rule, key, default, number in (
            (Rule.GRADE, "grade_ceiling", DEFAULT_GRADE_CEILING, found.grade_ceiling),
            (Rule.SENTENCE, "sentence_words", DEFAULT_SENTENCE_WORDS, found.sentence_words),
        )
        if key in written and number > default and found.levels[rule] is not Level.OFF
    ]
    if not raised:
        raise NothingToLookAt(messages.d4_none_raised())
    paths, numbers = _hits_of_the_covered(project, found, measured(found))
    for rule in raised:
        bound = _bound(found, rule, project, paths)
        top = _highest(numbers, bound, rule)
        if rule is Rule.GRADE and (top is None or top[1] <= DEFAULT_GRADE_CEILING):
            yield messages.d4_grade(found.grade_ceiling, top)
        if rule is Rule.SENTENCE and (top is None or top[1] <= DEFAULT_SENTENCE_WORDS):
            yield messages.d4_sentence(found.sentence_words, top)
    return messages.d4_looked_at(len(paths))


def _hits_of_the_covered(
    project: Project, found: LanguageDials, under: LanguageDials
) -> tuple[list[str], dict[str, list[Said]]]:
    """The covered documents, and what the gate finds in each under the dials `under`."""
    paths = covered(project, found, documents(project))
    return paths, hits(under, {path: project.text(path) or "" for path in paths})


def _highest(numbers: dict[str, list[Said]], paths: Sequence[str], rule: Rule) -> tuple[str, float] | None:
    """The document with the highest number of the rule, the grade or the words of its longest sentence."""
    found = [
        (path, each.number)
        for path in paths
        for each in numbers.get(path, [])
        if each.rule is rule and each.number is not None
    ]
    return max(found, key=lambda one: (one[1], one[0])) if found else None


# ---------------------------------------------------------------- the departures


def d5(project: Project) -> Counted:
    """A departure that allows a rule in documents none of which fails it: the entry may be stale, and the
    rule is lifted there for whatever those documents become. One that matches no covered document at all is
    N3 of the scan, which D1 passes on."""
    found = own(project)
    if not found.departures:
        raise NothingToLookAt(messages.d5_no_departure())
    paths, bare = _hits_of_the_covered(project, found, with_no_departure(found))
    for index, departure in enumerate(found.departures, 1):
        matched = sorted(project.match(list(departure.paths), paths))
        if not matched:
            continue
        unneeded = [
            rule
            for rule in departure.allow
            if not any(each.rule is rule for path in matched for each in bare.get(path, []))
        ]
        if unneeded:
            yield messages.d5_not_needed(index, departure.paths, unneeded, len(matched), found.levels)
    return messages.d5_looked_at(len(found.departures))


def _by_pattern(pattern: str) -> bool:
    """Whether a pattern of a departure can name more than one file: it holds a sign of a pattern, it is a
    bare name, which matches in every folder, or it names a folder."""
    return any(sign in pattern for sign in "*?[") or "/" not in pattern or not is_markdown(pattern)


def d6(project: Project) -> Counted:
    """A departure by a pattern over a whole kind of document that lifts a rule in more documents than fail
    it: the others, and every document that comes there later, are let pass too."""
    found = own(project)
    wide = [
        (index, entry)
        for index, entry in enumerate(found.departures, 1)
        if any(map(_by_pattern, entry.paths))
    ]
    if not wide:
        raise NothingToLookAt(messages.d6_none_by_pattern())
    paths, bare = _hits_of_the_covered(project, found, with_no_departure(found))
    for index, departure in wide:
        matched = sorted(project.match(list(departure.paths), paths))
        for rule in departure.allow:
            failing = [path for path in matched if any(each.rule is rule for each in bare.get(path, []))]
            if failing and len(failing) < len(matched):
                yield messages.d6_wider(index, departure.paths, rule, len(failing), len(matched))
    return messages.d6_looked_at(len(wide))


# ---------------------------------------------------------------- the territories


def d7(project: Project) -> Counted:
    """Each pattern of `territories` that takes files in, and whether it reaches a Markdown file. One that git
    ignores counts, since the hook reads it after a write. A whole list that reaches none that git lists is a
    finding of the scan, which D1 passes on."""
    found = own(project)
    if "territories" not in as_written(project):
        raise NothingToLookAt(messages.d7_default())
    paths = documents(project)
    wanted = [pattern for pattern in found.territories if not pattern.startswith("!")]
    if not project.match(wanted, paths):
        raise NothingToLookAt(messages.d7_whole_list())
    away = ignored(project)
    for pattern in wanted:
        if not project.match([pattern], [*paths, *away]):
            yield messages.d7_reaches_nothing(pattern, _closer(project, pattern, paths))
    return messages.d7_looked_at(len(wanted))


def _closer(project: Project, pattern: str, paths: list[str]) -> str | None:
    """The fix where the pattern reaches a file without a leading `./`, or in another letter case."""
    bare = pattern.removeprefix("./")
    if bare != pattern and project.match([bare], paths):
        return messages.d7_write_it_as(bare)
    lowered = {path.lower(): path for path in paths}
    hit = sorted(project.match([bare.lower()], list(lowered)))
    return messages.d7_write_the_case(lowered[hit[0]], bare != pattern) if hit else None


def d8(project: Project) -> Iterator[Seen]:
    """A negated pattern of `territories` that takes no document out, or that takes out every one. One that
    keeps the hook off files that git ignores does its work."""
    found = own(project)
    patterns = list(found.territories)
    if not any(pattern.startswith("!") for pattern in patterns):
        raise NothingToLookAt(messages.d8_no_negation())
    paths = documents(project)
    every = [*paths, *ignored(project)]
    whole = project.match(patterns, every)
    for at, pattern in enumerate(patterns):
        if not pattern.startswith("!"):
            continue
        others = patterns[:at] + patterns[at + 1 :]
        if project.match(others, every) == whole:
            yield messages.d8_takes_nothing(pattern)
        elif not project.match(patterns, paths) and (without := project.match(others, paths)):
            yield messages.d8_takes_all(pattern, len(without))


def d9(project: Project) -> Iterator[Seen]:
    """The Markdown files git lists that the territories leave out, counted by folder."""
    found = own(project)
    if "territories" not in as_written(project):
        raise NothingToLookAt(messages.d7_default())
    paths = documents(project)
    held = set(covered(project, found, paths))
    folders = Counter(os.path.dirname(path) for path in paths)
    left = Counter(os.path.dirname(path) for path in paths if path not in held)
    if left:
        named = [(name, count, folders[name]) for name, count in left.most_common(FOLDERS)]
        yield messages.d9_left_out(left.total(), len(paths), named, len(left) - len(named))


def d10(project: Project) -> Counted:
    """The Markdown files that git ignores and the territories cover. After a write through the file tools the
    hook reads such a file by its patterns alone, and the scan never lists it."""
    found = own(project)
    away = ignored(project)
    held = covered(project, found, away)
    if held:
        written = "territories" in as_written(project)
        folder = _ignored_folder(project, found, held)
        yield messages.d10_ignored(held, folder, written)
    return messages.d10_looked_at(len(away))


def _ignored_folder(project: Project, found: LanguageDials, held: Sequence[str]) -> str | None:
    """The deepest folder that holds every one of these files, where a negated pattern of it takes them all
    out and no document that the scan reads; None where there is no such folder. No negated pattern takes a
    file out again whose folder another one takes in by its name."""
    folder = os.path.commonpath([os.path.dirname(path) for path in held])
    if not folder or any(sign in folder for sign in "*?[]!\\#"):  # a sign the pattern would read as one
        return None
    paths = documents(project)
    before = project.match(list(found.territories), paths)
    narrower = [*found.territories, f"!{folder}/**"]
    works = before == project.match(narrower, paths) and not project.match(narrower, list(held))
    return folder if works else None


# ---------------------------------------------------------------- the hook after a write


# A planted text for each rule, by the rule it breaks.
def _planted(found: LanguageDials, rule: Rule) -> str | None:
    if rule is Rule.SENTENCE:
        return " ".join(["word"] * (found.sentence_words + 5)) + "."
    if rule is Rule.FORBIDDEN:
        return f"This is {found.forbidden[0]}." if found.forbidden else None
    if rule is Rule.SIMPLER:
        key = next(iter(found.simpler), None)
        return f"We {key} it." if key else None
    if rule is Rule.PASSIVE:
        return "The page was written."
    return None


def _is_plain(file: Path) -> bool:
    return file.is_file() and not file.is_symlink()


def d11(project: Project) -> Iterator[Seen]:
    """The hook in a copy, on a covered document that holds one planted line alone, against a rule that no
    departure allows there. The page's own text could hold the line in a fence or a comment that never ends.
    The hook must say so after the write, as the rule's level and the severity ask."""
    PLATFORM.hooks_run(project)
    found = own(project)
    paths = [path for path in covered(project, found, documents(project)) if path in project.tracked]
    if not paths:
        raise NothingToLookAt(messages.d11_no_document())
    order = (Rule.SENTENCE, Rule.FORBIDDEN, Rule.SIMPLER, Rule.PASSIVE)
    choices = [
        (rule, path, text)
        for level in (Level.ERROR, Level.WARNING)
        for rule in order
        if found.levels[rule] is level and (text := _planted(found, rule)) is not None
        for path in sorted(_bound(found, rule, project, paths), key=lambda each: (len(each), each))
    ]
    if not choices:
        raise NothingToLookAt(messages.d11_nothing_to_plant())
    plain = [each for each in choices if _is_plain(project.copy / each[1])]
    if not plain:
        raise CouldNotRun(messages.d11_no_plain_file(choices[0][1]))
    rule, path, line = plain[0]
    file = project.copy / path
    before = file.read_bytes()
    event = {
        "hook_event_name": "PostToolUse",
        "tool_name": "Write",
        "tool_input": {"file_path": str(file), "content": f"{line}\n"},
        "cwd": str(project.copy),
        "session_id": "diagnose",
        "transcript_path": "",
    }
    try:
        file.write_text(f"{line}\n", encoding="utf-8")
        ran = project.script(messages.SCAN, stdin=json.dumps(event))
    finally:
        file.write_bytes(before)
    text, shown = "\n".join(map(as_text, ran.lines)), escaped(path)
    warns = project.dials is not None and project.dials.severity is Severity.WARN
    if found.levels[rule] is Level.WARNING:
        told = ran.code == 0 and f"note: {shown}:" in text
    elif warns:
        told = ran.code == 0 and f"RED: {shown}:" in text and text != "\n".join(ran.lines)
    else:
        told = ran.code == 2 and f"RED: {shown}:" in text
    if ran.code == 1:
        yield messages.d11_hook_breaks(ran.lines[0] if ran.lines else "")
    elif not told:
        level = found.levels[rule].value
        yield messages.d11_hook_is_silent(path, rule, level, line, ran.code, ran.lines[:1])


def d12(project: Project) -> Iterator[Seen]:
    own(project)
    if project.dials is not None and project.dials.severity is Severity.WARN:
        green = _scan(project).code == 0
        yield messages.d12_warns(green)


def d13(project: Project) -> Iterator[Seen]:
    yield from ci.uncalled(project, messages.SCAN, "--scan", messages.d13_no_ci(), messages.d13_no_call())


CHECKS = (
    Check("D1", "what the module's own scan says", d1),
    Check("D2", "what a session is told at its start", d2),
    Check("D3", "the rules that can be red", d3),
    Check("D4", "each number raised over its default holds a document", d4),
    Check("D5", "each departure allows a rule that a document fails", d5),
    Check("D6", "no departure by pattern lifts a rule where none is needed", d6),
    Check("D7", "each pattern of the territories reaches a document", d7),
    Check("D8", "each negated pattern of the territories takes some documents out", d8),
    Check("D9", "which documents the territories leave out", d9),
    Check("D10", "the ignored documents that the hook reads after a write", d10),
    Check("D11", "the hook after a write reports a line that breaks a rule", d11),
    Check("D12", "whether the hook after a write blocks", d12),
    Check("D13", "CI runs the scan", d13),
    accepted.check("D14", SCENARIOS.scenarios, RELAYS, UNREAD),
)
