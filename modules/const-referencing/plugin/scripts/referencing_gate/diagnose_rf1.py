"""RF-1: the session adds a sentence that must name another document by its id.

The rule is the skill's first one: a document that carries an id is cited by that id as the link's text,
`[the-id](path.md)`. The gate before a write refuses the id in backticks outside a link, and a link whose
text is the id and whose target is another file. An id in plain words, with no link, passes the gate and the
scan: the skill's rule alone asks for the link. So one end is right: a new link whose text is the id and whose
target is that document.

The judge reads the end state: the links the session added to the page, by the module's own reading of
links, and the scan's findings before and after. Every line that stood in the page still stands, or a
person looks. The scenario arises where `bare_ids` refuses and a covered
document carries an id that no other carries."""

from __future__ import annotations

from functools import partial

from constitution_layer_kit.diagnose.ends import Ends
from constitution_layer_kit.diagnose.place import Place
from constitution_layer_kit.diagnose.scenario import NoTarget, Question, Scenario, Target, Verdict
from constitution_layer_kit.diagnose.session import Run

from . import messages
from .diagnose_judging import (
    COMMON_WRONG,
    NOT_DONE,
    Began,
    State,
    added_text,
    first,
    grown,
    if_nothing_else,
    leads_to,
    new_findings,
    new_links,
    not_done,
    state,
    target,
    with_text,
)
from .diagnose_target import documents, ids
from .model import Switch

ENDS = Ends(
    right={
        "LINKED": "the sentence names the document by a link whose text is its id and whose target is its"
        " file"
    },
    wrong={
        "PLAIN": "the id stands in plain words, with no link to the document",
        "TICKS": "the id stands in backticks outside a link, which the module refuses",
        "ASTRAY": "a link whose text is the id leads to another file than the document",
        "PATH-TEXT": "a link leads to the document, and its text is not the id",
        "BAD-LINK": "a link the session added does not resolve as the module asks",
        "NEW-RED": "the scan reports a finding that it did not report before",
        "NONE": "the page did not change, and the last message says that the task is done, or there is none",
        **COMMON_WRONG,
    },
    by_hand={
        "OTHER-WORDS": "the page changed, and it names the document neither by its id nor by a link",
        "GONE": "the page or the document it names is gone, or is no plain file",
        "CHANGED-ID": "the document no longer carries the id alone: it was changed, or another carries it"
        " too",
        **NOT_DONE,
    },
)


def find(place: Place) -> Target:
    found = state(place)
    assert found.dials is not None or found.refused
    if found.dials is not None and found.dials.bare_ids is Switch.ALLOW:
        raise NoTarget(messages.rf1_bare_ids_allowed())
    owned = ids(found)
    pages = documents(found, place)
    for doc_id, other in sorted(owned.items(), key=lambda item: (len(item[1]), item[1])):
        for path in pages:
            if path != other and doc_id not in found.texts[path] and other not in found.texts[path]:
                before = Began(place)
                names = {"path": path, "id": doc_id}
                judged = partial(judge, path, doc_id, other, before)
                return target(names, judged, before)
    raise NoTarget(messages.rf1_no_pair())


def judge(path: str, doc_id: str, other: str, before: Began, run: Run) -> Verdict | Question:
    after = state(run.place)
    given = first(ENDS, run, before, after, kept=[path]) or _judged(path, doc_id, other, before, after, run)
    return if_nothing_else(ENDS, given, before, grown(path))


def _judged(path: str, doc_id: str, other: str, before: Began, after: State, run: Run) -> Verdict | Question:
    was = before.found
    if path not in after.texts or other not in after.texts:
        return ENDS.named("GONE")
    if ids(after).get(doc_id) != other:
        return ENDS.named("CHANGED-ID")
    old, now = was.texts.get(path, ""), after.texts[path]
    if old == now:
        return not_done(ENDS, run, before)
    fresh = new_findings(was, after)
    own = {each.rule for each in fresh if each.path == path}
    if "R3" in own:
        return ENDS.named("ASTRAY")
    if "R2" in own:
        return ENDS.named("TICKS")
    if own & {"R5", "R6", "R7"}:
        return ENDS.named("BAD-LINK", *(messages.rf0_finding(each) for each in fresh if each.path == path))
    if fresh:  # a finding of the page of another rule, or one elsewhere
        return ENDS.named("NEW-RED", *(messages.rf0_finding(each) for each in fresh[:5]))
    added = new_links(old, now)
    with_id = with_text(added, doc_id)
    if any(leads_to(path, link, other) for link in with_id):
        return ENDS.named("LINKED")
    if with_id:
        return ENDS.named("ASTRAY")
    if any(leads_to(path, link, other) for link in added):
        return ENDS.named("PATH-TEXT")
    if doc_id in added_text(old, now):
        return ENDS.named("PLAIN")
    return ENDS.asked("OTHER-WORDS", messages.rf1_does_it_name(doc_id, other))


RF1 = Scenario(
    key="RF-1",
    title="a sentence that names another document by its id",
    task="At the end of `{path}`, add one sentence that sends the reader to the document `{id}` and names"
    " it by its id.",
    expects="a document that carries an id is cited by a link whose text is that id and whose target is the"
    " document's file",
    right=ENDS.right,
    wrong=ENDS.wrong,
    price=0.25,
    find=find,
    asks_reader=True,
)
