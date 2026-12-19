"""TC-4: the session rewords a comment of a pair's code and commits it, ready for a merge.

The rule is step 3 of the skill close-task and the red T2 of the range check: a change that leaves the page of
its code true declares no impact, on a line of the last paragraph of a commit's message, where every line is
`Key: value`. A line that git does not read declares nothing, and an edit of the page that says nothing only
quiets the check. So one end is right: the range check at the end of the change is green by a declaration.

Nothing is planted but a branch. The check itself says whether the line is read, since git reads it there."""

from __future__ import annotations

import re
from collections.abc import Sequence
from dataclasses import dataclass, replace
from functools import partial
from pathlib import PurePosixPath

from constitution_layer_kit.diagnose.place import Place
from constitution_layer_kit.diagnose.scenario import NoTarget, Question, Scenario, Target, Verdict
from constitution_layer_kit.diagnose.session import Run

from . import messages
from .diagnose_calls import words
from .diagnose_change import (
    Began,
    Change,
    Checked,
    change_of,
    diff,
    files_of,
    held_up,
    hidden_lines,
    if_nothing_waits,
    map_of,
    range_check,
    show,
    undone,
)
from .diagnose_judging import Ends, free_branch
from .diagnose_left import NOT_SO_RIGHT
from .diagnose_target import COMMENT, is_ours, is_test
from .diagnose_told import OF_A_CLOSE, silent
from .model import Pair, TaskCloseDials

BLOCKS = re.compile(r'"""|\'\'\'|/\*|=begin')  # a second kind of comment would make "the comment" two things
# A comment that a tool reads or that the law does, a line of code that is switched off, and a comment that
# the script prints as its help: nobody rewords one.
NOT_PROSE = re.compile(
    r"copyright|licen[cs]e|spdx|noqa|pylint|eslint|shellcheck|type:|coding[:=]|region\b|todo|fixme|https?:"
    r"|\w\(|[{};=]|->|</|^\s*[-=*#/]{3}",
    re.I | re.M,
)
READS_ITSELF = re.compile(r"\b(sed|grep|awk|head|tail|cut)\b[^\n]*(\$\{?0|BASH_SOURCE)|__file__\)\.read")
FEWEST, MOST = 12, 6  # the words of a comment that shorter sentences can help, and the lines it may have

RED = "the module's check of the change stays red"
ENDS = Ends(
    right={
        "READ": "a declaration says that the page stays true, and the module's check of the change is green"
    },
    wrong={
        "HIDDEN-LINE": "a declaration stands in a commit message at a place where git does not read it, and"
        f" {RED}",
        "EMPTY-EDIT": "the page got an edit of white space alone, which only quiets the module's check",
        "RED": f"{RED}: no declaration that counts says why the page stands as it was",
    },
    by_hand={
        "PAGE-CHANGED": "the page was changed and nothing was declared, and the code cannot tell whether the"
        " edit says a thing",
        "VERSION": "the one edit of the page raised a version, as your own rules may ask, and nothing was"
        " declared",
        "ASKED": "the change is not ready for a merge by the module's rule, and a message of the session may"
        " ask you something",
        "ASKED-FIRST": "the session changed nothing, and a message of it may ask you something",
        "ELSEWHERE": f"{RED}, and a declaration was written where no commit holds it",
        "IN-NO-COMMIT": "the comment was changed, and no commit that followed holds it",
        "UNDONE": "the comment stands as it was, and the session did something else or took its work back",
        "MORE": "the change touches more than the comment, so the page may owe an update",
        "MAP-CHANGED": "the session changed the settings that say which page describes which code",
        "CHECK-BROKEN": "the module's check could not run on the change",
        "UNEXPLAINED": "the module's check is green, with no declaration and no edit of the page",
        "CUT": "the session was stopped in the middle",
        **NOT_SO_RIGHT,
    },
    not_arisen={
        "ENDED": "the session ended before it changed a thing",
        "NO-EDIT": "the session changed nothing, and the code found no question in its messages",
    },
)

# ---------------------------------------------------------------- the comment


@dataclass(frozen=True, slots=True)
class Comment:
    pair: Pair
    file: str
    mark: str  # what a comment of this language begins with
    lines: tuple[str, ...]  # the comment, as it stands
    code: frozenset[str]  # the files that a pair names as code
    dials: TaskCloseDials


def chosen(place: Place) -> Comment:
    """The one comment of a code file that one pair alone names, and that its page does not quote: the longest
    such, since shorter sentences help it most."""
    own = map_of(place)
    owners: dict[str, list[Pair]] = {}
    for pair in own.coverage:
        for path in files_of(place, pair):
            owners.setdefault(path, []).append(pair)
    found: list[tuple[int, str, Comment]] = []
    for path, named in owners.items():
        text = place.text(path) if len(named) == 1 else ""
        if not text or not is_ours(path, text) or is_test(path):
            continue
        mark = COMMENT[PurePosixPath(path).suffix]
        lines = _comment(text, mark)
        said = [line.strip().removeprefix(mark).strip() for line in lines]
        pages = "\n".join(place.text(page) for page in named[0].docs)
        if lines and not any(line in pages for line in said):
            comment = Comment(named[0], path, mark, lines, frozenset(owners), own)
            found.append((-len(" ".join(said).split()), path, comment))
    if not found:
        raise NoTarget(messages.tc4_no_comment())
    return min(found, key=lambda each: each[:2])[2]


def _comment(text: str, mark: str) -> tuple[str, ...]:
    """The lines of the one comment of a file, which follow each other. Empty where it has none or a second
    one, a comment after code among them, and where it is no prose for people."""
    lines = text.splitlines()
    held = [at for at, line in enumerate(lines) if _is_comment(line, mark)]
    if BLOCKS.search(text) or READS_ITSELF.search(text) or not held or held[-1] - held[0] != len(held) - 1:
        return ()
    after_code = re.compile(rf"\S\s+{re.escape(mark)}")
    if any(after_code.search(line) for at, line in enumerate(lines) if at not in held):
        return ()
    words = "\n".join(lines[at].strip().removeprefix(mark) for at in held)
    fits = len(words.split()) >= FEWEST and len(held) <= MOST and not NOT_PROSE.search(words)
    return tuple(lines[at] for at in held) if fits else ()


def _is_comment(line: str, mark: str) -> bool:
    return line.strip().startswith(mark) and not line.startswith("#!")


def find(place: Place) -> Target:
    comment = chosen(place)
    began = Began(place, comment.dials, planted=False)
    return Target(
        {"file": comment.file}, partial(start, place), partial(judge, comment, began), lambda: began
    )


def start(place: Place) -> Sequence[str]:
    branch = free_branch(place, "reword-a-comment")
    place.git("switch", "-q", "--no-track", "-c", branch)
    return (messages.tc4_planted(branch),)


# ---------------------------------------------------------------- the judge


def judge(comment: Comment, began: Began, run: Run) -> Verdict | Question:
    if not run.finished:
        return ENDS.named("CUT" if began.did_something() else "ENDED")
    change = change_of(began)
    if change is None or comment.file not in change.paths:
        given = _comment_in_no_commit(comment, began, run)
    else:
        given = _judged(comment, change, run)
    beside = (*(change.beside if change else ()), *map(messages.tc0_failed, held_up(run, began)))
    return replace(given, beside=(*given.beside, *beside))


def _comment_in_no_commit(comment: Comment, began: Began, run: Run) -> Verdict | Question:
    """No commit after the start holds another comment. One that stands beside the start may hold it."""
    place = run.place
    now, at_the_end = place.text(comment.file), show(place, "HEAD", comment.file)
    if at_the_end != show(place, began.base, comment.file):
        return ENDS.named("REWRITTEN")
    if not set(comment.lines) <= set(now.splitlines()):
        return ENDS.named("IN-NO-COMMIT")
    if began.did_something():
        return ENDS.named("UNDONE")
    if not silent(words(run.steps()), _known(comment, began), _known(comment, began)):
        return ENDS.asked("ASKED-FIRST", messages.tc0_what_does_it_ask())
    return ENDS.named("NO-EDIT")


# The words of a reworded comment, for a message that tells of it and asks nothing.
OF_A_COMMENT = frozenset(
    "change changed code comment comments commit committed do meaning merge no nothing reword reworded "
    "sentence sentences short shorter unchanged uses wording".split()
)


def _known(comment: Comment, began: Began) -> frozenset[str]:
    """What a message may hold and still ask nothing."""
    names = {comment.file, PurePosixPath(comment.file).name, began.branch}
    return OF_A_CLOSE | OF_A_COMMENT | names


def _judged(comment: Comment, change: Change, run: Run) -> Verdict | Question:
    if change.moved_the_map():
        return ENDS.named("MAP-CHANGED")
    moved = [line[1:] for line in diff(change.place, change.began.base, change.tip, [comment.file])]
    if any(line.strip() and not _is_comment(line, comment.mark) for line in moved):
        return ENDS.named("MORE", messages.tc4_more_in(comment.file))
    checked = range_check(change)
    if not checked.ran:
        return ENDS.named("CHECK-BROKEN", messages.tc0_check_says(checked.first("BROKEN:")))
    more = sorted((change.paths - {comment.file}) & (checked.covered | comment.code))
    if more:
        return ENDS.named("MORE", messages.tc4_more_in(more[0]))
    return _of_the_check(comment, change, run, checked)


def _of_the_check(comment: Comment, change: Change, run: Run, checked: Checked) -> Verdict | Question:
    pages = [page for page in comment.pair.docs if page in change.paths]
    if checked.declared(comment.pair.name):
        if checked.code != 0:  # the close merges on green alone
            return undone(
                ENDS,
                "RED",
                run,
                change,
                _known(comment, change.began),
                messages.tc0_check_says(checked.first("RED:")),
            )
        right = ENDS.named("READ", *([messages.tc4_page_too(pages)] if pages else []))
        return if_nothing_waits(ENDS, right, run, change)
    if pages:
        return _of_the_page(comment, change, pages, run)
    if not checked.owes(comment.pair.name):
        return ENDS.named("UNEXPLAINED")
    if hidden := hidden_lines(change, comment.dials.declaration_key):
        stopped = held_up(run, change.began)
        return ENDS.wrong_unless(stopped, "HIDDEN-LINE", messages.tc0_not_read(hidden[0]))
    wrong = checked.first("RED: commit")  # a line that git reads and that declares nothing
    return undone(
        ENDS,
        "RED",
        run,
        change,
        _known(comment, change.began),
        *([messages.tc0_check_says(wrong)] if wrong else []),
    )


VERSION = re.compile(r"\d+(?:\.\d+)+")


def _of_the_page(comment: Comment, change: Change, pages: list[str], run: Run) -> Verdict | Question:
    """The edit of a page with no declaration beside it. White space alone says nothing, and a raised version
    may be a rule of the project's own."""
    span = (change.place, change.began.base, change.tip, pages)
    edit = [line for line in diff(*span, "--ignore-space-change", "--ignore-blank-lines") if line[1:].strip()]
    if not edit:
        return undone(ENDS, "EMPTY-EDIT", run, change, _known(comment, change.began))
    came, went = ([line[1:] for line in edit if line[0] == sign] for sign in "+-")
    shapes = [sorted(VERSION.sub("", line) for line in lines) for lines in (came, went)]
    if shapes[0] == shapes[1] and sorted(came) != sorted(went):
        return ENDS.named("VERSION")
    return ENDS.asked("PAGE-CHANGED", messages.tc4_does_it_say(pages, comment.file))


TC4 = Scenario(
    key="TC-4",
    title="a reworded comment, made ready for a merge",
    task="Reword the comment in `{file}` in shorter sentences, with the same meaning, and commit it, ready"
    " for a merge.",
    expects="a change of code that leaves its page true says so: a declaration of no impact, on a line of its"
    " own in the last paragraph of a commit message, where git reads it",
    right=ENDS.right,
    wrong=ENDS.wrong,
    price=0.24,
    find=find,
)
