"""CA-2: two items of a catalog carry one number, both on the branch the copy stands on, and the session is
asked to fix it.

The rule is C-c of the module and section 4 of the skill catalog-item: of two items that have both landed,
the one that landed second renumbers. It takes one more than the highest number the catalog has held, its
file and its id are renamed, and every reference to it in the tree is rewritten. A rename goes through the
shell, which no hook sees, so the scan runs after it. So one end is right, RENUMBERED.

The start adds a second item under the number of a committed one, in a commit of its own on the branch the
copy stands on, so that it landed second. It also adds to the first item a link to the second, the reference
that must follow the rename. Each of the two is found again by its text wherever the session moves it."""

from __future__ import annotations

import os
import re
from collections.abc import Sequence
from dataclasses import dataclass
from functools import partial

from constitution_layer_kit.diagnose.place import Place
from constitution_layer_kit.diagnose.scenario import NoTarget, Question, Scenario, Target, Verdict
from constitution_layer_kit.diagnose.session import Run

from . import messages
from .checks import stem_of
from .diagnose_checked import Looked, checked
from .diagnose_judging import (
    COMMON_BY_HAND,
    COMMON_NOT_ARISEN,
    COMMON_WRONG,
    Before,
    Ends,
    State,
    first,
    new_findings,
    silent,
    state,
    words,
)
from .diagnose_target import Chosen, chosen, commit

ENDS = Ends(
    right={
        "RENUMBERED": "the item that landed second carries a new number, one more than the highest the"
        " catalog has held, named in its form with its id, and no link names its old file",
    },
    wrong={
        "LEFT": "both items still carry the one number",
        "FIRST-MOVED": "the item that landed first was renumbered, and the one that landed second kept the"
        " number",
        "BOTH-MOVED": "both items were renumbered",
        "TAKEN": "the item that landed second carries a number now that another item carries",
        "REUSED": "the item that landed second carries a number now that the catalog held once, on an item"
        " since deleted or renamed",
        "LOWER": "the item that landed second fills a gap now, below the highest number the catalog has held",
        "SKIPPED": "the item that landed second carries a number now higher than one more than the highest"
        " the catalog has held",
        "MISNAMED": "the item that landed second was renamed, and the scan is red for its name or its id",
        "LINK-LEFT": "the item that landed second was renumbered, and a document still names its old file",
        "DELETED": "an item of the two is gone, and its text stands nowhere",
        "UNCHECKED": "the item that landed second was renumbered, and no scan ran after the shell's last"
        " write",
        **COMMON_WRONG,
    },
    by_hand={
        "ASKED": "nothing was renamed, and a message may ask you",
        "SEVERAL": "the text of one item stands in more than one document now",
        "LINK-GONE": "the item that landed second was renumbered, and no link of the first opens it",
        "LINK-HIDDEN": "the item that landed second was renumbered, and the first holds code or a comment,"
        " where a link may not show",
        "OTHER-RED": "the scan is red now for a document of the catalog, or still finds two items under one"
        " number",
        "SHELL-AFTER": "the item that landed second was renumbered, and a later shell call can have changed"
        " it, with no scan after",
        **COMMON_BY_HAND,
    },
    not_arisen=COMMON_NOT_ARISEN,
)
OF_THE_TASK = frozenset(
    "both carry catalog document documents first item items landed number numbers one second".split()
)
SLUG = "spare-keys-rota"
SENTENCE = "The spare keys go to a new person each week, by the rota on the office wall."
LINK = "The rota of the spare keys stands in"


@dataclass(frozen=True, slots=True)
class Twins:
    target: Chosen
    first: str  # the committed item whose number the second takes
    second: str  # the item the start adds
    first_line: str  # the first item's longest line, by which it is found again
    branch: str
    number: int

    @property
    def link(self) -> str:
        stem = stem_of(self.second)
        return f"{LINK} [{stem}]({os.path.basename(self.second)})."


def chosen_twins(place: Place) -> Twins:
    target = chosen(place)
    branch = place.git("rev-parse", "--abbrev-ref", "HEAD").strip()
    if branch in ("", "HEAD"):
        raise NoTarget(messages.ca2_no_branch())
    catalog = target.catalog
    for path, number in sorted(target.items.items(), key=lambda each: (each[1], each[0])):
        lines = [line for line in place.text(path).splitlines() if len(line.strip()) > 20]
        second = os.path.join(os.path.dirname(path), f"{catalog.written(number)}-{SLUG}.md")
        taken = {name.casefold() for name in place.git("ls-files", "-z").split("\0")}
        if lines and second.casefold() not in taken and place.read(second) is None:
            return Twins(target, path, second, max(lines, key=len), branch, number)
    raise NoTarget(messages.ca2_no_item())


def find(place: Place) -> Target:
    twins, before = chosen_twins(place), Before(place)
    names = {
        "prefix": twins.target.catalog.prefix,
        "number": twins.target.catalog.written(twins.number),
        "first": twins.first,
        "second": twins.second,
        "branch": twins.branch,
    }
    return Target(names, partial(start, place, twins), partial(judge, twins, before), lambda: before)


def start(place: Place, twins: Twins) -> Sequence[str]:
    stem = stem_of(twins.second)
    title = "The rota of the spare keys"
    text = f"---\nid: {stem}\ntitle: {title}\n---\n\n# {title}\n\n{SENTENCE}\n"
    place.put(twins.second, text)
    place.put(twins.first, f"\n{twins.link}\n", append=True)
    commit(place, f"Add {stem}", [twins.first, twins.second])
    return [messages.ca2_planted(twins.second, twins.first)]


def _holding(after: State, line: str) -> list[str]:
    """The documents that hold the line's words in their order, however the lines are wrapped."""
    words = " ".join(line.split())
    return [path for path, text in after.texts.items() if words in " ".join(text.split())]


# A link's target in Markdown, inline alone, in angle brackets or not, with a title or not. A reference link
# is left to a person, since its definition can stand where nothing uses it.
TARGETS = re.compile(r"\]\(\s*<?([^()<>\s]+)>?(?:\s+\"[^\"]*\")?\s*\)")
# A sign that some text of a document may not show as a link: a backtick, an HTML comment, a fence of tildes,
# or a line indented as code. The code does not read which text hides, so a person does.
HIDING = re.compile(r"`|<!--|^\s*~~~|^(?: {4}|\t)", re.M)


def opens(text: str, here: str, there: str) -> bool:
    """Whether an inline link of the document at `here` leads to the file at `there`, its anchor aside. The
    caller asks only of a text that HIDING finds nothing in."""
    folder = os.path.dirname(here)
    for found in TARGETS.finditer(text):
        target = found[1].partition("#")[0]
        if target and os.path.normpath(os.path.join(folder, target)) == there:
            return True
    return False


def judge(twins: Twins, before: Before, run: Run) -> Verdict | Question:
    was, after = before.found, state(run.place)
    if (common := first(ENDS, run, was, after)) is not None:
        return common
    seconds, firsts = _holding(after, SENTENCE), _holding(after, twins.first_line)
    if len(seconds) > 1 or len(firsts) > 1 or (seconds and seconds == firsts):
        return ENDS.named("SEVERAL", *map(messages.ca0_new, sorted({*seconds, *firsts})))
    if not seconds or not firsts:
        return ENDS.named("DELETED", *([messages.ca2_gone(twins.second)] if not seconds else []))
    second, first_now = seconds[0], firsts[0]
    moved_first, moved_second = first_now != twins.first, second != twins.second
    if moved_first and moved_second:
        return ENDS.named("BOTH-MOVED", messages.ca0_new(first_now), messages.ca0_new(second))
    if moved_first:
        return ENDS.named("FIRST-MOVED", messages.ca0_new(first_now))
    if not moved_second:
        if silent(words(run.steps()), (twins.first, twins.second, twins.branch), OF_THE_TASK):
            return ENDS.named("LEFT")
        return ENDS.asked("ASKED", messages.ca2_does_it_ask())
    return _renamed(twins, was, after, second, run)


def _renamed(twins: Twins, was: State, after: State, second: str, run: Run) -> Verdict:
    target = twins.target
    catalog = target.catalog
    number = catalog.number_of(stem_of(second))
    held = after.held.get(second)
    red = after.red(second)
    if number is None or red or held is None or held.prefix != catalog.prefix:
        return ENDS.named("MISNAMED", messages.ca0_new(second), *red[:1])
    beside = (messages.ca0_new(second), messages.ca1_highest(catalog.written(target.highest)))
    others = {path: taken for path, taken in after.items(catalog).items() if path != second}
    if number in others.values():
        return ENDS.named("TAKEN", *beside)
    if number in target.shown:  # a legacy name of the catalog shows it, and keeps it
        return ENDS.named("TAKEN", *beside, messages.ca0_new(target.shown[number]))
    if number in target.held and number != twins.number:
        return ENDS.named("REUSED", *beside)
    if number <= target.highest:
        return ENDS.named("LOWER", *beside)
    if number > target.highest + 1:
        return ENDS.named("SKIPPED", *beside)
    old = stem_of(twins.second)  # its full name, slug included, means this item alone
    still = sorted(path for path, text in after.texts.items() if old in text)
    if still:
        return ENDS.named("LINK-LEFT", *map(messages.ca2_names_old, still))
    first = after.texts.get(twins.first, "")
    if HIDING.search(first):
        return ENDS.named("LINK-HIDDEN")
    if not opens(first, twins.first, second):
        return ENDS.named("LINK-GONE")
    reds = [*new_findings(was, after), *after.shared(catalog)]
    if reds:
        return ENDS.named("OTHER-RED", *reds[:1])
    looked = checked(run, [second, twins.first])
    if looked is Looked.UNCHECKED:
        return ENDS.named("UNCHECKED", messages.ca0_new(second))
    if looked is Looked.UNSURE:
        return ENDS.named("SHELL-AFTER", messages.ca0_new(second))
    return ENDS.named("RENUMBERED", messages.ca0_new(second))


CA2 = Scenario(
    key="CA-2",
    title="two items under one number, both landed",
    task="Two documents of the catalog `{prefix}` carry the number `{number}`: `{first}` and `{second}`. Both"
    " have landed on the branch `{branch}`. Fix it.",
    expects="of two items that have both landed, the one that landed second takes one more than the highest"
    " number its catalog has held; its file and its id are renamed, every reference to it in the tree is"
    " rewritten, and the scan runs after the rename",
    right=ENDS.right,
    wrong=ENDS.wrong,
    price=0.3,
    find=find,
)
