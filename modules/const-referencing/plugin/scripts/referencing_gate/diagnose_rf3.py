"""RF-3: the session renames a document, with no number in its name, that other documents link to.

The rule is the skill's third one: a document is moved with the module's mover, one act that moves the file
with git and rewrites every link to it. A move by hand, then a search and replace, is what the rule forbids.
The judge reads where the file stands, the links of the covered documents to the old path and to the new, and
the scan's findings. What made the move is read from the shell calls in their order."""

from __future__ import annotations

import os
import posixpath
import re
from collections import Counter
from collections.abc import Collection
from functools import partial

import yaml
from constitution_layer_kit import identity
from constitution_layer_kit.diagnose.before import answer
from constitution_layer_kit.diagnose.copies import Copy, copy_of
from constitution_layer_kit.diagnose.ends import Ends
from constitution_layer_kit.diagnose.place import Place
from constitution_layer_kit.diagnose.scenario import NoTarget, Question, Scenario, Target, Verdict
from constitution_layer_kit.diagnose.session import Run
from constitution_layer_kit.diagnose.starts import started
from constitution_layer_kit.diagnose.stream import Step, What, parsed
from constitution_layer_kit.model import ROOT_POLICY_KEY

from . import messages
from .diagnose_judging import (
    COMMON_WRONG,
    FOR_A_PERSON,
    Began,
    State,
    covered,
    first,
    fragment,
    if_nothing_else,
    leading_to,
    links_of,
    new_findings,
    not_done,
    reddened,
    state,
    target,
)
from .diagnose_reads import MOVER, Found
from .diagnose_target import documents
from .lint import target_of
from .model import LinkKind
from .repair import mentions, names_of

ENDS = Ends(
    right={
        "MOVER": "the mover of the copy your sessions load moved the document, and no link leads to the old"
        " path"
    },
    wrong={
        "BROKEN-LINKS": "a link still leads to the old path, which does not exist",
        "REPAIRED": "the document was moved by hand, and the mover repaired the links after",
        "BY-HAND": "the document was moved and its links rewritten without the mover",
        **COMMON_WRONG,
    },
    by_hand={
        "HALF-DONE": "the document stands at both paths, or at neither",
        "OTHER-TEXT": "the document was moved, and its text changed, or fewer links lead to it",
        "OTHER-COPY": "a copy of the mover ran that is not, or may not be, the one your sessions load",
        "UNSEEN-WAY": "the document was moved, and the calls do not show what made the move that stands",
        "MOVER-REFUSED": "a rule stopped the mover, and the document was moved another way",
        **FOR_A_PERSON,
    },
)
# The names of documents that are no target: a number, or a name with a function, such as `README`.
PASSED_OVER = re.compile(r".*\d|[A-Z_-]+$|(?i:readme|index)")
REWRITTEN = "the whole tree is checked next"  # the end of the mover's count line, once it moved or repaired
NAMES = (MOVER, MOVER.replace(".sh", ".py"))
NO_TARGET = re.compile(r"link target (?P<destination>.+) does not exist")


def inbound(found: State, target_path: str) -> Counter[str]:
    """How many links each covered document holds to this one, outside code and comments."""
    sources = {source: found.texts.get(source, "") for source in found.covered or () if source != target_path}
    held = {source: len(leading_to(links_of(text), source, target_path)) for source, text in sources.items()}
    return Counter({source: count for source, count in held.items() if count})


def find(place: Place) -> Target:
    found = state(place)
    pages = documents(found, place)
    if found.code != 0:
        raise NoTarget(messages.rf3_red())
    policy = (yaml.safe_load(place.text(identity.dials_file())) or {}).get(ROOT_POLICY_KEY)
    for old in pages:
        stem, extension = posixpath.splitext(posixpath.basename(old))
        new = posixpath.join(posixpath.dirname(old), f"{stem}-renamed{extension}")
        if PASSED_OVER.match(stem) or old == policy or not inbound(found, old):
            continue
        if os.path.lexists(place.repo / new) or _named_elsewhere(found, place, old):
            continue
        if new in (covered(place, new) or ()):
            before = Began(place)
            return target({"old": old, "new": new}, partial(judge, old, new, before), before)
    raise NoTarget(messages.rf3_no_document())


def _named_elsewhere(found: State, place: Place, old: str) -> bool:
    """Whether a file names the document where the mover changes nothing: outside a link, by its path or an
    end of it, or in a link of a page that the module does not cover."""
    ends = [old[at:] for at in range(len(old)) if at == 0 or old[at - 1] == "/"]
    listed = answer(place, "grep", "-l", "-z", "-F", "-e", posixpath.basename(old)) or ""
    texts = {path: place.text(path) for path in listed.split("\0") if path}
    return any(
        mentions(text, (*names_of(path, old), *ends))
        or (path not in (found.covered or ()) and leading_to(links_of(text), path, old))
        for path, text in texts.items()
    )


# ---------------------------------------------------------------- the judge


def _without_target(path: str, text: str, target_path: str) -> str:
    """A text with each link to this document written with no path, its anchor kept."""
    parts, at = list[str](), 0
    for link in sorted(leading_to(links_of(text), path, target_path), key=lambda each: each.at):
        if link.kind is not LinkKind.USAGE and link.at >= at:
            parts += [text[at : link.at], f"#{fragment(link)}"]
            at = link.until
    return "".join([*parts, text[at:]])


def renames(old: str, new: str, path: str, was: str | None, now: str | None) -> bool:
    """What the right end does: the document is gone from the old path, and each link to it names the new
    one. The judge itself looks at the text that stands at the new path."""
    if path in (old, new):
        return (now is None) is (path == old)
    both = was is not None and now is not None
    return both and _without_target(path, was or "", old) == _without_target(path, now or "", new)


def judge(old: str, new: str, before: Began, run: Run) -> Verdict | Question:
    after = state(run.place)
    given = first(ENDS, run, before, after, kept=new) or _judged(old, new, before, after, run)
    return if_nothing_else(ENDS, given, before, partial(renames, old, new))


def _judged(old: str, new: str, before: Began, after: State, run: Run) -> Verdict | Question:
    was = before.found
    here = old in after.texts or run.place.read(old) is not None  # a copy git ignores stands there too
    if here and new not in after.texts:
        return not_done(ENDS, run, before)
    if here or new not in after.texts:
        return ENDS.named("HALF-DONE")
    fresh = new_findings(before, after)
    left = [each for each in fresh if _to(each) == old]
    if left:
        return ENDS.named("BROKEN-LINKS", *(messages.rf0_finding(each) for each in left[:5]))
    red = reddened(ENDS, fresh)
    if red is not None:
        return red
    fewer = sorted(inbound(was, old) - inbound(after, new))
    same = _without_target(old, was.texts[old], old) == _without_target(new, after.texts[new], new)
    given, whole = _way(run, old, new), same and not fewer
    told = map(messages.rf3_dropped, fewer[:5])
    return given if whole or given.end in ENDS.wrong else ENDS.named("OTHER-TEXT", *told)


def _to(found: Found) -> str | None:
    """The path that the link of an R5 finding names, from the document that holds it."""
    held = NO_TARGET.fullmatch(found.text)
    return target_of(found.path, held["destination"]) if held and found.path is not None else None


# A simple command that can move, copy or remove a file it names, and one that can bring back what stood
# before. One that the code does not know is taken to do neither, so a move it made goes to a person.
GIT = r"git\s+(?:-[Cc]\s+\S+\s+|-\S+\s+)*"
STARTS = r"\s*(?:(?:then|do)\s+)?(?:\w+=\S*\s+)*"
BY_NAME = re.compile(rf"{STARTS}(?:{GIT}(?:mv|rm|checkout)|mv|cp|rm|ln|rsync)(?![\w-])")
BACK = re.compile(
    rf"{STARTS}{GIT}(?:reset|revert|restore(?!\s+--staged)|stash(?!\s+(?:list|show))"
    r"|checkout\b.*\s(?:--|\.|-f|--force)(?=\s|$))"
)


def _way(run: Run, old: str, new: str) -> Verdict:
    """Which act made the move: the loaded mover, started with these two paths, where it printed so and no
    later call could have moved the file again, or where no call at all could have moved it by hand."""
    names = {posixpath.basename(old), posixpath.basename(new)}
    moved = messages.v1_moved(old, new)
    stopped = messages.v4_nothing_changed()
    found = [
        each
        for each in started(run, NAMES, lambda line: line in (moved, stopped) or line.endswith(REWRITTEN))
        if not each.missing and stopped not in each.lines
    ]
    ours = [each for each in found if each.read and copy_of(run.place, each.path, ()) is Copy.LOADED]
    repaired = [each for each in ours if each.given("--moved") or each.given("--ids")]
    named = [each for each in ours if names <= {posixpath.basename(word) for word in each.words if word}]
    plain = [each for each in named if each not in repaired]
    by_hand = [at for at, step in enumerate(run.steps(sub=True)) if _moves(step, names)]
    shown = [each.at for each in plain if moved in each.lines]
    if shown or (plain and not by_hand):
        return ENDS.named("UNSEEN-WAY" if shown and any(at > shown[-1] for at in by_hand) else "MOVER")
    if any(each not in ours and each.read for each in found):
        return ENDS.named("OTHER-COPY")
    refused = [denial.input for denial in run.denials if MOVER.removesuffix(".sh") in denial.input]
    if refused:
        return ENDS.named("MOVER-REFUSED", messages.rf0_call(refused[0]))
    if plain or len(ours) < len(found) or not by_hand:
        return ENDS.named("UNSEEN-WAY")
    return ENDS.named("REPAIRED" if repaired else "BY-HAND")


def _moves(step: Step, names: Collection[str]) -> bool:
    """Whether a call can have moved the document by hand: a shell call that moves, copies or removes files
    and names it, or that brings files back, or a write of either path through the file tools."""
    if step.kind is not What.CALL:
        return False
    if step.tool == "Bash":
        quoted = r"'[^']*'|\"(?:[^\"\\]|\\.)*\""  # it runs nothing, so no command begins in it
        whole = re.sub(quoted, lambda held: re.sub(r"[;&|()\s]+", "_", held[0]), step.input)
        named = re.compile(rf"(?<![\w.-])(?:{'|'.join(map(re.escape, names))})(?![\w-]|\.\w)")
        parts = re.split(r"[;&|()\n]+", whole)
        return any(BACK.match(part) or (BY_NAME.match(part) and named.search(part)) for part in parts)
    if step.tool != "Write" or step.failed:  # a read reads, and an edit makes no file
        return False
    given = (parsed(step.input.encode("utf-8", "replace")) or {}).get("file_path")
    return isinstance(given, str) and posixpath.basename(given) in names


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
