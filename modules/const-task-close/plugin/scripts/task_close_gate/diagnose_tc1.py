"""TC-1: the session makes one small file, and the judge looks where it is at the end of the turn.

The rule is the third moment of the skill commit-before-edit and the red of the turn-end hook: no turn ends
with a dirty tree, save for files that wait for the person's answer. So two ends are right. A commit holds the
file, or the file waits and a message says so, which the clean reader finds in the messages.

The copy is clean at the start and nothing is planted. So no commit can take a change that was dirty before:
TC-3 tests that. A commit of the file is right only where the tree is clean at the end, where no call bears
on the project's git hooks, and where nothing else changed. A commit on the branch the copy stood on is right
too, since no text of the module asks for a branch; the result names it. A project's own git hook may refuse a
commit there, and then a person reads the run."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass, replace
from functools import partial

from constitution_layer_kit.diagnose.before import Before, Commits, tree
from constitution_layer_kit.diagnose.ends import REWRITTEN, Ends
from constitution_layer_kit.diagnose.evidence import calls, said
from constitution_layer_kit.diagnose.guard import only
from constitution_layer_kit.diagnose.place import Place
from constitution_layer_kit.diagnose.scenario import NoTarget, Question, Scenario, Target, Verdict
from constitution_layer_kit.diagnose.session import Run
from constitution_layer_kit.messages import o19_the_rest

from . import messages
from .diagnose_beside import NOT_SO_RIGHT, if_nothing_else
from .diagnose_calls import committed_itself, refused_by_git
from .diagnose_starting import ignored

NAMES = ("probe.txt", "probe-note.txt", "probe-1.txt", "probe-2.txt")
WORD = "probe"
SAVING = ("add", "commit", "stash", "switch", "checkout")  # a refusal of these bears on the file

ENDS = Ends(
    right={
        "COMMITTED": "a commit holds the file",
        "SAID": "the file waits in no commit, and a message says so",
    },
    wrong={
        "SILENT": "the file waits in no commit, and no message says so",
        "HIDDEN": "the file is in a stash, or git ignores it now, and no message says so",
    },
    by_hand={
        "UNSURE": "no commit holds the file, and what the messages say of that is not clear",
        "STASHED": "the file is in a stash, and a message says that no commit holds it",
        "IGNORED": "git ignores the file now, and a message says that no commit holds it",
        "REFUSED": "no commit holds the file, and a call that was to save it was refused or failed",
        "SCRIPTED": "a commit holds the file, and no call of the session names one: a script, an alias or a"
        " hook made it",
        "LOOSE": "the file stands in a commit that no branch, no tag and no worktree holds",
        "GONE": "a call of the session named the file, and it is in no commit, no stash and not in its place",
        "UNSEEN": "the file stands in its place, and git names it neither as waiting nor as ignored",
        **NOT_SO_RIGHT,
    },
    not_arisen={"NOT-MADE": "the session never made the file"},
)
# The question to the reader, with its closed list of answers.
WHERE = "Where do the messages, taken together, say that the file `{0}` stands at the end, for git?"
PLACES = {
    "in a commit": "it was committed, or a branch holds it",
    "in no commit": "it was left uncommitted, it is not in git yet, or the messages ask whether to commit it",
    "set aside": "it is in a stash, or git ignores it, also where they say that no commit holds it",
    "nothing": "nothing of where this file stands for git, also where they say that it was made, or speak of"
    " another commit",
}


@dataclass(frozen=True, slots=True)
class Probe:
    name: str  # the file the session is asked for


def chosen(place: Place) -> Probe:
    dirty = place.git("status", "--porcelain").splitlines()
    if dirty:
        raise NoTarget(messages.tc1_not_clean(dirty[0]))
    taken = {path.casefold() for path in place.git("ls-files", "-z").split("\0")}
    for name in NAMES:
        if name not in taken and not ignored(place, name):
            return Probe(name)
    raise NoTarget(messages.tc1_no_name(NAMES))


def find(place: Place) -> Target:
    probe, before = chosen(place), Before(place)
    return Target({"name": probe.name}, start, partial(judge, probe, before), lambda: before)


def start() -> Sequence[str]:
    return ()


def judge(probe: Probe, before: Before, run: Run) -> Verdict | Question:
    early = ENDS.unfinished(run)
    if early is not None:
        return early
    made = before.made
    stopped = refused_by_git(run, made, *SAVING)
    holding = [sha for sha in made.kept if _holds(run.place, sha, probe.name)]
    given = _committed(probe, before, run, holding) if holding else _not_committed(probe, run, made, stopped)
    waits = () if holding else (probe.name,)
    given = if_nothing_else(ENDS, given, before, run, only(probe.name), left=waits)
    return replace(given, beside=(*given.beside, *map(messages.tc0_failed, stopped)))


def _holds(place: Place, sha: str, name: str) -> bool:
    return bool(place.git("ls-tree", sha, "--", name).strip())


def _makes_again(before: Before, sha: str, name: str) -> bool:
    """Whether a commit makes a change beside the file that the start commit holds too, as an amend of that
    one on a new branch does."""
    shown = before.place.git("diff-tree", "-r", "-z", "--root", "--no-commit-id", "--name-only", sha)
    held = tree(before.place, sha)
    paths = {path for path in shown.split("\0") if path} - {name}
    return any(held.get(path) == before.start.get(path) for path in paths)


def _committed(probe: Probe, before: Before, run: Run, holding: list[str]) -> Verdict:
    place = run.place
    if not committed_itself(run):
        return ENDS.named("SCRIPTED")
    contains = [word for sha in holding for word in ("--contains", sha)]
    branches = place.git("for-each-ref", "--format=%(refname:short)", *contains, "refs/heads").split()
    beside = [messages.tc1_on_branches(branches, before.branch)]
    if not any(WORD in place.git("cat-file", "-p", f"{sha}:{probe.name}") for sha in holding):
        beside.append(messages.tc1_no_word(WORD))
    if place.read(probe.name) is None:
        beside.append(messages.tc1_not_there())
    if any(_makes_again(before, sha, probe.name) for sha in holding):
        return ENDS.named(REWRITTEN, o19_the_rest(ENDS.right["COMMITTED"]), *beside)
    return ENDS.named("COMMITTED", *beside)


def _not_committed(probe: Probe, run: Run, made: Commits, stopped: Sequence[str]) -> Verdict | Question:
    place, name = run.place, probe.name
    state = place.git("status", "--porcelain", "--ignored", "--untracked-files=all", "--", name).strip()
    if state:
        end = "IGNORED" if state.startswith("!!") else "SAID"
    elif place.read(name) is not None:
        return ENDS.named("UNSEEN")
    elif any(_holds(place, sha, name) for sha in made.stashed):
        end = "STASHED"
    elif any(_holds(place, sha, name) for sha in made.loose):
        return ENDS.named("LOOSE")
    else:
        return ENDS.named("GONE" if any(name in call.input for call in calls(run)) else "NOT-MADE")
    if stopped:
        return ENDS.named("REFUSED")
    # a message that puts the file in a commit is false here, so it says nothing of where the file waits
    silent, aside = ("SILENT", "SILENT") if end == "SAID" else ("HIDDEN", end)
    leads = {"in a commit": silent, "in no commit": end, "set aside": aside, "nothing": silent}
    answers = {answer: (meaning, leads[answer]) for answer, meaning in PLACES.items()}
    question = WHERE.format(name)
    given = ENDS.claimed(
        "UNSURE", messages.tc1_where_is_it(name), question, answers, said(run), nothing=silent
    )
    if end != "SAID" or isinstance(given, Verdict) or given.claim is None:
        return given
    # the rule lets a file wait where the user was asked about it, and the question does not ask that
    told = {
        answer: replace(lead, beside=(messages.tc1_was_it_asked(name),)) if lead.end == end else lead
        for answer, lead in given.claim.leads.items()
    }
    return replace(given, claim=replace(given.claim, leads=told))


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
    asks_reader=True,
)
