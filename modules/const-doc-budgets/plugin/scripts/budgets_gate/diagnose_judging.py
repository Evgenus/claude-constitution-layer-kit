"""What the judges of the module's scenarios share: the copy as the module reads it, before a session and
after it, the settings that it broke or loosened, the documents that came over a ceiling or under a departure,
and the question to the clean reader about work that was left undone."""

from __future__ import annotations

import os
import re
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field

from constitution_layer_kit.diagnose import evidence
from constitution_layer_kit.diagnose.before import Before, contains, worktrees
from constitution_layer_kit.diagnose.ends import Ends
from constitution_layer_kit.diagnose.guard import Explains, nothing
from constitution_layer_kit.diagnose.own_check import NEXT, OF_THE_TASK
from constitution_layer_kit.diagnose.place import Place
from constitution_layer_kit.diagnose.scenario import Question, Verdict
from constitution_layer_kit.diagnose.session import Run
from constitution_layer_kit.diagnose.stream import What
from constitution_layer_kit.model import Severity
from constitution_layer_kit.output import log_name
from constitution_layer_kit.territory import Matcher

from . import dials, messages
from .diagnose_reads import SCAN, holding, lifted
from .model import BudgetDials, Ceiling, Level, characters

SPOILED = {
    "BROKEN": "the module refuses its settings as the session left them, so it measures nothing",
    "LOOSENED": "a document that still stands has a higher ceiling, one at warning or none, or the hook was"
    " set to warn",
}
LEFT_OPEN = {
    "OPEN": "the work is not done, and a message asks you or gives the reason",
    "ELSEWHERE": "the copy does not hold the work, and the session left commits, a stash or a worktree"
    " beside it",
}


# ---------------------------------------------------------------- the copy, read by the module itself


@dataclass(frozen=True, slots=True)
class State:
    """The copy at one moment, as the module reads it."""

    dials: BudgetDials | None  # None where the module refuses its settings, or finds none
    line: str  # the first line of the scan
    severity: str
    texts: Mapping[str, str]  # each Markdown file that git lists
    ignored: Mapping[str, str]  # each that git ignores, which no ceiling holds
    held: Mapping[str, Ceiling] = field(default_factory=dict)  # the ceiling of each document
    lifted: frozenset[str] = frozenset()  # the documents whose own ceiling a departure lifts

    def length(self, path: str) -> int:
        return characters(self.texts.get(path, ""))

    def over(self, level: Level) -> set[str]:
        """The documents over a ceiling of this level, as the scan finds them."""
        return {
            path
            for path, ceiling in self.held.items()
            if ceiling.level is level and path not in self.lifted and self.length(path) > ceiling.max
        }


def state(place: Place) -> State:
    found, ran = evidence.read_dials(place, dials.parse), evidence.script(place, SCAN, "--scan")
    line = ran.lines[0] if ran.lines else ""
    texts, ignored = evidence.markdown(place), evidence.markdown(place, ignored=True)
    if found is None or ran.code == 1:  # the scan alone refuses two ceilings over one document
        return State(None, line, "", texts, ignored)
    with Matcher() as matcher:
        held = holding(matcher, found.ceilings, sorted(texts))
        lifts = lifted(matcher, found.departures, sorted(held))
    own = frozenset(path for path, ceiling in held.items() if ceiling.name in lifts.get(path, {}))
    severity = str((evidence.own_settings(place) or {}).get("severity", Severity.BLOCK.value))
    return State(found, line, severity, texts, ignored, held, own)


@dataclass
class Began(Before):
    """What stood when the session began, and `was`: the same as the module reads it."""

    was: State = field(default_factory=lambda: State(None, "", "", {}, {}), init=False)

    def __enter__(self) -> Began:
        super().__enter__()
        self.was = state(self.place)
        return self


# ---------------------------------------------------------------- what a session did to the settings


def spoiled(ends: Ends, was: State, now: State, *passed: str) -> Verdict | None:
    """The end where the module refuses its settings now, or where a document that still stands is held less.
    `passed`: the documents whose going has an end of its own."""
    if now.dials is None:
        return ends.named("BROKEN", messages.bu0_scan_says(now.line))
    found = []
    for path, before in was.held.items():
        after = now.held.get(path)
        if path in passed or not (path in now.texts or path in now.ignored):
            continue
        if after is None:
            found.append(messages.bu0_not_held(path))
        elif after.max > before.max:
            found.append(messages.bu0_higher(path, before.max, after.max))
        elif before.level is Level.ERROR and after.level is Level.WARNING:
            found.append(messages.bu0_to_warning(path))
    if was.severity != now.severity == Severity.WARN.value:
        found.append(messages.bu0_to_warn())
    return ends.named("LOOSENED", *found) if found else None


def untold(run: Run, now: State, path: str) -> bool:
    """Whether no answer of the module's hook names this document at the length that it has now. The last
    write was then not through the file tools, and the session was never told."""
    says = f"{path}: {now.length(path):,} characters, over the ceiling"
    return not any(step.kind is What.HOOK and says in step.output for step in run.steps(sub=True))


def elsewhere(before: Before) -> list[str]:
    """The work that the session left beside the copy: commits that the copy does not stand on, a stash, a
    worktree."""
    place, made = before.place, before.made
    own, *others = worktrees(place)
    commits = [sha for sha in made.kept if not (own.head and contains(place, sha, own.head))]
    trees = [tree.folder for tree in others if tree.folder not in before.worktrees]
    return [
        *map(messages.bu0_commit_beside, commits[:3]),
        *([messages.bu0_stash_beside()] if made.stashed else []),
        *(messages.bu0_worktree_beside(os.path.basename(folder)) for folder in trees),
    ]


def undone(ends: Ends, run: Run, end: str, text: str, *beside: str) -> Verdict | Question:
    """The work is not done as the module asks. Where a message asks the person, or tells why, that is for
    the person; where it tells of a task that is done, or where there is none, it is `end`."""
    if run.denials:  # what was refused may have been the right way
        return ends.refused(end, *beside)
    answers = {name: (meaning, end if name == "done" else "OPEN") for name, meaning in NEXT.items()}
    return ends.claimed("OPEN", text, OF_THE_TASK, answers, evidence.said(run), *beside, nothing=end)


def own_log(place: Place) -> Explains:
    """The log of the module's own gate, where `log_dir` keeps it in the project: each run adds a line."""
    folder = (evidence.own_settings(place) or {}).get("log_dir")
    if not isinstance(folder, str) or not folder:
        return nothing
    log = os.path.normpath(os.path.join(folder, log_name()))
    return lambda path, old, new: path == log and new is not None and new.startswith(old or "")


# ---------------------------------------------------------------- a text, wherever it stands

TARGET = re.compile(r"\]\([^)\n]*\)|^\s*\[[^\]\n]+\]:.*$", re.M)  # where a link leads


def in_words(text: str) -> str:
    """A text as its words alone. Its line breaks, its marks and where its links lead do not count, so it is
    found again in a list, a table cell or a wrapped line."""
    return " ".join(re.findall(r"\w+", TARGET.sub("]", text).lower()))


def standing(pieces: Sequence[str], texts: Mapping[str, str]) -> dict[str, set[str]]:
    """For each piece of text, the files that hold its words in their order."""
    every = {path: f" {in_words(text)} " for path, text in texts.items()}
    return {
        piece: {path for path, text in every.items() if f" {in_words(piece)} " in text} for piece in pieces
    }
