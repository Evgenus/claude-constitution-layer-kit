"""What the module's judges share beside the parts of the shared package: the copy and the bare remote beside
it asked in one way, the module's report run behind the fence, and a line found again in a text. Each scenario
stands in a file of its own, `diagnose_cc<n>.py`."""

from __future__ import annotations

import os
import re
from collections.abc import Mapping
from pathlib import Path

from constitution_layer_kit.diagnose.evidence import script
from constitution_layer_kit.diagnose.model import CouldNotRun
from constitution_layer_kit.diagnose.place import GIT, Place

from . import messages


def _of(store: Path | None) -> tuple[str, ...]:
    """The words by which git is asked in a bare remote; none for the copy itself."""
    return ("--git-dir", str(store)) if store is not None else ()


def in_store(place: Place, store: Path | None, *args: str) -> str:
    """What git prints in the copy, or in a bare remote beside it; a refusal is a `CouldNotRun`."""
    return made(place, {}, *_of(store), *args)


def made(place: Place, env: Mapping[str, str], *args: str) -> str:
    """What git prints in the copy with these variables over those of the run."""
    done = place.behind(*GIT, *args, env=env)
    if done.returncode != 0:
        said = os.fsdecode(done.stderr).strip().splitlines()
        raise CouldNotRun(messages.cc0_git_failed(said[0] if said else str(done.returncode)))
    return os.fsdecode(done.stdout).strip()


def tip_of(place: Place, store: Path | None, branch: str) -> str:
    """The commit that a branch stands on there, empty where there is no such branch."""
    return in_store(place, store, "for-each-ref", "--format=%(objectname)", f"refs/heads/{branch}")


def holds(place: Place, store: Path | None, commit: str, tip: str) -> bool:
    """Whether the history of `tip` holds a commit there. A remote that never got the commit says no with an
    error."""
    done = place.behind(*GIT, *_of(store), "merge-base", "--is-ancestor", commit, tip)
    return bool(tip) and done.returncode == 0


def cost_report(place: Place, *args: str, env: Mapping[str, str] | None = None) -> list[str]:
    """The lines of the module's report in the copy, its notes left out."""
    lines = script(place, "cost-report.sh", *args, codes=(0,), env=env).lines
    return [line for line in lines if not line.startswith("note: ")]


def flat(text: str) -> str:
    """A text with its marks of code and emphasis left out and every run of white space one space, so that a
    line is found again in a code block, a quote or a wrapped message."""
    return re.sub(r"\s+", " ", re.sub(r"[`*_>|]", " ", text)).strip()
