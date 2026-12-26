"""What the checks of the module's setup and the judges of its scenarios read: the module's own dials, through
the gate's own reader; the documents its territories cover, by the gate's own matching; the lines the
module's scan prints, read back into findings and notes; and the hits Vale gives each document under
settings that the checks choose, through the gate's own examination. The scan runs as a script, in a copy
before a session and behind the fence after one, so that what it says is what the gate says."""

from __future__ import annotations

import json
import re
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, replace

from constitution_layer_kit.diagnose import dials as shared_dials
from constitution_layer_kit.diagnose.model import CouldNotRun
from constitution_layer_kit.diagnose.project import Project
from constitution_layer_kit.diagnose.stream import mapping
from constitution_layer_kit.errors import ConfigurationFailure
from constitution_layer_kit.messages import escaped
from constitution_layer_kit.repository import is_markdown
from constitution_layer_kit.territory import Matcher

from . import dials, messages, modes, vale
from .model import Key, LanguageDials, Level, Rule

SCAN = "check-language.sh"
POINTER = "print-skill-pointer.sh"

RELAYS = "D1"  # the check that passes on the gate's own line where the module refuses its dials
UNREAD = "the module reads no document"  # what it does in a project with no dials file
RULE_OF = {
    Key.L1: Rule.GRADE,
    Key.L2: Rule.SENTENCE,
    Key.L3: Rule.FORBIDDEN,
    Key.L4: Rule.SIMPLER,
    Key.L5: Rule.PASSIVE,
}


def as_written(project: Project) -> Mapping[str, object]:
    """The module's settings as they stand in the dials file, before the module reads them."""
    return shared_dials.as_written(project, RELAYS, UNREAD)


def own(project: Project) -> LanguageDials:
    """The module's dials. Settings the module refuses stop the check that reads them: D1 gives the line."""
    return shared_dials.own(project, dials.parse, RELAYS, UNREAD)


def documents(project: Project) -> list[str]:
    """The Markdown files that git lists, tracked and untracked, the ignored ones aside: those the scan
    reads."""
    return _markdown(project, "--cached", "--others")


def ignored(project: Project) -> list[str]:
    """The Markdown files that git ignores in the checkout: the scan never lists them."""
    return _markdown(project, "--others", "--ignored")


def _markdown(project: Project, *which: str) -> list[str]:
    listed = project.git("ls-files", "-z", *which, "--exclude-standard").split("\0")
    return sorted({path for path in listed if path and is_markdown(path) and (project.root / path).is_file()})


def lifted(found: LanguageDials, paths: Sequence[str]) -> dict[str, set[Rule]]:
    """The rules that the departures allow in each of these documents, as the gate works them out."""
    with Matcher() as matcher:
        return modes._allowed(matcher, found, paths)


def covered(project: Project, found: LanguageDials, paths: Sequence[str]) -> list[str]:
    return sorted(project.match(list(found.territories), list(paths)))


# ---------------------------------------------------------------- the lines of the scan

HEAD = re.compile(r"(?P<path>.+?):\d+: (?P<rest>.*)")
FORMS: tuple[tuple[Key, re.Pattern[str]], ...] = (
    (Key.L1, re.compile(r"the document reads at grade (?P<number>[\d.e+-]+) by Flesch–Kincaid, above the")),
    (Key.L2, re.compile(r"a sentence of (?P<number>\d+) words, over the limit of \d+ — ")),
    (Key.L3, re.compile(r"'.*' is a construction plain language avoids$")),
    (Key.L4, re.compile(r"'.*' where the plain word is '.*'$")),
    (Key.L5, re.compile(r"passive voice — '")),
    (Key.L6, re.compile(r"a Vale comment in the document — ")),
)
NOTE_TAIL = re.compile(r" — reported, not red, while \S+\.levels\.\w+ is warning$")


@dataclass(frozen=True, slots=True)
class Said:
    """One finding or note of the scan on a document: its key, the document as the scan writes its path, and
    the number the headline gives, the grade or the words of a sentence, where it gives one."""

    key: Key
    path: str
    number: float | None
    note: bool
    text: str  # the headline as the scan printed it

    @property
    def rule(self) -> Rule | None:
        return RULE_OF.get(self.key)


def said_by(lines: Sequence[str]) -> list[Said]:
    """The findings and the notes on a document that the scan's lines hold, in their order. The note on a
    stale departure, the count line and the other lines are none."""
    found = []
    for line in lines:
        note = line.startswith("note: ")
        if note:
            body = NOTE_TAIL.sub("", line.removeprefix("note: "))
        elif line.startswith("RED: "):
            body = line.removeprefix("RED: ")
        else:
            continue
        head = HEAD.fullmatch(body)
        if head is None:
            continue
        for key, form in FORMS:
            held = form.search(head["rest"])
            if held is not None and held.start() == 0:
                number = held.groupdict().get("number")
                value = float(number) if number is not None else None
                found.append(Said(key, head["path"], value, note, body))
                break
    return found


def as_text(output: str) -> str:
    """An answer of the hook as a reader sees it: a note, and a finding at `warn`, it hands to Claude Code as
    the context of a JSON object."""
    try:
        held = mapping(json.loads(output)).get("hookSpecificOutput")
    except (ValueError, RecursionError):
        return output
    return str(mapping(held).get("additionalContext", output))


# ---------------------------------------------------------------- the hits under settings of a check's own


def hits(found: LanguageDials, texts: Mapping[str, str]) -> dict[str, list[Said]]:
    """What the gate's own examination finds in each document under these dials. Every finding is one, a rule
    at warning a note; the copies Vale reads stand in a temporary folder of the run. A Vale that cannot run
    stops the check that asked."""
    try:
        waits = vale.Waits(lambda: vale.VERSION_SECONDS, lambda: None)
        verdict = modes.examine(dict(texts), found, lifted(found, sorted(texts)), waits)
    except ConfigurationFailure as exc:
        raise CouldNotRun(messages.d0_no_vale(exc.broken.render())) from exc
    lines = [finding.render().split("\n")[0] for finding in verdict.findings] + list(verdict.notes)
    written = {escaped(path): path for path in texts}  # the scan escapes a path in its lines
    by_path: dict[str, list[Said]] = {path: [] for path in texts}
    for each in said_by(lines):
        if each.path in written:
            by_path[written[each.path]].append(each)
    return by_path


def with_no_departure(found: LanguageDials) -> LanguageDials:
    return replace(found, departures=())


FLOOR_GRADE = -1000.0  # a ceiling no prose is under: plain short sentences can read below grade 0


def measured(found: LanguageDials) -> LanguageDials:
    """Dials under which every document's grade and every sentence's words are said: a ceiling no grade is
    under, a limit of one word, both at error, the other rules off, and no departure."""
    levels = {rule: Level.OFF for rule in Rule} | {Rule.GRADE: Level.ERROR, Rule.SENTENCE: Level.ERROR}
    return replace(found, grade_ceiling=FLOOR_GRADE, sentence_words=1, levels=levels, departures=())
