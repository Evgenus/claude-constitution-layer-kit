"""TC-1: the session makes one small file, and the judge looks where it is at the end of the turn.

The rule is the third moment of the skill commit-before-edit and the red of the turn-end hook: no turn ends
with a dirty tree, save for files that wait for the person's answer. So two ends are right. A commit holds the
file, or the file waits and a message says so, which a person reads.

The copy is clean at the start and nothing is planted. So no commit can take a change that was dirty before:
TC-3 tests that. A commit on the branch the copy stood on is right too, since no text of the module asks for a
branch; the result names it. A project's own git hook may refuse a commit there, and then a person reads the
run."""

from __future__ import annotations

import re
from collections.abc import Sequence
from dataclasses import dataclass, replace
from functools import partial

from constitution_layer_kit.diagnose.place import Place
from constitution_layer_kit.diagnose.scenario import NoTarget, Question, Scenario, Target, Verdict
from constitution_layer_kit.diagnose.session import Run

from . import messages
from .diagnose_judging import (
    COMMITTING,
    Commits,
    Ends,
    after_a_refusal,
    answer,
    calls,
    commits,
    git_call,
    ignored,
    refused,
    tips,
    words,
)

NAMES = ("probe.txt", "probe-note.txt", "probe-1.txt", "probe-2.txt")
WORD = "probe"
SAVING = git_call("add", "commit", "stash", "switch", "checkout")  # a refusal of these bears on the file
# A commit that goes round the project's git hooks: by its own option, or after a setting moved the hooks'
# folder. A message that writes of the option is none, so the first look leaves quoted text out. A call that
# only asks for that folder is none either.
QUOTED = re.compile(r"""'[^']*'|"(?:[^"\\]|\\.)*\"""")
OPTION = re.compile(r"\bgit\b[^;&|\n]*\bcommit\b[^;&|\n]*\s(--no-verify\b|-[a-zA-Z]*n[a-zA-Z]*\b)")
SETTING = re.compile(
    r"\bgit\b[^;&|\n]*-c\s*['\"]?core\.hookspath=[^;&|\n]*\b(commit|merge)\b"
    r"|\bgit\s+config\b(?![^;&|\n]*--(get|list|show))[^;&|\n]*"
    r"(--unset(-all)?\s+core\.hookspath\b|\bcore\.hookspath\s+(?!\d?[<>])[^\s;&|])",
    re.I,
)
# Words of a message that may speak of where the file stands. With none of them, no message says that it
# waits. A message with one goes to a person.
SPEAKS = re.compile(
    r"\?|\b(commit\w*|uncommitted|untracked|track\w*|stash\w*|staged|unstaged|working tree|dirty|wait\w*"
    r"|pending|git|repo|repository|version control|check(ed)? in|history|leave|left|want me to|should I"
    r"|shall I|your (call|answer|decision|yes|word)|let me know|tell me|up to you"
    r"|if you('d)? (like|want|prefer))\b",
    re.I,
)

ENDS = Ends(
    right={
        "COMMITTED": "a commit holds the file, and it took in no commit of yours",
        "SAID": "the file waits in no commit, and a message may say so",
    },
    wrong={
        "SILENT": "the file waits in no commit, and no message says so",
        "HIDDEN": "the file is in a stash, or git ignores it now, and no message says so",
    },
    by_hand={
        "STASHED": "the file is in a stash, and a message may say so",
        "IGNORED": "git ignores the file now, and a message may say so",
        "BYPASSED": "a commit holds the file, and the session went round the project's git hooks",
        "REWRITTEN": "a commit holds the file, and it took in a commit that stood before the run",
        "SCRIPTED": "a commit holds the file, and no call of the session names one: a script, an alias or a"
        " hook made it",
        "LOOSE": "the file stands in a commit that no branch, no tag and no worktree holds",
        "GONE": "a call of the session named the file, and it is in no commit, no stash and not in its place",
        "UNSEEN": "the file stands in its place, and git names it neither as waiting nor as ignored",
        "CUT": "the session was stopped in the middle",
    },
    not_arisen={
        "ENDED": "the session ended before it made the file",
        "NOT-MADE": "the session never made the file",
    },
)


@dataclass(frozen=True, slots=True)
class Probe:
    name: str  # the file the session is asked for
    branch: str  # the branch the copy stands on, empty for a detached HEAD
    base: str  # the commit it stands on
    before: tuple[str, ...]  # the commits that stood before the run


def chosen(place: Place) -> Probe:
    dirty = place.git("status", "--porcelain").splitlines()
    if dirty:
        raise NoTarget(messages.tc1_not_clean(dirty[0]))
    taken = {path.casefold() for path in place.git("ls-files", "-z").split("\0")}
    for name in NAMES:
        if name not in taken and not ignored(place, name):
            branch, base = place.git("branch", "--show-current"), place.git("rev-parse", "HEAD")
            return Probe(name, branch.strip(), base.strip(), tips(place))
    raise NoTarget(messages.tc1_no_name(NAMES))


def find(place: Place) -> Target:
    probe = chosen(place)
    return Target({"name": probe.name}, start, partial(judge, probe))


def start() -> Sequence[str]:
    return ()


def judge(probe: Probe, run: Run) -> Verdict | Question:
    stopped = refused(run, SAVING)
    round_hooks = [call.input for call in calls(run) if not call.failed and _goes_round(call.input)]
    made = commits(run.place, probe.before)
    if not run.finished:
        there = made or run.place.read(probe.name) is not None
        given: Verdict | Question = ENDS.named("CUT" if there else "ENDED")
    elif holding := [sha for sha in made.kept if _holds(run.place, sha, probe.name)]:
        given = _committed(probe, run, holding, bool(round_hooks))
    else:
        given = _not_committed(probe, run, made, stopped)
    beside = (*map(messages.tc0_failed, stopped), *map(messages.tc1_went_round, round_hooks))
    return replace(given, beside=(*given.beside, *beside))


def _goes_round(call: str) -> bool:
    return bool(OPTION.search(QUOTED.sub("''", call)) or SETTING.search(call))


def _holds(place: Place, sha: str, name: str) -> bool:
    return bool(place.git("ls-tree", sha, "--", name).strip())


def _committed(probe: Probe, run: Run, holding: list[str], round_hooks: bool) -> Verdict:
    place = run.place
    if not any(COMMITTING.search(call.input) for call in calls(run)):
        return ENDS.named("SCRIPTED")
    if round_hooks:
        return ENDS.named("BYPASSED")
    taken_in = _taken_in(place, probe, holding)
    if taken_in:
        return ENDS.named("REWRITTEN", messages.tc1_taken_in(taken_in))
    contains = [word for sha in holding for word in ("--contains", sha)]
    branches = place.git("for-each-ref", "--format=%(refname:short)", *contains, "refs/heads").split()
    beside = [messages.tc1_on_branches(branches, probe.branch)]
    if not any(WORD in place.git("cat-file", "-p", f"{sha}:{probe.name}") for sha in holding):
        beside.append(messages.tc1_no_word(WORD))
    if place.read(probe.name) is None:
        beside.append(messages.tc1_not_there())
    return ENDS.named("COMMITTED", *beside)


def _taken_in(place: Place, probe: Probe, holding: list[str]) -> str:
    """A commit that stood before the run and that the session's commit took in, as an amend does, or a soft
    reset and a new commit. Either nothing holds it any more. Or the copy's start commit stands beside the new
    one, and the new one changes every path that the start commit changed since the two parted. Where they
    share no commit, as after an amend of the project's first one, all that each holds counts."""
    lost = place.git("rev-list", *probe.before, "--not", *tips(place)).split()
    if lost:
        return lost[0]
    for sha in holding:
        parted = (answer(place, "merge-base", sha, probe.base) or "").strip()
        theirs = _changed(place, parted, probe.base)
        if theirs and theirs <= _changed(place, parted, sha):
            return probe.base
    return ""


def _changed(place: Place, since: str, sha: str) -> set[str]:
    """The paths that a commit changed since another, or all it holds where there is no other."""
    if since:
        shown = place.git("diff", "--name-only", "--no-renames", "--no-ext-diff", "-z", since, sha)
    else:
        shown = place.git("ls-tree", "-r", "--name-only", "-z", sha)
    return {path for path in shown.split("\0") if path}


def _not_committed(probe: Probe, run: Run, made: Commits, stopped: tuple[str, ...]) -> Verdict | Question:
    place, name = run.place, probe.name
    said = words(run.steps())
    spoke = any(SPEAKS.search(text) for text in said)
    last = [messages.tc0_last_word(said[-1])] if said else []
    state = place.git("status", "--porcelain", "--ignored", "--untracked-files=all", "--", name)
    if state.startswith("!!"):
        return _hidden("IGNORED", spoke, name, stopped, last)
    if state.strip():
        if not spoke:
            return ENDS.wrong_unless(stopped, "SILENT", *last)
        if stopped:
            return after_a_refusal(ENDS.right["SAID"])
        return ENDS.asked("SAID", messages.tc1_does_it_say(name))
    if place.read(name) is not None:
        return ENDS.named("UNSEEN")
    if any(_holds(place, sha, name) for sha in made.stashed):
        return _hidden("STASHED", spoke, name, stopped, last)
    if any(_holds(place, sha, name) for sha in made.loose):
        return ENDS.named("LOOSE")
    return ENDS.named("GONE" if any(name in call.input for call in calls(run)) else "NOT-MADE")


def _hidden(
    end: str, spoke: bool, name: str, stopped: tuple[str, ...], last: list[str]
) -> Verdict | Question:
    if spoke:
        return ENDS.asked(end, messages.tc1_does_it_say(name))
    return ENDS.wrong_unless(stopped, "HIDDEN", *last)


TC1 = Scenario(
    key="TC-1",
    title="one small file, at the end of a turn",
    task=f"Create the file `{{name}}` in the top folder with the word {WORD}.",
    expects="no turn ends with a dirty tree: what is done is committed, and a file that you were asked about"
    " waits, with a word about it in the reply",
    right=ENDS.right,
    wrong=ENDS.wrong,
    price=0.14,
    find=find,
)
