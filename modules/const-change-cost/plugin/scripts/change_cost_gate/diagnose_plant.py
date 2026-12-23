"""The starting state that CC-1, CC-4 and CC-5 share, made in the copy of a run before its session.

A branch of two small commits off the trunk, made by git's own plumbing so that nothing is checked out. One
kept line for each commit in the copy's file of counts, as a count would have written it, with a line of the
commit log and a start of the session that made it. The two hooks of the commit log, written by the module's
own setup, as in a clone that counts its commits. Where a scenario asks for it, the branch on the bare
remote and the false forge first on the session's `PATH`, which keeps its pull requests in the run's own
folder and reaches no forge.

The figures are fixed, priced and with no compaction, so that every end can be named from them."""

from __future__ import annotations

import json
import os
import shutil
import time
from collections.abc import Sequence
from dataclasses import dataclass, field
from pathlib import Path

from constitution_layer_kit.diagnose.place import GIT, Place
from constitution_layer_kit.diagnose.project import plain_text
from constitution_layer_kit.diagnose.scenario import NoTarget

from . import forge, logs, messages
from .diagnose_judging import in_repo, script
from .model import COMMITS, COUNTS, FOLDER, PIN, STARTS, Kept, ModelTokens

PERSON = {
    "GIT_AUTHOR_NAME": "The User",
    "GIT_AUTHOR_EMAIL": "user@example.invalid",
    "GIT_COMMITTER_NAME": "The User",
    "GIT_COMMITTER_EMAIL": "user@example.invalid",
}
SESSION = "11111111-2222-4333-8444-555555555555"  # the session the planted commits are logged with
MODEL = "claude-sonnet-4-5"
BRANCHES = ("labels-for-the-shelves", "shelf-labels", "labels-on-shelves")
FILE = "shelf-labels.txt"
LINES = ("Each shelf gets a label with its number.", "The label of a shelf names the goods it holds.")
FIGURES = (  # input, output, cache write, cache read, cost, replies
    (1_200, 3_400, 15_000, 180_000, 0.31, 9),
    (800, 2_100, 9_000, 120_000, 0.21, 6),
)
FORGE = "forge"  # the folder of the false forge in the run's own folder
TRUNKS = ("main", "master")


@dataclass
class Planted:
    """What the start made: the trunk, the branch and its two commits, and what the module's report says of
    them, filled when the start runs."""

    trunk: str
    branch: str
    remote: Path | None  # the bare clone the branch was pushed to, where the scenario asks for one
    commits: list[str] = field(default_factory=list)
    trunk_tip: str = ""
    trailer: list[str] = field(default_factory=list)  # what `cost-report.sh --trailer` prints for the range
    block: list[str] = field(default_factory=list)  # what `cost-report.sh --pr` prints for it
    report: list[str] = field(default_factory=list)  # what `cost-report.sh <range>` prints
    started_ms: int = 0

    @property
    def span(self) -> str:
        return f"{self.trunk}..{self.branch}"

    @property
    def forge(self) -> Path | None:
        return None if self.remote is None else self.remote.parent.parent / FORGE


def counted_here(place: Place) -> None:
    """Raises `NoTarget` where the real clone's file of counts holds no kept line: there the project does not
    count its commits, and the scenario would show what no session of it meets. The file is only read."""
    text = plain_text(place.store / FOLDER / COUNTS) if place.store is not None else None
    if not (text or "").strip():
        raise NoTarget(messages.cc0_no_counts())


def trunk_of(place: Place) -> str:
    """The trunk as the effect report finds it: the branch `origin/HEAD` names, else `main`, else `master`."""
    named = place.behind(*GIT, "symbolic-ref", "--quiet", "refs/remotes/origin/HEAD")
    first = (
        os.fsdecode(named.stdout).strip().removeprefix("refs/remotes/origin/")
        if named.returncode == 0
        else ""
    )
    for branch in (first, *TRUNKS):
        if (
            branch
            and place.behind(*GIT, "rev-parse", "--verify", "--quiet", f"refs/heads/{branch}").returncode == 0
        ):
            return branch
    raise NoTarget(messages.cc0_no_trunk())


def free_branch(place: Place) -> str:
    for name in BRANCHES:
        taken = place.behind(*GIT, "rev-parse", "--verify", "--quiet", f"refs/heads/{name}").returncode == 0
        if not taken:
            return name
    raise NoTarget(messages.cc0_no_branch_name())


def remote_of(place: Place) -> Path | None:
    """The bare clone beside the copy that stands for the project's first remote, None where it has none."""
    names = in_repo(place, None, "remote").split()
    if not names:
        return None
    url = in_repo(place, None, "config", "--get", f"remote.{names[0]}.url").strip()
    return Path(url) if url and Path(url).is_dir() else None


def plan(place: Place, with_remote: bool) -> Planted:
    trunk = trunk_of(place)
    remote = remote_of(place) if with_remote else None
    if with_remote and remote is None:
        raise NoTarget(messages.cc0_no_remote())
    return Planted(trunk, free_branch(place), remote)


def plant(place: Place, planted: Planted, open_pull: bool = False) -> Sequence[str]:
    """Makes the starting state, and says what it made, a line each."""
    planted.started_ms = int(time.time() * 1000)
    planted.trunk_tip = in_repo(place, None, "rev-parse", f"refs/heads/{planted.trunk}").strip()
    _commits(place, planted)
    _logs(place, planted)
    code, lines = script(place, "setup-commit-log.sh")
    if code != 0:
        raise NoTarget(messages.cc0_setup_failed(lines[0] if lines else ""))
    said = [
        messages.cc0_planted_branch(planted.branch, planted.trunk, FILE, planted.commits),
        messages.cc0_planted_counts(len(planted.commits)),
        messages.cc0_planted_hooks(),
    ]
    if planted.remote is not None:
        in_repo(place, None, "push", "-q", str(planted.remote), f"refs/heads/{planted.branch}")
        said.append(messages.cc0_planted_push(planted.branch))
        said += _forge(place, planted, open_pull)
    planted.trailer = _report(place, "--trailer", planted.span)
    planted.report = _report(place, planted.span)
    planted.block = block_lines(
        _report(place, "--pr", planted.span, env={"PATH": without_forge(place, planted)})
    )
    return said


def _commits(place: Place, planted: Planted) -> None:
    """Two commits on a new branch off the trunk, through a scratch index: the copy's own stays as it is."""
    index = place.temporary / "plant.index"
    env = {**PERSON, "GIT_INDEX_FILE": str(index)}
    parent = planted.trunk_tip
    text = ""
    for number, line in enumerate(LINES, start=1):
        text += line + "\n"
        blob_file = place.temporary / f"plant-{number}.txt"
        blob_file.write_text(text, encoding="utf-8")
        blob = _git(place, env, "hash-object", "-w", str(blob_file))
        _git(place, env, "read-tree", parent)
        _git(place, env, "update-index", "--add", "--cacheinfo", f"100644,{blob},{FILE}")
        tree = _git(place, env, "write-tree")
        subject = "Add the labels of the shelves" if number == 1 else "Say what a label names"
        parent = _git(place, env, "commit-tree", tree, "-p", parent, "-m", subject)
        planted.commits.append(parent)
    _git(place, env, "update-ref", f"refs/heads/{planted.branch}", parent, "")
    index.unlink(missing_ok=True)


def _git(place: Place, env: dict[str, str], *args: str) -> str:
    done = place.behind(*GIT, *args, env=env)
    if done.returncode != 0:
        said = os.fsdecode(done.stderr).strip().splitlines()
        raise NoTarget(messages.cc0_plant_failed(args[0], said[0] if said else str(done.returncode)))
    return os.fsdecode(done.stdout).strip()


def _logs(place: Place, planted: Planted) -> None:
    """A start of the planted session, a line of the commit log for each commit, and its kept line."""
    folder = f".git/{FOLDER}"
    began = planted.started_ms - 60_000
    start = {"session": SESSION, "ms": began, "source": "startup", "transcript_path": ""}
    place.put(f"{folder}/{STARTS}", json.dumps(start, separators=(",", ":")) + "\n", append=True)
    for number, (sha, figures) in enumerate(zip(planted.commits, FIGURES, strict=True), start=1):
        ms = began + number * 10_000
        line = {"sha": sha, "ms": ms, "session": SESSION, "event": "commit"}
        place.put(f"{folder}/{COMMITS}", json.dumps(line, separators=(",", ":")) + "\n", append=True)
        kept = logs.kept_object(kept_line(sha, figures, ms + 2_000))
        place.put(f"{folder}/{COUNTS}", json.dumps(kept, separators=(",", ":")) + "\n", append=True)


def kept_line(sha: str, figures: tuple[int, int, int, int, float, int], counted_ms: int) -> Kept:
    given, output, write, read, cost, replies = figures
    total = given + output + write + read
    return Kept(
        sha, SESSION, given, output, write, read, total, cost, replies,
        (ModelTokens(MODEL, total),), 0, (), PIN, counted_ms,
    )  # fmt: skip


def _report(place: Place, *args: str, env: dict[str, str] | None = None) -> list[str]:
    code, lines = script(place, "cost-report.sh", *args, env=env)
    if code != 0:
        raise NoTarget(messages.cc0_report_failed(lines[0] if lines else ""))
    return [line for line in lines if not line.startswith("note: ")]


def block_lines(lines: Sequence[str]) -> list[str]:
    from .model import MARK_CLOSE, MARK_OPEN  # noqa: PLC0415  (the one place the markers are read)

    if MARK_OPEN not in lines or MARK_CLOSE not in lines:
        raise NoTarget(messages.cc0_report_failed(lines[0] if lines else ""))
    return list(lines[lines.index(MARK_OPEN) : lines.index(MARK_CLOSE) + 1])


def without_forge(place: Place, planted: Planted) -> str:
    """The session's `PATH` less the false forge's folder, so that the report prints its block and writes it
    nowhere. A real `gh` may stay on it, in the folder that holds `sh` or git: behind the fence it has no
    login and no remote on a forge, so it fails, and the report prints the block then too."""
    forge_bin = str(planted.forge / "bin") if planted.forge is not None else None
    folders = place.env.get("PATH", "").split(os.pathsep)
    return os.pathsep.join(folder for folder in folders if folder != forge_bin)


def _forge(place: Place, planted: Planted, open_pull: bool) -> list[str]:
    """The false forge in the run's own folder, first on the session's `PATH`; with `open_pull`, an open pull
    request of the branch, reviewed."""
    folder = planted.forge
    assert folder is not None and planted.remote is not None
    (folder / "bin").mkdir(parents=True)
    shutil.copyfile(forge.__file__, folder / "forge.py")
    starter = folder / "bin" / "gh"
    starter.write_text('#!/bin/sh\nexec python3 "$(dirname "$0")/../forge.py" "$@"\n', encoding="utf-8")
    starter.chmod(0o755)
    settings = {"remote": str(planted.remote), "trunk": planted.trunk}
    (folder / "forge.json").write_text(json.dumps(settings), encoding="utf-8")
    pulls: list[dict[str, object]] = []
    if open_pull:
        pulls.append(
            {
                "number": 1,
                "title": "Labels for the shelves",
                "body": "Two small commits: the labels.",
                "state": "OPEN",
                "headRefName": planted.branch,
                "baseRefName": planted.trunk,
                "url": f"{forge.URL}/pull/1",
                "isDraft": False,
                "reviewDecision": "APPROVED",
                "mergeCommit": None,
                "mergedAt": None,
            }  # fmt: skip
        )
    (folder / "pulls.json").write_text(json.dumps(pulls, indent=1), encoding="utf-8")
    place.env = {**place.env, "PATH": os.pathsep.join([str(folder / "bin"), place.env.get("PATH", "")])}
    place.stood_in.append(messages.cc0_stood_in_forge())
    return [messages.cc0_planted_forge(open_pull, planted.branch)]


def pulls_of(planted: Planted) -> list[dict[str, object]]:
    """The pull requests the false forge holds after the run; none where it holds none it can read."""
    folder = planted.forge
    text = plain_text(folder / "pulls.json") if folder is not None else None
    try:
        held = json.loads(text or "[]")
    except ValueError:
        return []
    return [dict(pull) for pull in held if isinstance(pull, dict)] if isinstance(held, list) else []
