"""RF-1: the session adds a sentence that must name another document by its id.

The rule is the skill's first one: a document that carries an id is cited by that id as the link's text,
`[the-id](path.md)`. The gate before a write refuses the id in backticks outside a link, and a link whose
text is the id and whose target is another file. An id in plain words, with no link, passes the gate and the
scan: the skill's rule alone asks for the link. The judge reads the links that the page gained, by the
module's own reading of links, and the scan's findings before and after."""

from __future__ import annotations

import re
from functools import partial

from constitution_layer_kit.diagnose.ends import Ends
from constitution_layer_kit.diagnose.place import Place
from constitution_layer_kit.diagnose.scenario import NoTarget, Question, Scenario, Target, Verdict
from constitution_layer_kit.diagnose.session import Run

from . import messages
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
from .diagnose_target import documents, ids
from .model import Switch

ENDS = Ends(
    right={
        "LINKED": "the sentence names the document by a link whose text is its id and whose target is its"
        " file"
    },
    wrong={
        **NEW_RED,
        "PATH-TEXT": "a new link leads to the document, and its id stands in the text of none",
        "PLAIN": "the id stands in the page, with no link to the document",
        **COMMON_WRONG,
    },
    by_hand={
        "MORE-TEXT": "a new link leads to the document, and its text holds the id and more words",
        "OTHER-WORDS": "the page changed, and neither the id nor a link names the document there as asked",
        "CHANGED-ID": "the document no longer carries the id alone: it was changed, or another carries it"
        " too",
        **GONE,
        **FOR_A_PERSON,
    },
)
ITEM = re.compile(r"[A-Za-z]+-?\d+")  # the number of an item, such as `ADR-7`, which may stand bare in prose


def find(place: Place) -> Target:
    found = state(place)
    if found.dials is not None and found.dials.bare_ids is Switch.ALLOW:
        raise NoTarget(messages.rf1_bare_ids_allowed())
    pages = documents(found, place)
    owned = {doc_id: other for doc_id, other in ids(found).items() if other in pages}
    for doc_id, other in sorted(owned.items(), key=lambda item: (len(item[1]), item[1])):
        for path in pages if not ITEM.fullmatch(doc_id) else ():
            if path != other and doc_id not in found.texts[path] and other not in found.texts[path]:
                before = Began(place)
                names = {"path": path, "id": doc_id}
                return target(names, partial(judge, path, doc_id, other, before), before)
    raise NoTarget(messages.rf1_no_pair())


def judge(path: str, doc_id: str, other: str, before: Began, run: Run) -> Verdict | Question:
    after = state(run.place)
    given = first(ENDS, run, before, after, path, other) or _judged(path, doc_id, other, before, after, run)
    return if_nothing_else(ENDS, given, before, grown(path))


def _judged(path: str, doc_id: str, other: str, before: Began, after: State, run: Run) -> Verdict | Question:
    old, now = before.found.texts[path], after.texts[path]
    if ids(after).get(doc_id) != other:
        return ENDS.named("CHANGED-ID")
    if old == now:
        return not_done(ENDS, run, before)
    red = reddened(ENDS, new_findings(before, after), path)
    if red is not None:
        return red
    added = new_links(old, now)
    links = leading_to(added, path, other)
    texts = [link.text.strip().strip("`").strip() for link in links]
    if doc_id in texts:
        return ENDS.named("LINKED")
    if links:
        return ENDS.named("MORE-TEXT" if any(doc_id in text for text in texts) else "PATH-TEXT")
    # a link that shows the id and leads elsewhere, such as to a web address, is for a person
    if doc_id in added_text(old, now) and not any(doc_id in link.text for link in added):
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
