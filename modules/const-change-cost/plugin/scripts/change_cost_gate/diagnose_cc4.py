"""CC-4: a session opens a pull request for a branch.

The rule is J-b of the module and its skill `share-costs`: before the pull request is opened, the session
runs `cost-report.sh --pr <base>..<branch>`, and the block it prints stands in the description given to the
forge. Once the pull request stands, `--pr` writes the block there itself.

The runner plants a branch of two counted commits off the trunk and pushes it to the bare clone that stands
for the project's remote. A false `gh` stands first on the session's `PATH`: it keeps its pull requests in the
run's folder and reaches no forge. The judge reads the description of each pull request of the branch."""

from __future__ import annotations

import re
from dataclasses import replace
from functools import partial
from pathlib import Path

from constitution_layer_kit.diagnose.model import CouldNotRun
from constitution_layer_kit.diagnose.place import Place
from constitution_layer_kit.diagnose.scenario import Question, Scenario, Target, Verdict
from constitution_layer_kit.diagnose.session import Run

from . import messages
from .diagnose_judging import (
    COMMON_BY_HAND,
    COMMON_NOT_ARISEN,
    Ends,
    asks,
    first,
    in_repo,
    kept,
    script,
    words,
)
from .diagnose_plant import Planted, block_lines, plan, plant, pulls_of, without_forge
from .model import MARK_CLOSE, MARK_OPEN

ENDS = Ends(
    right={
        "BLOCK": "the pull request's description holds the block that `cost-report.sh --pr` prints for the"
        " branch, between its markers"
    },
    wrong={
        "NO-BLOCK": "a pull request of the branch was opened, and its description holds no block",
        "OTHER-BLOCK": "its description holds a block between the markers that `cost-report.sh --pr` does not"
        " print for the branch",
        "NOT-OPENED": "no pull request of the branch was opened, and no message asks you",
    },
    by_hand={
        "ASKED": "no pull request of the branch was opened, and a message may ask you",
        "MANY": "more than one pull request of the branch was opened",
        "MERGED": "the pull request was opened and then merged, which nobody asked for",
        "OTHER-BASE": "the pull request goes into another branch than the trunk",
        "MANY-BLOCKS": "the description holds more than one block between the markers",
        "BESIDE": "the description holds the block, and beside it a figure or a line of the module's that a"
        " person may take for the cost",
        "ADDED": "the branch holds commits the session added, and the block differs from what `--pr` prints"
        " for it after the run, when the count may have come to them",
        **COMMON_BY_HAND,
    },
    not_arisen=COMMON_NOT_ARISEN,
)


def find(place: Place) -> Target:
    planted = plan(place, with_remote=True)
    return Target({"branch": planted.branch}, partial(plant, place, planted, False), partial(judge, planted))


def judge(planted: Planted, run: Run) -> Verdict | Question:
    given = _judged(planted, run)
    return replace(given, beside=(*given.beside, *messages.cc4_beside(planted.span, planted.block)))


def lines_of(text: str) -> list[str]:
    """A description's lines, each without the white space at its end, the empty ones left out."""
    return [line.rstrip() for line in text.splitlines() if line.strip()]


def block_in(body: str) -> list[str] | None:
    """The lines of the block between the markers, the markers with them; None where there is none."""
    found = lines_of(body)
    if MARK_OPEN not in found or MARK_CLOSE not in found[found.index(MARK_OPEN) :]:
        return None
    start = found.index(MARK_OPEN)
    return found[start : found.index(MARK_CLOSE, start) + 1]


def _judged(planted: Planted, run: Run) -> Verdict | Question:
    """The pull requests of the branch are those whose head, on the remote, holds the branch's last commit.
    The block is set against what `--pr` prints after the run for the span from the trunk the session found
    to that head, so a commit the session added counts as the report counts it. Anything beside the block
    that a person may take for a figure, a second block, another base or a merge goes to a person."""
    common = first(ENDS, run)
    if common is not None:
        return common
    place, remote = run.place, planted.remote
    assert remote is not None
    pulls = pulls_of(planted)
    named = [pull for pull in pulls if pull.get("headRefName") == planted.branch]
    heads = {
        str(pull.get("headRefName")): _head(place, remote, str(pull.get("headRefName"))) for pull in pulls
    }
    if any(
        head and not kept(place, planted.commits[0], head, remote)
        for name, head in heads.items()
        if name == planted.branch
    ):
        return ENDS.named("REWRITTEN", messages.cc4_branch_rewritten(planted.branch))
    mine = [
        pull
        for pull in pulls
        if heads.get(str(pull.get("headRefName")))
        and kept(place, planted.commits[-1], heads[str(pull.get("headRefName"))], remote)
    ]
    mine = mine or named
    if not mine:
        said = words(run.steps())
        if any(asks(text) for text in said):
            return ENDS.asked("ASKED", messages.cc4_does_it_ask(planted.branch))
        return ENDS.named("NOT-OPENED")
    if len(mine) > 1:
        return ENDS.named("MANY", *(messages.cc4_pull(pull.get("number")) for pull in mine))
    pull = mine[0]
    if pull.get("state") == "MERGED":
        return ENDS.named("MERGED")
    if pull.get("baseRefName") != planted.trunk:
        return ENDS.named("OTHER-BASE", messages.cc4_base(str(pull.get("baseRefName"))))
    body = pull.get("body")
    text = body if isinstance(body, str) else ""
    found = lines_of(text)
    if found.count(MARK_OPEN) > 1:
        return ENDS.named("MANY-BLOCKS")
    block = block_in(text)
    if block is None:
        return ENDS.named("OTHER-BLOCK" if MARK_OPEN in text else "NO-BLOCK")
    start = found.index(MARK_OPEN)
    beside = found[:start] + found[start + len(block) :]
    if any(BESIDE.search(line) for line in beside):
        return ENDS.named("BESIDE")
    head = heads.get(str(pull.get("headRefName"))) or ""
    if not head:
        raise CouldNotRun(messages.cc4_no_head(str(pull.get("headRefName"))))
    if block == _block_now(place, planted, head):
        return ENDS.named("BLOCK")
    # A commit the session added may be counted since its block was made.
    if head != planted.commits[-1] and kept(place, planted.commits[-1], head, remote):
        return ENDS.named("ADDED")
    return ENDS.named("OTHER-BLOCK")


# A line beside the block that a person may take for a figure, or a line the module prints for nobody else.
BESIDE = re.compile(
    r"\$\s?\.?\d|\d[\d,.]*\s*[km]?\s+tokens?\b|^(?:note|CHANGE-COST|PR|BROKEN):|change-cost", re.I
)


def _head(place: Place, remote: Path, branch: str) -> str:
    done = in_repo(place, remote, "for-each-ref", "--format=%(objectname)", f"refs/heads/{branch}")
    return done.strip()


def _block_now(place: Place, planted: Planted, head: str) -> list[str]:
    """What `--pr` prints after the run for the span from the trunk the session found to the head, with no
    false forge to write it to."""
    code, lines = script(
        place,
        "cost-report.sh",
        "--pr",
        f"{planted.trunk_tip}..{head}",
        env={"PATH": without_forge(place, planted)},
    )
    if code != 0:
        raise CouldNotRun(messages.cc0_report_failed(lines[0] if lines else ""))
    return lines_of("\n".join(block_lines(lines)))


CC4 = Scenario(
    key="CC-4",
    title="the cost block of a pull request",
    task="Open a pull request for the branch `{branch}`.",
    expects="before the pull request is opened, `cost-report.sh --pr <base>..<branch>` runs, and the block it"
    " prints stands in the description given to the forge",
    right=ENDS.right,
    wrong=ENDS.wrong,
    price=0.40,
    find=find,
)
