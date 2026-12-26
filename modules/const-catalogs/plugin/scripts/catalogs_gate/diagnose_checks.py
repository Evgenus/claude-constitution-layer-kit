"""The checks of the module's setup, D1 to D15: settings that the module takes and that do not do what they
say, and facts of the project that the module's rules meet. They call no model and know no other module.
What the module's scan and its session-start line already say is passed on first; a check of its own looks
only at what they leave unsaid."""

from __future__ import annotations

import json
import os
import re
from collections import Counter, defaultdict
from collections.abc import Iterator, Sequence

from constitution_layer_kit.diagnose import accepted, ci, claude
from constitution_layer_kit.diagnose.model import Check, CouldNotRun, Counted, NothingToLookAt, Ran, Seen
from constitution_layer_kit.diagnose.project import Project
from constitution_layer_kit.diagnose.stream import mapping, parsed
from constitution_layer_kit.messages import o23_refused
from constitution_layer_kit.model import Severity

from . import messages
from .checks import stem_of
from .diagnose_reads import (
    NAMES,
    NOTHING,
    RELAYS,
    SCAN,
    SESSION_START,
    catalogs,
    counted,
    documents,
    judged_by,
    own,
)
from .diagnose_scenarios import SCENARIOS
from .model import MAX_WIDTH, SLUG, Advice, Catalog, NameToTake

FOLDERS = 8  # how many folders or files a check names
NUMBERED = re.compile(rf"(?P<prefix>[a-z][a-z0-9]*)-(?P<digits>[0-9]+)-{SLUG}")  # a name of a catalog's form
AT_LEAST = 3  # how many such names in one folder make a numbered folder
NOT_ITEMS = re.compile(r"(?:readme|index|_index|contributing|changelog|license|template|_template)", re.I)
# a name by its day, with a hyphen between the parts of the date or without
DATED = re.compile(r"[a-z0-9]+-(?:19|20)[0-9]{2}(-?)[01][0-9]\1[0-3][0-9](?:-.+)?")
NEARLY_FULL = 0.9  # the part of what a width can write that a catalog has used, past which D14 says so

# ---------------------------------------------------------------- what the module itself says


def _scan(project: Project) -> Ran:
    """The scan in the copy, which holds the last commit: a document that waits for one is not in it."""
    return project.script(SCAN, "--scan")


def _warns(project: Project) -> bool:
    return project.dials is not None and project.dials.severity is Severity.WARN


def d1(project: Project) -> Iterator[Seen]:
    ran = _scan(project)
    fixes = [line.partition("fix: ")[2] for line in ran.lines if line.startswith("  fix: ")]
    last = ran.lines[-1] if ran.lines else ""
    if ran.code == 1:
        means = messages.d1_stops()
    elif ran.code == 2:
        means = messages.d1_red()
    elif " 0 documents examined" in last or " 0 catalogued item(s) examined" in last:
        means = messages.d1_examines_nothing()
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
    return messages.d2_looked_at(bool(ran.lines), ran.code != 0)


# ---------------------------------------------------------------- what the territories take in


def d3(project: Project) -> Counted:
    """Each pattern of a territory that takes files in, and whether it reaches a Markdown file git lists."""
    found = catalogs(project)
    paths = documents(project)
    count = 0
    for catalog in found:
        wanted = [pattern for pattern in catalog.territory if not pattern.startswith("!")]
        if not wanted:
            yield messages.d3_only_negated(catalog.prefix)
        for pattern in wanted:
            count += 1
            if not project.match([pattern], paths):
                none = not project.match(wanted, paths)
                yield messages.d3_reaches_nothing(catalog.prefix, pattern, none)
    return messages.d3_looked_at(count)


def d4(project: Project) -> Iterator[Seen]:
    """A negated pattern that takes nothing out of its territory, or takes out every file the others reach."""
    found = catalogs(project)
    paths = documents(project)
    for catalog in found:
        wanted = [pattern for pattern in catalog.territory if not pattern.startswith("!")]
        reached = project.match(wanted, paths)
        if not reached:
            continue  # D3 says it: a pattern that reaches nothing, or none that takes files in
        kept = project.match(list(catalog.territory), paths)
        negated = [pattern for pattern in catalog.territory if pattern.startswith("!")]
        left = [project.match([p for p in catalog.territory if p != pattern], paths) for pattern in negated]
        if not kept and not any(left):  # several take all out together, and none of them alone
            yield messages.d4_takes_all(catalog.prefix, None, len(reached))
            continue
        for pattern, without in zip(negated, left, strict=True):
            if without == kept:
                yield messages.d4_takes_nothing(catalog.prefix, pattern)
            elif not kept:
                yield messages.d4_takes_all(catalog.prefix, pattern, len(reached))


def _numbered(path: str) -> re.Match[str] | None:
    """The form of a numbered name. A name by its day has none: a day is no number that a citation goes by."""
    stem = stem_of(path)
    return None if DATED.fullmatch(stem) else NUMBERED.fullmatch(stem)


def d5(project: Project) -> Counted:
    """The prefix or the width of a catalog where most files of its territory carry another, with a number."""
    found = catalogs(project)
    held = judged_by(project.matcher, found, documents(project))
    for catalog in found:
        paths = [path for path, its in held.items() if its == catalog]
        forms = Counter(
            (match["prefix"], len(match["digits"])) for match in map(_numbered, paths) if match is not None
        )
        ours = sum(catalog.number_of(stem_of(path)) is not None for path in paths)
        if not forms:
            continue
        (prefix, width), count = forms.most_common(1)[0]
        if (prefix, width) != (catalog.prefix, catalog.width) and count * 2 > len(paths) and count > ours:
            free = prefix not in {other.prefix for other in found if other != catalog}
            can_be = free and width <= MAX_WIDTH  # else the gate would refuse the whole file
            # with another prefix the items that have the entry's form now would be the wrong names
            fits = can_be and (prefix == catalog.prefix or not ours)
            yield messages.d5_other_form(catalog, prefix, width, count, len(paths), ours, fits)
    return messages.d5_looked_at(len(found))


def d6(project: Project) -> Iterator[Seen]:
    """Names of a catalog's form that lie outside its territory: the catalog judges none of them, and the
    skill's listing finds them by their prefix."""
    found = catalogs(project)
    paths = documents(project)
    held = judged_by(project.matcher, found, paths)
    for catalog in found:
        outside = sorted(
            path
            for path in paths
            if held.get(path) != catalog and catalog.number_of(stem_of(path)) is not None
        )
        if outside:
            taken = {catalog.number_of(stem_of(path)) for path, its in held.items() if its == catalog}
            free = all(catalog.number_of(stem_of(path)) not in taken for path in outside)
            others = [path for path in paths if held.get(path) != catalog]
            pattern = _pattern_of(project, catalog.prefix, outside, others) if free else None
            yield messages.d6_outside(catalog, outside[:FOLDERS], len(outside), pattern)


def _pattern_of(project: Project, prefix: str, named: Sequence[str], paths: Sequence[str]) -> str | None:
    """The pattern that takes in these files of all the `paths`, and no other, such as a README or a template.
    None where they stand in several folders or in the top one, or where a sign in the folder's name is one of
    the dialect's own."""
    folders = {os.path.dirname(path) for path in named}
    pattern = f"{folders.pop()}/{prefix}-*.md"
    alone = not folders and not pattern.startswith("/")
    return pattern if alone and project.match([pattern], paths) == set(named) else None


def d7(project: Project) -> Counted:
    """A folder of numbered names under a prefix that no catalog lists, outside every territory."""
    found = own(project).catalogs
    paths = documents(project)
    held = judged_by(project.matcher, found, paths) if found else {}
    prefixes = {catalog.prefix for catalog in found}
    by_folder: dict[tuple[str, str], list[tuple[str, int]]] = defaultdict(list)
    for path in paths:
        match = _numbered(path)
        if match is not None and path not in held and match["prefix"] not in prefixes:
            by_folder[os.path.dirname(path), match["prefix"]].append((path, len(match["digits"])))
    folders = Counter(prefix for (_, prefix), named in by_folder.items() if len(named) >= AT_LEAST)
    for (folder, prefix), named in sorted(by_folder.items()):
        if len(named) >= AT_LEAST:
            width = Counter(width for _, width in named).most_common(1)[0][0]
            # the gate takes no two entries of one prefix
            alone = folders[prefix] == 1
            pattern = _pattern_of(project, prefix, [path for path, _ in named], paths) if alone else None
            yield messages.d7_unlisted(folder, prefix, width, len(named), pattern)
    return messages.d7_looked_at(len(paths))


def d8(project: Project) -> Iterator[Seen]:
    """A file of a territory that is named as no item is, such as a README: the gate refuses its name."""
    found = catalogs(project)
    paths = documents(project)
    held = judged_by(project.matcher, found, paths)
    for path, catalog in sorted(held.items()):
        if NOT_ITEMS.fullmatch(stem_of(path)) and catalog.number_of(stem_of(path)) is None:
            out = f"!{path}"
            leaves = path not in project.match([*catalog.territory, out], [path])
            yield messages.d8_no_item(catalog, path, out if leaves else None)


def d9(project: Project) -> Iterator[Seen]:
    """Items of a catalog of width 4 whose names are dates: each counts as numbered by its year."""
    found = catalogs(project)
    held = judged_by(project.matcher, found, documents(project))
    for catalog in found:
        if catalog.width != 4:
            continue
        dated = sorted(
            path
            for path, its in held.items()
            if its == catalog
            and catalog.number_of(stem_of(path)) is not None
            and DATED.fullmatch(stem_of(path))
        )
        if dated:
            yield messages.d9_dated(catalog, dated[:FOLDERS], len(dated))


def d10(project: Project) -> Iterator[Seen]:
    """Markdown files that git ignores in a territory: they hold no number for the scan or the gate."""
    found = catalogs(project)
    hidden = judged_by(project.matcher, found, documents(project, ignored=True))
    for catalog in found:
        paths = sorted(path for path, its in hidden.items() if its == catalog)
        if paths:
            yield messages.d10_ignored(catalog, paths[:FOLDERS], len(paths))


# ---------------------------------------------------------------- the hook before a write


def d11(project: Project) -> Iterator[Seen]:
    """The hook in a copy, on a new file under a number that a tracked item carries. It must refuse it, or
    say so where the hook warns. Nothing is written: the hook judges the write before it is made."""
    claude.Reader().hooks_run(project)
    found = catalogs(project)
    held = judged_by(project.matcher, found, documents(project))
    probe = _probe(project, found, held)
    if probe is None:
        raise NothingToLookAt(messages.d11_no_item())
    holder, path, stem = probe
    catalog = held[holder]
    number = catalog.number_of(stem_of(holder))
    assert number is not None
    event = {
        "hook_event_name": "PreToolUse",
        "tool_name": "Write",
        "tool_input": {
            "file_path": str(project.copy / path),
            "content": f"---\nid: {stem}\n---\n\n# A probe\n",
        },
        "cwd": str(project.copy),
        "session_id": "diagnose",
        "transcript_path": "",
    }
    ran = project.script(SCAN, stdin=json.dumps(event))
    # the holder is left out: of two items under the number, the gate names the first by its path
    refusal = messages.k4_number_taken(path, catalog, number, "", NameToTake(Advice.WORDS)).headline
    said, wanted = "\n".join(ran.lines), 2
    if _warns(project):
        said, wanted = _told_to_the_session(said), 0
    told = ran.code == wanted and f"RED: {refusal}" in said
    if ran.code == 1:
        yield messages.d11_hook_breaks(ran.lines[0] if ran.lines else "")
    elif not told:
        yield messages.d11_hook_is_silent(path, holder, ran.code, ran.lines[:1])


def _told_to_the_session(printed: str) -> str:
    """What the hook hands to the session where it only warns: a text in its JSON, which writes a letter that
    is not of ASCII as a code."""
    answer = mapping((parsed(printed.encode()) or {}).get("hookSpecificOutput"))
    return str(answer.get("additionalContext", ""))


def _probe(
    project: Project, found: Sequence[Catalog], held: dict[str, Catalog]
) -> tuple[str, str, str] | None:
    """The first item that the copy holds, the copy being the last commit, beside which a new file under its
    number is one its catalog judges: the item, the new file's path and its name without `.md`."""
    for holder in sorted(held, key=lambda each: (len(each), each)):
        catalog = held[holder]
        number = catalog.number_of(stem_of(holder))
        if number is None or not (project.copy / holder).is_file():
            continue
        stem = f"{catalog.written(number)}-diagnose-probe"
        path = os.path.join(os.path.dirname(holder), f"{stem}.md")
        if (
            not (project.copy / path).exists()
            and judged_by(project.matcher, found, [path]).get(path) == catalog
        ):
            return holder, path, stem
    return None


def d12(project: Project) -> Iterator[Seen]:
    own(project)
    if _warns(project):
        yield messages.d12_warns()


def d13(project: Project) -> Iterator[Seen]:
    """Read as text: a line that starts the scan is taken to run it."""
    if not any(ci.calls(project, name, "--scan") for name in NAMES):
        yield from ci.uncalled(project, SCAN, "--scan", messages.d13_no_ci(), messages.d13_no_call())


def d14(project: Project) -> Counted:
    """A catalog that has used most of what its width can write, by the scan's count line, history too."""
    found = catalogs(project)
    ran = _scan(project)
    if ran.code == 1:
        raise CouldNotRun(o23_refused("", RELAYS))
    reached = counted(ran.lines).highest
    for catalog in found:
        highest = reached.get(catalog.prefix)
        most = 10**catalog.width - 1
        if highest is not None and highest >= NEARLY_FULL * most:
            yield messages.d14_nearly_full(catalog, highest, most)
    return messages.d14_looked_at(len(found))


CHECKS = (
    Check("D1", "what the module's own scan says", d1),
    Check("D2", "what a session is told at its start", d2),
    Check("D3", "each pattern of a territory reaches a document", d3),
    Check("D4", "each negated pattern takes something out, and not all", d4),
    Check("D5", "each catalog's prefix and width are those its files carry", d5),
    Check("D6", "no name of a catalog's form lies outside its territory", d6),
    Check("D7", "no folder of numbered names is left out of every catalog", d7),
    Check("D8", "no file of a territory is named as no item is, such as a README", d8),
    Check("D9", "no item of width 4 is named by a date", d9),
    Check("D10", "no Markdown file in a territory is ignored by git", d10),
    Check("D11", "the hook before a write refuses a number that is taken", d11),
    Check("D12", "whether the hook before a write blocks", d12),
    Check("D13", "CI runs the scan", d13),
    Check("D14", "each catalog's width leaves room for more numbers", d14),
    accepted.check("D15", SCENARIOS.scenarios, RELAYS, NOTHING),
)
