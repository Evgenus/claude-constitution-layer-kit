"""What the checks of the module's setup read: the module's own dials, through the gate's own reader; the
policies and the documents each record policy governs, by the gate's own index and its own test of what a
record is; and the project's CI files. The index is built in a copy of the project, so that what it lists is
what the gate lists there."""

from __future__ import annotations

import re
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass

from constitution_layer_kit.diagnose.model import CouldNotRun, NothingToLookAt
from constitution_layer_kit.diagnose.project import Project
from constitution_layer_kit.envelope import envelope_bounds, parse_envelope
from constitution_layer_kit.errors import ConfigurationFailure
from constitution_layer_kit.index import Index, build_index
from constitution_layer_kit.model import Envelope
from constitution_layer_kit.repository import is_markdown

from . import dials, messages
from .checks import examine
from .model import RecordDials

SCAN = "check-decision-record.sh"
SESSION_START = "session-start.sh"
CARRIED = ("stakes", "decider")  # what a record adds to the envelope, by which one is known anywhere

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


def own(project: Project) -> RecordDials:
    """The module's dials. Settings the module refuses stop the check that reads them: D1 gives the line."""
    try:
        return dials.parse(as_written(project))
    except ConfigurationFailure as exc:
        raise CouldNotRun(messages.d0_refused()) from exc


def named(project: Project) -> tuple[str, ...]:
    """The record policies the dial names; none is a check with nothing to look at."""
    found = own(project).record_policies
    if not found:
        raise NothingToLookAt(messages.d0_no_record_policy())
    return found


@dataclass(frozen=True, slots=True)
class Indexed:
    """The project as the gate sees it: its index, and the record policy of each record."""

    index: Index
    records: Mapping[str, str]  # each decision record, by its path, with the record policy that governs it
    envelopes: Mapping[str, Envelope]  # the envelope of every Markdown file the index lists
    texts: Mapping[str, str]  # the text of each of them


def indexed(project: Project) -> Indexed:
    """The gate's index of the copy, and its own test of what a record is. Settings or a tree the gate
    refuses stop the check: D1 gives the line."""
    policies = named(project)
    assert project.dials is not None  # `named` read them
    root_policy = project.dials.root_policy
    if root_policy is None:
        raise NothingToLookAt(messages.d0_no_root_policy())
    try:
        index = build_index(project.copy, project.dials, root_policy, project.matcher)
        texts = dict(index.documents())
    except ConfigurationFailure as exc:
        raise CouldNotRun(messages.d0_refused()) from exc
    records = {}
    for path, text in texts.items():
        policy = examine(index, policies, path, text).policy
        if policy is not None:
            records[path] = policy
    return Indexed(index, records, {path: parse_envelope(text) for path, text in texts.items()}, texts)


KEY = re.compile(r"(?m)^([A-Za-z_][\w-]*)[ \t]*:")  # a key at the top of a YAML block


def keys_of(text: str) -> set[str]:
    """The keys at the top of a document's envelope, as they stand in its lines: a key with no value, which
    YAML reads as nothing, counts too. A document with no envelope has none."""
    bounds = envelope_bounds(text)
    if bounds is None or bounds.yaml_end is None:
        return set()
    return set(KEY.findall(text[bounds.yaml_start : bounds.yaml_end]))


def carries(text: str) -> bool:
    """Whether a document's envelope holds both keys a record adds, whatever their values."""
    return set(CARRIED) <= keys_of(text)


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
