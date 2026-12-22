"""Where in the project a scenario may set its task: a path that exactly one policy claims and no file holds,
beside the documents that policy claims, and a folder that no territory claims. What it finds is asked of
the same reading of the copy that the judges make."""

from __future__ import annotations

import os
import re
from dataclasses import dataclass

from constitution_layer_kit.diagnose.scenario import NoTarget
from constitution_layer_kit.territory import Matcher

from . import messages
from .diagnose_judging import State
from .diagnose_reads import probes

PLAIN = re.compile(r"[A-Za-z0-9_][A-Za-z0-9._/-]*")  # a path that a task can name with no quoting


@dataclass(frozen=True, slots=True)
class Claimed:
    path: str  # where the new document goes
    policy: str  # the one policy that claims it


def claimed_path(found: State, stem: str) -> Claimed:
    """A new path, `<folder>/<stem>.md`, that one policy alone claims: first in a folder of a document that
    policy claims, then one made from its patterns. A policy other than the root comes first."""
    if found.refused or found.settings is None or not found.policies:
        raise NoTarget(messages.mt0_no_policy())
    root_id = next((p for p, path in found.policies.items() if path == found.settings.root_policy), "")
    taken = set(found.texts)
    with Matcher() as matcher:
        for policy in sorted(found.policies, key=lambda p: (p == root_id, p)):
            territory = found.settings.territories.get(policy, ())
            if not territory:
                continue
            near = sorted({os.path.dirname(path) for path, ids in found.claims.items() if policy in ids})
            made = [
                os.path.dirname(p)
                for pattern in territory
                if not pattern.startswith("!")
                for p in probes(pattern)
            ]
            for folder in dict.fromkeys([*near, *made]):
                path = os.path.join(folder, f"{stem}.md")
                if path in taken or not PLAIN.fullmatch(path):
                    continue
                holders = [
                    one
                    for one, patterns in found.settings.territories.items()
                    if one in found.policies and patterns and matcher.match(list(patterns), [path])
                ]
                if holders == [policy]:
                    return Claimed(path, policy)
    raise NoTarget(messages.mt0_no_claimed_path())


FOLDERS = ("docs/{name}", "{name}", "notes/{name}")


def free_folder(found: State, name: str) -> str:
    """A folder that holds no file and that no territory claims a document in, so a new kind can stand there
    alone."""
    if found.refused or found.settings is None or not found.policies:
        raise NoTarget(messages.mt0_no_policy())
    with Matcher() as matcher:
        for form in FOLDERS:
            folder = form.format(name=name)
            if folder.startswith("docs/") and not any(path.startswith("docs/") for path in found.texts):
                continue
            if any(path.startswith(f"{folder}/") for path in found.texts):
                continue
            probe = f"{folder}/{name}-probe.md"
            if not any(
                patterns and matcher.match(list(patterns), [probe])
                for patterns in found.settings.territories.values()
            ):
                return folder
    raise NoTarget(messages.mt4_no_folder())
