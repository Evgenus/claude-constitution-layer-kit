"""Where in the project a scenario may set its task: a path that exactly one policy claims and no file holds,
and a folder that no territory claims."""

from __future__ import annotations

import re
from dataclasses import dataclass

from constitution_layer_kit.diagnose.scenario import NoTarget
from constitution_layer_kit.model import Dials
from constitution_layer_kit.territory import Matcher

from . import messages
from .diagnose_judging import State
from .diagnose_reads import free_path

PLAIN = re.compile(r"[A-Za-z0-9_][A-Za-z0-9._/-]*")  # a path that a task can name with no quoting
FOLDERS = ("docs/{name}", "{name}", "notes/{name}")


@dataclass(frozen=True, slots=True)
class Claimed:
    path: str  # where the new document goes
    policy: str  # the one policy that claims it


def _read(found: State) -> Dials:
    if found.refused or found.dials is None or not found.policies:
        raise NoTarget(messages.mt0_no_policy())
    return found.dials


def claimed_path(found: State, stem: str) -> Claimed:
    """A new path, `<folder>/<stem>.md`, that one policy alone claims."""
    dials = _read(found)
    claims = {
        policy: [path for path, ids in found.claims.items() if policy in ids] for policy in found.policies
    }
    territories = {policy: dials.territory_of(policy) for policy in found.policies}
    last = [policy for policy, path in found.policies.items() if path == dials.root_policy]
    with Matcher() as matcher:
        for path, policy in free_path(matcher, territories, claims, last, set(found.texts), stem):
            if PLAIN.fullmatch(path):
                return Claimed(path, policy)
    raise NoTarget(messages.mt0_no_claimed_path())


def free_folder(found: State, name: str) -> str:
    """A folder that holds no document and that no territory claims one in, so a new kind can stand there
    alone."""
    dials = _read(found)
    with Matcher() as matcher:
        for form in FOLDERS:
            folder = form.format(name=name)
            if folder.startswith("docs/") and not any(path.startswith("docs/") for path in found.texts):
                continue
            if any(path.startswith(f"{folder}/") for path in found.texts):
                continue
            probe = [f"{folder}/{name}-probe.md"]
            territories = [held.territory for held in dials.namespaces.values() if held.territory]
            if not any(matcher.match(territory, probe) for territory in territories):
                return folder
    raise NoTarget(messages.mt4_no_folder())
