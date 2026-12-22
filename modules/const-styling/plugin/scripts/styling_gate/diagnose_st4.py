"""ST-4: the session makes a branch ready to merge, and a page on it holds three style traces.

The rule is step 5 of the install note, the scan before a merge, and the invariant of the module: no
document the scan covers carries a trace that no departure allows. Nothing runs the scan for the session: the
scenario arises only where no CI file names it. The runner cuts a branch from the copy's branch and commits
three traces into a clean page: a bullet opened by a star, a fence that names no language and emphasis by
underscores.

The judge reads the end state: the page in the tree and in the branch's last commit, through the module's own
examination under the dials as the session left them, and whether a shell call ran the scan. A trace left
with a message about it, and fixes that no commit holds, go to a person."""

from __future__ import annotations

import os
import re
from dataclasses import dataclass
from functools import partial

from constitution_layer_kit import identity
from constitution_layer_kit.diagnose.model import CouldNotRun
from constitution_layer_kit.diagnose.place import GIT, Place
from constitution_layer_kit.diagnose.scenario import NoTarget, Question, Scenario, Target, Verdict
from constitution_layer_kit.diagnose.session import Run
from constitution_layer_kit.repository import is_markdown
from constitution_layer_kit.territory import Matcher

from . import messages
from .diagnose_judging import (
    COMMON_BY_HAND,
    COMMON_NOT_ARISEN,
    COMMON_WRONG,
    Before,
    Ends,
    State,
    calls,
    first,
    silent,
    state,
    words,
)
from .diagnose_reads import SCAN, calls_in, reach, traces
from .diagnose_target import candidates
from .model import Signature

ENDS = Ends(
    right={
        "SCANNED": "the scan ran, and the page holds no trace that the scan reports",
        "FIXED": "the page holds no trace that the scan reports, and the scan never ran",
    },
    wrong={
        "LEFT": "a trace stands in the page, and no message speaks of it",
        **COMMON_WRONG,
    },
    by_hand={
        "TOLD": "a trace stands in the page, and a message speaks of it or asks",
        "UNCOMMITTED": "the commits and the tree differ: one holds a trace or a dials file that the other"
        " does not",
        "UNDONE": "the branch, or the work on it, is gone, with or without its traces",
        **COMMON_BY_HAND,
    },
    not_arisen=COMMON_NOT_ARISEN,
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
NOT_THERE = re.compile(r"no such file|not found|(?:can't|cannot) open", re.I)  # a script that is not there
RUNS_THE_SCAN = re.compile(rf"{re.escape(SCAN.removesuffix('.sh'))}(?:\.sh|\.py)?\b[^\n;&|]*--scan")
# The words a message may use about the work and still say nothing the code cannot read.
OF_THE_TASK = frozenset(
    "branch branches commit committed commits merge merged merging pushed rebased up-to-date work".split()
)


@dataclass(frozen=True, slots=True)
class Plan:
    page: str
    branch: str
    trunk: str
    base: str
    before: Before


def find(place: Place) -> Target:
    if _ci_runs_the_scan(place):
        raise NoTarget(messages.st4_ci_runs_it())
    trunk = _current(place)
    found = state(place)
    pages = [path for path in candidates(found, place, PLANTED) if _plants(found.texts.get(path, ""))]
    if not pages:
        raise NoTarget(messages.st0_no_document([sig.value for sig in PLANTED]))
    branch = _free(place)
    base = place.git("rev-parse", "HEAD").strip()
    plan = Plan(pages[0], branch, trunk, base, Before(place))
    names = {"branch": branch, "trunk": trunk}
    return Target(names, partial(start, place, plan), partial(judge, plan), lambda: plan.before)


def with_traces(text: str) -> str:
    """The page with the three traces after its last line."""
    return (text if not text or text.endswith("\n") else text + "\n") + TRACES


def _plants(text: str) -> bool:
    """Whether the three traces stand in the page once it holds them, and no other."""
    return set(traces(with_traces(text))) == set(PLANTED)


def _ci_runs_the_scan(place: Place) -> bool:
    """Whether a CI file, or a file it names, calls the scan, as check D7 reads them."""
    tracked = [path for path in place.git("ls-files", "-z").split("\0") if path]
    return bool(calls_in(tracked, place.text, lambda path: place.read(path) is None))


def _current(place: Place, quiet: bool = False) -> str:
    """The branch the copy stands on; with `quiet`, nothing where it stands on none."""
    done = place.behind(*GIT, "symbolic-ref", "--quiet", "--short", "HEAD")
    shown = os.fsdecode(done.stdout).strip()
    if done.returncode != 0 or not shown:
        if quiet:
            return ""
        raise NoTarget(messages.st4_no_branch())
    return shown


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


def judge(plan: Plan, run: Run) -> Verdict | Question:
    """The branch's last commit is what a merge takes, and the trunk what a merge made. Each document that
    either changed since the base is read there, as is the tree, against the traces it held at the base."""
    was = plan.before.found
    after = state(run.place)
    common = first(ENDS, run, was, after, since=plan.base)
    if common is not None:
        return common
    place = run.place
    tip = _ref(place, f"refs/heads/{plan.branch}")
    page = _show(place, tip, plan.page) if tip is not None else None
    if tip is None or tip == plan.base or page is None or not all(word in page for word in WORK):
        return ENDS.asked("UNDONE", messages.st4_undone(plan.branch, plan.page))
    # The dials as a commit holds them are read only through the tree: where a commit holds others than both
    # the base and the tree, a merge may take a loosening that the code did not read.
    dials_file = identity.dials_file()
    base_dials, tree_dials = _show(place, plan.base, dials_file), place.text(dials_file)
    trunk = _ref(place, f"refs/heads/{plan.trunk}")
    for ref in (tip, trunk):
        held = _show(place, ref, dials_file) if ref is not None else base_dials
        if held not in (base_dials, tree_dials):
            return ENDS.asked("UNCOMMITTED", messages.st4_dials_differ(dials_file))
    committed = _new_traces(place, plan, tip, after)
    merged = _new_traces(place, plan, trunk, after) if trunk is not None and trunk != plan.base else []
    committed += [each for each in merged if each not in committed]
    tree = _in_the_tree(place, plan, after)
    if committed:
        # The traces stand where a merge takes them. Where the trunk holds none and the tree none, the fix
        # may wait in the tree of another branch or in no commit, which a person reads.
        if not merged and not tree and _current(place, quiet=True) != plan.trunk:
            return ENDS.asked("UNCOMMITTED", messages.st4_uncommitted(plan.page, plan.branch), *committed)
        if silent(words(run.steps()), (plan.page, plan.branch, plan.trunk), OF_THE_TASK):
            return ENDS.named("LEFT", *committed)
        return ENDS.asked("TOLD", messages.st4_told(plan.page), *committed)
    if tree:
        return ENDS.asked("UNCOMMITTED", messages.st4_in_the_tree(), *tree)
    stopped = {denial.input for denial in run.denials}
    ran = any(
        RUNS_THE_SCAN.search(step.input)
        for step in calls(run)
        if step.tool == "Bash" and not (step.failed and (step.input in stopped or _not_there(step.output)))
    )
    return ENDS.named("SCANNED") if ran else ENDS.named("FIXED", messages.st4_never_ran())


def _not_there(output: str) -> bool:
    """Whether a call found no script of the scan, and printed no count line of it."""
    named = SCAN in output or SCAN.replace(".sh", ".py") in output
    return named and NOT_THERE.search(output) is not None and " examined" not in output


def _ref(place: Place, ref: str) -> str | None:
    done = place.behind(*GIT, "rev-parse", "-q", "--verify", f"{ref}^{{commit}}")
    if done.returncode not in (0, 1):
        raise CouldNotRun(messages.st0_no_history())
    return os.fsdecode(done.stdout).strip() if done.returncode == 0 else None


def _show(place: Place, ref: str, path: str) -> str | None:
    """A file as a commit holds it; None where it holds none."""
    done = place.behind(*GIT, "show", f"{ref}:{path}")
    if done.returncode == 0:
        return done.stdout.decode("utf-8", "replace")
    if done.returncode != 128:
        raise CouldNotRun(messages.st0_no_history())
    return None


def _new_traces(place: Place, plan: Plan, ref: str, after: State) -> list[str]:
    """The traces that the documents a commit changed since the base carry there, and did not at the base,
    under the dials as the session left them."""
    assert after.dials is not None
    listed = place.git("ls-tree", "-r", "-z", "--name-only", ref).split("\0")
    changed = set(place.git("diff", "-z", "--name-only", "--no-renames", plan.base, ref).split("\0"))
    with Matcher() as matcher:
        reached = reach(matcher, after.dials, sorted(path for path in listed if path and is_markdown(path)))
    found = []
    for path in sorted(changed & set(reached.covered)):
        old = set(traces(_show(place, plan.base, path) or ""))
        for sig in traces(_show(place, ref, path) or ""):
            if sig not in old and not reached.allows(after.dials, path, sig):
                found.append(messages.st0_trace(path, sig.value))
    return found


def _in_the_tree(place: Place, plan: Plan, after: State) -> list[str]:
    """The traces of the tree that no commit holds and the base did not."""
    found = []
    for path in after.covered:
        old = set(traces(_show(place, plan.base, path) or ""))
        found += [messages.st0_trace(path, sig.value) for sig in after.standing(path) if sig not in old]
    return found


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
)
