"""The checks of the module's setup, D1 to D13: settings that the module takes and that do not do what they
say, and facts of the project that the module's rules meet. They call no model and know no other module.
What the module's scan already says is passed on first; a check of its own looks only at what it leaves
unsaid. A check that must see what a switch hides runs the scan in a copy with that switch set back to its
default, and the project's own dials file stays as it is."""

from __future__ import annotations

import json
import os
from collections import Counter
from collections.abc import Callable, Iterator, Sequence
from pathlib import Path
from typing import Any

import yaml
from constitution_layer_kit import identity
from constitution_layer_kit.diagnose import accepted, ci, claude
from constitution_layer_kit.diagnose.model import Check, CouldNotRun, Counted, NothingToLookAt, Ran, Seen
from constitution_layer_kit.diagnose.project import Project
from constitution_layer_kit.envelope import id_of_text, load_yaml
from constitution_layer_kit.errors import ConfigurationFailure
from constitution_layer_kit.model import Severity

from . import mentions, messages
from .diagnose_reads import (
    RELAYS,
    SCAN,
    WITHOUT,
    Found,
    as_written,
    covered,
    documents,
    findings,
    own,
    refused,
    texts,
)
from .diagnose_scenarios import SCENARIOS
from .masking import mask
from .model import Switch

FOLDERS = 8  # how many folders D2 and D3 name
SHOWN = 5  # how many findings D4 to D6 show
# A `file:` link that D9 plants in a copy, written in parts: the kit's own check of portability refuses one
# whole in an installed file, and this one is planted on purpose, as a form the gate must refuse.
FILE_LINK = "file:" + "///diagnose/sheet.md"
BROKEN_LINK = "See [the sheet](diagnose-no-such-file.md)."  # what D10 adds to a document in the copy
NONE_EXAMINED = (" 0 document(s) and ", " 0 documents examined")  # in a count line where nothing is covered
PLATFORM = claude.Reader("change D9 and D10")

# ---------------------------------------------------------------- what the module itself says


def _scan(project: Project) -> Ran:
    return project.script(SCAN, "--scan")


def d1(project: Project) -> Iterator[Seen]:
    ran = _scan(project)
    fixes = [line.partition("fix: ")[2] for line in ran.lines if line.startswith("  fix: ")]
    counted = [line for line in ran.lines if line.startswith(("GREEN: ", "RED: ", "BROKEN: "))]
    last = counted[-1] if counted else ""
    if ran.code == 1:
        means = messages.d1_stops()
    elif ran.code == 2 and all(each.rule == "R9-R11" for each in findings(ran.lines)):
        means = messages.d1_dials_red()
    elif ran.code == 2:
        means = messages.d1_red()
    elif any(none in last for none in NONE_EXAMINED):
        means = messages.d1_not_committed() if _covers_a_file(project) else messages.d1_examines_nothing()
    else:
        means = messages.d1_passes()
    yield messages.d1_scan(ran.lines, means, fixes[0] if len(fixes) == 1 else None)


def _covers_a_file(project: Project) -> bool:
    """Whether the module covers a document of the checkout, which the scan in the copy sees only in a
    commit."""
    try:
        return bool(covered(project, own(project), documents(project)))
    except (NothingToLookAt, CouldNotRun):
        return False


# ---------------------------------------------------------------- what the coverage leaves out


def _by_folder(left: Sequence[str], paths: Sequence[str]) -> tuple[list[tuple[str, int, int]], int]:
    """The folders that hold the files left out, most first: each with how many it leaves out and how many
    it has; and how many more folders there are."""
    folders = Counter(os.path.dirname(path) for path in paths)
    out = Counter(os.path.dirname(path) for path in left)
    named = [(name, count, folders[name]) for name, count in out.most_common(FOLDERS)]
    return named, len(out) - len(named)


def d2(project: Project) -> Iterator[Seen]:
    """The documents that `territories` hold and `governed_only` takes out, since no policy governs them."""
    found = own(project)
    if not found.governed_only:
        raise NothingToLookAt(messages.d2_not_set())
    paths = documents(project)
    held = set(covered(project, found, paths))
    wide = sorted(project.match(found.territories, paths))
    left = [path for path in wide if path not in held]
    if left:
        named, more = _by_folder(left, wide)
        yield messages.d2_left_out(len(left), len(wide), named, more)


def d3(project: Project) -> Iterator[Seen]:
    """The Markdown files that git lists and no territory covers. With the default, every one is covered."""
    found = own(project)
    if "territories" not in as_written(project):
        raise NothingToLookAt(messages.d3_default())
    paths = documents(project)
    held = set(project.match(found.territories, paths))
    if not held:
        raise NothingToLookAt(messages.d3_none_held())
    left = [path for path in paths if path not in held]
    if left:
        named, more = _by_folder(left, paths)
        yield messages.d3_left_out(len(left), len(paths), named, more)
    for at, pattern in enumerate(found.territories):
        hit = set(project.match([pattern[1:]], paths)) & held if pattern.startswith("!") else set()
        others = [*found.territories[:at], *found.territories[at + 1 :]]
        if hit and set(project.match(others, paths)) == held:  # it names covered files and takes none out
            yield messages.d3_takes_nothing(pattern, _that_takes_out(project, found.territories, held - hit))


def _its_markdown_alone(pattern: str) -> str:
    """A pattern that holds a whole folder, written for the Markdown files below it; another as it stands."""
    folder = pattern.removesuffix("**").removesuffix("/")
    whole = folder != pattern and pattern.endswith(("/", "/**")) and not set("!*?[\\") & set(folder)
    return f"{folder}/**/*.md" if whole else pattern


def _that_takes_out(project: Project, patterns: Sequence[str], wanted: set[str]) -> list[str] | None:
    """The same patterns, each that holds a whole folder written for its Markdown files alone, where they
    then hold the files `wanted`. Git takes no file out of a folder that a pattern holds as a whole."""
    tried = list(map(_its_markdown_alone, patterns))
    works = tried != list(patterns) and set(project.match(tried, documents(project))) == wanted
    return tried if works else None


# ---------------------------------------------------------------- what each switch hides


def _with_default(project: Project, dial: str) -> list[Found]:
    """The findings of the scan in the copy, with one dial of the module taken out of its dials file, so
    that the default stands. The copy's dials file is put back as it was."""
    file = project.copy / identity.dials_file()
    if file.is_symlink() or not file.is_file():
        raise CouldNotRun(messages.d0_no_plain_dials())
    before = file.read_bytes()
    held: Any = load_yaml(before.decode("utf-8", "replace"))
    held[project.gate.namespace].pop(dial)
    try:
        file.write_text(yaml.safe_dump(held, sort_keys=False, allow_unicode=True), encoding="utf-8")
        ran = project.script(SCAN, "--scan")
    finally:
        file.write_bytes(before)
    if ran.code == 1:
        raise CouldNotRun(messages.d0_scan_stops(ran.lines[0] if ran.lines else ""))
    return findings(ran.lines)


def _hides(project: Project, dial: str, rule: str) -> Iterator[Seen]:
    """What a switch at `allow` hides: the findings of its rule that the scan gives with the default."""
    found = own(project)
    if getattr(found, dial) is not Switch.ALLOW:
        raise NothingToLookAt(messages.d4_refuses(dial))
    hidden = [each for each in _with_default(project, dial) if each.rule == rule]
    yield messages.d4_hides(dial, rule, [f"{each.path}:{each.line}: {each.text}" for each in hidden], SHOWN)


def d4(project: Project) -> Iterator[Seen]:
    yield from _hides(project, "heading_anchors", "R7")


def d5(project: Project) -> Iterator[Seen]:
    yield from _hides(project, "bare_ids", "R2")


def d6(project: Project) -> Iterator[Seen]:
    yield from _hides(project, "local_paths", "R4")


# ---------------------------------------------------------------- the project's own forms


def d7(project: Project) -> Counted:
    """A lane whose pattern matches no text of any Markdown file git lists, code, comments and its own home
    among them; a match of no sign is none. It may guard a form nobody writes yet; a misspelt pattern looks
    the same."""
    found = own(project)
    if not found.lanes:
        raise NothingToLookAt(messages.d7_no_lane())
    whole = texts(project, documents(project))
    for position, lane in enumerate(found.lanes, start=1):
        if not any(held[0] for text in whole.values() for held in lane.pattern.finditer(text)):
            yield messages.d7_matches_nothing(position, lane.pattern.pattern, len(whole))
    return messages.d7_looked_at(len(found.lanes))


def d8(project: Project) -> Counted:
    """A mention whose pattern matches nothing in the files it reads."""
    found = own(project)
    if not found.mentions:
        raise NothingToLookAt(messages.d8_no_mention())
    try:
        others = mentions.other_files(project.root)
    except ConfigurationFailure as exc:
        raise refused(exc) from exc
    for position, mention in enumerate(found.mentions, start=1):
        read = sorted(project.match(mention.files, others)) if mention.files else others
        if not read:
            continue  # R11 of the scan, which D1 passes on
        lines = (line for path in read for line in (project.text(path) or "").split("\n"))
        if not any(held[0] for line in lines for held in mention.pattern.finditer(line)):
            yield messages.d8_matches_nothing(position, mention.pattern.pattern, len(read))
    return messages.d8_looked_at(len(found.mentions))


# ---------------------------------------------------------------- the hooks, in a copy


def _event(project: Project, name: str, file: Path, text: str) -> str:
    return json.dumps(
        {
            "hook_event_name": name,
            "tool_name": "Write",
            "tool_input": {"file_path": str(file), "content": text},
            "cwd": str(project.copy),
            "session_id": "diagnose",
            "transcript_path": "",
        }
    )


def _target(project: Project, added: Callable[[str], str | None]) -> tuple[str, Path, str]:
    """The shortest covered document that git tracks and that stands as a plain file in the copy, whose text
    with the line `added` gives for it at its end holds that line outside code and comments; with that
    text. A document for which `added` gives no line is passed over."""
    found = own(project)
    paths = documents(project)
    tracked = sorted(
        (path for path in covered(project, found, paths) if path in project.tracked),
        key=lambda each: (len(each), each),
    )
    if not tracked:
        raise NothingToLookAt(messages.d9_no_document())
    in_code = []
    for path in tracked:
        file = project.copy / path
        if file.is_symlink() or not file.is_file():
            continue  # staged and in no commit, so the copy at the last commit lacks it
        line = added(path)
        if line is None:
            continue
        longer = file.read_bytes().decode("utf-8", "replace").rstrip("\n") + f"\n\n{line}\n"
        if mask(longer).blocks.endswith(f"{line}\n") and longer.rfind("<!--") <= longer.rfind("-->"):
            return path, file, longer
        in_code.append(path)
    if in_code:
        raise CouldNotRun(messages.d9_ends_in_code(in_code[0]))
    raise CouldNotRun(messages.d9_no_plain_file(tracked[0]))


def _told(project: Project, ran: Ran, path: str) -> bool:
    said = "\n".join(ran.lines)
    if project.dials is not None and project.dials.severity is Severity.WARN:
        return ran.code == 0 and f"RED: {path}:" in said and "additionalContext" in said
    return ran.code == 2 and f"RED: {path}:" in said


def _planted_forms(project: Project) -> Callable[[str], tuple[str, str] | None]:
    """For a document, a form the check before a write refuses there, with the rule that refuses it, under
    these dials: a path on one machine, the id of another covered document in backticks, or a link whose
    text is such an id and whose target is another file. None where `local_paths` allows and no
    other document carries an id. The hook runs in the copy, so the ids are those of the copy."""
    found = own(project)
    texts_there = {
        other: (project.copy / other).read_text(encoding="utf-8", errors="replace")
        for other in covered(project, found, documents(project))
        if (project.copy / other).is_file()
    }
    owners = {
        other: doc_id for other, text in texts_there.items() if (doc_id := id_of_text(text)) is not None
    }

    def form(path: str) -> tuple[str, str] | None:
        if found.local_paths is Switch.REFUSE:
            return "R4", f"[the sheet]({FILE_LINK})"
        ids = sorted({doc_id for other, doc_id in owners.items() if other != path})
        if ids and found.bare_ids is Switch.REFUSE:
            return "R2", f"`{ids[0]}`"
        if ids:
            return "R3", f"[{ids[0]}](diagnose-no-such-file.md)"
        return None

    return form


def d9(project: Project) -> Iterator[Seen]:
    """The hook before a write, in a copy: a write that adds a form the lint refuses must be stopped, or told
    under `warn`. A document is taken only where some form is refused in it."""
    PLATFORM.hooks_run(project)
    found = own(project)
    forms = _planted_forms(project)
    held = [path for path in covered(project, found, documents(project)) if (project.copy / path).is_file()]
    if held and not any(map(forms, held)):
        raise NothingToLookAt(messages.d9_no_form(found.bare_ids is Switch.ALLOW))

    def line(each: str) -> str | None:
        form = forms(each)
        return None if form is None else f"The count sheet: {form[1]}."

    path, file, longer = _target(project, line)
    form = forms(path)
    assert form is not None
    ran = project.script(SCAN, stdin=_event(project, "PreToolUse", file, longer))
    if ran.code == 1:
        yield messages.d9_hook_breaks(ran.lines[0] if ran.lines else "")
    elif not _told(project, ran, path):
        yield messages.d9_hook_is_silent(path, form[0], ran.code, ran.lines[:1])


def d10(project: Project) -> Iterator[Seen]:
    """The hook after a write, in a copy: a write that leaves a link to a file that does not exist must be
    told, after the write."""
    PLATFORM.hooks_run(project)
    path, file, longer = _target(project, lambda _: BROKEN_LINK)
    before = file.read_bytes()
    try:
        file.write_text(longer, encoding="utf-8")
        ran = project.script(SCAN, stdin=_event(project, "PostToolUse", file, longer))
    finally:
        file.write_bytes(before)
    if ran.code == 1:
        yield messages.d10_hook_breaks(ran.lines[0] if ran.lines else "")
    elif not _told(project, ran, path):
        yield messages.d10_hook_is_silent(path, ran.code, ran.lines[:1])


def d11(project: Project) -> Iterator[Seen]:
    own(project)
    if project.dials is not None and project.dials.severity is Severity.WARN:
        yield messages.d11_warns()


def d12(project: Project) -> Iterator[Seen]:
    yield from ci.uncalled(project, SCAN, "--scan", messages.d12_no_ci(), messages.d12_no_call())


CHECKS = (
    Check("D1", "what the module's own scan says", d1),
    Check("D2", "which documents `governed_only` leaves out", d2),
    Check("D3", "which Markdown files no territory covers", d3),
    Check("D4", "what `heading_anchors: allow` hides", d4),
    Check("D5", "what `bare_ids: allow` hides", d5),
    Check("D6", "what `local_paths: allow` hides", d6),
    Check("D7", "each lane's pattern matches some text", d7),
    Check("D8", "each mention's pattern matches some text", d8),
    Check("D9", "the hook before a write stops a form it refuses", d9),
    Check("D10", "the hook after a write reports a broken link", d10),
    Check("D11", "whether the hooks block", d11),
    Check("D12", "CI runs the scan", d12),
    accepted.check("D13", SCENARIOS.scenarios, RELAYS, WITHOUT),
)
