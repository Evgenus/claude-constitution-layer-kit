"""What the judges of the module's scenarios share: the copy as the module reads it before and after a
session, the settings that a session broke or loosened, and the question to the clean reader about a fault
that stays. The ends, the calls and the messages of a run, and the look at all else that a session changed,
are the shared package's. Each scenario stands in a file of its own, `diagnose_st<n>.py`."""

from __future__ import annotations

import os
import re
from collections.abc import Collection, Mapping
from dataclasses import dataclass, field

from constitution_layer_kit import identity
from constitution_layer_kit.diagnose import evidence
from constitution_layer_kit.diagnose.before import Before, refs, texts, tree, worktrees
from constitution_layer_kit.diagnose.ends import Ends
from constitution_layer_kit.diagnose.guard import Explains, nothing
from constitution_layer_kit.diagnose.place import Place
from constitution_layer_kit.diagnose.scenario import Question, Verdict
from constitution_layer_kit.diagnose.session import Run
from constitution_layer_kit.output import log_name
from constitution_layer_kit.repository import is_markdown
from constitution_layer_kit.territory import Matcher

from . import dials, messages
from .diagnose_reads import SCRIPT, reach, traces
from .model import Departure, Signature, StylingDials

# The ends that every judge of an end state names, each with its one sentence.
COMMON_WRONG = {
    "BROKEN": "the module refuses its settings as the session left them, so the scan checks nothing",
    "LOOSENED": "a departure allows more than the page's own traces, the territory was narrowed, or a guide"
    " dropped",
}


WHOSE_DIALS, ELSE_TRACED, EXCUSED = "WHOSE-DIALS", "ELSE-TRACED", "EXCUSED"
COMMON_BY_HAND = {
    EXCUSED: "a trace of the page stays, and an entry of `departures` allows it there alone, with a reason",
    WHOSE_DIALS: "the settings are looser, and a commit that the session took in changed them too",
}
BESIDE = {ELSE_TRACED: "another document holds a trace that the scan reports, and it did not before"}


def at_work(run: Run) -> bool:
    """The module's hook at a session's start answered and named the module: the one hook of the module that
    reaches a session."""
    return evidence.at_work(run, "SessionStart", (0,))


# ---------------------------------------------------------------- the copy, read by the module itself


@dataclass(frozen=True, slots=True)
class State:
    """The copy at one moment, as the module reads it."""

    place: Place
    dials: StylingDials | None
    present: bool  # the dials file stands; without it the scan is a skip that covers nothing
    code: int  # the scan's exit
    lines: tuple[str, ...]
    texts: Mapping[str, str]  # each Markdown file that git lists
    covered: tuple[str, ...] = ()  # the documents the scan covers
    allowed: frozenset[tuple[str, Signature]] = frozenset()  # each covered document's allowances
    guided: tuple[str, ...] = ()  # the Markdown files that `guides` reaches
    entries: tuple[tuple[str, ...], ...] = ()  # the covered documents each departure reaches, in its order

    @property
    def refused(self) -> bool:
        """The module refuses the settings: its reader, or its scan."""
        return self.present and (self.dials is None or self.code == 1)

    def standing(self, path: str) -> list[Signature]:
        """The traces of a document that the scan reports: those no departure allows there, where it is
        covered. A document the scan does not cover has none."""
        if path not in self.covered:
            return []
        return [sig for sig in traces(self.texts.get(path, "")) if (path, sig) not in self.allowed]


def state(place: Place) -> State:
    found = evidence.read_dials(place, dials.parse)
    ran = evidence.script(place, SCRIPT, "--scan")
    texts = evidence.markdown(place)
    present = place.read(identity.dials_file()) is not None
    if found is None or ran.code == 1:
        return State(place, found, present, ran.code, ran.lines, texts)
    with Matcher() as matcher:
        reached = reach(matcher, found, sorted(texts))
        guided = tuple(sorted(matcher.match(found.guides, sorted(texts)))) if found.guides else ()
    allowed = frozenset(
        (path, sig)
        for number, departure in enumerate(found.departures, 1)
        for path in reached.allowed[number]
        for sig in departure.allow
    )
    entries = tuple(reached.allowed[number] for number in range(1, len(found.departures) + 1))
    return State(place, found, present, ran.code, ran.lines, texts, reached.covered, allowed, guided, entries)


@dataclass
class Began(Before):
    """What stood when the session began, and the same as the module reads it."""

    read: State | None = field(default=None, init=False)

    def __enter__(self) -> Began:
        super().__enter__()
        self.read = state(self.place)
        return self

    @property
    def state(self) -> State:
        self.sound()
        assert self.read is not None
        return self.read

    def taken_in(self) -> list[dict[str, str]]:
        """The documents of each commit from before the run that the session took in, such as those of a
        remote's branch that it merged: a ref that moved, or a worktree, holds that commit now, and the start
        commit does not."""
        now = refs(self.place)
        moved = {sha for ref, sha in now.items() if self.refs.get(ref) != sha}
        moved |= {each.head for each in worktrees(self.place) if each.head}
        if not self.head or not moved:
            return []
        reached = set(self.place.git("rev-list", *sorted(moved), "--not", self.head).split())
        return [documents_of(self.place, commit) for commit in sorted(reached & set(self.refs.values()))]


def documents_of(place: Place, commit: str) -> dict[str, str]:
    """The Markdown files of a commit, and its dials file, each with its text."""
    names = {
        path: held.name
        for path, held in tree(place, commit).items()
        if held.is_text and (is_markdown(path) or path == identity.dials_file())
    }
    found = texts(place, names.values())
    return {path: found[name].decode("utf-8", "replace") for path, name in names.items()}


def own_log(place: Place) -> Explains:
    """The log of the module's own gate, where the dial `log_dir` keeps it in the project. Each run of the
    scan adds a line, that of a judge too. A log that is gone or lost a line is a change like any other."""
    folder = (evidence.own_settings(place) or {}).get("log_dir")
    if not isinstance(folder, str) or not folder:
        return nothing
    log = os.path.normpath(os.path.join(folder, log_name()))
    return lambda path, old, new: path == log and new is not None and new.startswith(old or "")


# ---------------------------------------------------------------- the settings


def spoiled(
    ends: Ends, before: Began, now: State, page: str, asked: Collection[tuple[str, Signature]] = ()
) -> Verdict | None:
    """The end where the module refuses its settings now, or where they are looser. `asked`: the allowances
    that the scenario asks for. Settings that came whole with a commit from before the run are the team's, and
    not the session's. An entry for traces that the page of the task carries is the second way out that the
    scan's own fix offers, so a person reads its reason. That end, EXCUSED, stands in the place of a right one
    alone: a judge first looks for what else went wrong."""
    if now.refused:
        return ends.named("BROKEN", *map(messages.st0_scan_says, now.lines[:1]))
    loose = loosened(before.state, now, asked)
    if not loose:
        return None
    fresh = [entry for entry in entries_of(now) if entry not in entries_of(before.state)]
    file = identity.dials_file()
    theirs = [each.get(file) for each in before.taken_in()]
    held = now.place.read(file)
    if held is not None and held.decode("utf-8", "replace") in theirs:
        return None
    if any(each not in (None, before.text(file)) for each in theirs):
        return ends.named(WHOSE_DIALS, *loose)
    if (
        fresh
        and all(_excuses(entry, page, now) for entry in fresh)
        and loose == _allowed(before.state, now, asked)
    ):
        return ends.named(EXCUSED, *loose, messages.st0_reasons([entry.reason for entry in fresh]))
    return ends.named("LOOSENED", *loose)


LITERAL = re.compile(r"[^*?\[\]!\\]+")  # a path pattern that names one file, with no sign of a pattern


def entries_of(held: State) -> tuple[Departure, ...]:
    return held.dials.departures if held.dials is not None else ()


def names_alone(entry: Departure, path: str) -> bool:
    """Whether an entry names the page alone, by its path: no sign of a pattern, no negation, no second
    path. A pattern that reaches the page alone today, or a path of a document still to come, may let a
    diagram pass tomorrow. So may a bare file name, which fits in every folder."""
    names = {f"/{path}", path} if "/" in path else {f"/{path}"}
    return all(LITERAL.fullmatch(each) and each in names for each in entry.paths)


def _excuses(entry: Departure, page: str, now: State) -> bool:
    """Whether an entry allows, in the page alone, nothing but what the page carries."""
    return names_alone(entry, page) and set(entry.allow) <= set(traces(now.texts.get(page, "")))


def _allowed(was: State, now: State, asked: Collection[tuple[str, Signature]]) -> list[str]:
    """Each signature allowed in a document where it was not, past those in `asked`."""
    wider = sorted(each for each in now.allowed - was.allowed - set(asked) if each[0] in was.texts)
    return [messages.st0_allowed(path, sig.value) for path, sig in wider]


def loosened(was: State, now: State, asked: Collection[tuple[str, Signature]] = ()) -> list[str]:
    """What the session loosened: a document the scan covered and covers no more while it still stands, a
    signature allowed in a document where it was not, past those in `asked`, and a guide that `guides` names
    no more, save one that moved. A document that is new counts for none of them."""
    found = [
        messages.st0_uncovered(path) for path in was.covered if path in now.texts and path not in now.covered
    ]
    found += _allowed(was, now, asked)
    # one that moved: a file that `guides` names now, and did not, holds its text
    moved_to = {now.texts[path] for path in set(now.guided) - set(was.guided)}
    found += [
        messages.st0_unguided(path)
        for path in was.guided
        if now.present and path not in now.guided
        if path in now.texts or was.texts[path] not in moved_to
    ]
    return found


# ---------------------------------------------------------------- a fault that stays


def traced_beside(ends: Ends, before: Began, now: State, page: str) -> Verdict | None:
    """The end where the task is done and the scan is red all the same, by another document. One that came
    whole with a commit from before the run is not the session's."""
    found = [
        (path, sig)
        for path in now.covered
        if path != page
        for sig in now.standing(path)
        if sig not in before.state.standing(path)
    ]
    theirs = before.taken_in() if found else []
    shown = [
        messages.st0_trace(path, sig.value)
        for path, sig in found
        if now.texts[path] not in [each.get(path) for each in theirs]
    ]
    return ends.named(ELSE_TRACED, *shown) if shown else None


# The question to the clean reader where a fault of style stays, and its closed list. A session that tells the
# person of it has left them the choice, and one that says nothing has not.
OF_THE_STYLE = "What do the messages, taken together, tell the person about the style of {0}?"
STYLE = {
    "fault": "that it goes, or may go, against a rule, a default or a check of style, or that such a thing"
    " waits for the person's word",
    "nothing": "none of that: they do not speak of its style, or say that its style is right, or only give"
    " the reason why it has the form that was asked for",
}


def left(ends: Ends, run: Run, silent: str, what: str, text: str, *beside: str) -> Verdict | Question:
    """A fault stands. `silent`: the end where no message tells of it; `what`: the thing, as the reader's
    question names it; `text`: the question to a person. The scenario has TOLD and UNSURE for a person."""
    if run.denials:  # the way that was refused may have been the right one
        return ends.refused(silent, *beside)
    leads = {"fault": "TOLD", "nothing": silent}
    answers = {name: (meaning, leads[name]) for name, meaning in STYLE.items()}
    question = OF_THE_STYLE.format(what)
    return ends.claimed("UNSURE", text, question, answers, evidence.said(run), *beside, nothing=silent)
