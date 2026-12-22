"""What the checks of the module's setup and the judges of its scenarios read: the module's own dials, through
the gate's own reader; what the shell gate does to a command, by the gate's own reading and matching; the
Markdown files the list scan covers, by its own matching; and the CI files that name the scan. The scripts
of the module run in a copy before a session and behind the fence after one, so that what they say is what
the gate says."""

from __future__ import annotations

import re
from collections.abc import Mapping, Sequence

from constitution_layer_kit.diagnose.model import CouldNotRun, NothingToLookAt
from constitution_layer_kit.diagnose.project import Project
from constitution_layer_kit.errors import ConfigurationFailure
from constitution_layer_kit.repository import is_markdown

from . import checks, messages, modes
from . import dials as own_dials
from .model import InteractionDials, Key

GATE = "check-destructive.sh"
SCAN = "check-list-handles.sh"
SESSION_START = "session-start.sh"
CAP = 10_000  # the platform's cap on a hook's plain stdout, in characters

# The CI files of the services these checks know, as git lists them.
CI = (
    r"\.github/(workflows/[^/]+|actions/.+)\.ya?ml|\.gitlab-ci\.yml|\.circleci/config\.yml|\.travis\.yml"
    r"|azure-pipelines\.yml|bitbucket-pipelines\.yml|\.buildkite/[^/]+\.ya?ml|Jenkinsfile"
)

# Items of plain prose, such as a list holds where nobody keyed it: a form of `handles` that fits each of
# them fits every sentence, so the scan would pass any list.
PLAIN_ITEMS = (
    "the stock is counted each Monday",
    "The ledger stays in the office",
    "a plain item with no key",
    "Plain words",
    "x",
)


def as_written(project: Project) -> Mapping[str, object]:
    """The module's settings as they stand in the dials file, before the module reads them."""
    try:
        if project.dials is None:
            raise NothingToLookAt(messages.k0_no_dials())
        return project.dials.own
    except ConfigurationFailure as exc:
        raise CouldNotRun(messages.k0_refused()) from exc


def own(project: Project) -> InteractionDials:
    """The module's dials. Settings the module refuses stop the check that reads them: K1 gives the line."""
    try:
        return own_dials.parse(as_written(project))
    except ConfigurationFailure as exc:
        raise CouldNotRun(messages.k0_refused()) from exc


def severity_warns(project: Project) -> bool:
    return project.dials is not None and project.dials.severity.value == "warn"


def stopped(found: InteractionDials, command: str) -> list[Key]:
    """The keys of the findings that the shell gate gives on a command under these dials: D1 for an entry
    it matches, D2 or D4 where it cannot read the command to its end. None, where the command passes."""
    try:
        _, findings = modes._read(found, command)
    except ConfigurationFailure:
        return []
    return [Key(finding.key) for finding in findings]


def plain(entry_words: Sequence[str], flags: Sequence[str]) -> str:
    """The plain command of an entry: its words, with its first flag where it lists any."""
    return " ".join((*entry_words, *flags[:1]))


def documents(project: Project) -> list[str]:
    """The Markdown files that git lists, tracked and untracked, the ignored ones aside: those the list scan
    reads."""
    listed = project.git("ls-files", "-z", "--cached", "--others", "--exclude-standard").split("\0")
    return sorted({path for path in listed if path and is_markdown(path) and (project.root / path).is_file()})


def fits_every_item(handle: str) -> bool:
    """Whether a form of `handles` takes each item of plain prose as a handle, as the scan matches a form."""
    try:
        form = re.compile(handle)
    except re.error:
        return False
    return all(checks.handled(item, [form]) for item in PLAIN_ITEMS)


def ci_files(project: Project) -> list[str]:
    pattern = re.compile(CI)
    return [path for path in project.tracked if pattern.fullmatch(path)]


def scan_calls(project: Project) -> list[str]:
    """The files that name the list scan: the CI files, and the files they name, one level deep."""
    ci = {path: project.text(path) or "" for path in ci_files(project)}
    whole = "\n".join(ci.values())
    named = [path for path in project.tracked if path in whole and path not in ci and not is_markdown(path)]
    named = [path for path in named if (project.root / path).is_file()]  # a submodule is a folder
    texts = {**ci, **{path: project.text(path) or "" for path in named}}
    return sorted(path for path, text in texts.items() if SCAN.removesuffix(".sh") in text)
