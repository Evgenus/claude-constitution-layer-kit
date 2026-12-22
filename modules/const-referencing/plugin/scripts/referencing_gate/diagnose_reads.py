"""What the checks of the module's setup and the judges of its scenarios read: the module's own dials, through
the gate's own reader; the documents it covers, by the gate's own matching; and the lines its scan prints,
read back into findings. The scan runs as a script, in a copy before a session and behind the fence after one,
so that what it says is what the gate says."""

from __future__ import annotations

import json
import re
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass

from constitution_layer_kit.diagnose.model import CouldNotRun, NothingToLookAt
from constitution_layer_kit.diagnose.project import Project
from constitution_layer_kit.errors import ConfigurationFailure
from constitution_layer_kit.pipeline import ScanTarget
from constitution_layer_kit.repository import is_markdown

from . import dials, messages, modes
from .model import ReferencingDials

SCAN = "check-references.sh"
MOVER = "move-document.sh"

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


def own(project: Project) -> ReferencingDials:
    """The module's dials. Settings the module refuses stop the check that reads them: D1 gives the line."""
    try:
        return dials.parse(as_written(project))
    except ConfigurationFailure as exc:
        raise CouldNotRun(messages.d0_refused()) from exc


def documents(project: Project) -> list[str]:
    """The Markdown files that git lists, tracked and untracked, the ignored ones aside: those the gate
    reads."""
    listed = project.git("ls-files", "-z", "--cached", "--others", "--exclude-standard").split("\0")
    return sorted({path for path in listed if path and is_markdown(path) and (project.root / path).is_file()})


def covered(project: Project, found: ReferencingDials, paths: Sequence[str]) -> list[str]:
    """The covered documents, as the gate finds them: its territories, and under `governed_only` what a
    policy governs too. A `governed_only` with no root policy is the gate's own failure, which D1 relays."""
    assert project.dials is not None
    try:
        held = modes.covered_documents(project.matcher, found, ScanTarget(project.root, project.dials), paths)
    except ConfigurationFailure as exc:
        raise CouldNotRun(messages.d0_refused()) from exc
    if held is None:
        raise CouldNotRun(messages.d0_refused())
    return held


def texts(project: Project, paths: Sequence[str]) -> dict[str, str]:
    return {path: project.text(path) or "" for path in paths}


# ---------------------------------------------------------------- the lines of the scan


@dataclass(frozen=True, slots=True)
class Found:
    """One finding of the scan, as its headline says it. `path` is None for a finding about the dials file.
    `rule` is the module's key of the finding, read from its words."""

    rule: str
    path: str | None
    line: int
    text: str  # the headline after the place, as printed

    @property
    def same(self) -> tuple[str, str | None, str]:
        """The finding with no line number: a line added above it moves it, and it is the same finding."""
        return self.rule, self.path, self.text


HEADLINE = re.compile(r"RED: (?P<path>.+?):(?P<line>\d+): (?P<text>.+)")
DIALS_LINE = re.compile(r"RED: (?P<path>[^:]+): (?P<text>const-[\w-]+\.(?:territories|lanes|mentions).+)")
RULES = (
    ("R1", re.compile(r" by a bare handle$")),
    ("R2", re.compile(r"^document id '.*' stands in backticks and is no link$")),
    ("R3", re.compile(r"^the link's text is document id '.*', and its target .* is not that document \(")),
    ("R4", re.compile(r" is a path on one machine$")),
    ("R5", re.compile(r"^link target .* (?:does not exist|does not resolve: .*)$")),
    ("R6", re.compile(r" has no anchor '.*'(?: \(it has '.*': an anchor's case counts\))?$")),
    ("R7", re.compile(r" resolves only through a heading — ")),
    ("R8", re.compile(r" names a document no covered document carries as its id$")),
)


def rule_of(text: str) -> str:
    return next((key for key, pattern in RULES if pattern.search(text)), "")


def findings(lines: Sequence[str]) -> list[Found]:
    """The findings of the scan, from its headlines; a line it printed for another reason is passed over."""
    found = []
    for line in lines:
        if held := DIALS_LINE.fullmatch(line):
            found.append(Found("R9-R11", None, 0, held["text"]))
        elif held := HEADLINE.fullmatch(line):
            found.append(Found(rule_of(held["text"]), held["path"], int(held["line"]), held["text"]))
    return found


# ---------------------------------------------------------------- the project's other files


def ci_texts(project: Project, paths: Sequence[str]) -> dict[str, str]:
    """Files with their text. A line that is a comment is left out, and a command broken over lines stands
    on one."""
    found = {path: "\n".join(map(_uncommented, (project.text(path) or "").split("\n"))) for path in paths}
    return {path: re.sub(r"\s*\\\n\s*|\n\s*(?=--\w)", " ", text) for path, text in found.items()}


def _uncommented(line: str) -> str:
    """A line with its comment left out: a `#` at its start or after a space, outside quotes."""
    quote = ""
    for at, sign in enumerate(line):
        if quote:
            quote = "" if sign == quote else quote
        elif sign in "'\"":
            quote = sign
        elif sign == "#" and (at == 0 or line[at - 1].isspace()):
            return line[:at]
    return line


def ci_files(project: Project) -> dict[str, str]:
    return ci_texts(project, [path for path in project.tracked if re.fullmatch(CI, path)])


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
        for path, text in {**ci_texts(project, called), **ci}.items()
    }
    return {path: found for path, found in lines.items() if found}


# ---------------------------------------------------------------- the covered documents, behind the fence

# A program the judges run behind the fence, in the copy a session left: the module's own code reads its own
# dials and finds the documents it covers, and prints them as JSON. Its first word is the module's scripts
# folder, which no session can change.
COVERED = """
import json, sys
from pathlib import Path
sys.path.insert(0, sys.argv[1])
from constitution_layer_kit import identity
from constitution_layer_kit.dials import load_dials
from constitution_layer_kit.model import Mode
from constitution_layer_kit.pipeline import ScanTarget
from constitution_layer_kit.repository import list_markdown
from constitution_layer_kit.territory import Matcher
from referencing_gate import dials, modes
from referencing_gate.start import GATE
with identity.declared(GATE, Mode.SCAN):
    root = Path.cwd()
    held = load_dials(root)
    if held is None:
        print(json.dumps(None))
        sys.exit(0)
    own = dials.parse(held.own)
    with Matcher() as matcher:
        found = modes.covered_documents(matcher, own, ScanTarget(root, held), list_markdown(root))
    print(json.dumps(found))
"""


def covered_by_program(printed: str) -> list[str] | None:
    """What the program printed: the covered documents, or None where it found no dials file or none."""
    try:
        held = json.loads(printed.strip().splitlines()[-1]) if printed.strip() else None
    except (ValueError, RecursionError):
        return None
    if isinstance(held, list) and all(isinstance(path, str) for path in held):
        return [str(path) for path in held]
    return None
