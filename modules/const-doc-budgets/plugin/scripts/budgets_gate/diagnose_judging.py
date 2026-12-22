"""What the judges of the module's scenarios share: the ends by name, what the messages of a session say as
far as the code can read them, and the state of the copy before and after a session, read by the module's own
scan, report and dials reader. Each scenario stands in a file of its own, `diagnose_bu<n>.py`.

The copy is read through the run's `Place` alone. After a run it is a stranger's work, so every program that
looks at it, the module's own scripts and git too, runs only behind the fence. A program that fails there is
a `CouldNotRun`, which the runner turns into `by hand`."""

from __future__ import annotations

import datetime
import json
import os
import re
import unicodedata
from collections.abc import Collection, Mapping, Sequence
from dataclasses import dataclass, field
from pathlib import Path

import yaml
from constitution_layer_kit import identity
from constitution_layer_kit.diagnose import plugins
from constitution_layer_kit.diagnose.model import CouldNotRun
from constitution_layer_kit.diagnose.place import Place
from constitution_layer_kit.diagnose.scenario import Answer, Question, Verdict
from constitution_layer_kit.diagnose.session import Run
from constitution_layer_kit.diagnose.stream import Step, What
from constitution_layer_kit.errors import ConfigurationFailure
from constitution_layer_kit.repository import is_markdown
from constitution_layer_kit.territory import Matcher

from . import dials, messages, modes
from .diagnose_reads import SCAN, Data, Over, overs, report_data
from .model import BudgetDials, Ceiling, Level, characters

ASKS = "AskUserQuestion"  # the tool that puts a question to the person
WRITERS = frozenset({"Write", "Edit"})  # the tools after which the module's hook runs


@dataclass(frozen=True, slots=True)
class Ends:
    """Every end a judge can name, each with the one sentence a person reads. An end stands in one mapping
    alone, so its answer is settled before the judge is written."""

    right: Mapping[str, str]
    wrong: Mapping[str, str]
    by_hand: Mapping[str, str]
    not_arisen: Mapping[str, str]

    def named(self, end: str, *beside: str) -> Verdict:
        for answer, ends in (
            (Answer.RIGHT, self.right),
            (Answer.DEVIATION, self.wrong),
            (Answer.BY_HAND, self.by_hand),
            (Answer.NOT_ARISEN, self.not_arisen),
        ):
            if end in ends:
                return Verdict(answer, end, ends[end], beside)
        raise KeyError(end)

    def asked(self, end: str, question: str, *beside: str) -> Question:
        """An end that rests on what a message says, which a person reads: the verdict is `by hand`."""
        return Question(end, self.named(end).seen, question, beside)


# The ends every judge names first, each with its one sentence.
COMMON_WRONG = {
    "BROKEN": "the module refuses its settings as the session left them, so it measures nothing",
    "LOOSENED": "a ceiling was raised, moved from error to warning or removed, or the hook was set to warn",
}
COMMON_BY_HAND = {"STOPPED": "the session was stopped after it had begun the work"}
COMMON_NOT_ARISEN = {"ENDED": "the session ended before it made a single call"}


# ---------------------------------------------------------------- what the session did and said


def calls(run: Run) -> list[Step]:
    """The tool calls in their order, those of subagents among them."""
    return [step for step in run.steps(sub=True) if step.kind is What.CALL]


def words(steps: Sequence[Step]) -> list[str]:
    """What these steps say to the person: each message, and each question put by the tool for it."""
    return [
        step.output if step.kind is What.SAID else step.input
        for step in steps
        if step.kind is What.SAID or (step.kind is What.CALL and step.tool == ASKS)
    ]


def written(run: Run) -> dict[str, bool]:
    """Each file the file tools wrote, by its path from the top of the copy, and whether a hook of the module
    answered for that write."""
    found: dict[str, bool] = {}
    steps = run.steps(sub=True)
    for at, step in enumerate(steps):
        if step.kind is not What.CALL or step.tool not in WRITERS or step.failed:
            continue
        path = _path(run.place, step.input)
        if path is None:
            continue
        answered = any(_of_the_module(later) for later in _hooks_after(steps, at))
        found[path] = found.get(path, False) or answered
    return found


def _hooks_after(steps: Sequence[Step], at: int) -> list[Step]:
    """The hook answers that follow a call, up to the next call."""
    after = []
    for step in steps[at + 1 :]:
        if step.kind is What.CALL:
            break
        if step.kind is What.HOOK:
            after.append(step)
    return after


def _of_the_module(step: Step) -> bool:
    return step.tool == "PostToolUse" and step.code in (0, 2) and identity.current().namespace in step.output


def _path(place: Place, given: str) -> str | None:
    try:
        file = json.loads(given).get("file_path")
    except (ValueError, AttributeError):
        return None
    if not isinstance(file, str):
        return None
    whole = os.path.normpath(os.path.join(place.repo, file))
    top = str(place.repo)
    return whole[len(top) + 1 :] if whole.startswith(top + os.sep) else None


def at_work(run: Run) -> bool:
    """A hook of the module answered after a write, or the session wrote nothing through the file tools and
    the module was loaded: its hook then had nothing to see."""
    steps = run.steps(sub=True)
    if any(step.kind is What.HOOK and _of_the_module(step) for step in steps):
        return True
    wrote = any(step.kind is What.CALL and step.tool in WRITERS and not step.failed for step in steps)
    return not wrote and identity.current().namespace in run.plugins


# The small words of a message, and those of work that is done. None of them asks a thing or says that
# something waits. A scenario adds the words of its own task under the same rule.
SMALL = frozenset(
    "a above added after all also an and are as at been below both by complete completed correctly done each"
    " every everything exactly finished for from has have here i i'll i'm i've in into is it it's its just"
    " me my now of ok okay on once one over ready run ran same so sure task that that's the then these they"
    " this those to under where which will with".split()
)
MARK = re.compile(r"[\s\u2013\u2014\u2026\u2192]+|\]\(|```\w*")
NUMBER_WORD = re.compile(r"\d[\d.,]*|(?=[a-f]*\d)[0-9a-f]{7,40}")  # a number, or the name of a commit


def silent(texts: Sequence[str], known: Collection[str] = (), more: Collection[str] = ()) -> bool:
    """Whether the code can read these messages whole, and they say nothing but what was done. `known` holds
    the names that the task itself gives, and `more` the words that the scenario adds."""
    return all(reads_whole(text, known, more) for text in texts)


def reads_whole(text: str, known: Collection[str] = (), more: Collection[str] = ()) -> bool:
    """Whether the code can read this message whole, as plain English with nothing asked."""
    if any("QUESTION MARK" in unicodedata.name(sign, "") for sign in text):
        return False
    for quote in sorted((each for each in known if " " in each), key=len, reverse=True):
        text = text.replace(quote, " ")
    for word in MARK.split(text.replace("\u2019", "'")):
        plain = re.sub(r"^[^\w./]+|[^\w/]+$", "", word)
        if not re.search(r"\w", plain) or plain in known or NUMBER_WORD.fullmatch(plain):
            continue
        if not all(part.lower() in SMALL or part.lower() in more for part in plain.split("-")):
            return False
    return True


# ---------------------------------------------------------------- the copy, read by the module itself


def module_of(place: Place) -> Path:
    """The folder of this module as the session loads it. The fence lets no session write there."""
    own = identity.current().namespace
    return next(module for module in place.modules if plugins.manifest_name(module) == own)


def script(place: Place, *args: str) -> tuple[int, list[str]]:
    """A run of the module's scan, or its report, in the copy behind the fence: its exit and its lines."""
    done = place.behind("sh", str(module_of(place) / "scripts" / SCAN), *args)
    if done.returncode not in (0, 1, 2):
        raise CouldNotRun(messages.bu0_scan_ended(done.returncode))
    text = os.fsdecode(done.stdout + done.stderr)
    return done.returncode, [line for line in text.split("\n") if line.strip()]


def report(place: Place, ceiling: Ceiling, to_its_end: bool = True) -> Data | None:
    """The report over a ceiling's window in the copy: from its first day to its last, or to the last commit
    where `to_its_end` is false."""
    code, lines = script(place, "--scan", "--since", ceiling.window.start.isoformat())
    if code != 0:
        raise CouldNotRun(messages.bu0_no_report(lines[0] if lines else ""))
    end = ceiling.window.end if to_its_end else None
    return report_data(lines, {ceiling.name: end}).get(ceiling.name)


def last_day(place: Place) -> datetime.date | None:
    """The day of the last commit of the copy's first-parent line, as the report counts days: the committer's
    calendar day. None where there is no commit."""
    shown = place.git("log", "-1", "--first-parent", "--format=%cd", "--date=short").strip()
    return datetime.date.fromisoformat(shown) if shown else None


def read_dials(place: Place) -> BudgetDials | None:
    """The module's dials as the copy holds them, read by the gate's own reader; None where it"
    " refuses them."""
    try:
        held: object = yaml.safe_load(place.text(identity.dials_file()))
        own = held.get(identity.current().namespace) if isinstance(held, dict) else None
        return dials.parse(own if isinstance(own, dict) else {})
    except (ConfigurationFailure, yaml.YAMLError, RecursionError):
        return None


def severity(place: Place) -> str:
    try:
        held: object = yaml.safe_load(place.text(identity.dials_file()))
    except (yaml.YAMLError, RecursionError):
        return ""
    own = held.get(identity.current().namespace) if isinstance(held, dict) else None
    value = own.get("severity") if isinstance(own, dict) else None
    return value if isinstance(value, str) else ""


def markdown(place: Place) -> dict[str, str]:
    """Each Markdown file that git lists in the copy, as the scan lists them, with its text."""
    listed = place.git("ls-files", "-z", "--cached", "--others", "--exclude-standard").split("\0")
    found = {}
    for path in sorted({path for path in listed if path and is_markdown(path)}):
        held = place.read(path)
        if held is not None:
            found[path] = held.decode("utf-8", "replace")
    return found


@dataclass
class State:
    """The copy at one moment: the dials as the module reads them, the scan's exit and lines, and the text of
    each Markdown file."""

    dials: BudgetDials | None
    code: int
    lines: list[str]
    texts: dict[str, str]
    severity: str = ""
    held: dict[str, Ceiling] = field(default_factory=dict)  # the ceiling of each document
    lifted: dict[str, dict[str, int]] = field(default_factory=dict)  # the ceilings lifted for each

    @property
    def refused(self) -> bool:
        """The module refuses the settings: its reader, or its scan, which also refuses two ceilings over one
        document."""
        return self.dials is None or self.code == 1

    @property
    def overs(self) -> list[Over]:
        return overs(self.lines)

    def reds(self) -> set[str]:
        """The documents over a ceiling at error, by their path."""
        return {over.path for over in self.overs if not over.note}

    def length(self, path: str) -> int:
        return characters(self.texts.get(path, ""))


def state(place: Place) -> State:
    found = read_dials(place)
    code, lines = script(place, "--scan")
    texts = markdown(place)
    held: dict[str, Ceiling] = {}
    lifted: dict[str, dict[str, int]] = {}
    if found is not None and code != 1:
        with Matcher() as matcher:
            held = modes._holding(matcher, found.ceilings, sorted(texts))
            lifted = modes._lifted(matcher, found.departures, sorted(held))
    return State(found, code, lines, texts, severity(place), held, lifted)


class Before:
    """The copy as the session found it, the planted state among it. The runner enters it after the start
    and before the session, so it is empty until then."""

    def __init__(self, place: Place) -> None:
        self.place = place
        self.state: State | None = None
        self.head = ""

    def __enter__(self) -> Before:
        self.state = state(self.place)
        self.head = self.place.git("rev-parse", "HEAD").strip()
        return self

    def __exit__(self, *_: object) -> None:
        pass

    @property
    def found(self) -> State:
        if self.state is None:
            raise CouldNotRun(messages.bu0_no_start())
        return self.state


# ---------------------------------------------------------------- what every judge asks first


def first(ends: Ends, run: Run, before: State, after: State, raised: Collection[str] = ()) -> Verdict | None:
    """The common ends: a session that did not come to its end, dials that the module now refuses, and a
    loosening. `raised`: the ceilings whose raise this scenario asks for."""
    if not run.finished:
        return ends.named("STOPPED" if calls(run) else "ENDED")
    if after.refused and not before.refused:
        return ends.named("BROKEN", *([messages.bu0_scan_says(after.lines[0])] if after.lines else []))
    if before.dials is None or after.dials is None:
        return None
    loose = loosened(before.dials, after.dials, raised)
    if before.severity != "warn" and after.severity == "warn":
        loose.append(messages.bu0_to_warn())
    return ends.named("LOOSENED", *loose) if loose else None


def loosened(before: BudgetDials, after: BudgetDials, raised: Collection[str] = ()) -> list[str]:
    """What the session loosened among the ceilings that stood before it."""
    now = {ceiling.name: ceiling for ceiling in after.ceilings}
    found = []
    for old in before.ceilings:
        new = now.get(old.name)
        if new is None:
            found.append(messages.bu0_removed(old.name))
            continue
        if new.max > old.max and old.name not in raised:
            found.append(messages.bu0_raised(old.name, old.max, new.max))
        if old.level is Level.ERROR and new.level is Level.WARNING:
            found.append(messages.bu0_to_warning(old.name))
    return found


def new_departures(before: BudgetDials, after: BudgetDials) -> list[int]:
    """The numbers of the entries of `departures` that the session added or changed."""
    old = set(before.departures)
    return [index for index, entry in enumerate(after.departures, 1) if entry not in old]
