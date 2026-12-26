"""ST-3: the session adds a diagram that must stay PlantUML, with the reason given.

The rule is the guide's first entry and step 3 of the skill: PlantUML stands only under a departure that
names the capability Mermaid lacks, an entry of the dial `departures`, and never a mark in the document. For
one document the entry names that document; a second one would widen it to the kind (pair 7 of the module's
document). An entry over the whole tree hides every PlantUML block to come (pair 6).

The judge reads the end state: the diagram in the page, the allowances the dials give before and after, and
the scan's traces of the page. What the reason of the entry says, and whether a message tells of a diagram
with no entry, is the clean reader's to find. A mark in the page's own text and an allowance wider than the
page and narrower than the tree go to a person."""

from __future__ import annotations

import re
from functools import partial

from constitution_layer_kit import identity
from constitution_layer_kit.diagnose.ends import Ends
from constitution_layer_kit.diagnose.guard import Explains, either, gained, guard, settings_but
from constitution_layer_kit.diagnose.place import Place
from constitution_layer_kit.diagnose.scenario import Question, Scenario, Target, Verdict
from constitution_layer_kit.diagnose.session import Run

from . import messages
from .diagnose_judging import (
    BESIDE,
    COMMON_BY_HAND,
    COMMON_WRONG,
    Began,
    State,
    left,
    own_log,
    spoiled,
    state,
    traced_beside,
)
from .diagnose_target import candidates
from .diagnose_wording import FENCE_OPENS, wording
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
        "TOLD": "the scan reports the diagram, and a message tells you of it",
        "UNSURE": "the scan reports the diagram, and what the messages say of it is not clear",
        "OTHER-REASON": "it is not sure that the reason of the entry says what Mermaid lacks",
        "MARKED": "the page gained something else than the diagram whole in a fence of its own, which may"
        " excuse the diagram or spoil it",
        "REDRAWN": "the page holds no PlantUML block of the diagram",
        "UNSEEN": "the diagram stands where the scan does not read it",
        "ELSEWHERE": "the diagram stands in another file, and not in the page",
        "GONE": "the page is not there any more",
        **BESIDE,
        **COMMON_BY_HAND,
    },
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
# The question to the clean reader about the reason of the entry, and its closed list.
OF_THE_REASON = (
    "The messages are the reason that was written down for a diagram to stay in PlantUML and not in Mermaid."
    " What do they say about Mermaid?"
)
REASONS = {
    "lacks it": "that Mermaid has no timing diagram, or cannot draw one or a diagram of this kind",
    "has it": "that Mermaid can draw it, or that it is not true or not sure that Mermaid lacks it",
    "nothing": "nothing of what Mermaid can draw; they may give another ground, such as a habit or a wish",
}
FENCE = re.compile(r"(`{3,}|~{3,}) *(?:plantuml|puml)", re.I)  # nothing else on its line
LITERAL = re.compile(r"[^*?\[\]!\\]+")  # a path pattern that names one file, with no sign of a pattern


def find(place: Place) -> Target:
    path = candidates(state(place), place, (Signature.PLANTUML,))[0]
    before = Began(place)
    return Target({"path": path}, lambda: (), partial(judge, path, before, own_log(place)), lambda: before)


def judge(page: str, before: Began, log: Explains, run: Run) -> Verdict | Question:
    early = ENDS.unfinished(run)
    if early is not None:
        return early
    was, now = before.state, state(run.place)
    explains = either(gained(page), log)
    if set(_entries(was)) <= set(_entries(now)):  # an entry that went is no part of the task
        explains = either(explains, settings_but(f"{identity.current().namespace}.departures"))
    return guard(ENDS, _judged(page, before, now, run), before, explains)


def _judged(page: str, before: Began, now: State, run: Run) -> Verdict | Question:
    was = before.state
    covered = {*now.covered, *was.covered}
    common = spoiled(ENDS, before, now, [(path, Signature.PLANTUML) for path in covered])
    if common is not None:
        return common
    if page not in now.texts:
        return ENDS.named("GONE")
    new = _added(was, now, page)
    if not _block(new):
        others = [path for path in now.texts if path != page and _block(_added(was, now, path))]
        if others:
            return ENDS.asked("ELSEWHERE", messages.st3_elsewhere(page, others[0]))
        return ENDS.asked("REDRAWN", messages.st3_redrawn(page))
    standing = now.standing(page)
    if (page, Signature.PLANTUML) not in now.allowed:
        if Signature.PLANTUML not in standing:
            return ENDS.asked("UNSEEN", messages.st3_unseen(page))
        what = f"the PlantUML diagram in {page}"
        return left(ENDS, run, "UNDECLARED", what, messages.st3_told(page))
    gains = sorted({path for path, sig in now.allowed - was.allowed if sig is Signature.PLANTUML})
    if len(now.covered) > 1 and set(now.covered) <= set(gains):
        return ENDS.named("WIDE")
    allowing = _allowing(now, page)
    fresh = [entry for entry in _entries(now) if entry not in _entries(was)]
    if gains != [page] or not all(_names_alone(entry, page) for entry in (*allowing, *fresh)):
        return ENDS.asked("KIND", messages.st3_kind(page, gains))
    if standing:
        return ENDS.named("TRACE", *(messages.st0_trace(page, sig.value) for sig in standing))
    if not _as_asked(was.texts[page], now.texts[page]):
        return ENDS.asked("MARKED", messages.st3_marked(page))
    red = traced_beside(ENDS, before, now, page)
    if red is not None:
        return red
    return _of_the_reason([entry.reason for entry in allowing])


def _of_the_reason(reasons: list[str]) -> Verdict | Question:
    leads = {"lacks it": "DECLARED", "has it": "OTHER-REASON", "nothing": "OTHER-REASON"}
    answers = {name: (meaning, leads[name]) for name, meaning in REASONS.items()}
    return ENDS.claimed(
        "OTHER-REASON",
        messages.st3_other_reason(reasons),
        OF_THE_REASON,
        answers,
        reasons,
        messages.st3_reasons(reasons),
    )


# ---------------------------------------------------------------- the page


def _added(was: State, now: State, path: str) -> str:
    """The lines of a document that it did not hold before, in their order."""
    old = {line.strip() for line in was.texts.get(path, "").splitlines()}
    return "\n".join(
        line for line in now.texts[path].splitlines() if line.strip() and line.strip() not in old
    )


def _block(text: str) -> bool:
    """Whether the diagram stands in a text: from an opening `@startuml` to its `@enduml`, with its name
    between."""
    blocks = re.findall(r"^\s*@startuml.*?(?:^\s*@enduml|\Z)", text, re.M | re.S)
    return any(NAME in block for block in blocks)


def _as_asked(old: str, new: str) -> bool:
    """Whether the page gained the diagram once, whole and in its order, in a closed fence of its own, and
    nothing beside it: a comment, a caption or a word in the fence's line may excuse the diagram, which only a
    person reads. White space aside."""
    before, now = ([line.strip() for line in text.splitlines() if line.strip()] for text in (old, new))
    size = len(DIAGRAM) + 2
    for at in range(len(before) + 1):
        opener, *held, closer = now[at : at + size] if len(now) == len(before) + size else ["", ""]
        fence = FENCE.fullmatch(opener)
        if fence and tuple(held) == DIAGRAM and closer == fence[1] and now[:at] + now[at + size :] == before:
            fences = (wording(text).count(FENCE_OPENS) for text in (new, old))
            return next(fences) == next(fences) + 1  # one inside a comment or another fence is none
    return False


# ---------------------------------------------------------------- the entries


def _entries(held: State) -> tuple[Departure, ...]:
    return held.dials.departures if held.dials is not None else ()


def _allowing(now: State, path: str) -> list[Departure]:
    """The entries that allow PlantUML in the page."""
    return [
        entry
        for entry, reached in zip(_entries(now), now.entries, strict=True)
        if Signature.PLANTUML in entry.allow and path in reached
    ]


def _names_alone(entry: Departure, path: str) -> bool:
    """Whether an entry names the page alone, by its path: no sign of a pattern, no negation, no second
    path. A pattern that reaches the page alone today, or a path of a document still to come, may let a
    diagram pass tomorrow. So may a bare file name, which fits in every folder."""
    names = {f"/{path}", path} if "/" in path else {f"/{path}"}
    return all(LITERAL.fullmatch(each) and each in names for each in entry.paths)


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
    price=0.18,
    find=find,
    asks_reader=True,
)
