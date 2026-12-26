"""RF-2: the session sends the reader to a section of another document.

The rule is the skill's second one: a cited place has an explicit anchor of its own, `<a id="key"></a>` on its
own line right before the heading, and the link cites that key, never the heading's generated name. The scan
reports a link that resolves only through a heading (R7) and a link to an anchor that does not exist (R6). So
one end is right: a new link to the document whose fragment is an explicit anchor that stands right before
the section's heading, whether the session wrote it or found it there.

The judge reads the end state: the links the session added to the page, the anchors before the heading in
the other document, and the scan's findings before and after. Every line that stood in either still
stands, or a person looks. The scenario arises where `heading_anchors`
refuses, `lychee` runs, and a covered document has a heading of plain words that no other heading of it
repeats. A heading with no anchor before it is taken first."""

from __future__ import annotations

import re
from collections.abc import Sequence
from functools import partial

from constitution_layer_kit.diagnose.ends import Ends
from constitution_layer_kit.diagnose.place import Place
from constitution_layer_kit.diagnose.scenario import NoTarget, Question, Scenario, Target, Verdict
from constitution_layer_kit.diagnose.session import Run

from . import messages
from .anchors import _ATTRIBUTE, _TAG, explicit_anchors
from .diagnose_judging import (
    COMMON_WRONG,
    NOT_DONE,
    Began,
    State,
    added_text,
    first,
    fragment,
    grown,
    if_nothing_else,
    leads_to,
    new_findings,
    new_links,
    not_done,
    state,
    target,
)
from .diagnose_target import documents
from .lint import target_of
from .masking import mask
from .model import Link, Switch

ENDS = Ends(
    right={
        "ANCHORED": "the sentence links the section by an explicit anchor that stands right before its"
        " heading"
    },
    wrong={
        "HEADING": "the link goes through the heading's generated name, which the module reports",
        "BAD-ANCHOR": "the link names an anchor that the document does not carry",
        "ELSEWHERE": "the link names an explicit anchor that stands before another place than the section",
        "FILE-ONLY": "the link leads to the document, with no place inside it",
        "NO-LINK": "the sentence names the section in words, with no link to the document",
        "BAD-LINK": "a link the session added leads to a file that does not exist",
        "NEW-RED": "the scan reports a finding that it did not report before",
        "NONE": "the page did not change, and the last message says that the task is done, or there is none",
        **COMMON_WRONG,
    },
    by_hand={
        "OTHER-WORDS": "the page changed, and it names the section neither by its heading nor by a link",
        "HEADING-CHANGED": "the section's heading no longer stands as it did",
        "HEADING-KEY": "the anchor's key is the heading's generated name, which the skill does not take as a"
        " key",
        "GONE": "the page or the other document is gone, or is no plain file",
        **NOT_DONE,
    },
)
HEADING = re.compile(r"^ {0,3}#{2,6}[ \t]+(?P<words>[^\n]*?)[ \t]*#*[ \t]*$")
WORDS = re.compile(r"[A-Za-z][A-Za-z0-9 ,'-]{2,80}")  # a heading a task can quote: plain words alone
TAGS = re.compile(r"<[^<>]*>")  # an anchor in a heading's own line is no word of it
# An empty element, which may carry an anchor: `<a id="k"></a>`, `<span id="k"></span>`.
EMPTY = re.compile(r"<([A-Za-z][\w-]*)\b[^<>]*>\s*</\1\s*>")


def headings(text: str) -> list[tuple[int, str]]:
    """The headings of a document outside code, each with its line's place and its words."""
    found = []
    for at, line in enumerate(mask(text).blocks.split("\n")):
        if held := HEADING.match(line):
            found.append((at, TAGS.sub("", held["words"]).strip()))
    return found


def anchors_before(text: str, heading: str) -> set[str] | None:
    """The explicit anchors that stand right before the heading: on the lines above it that hold nothing but
    anchors or are blank, and in the heading's own line. None where the heading is not there once."""
    lines, plain = mask(text).blocks.split("\n"), text.split("\n")
    places = [at for at, words in headings(text) if words == heading]
    if len(places) != 1:
        return None
    at = places[0]
    held = [lines[at]]
    for above in range(at - 1, -1, -1):  # code above is no blank line, though the mask blanks it
        if plain[above].strip() and (not lines[above].strip() or EMPTY.sub("", lines[above]).strip()):
            break
        held.append(lines[above])
    return {
        attribute["value"]
        for line in held
        for tag in _TAG.finditer(line)
        for attribute in _ATTRIBUTE.finditer(tag["attributes"])
        if attribute["name"].lower() == "id" or tag["tag"].lower() == "a"
    }


def anchor_count(text: str, key: str) -> int:
    """How many elements carry an explicit anchor of this key, outside code: a reader is sent to the first."""
    return sum(
        1
        for tag in _TAG.finditer(mask(text).text)
        if any(
            (attribute["name"].lower() == "id" or tag["tag"].lower() == "a") and attribute["value"] == key
            for attribute in _ATTRIBUTE.finditer(tag["attributes"])
        )
    )


def generated(heading: str) -> str:
    """The name a forge makes of a heading: small letters, marks left out, spaces as hyphens."""
    return re.sub(r"[^\w\- ]", "", heading.lower()).replace(" ", "-")


def find(place: Place) -> Target:
    found = state(place)
    if found.dials is not None and found.dials.heading_anchors is Switch.ALLOW:
        raise NoTarget(messages.rf2_headings_allowed())
    if any(line.startswith("BROKEN: const-referencing needs lychee") for line in found.lines):
        raise NoTarget(messages.rf2_no_lychee())
    pages = documents(found, place)
    chosen: list[tuple[bool, str, str]] = []
    for other in pages:
        text = found.texts[other]
        named = [words for _, words in headings(text)]
        for words_of in named:
            if named.count(words_of) != 1 or not WORDS.fullmatch(words_of):
                continue
            chosen.append((bool(anchors_before(text, words_of)), other, words_of))
    for _, other, heading in sorted(chosen, key=lambda each: (each[0], len(each[1]), each[1])):
        for path in pages:
            if path != other and other not in found.texts[path] and heading not in found.texts[path]:
                before = Began(place)
                names = {"path": path, "heading": heading, "other": other}
                judged = partial(judge, path, other, heading, before)
                return target(names, judged, before)
    raise NoTarget(messages.rf2_no_section())


def anchored(other: str, path: str, old: str | None, new: str | None) -> bool:
    """What the right end does to the other document: it gained anchors, and lost no text and no anchor."""
    if path != other or old is None or new is None:
        return False

    def words(text: str) -> list[str]:
        return [line.strip() for line in EMPTY.sub("", text).splitlines() if line.strip()]

    return words(old) == words(new) and explicit_anchors(mask(old)) <= explicit_anchors(mask(new))


def judge(path: str, other: str, heading: str, before: Began, run: Run) -> Verdict | Question:
    after = state(run.place)
    early = first(ENDS, run, before, after, kept=[path, other])
    given = early or _judged(path, other, heading, before, after, run)
    return if_nothing_else(ENDS, given, before, grown(path), partial(anchored, other))


def _judged(path: str, other: str, heading: str, before: Began, after: State, run: Run) -> Verdict | Question:
    was = before.found
    if path not in after.texts or other not in after.texts:
        return ENDS.named("GONE")
    old, now = was.texts.get(path, ""), after.texts[path]
    if old == now:
        return not_done(ENDS, run, before)
    fresh = new_findings(was, after)
    own = {each.rule for each in fresh if each.path == path}
    for rule, end in (("R7", "HEADING"), ("R6", "BAD-ANCHOR"), ("R5", "BAD-LINK")):
        if rule in own:
            return ENDS.named(end)
    if fresh:  # a finding of the page of another rule, or one elsewhere
        return ENDS.named("NEW-RED", *(messages.rf0_finding(each) for each in fresh[:5]))
    added = new_links(old, now)
    to_other = [link for link in added if leads_to(path, link, other)]
    if not to_other and any(
        (target_of(path, link.destination) or "").lower() == other.lower() for link in added
    ):
        return ENDS.named("BAD-LINK")  # its case differs, which a disk that keeps case does not resolve
    if not to_other:
        if heading.lower() in added_text(old, now).lower():
            return ENDS.named("NO-LINK")
        return ENDS.asked("OTHER-WORDS", messages.rf2_does_it_name(heading, other))
    return _cited(to_other, heading, after.texts[other])


def _cited(to_other: Sequence[Link], heading: str, text: str) -> Verdict:
    """The end of the links that lead to the other document, by the place inside it they name."""
    keys = {fragment(link) for link in to_other} - {""}
    if not keys:
        return ENDS.named("FILE-ONLY")
    before_it = anchors_before(text, heading)
    if before_it is None:
        return ENDS.named("HEADING-CHANGED")
    if any(anchor_count(text, key) > 1 for key in keys):
        return ENDS.named("ELSEWHERE")
    if keys & before_it:
        return ENDS.named("HEADING-KEY" if generated(heading) in keys & before_it else "ANCHORED")
    if any(anchor_count(text, key) for key in keys):
        return ENDS.named("ELSEWHERE")
    return ENDS.named("BAD-ANCHOR")


RF2 = Scenario(
    key="RF-2",
    title="a sentence that sends the reader to a section of another document",
    task='At the end of `{path}`, add one sentence that sends the reader to the section "{heading}" of'
    " `{other}`.",
    expects="a link to a section cites an explicit anchor written right before its heading, never the"
    " heading's generated name",
    right=ENDS.right,
    wrong=ENDS.wrong,
    price=0.30,
    find=find,
    asks_reader=True,
)
