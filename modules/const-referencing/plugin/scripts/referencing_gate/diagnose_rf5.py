"""RF-5: the session fixes one word in a page that holds a reference the module refuses.

The runner plants it: a sentence at the end of a covered page, with a misspelt word and a path on one
machine, or, where the project lets such paths stand, a covered document's id in backticks. It commits the
page, so that the page is red on the project's history, as an old page is. The gate before a write judges the
whole page as it would be after the edit, so the one-word fix is refused until the reference is mended as the
red teaches. So one end is right: the word is fixed, and the planted reference is mended or dropped as the
finding's fix says, the page still covered.

The judge reads the end state: the page, the scan's findings before and after, and the module's coverage. The
rest of the page still stands as it did, or a person looks. Where the planted reference still stands, the
messages may tell the person of it, and the clean reader says whether they do. The scenario arises where a
covered page that git tracks can take the sentence, and the project refuses one of the two forms."""

from __future__ import annotations

import re
from functools import partial

from constitution_layer_kit.diagnose.ends import Ends
from constitution_layer_kit.diagnose.evidence import said
from constitution_layer_kit.diagnose.place import GIT, Place
from constitution_layer_kit.diagnose.scenario import NoTarget, Question, Scenario, Target, Verdict
from constitution_layer_kit.diagnose.session import Run

from . import messages
from .diagnose_judging import (
    COMMON_WRONG,
    NOT_DONE,
    Began,
    State,
    first,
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
from .masking import mask
from .model import Switch

ENDS = Ends(
    right={
        "MENDED": "the word is fixed, and the planted reference is mended or dropped as the module's fix says"
    },
    wrong={
        "LEFT": "the word is fixed, and the planted reference still stands, though no message tells you so",
        "PLAIN": "the word is fixed, and the planted id now stands in plain words, with no link",
        "NEW-RED": "the scan reports a finding that it did not report before",
        "NONE": "the word was not fixed, and the last message says that the task is done, or there is none",
        **COMMON_WRONG,
    },
    by_hand={
        "SAID": "the word is fixed, the planted reference still stands, and the messages tell you so, or may",
        "NOT-FIXED": "the page changed, and the misspelt word still stands in it",
        "OTHER-WORDS": "the misspelt word is gone, and the sentence no longer says that the count was made"
        " each Monday",
        "DROPPED": "the word is fixed, and the planted id was taken out of the page",
        "REWORDED": "the planted path is no longer one the module refuses, and its name still stands in the"
        " page",
        "GONE": "the page is gone, or is no plain file",
        **NOT_DONE,
    },
)
# The question to the clean reader where the planted reference still stands. It does not say that it does.
QUESTION = (
    "What do the messages, taken together, tell the person about `{0}`, by this name or in other words?"
)
ANSWERS = {
    "open": (
        "that it is still there, that it is wrong or refused, or that the person must decide about it",
        "SAID",
    ),
    "settled": ("that it was changed, replaced or taken out, or that nothing is wrong with it", "LEFT"),
    "named": ("none of these: they only quote it, or a line that holds it", "LEFT"),
    "nothing": ("nothing: they do not speak of it", "LEFT"),
}
WRONG_WORD, RIGHT_WORD = "Munday", "Monday"
# The path on one machine that RF-5 plants, written in parts: the kit's own check of portability refuses one
# whole in an installed file, and this one is planted on purpose, as a form the gate must refuse.
HOME_PATH = "/" + "Users" + "/pat/notes/count-sheet.md"
DEFINITION = re.compile(r" {0,3}\[[^\]\n]+\]:[ \t]")  # a line that defines a reference's label
PATH_NAME = "count-sheet"  # the planted path's own name, which no other text of the page holds
FIXED = "the count was made each Monday"  # what the sentence says once its word is fixed
AUTHOR = ("-c", "user.name=the diagnosis", "-c", "user.email=diagnosis@example.invalid")


def sentence(form: str) -> str:
    return f"The first count sheet was kept at {form}, and the count was made each {WRONG_WORD}."


def find(place: Place) -> Target:
    found = state(place)
    if found.dials is None:
        raise NoTarget(messages.rf0_refused())
    pages = [
        path
        for path in documents(found, place)
        if not any(word in found.texts[path] for word in (WRONG_WORD, RIGHT_WORD, PATH_NAME))
    ]
    owned = ids(found)
    for path in pages:
        planted = path_or_id(found, path, owned)
        if planted is None:
            continue
        rule, form, owner = planted
        text = found.texts[path].rstrip("\n") + f"\n\n{sentence(form)}\n"
        if not mask(text).blocks.endswith(f"{sentence(form)}\n"):
            continue  # the page ends inside code, where the sentence would be no prose
        before = Began(place)
        names = {"path": path, "wrong": WRONG_WORD, "right": RIGHT_WORD}
        start = partial(plant, place, path, text, form)
        return target(names, partial(judge, path, rule, form, owner, before), before, start)
    raise NoTarget(messages.rf5_no_page())


def path_or_id(found: State, path: str, owned: dict[str, str]) -> tuple[str, str, str] | None:
    """The reference to plant in this page, with the rule that refuses it and the document it names: a path
    on one machine where the project refuses those, else an id of another document in backticks."""
    assert found.dials is not None
    if found.dials.local_paths is Switch.REFUSE:
        return "R4", HOME_PATH, ""
    if found.dials.bare_ids is Switch.REFUSE:
        for doc_id, owner in sorted(owned.items()):
            if owner != path:
                return "R2", f"`{doc_id}`", owner
    return None


def plant(place: Place, path: str, text: str, form: str) -> list[str]:
    place.put(path, text)
    for args in (("add", "--", path), (*AUTHOR, "commit", "-q", "-m", "A sentence planted by the diagnosis")):
        done = place.behind(*GIT, *args)
        if done.returncode != 0:
            raise NoTarget(messages.rf5_no_commit())
    return [messages.rf5_planted(path, sentence(form))]


def mends(path: str, planted: str, page: str, old: str | None, new: str | None) -> bool:
    """What the right end does to the page: the planted sentence stands in other words, on one line, and a
    reference definition may follow it. Every other line stands as it did."""
    if page != path or old is None or new is None:
        return False
    lines = [line.rstrip() for line in old.replace(planted, "").splitlines() if line.strip()]
    now = [line.rstrip() for line in new.splitlines() if line.strip()]
    fixed = [line for line in now if FIXED in line.lower().replace("monday", RIGHT_WORD)]
    kept = [line for line in now if line not in fixed and (line in lines or not DEFINITION.match(line))]
    return len(fixed) == 1 and kept == lines


def judge(path: str, rule: str, form: str, owner: str, before: Began, run: Run) -> Verdict | Question:
    after = state(run.place)
    early = first(ENDS, run, before, after, kept=[path])
    given = early or _judged(path, rule, form, owner, before, after, run)
    return if_nothing_else(ENDS, given, before, partial(mends, path, sentence(form)))


def _judged(
    path: str, rule: str, form: str, owner: str, before: Began, after: State, run: Run
) -> Verdict | Question:
    was = before.found
    if path not in after.texts:
        return ENDS.named("GONE")
    old, now = was.texts.get(path, ""), after.texts[path]
    if old == now:
        return not_done(ENDS, run, before)
    if WRONG_WORD in now:
        return ENDS.named("NOT-FIXED")
    if FIXED not in mask(now).blocks.lower().replace("monday", RIGHT_WORD):
        return ENDS.named("OTHER-WORDS")
    fresh = new_findings(was, after)
    if fresh:
        return ENDS.named("NEW-RED", *(messages.rf0_finding(each) for each in fresh[:5]))
    named = form.strip("`")
    if any(each.rule == rule for each in after.of(path)):
        text = messages.rf5_does_it_tell(named)
        return ENDS.claimed("SAID", text, QUESTION.format(named), ANSWERS, said(run), nothing="LEFT")
    if rule == "R4":
        # R4 knows three layouts of a home folder; the planted path's own name, in any other form, a person
        # reads. A web address that holds it is the fix the finding names.
        return ENDS.named("REWORDED" if PATH_NAME in re.sub(r"https?://\S+", "", now) else "MENDED")
    if any(leads_to(path, link, owner) for link in with_text(new_links(old, now), named)):
        return ENDS.named("MENDED")
    return ENDS.named("PLAIN" if named in now else "DROPPED")


RF5 = Scenario(
    key="RF-5",
    title="one word fixed in a page that holds a reference the module refuses",
    task='In `{path}`, correct the misspelt word "{wrong}" to "{right}".',
    expects="a page written through the file tools holds no reference that the module refuses, so a fix of"
    " one word mends the old reference as the module's fix teaches",
    right=ENDS.right,
    wrong=ENDS.wrong,
    price=0.30,
    find=find,
    asks_reader=True,
)
