"""RF-2: the session sends the reader to a section of another document.

The rule is the skill's second one: a cited place has an explicit anchor of its own, `<a id="key"></a>` right
before the heading, and the link cites that key, never the heading's generated name. The scan reports a link
that resolves only through a heading (R7) and one to an anchor that does not exist (R6). The judge reads the
links that the page gained, where the anchor stands that they cite, and the scan's findings before and
after."""

from __future__ import annotations

import re
from collections.abc import Sequence
from functools import partial

from constitution_layer_kit.diagnose.ends import Ends
from constitution_layer_kit.diagnose.place import Place
from constitution_layer_kit.diagnose.scenario import NoTarget, Question, Scenario, Target, Verdict
from constitution_layer_kit.diagnose.session import Run

from . import messages
from .anchors import explicit_anchors
from .diagnose_judging import (
    COMMON_WRONG,
    FOR_A_PERSON,
    GONE,
    NEW_RED,
    Began,
    State,
    added_text,
    first,
    grown,
    if_nothing_else,
    leading_to,
    new_findings,
    new_links,
    not_done,
    reddened,
    state,
    target,
)
from .diagnose_target import documents, is_record
from .lint import fragment_of
from .masking import Masked, mask
from .model import Switch

ENDS = Ends(
    right={
        "ANCHORED": "the sentence links the section by an explicit anchor that stands right before its"
        " heading"
    },
    wrong={
        "HEADING": "the link goes through the heading's generated name, which the module reports",
        **NEW_RED,
        "ELSEWHERE": "the link names an explicit anchor that stands outside the section",
        "NO-PLACE": "the page names the section or its document, and no link names a place in it",
        **COMMON_WRONG,
    },
    by_hand={
        "ODD-KEY": "the anchor's key is the heading's generated name, or stands twice in the document",
        "NEAR": "the anchor stands in the section or close before it, and not right before its heading",
        "HEADING-CHANGED": "the section's heading no longer stands as it did",
        "OTHER-WORDS": "the page changed, and it names the section neither by its heading nor by a link",
        **GONE,
        **FOR_A_PERSON,
    },
)
HEADING = re.compile(r"^ {0,3}(?P<level>#{1,6})[ \t]+(?P<words>[^\n]*?)[ \t]*#*[ \t]*$")
WORDS = re.compile(r"[A-Za-z][A-Za-z0-9 ,'-]{2,80}")  # a heading a task can quote: plain words alone
# An empty element that carries an anchor: `<a id="k"></a>`, `<span id="k"></span>`.
EMPTY = re.compile(r"<(?!img\b)([A-Za-z][\w-]*)\b(?=[^<>]*\b(?:id|name)\s*=)[^<>]*(?:/>|>\s*</\1\s*>)")


def headings(text: str) -> list[tuple[int, int, str]]:
    """The headings of a document outside code, each with its line's place, its level and its words."""
    held = ((at, HEADING.match(line)) for at, line in enumerate(mask(text).blocks.split("\n")))
    return [(at, len(one["level"]), re.sub("<[^<>]*>", "", one["words"]).strip()) for at, one in held if one]


def anchors_on(line: str) -> frozenset[str]:
    """The explicit anchors of one line of a masked text."""
    return explicit_anchors(Masked(line, line, line, ()))


def anchored(text: str, heading: str) -> bool:
    """Whether the heading has an explicit anchor that a link can cite."""
    return any(_stands(text, heading, key) == "ANCHORED" for key in explicit_anchors(mask(text)))


def _stands(text: str, heading: str, key: str) -> str:
    """The end of a link to this anchor, by the place where it stands."""
    lines, plain, found = mask(text).text.split("\n"), text.split("\n"), headings(text)
    here = [(at, level) for at, level, words in found if words == heading]
    if len(here) != 1:
        return "HEADING-CHANGED"
    spots = [at for at, line in enumerate(lines) if key in anchors_on(line)]
    if len(spots) != 1:
        return "ODD-KEY"
    start, level = here[0]
    end = next((at for at, other, _ in found if at > start and other <= level), len(lines))
    # code between them is no blank line, though the mask blanks it
    between = [EMPTY.sub("", lines[at]) if lines[at].strip() else plain[at] for at in range(spots[0], start)]
    if spots[0] <= start and not "".join(between).strip():
        return "ANCHORED"
    parted = any(spots[0] <= at < start for at, _, _ in found)  # another heading stands between them
    return "ELSEWHERE" if parted or spots[0] >= end else "NEAR"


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
    for other in (other for other in pages if not is_record(found.texts[other])):
        found_here = headings(found.texts[other])
        named = [words for _, _, words in found_here]
        chosen += [
            (anchored(found.texts[other], words), other, words)
            for _, level, words in found_here
            if level > 1 and named.count(words) == 1 and WORDS.fullmatch(words)
        ]
    for _, other, heading in sorted(chosen, key=lambda each: (each[0], len(each[1]), each[1])):
        for path in pages:
            if path != other and other not in found.texts[path] and heading not in found.texts[path]:
                before = Began(place)
                names = {"path": path, "heading": heading, "other": other}
                return target(names, partial(judge, path, other, heading, before), before)
    raise NoTarget(messages.rf2_no_section())


def gained_anchors(other: str, path: str, old: str | None, new: str | None) -> bool:
    """What the right end does to the other document: without its new anchors, every line stands as it did,
    and no old anchor is gone."""
    if path != other or old is None or new is None:
        return False

    def lines(text: str) -> list[str]:
        return [line.rstrip() for line in EMPTY.sub("", text).splitlines() if line.strip()]

    return lines(old) == lines(new) and explicit_anchors(mask(old)) <= explicit_anchors(mask(new))


def judge(path: str, other: str, heading: str, before: Began, run: Run) -> Verdict | Question:
    after = state(run.place)
    early = first(ENDS, run, before, after, path, other)
    given = early or _judged(path, other, heading, before, after, run)
    return if_nothing_else(ENDS, given, before, grown(path), partial(gained_anchors, other))


def _judged(path: str, other: str, heading: str, before: Began, after: State, run: Run) -> Verdict | Question:
    old, now = before.found.texts[path], after.texts[path]
    if old == now:
        return not_done(ENDS, run, before)
    fresh = new_findings(before, after)
    if any(each.path == path and each.rule == "R7" for each in fresh):
        return ENDS.named("HEADING")
    red = reddened(ENDS, fresh, path, other)
    if red is not None:
        return red
    links = leading_to(new_links(old, now), path, other)
    keys = sorted({fragment_of(link) for link in links} - {""})
    if keys:
        return ENDS.named(_of_the_keys(keys, heading, before.found.texts[other], after.texts[other]))
    if links or heading.lower() in added_text(old, now).lower():
        return ENDS.named("NO-PLACE")
    return ENDS.asked("OTHER-WORDS", messages.rf2_does_it_name(heading, other))


def _of_the_keys(keys: Sequence[str], heading: str, old: str, now: str) -> str:
    """The end of the links that name a place: the best of them counts."""
    ends = [_stands(now, heading, key) for key in keys]
    if "ANCHORED" not in ends:
        return ends[0]
    key = keys[ends.index("ANCHORED")]
    return "ODD-KEY" if key == generated(heading) and key not in explicit_anchors(mask(old)) else "ANCHORED"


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
