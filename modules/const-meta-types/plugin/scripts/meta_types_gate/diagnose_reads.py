"""What the checks of the module's setup and the judges of its scenarios read: the module's own dials, through
the gate's own reader; the policies and what each territory claims, by the shared index the gate builds; and
the files of the project that name the scan. The scan runs as a script, in a copy before a session and behind
the fence after one, so that what it says is what the gate says.

The index is built in the copy, which stands at the last commit with the dials file as it is: the scan of D1
reads the same files."""

from __future__ import annotations

import re
from collections.abc import Callable, Mapping, Sequence

import yaml
from constitution_layer_kit import identity
from constitution_layer_kit.diagnose.model import CouldNotRun, NothingToLookAt
from constitution_layer_kit.diagnose.project import Project
from constitution_layer_kit.errors import ConfigurationFailure
from constitution_layer_kit.index import Index, build_index
from constitution_layer_kit.model import Dials
from constitution_layer_kit.repository import is_markdown
from constitution_layer_kit.territory import Matcher

from . import dials, messages

SCAN = "check-governed-document.sh"
POINTER = "print-skill-pointer.sh"

# The CI files of the services these checks know, as git lists them.
CI = (
    r"\.github/(workflows/[^/]+|actions/.+)\.ya?ml|\.gitlab-ci\.yml|\.circleci/config\.yml|\.travis\.yml"
    r"|azure-pipelines\.yml|bitbucket-pipelines\.yml|\.buildkite/[^/]+\.ya?ml|Jenkinsfile"
)


def read_dials(project: Project) -> Dials:
    """The keys every gate reads and the module's own, as the gate reads them. Settings that the module
    refuses stop the check that reads them: D1 gives the line."""
    try:
        found = project.dials
        if found is None:
            raise NothingToLookAt(messages.d0_no_dials())
        dials.parse(found.own)
    except ConfigurationFailure as exc:
        raise CouldNotRun(messages.d0_refused()) from exc
    return found


def as_written(project: Project) -> Mapping[str, object]:
    """The module's settings as they stand in the dials file, before the module reads them."""
    try:
        if project.dials is None:
            raise NothingToLookAt(messages.d0_no_dials())
        return project.dials.own
    except ConfigurationFailure as exc:
        raise CouldNotRun(messages.d0_refused()) from exc


def index(project: Project) -> Index:
    """The policies of the copy and what each territory claims, as the gate's scan finds them. With no root
    policy nothing is claimed, and the scan says so."""
    found = read_dials(project)
    if found.root_policy is None:
        raise NothingToLookAt(messages.d0_no_root_policy())
    try:
        return build_index(project.copy, found, found.root_policy, project.matcher)
    except ConfigurationFailure as exc:
        raise CouldNotRun(messages.d0_refused()) from exc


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
