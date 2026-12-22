"""What the checks of the module's setup and the judges of its scenarios read: the module's own dials, through
the gate's own reader; the documents each ceiling holds, by the gate's own matching; and the lines that the
module's scan and its history report print, read back into numbers. The scan and the report run as scripts,
in a copy before a session and behind the fence after one, so that what they say is what the gate says."""

from __future__ import annotations

import datetime
import re
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass

from constitution_layer_kit.diagnose.model import CouldNotRun, NothingToLookAt
from constitution_layer_kit.diagnose.project import Project
from constitution_layer_kit.errors import ConfigurationFailure
from constitution_layer_kit.repository import is_markdown
from constitution_layer_kit.territory import Matcher

from . import dials, messages, modes
from .model import BudgetDials, Ceiling, Departure, longest, rule_of_thumb

SCAN = "check-budgets.sh"
SESSION_START = "session-start.sh"

# The CI files of the services these checks know, as git lists them.
CI = (
    r"\.github/(workflows/[^/]+|actions/.+)\.ya?ml|\.gitlab-ci\.yml|\.circleci/config\.yml|\.travis\.yml"
    r"|azure-pipelines\.yml|bitbucket-pipelines\.yml|\.buildkite/[^/]+\.ya?ml|Jenkinsfile"
)


def as_written(project: Project) -> Mapping[str, object]:
    """The module's settings as they stand in the dials file, before the module reads them."""
    try:
        if project.dials is None:
            raise NothingToLookAt(messages.d0_no_dials())
        return project.dials.own
    except ConfigurationFailure as exc:
        raise CouldNotRun(messages.d0_refused()) from exc


def own(project: Project) -> BudgetDials:
    """The module's dials. Settings the module refuses stop the check that reads them: D1 gives the line."""
    try:
        return dials.parse(as_written(project))
    except ConfigurationFailure as exc:
        raise CouldNotRun(messages.d0_refused()) from exc


def ceilings(project: Project) -> tuple[Ceiling, ...]:
    found = own(project).ceilings
    if not found:
        raise NothingToLookAt(messages.d0_no_ceiling())
    return found


def documents(project: Project) -> list[str]:
    """The Markdown files that git lists, tracked and untracked, the ignored ones aside: those the scan
    measures."""
    listed = project.git("ls-files", "-z", "--cached", "--others", "--exclude-standard").split("\0")
    return sorted({path for path in listed if path and is_markdown(path) and (project.root / path).is_file()})


def holding(matcher: Matcher, found: Sequence[Ceiling], paths: Sequence[str]) -> dict[str, Ceiling]:
    """The one ceiling of each document, as the gate finds it. Two ceilings over one are the gate's own
    failure, which D1 relays: a check that meets it could not look."""
    try:
        return modes._holding(matcher, found, paths)
    except ConfigurationFailure as exc:
        raise CouldNotRun(messages.d0_refused()) from exc


def lifted(matcher: Matcher, found: Sequence[Departure], paths: Sequence[str]) -> dict[str, dict[str, int]]:
    """The ceilings that the departures lift for each document, each with the number of its first entry."""
    return modes._lifted(matcher, found, paths)


# ---------------------------------------------------------------- the lines of the scan and of the report

DATE = r"\d{4}-\d{2}-\d{2}"
NUMBER = r"\d{1,3}(?:,\d{3})*"
DAY = re.compile(
    rf"(?P<day>{DATE}) (?P<name>[a-z0-9-]+): (?:no document|\d+ document\(s\) at the day's last commit,"
    rf" the longest of the day (?P<path>.+?) at (?P<longest>{NUMBER}))"
)
OVER = re.compile(
    rf"(?P<note>note: )?(?P<path>.+?): (?P<length>{NUMBER}) characters,"
    rf" over the ceiling '(?P<name>[a-z0-9-]+)'"
    rf" of (?P<max>{NUMBER}) by (?P<by>{NUMBER})"
)


def number(text: str) -> int:
    return int(text.replace(",", ""))


@dataclass(frozen=True, slots=True)
class Data:
    """What the report says of one ceiling over its days: its first and last day with data, the longest
    document of those days, and the rule of thumb over it. No document: `longest` and `thumb` are None."""

    first: datetime.date
    last: datetime.date
    longest: int | None
    path: str | None
    thumb: int | None

    @property
    def days(self) -> int:
        return (self.last - self.first).days


def report_data(lines: Sequence[str], ends: Mapping[str, datetime.date | None]) -> dict[str, Data]:
    """For each ceiling of `ends`, its data from the report's day lines up to its last day, or to the last
    commit where that is None. The report has no end of its own: it reads up to the last commit, so a window
    that ends before is read from its days alone."""
    days: dict[str, list[tuple[datetime.date, str | None, int | None]]] = {}
    for line in lines:
        if held := DAY.fullmatch(line):
            day = datetime.date.fromisoformat(held["day"])
            length = number(held["longest"]) if held["longest"] else None
            days.setdefault(held["name"], []).append((day, held["path"], length))
    found: dict[str, Data] = {}
    for name, end in ends.items():
        within = [each for each in days.get(name, []) if end is None or each[0] <= end]
        if not within:
            continue
        top = longest(
            [(path, length) for _, path, length in within if path is not None and length is not None]
        )
        found[name] = Data(
            within[0][0],
            within[-1][0],
            top[1] if top else None,
            top[0] if top else None,
            rule_of_thumb(top[1]) if top else None,
        )
    return found


@dataclass(frozen=True, slots=True)
class Over:
    """A document over its ceiling, as the scan says it: a finding, or a note while the level is warning."""

    path: str
    length: int
    name: str
    max: int
    note: bool


def overs(lines: Sequence[str]) -> list[Over]:
    """The documents over a ceiling, from the scan's headline and note lines."""
    found = []
    for line in lines:
        text = line.removeprefix("RED: ")
        if (held := OVER.match(text)) and (held["note"] or line.startswith("RED: ")):
            found.append(
                Over(
                    held["path"],
                    number(held["length"]),
                    held["name"],
                    number(held["max"]),
                    bool(held["note"]),
                )
            )
    return found


def by_window(project: Project, found: Sequence[Ceiling], to_its_end: bool = True) -> dict[str, Data]:
    """The report over each ceiling's own window, from its first day to its last, or to the last commit where
    `to_its_end` is false: one run of the report for each first day that the ceilings name. A report that
    cannot run stops the check that asked."""
    data: dict[str, Data] = {}
    for start in sorted({ceiling.window.start for ceiling in found}):
        ran = project.script(SCAN, "--scan", "--since", start.isoformat())
        if ran.code != 0:
            raise CouldNotRun(messages.d0_no_report(ran.lines[0] if ran.lines else ""))
        ends = {c.name: c.window.end if to_its_end else None for c in found if c.window.start == start}
        data |= report_data(ran.lines, ends)
    return data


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
    """The lines that call the scan, in the CI files and in the files they name, one level deep. The history
    report is no scan."""
    ci = files(project)
    whole = "\n".join(ci.values())
    called = [p for p in project.tracked if p in whole and p not in ci and not is_markdown(p)]
    called = [path for path in called if not (project.root / path).is_dir()]  # a submodule is a folder
    name = SCAN.removesuffix(".sh")
    lines = {
        path: [line for line in text.split("\n") if name in line and "--since" not in line]
        for path, text in {**texts(project, called), **ci}.items()
    }
    return {path: found for path, found in lines.items() if found}
