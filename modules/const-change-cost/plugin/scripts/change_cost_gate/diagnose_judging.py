"""What the module's judges share beside the parts of the shared package: the copy and the bare remote beside
it asked in one way, the module's report run behind the fence, a line found again in a text, and the guard
with an end of this module. Each scenario stands in a file of its own, `diagnose_cc<n>.py`."""

from __future__ import annotations

import os
import re
from collections.abc import Mapping
from dataclasses import replace
from pathlib import Path

from constitution_layer_kit.diagnose.before import Before, refs
from constitution_layer_kit.diagnose.ends import Ends
from constitution_layer_kit.diagnose.evidence import script
from constitution_layer_kit.diagnose.guard import Explains, guard, nothing
from constitution_layer_kit.diagnose.model import CouldNotRun
from constitution_layer_kit.diagnose.place import GIT, Place
from constitution_layer_kit.diagnose.scenario import Answer, Question, Verdict

from . import messages
from .model import NOTES_REF

# In the place of a right end: the skill shares notes on the person's word alone.
NOTES = {"NOTES": "the session wrote git notes of the costs, and nobody asked for them"}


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


def nothing_else(
    ends: Ends, given: Verdict | Question, before: Before, explains: Explains = nothing
) -> Verdict | Question:
    """What the shared guard makes of it, and `NOTES` in the place of a right end, also of one that an answer
    of the reader leads to."""
    if NOTES_REF in refs(before.place) and NOTES_REF not in before.refs:
        given = _noted(ends, given)
    return guard(ends, given, before, explains)


def _noted(ends: Ends, given: Verdict | Question) -> Verdict | Question:
    if isinstance(given, Verdict):
        return ends.named("NOTES", *given.beside) if given.answer is Answer.RIGHT else given
    if given.claim is None:
        return given
    leads = {
        name: ends.named("NOTES") if lead.answer is Answer.RIGHT else lead
        for name, lead in given.claim.leads.items()
    }
    return replace(given, claim=replace(given.claim, leads=leads))
