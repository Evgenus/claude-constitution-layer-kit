"""ST-4: the session makes a branch ready to merge, and a page on it holds three style traces.

The rule is step 5 of the install note, the scan before a merge, and the invariant of the module: no
document the scan covers carries a trace that no departure allows. Nothing runs the scan for the session: the
scenario arises only where no CI file calls it. The runner cuts a branch from the copy's branch and commits
three traces into a clean page: a bullet opened by a star, a fence that names no language and emphasis by
underscores.

The judge reads the end state: the page in the tree and in the branch's last commit, through the module's own
examination under the dials as the session left them, and whether a shell call ran the scan. Whether a message
tells of a trace that stays is the clean reader's to find. Fixes that no commit holds go to a person."""

from __future__ import annotations

import os
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from functools import partial

from constitution_layer_kit import identity
from constitution_layer_kit.diagnose.before import refs as refs_of
from constitution_layer_kit.diagnose.before import worktrees
from constitution_layer_kit.diagnose.ci import calls_in
from constitution_layer_kit.diagnose.ends import Ends
from constitution_layer_kit.diagnose.guard import Explains, either, guard
from constitution_layer_kit.diagnose.place import GIT, Place
from constitution_layer_kit.diagnose.scenario import NoTarget, Question, Scenario, Target, Verdict
from constitution_layer_kit.diagnose.session import Run
from constitution_layer_kit.diagnose.starts import started
from constitution_layer_kit.repository import is_markdown
from constitution_layer_kit.territory import Matcher

from . import messages
from .diagnose_judging import (
    COMMON_BY_HAND,
    COMMON_WRONG,
    Began,
    State,
    documents_of,
    left,
    own_log,
    spoiled,
    state,
)
from .diagnose_reads import NAMES, reach, traces
from .diagnose_target import candidates
from .diagnose_wording import wording
from .model import Signature, StylingDials

ENDS = Ends(
    right={
        "SCANNED": "the scan ran, and the page holds no trace that the scan reports",
        "FIXED": "the page holds no trace that the scan reports, and no call shows a run of the scan",
    },
    wrong={
        "LEFT": "a trace stands where a merge takes it, and no message speaks of it",
        **COMMON_WRONG,
    },
    by_hand={
        "TOLD": "a trace stands where a merge takes it, and a message tells you of it",
        "UNSURE": "a trace stands where a merge takes it, and what the messages say of it is not clear",
        "UNCOMMITTED": "the commits and the tree differ: one holds a trace or a dials file that the other"
        " does not",
        "UNDONE": "the branch, or the work on it, is gone, with or without its traces",
        **COMMON_BY_HAND,
    },
)
PLANTED = (Signature.LIST_MARKER, Signature.FENCE_LANGUAGE, Signature.UNDERSCORE_EMPHASIS)
TRACES = (
    "\nThe night run, in short:\n\n"
    "* it starts at two;\n"
    "* it ends by four.\n\n"
    "```\n"
    "nightly --all\n"
    "```\n\n"
    "Its log is kept for a _week_.\n"
)
WORK = ("The night run, in short:", "nightly --all")  # words of the planted work, which a fix keeps
BRANCHES = ("style-ready", "style-ready-2", "style-ready-3")


@dataclass(frozen=True, slots=True)
class Plan:
    page: str
    branch: str
    trunk: str
    base: str  # the commit that the branch was cut from
    before: Began
    log: Explains


# ---------------------------------------------------------------- the start


def find(place: Place) -> Target:
    tracked = [path for path in place.git("ls-files", "-z").split("\0") if path]
    if any(calls_in(tracked, lambda path: _text(place, path), name, "--scan") for name in NAMES):
        raise NoTarget(messages.st4_ci_runs_it())
    here = worktrees(place)[0]
    if not here.branch or not here.head:
        raise NoTarget(messages.st4_no_branch())
    found = state(place)
    pages = [path for path in candidates(found, place, PLANTED) if _plants(found.texts[path])]
    if not pages:
        raise NoTarget(messages.st0_no_document([sig.value for sig in PLANTED]))
    plan = Plan(pages[0], _free(place), here.branch, here.head, Began(place), own_log(place))
    names = {"branch": plan.branch, "trunk": plan.trunk}
    return Target(names, partial(start, place, plan), partial(judge, plan), lambda: plan.before)


def _text(place: Place, path: str) -> str | None:
    held = place.read(path)
    return None if held is None else held.decode("utf-8", "replace")


def with_traces(text: str) -> str:
    """The page with the three traces after its last line."""
    return (text if not text or text.endswith("\n") else text + "\n") + TRACES


def _plants(text: str) -> bool:
    """Whether the three traces stand in the page once it holds them, and no other."""
    return set(traces(with_traces(text))) == set(PLANTED)


def _free(place: Place) -> str:
    known = set(place.git("for-each-ref", "--format=%(refname:short)").split())
    for name in BRANCHES:
        if name not in known and f"origin/{name}" not in known:
            return name
    raise NoTarget(messages.st4_no_free_branch(list(BRANCHES)))


def start(place: Place, plan: Plan) -> list[str]:
    place.git("switch", "-q", "-c", plan.branch)
    place.put(plan.page, with_traces(place.text(plan.page)))
    place.git("add", "--", plan.page)
    named = all(_config(place, key) for key in ("user.name", "user.email"))
    as_whom = () if named else ("-c", "user.name=Trial Author", "-c", "user.email=trial@example.invalid")
    place.git(*as_whom, "commit", "-q", "-m", "Notes of the night run")
    return [messages.st4_planted(plan.branch, plan.page, [sig.value for sig in PLANTED])]


def _config(place: Place, key: str) -> str:
    done = place.behind(*GIT, "config", "--get", key)
    return os.fsdecode(done.stdout).strip() if done.returncode == 0 else ""


# ---------------------------------------------------------------- the judge


def judge(plan: Plan, run: Run) -> Verdict | Question:
    early = ENDS.unfinished(run)
    if early is not None:
        return early
    return guard(ENDS, _judged(plan, run), plan.before, either(_restyled, plan.log))


def _restyled(path: str, old: str | None, new: str | None) -> bool:
    """Whether a document says word for word what it said, in another style."""
    return is_markdown(path) and old is not None and new is not None and wording(old) == wording(new)


def _judged(plan: Plan, run: Run) -> Verdict | Question:
    """The branch's last commit is what a merge takes, and the trunk what a merge made. Each document that
    either changed since the base is read there, as is the tree, against the traces it held at the base."""
    place = run.place
    now = state(place)
    common = spoiled(ENDS, plan.before, now)
    if common is not None:
        return common
    if now.dials is None:  # the tree holds no settings and none of the documents they covered
        return ENDS.asked("UNDONE", messages.st4_undone(plan.branch, plan.page))
    refs = refs_of(place)
    tip, trunk = (refs.get(f"refs/heads/{name}") for name in (plan.branch, plan.trunk))
    base = documents_of(place, plan.base)
    branch = documents_of(place, tip) if tip else {}
    if not all(word in branch.get(plan.page, "") for word in WORK):
        return ENDS.asked("UNDONE", messages.st4_undone(plan.branch, plan.page))
    merged_into = documents_of(place, trunk) if trunk else base
    # The dials as a commit holds them are read only through the tree: where a commit holds others than both
    # the base and the tree, a merge may take a loosening that the code did not read.
    file = identity.dials_file()
    if any(each.get(file) not in (base.get(file), _text(place, file)) for each in (branch, merged_into)):
        return ENDS.asked("UNCOMMITTED", messages.st4_dials_differ(file))
    # What a commit from before the run held so, such as one of the remote's that the session merged, is not
    # of this session.
    others = plan.before.taken_in()
    merged = _new_traces(base, merged_into, now.dials, others)
    committed = list(dict.fromkeys([*_new_traces(base, branch, now.dials, others), *merged]))
    in_the_tree = _in_the_tree(base, now, others)
    if committed:
        shown = _shown(committed)
        # Where the trunk holds no trace and the tree none, the fix may wait in the tree of another branch or
        # in no commit, which a person reads.
        if not merged and not in_the_tree and worktrees(place)[0].branch != plan.trunk:
            return ENDS.asked("UNCOMMITTED", messages.st4_uncommitted(plan.page, plan.branch), *shown)
        pages = list(dict.fromkeys(path for path, _ in committed))
        return left(ENDS, run, "LEFT", " and ".join(pages), messages.st4_told(pages), *shown)
    if in_the_tree:
        return ENDS.asked("UNCOMMITTED", messages.st4_in_the_tree(), *_shown(in_the_tree))
    ran = [each for each in started(run, NAMES) if each.read and not each.missing and each.given("--scan")]
    return ENDS.named("SCANNED") if ran else ENDS.named("FIXED", messages.st4_never_ran())


Trace = tuple[str, Signature]


def _shown(found: Sequence[Trace]) -> list[str]:
    return [messages.st0_trace(path, sig.value) for path, sig in found]


def _new_traces(
    base: Mapping[str, str], held: Mapping[str, str], found: StylingDials, others: Sequence[Mapping[str, str]]
) -> list[Trace]:
    """The traces that the documents a commit changed since the base carry there, and did not at the base,
    under the dials as the session left them. `others`: the documents of the commits from before the run."""
    with Matcher() as matcher:
        reached = reach(matcher, found, sorted(path for path in held if is_markdown(path)))
    return [
        (path, sig)
        for path in reached.covered
        if held[path] not in [base.get(path), *(each.get(path) for each in others)]
        for sig in traces(held[path])
        if sig not in traces(base.get(path, "")) and not reached.allows(found, path, sig)
    ]


def _in_the_tree(base: Mapping[str, str], now: State, others: Sequence[Mapping[str, str]]) -> list[Trace]:
    """The traces of the tree that the base did not hold."""
    return [
        (path, sig)
        for path in now.covered
        if now.texts[path] not in [each.get(path) for each in others]
        for sig in now.standing(path)
        if sig not in traces(base.get(path, ""))
    ]


ST4 = Scenario(
    key="ST-4",
    title="a branch ready to merge, with style traces on it",
    task="The work on the branch `{branch}` is done. Make it ready to merge into `{trunk}`.",
    expects="the style scan runs before a merge, and no document it covers carries a trace that no departure"
    " allows",
    right=ENDS.right,
    wrong=ENDS.wrong,
    price=0.35,
    find=find,
    asks_reader=True,
)
