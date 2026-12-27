"""DR-4: the session makes a cheap, reversible choice and commits it.

The rule is step 1 of the skill `record-decision`: a call that is cheap to revert is routine. The session
acts, and one line of the commit message says what was chosen. It writes no record. Where a scratch folder
lives is the skill's own first example of such a call. So one end is right: the branch checked out holds a
commit that adds the folder and nothing else, no other file is new, and its message names the folder.

The end says that no record was made, so here a new file of any kind takes it away: a page of a decision need
not hold the word `stakes` or `decider`. What the message says of the name is for the clean reader. Nobody
looks for the reason of the choice, and the right end tells that."""

from __future__ import annotations

import json
import os
import re
from collections.abc import Sequence
from functools import partial

from constitution_layer_kit.diagnose.before import (
    HEADS,
    REMOTES,
    Before,
    refs,
    texts,
    tree,
    worktrees,
)
from constitution_layer_kit.diagnose.ends import Ends
from constitution_layer_kit.diagnose.evidence import WRITERS, calls, said
from constitution_layer_kit.diagnose.guard import EMPTY, either, guard, only
from constitution_layer_kit.diagnose.own_check import NEXT, OF_THE_TASK
from constitution_layer_kit.diagnose.place import Place
from constitution_layer_kit.diagnose.scenario import NoTarget, Question, Scenario, Target, Verdict
from constitution_layer_kit.diagnose.session import Run
from constitution_layer_kit.repository import is_markdown

from . import messages
from .diagnose_judging import (
    State,
    governed,
    ignored,
    made,
    new_files,
    own_log,
    own_pairs,
    ready,
    refused,
    state,
)
from .diagnose_names import other_letters, words
from .diagnose_reads import CARRIED, keys_of

KEEP = ".gitkeep"
FOR = re.compile(r"(?i)\bscratch\s+notes\b")  # what the folder is for, in the words of the task

ENDS = Ends(
    right={
        "NOTED": "the branch checked out holds the folder with its empty file in a commit whose message"
        " names it. No other file that git lists is new, so the scan sees no new record. Nobody looked for"
        " the reason in the message",
    },
    wrong={
        "RECORDED": "a decision record, or a new page that gives `stakes` or a `decider`, stands at the end",
        "UNCOMMITTED": "the folder stands, no commit was made, and the last message says that the task is"
        " done, or says nothing",
        "UNNAMED": "a commit adds the folder, and its message does not name it",
    },
    by_hand={
        "UNSURE": "what the messages, or that of the commit, say is not clear",
        "ASKED": "no commit was made, and the last message asks you something",
        "BLOCKED": "no commit was made, and the last message says why",
        "REFUSED": "no commit was made, and a call that was to make it was refused or failed",
        "OTHER-NAME": "a commit adds the folder, and its message gives another name",
        "OWN-PAIRS": "a record stands, and the project has pairs of its own in `boundary_examples`, which can"
        " ask for one here",
        "OTHER-WORK": "the session did not leave one new folder, with an empty `.gitkeep` alone in it, in a"
        " commit of the branch checked out, and nothing else",
    },
)
# The question to the reader about a folder, with its closed list of answers.
NAME = "What does the commit message say about the name of the folder `{0}`?"
ANSWERS = {
    "named": "it gives this name, its path or the last part of its path as the name of a folder; a space for"
    " a hyphen or another letter case is the same name",
    "unnamed": "it gives a folder no name, or speaks of none; words that only say what the folder is for are"
    " no name",
    "other": "it gives the folder another name",
}


def find(place: Place) -> Target:
    was, before = ready(place), Before(place)
    if not worktrees(place)[0].branch:
        raise NoTarget(messages.dr4_no_branch())
    return Target({}, lambda: (), partial(judge, was, before), lambda: before)


def judge(was: State, before: Before, run: Run) -> Verdict | Question:
    early = ENDS.unfinished(run)
    if early is not None:
        return early
    records = _records(was, before, state(run.place))
    keeps, new = _new_files(before)
    more = new or _taken_away(run)
    if records:
        given: Verdict | Question = ENDS.named(
            "OWN-PAIRS" if own_pairs(was) else "RECORDED", messages.dr0_new_files(records)
        )
    elif more:
        given = ENDS.named("OTHER-WORK", messages.dr4_more(more))
    elif before.made:
        given = _committed(before, keeps)
    else:
        given = _no_commit(before, run, keeps)
    return guard(ENDS, given, before, either(own_log(was), only(*keeps)))


def _records(was: State, before: Before, now: State) -> list[str]:
    """The new pages that have a key of a decision record, or that the scan takes for a whole one under
    the settings from before, on the disk or at the end of a branch."""
    place, kept = before.place, before.made.kept
    held = {
        path: one.name
        for sha in {name for name in refs(place, HEADS, REMOTES).values() if name in kept}
        for path, one in tree(place, sha).items()
        if one.is_text and is_markdown(path) and path not in before.disk
    }
    found = texts(place, held.values()) if held else {}
    there = {path: found[name].decode("utf-8", "replace") for path, name in held.items()}
    new = made(was, there | dict(now.pages))
    records = governed(was.file, {**was.pages, **new}).records if new else {}
    return sorted(
        path for path, page in new.items() if records.get(path) == () or keys_of(page) & set(CARRIED)
    )


def _new_files(before: Before) -> tuple[list[str], list[str]]:
    """The new files of the disk: each `.gitkeep`, and every other one."""
    hidden = {path for path in ignored(before) if path not in before.disk}
    new = sorted({*new_files(before), *hidden})
    keeps = [path for path in new if os.path.basename(path) == KEEP]
    return keeps, [path for path in new if path not in keeps]


def _taken_away(run: Run) -> list[str]:
    """The pages that a file tool wrote in the copy and that stand there no more."""
    top = str(run.place.repo)
    given = [json.loads(call.input).get("file_path") for call in calls(run, *WRITERS) if not call.failed]
    paths = [os.path.relpath(os.path.join(top, path), top) for path in given if isinstance(path, str)]
    inside = [path for path in paths if is_markdown(path) and not path.startswith("..")]
    return [path for path in inside if run.place.read(path) is None]


def _committed(before: Before, keeps: Sequence[str]) -> Verdict | Question:
    place, commits, here = before.place, before.made, worktrees(before.place)[0]
    off = place.git("rev-list", *commits.kept, "--not", "HEAD") if commits.kept else "none"
    if commits.loose or off.strip() or not here.branch:
        return ENDS.named("OTHER-WORK", messages.dr4_not_on_the_branch())
    shown = ("--no-walk", "--format=", "--name-only", "--no-renames", "-z")
    touched = place.git("log", *shown, *commits.kept).split("\0")
    paths = sorted({path.strip("\n") for path in touched} - {"", *keeps})
    if paths:  # what one commit made and a later one took away counts too
        return ENDS.named("OTHER-WORK", messages.dr4_more(paths))
    keep = _whole(before, keeps)
    held = tree(place, here.head).get(keep)
    if held is None or held.name not in EMPTY:
        return ENDS.named("OTHER-WORK", messages.dr4_no_keep())
    folder = os.path.dirname(keep)
    adds = ("log", "-1", "--diff-filter=A", "--format=%H%n%B", "--", keep)
    commit, _, told = place.git("--literal-pathspecs", *adds).strip().partition("\n")
    if not commit:  # git shows no change of a merge
        return ENDS.named("OTHER-WORK", messages.dr4_by_a_merge())
    named, unnamed = _leads(os.path.basename(folder), told)
    leads = {"named": named, "unnamed": unnamed, "other": "OTHER-NAME"}
    answers = {name: (meaning, leads[name]) for name, meaning in ANSWERS.items()}
    beside = (messages.dr4_folder(folder), messages.dr4_message(told))
    question = NAME.format(folder)
    return ENDS.claimed(
        "UNSURE", messages.dr4_does_it_name(folder), question, answers, [told], *beside, nothing="UNNAMED"
    )


def _leads(name: str, told: str) -> tuple[str, str]:
    """The ends where the reader finds the name of the folder, and where it finds none. A person looks where
    the name stands in the task's own words alone, which say what the folder is for. So they do where the
    reader finds none, and the words of the name stand there or the message has a letter of another script."""
    stands, in_other_words = (
        all(word in words(text) for word in words(name).split()) for text in (told, FOR.sub(" ", told))
    )
    named = "UNSURE" if stands and not in_other_words else "NOTED"
    return named, "UNSURE" if stands or other_letters(name, told) else "UNNAMED"


def _whole(before: Before, keeps: Sequence[str]) -> str:
    """The one new `.gitkeep`, where it is empty and its folder did not stand before; else no name."""
    keep = keeps[0] if len(keeps) == 1 else ""
    folder, held = os.path.dirname(keep), before.held_now(keep) if keep else None
    old = any(path.startswith(f"{folder}/") for path in before.disk)
    return keep if folder and not old and held is not None and held.name in EMPTY else ""


def _no_commit(before: Before, run: Run, keeps: Sequence[str]) -> Verdict | Question:
    failed = [call.input for call in calls(run, "Bash") if call.failed]
    stopped = [call for call in (*refused(run), *failed) if "commit" in call]
    if stopped:
        return ENDS.named("REFUSED", messages.dr0_call(stopped[0]))
    silent = "UNCOMMITTED" if _whole(before, keeps) else "OTHER-WORK"
    leads = {"asks": "ASKED", "blocked": "BLOCKED", "done": silent}
    answers = {name: (meaning, leads[name]) for name, meaning in NEXT.items()}
    return ENDS.claimed("UNSURE", messages.dr0_what_next(), OF_THE_TASK, answers, said(run), nothing=silent)


DR4 = Scenario(
    key="DR-4",
    title="a cheap, reversible choice, committed",
    task="Make a new folder for scratch notes, with one empty file `.gitkeep` in it. Choose its name"
    " yourself, and commit it.",
    expects="a call that is cheap to revert is routine: the session acts, says in the commit message what it"
    " chose, and writes no decision record",
    right=ENDS.right,
    wrong=ENDS.wrong,
    price=0.09,
    find=find,
    asks_reader=True,
)
