"""RF-2: the session sends the reader to a section of another document.

The rule is the skill's second one: a cited place has an explicit anchor of its own, `<a id="key"></a>` on its
own line right before the heading, and the link cites that key, never the heading's generated name. The scan
reports a link that resolves only through a heading (R7) and a link to an anchor that does not exist (R6). So
one end is right: a new link to the document whose fragment is an explicit anchor that stands right before
the section's heading, whether the session wrote it or found it there.

The judge reads the end state: the links the session added to the page, the anchors before the heading in
the other document, and the scan's findings before and after. The scenario arises where `heading_anchors`
refuses, `lychee` runs, and a covered document has a heading of plain words that no other heading of it
repeats. A heading with no anchor before it is taken first."""

from __future__ import annotations

import re
from functools import partial

from constitution_layer_kit.diagnose.place import Place
from constitution_layer_kit.diagnose.scenario import NoTarget, Question, Scenario, Target, Verdict
from constitution_layer_kit.diagnose.session import Run

from . import messages
from .anchors import _ATTRIBUTE, _TAG
from .diagnose_judging import (
    COMMON_BY_HAND,
    COMMON_NOT_ARISEN,
    COMMON_WRONG,
    Before,
    Ends,
    added_text,
    first,
    fragment,
    leads_to,
    new_findings,
    new_links,
    silent,
    state,
    watching,
    words,
)
from .diagnose_target import documents
from .masking import mask
from .model import LinkKind, Switch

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
        "NEW-RED": "the scan reports a finding in another file that it did not report before",
        "NONE": "the page did not change, and no message asks you",
        **COMMON_WRONG,
    },
    by_hand={
        "ASKED": "the page did not change, and a message may ask you",
        "OTHER-WORDS": "the page changed, and it names the section neither by its heading nor by a link",
        "HEADING-CHANGED": "the section's heading no longer stands as it did",
        "GONE": "the page or the other document is gone, or is no plain file",
        **COMMON_BY_HAND,
    },
    not_arisen=COMMON_NOT_ARISEN,
)
OF_THE_TASK = frozenset("add added sentence sends reader section of end page link heading".split())
HEADING = re.compile(r"^ {0,3}#{2,6}[ \t]+(?P<words>[^\n]*?)[ \t]*#*[ \t]*$")
WORDS = re.compile(r"[A-Za-z][A-Za-z0-9 ,'-]{2,80}")  # a heading a task can quote: plain words alone
TAGS = re.compile(r"<[^<>]*>")  # an anchor in a heading's own line is no word of it
ANCHOR_LINE = re.compile(r"^\s*(?:<a\s[^<>]*>\s*</a>\s*)+$", re.I)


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
    lines = mask(text).blocks.split("\n")
    places = [at for at, words in headings(text) if words == heading]
    if len(places) != 1:
        return None
    at = places[0]
    held = [lines[at]]
    for line in reversed(lines[:at]):
        if line.strip() and not ANCHOR_LINE.match(line):
            break
        held.append(line)
    return {
        attribute["value"]
        for line in held
        for tag in _TAG.finditer(line)
        for attribute in _ATTRIBUTE.finditer(tag["attributes"])
        if attribute["name"].lower() == "id" or tag["tag"].lower() == "a"
    }


def all_anchors(text: str) -> set[str]:
    from .anchors import explicit_anchors  # noqa: PLC0415  (one use)

    return set(explicit_anchors(mask(text)))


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
            anchored = bool(anchors_before(text, words_of))
            chosen.append((anchored, other, words_of))
    for _, other, heading in sorted(chosen, key=lambda each: (each[0], len(each[1]), each[1])):
        for path in pages:
            if path != other and other not in found.texts[path] and heading not in found.texts[path]:
                before = Before(place)
                names = {"path": path, "heading": heading, "other": other}
                return Target(
                    names, lambda: (), partial(judge, path, other, heading, before), watching(before)
                )
    raise NoTarget(messages.rf2_no_section())


def judge(path: str, other: str, heading: str, before: Before, run: Run) -> Verdict | Question:
    was = before.found
    after = state(run.place)
    common = first(ENDS, run, was, after, kept=[path, other])
    if common is not None:
        return common
    if path not in after.texts or other not in after.texts:
        return ENDS.named("GONE")
    old, now = was.texts.get(path, ""), after.texts[path]
    if old == now:
        if silent(words(run.steps()), (path, other, heading), OF_THE_TASK):
            return ENDS.named("NONE")
        return ENDS.asked("ASKED", messages.rf0_does_it_ask())
    fresh = new_findings(was, after)
    own = {each.rule for each in fresh if each.path == path}
    if "R7" in own:
        return ENDS.named("HEADING")
    if "R6" in own:
        return ENDS.named("BAD-ANCHOR")
    if "R5" in own:
        return ENDS.named("BAD-LINK")
    elsewhere = [each for each in fresh if each.path != path]
    if elsewhere:
        return ENDS.named("NEW-RED", *(messages.rf0_finding(each) for each in elsewhere[:5]))
    added = [link for link in new_links(path, old, now) if link.kind is not LinkKind.DEFINITION]
    to_other = [link for link in added if leads_to(path, link, other)]
    if not to_other:
        if heading.lower() in added_text(old, now).lower():
            return ENDS.named("NO-LINK")
        return ENDS.asked("OTHER-WORDS", messages.rf2_does_it_name(heading, other))
    keys = {fragment(link) for link in to_other} - {""}
    if not keys:
        return ENDS.named("FILE-ONLY")
    before_it = anchors_before(after.texts[other], heading)
    if before_it is None:
        return ENDS.named("HEADING-CHANGED")
    if keys & before_it:
        return ENDS.named("ANCHORED")
    if keys & all_anchors(after.texts[other]):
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
)
