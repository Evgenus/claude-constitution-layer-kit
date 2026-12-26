"""What the checks of the module's setup and the judges of its scenarios read: the module's own dials, through
the gate's own reader; the policies and what each territory claims, by the shared index the gate builds; and a
path that one policy alone claims. The scan runs as a script, in a copy before a session and behind the fence
after one, so that what it says is what the gate says.

The index is built in the copy, which stands at the last commit with the dials file as it is: the scan of D1
reads the same files."""

from __future__ import annotations

import os
import re
from collections.abc import Collection, Iterator, Mapping, Sequence

import yaml
from constitution_layer_kit import identity
from constitution_layer_kit.diagnose import dials as shared_dials
from constitution_layer_kit.diagnose.model import CouldNotRun, NothingToLookAt
from constitution_layer_kit.diagnose.project import Project
from constitution_layer_kit.errors import ConfigurationFailure
from constitution_layer_kit.index import Index, build_index
from constitution_layer_kit.messages import o23_refused
from constitution_layer_kit.model import Dials
from constitution_layer_kit.repository import is_markdown
from constitution_layer_kit.territory import Matcher

from . import dials, messages

RELAYS = "D1"  # the check that passes on the gate's own line where the module refuses its settings
WITHOUT = "nothing is claimed and the module checks nothing"  # what a project with no dials file gets


def read_dials(project: Project) -> Dials:
    """The keys every gate reads and the module's own, as the gate reads them. Settings that the module
    refuses stop the check that reads them: D1 gives the line."""
    shared_dials.own(project, dials.parse, RELAYS, WITHOUT)
    found = project.dials
    if found is None:  # `own` said so already
        raise NothingToLookAt(WITHOUT)
    return found


def index(project: Project) -> Index:
    """The policies of the copy and what each territory claims, as the gate's scan finds them. With no root
    policy nothing is claimed, and the scan says so."""
    found = read_dials(project)
    if found.root_policy is None:
        raise NothingToLookAt(messages.d0_no_root_policy())
    try:
        return build_index(project.copy, found, found.root_policy, project.matcher)
    except ConfigurationFailure as exc:
        raise CouldNotRun(o23_refused(exc.broken.render(), RELAYS)) from exc


def namespace_as_written(project: Project, name: str) -> object:
    """A top-level key of the dials file as YAML reads it, before any gate validates it: None where it is
    not there or the file cannot be read."""
    text = project.text(identity.dials_file())
    try:
        held: object = yaml.safe_load(text or "")
    except (yaml.YAMLError, RecursionError):
        return None
    return held.get(name) if isinstance(held, dict) else None


def claimed_by(matcher: Matcher, territory: Sequence[str], paths: Sequence[str]) -> set[str]:
    """The paths that a territory claims, by the shared matcher the gate uses."""
    return set(matcher.match(list(territory), list(paths))) if territory and paths else set()


# ---------------------------------------------------------------- a path that a pattern names

PROBE = "probe"  # the name a made-up path takes in the place of a wild card


def probes(pattern: str) -> list[str]:
    """Paths of Markdown files that a pattern of a territory may claim, made up from its words: each wild
    card becomes the word `probe`. Whether a path is claimed is asked of the matcher, never assumed."""
    plain = pattern.lstrip("/")
    # a class of signs becomes its first sign; one that names the signs it leaves out, a sign it may hold
    plain = re.sub(r"\[([!^]?)([^\]]?)[^\]]*\]", lambda held: "q" if held[1] else held[2] or "a", plain)
    plain = re.sub(r"\\(.)", r"\1", plain.replace("**", PROBE).replace("*", PROBE).replace("?", "a"))
    if not plain or plain.endswith("/"):
        plain += PROBE
    made = [plain] if is_markdown(plain) else [f"{plain}.md", f"{plain}/{PROBE}.md"]
    return [path for path in made if not path.startswith("/") and "//" not in path]


def free_path(
    matcher: Matcher,
    territories: Mapping[str, Sequence[str]],
    claims: Mapping[str, Collection[str]],
    last: Collection[str],
    taken: Collection[str],
    stem: str,
) -> Iterator[tuple[str, str]]:
    """Paths that exactly one policy claims and no file holds, each with that policy: first those beside a
    document that a policy claims, under the name `<stem>.md`, then those made from the patterns. A pattern
    alone does not tell that its folder is a plain one. `claims`: the documents of each policy. The policies
    of `last` come after the others."""
    order = sorted(territories, key=lambda each: (each in last, each))
    near = [
        (os.path.join(folder, f"{stem}.md"), policy)
        for policy in order
        for folder in sorted({os.path.dirname(path) for path in claims.get(policy, ())})
    ]
    made = [
        (path, policy)
        for policy in order
        for pattern in territories[policy]
        if not pattern.startswith("!")
        for plain in probes(pattern)
        for path in (os.path.join(os.path.dirname(plain), f"{stem}.md"), plain)
    ]
    for path, policy in sorted((*near, *made), key=lambda each: each[1] in last):
        holders = [name for name, held in territories.items() if claimed_by(matcher, held, [path])]
        if path not in taken and holders == [policy]:
            yield path, policy
