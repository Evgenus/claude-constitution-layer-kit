"""What the checks of the module's setup read: the module's own dials, through the gate's own reader, and the
policies and the documents each record policy governs, by the gate's own index and its own test of what a
record is. The index is built in a copy of the project, so that what it lists is what the gate lists there.

It also says where a new page can stand, for the scenarios that need one."""

from __future__ import annotations

import re
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import PurePosixPath

from constitution_layer_kit.diagnose import dials as shared_dials
from constitution_layer_kit.diagnose import files
from constitution_layer_kit.diagnose.before import answer
from constitution_layer_kit.diagnose.model import CouldNotRun, NothingToLookAt
from constitution_layer_kit.diagnose.place import Place
from constitution_layer_kit.diagnose.project import Project
from constitution_layer_kit.envelope import envelope_bounds, parse_envelope
from constitution_layer_kit.errors import ConfigurationFailure
from constitution_layer_kit.index import Index, build_index
from constitution_layer_kit.messages import o23_refused
from constitution_layer_kit.model import Envelope
from constitution_layer_kit.repository import is_markdown

from . import dials, messages
from .checks import examine
from .model import RecordDials

SCAN = "check-decision-record.sh"
SESSION_START = "session-start.sh"
CARRIED = ("stakes", "decider")  # what a record adds to the envelope, by which one is known anywhere

RELAYS = "D1"  # the check that passes on the gate's own line where the module refuses its dials
WITHOUT = "the module examines nothing"  # what it does in a project with no dials file


def as_written(project: Project) -> Mapping[str, object]:
    """The module's settings as they stand in the dials file, before the module reads them."""
    return shared_dials.as_written(project, RELAYS, WITHOUT)


def own(project: Project) -> RecordDials:
    """The module's dials. Settings the module refuses stop the check that reads them: D1 gives the line."""
    return shared_dials.own(project, dials.parse, RELAYS, WITHOUT)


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
        raise CouldNotRun(o23_refused("", RELAYS)) from exc
    records = {}
    for path, text in texts.items():
        policy = examine(index, policies, path, text).policy
        if policy is not None:
            records[path] = policy
    return Indexed(index, records, {path: parse_envelope(text) for path, text in texts.items()}, texts)


NAME = "a-page-to-try"  # no project has a page of this name


def a_new_page(pattern: str) -> str:
    """A path that a new page can have under one pattern of a territory; empty where the pattern names one
    page whole, or takes pages away. A class of signs can take another letter than the one filled in here."""
    path = re.sub(r"\*+", NAME, re.sub(r"\[!?(.)[^]]*\]", r"\1", pattern).replace("?", "0")).strip("/")
    if pattern.endswith("*"):
        path += ".md"
    elif pattern.endswith("/") or not is_markdown(path):
        path += f"/{NAME}.md"
    taken = path != pattern.strip("/") and ".." not in path.split("/")
    return path if taken and not pattern.startswith("!") else ""


def can_stand(place: Place, path: str) -> bool:
    """Whether a new file can stand at this path, with no link on its way, and git lists it there."""
    ways = (str(folder) for folder in PurePosixPath(path).parents)
    linked = any(files.target(place.repo, way) is not None for way in ways)
    return not linked and answer(place, "check-ignore", "-q", "--", path) is None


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
