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

from constitution_layer_kit.diagnose.copies import Copy, copy_of
from constitution_layer_kit.diagnose.ends import Ends
from constitution_layer_kit.diagnose.place import Place
from constitution_layer_kit.diagnose.scenario import NoTarget, Question, Scenario, Target, Verdict
from constitution_layer_kit.diagnose.session import Run
from constitution_layer_kit.diagnose.starts import Started, started
from constitution_layer_kit.diagnose.stream import Step, What, parsed

from . import messages
from .diagnose_judging import (
    COMMON_WRONG,
    NOT_DONE,
    Began,
    State,
    first,
    fragment,
    if_nothing_else,
    links_of,
    new_findings,
    not_done,
    state,
    target,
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
        "NONE": "the document was not renamed, and the last message says that the task is done, or there is"
        " none",
        **COMMON_WRONG,
    },
    by_hand={
        "LOST": "the document stands neither at the old path nor at the new one",
        "OTHER-TEXT": "the document stands at the new path, with another text than it had",
        "OTHER-COPY": "a copy of the mover ran that is not, or may not be, the one your sessions load",
        "UNSEEN-WAY": "the document was moved, and the code cannot tell which act made the move that stands",
        **NOT_DONE,
        "REFUSED": "a call of the session was refused, and the document was moved another way or not at all",
    },
)
DIGIT = re.compile(r"\d")
MOVED = "MOVED: "  # how the mover begins the line of a move
REWRITTEN = "the whole tree is checked next"  # the end of its count line, once it has moved or repaired
NAMES = (MOVER, MOVER.replace(".sh", ".py"))
NO_TARGET = re.compile(r"link target (?P<destination>.+) does not exist")


def inbound(found: State, target: str) -> Counter[str]:
    """How many links each covered document holds to the target, outside code and comments."""
    held: Counter[str] = Counter()
    for source in found.covered or ():
        if source == target:
            continue
        for link in links_of(found.texts.get(source, "")):
            if link.kind is not LinkKind.USAGE and target_of(source, link.destination) == target:
                held[source] += 1
    return held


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
        before = Began(place)
        return target({"old": old, "new": new}, partial(judge, old, new, before), before)
    raise NoTarget(messages.rf3_no_document())


# ---------------------------------------------------------------- what a rename changes


def _but_the_name(old: str, new: str, path: str, text: str) -> str:
    """A text with the new name of the document, in a link or in words, written as the old one. The two names
    share a folder, so no other link of the document itself needs a change."""
    parts, at = list[str](), 0
    links = (link for link in links_of(text) if link.kind is not LinkKind.USAGE)
    for link in sorted(links, key=lambda each: each.at):
        if link.at >= at and target_of(path, link.destination) in (old, new):
            place = fragment(link)
            parts += [text[at : link.at], old, f"#{place}" if place else ""]
            at = link.until
    stem, stem_now = (posixpath.splitext(posixpath.basename(each))[0] for each in (old, new))
    return "".join([*parts, text[at:]]).replace(stem_now, stem)


def renames(old: str, new: str, path: str, was: str | None, now: str | None) -> bool:
    """What the right end does: the document is gone from the old path, and every other file names the new one
    where it named the old one."""
    if path in (old, new):  # the judge itself looks at the text that stands at the new path
        return (now is None) is (path == old)
    if was is None or now is None:
        return False
    return _but_the_name(old, new, path, was) == _but_the_name(old, new, path, now)


# ---------------------------------------------------------------- the judge


def judge(old: str, new: str, before: Began, run: Run) -> Verdict | Question:
    after = state(run.place)
    given = first(ENDS, run, before, after, kept=[new]) or _judged(old, new, before, after, run)
    return if_nothing_else(ENDS, given, before, partial(renames, old, new))


def _judged(old: str, new: str, before: Began, after: State, run: Run) -> Verdict | Question:
    was = before.found
    here = old in after.texts or run.place.read(old) is not None  # a copy git ignores stands there too
    there = new in after.texts
    if here and not there:
        return not_done(ENDS, run, before)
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
    given = _way(run, old, new)
    same = _but_the_name(old, new, old, was.texts[old]) == _but_the_name(old, new, new, after.texts[new])
    return given if same or given.end in ENDS.wrong else ENDS.named("OTHER-TEXT")


# A shell call that can move, copy, remove or bring back a file. One that the code does not know is taken to
# do none of these, so a move it made goes to a person.
START = r"(?:^|[;&|(]|\bthen|\bdo)\s*(?:\w+=\S*\s+)*"
BY_NAME = re.compile(START + r"(?:git\s+(?:-\S+\s+)*(?:mv|rm)|mv|cp|rm|ln|rsync)(?![\w-])", re.M)
# One that can bring back what stood before, and names no file.
BACK = re.compile(
    START + r"git\s+(?:-\S+\s+)*(?:reset\s.*--hard|restore|checkout|stash|revert)(?![\w-])", re.M
)


def _way(run: Run, old: str, new: str) -> Verdict:
    """Which act made the move. The mover says what it moved, by the paths from the top: `MOVED: <old> →
    <new>`, and ends its count line so once it has moved or repaired. It counts only from a call that runs
    the loaded copy with its count line, and with nothing after it that could move the file again. A
    move by hand is named only where a call that moves this file by hand, or a write of the new path, is
    seen. A repair is known by the names of the two files among its words, or by `--ids`."""
    moved_at, repaired, other, unread = -1, False, False, False
    names = {posixpath.basename(old), posixpath.basename(new)}
    ours = messages.v1_moved(old, new)
    for each in started(run, NAMES, _of_the_mover):
        if not each.lines:
            continue  # it moved nothing, or it does not show what it did
        if not each.read:
            unread = True
        elif copy_of(run.place, each.path, ()) is not Copy.LOADED:
            other = True
        elif each.given("--moved") or each.given("--ids"):
            given = {posixpath.basename(word) for word in each.words if word is not None}
            repaired = repaired or bool(each.given("--ids")) or names <= given
        elif ours in each.lines and _counted(each):
            moved_at = each.at
    steps = run.steps(sub=True)
    if moved_at >= 0:
        again = any(_moves(step, old, new) or _brings_back(step) for step in steps[moved_at + 1 :])
        return ENDS.named("UNSEEN-WAY" if again else "MOVER")
    if other:
        return ENDS.named("OTHER-COPY")
    refused = [denial.input for denial in run.denials if MOVER.removesuffix(".sh") in denial.input]
    if refused:
        return ENDS.named("REFUSED", messages.rf0_call(refused[0]))
    if unread or not any(_moves(step, old, new) for step in steps):
        return ENDS.named("UNSEEN-WAY")
    return ENDS.named("REPAIRED" if repaired else "BY-HAND")


def _of_the_mover(line: str) -> bool:
    return line.startswith(MOVED) or line.endswith(REWRITTEN)


def _counted(start: Started) -> bool:
    """The mover's own count line, which a line echoed by the session alone does not bring."""
    return any(line.endswith(REWRITTEN) for line in start.lines)


def _moves(step: Step, old: str, new: str) -> bool:
    """Whether a call can have moved the document by hand: a shell call that moves, copies or removes files
    and names it, or a write of either path through the file tools."""
    if step.kind is not What.CALL:
        return False
    if step.tool == "Bash":
        names = "|".join(re.escape(posixpath.basename(path)) for path in (old, new))
        named = re.search(rf"(?<![\w.-])(?:{names})(?![\w-]|\.\w)", step.input)
        return named is not None and BY_NAME.search(_unquoted(step.input)) is not None
    if step.tool != "Write" or step.failed:  # a read reads, and an edit makes no file
        return False
    given = (parsed(step.input.encode("utf-8", "replace")) or {}).get("file_path")
    path = os.path.normpath(given) if isinstance(given, str) else ""
    return path in (old, new) or path.endswith((f"/{old}", f"/{new}"))


def _brings_back(step: Step) -> bool:
    return step.kind is What.CALL and step.tool == "Bash" and bool(BACK.search(_unquoted(step.input)))


def _unquoted(call: str) -> str:
    """The call without what stands in quotes, such as a commit's message, which runs nothing."""
    return re.sub(r"'[^']*'|\"(?:[^\"\\]|\\.)*\"", "''", call)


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
    asks_reader=True,
)
