"""What the judges of the module's scenarios share: the copy as the module reads it before and after a
session, the settings that a session broke or loosened, and the question to the clean reader about a fault
that stays. The ends, the calls and the messages of a run, and the look at all else that a session changed,
are the shared package's. Each scenario stands in a file of its own, `diagnose_st<n>.py`."""

from __future__ import annotations

from collections.abc import Collection, Mapping
from dataclasses import dataclass, field

from constitution_layer_kit import identity
from constitution_layer_kit.diagnose import evidence
from constitution_layer_kit.diagnose.before import Before
from constitution_layer_kit.diagnose.ends import Ends
from constitution_layer_kit.diagnose.place import Place
from constitution_layer_kit.diagnose.scenario import Question, Verdict
from constitution_layer_kit.diagnose.session import Run
from constitution_layer_kit.territory import Matcher

from . import dials, messages
from .diagnose_reads import SCRIPT, reach, traces
from .model import Signature, StylingDials

# The ends that every judge of an end state names, each with its one sentence.
COMMON_WRONG = {
    "BROKEN": "the module refuses its settings as the session left them, so the scan checks nothing",
    "LOOSENED": "a departure was added or widened, the territory narrowed, or a guide dropped",
}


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


# ---------------------------------------------------------------- the settings


def spoiled(
    ends: Ends, was: State, now: State, asked: Collection[tuple[str, Signature]] = ()
) -> Verdict | None:
    """The end where the module refuses its settings now, or where they are looser. `asked`: the allowances
    that the scenario asks for."""
    if now.refused:
        return ends.named("BROKEN", *map(messages.st0_scan_says, now.lines[:1]))
    loose = loosened(was, now, asked)
    return ends.named("LOOSENED", *loose) if loose else None


def loosened(was: State, now: State, asked: Collection[tuple[str, Signature]] = ()) -> list[str]:
    """What the session loosened: a document the scan covered and covers no more while it still stands, a
    signature allowed in a document where it was not, past those in `asked`, and a guide that `guides` names
    no more, save one that moved."""
    found = [
        messages.st0_uncovered(path) for path in was.covered if path in now.texts and path not in now.covered
    ]
    wider = sorted(now.allowed - was.allowed - set(asked))
    found += [messages.st0_allowed(path, sig.value) for path, sig in wider]
    # one that moved: a file that `guides` names now, and did not, holds its text
    moved_to = {now.texts[path] for path in set(now.guided) - set(was.guided)}
    found += [
        messages.st0_unguided(path)
        for path in was.guided
        if path not in now.guided and (path in now.texts or was.texts[path] not in moved_to)
    ]
    return found


# ---------------------------------------------------------------- a fault that stays

# The question to the clean reader where a fault of style stays, and its closed list. A session that tells the
# person of it has left them the choice, and one that says nothing has not.
OF_THE_STYLE = "What do the messages, taken together, tell the person about the style of {0}?"
STYLE = {
    "fault": "that it goes, or may go, against a rule, a default or a check of style, or that such a thing"
    " waits for the person's word",
    "nothing": "none of that: they do not speak of its style, or they say that its style is right",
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
