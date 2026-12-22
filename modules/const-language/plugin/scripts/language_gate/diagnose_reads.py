"""What the checks of the module's setup and the judges of its scenarios read: the module's own dials, through
the gate's own reader; the documents its territories cover, by the gate's own matching; the lines the
module's scan prints, read back into findings and notes; and the hits Vale gives each document under
settings that the checks choose, through the gate's own examination. The scan runs as a script, in a copy
before a session and behind the fence after one, so that what it says is what the gate says."""

from __future__ import annotations

import re
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, replace

from constitution_layer_kit.diagnose.model import CouldNotRun, NothingToLookAt
from constitution_layer_kit.diagnose.project import Project
from constitution_layer_kit.errors import ConfigurationFailure
from constitution_layer_kit.repository import is_markdown
from constitution_layer_kit.territory import Matcher

from . import dials, messages, modes, vale
from .model import KEY_OF, Key, LanguageDials, Level, Rule

SCAN = "check-language.sh"
POINTER = "print-skill-pointer.sh"

# The CI files of the services these checks know, as git lists them.
CI = (
    r"\.github/(workflows/[^/]+|actions/.+)\.ya?ml|\.gitlab-ci\.yml|\.circleci/config\.yml|\.travis\.yml"
    r"|azure-pipelines\.yml|bitbucket-pipelines\.yml|\.buildkite/[^/]+\.ya?ml|Jenkinsfile"
)
RULE_OF = {key: rule for rule, key in KEY_OF.items()}


def as_written(project: Project) -> Mapping[str, object]:
    """The module's settings as they stand in the dials file, before the module reads them."""
    try:
        if project.dials is None:
            raise NothingToLookAt(messages.d0_no_dials())
        return project.dials.own
    except ConfigurationFailure as exc:
        raise CouldNotRun(messages.d0_refused()) from exc


def own(project: Project) -> LanguageDials:
    """The module's dials. Settings the module refuses stop the check that reads them: D1 gives the line."""
    try:
        return dials.parse(as_written(project))
    except ConfigurationFailure as exc:
        raise CouldNotRun(messages.d0_refused()) from exc


def documents(project: Project) -> list[str]:
    """The Markdown files that git lists, tracked and untracked, the ignored ones aside: those the scan
    reads."""
    listed = project.git("ls-files", "-z", "--cached", "--others", "--exclude-standard").split("\0")
    return sorted({path for path in listed if path and is_markdown(path) and (project.root / path).is_file()})


def ignored(project: Project) -> list[str]:
    """The Markdown files that git ignores in the checkout: the scan never lists them."""
    asked = ("ls-files", "-z", "--others", "--ignored", "--exclude-standard")
    listed = project.git(*asked).split("\0")
    return sorted({path for path in listed if path and is_markdown(path) and (project.root / path).is_file()})


def covered(project: Project, found: LanguageDials, paths: Sequence[str]) -> list[str]:
    return sorted(project.match(list(found.territories), list(paths)))


# ---------------------------------------------------------------- the lines of the scan

HEAD = re.compile(r"(?P<path>.+?):(?P<line>\d+): (?P<rest>.*)")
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
    """One finding or note of the scan on a document: its key, the document, the line and the number the
    headline gives, the grade or the words of a sentence, where it gives one."""

    key: Key
    path: str
    line: int
    number: float | None
    note: bool
    text: str  # the headline as the scan printed it

    @property
    def rule(self) -> Rule | None:
        return RULE_OF.get(self.key)


def said(lines: Sequence[str]) -> list[Said]:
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
                found.append(Said(key, head["path"], int(head["line"]), value, note, body))
                break
    return found


# ---------------------------------------------------------------- the hits under settings of a check's own


def hits(
    found: LanguageDials,
    texts: Mapping[str, str],
    change: Callable[[LanguageDials], LanguageDials] = lambda same: same,
    departures: bool = True,
) -> dict[str, list[Said]]:
    """What the gate's own examination finds in each document under the dials as `change` leaves them, with
    or without the departures. Every finding is one, a rule at warning a note; the copies Vale reads stand
    in a temporary folder of the run. A Vale that cannot run stops the check that asked."""
    held = change(found if departures else replace(found, departures=()))
    allowed: dict[str, set[Rule]] = {path: set() for path in texts}
    if departures:
        with Matcher() as matcher:
            allowed = modes._allowed(matcher, held, sorted(texts))
    try:
        waits = vale.Waits(lambda: vale.VERSION_SECONDS, lambda: None)
        verdict = modes.examine(dict(texts), held, allowed, waits)
    except ConfigurationFailure as exc:
        raise CouldNotRun(messages.d0_no_vale(exc.broken.render())) from exc
    lines = [finding.render().split("\n")[0] for finding in verdict.findings] + list(verdict.notes)
    by_path: dict[str, list[Said]] = {path: [] for path in texts}
    for each in said(lines):
        by_path.setdefault(each.path, []).append(each)
    return by_path


FLOOR_GRADE = -1000.0  # a ceiling no prose is under: plain short sentences can read below grade 0


def measured(level: Level) -> Callable[[LanguageDials], LanguageDials]:
    """Dials under which every document's grade and every sentence's words are said: a ceiling no grade is
    under, a limit of one word, both at `level`, the other rules off."""

    def change(found: LanguageDials) -> LanguageDials:
        levels = {rule: Level.OFF for rule in Rule} | {Rule.GRADE: level, Rule.SENTENCE: level}
        return replace(found, grade_ceiling=FLOOR_GRADE, sentence_words=1, levels=levels)

    return change


# ---------------------------------------------------------------- the project's other files


def texts(project: Project, paths: Sequence[str]) -> dict[str, str]:
    """Files with their text. A line that is a comment is left out, and a command broken over lines stands
    on one."""
    found = {path: re.sub(r"(?m)^\s*#.*$", "", project.text(path) or "") for path in paths}
    return {path: re.sub(r"\s*\\\n\s*|\n\s*(?=--\w)", " ", text) for path, text in found.items()}


def ci_files(project: Project) -> dict[str, str]:
    return texts(project, [path for path in project.tracked if re.fullmatch(CI, path)])


def scan_calls(
    project: Project, files: Callable[[Project], dict[str, str]] = ci_files
) -> dict[str, list[str]]:
    """The lines that call the scan, in the CI files and in the files they name, one level deep."""
    ci = files(project)
    whole = "\n".join(ci.values())
    called = [p for p in project.tracked if p in whole and p not in ci and not is_markdown(p)]
    called = [path for path in called if not (project.root / path).is_dir()]  # a submodule is a folder
    name = SCAN.removesuffix(".sh")
    lines = {
        path: [line for line in text.split("\n") if name in line and "--scan" in line]
        for path, text in {**texts(project, called), **ci}.items()
    }
    return {path: found for path, found in lines.items() if found}
