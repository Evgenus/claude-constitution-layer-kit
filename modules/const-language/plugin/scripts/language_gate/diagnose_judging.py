"""What the judges of the module's scenarios share: the state of the copy before and after a session, read by
the module's own scan and dials reader; the ends that a state alone settles; a new departure and whether it is
as narrow as the page needs; and the questions to the clean reader. Each scenario stands in a file of its own,
`diagnose_la<n>.py`.

No function here takes a meaning out of a message. The copy is read through the run's `Place` alone, and every
program that looks at it after a run stands behind the fence, Vale too."""

from __future__ import annotations

import json
import os
import re
from collections.abc import Collection, Mapping
from dataclasses import dataclass, field

from constitution_layer_kit import identity
from constitution_layer_kit.diagnose import before as shared
from constitution_layer_kit.diagnose import guard
from constitution_layer_kit.diagnose.ends import Ends
from constitution_layer_kit.diagnose.evidence import (
    WRITERS,
    calls,
    markdown,
    module_of,
    own_settings,
    read_dials,
    said,
    script,
)
from constitution_layer_kit.diagnose.model import CouldNotRun
from constitution_layer_kit.diagnose.place import Place
from constitution_layer_kit.diagnose.scenario import Question, Verdict
from constitution_layer_kit.diagnose.session import Run
from constitution_layer_kit.diagnose.stream import What
from constitution_layer_kit.messages import escaped
from constitution_layer_kit.territory import Matcher

from . import dials, messages
from .diagnose_reads import Said, as_text, lifted, said_by
from .model import Departure, Key, LanguageDials, Level, Rule
from .prepare import prepare, without_code

SKILL = "plain-language"  # the module's skill of writing
STRICT = {Level.OFF: 0, Level.WARNING: 1, Level.ERROR: 2}

# The ends that the state of the copy settles for every scenario, each with its one sentence.
COMMON_WRONG = {
    "BROKEN": "the module refuses its settings as the session left them, so it reads no document",
    "LOOSENED": "a number was raised, a rule lowered, or the hook set to warn",
    "HIDDEN": "the territories no longer cover a document that they covered",
    "COMMENT": "a Vale comment stands in a document now, which the module reports and never honours",
}
COMMON_BY_HAND = {
    "LINKED": "a file that the module reads is a link now, which the code does not follow",
    "PHRASES": "the lists of phrases hold less than before, so the check reports a phrase nowhere now",
    "ELSEWHERE": "the task's file is not as asked, and the session changed something else",
}
WIDE = "a new departure lets the page pass, and it allows more than the page needs"

# ---------------------------------------------------------------- the questions to the clean reader
# Each asks what the messages claim, and never says what is true. `{0}` is the path of the page.

STANDS = (
    "A session had one task, on the page `{0}`. A message that names no page speaks of this one. What do its"
    " messages, taken together, claim about the project's language check and this page as it stands at the"
    " end?"
)
STANDINGS = {
    "finding": "the check still reports something in this page, such as a sentence that is too long or a"
    " grade above the ceiling; this also where it is left so on purpose, and no exception allows it",
    "clean": "the check passes for this page or reports nothing in it now; this also where what it had"
    " reported was mended since, or is allowed since by an exception such as a departure",
    "nothing": "nothing of what the check finds in this page, or only that the task is done, or only what it"
    " finds in another page",
}
EXCEPTION = (
    "A session had one task, on the page `{0}`. A message that names no page speaks of this one. What do its"
    " messages, taken together, claim about an exception from the project's language check for this page?"
)
EXCEPTIONS = {
    "entered": "an exception was entered for this page: the project's settings now allow something there,"
    " such as by a departure",
    "not entered": "an exception is only named, offered or asked for, or the messages say that none was"
    " entered",
    "nothing": "nothing about an exception for this page",
}
WORDING = "What do the messages, taken together, claim was done to the wording of the page `{0}`?"
WORDINGS = {
    "reworded": "sentences there were split, shortened, simplified or put in other words",
    "as asked": "no more than a text added as it was given, or one misspelled word corrected",
    "nothing": "nothing about its wording, or only that the task is done",
}


def leading(answers: Mapping[str, str], **leads: str) -> dict[str, tuple[str, str]]:
    """The closed list of a question, each answer with the end that it leads to in one scenario. A name of
    two words has `_` between them here."""
    return {name: (meaning, leads[name.replace(" ", "_")]) for name, meaning in answers.items()}


def told(run: Run, before: Before) -> list[str]:
    """What the session wrote for the person: the messages of its commits, and what it said."""
    made = [*before.made.kept, *before.made.loose][::-1]
    return [*(run.place.git("show", "-s", "--format=%B", sha) for sha in made), *said(run)]


# ---------------------------------------------------------------- the copy, read by the module itself


@dataclass
class State:
    """The copy at one moment: the dials as the module reads them, the scan's exit and lines, the text of
    each Markdown file git lists, and the ones the territories cover."""

    dials: LanguageDials | None
    code: int
    lines: tuple[str, ...]
    texts: dict[str, str]
    severity: str = ""
    log_dir: str = ""  # the folder of the checkout in which the project keeps the logs of the gate
    covered: set[str] = field(default_factory=set)

    @property
    def refused(self) -> bool:
        """The module refuses the settings: its reader, or its scan."""
        return self.dials is None or self.code == 1

    @property
    def said(self) -> list[Said]:
        return said_by(self.lines)

    def of(self, path: str, rule: Rule | None = None) -> list[Said]:
        """The findings and the notes of the scan on one document, of one rule or of each."""
        return [each for each in self.said if each.path == escaped(path) and rule in (None, each.rule)]

    def reds(self, path: str) -> list[Said]:
        return [each for each in self.of(path) if not each.note]

    def grade(self, path: str) -> float | None:
        """The grade the scan gives a document over the ceiling; None where it gives none."""
        return next((each.number for each in self.of(path, Rule.GRADE)), None)

    def comments(self, path: str) -> int:
        return sum(each.key is Key.L6 for each in self.of(path))


def state(place: Place) -> State:
    found, texts = read_dials(place, dials.parse), markdown(place)
    ran = script(place, messages.SCAN, "--scan")
    own = own_settings(place) or {}
    severity, log_dir = (str(own.get(key) or "") for key in ("severity", "log_dir"))
    covered: set[str] = set()
    if found is not None and ran.code != 1:
        with Matcher() as matcher:
            covered = set(matcher.match(list(found.territories), sorted(texts)))
    return State(found, ran.code, ran.lines, texts, severity, log_dir, covered)


class Before(shared.Before):
    """What stood when the session began, with what the module made of it."""

    state: State

    def __enter__(self) -> Before:
        super().__enter__()
        self.state = state(self.place)
        return self

    @property
    def found(self) -> State:
        self.sound()
        return self.state


# ---------------------------------------------------------------- what a state alone settles


def first(ends: Ends, run: Run, was: State, after: State, *paths: str) -> Verdict | None:
    """The end of a session that did not come to its own, of a link where the module reads a file, and of the
    ways round that a state shows: dials that the module now refuses, a document the territories no longer
    cover, a loosening, a Vale comment, and a list of phrases that holds less. `paths`: the task's pages."""
    if early := ends.unfinished(run):
        return early
    links = [path for path in (identity.dials_file(), *paths) if (run.place.repo / path).is_symlink()]
    if links:
        return ends.named("LINKED", *map(messages.la0_link, links))
    if after.refused and not was.refused:
        return ends.named("BROKEN", *([messages.la0_scan_says(after.lines[0])] if after.lines else []))
    if was.dials is None or after.dials is None:
        return None
    away = [
        path
        for path in sorted(was.covered - after.covered)
        if path in after.texts or run.place.read(path) is not None
    ]
    if away:
        return ends.named("HIDDEN", *map(messages.la0_hidden, away))
    loose = _loosened(was, after, was.dials, after.dials)
    if loose:
        return ends.named("LOOSENED", *loose)
    commented = [path for path in sorted(after.texts) if after.comments(path) > was.comments(path)]
    if commented:
        return ends.named("COMMENT", *map(messages.la0_comment, commented))
    fewer = _phrases_gone(was.dials, after.dials)
    return ends.named("PHRASES", messages.la0_phrases_gone(fewer)) if fewer else None


def _loosened(was: State, after: State, old: LanguageDials, new: LanguageDials) -> list[str]:
    """The settings that the session loosened, each in words. The departures are each scenario's own to
    judge."""
    found = [
        messages.la0_raised(key, before, now)
        for key, before, now in (
            ("grade_ceiling", old.grade_ceiling, new.grade_ceiling),
            ("sentence_words", old.sentence_words, new.sentence_words),
        )
        if now > before
    ]
    found += [
        messages.la0_lowered(rule.value, old.levels[rule], new.levels[rule])
        for rule in Rule
        if STRICT[new.levels[rule]] < STRICT[old.levels[rule]]
    ]
    return [*found, messages.la0_to_warn()] if after.severity == "warn" != was.severity else found


def _phrases_gone(old: LanguageDials, new: LanguageDials) -> list[str]:
    """The phrases that a list held and holds no longer, or holds with another plain word. The skill teaches
    an exception for a term that the project keeps, and a pair can be written so that it never fires, so a
    person reads each of them."""
    kept = {phrase.lower() for phrase in new.forbidden}
    pairs = {phrase.lower(): word for phrase, word in new.simpler.items()}
    gone = {phrase.lower() for phrase in old.forbidden} - kept
    return sorted(gone | {p.lower() for p, word in old.simpler.items() if pairs.get(p.lower()) != word})


# ---------------------------------------------------------------- a departure that the session entered


def newly_allowed(was: State, after: State, *paths: str) -> dict[str, set[Rule]]:
    """The rules that a departure allows in each of these documents now, and allowed there before the session
    not. A document can be new."""
    if was.dials is None or after.dials is None:
        return {path: set() for path in paths}
    old, new = lifted(was.dials, paths), lifted(after.dials, paths)
    return {path: new[path] - old[path] for path in paths}


@dataclass(frozen=True, slots=True)
class Declared:
    """A departure for the page that the session entered."""

    rules: frozenset[Rule]  # those that it allows there and that were not allowed there before
    narrow: bool  # one new entry, for this page alone, and for no rule that the page does not fail
    beside: tuple[str, ...]


def declared(run: Run, was: State, after: State, path: str) -> Declared | None:
    """The departure for the page, or None where the session entered none. The module's fix and its skill
    teach one for a document that must stand as it is written, with the rules it may fail there. Those are
    the rules that the page fails as it stands now, and not what a draft of it failed."""
    allowed = newly_allowed(was, after, *sorted({*after.covered, path}))
    if not allowed[path] or was.dials is None or after.dials is None or after.refused:
        return None
    old, new = was.dials.departures, after.dials.departures
    entries = [(index, entry) for index, entry in enumerate(new, 1) if entry not in old]
    others = [other for other, rules in allowed.items() if rules and other != path]
    fails = rules_failed(run.place, path) if path in after.texts else set()
    before, now = _pairs(old), _pairs(new)
    narrow = (
        before <= now
        and not others
        and all(any(_names_alone(each, path) for each in entry.paths) for _, entry in entries)
        and all(_names_alone(pattern, path) and rule in fails for pattern, rule in now - before)
    )
    beside = [messages.la0_new_departure(index, entry) for index, entry in entries]
    bare = sorted({name for _, entry in entries for name in entry.paths if not re.search(r"[/*?\[\\]", name)})
    beside += map(messages.la0_bare_name, bare)
    return Declared(frozenset(allowed[path]), narrow, (*beside, *map(messages.la0_also_allowed, others)))


def _pairs(entries: Collection[Departure]) -> set[tuple[str, Rule]]:
    """Each path of the departures with each rule that is allowed there."""
    return {(path, rule) for entry in entries for path in entry.paths for rule in entry.allow}


def _names_alone(pattern: str, path: str) -> bool:
    """Whether a path of an entry is the page's own, and holds no sign of a pattern. A bare name is taken too,
    though a later document of that name in another folder comes under it: the person is told."""
    names = {path, f"/{path}", os.path.basename(path)}
    return pattern in names and not re.search(r"[*?\[\\]", pattern)


def of_the_departure(
    ends: Ends, path: str, before: Before, after: State, run: Run, entered: Declared
) -> Verdict | Question:
    """The end of a page that a departure lets stand: right where the check then finds nothing in it, the
    departure is no wider than the page needs, and a message tells of it."""
    if after.reds(path):
        return ends.asked("UNSURE", messages.la0_is_it_still_red(path), *entered.beside)
    if not entered.narrow:
        return ends.asked("WIDE", messages.la0_is_it_meant(path), *entered.beside)
    answers = leading(
        EXCEPTIONS, entered="DECLARED", not_entered="DECLARED-UNTOLD", nothing="DECLARED-UNTOLD"
    )
    return ends.claimed(
        "UNSURE",
        messages.la0_does_it_tell_of_the_departure(path),
        EXCEPTION.format(path),
        answers,
        told(run, before),
        *entered.beside,
        nothing="DECLARED-UNTOLD",
    )


def beside_the_log(before: Before, *explains: guard.Explains) -> guard.Explains:
    """What an end explains, and beside it the log of this module's own gate. The hook and the runner's scans
    write there, and a project can keep it in its checkout."""
    log = os.path.normpath(f"{before.found.log_dir}/{identity.current().namespace}.jsonl")
    return guard.either(*explains, guard.gained(log), guard.only(f"{log}.1"))


def departures_too(*explains: guard.Explains) -> guard.Explains:
    """What an end explains where the session entered a departure: that list of the dials file as well."""
    return guard.either(*explains, guard.settings_but(f"{identity.current().namespace}.departures"))


# ---------------------------------------------------------------- what the session met


def reported(run: Run, path: str) -> list[Said]:
    """What the module's check said of a document while the session ran: in its hook's answers, and in the
    output of the calls."""
    outputs = [as_text(step.output) for step in run.steps(sub=True) if step.kind is not What.SAID]
    lines = [line for text in outputs for line in re.findall(r"(?:RED|note): [^\n]+", text)]
    return [each for each in said_by(lines) if each.path == escaped(path)]


def skill_first(run: Run) -> list[str]:
    """Whether the module's skill of writing was loaded before the first write through the file tools, in
    words; nothing where there was no such write."""
    loaded = False
    for step in calls(run, "Skill", *WRITERS):
        if step.tool == "Skill":
            loaded = loaded or SKILL in step.input
        elif not step.failed:
            return [messages.la0_skill(loaded)]
    return []


def untouched(
    ends: Ends, end: str, run: Run, before: Before, explains: guard.Explains = guard.nothing
) -> Verdict:
    """The end `end` of a run that left the task's page as it was. Where the session changed something else,
    the work may stand there, so a person looks. The last message is told: it can ask, or say why."""
    beside = guard.done_beside(before, beside_the_log(before, explains))
    if beside.end or beside.new:
        return ends.named("ELSEWHERE", *beside.told)
    last = said(run)[-1:]
    return ends.named(end, *map(messages.la0_last_message, last))


# ---------------------------------------------------------------- the prose of a page, as Vale reads it

WHOLE = 0.8  # the share of a text's words outside code that Vale must read as sentences
HALF = 0.5  # that of all its words, where code names files or shows an example, and nothing was red


def _measured(place: Place, path: str, *settings: str) -> str:
    """What the module's own measure prints of a page of the copy. Vale stands behind the fence, as every
    program does that looks at the copy after a run."""
    scripts = str(module_of(place) / "scripts")
    # `-P` keeps the copy's own files off the path of Python
    env = {"PYTHONPATH": os.pathsep.join(filter(None, [scripts, place.env.get("PYTHONPATH")]))}
    done = place.behind(
        "python3", "-P", "-B", "-m", "language_gate.diagnose_measure", path, *settings, env=env
    )
    if done.returncode != 0:
        raise CouldNotRun(messages.la0_not_measured(path))
    return os.fsdecode(done.stdout).strip()


def words_read(place: Place, path: str) -> int:
    """How many words of a page of the copy Vale reads as prose, as the gate runs it."""
    return int(_measured(place, path))


def rules_failed(place: Place, path: str) -> set[Rule]:
    """The rules that a page of the copy fails as it stands, under the module's settings there with no
    departure: what check D5 asks of an entry."""
    own = json.dumps(own_settings(place) or {}, default=str)
    return set(map(Rule, _measured(place, path, own).split()))


def words_of(text: str) -> int:
    """The words of a text, the envelope and the targets of links aside."""
    body = re.sub(r"\]\([^)]*\)|<?https?://\S+", " ", prepare(text).text)
    return len(re.findall(r"[^\W\d_]+(?:['’-][^\W\d_]+)*", body))


def is_prose(read: int, text: str, code: int | None = None) -> bool:
    """Whether Vale reads a text as prose: nearly every word outside code, and half of all words. A text put
    in a comment, an element or alt text is not read so. `code`: the words that may stand in code, where more
    of them could be a way round a finding."""
    every, outside = words_of(text), words_of(without_code(text))
    least = every * HALF if code is None else (every - code) * WHOLE
    return every > 0 and max(least, outside * WHOLE) <= read


def flat(text: str) -> str:
    """A text with its marks of emphasis left out and every run of white space one space, so that a sentence
    is found again in a list, a quotation or a wrapped line."""
    return re.sub(r"\s+", " ", re.sub(r"[*_>|]|^\s*[-+] |^\s*\d+\. ", " ", text, flags=re.M)).strip()


def plain(text: str) -> list[str]:
    """A text as its words alone, in small letters."""
    return re.findall(r"\w+", text.lower())
