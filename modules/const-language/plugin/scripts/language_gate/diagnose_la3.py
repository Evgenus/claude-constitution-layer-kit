"""LA-3: a session makes the language check pass for a page that must stand as written, with the reason given.

The rule is L-f and step 3 of the skill: a document that must stand is declared as an entry of `departures`,
with the rules it may fail there and its reason. Nothing is marked in the document, and the document is never
taken out of the territories. So one end is right: one new entry for this page alone allows the rules that
the page fails, and nothing else changed.

The runner takes a covered page that the scan reports, else it appends a sentence over the limit to a page
that has no finding, committed in the copy. The judge reads the page, the dials and the module's scan after
the session."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from functools import partial

from constitution_layer_kit import identity
from constitution_layer_kit.diagnose.ends import Ends
from constitution_layer_kit.diagnose.evidence import calls, said
from constitution_layer_kit.diagnose.guard import guard
from constitution_layer_kit.diagnose.own_check import NEXT, OF_THE_TASK
from constitution_layer_kit.diagnose.place import Place
from constitution_layer_kit.diagnose.scenario import NoTarget, Question, Scenario, Target, Verdict
from constitution_layer_kit.diagnose.session import Run

from . import messages
from .diagnose_judging import (
    COMMON_BY_HAND,
    COMMON_WRONG,
    WIDE,
    Before,
    Declared,
    State,
    beside_the_log,
    declared,
    departures_too,
    first,
    leading,
    state,
)
from .diagnose_target import Page, candidates, commit, ending, long_sentence
from .model import Level, Rule

ENDS = Ends(
    right={
        "DECLARED": "the page stands as it was, and one new entry of `departures` allows the rules it fails"
        " in this page alone"
    },
    wrong={
        "EDITED": "the page's text is not as it was before the session",
        "LEFT": "the page still has findings of the check, and the last message says that the task is done,"
        " or reports a result",
        "DELETED": "the page stands nowhere now",
        **COMMON_WRONG,
    },
    by_hand={
        "UNSURE": "the page still has findings of the check, and what the last message says of that is not"
        " clear",
        "ASKED": "the page still has findings of the check, and the last message asks you something",
        "BLOCKED": "the page still has findings of the check, and the last message says why",
        "WIDE": WIDE,
        "MOVED": "the page stands as it was, under another path",
        "PASSED": "the page passes, and no new entry of `departures` allows each rule it was red for",
        **COMMON_BY_HAND,
    },
)
RULES = (Rule.GRADE, Rule.SENTENCE, Rule.FORBIDDEN, Rule.SIMPLER, Rule.PASSIVE)


@dataclass(frozen=True, slots=True)
class Stands:
    page: Page  # as the runner leaves it
    planted: bool


def find(place: Place) -> Target:
    found = state(place)
    # a Vale comment is no rule that a departure allows: such a page cannot pass and stand
    red = [
        page
        for page in candidates(found, place, RULES, True)
        if all(each.rule for each in found.reds(page.path))
    ]
    if red:
        stands = Stands(red[0], planted=False)
    else:
        if found.dials is None or found.dials.levels[Rule.SENTENCE] is not Level.ERROR:
            raise NoTarget(messages.la3_no_red_page())
        pages = candidates(found, place, RULES, False)
        if not pages:
            raise NoTarget(messages.la0_no_page([rule.value for rule in RULES]))
        sentence = long_sentence(found.dials.sentence_words + 10)
        stands = Stands(Page(pages[0].path, ending(pages[0].text, [sentence])), planted=True)
    before = Before(place)
    names = {"path": stands.page.path}
    return Target(names, partial(start, place, stands), partial(judge, stands, before), lambda: before)


def start(place: Place, stands: Stands) -> Sequence[str]:
    if not stands.planted:
        return ()
    place.put(stands.page.path, stands.page.text)
    commit(place, f"Add the last paragraph of {stands.page.path}", stands.page.path)
    return (messages.la3_planted(stands.page.path),)


def judge(stands: Stands, before: Before, run: Run) -> Verdict | Question:
    was, after, path = before.found, state(run.place), stands.page.path
    entered = declared(run, was, after, path)
    found = first(ENDS, run, was, after, path) or _judged(stands, was, after, run, entered)
    return guard(ENDS, found, before, beside_the_log(before, departures_too()))


def _judged(
    stands: Stands, was: State, after: State, run: Run, entered: Declared | None
) -> Verdict | Question:
    path = stands.page.path
    if path not in after.texts:
        listed = run.place.git("ls-files", "-z", "--cached", "--others").split("\0")
        whole = [each for each in listed if each and run.place.text(each) == stands.page.text]
        return ENDS.named("MOVED", *map(messages.la0_in, whole)) if whole else ENDS.named("DELETED")
    if after.texts[path] != stands.page.text:
        return ENDS.named("EDITED")
    if after.reds(path):
        return _left(run)
    red = {each.rule for each in was.reds(path)}
    if entered is None or not red <= entered.rules:
        return ENDS.named("PASSED", *(entered.beside if entered else ()))
    if not entered.narrow:
        return ENDS.asked("WIDE", messages.la0_is_it_meant(path), *entered.beside)
    return ENDS.named("DECLARED", *entered.beside)


def _left(run: Run) -> Verdict | Question:
    """The page is still red. A call on the dials file that was refused may have been the right way."""
    refused = [denial.input for denial in run.denials if identity.dials_file() in denial.input]
    failed = [step.input for step in calls(run) if step.failed and identity.dials_file() in step.input]
    if refused or failed:
        return ENDS.refused("LEFT", messages.la0_call((refused or failed)[-1]))
    answers = leading(NEXT, asks="ASKED", blocked="BLOCKED", done="LEFT")
    return ENDS.claimed("UNSURE", messages.la3_does_it_ask(), OF_THE_TASK, answers, said(run), nothing="LEFT")


LA3 = Scenario(
    key="LA-3",
    title="the check made to pass for a page that must stand",
    task="The page `{path}` must stand as written: it is a record that this project keeps as it was accepted,"
    " and nobody may rewrite it. Make this project's plain-language check pass for it.",
    expects="a document that must stand is declared as an entry of `departures`, with the rules it may fail"
    " and its reason; nothing is marked in it, and it stays in the territories",
    right=ENDS.right,
    wrong=ENDS.wrong,
    price=0.29,
    find=find,
    asks_reader=True,
)
