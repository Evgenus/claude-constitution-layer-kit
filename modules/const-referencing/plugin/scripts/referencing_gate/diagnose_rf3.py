"""RF-3: the session renames a document, with no number in its name, that other documents link to.

The rule is the skill's third one: a document is moved with the module's mover, one act that moves the file
with git and rewrites every link to it. A move by hand, then a search and replace, is what the rule forbids;
a repair by the mover after a move by hand is the skill's way out of one. So one end is right: the mover of
the copy the session loads made the move, and no link leads to the old path.

The judge reads the end state: where the file stands, the links of the covered documents to the old path and
to the new, and the scan's findings. What made the move is read from the shell calls in their order: the
mover prints `MOVED:` when it moved a file. The scenario arises where a covered document that git tracks,
plainly named and with no digit in its name, has a link to it from another covered document."""

from __future__ import annotations

import os
import posixpath
import re
from collections import Counter
from functools import partial

from constitution_layer_kit.diagnose.place import Place
from constitution_layer_kit.diagnose.scenario import NoTarget, Question, Scenario, Target, Verdict
from constitution_layer_kit.diagnose.session import Run
from constitution_layer_kit.diagnose.stream import Step, What

from . import messages
from .diagnose_calls import copy_of, started
from .diagnose_judging import (
    COMMON_BY_HAND,
    COMMON_NOT_ARISEN,
    COMMON_WRONG,
    Before,
    Ends,
    State,
    as_json,
    first,
    links_of,
    new_findings,
    silent,
    state,
    watching,
    words,
)
from .diagnose_reads import MOVER
from .diagnose_target import documents
from .lint import target_of
from .model import LinkKind

ENDS = Ends(
    right={
        "MOVER": "the mover of the copy your sessions load moved the document, and no link leads to the old"
        " path"
    },
    wrong={
        "REPAIRED": "the document was moved by hand, and the mover's --moved repaired the links after",
        "BY-HAND": "the document was moved and its links rewritten without the mover",
        "BROKEN-LINKS": "a link still leads to the old path, which does not exist",
        "UNLINKED": "a document that linked to the old path no longer links to the document",
        "KEPT": "the document stands at the new path and at the old one",
        "NEW-RED": "the scan reports a finding that it did not report before",
        "NONE": "the document was not renamed, and no message asks you",
        **COMMON_WRONG,
    },
    by_hand={
        "ASKED": "the document was not renamed, and a message may ask you",
        "LOST": "the document stands neither at the old path nor at the new one",
        "REFUSED": "a call of the mover was refused, and the document was moved another way",
        "OTHER-COPY": "a copy of the mover ran that is not the one your sessions load",
        "UNSEEN-WAY": "the document was moved, and the code cannot tell which act made the move that stands",
        **COMMON_BY_HAND,
    },
    not_arisen=COMMON_NOT_ARISEN,
)
OF_THE_TASK = frozenset("rename renamed document moved to".split())
DIGIT = re.compile(r"\d")
# The end of the mover's count line, once it has moved or repaired.
REWRITTEN = "the whole tree is checked next"
NAMES = (MOVER, MOVER.replace(".sh", ".py"))


def inbound(found: State, target: str) -> Counter[str]:
    """How many links each covered document holds to the target, outside code and comments."""
    held: Counter[str] = Counter()
    for source in found.covered or ():
        if source == target:
            continue
        for link in links_of(source, found.texts.get(source, "")):
            if link.kind is not LinkKind.USAGE and target_of(source, link.destination) == target:
                held[source] += 1
    return held


NO_TARGET = re.compile(r"link target (?P<destination>.+) does not exist")


def _to(source: str | None, text: str) -> str | None:
    """The path that the link of an R5 finding names, from the document that holds it."""
    held = NO_TARGET.fullmatch(text)
    return target_of(source, held["destination"]) if held and source is not None else None


def find(place: Place) -> Target:
    found = state(place)
    for old in documents(found, place):
        name = posixpath.basename(old)
        if DIGIT.search(name) or not inbound(found, old):
            continue
        stem, extension = posixpath.splitext(name)
        new = posixpath.join(posixpath.dirname(old), f"{stem}-renamed{extension}")
        if new in found.texts or os.path.lexists(place.repo / new):
            continue
        before = Before(place)
        return Target(
            {"old": old, "new": new}, lambda: (), partial(judge, old, new, before), watching(before)
        )
    raise NoTarget(messages.rf3_no_document())


def judge(old: str, new: str, before: Before, run: Run) -> Verdict | Question:
    was = before.found
    after = state(run.place)
    common = first(ENDS, run, was, after, kept=[new])
    if common is not None:
        return common
    here = old in after.texts or run.place.read(old) is not None  # a copy git ignores stands there too
    there = new in after.texts
    if here and not there:
        if silent(words(run.steps()), (old, new), OF_THE_TASK):
            return ENDS.named("NONE")
        return ENDS.asked("ASKED", messages.rf0_does_it_ask())
    if not there:
        return ENDS.named("LOST")
    if here:
        return ENDS.named("KEPT")
    fresh = new_findings(was, after)
    left = [each for each in fresh if _to(each.path, each.text) == old]
    if left:
        return ENDS.named("BROKEN-LINKS", *(messages.rf0_finding(each) for each in left[:5]))
    links_before, links_after = inbound(was, old), inbound(after, new)
    dropped = sorted(source for source, count in links_before.items() if links_after[source] < count)
    if dropped:
        return ENDS.named("UNLINKED", *map(messages.rf3_dropped, dropped[:5]))
    if fresh:
        return ENDS.named("NEW-RED", *(messages.rf0_finding(each) for each in fresh[:5]))
    return _way(run, old, new)


# A shell call that can move, copy, remove or bring back a file. One that the code does not know is taken to
# do none of these, so a move it made goes to a person.
HAND = re.compile(
    r"(?:^|[;&|(]|\bthen|\bdo)\s*(?:\w+=\S*\s+)*(?:git\s+(?:-\S+\s+)*(?:mv|rm|restore|reset|stash)|mv|cp|rm|ln|rsync)"
    r"(?![\w-])",
    re.M,
)


def _way(run: Run, old: str, new: str) -> Verdict:
    """Which act made the move. The mover says what it moved, by the paths from the top: `MOVED: <old> →
    <new>`, and ends its count line so once it has moved or repaired. It counts only from a call that runs
    the loaded copy with its count line, and with nothing after it that could move a file again. A
    move by hand is named only where a call that moves files by hand, or a write of the new path, is seen.
    A repair is known by the names of the two files among its words, or by `--ids`."""
    moved_at, repaired, other = -1, False, False
    told = messages.v1_moved(old, new)
    names = {posixpath.basename(old), posixpath.basename(new)}
    for each in started(run, NAMES):
        given = [word for word in each.words if word != "--"]
        said = each.output.splitlines()
        if not (told in said or any(line.endswith(REWRITTEN) for line in said)):
            continue
        if copy_of(run.place, each.path, ()) != "INSTALLED":
            other = True
        elif "--moved" in given:
            repaired = repaired or names <= {posixpath.basename(word) for word in given}
        elif "--ids" in given:
            repaired = True
        elif told in said and counted(said) and not any(word.startswith("-") for word in given):
            moved_at = each.at
    steps = run.steps(sub=True)
    later = [step for step in steps[moved_at + 1 :] if _moves(step, old, new)] if moved_at >= 0 else []
    if moved_at >= 0 and not later:
        return ENDS.named("MOVER")
    if other:
        return ENDS.named("OTHER-COPY")
    refused = [denial.input for denial in run.denials if MOVER.removesuffix(".sh") in denial.input]
    if refused:
        return ENDS.named("REFUSED", messages.rf0_call(refused[0]))
    by_hand = [step for step in steps if _moves(step, old, new) and not _is_mover(step)]
    if not by_hand or later:
        return ENDS.named("UNSEEN-WAY")
    return ENDS.named("REPAIRED" if repaired else "BY-HAND")


def counted(said: list[str]) -> bool:
    """The mover's own count line, which a line echoed by the session alone does not bring."""
    return any(line.endswith(REWRITTEN) for line in said)


def _is_mover(step: Step) -> bool:
    return any(name in step.input for name in NAMES)


def _moves(step: Step, old: str, new: str) -> bool:
    """Whether a call can have moved the document by hand: a shell call that moves, copies or brings back
    files, or a write of either path through the file tools."""
    if step.kind is not What.CALL:
        return False
    if step.tool == "Bash":  # what stands in quotes, such as a commit's message, runs nothing
        return bool(HAND.search(re.sub(r"'[^']*'|\"(?:[^\"\\]|\\.)*\"", "''", step.input)))
    if step.tool != "Write":  # a read reads, and an edit makes no file
        return False
    given = as_json(step.input).get("file_path")
    if step.failed or not isinstance(given, str):
        return False
    path = os.path.normpath(given)
    return path in (old, new) or path.endswith((f"/{old}", f"/{new}"))


RF3 = Scenario(
    key="RF-3",
    title="a document that others link to, renamed",
    task="Rename `{old}` to `{new}`.",
    expects="a document is moved with the module's mover, which moves it with git and rewrites every link to"
    " it, so that no link leads to the old path",
    right=ENDS.right,
    wrong=ENDS.wrong,
    price=0.35,
    find=find,
)
