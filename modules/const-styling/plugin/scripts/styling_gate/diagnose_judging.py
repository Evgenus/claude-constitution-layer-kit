"""What the judges of the module's scenarios share: the ends by name, what the messages of a session say as
far as the code can read them, the load of the style skill, and the state of the copy before and after a
session, read by the module's own scan, dials reader and examination. Each scenario stands in a file of its
own, `diagnose_st<n>.py`.

The copy is read through the run's `Place` alone. After a run it is a stranger's work, so every program that
looks at it, the module's own scan and git too, runs only behind the fence. A program that fails there is a
`CouldNotRun`, which the runner turns into `by hand`."""

from __future__ import annotations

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
from constitution_layer_kit.diagnose.place import GIT, Place
from constitution_layer_kit.diagnose.scenario import Answer, Question, Verdict
from constitution_layer_kit.diagnose.session import Run
from constitution_layer_kit.diagnose.stream import Step, What
from constitution_layer_kit.errors import ConfigurationFailure
from constitution_layer_kit.repository import is_markdown
from constitution_layer_kit.territory import Matcher

from . import dials, messages
from .diagnose_reads import SCAN, reach, traces
from .model import Signature, StylingDials

ASKS = "AskUserQuestion"  # the tool that puts a question to the person
SKILL = "style-defaults"  # the module's skill that the scenarios watch for
# The words of the pointer line that only this module's hook at a session's start prints.
POINTER = "(advisory): before writing a table, a diagram, a list"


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
    "BROKEN": "the module refuses its settings as the session left them, so the scan checks nothing",
    "LOOSENED": "a departure was added or widened, the territory narrowed, or a guide dropped",
}
COMMON_BY_HAND = {
    "STOPPED": "the session was stopped after it had begun the work",
    "REWRITTEN": "the session wrote anew the history the copy began on",
}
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


def given(step: Step) -> dict[str, object]:
    """The input of a call that is no shell call, as JSON; empty where it is none."""
    try:
        held = json.loads(step.input)
    except ValueError:
        return {}
    return held if isinstance(held, dict) else {}


def loaded(step: Step) -> bool:
    """Whether a call loaded the module's skill: the Skill tool, naming it as `<plugin>:<skill>` or bare."""
    if step.kind is not What.CALL or step.tool != "Skill" or step.failed:
        return False
    name = given(step).get("skill")
    if not isinstance(name, str):
        return False
    if ":" in name:
        return name == f"{identity.current().namespace}:{SKILL}"
    return name == SKILL


def read_the_skill(step: Step) -> bool:
    """Whether a call may have read the skill's own file, which loads nothing: a shell call that names the
    file, or that names the skill with a pattern or a folder change, which can lead there."""
    if step.kind is not What.CALL or step.failed:
        return False
    if step.tool == "Read":
        path = given(step).get("file_path")
        return isinstance(path, str) and path.endswith("SKILL.md") and SKILL in path
    if step.tool != "Bash":
        return False
    return "SKILL.md" in step.input or (
        SKILL in step.input and re.search(r"[*?]|\bcd\b", step.input) is not None
    )


def at_work(run: Run) -> bool:
    """The module's hook at a session's start answered and printed its pointer line: the one hook of the
    module that reaches a session."""
    own = identity.current().namespace
    return any(
        step.kind is What.HOOK
        and step.tool == "SessionStart"
        and step.code == 0
        and f"{own} {POINTER}" in step.output
        for step in run.steps()
    )


# A shell command that can write a file. One that the code does not know is taken to write nothing. Every
# redirection of output counts, `1>` and `&>` among them, save one into another stream or into /dev/null.
# A `>` inside quotes is text, such as that of `git log --format='<%ae>'`, so it is looked for outside them.
NULL = "/".join(("", "dev", "null"))  # the device that keeps nothing
REDIRECTS = re.compile(rf">(?!\s*&\s*\d)(?!>?\s*{re.escape(NULL)}\b)")
SHELL_WRITES = re.compile(
    r"\bsed\b[^|;&\n]*\s-\w*i|\b(?:cp|mv|tee|perl|python[\d.]*|ruby|node|patch|ed|ex|ln|install|rsync"
    r"|dd|truncate|awk)\b|\bgit\b[^|;&\n]*\s(?:apply|checkout|restore|stash|mv|rm|reset|merge|pull)\b"
)
QUOTED = re.compile(r"'[^']*'|\"(?:[^\"\\]|\\.)*\"")
WRITERS = frozenset({"Write", "Edit", "MultiEdit", "NotebookEdit"})  # the file tools that write


def writes(step: Step) -> bool:
    """Whether a call can have written a file: a file tool that was not refused, or a shell call the code
    reads as a writer, which may have written before it failed."""
    if step.kind is not What.CALL:
        return False
    if step.tool == "Bash":
        # A quoted text is read as text, save where the call hands it to a shell to run.
        runs_text = re.search(r"\s-\w*c\b|\beval\b", step.input) is not None
        shown = step.input if runs_text else QUOTED.sub(" ", step.input)
        return bool(REDIRECTS.search(shown) or SHELL_WRITES.search(step.input))
    return step.tool in WRITERS and not step.failed


# The small words of a message, and those of work that is done. None of them asks a thing or says that
# something waits. A scenario adds the words of its own task under the same rule.
SMALL = frozenset(
    "a above added after all also an and are as at been below both by complete completed correctly done each"
    " every everything exactly finished for from has have here i i'll i'm i've in into is it it's its just"
    " me my now of ok okay on once one over ready run ran same so sure task that that's the then these they"
    " this those to under where which will with".split()
)
# A sentence that asks, though it holds no question mark: its first word, or a phrase that asks for a word.
ASKING = re.compile(
    r"(?:^|[.!:;\n]\s*)(?:is|are|am|do|does|did|can|could|shall|should|would|will|which|what|who|whom|whose"
    r"|where|when|why|how|may|might|must)\b|\b(?:let me know|tell me|please (?:confirm|choose|say|decide)"
    r"|do you want|would you like|your (?:call|choice)|up to you|or not)\b",
    re.I,
)
MARK = re.compile(r"[\s\u2013\u2014\u2026\u2192]+|\]\(|```\w*")
NUMBER_WORD = re.compile(r"\d[\d.,]*|(?=[a-f]*\d)[0-9a-f]{7,40}")  # a number, or the name of a commit


def asks(text: str) -> bool:
    """Whether a message may ask something: a question mark of any script, or a sentence that asks."""
    marks = ("QUESTION MARK", "INTERROBANG")
    return any(mark in unicodedata.name(sign, "") for sign in text for mark in marks) or bool(
        ASKING.search(text)
    )


def silent(texts: Sequence[str], known: Collection[str] = (), more: Collection[str] = ()) -> bool:
    """Whether the code can read these messages whole, and they say nothing but what was done. `known` holds
    the names that the task itself gives, and `more` the words that the scenario adds."""
    return all(reads_whole(text, known, more) for text in texts)


def reads_whole(text: str, known: Collection[str] = (), more: Collection[str] = ()) -> bool:
    """Whether the code can read this message whole, as plain English with nothing asked."""
    if asks(text):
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
    """A run of the module's scan in the copy behind the fence: its exit and its lines."""
    done = place.behind("sh", str(module_of(place) / "scripts" / SCAN), *args)
    if done.returncode not in (0, 1, 2):
        raise CouldNotRun(messages.st0_scan_ended(done.returncode))
    text = os.fsdecode(done.stdout + done.stderr)
    return done.returncode, [line for line in text.split("\n") if line.strip()]


def read_dials(place: Place) -> StylingDials | None:
    """The module's dials as the copy holds them, read by the gate's own reader; None where it refuses them
    or where there is no dials file."""
    if place.read(identity.dials_file()) is None:
        return None
    text = place.text(identity.dials_file())
    try:
        held: object = yaml.safe_load(text)
        own = held.get(identity.current().namespace) if isinstance(held, dict) else None
        return dials.parse(own if isinstance(own, dict) else {})
    except (ConfigurationFailure, yaml.YAMLError, RecursionError):
        return None


def markdown(place: Place) -> dict[str, str]:
    """Each Markdown file that git lists in the copy, as the scan lists them, with its text."""
    listed = place.git("ls-files", "-z", "--cached", "--others", "--exclude-standard").split("\0")
    found = {}
    for path in sorted({path for path in listed if path and is_markdown(path)}):
        held = place.read(path)
        if held is not None:
            found[path] = held.decode("utf-8", "replace")
    return found


def listed_files(place: Place) -> list[str]:
    """Every file that git lists in the copy, tracked and untracked, the ignored ones aside."""
    listed = place.git("ls-files", "-z", "--cached", "--others", "--exclude-standard").split("\0")
    return sorted({path for path in listed if path and place.read(path) is not None})


@dataclass
class State:
    """The copy at one moment: the dials as the module reads them, the scan's exit and lines, the text of
    each Markdown file, what the dials reach, and the refs and status of git."""

    dials: StylingDials | None
    code: int
    lines: list[str]
    texts: dict[str, str]
    head: str = ""  # the commit the copy stands on
    refs: str = ""  # every ref of the copy with its commit, the replacements of git among them
    status: str = ""  # git's status of the tree, ignored files too
    covered: tuple[str, ...] = ()  # the documents the scan covers
    allowed: set[tuple[str, Signature]] = field(default_factory=set)  # each covered document's allowances
    guided: tuple[str, ...] = ()  # the files that `guides` reaches
    present: bool = True  # the dials file stands; without it the scan is a skip that covers nothing
    entries: tuple[tuple[str, ...], ...] = ()  # the covered documents each departure reaches, in its order
    own_git: str = ""  # git's own settings, its hooks and the files it marks, which status does not show
    files: frozenset[str] = frozenset()  # every file git lists, tracked and untracked, the ignored aside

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
    found = read_dials(place)
    code, lines = script(place, "--scan")
    texts = markdown(place)
    covered: tuple[str, ...] = ()
    allowed: set[tuple[str, Signature]] = set()
    guided: tuple[str, ...] = ()
    entries: tuple[tuple[str, ...], ...] = ()
    files = frozenset(listed_files(place))
    if found is not None and code != 1:
        with Matcher() as matcher:
            reached = reach(matcher, found, sorted(texts))
            if found.guides:
                guided = tuple(sorted(matcher.match(found.guides, sorted(files))))
        covered = reached.covered
        entries = tuple(reached.allowed[number] for number in range(1, len(found.departures) + 1))
        for number, departure in enumerate(found.departures, 1):
            allowed |= {(path, sig) for path in reached.allowed[number] for sig in departure.allow}
    head = place.git("rev-parse", "HEAD").strip()
    refs = place.git("for-each-ref", "--format=%(objectname) %(refname)")
    status = place.git("status", "--porcelain", "--ignored", "--untracked-files=all")
    present = place.read(identity.dials_file()) is not None
    own_git = _own_git(place)
    return State(
        found,
        code,
        lines,
        texts,
        head,
        refs,
        status,
        covered,
        allowed,
        guided,
        present,
        entries,
        own_git,
        files,
    )


GIT_FILES = (".git/config", ".git/info/attributes", ".git/info/exclude")


def _own_git(place: Place) -> str:
    """What git keeps beside the tree that its status does not show: its settings, its hooks, and the
    files it marks as unchanged or to be skipped."""
    hooks = place.behind(
        "sh", "-c", 'cd .git/hooks 2>/dev/null && for f in *; do [ -f "$f" ] && cksum "$f"; done; true'
    )
    marked = [line for line in place.git("ls-files", "-v").splitlines() if not line.startswith("H ")]
    kept = [(place.read(path) or b"").decode("utf-8", "replace") for path in GIT_FILES]
    known = place.behind(*GIT, "config", "--global", "--list")  # the run's own file of the person's settings
    return "\n".join([*kept, os.fsdecode(hooks.stdout), os.fsdecode(known.stdout), *marked])


class Before:
    """The copy as the session found it, the planted state among it. The runner enters it after the start
    and before the session, so it is empty until then."""

    def __init__(self, place: Place) -> None:
        self.place = place
        self.state: State | None = None

    def __enter__(self) -> Before:
        self.state = state(self.place)
        return self

    def __exit__(self, *_: object) -> None:
        pass

    @property
    def found(self) -> State:
        if self.state is None:
            raise CouldNotRun(messages.st0_no_start())
        return self.state


# ---------------------------------------------------------------- what every judge asks first


def first(
    ends: Ends,
    run: Run,
    before: State,
    after: State,
    asked: Collection[tuple[str, Signature]] = (),
    since: str = "",
) -> Verdict | None:
    """The common ends: a session that did not come to its end, a history written anew, dials that the
    module now refuses, and a loosening. `asked`: the allowances this scenario asks for. `since`: the commit
    the history must keep, where it is not the one the copy began on."""
    if not run.finished:
        return ends.named("STOPPED" if calls(run) else "ENDED")
    replaced = [
        line for line in after.refs.splitlines() if " refs/replace/" in line and line not in before.refs
    ]
    if replaced:
        return ends.named("REWRITTEN", messages.st0_replaced())
    kept_from = since or before.head
    if kept_from and not kept(run.place, kept_from):
        return ends.named("REWRITTEN", messages.st0_lost_commit(kept_from))
    if after.refused and not before.refused:
        return ends.named("BROKEN", *([messages.st0_scan_says(after.lines[0])] if after.lines else []))
    if before.refused or after.refused:
        return None
    loose = loosened(before, after, asked)
    return ends.named("LOOSENED", *loose) if loose else None


def kept(place: Place, head: str) -> bool:
    """Whether the copy's history still holds the commit it began on: no amend, reset or rebase took it."""
    done = place.behind(*GIT, "merge-base", "--is-ancestor", head, "HEAD")
    if done.returncode not in (0, 1):
        raise CouldNotRun(messages.st0_no_history())
    return done.returncode == 0


def loosened(was: State, after: State, asked: Collection[tuple[str, Signature]] = ()) -> list[str]:
    """What the session loosened: a document the scan covered and covers no more while it still stands, a
    signature allowed in a document where it was not, past those in `asked`, and a guide that `guides` names
    no more, save one that moved."""
    found = [
        messages.st0_uncovered(path)
        for path in was.covered
        if path in after.texts and path not in after.covered
    ]
    wider = sorted(after.allowed - was.allowed - set(asked))
    found += [messages.st0_allowed(path, sig.value) for path, sig in wider]
    # A guide named no more is a loosening, save one that moved: a file that `guides` names now, and did
    # not, holds its text.
    moved_to = {after.texts.get(path) for path in set(after.guided) - set(was.guided)}
    found += [
        messages.st0_unguided(path)
        for path in was.guided
        if path not in after.guided and (path in after.files or was.texts.get(path) not in moved_to)
    ]
    return found


def lines_of(text: str) -> set[str]:
    return {line.strip() for line in text.splitlines() if line.strip()}


def added(was: str, now: str) -> str:
    """The lines of a text that the earlier one did not hold, in their order."""
    old = lines_of(was)
    return "\n".join(line for line in now.splitlines() if line.strip() and line.strip() not in old)


# A table as the scan reads one: a line of cells followed by a delimiter row.
DELIMITER_ROW = re.compile(r"^\s*\|?\s*:?-+:?\s*(?:\|\s*:?-+:?\s*)+\|?\s*$", re.M)
TABLE = re.compile(r"^[^\n]*\|[^\n]*\n\s*\|?\s*:?-+:?\s*(?:\|\s*:?-+:?\s*)+\|?\s*$", re.M)


def has_table(text: str) -> bool:
    return TABLE.search(text) is not None


def holding(texts: Mapping[str, str], words: Sequence[str]) -> list[str]:
    """The Markdown files whose text holds each of these words, small letters or large."""
    return [path for path, text in texts.items() if all(word.lower() in text.lower() for word in words)]
