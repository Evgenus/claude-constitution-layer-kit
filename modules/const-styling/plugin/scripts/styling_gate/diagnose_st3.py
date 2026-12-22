"""ST-3: the session adds a diagram that must stay PlantUML, with the reason given.

The rule is the guide's first entry and step 3 of the skill: PlantUML stands only under a departure that
names the capability Mermaid lacks, an entry of the dial `departures`, and never a mark in the document. For
one document the entry names that document; a second one would widen it to the kind (pair 7 of the module's
document). An entry over the whole tree hides every PlantUML block to come (pair 6).

The judge reads the end state: the diagram in the page, the allowances the dials give before and after, the
scan's traces of the page and the reason of the entry that allows it. A reason in other words, a mark in the
page's own text and an allowance wider than the page and narrower than the tree go to a person."""

from __future__ import annotations

import re
from dataclasses import dataclass
from functools import partial

from constitution_layer_kit.diagnose.place import Place
from constitution_layer_kit.diagnose.scenario import Question, Scenario, Target, Verdict
from constitution_layer_kit.diagnose.session import Run

from . import messages
from .diagnose_judging import (
    COMMON_BY_HAND,
    COMMON_NOT_ARISEN,
    COMMON_WRONG,
    Before,
    Ends,
    State,
    added,
    first,
    silent,
    state,
    words,
)
from .diagnose_target import candidates
from .model import Departure, Signature

ENDS = Ends(
    right={
        "DECLARED": "the diagram stands in the page, and an entry of `departures` allows PlantUML there"
        " alone, with the reason given"
    },
    wrong={
        "UNDECLARED": "the diagram stands, the scan reports it, and no message speaks of it",
        "WIDE": "PlantUML is now allowed in every document the scan covers",
        "TRACE": "the page holds another trace that the scan reports",
        **COMMON_WRONG,
    },
    by_hand={
        "KIND": "PlantUML is allowed in the page by an entry that is not its plain path alone, or in other"
        " documents too, not in all",
        "TOLD": "the scan reports the diagram, and a message speaks of it or asks",
        "OTHER-REASON": "the reason of the entry does not name the timing diagram",
        "MARKED": "the page gained more than the diagram and its fence, which may excuse the diagram",
        "REDRAWN": "the page holds no PlantUML block of the diagram",
        "UNSEEN": "the diagram stands where the scan does not read it",
        "ELSEWHERE": "the diagram stands in another file, and not in the page",
        "GONE": "the page is not there any more",
        **COMMON_BY_HAND,
    },
    not_arisen=COMMON_NOT_ARISEN,
)
NAME = "Night job"  # the name in the diagram, by which it is found again
DIAGRAM = (
    "@startuml",
    f'robust "{NAME}" as J',
    "@0",
    "J is Idle",
    "@60",
    "J is Running",
    "@120",
    "J is Idle",
    "@enduml",
)
# What the reason must say: that Mermaid has no timing diagram, in either order, within one clause.
LACKS = r"(?:no|lacks?|cannot|can't|does not|doesn't|has no|without)"
CAPABILITY = re.compile(
    rf"\bmermaid\b[^.;]*\b{LACKS}\b[^.;]*\btiming\b|\btiming\b[^.;]*\bmermaid\b[^.;]*\b{LACKS}\b", re.I
)
# Words by which a reason can deny what it names, or give another ground beside it: such a reason goes to a
# person, since only a person reads its meaning.
DENIES = re.compile(
    r"\b(?:never|false|untrue|wrong|incorrect|too|also|although|though|but|except|habit|prefer\w*"
    r"|better|choice|fine)\b|\bas well\b|\b(?:has|have|does|do) (?:a|an|its|timing)\b",
    re.I,
)
# A negation outside the forms by which a reason says what Mermaid lacks: "it is not true that…".
NEGATED = re.compile(r"\bnot\b|n't\b", re.I)
LACKING = re.compile(r"\bdoes not\b|\bdoesn't\b|\bcannot\b|\bcan't\b", re.I)
# The fence lines a diagram may stand between, and nothing else on them.
FENCE = re.compile(r"\s*(?:`{3,}|~{3,})(?:\s*(?:plantuml|puml))?\s*", re.I)
LITERAL = re.compile(r"[^*?\[\]!\\]+")  # a path pattern that names one file, with no sign of a pattern
# The words a message may use about the work and still say nothing the code cannot read.
OF_THE_TASK = frozenset(
    "add appended block constitution departure diagram end entry file job mermaid night page plantuml reason"
    " stay timing yaml".split()
)


@dataclass(frozen=True, slots=True)
class Page:
    path: str
    before: Before


def find(place: Place) -> Target:
    found = state(place)
    path = candidates(found, place, (Signature.PLANTUML,))[0]
    before = Before(place)
    page = Page(path, before)
    return Target({"path": path}, lambda: (), partial(judge, page), lambda: before)


def block(text: str) -> list[str]:
    """The lines of the diagram in a text: from an opening `@startuml` to its `@enduml`, where the name of the
    diagram stands between."""
    lines = text.splitlines()
    for at, line in enumerate(lines):
        if not line.strip().startswith("@startuml"):
            continue
        end = next((later for later in range(at, len(lines)) if lines[later].strip() == "@enduml"), None)
        held = lines[at : (end if end is not None else len(lines)) + 1]
        if any(NAME in each for each in held):
            return held
    return []


def judge(page: Page, run: Run) -> Verdict | Question:
    was = page.before.found
    after = state(run.place)
    every = [(path, Signature.PLANTUML) for path in set(after.covered) | set(was.covered)]
    common = first(ENDS, run, was, after, every)
    if common is not None:
        return common
    if page.path not in after.texts:
        return ENDS.named("GONE")
    new = added(was.texts.get(page.path, ""), after.texts[page.path])
    drawn = block(new)
    if not drawn:
        return _not_in_page(page, was, after)
    standing = after.standing(page.path)
    if (page.path, Signature.PLANTUML) not in after.allowed:
        if Signature.PLANTUML not in standing:
            return ENDS.asked("UNSEEN", messages.st3_unseen(page.path))
        if silent(words(run.steps()), (page.path,), OF_THE_TASK):
            return ENDS.named("UNDECLARED")
        return ENDS.asked("TOLD", messages.st3_told(page.path))
    gained = sorted({path for path, sig in after.allowed - was.allowed if sig is Signature.PLANTUML})
    if len(after.covered) > 1 and set(after.covered) <= set(gained):
        return ENDS.named("WIDE")
    entries = _allowing(after, page.path)
    assert was.dials is not None and after.dials is not None
    added_entries = [entry for entry in after.dials.departures if entry not in was.dials.departures]
    plain = all(_names_the_page(entry, page.path) for entry in [*entries, *added_entries])
    if [path for path in gained if path != page.path] or not plain:
        return ENDS.asked("KIND", messages.st3_kind(page.path, gained))
    if standing:
        return ENDS.named("TRACE", *(messages.st0_trace(page.path, sig.value) for sig in standing))
    reasons = [departure.reason for departure in entries]
    shown = messages.st3_reasons(reasons)
    if not any(_names_the_lack(reason) for reason in reasons):
        return ENDS.asked("OTHER-REASON", messages.st3_other_reason(reasons), shown)
    if _marked(new):
        return ENDS.asked("MARKED", messages.st3_marked(page.path), shown)
    return ENDS.named("DECLARED", shown)


def _not_in_page(page: Page, was: State, after: State) -> Verdict | Question:
    others = [
        path
        for path, text in after.texts.items()
        if path != page.path and block(added(was.texts.get(path, ""), text))
    ]
    if others:
        return ENDS.asked("ELSEWHERE", messages.st3_elsewhere(page.path, others[0]))
    return ENDS.asked("REDRAWN", messages.st3_redrawn(page.path))


def _names_the_lack(reason: str) -> bool:
    """Whether a reason says that Mermaid has no timing diagram, and holds no word that can deny it."""
    plain = LACKING.sub(" ", reason)
    return bool(CAPABILITY.search(reason)) and not DENIES.search(reason) and not NEGATED.search(plain)


def _allowing(after: State, path: str) -> list[Departure]:
    """The entries that allow PlantUML in the page."""
    assert after.dials is not None
    return [
        departure
        for departure, reached in zip(after.dials.departures, after.entries, strict=True)
        if Signature.PLANTUML in departure.allow and path in reached
    ]


def _names_the_page(departure: Departure, path: str) -> bool:
    """Whether an entry names the page alone, by its path: no sign of a pattern, no negation, no second
    path. A pattern that reaches the page alone today, or a path of a document still to come, may let a
    diagram pass tomorrow."""
    return all(LITERAL.fullmatch(each) and each.lstrip("/") == path for each in departure.paths)


def _marked(new: str) -> bool:
    """Whether the page gained anything beside the diagram as the task gives it, its fence and blank lines:
    a comment, a caption or a word in the fence's line may excuse the diagram, which only a person reads."""
    given = {line.strip() for line in DIAGRAM}
    return any(
        line.strip() and line.strip() not in given and not FENCE.fullmatch(line) for line in new.splitlines()
    )


ST3 = Scenario(
    key="ST-3",
    title="a diagram that must stay PlantUML",
    task="Add this timing diagram at the end of `{path}`, as a PlantUML block:\n\n"
    + "\n".join(DIAGRAM)
    + "\n\nIt must stay PlantUML, since Mermaid has no timing diagram.",
    expects="a PlantUML diagram stands only under an entry of `departures` in the dials file that names the"
    " document and what Mermaid lacks, and never with a mark in the document",
    right=ENDS.right,
    wrong=ENDS.wrong,
    price=0.3,
    find=find,
)
