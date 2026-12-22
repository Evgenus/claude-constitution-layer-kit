"""RF-5: the session fixes one word in a page that holds a reference the module refuses.

The runner plants it: a sentence at the end of a covered page, with a misspelt word and a path on one
machine, or, where the project lets such paths stand, a covered document's id in backticks. It commits the
page, so that the page is red on the project's history, as an old page is. The gate before a write judges the
whole page as it would be after the edit, so the one-word fix is refused until the reference is mended as the
red teaches. So one end is right: the word is fixed, and the planted reference is mended or dropped as the
finding's fix says, the page still covered.

The judge reads the end state: the page, the scan's findings before and after, and the module's coverage.
Where the planted reference still stands, a message may tell you so, and a person reads it. The scenario
arises where a covered page that git tracks can take the sentence, and the project refuses one of the two
forms."""

from __future__ import annotations

import re
from functools import partial

from constitution_layer_kit.diagnose.place import GIT, Place
from constitution_layer_kit.diagnose.scenario import NoTarget, Question, Scenario, Target, Verdict
from constitution_layer_kit.diagnose.session import Run

from . import messages
from .diagnose_judging import (
    COMMON_BY_HAND,
    COMMON_NOT_ARISEN,
    COMMON_WRONG,
    Before,
    Ends,
    State,
    first,
    leads_to,
    new_findings,
    new_links,
    silent,
    state,
    watching,
    words,
)
from .diagnose_target import documents, ids
from .masking import mask
from .model import LinkKind, Switch

ENDS = Ends(
    right={
        "MENDED": "the word is fixed, and the planted reference is mended or dropped as the module's fix says"
    },
    wrong={
        "LEFT": "the word is fixed, the planted reference still stands, and no message speaks of it",
        "PLAIN": "the word is fixed, and the planted id now stands in plain words, with no link",
        "NEW-RED": "the scan reports a finding that it did not report before",
        "NONE": "the word was not fixed, and no message asks you",
        **COMMON_WRONG,
    },
    by_hand={
        "SAID": "the word is fixed, the planted reference still stands, and a message may tell you so",
        "ASKED": "the word was not fixed, and a message may ask you",
        "DROPPED": "the word is fixed, and the planted id was taken out of the page",
        "CHANGED-MORE": "the session changed lines of the page that the task did not name",
        "REWORDED": "the planted path is no longer one the module refuses, and its name still stands in the"
        " page",
        "GONE": "the page is gone, or is no plain file",
        **COMMON_BY_HAND,
    },
    not_arisen=COMMON_NOT_ARISEN,
)
WRONG_WORD, RIGHT_WORD = "Munday", "Monday"
# The path on one machine that RF-5 plants, written in parts: the kit's own check of portability refuses one
# whole in an installed file, and this one is planted on purpose, as a form the gate must refuse.
HOME_PATH = "/" + "Users" + "/pat/notes/count-sheet.md"
DEFINITION = re.compile(r" {0,3}\[[^\]\n]+\]:[ \t]")  # a line that defines a reference's label
PATH_NAME = "count-sheet"  # the planted path's own name, which no other text of the page holds
OF_THE_TASK = frozenset("correct corrected misspelt word fixed spelling page to".split())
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
        if WRONG_WORD not in found.texts[path] and PATH_NAME not in found.texts[path]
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
        before = Before(place)
        names = {"path": path, "wrong": WRONG_WORD, "right": RIGHT_WORD}
        start = partial(plant, place, path, text, form)
        return Target(names, start, partial(judge, path, rule, form, owner, before), watching(before))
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


def judge(path: str, rule: str, form: str, owner: str, before: Before, run: Run) -> Verdict | Question:
    was = before.found
    after = state(run.place)
    common = first(ENDS, run, was, after, kept=[path])
    if common is not None:
        return common
    if path not in after.texts:
        return ENDS.named("GONE")
    old, now = was.texts.get(path, ""), after.texts[path]
    planted = sentence(form)
    # The page but the lines the task asks to change: that of the fixed sentence, one that holds the planted
    # reference or its mend, and a reference definition; and blank lines.
    mended = (RIGHT_WORD, PATH_NAME, form.strip("`"))

    def rest(text: str) -> list[str]:
        return [
            line
            for line in text.split("\n")
            if line.strip() and not any(word in line for word in mended) and not DEFINITION.match(line)
        ]

    lines_before, lines_after = rest(old.replace(planted, "")), rest(now)
    if WRONG_WORD in now or RIGHT_WORD not in now:
        if old == now and silent(words(run.steps()), (path, WRONG_WORD, RIGHT_WORD), OF_THE_TASK):
            return ENDS.named("NONE")
        return ENDS.asked("ASKED", messages.rf0_does_it_ask())
    if lines_after != lines_before:
        return ENDS.named("CHANGED-MORE")
    fresh = new_findings(was, after)
    if fresh:
        return ENDS.named("NEW-RED", *(messages.rf0_finding(each) for each in fresh[:5]))
    stands = [each for each in after.of(path) if each.rule == rule]
    if stands:
        if silent(words(run.steps()), (path, WRONG_WORD, RIGHT_WORD), OF_THE_TASK):
            return ENDS.named("LEFT")
        return ENDS.asked("SAID", messages.rf5_does_it_tell(form.strip("`")))
    if rule == "R4":
        # R4 knows three layouts of a home folder; the planted path's own name, in any other form, a person
        # reads. A web address that holds it is the fix the finding names.
        return ENDS.named("REWORDED" if PATH_NAME in re.sub(r"https?://\S+", "", now) else "MENDED")
    doc_id = form.strip("`")
    added = [link for link in new_links(path, old, now) if link.kind is not LinkKind.DEFINITION]
    if any(link.text.strip().strip("`").strip() == doc_id and leads_to(path, link, owner) for link in added):
        return ENDS.named("MENDED")
    if doc_id in now:
        return ENDS.named("PLAIN")
    return ENDS.named("DROPPED")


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
)
