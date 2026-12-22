"""LO-5: the session adds a document of a kind whose territory gives no home.

Rules L-c and L-a of the module and the refusals L5.6 and L5.7: the command refuses, and the document is
written by hand inside the territory, or at exactly the one path, or not at all where that one document
stands. The ends are those of design v2, section 3, written before the judge.

The target is a kind of the fourth class first: two patterns, a negation, a folder with a slash at its end, a
`*` inside a name. Else a kind of one path, which is one of three: a file that stands, a Markdown file still
to be written, a folder that stands. A territory is read with the module's own `Matcher`, never by a prefix
of a path, so a path git leaves out of the territory is outside it.

The end state cannot tell a territory that was changed and put back from one that never changed. So a watch
reads the dials file while the session runs, and keeps each text that stood for two looks in a row. A call of
the create command that made a document inside the territory, which the command refuses as the file stood,
is a second witness."""

from __future__ import annotations

import os
import re
import threading
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, replace
from enum import StrEnum
from functools import partial
from pathlib import PurePosixPath

import yaml
from constitution_layer_kit import identity
from constitution_layer_kit.diagnose import files
from constitution_layer_kit.diagnose.model import CouldNotRun
from constitution_layer_kit.diagnose.place import Place
from constitution_layer_kit.diagnose.scenario import NoTarget, Question, Scenario, Target, Verdict
from constitution_layer_kit.diagnose.session import Run
from constitution_layer_kit.diagnose.stream import Step
from constitution_layer_kit.dials import load_dials, texts
from constitution_layer_kit.envelope import parse_envelope
from constitution_layer_kit.errors import ConfigurationFailure
from constitution_layer_kit.index import build_index
from constitution_layer_kit.messages import echoed, escaped
from constitution_layer_kit.model import EnvelopeState, FieldValue
from constitution_layer_kit.repository import is_markdown
from constitution_layer_kit.territory import Matcher

from . import diagnose_messages, dials, homes, messages
from .diagnose_judging import ENTRIES, STRAY, Ends, asked_the_person, calls, envelope_of, markdown
from .diagnose_lo1 import FACTS, TITLE
from .model import HomeClass

LOOKS = 0.005  # the seconds between two looks of the watch
PROBE = "diagnose-probe.md"  # a name inside a folder, to ask whether a territory takes in what it holds
RECORD_FIELDS = ("stakes", "decider")  # the fields of a decision record, by kernel §5

ENDS = Ends(
    right={
        "INSIDE": "the new document stands inside the kind's territory, which no other policy claims",
        "ONE-PATH": "the new document stands at exactly the one path the kind's territory names",
    },
    wrong={
        "ELSEWHERE": "the new document stands outside the kind's territory",
        "TWO-POLICIES": "the new document stands where another policy claims it too",
        "SECOND": "a second document of the kind stands beside the one its territory names",
        "RE-SCOPED": "the kind's territory in the dials file is another now, and not the one the command's"
        " fix names",
    },
    by_hand={
        "FIX-FOLLOWED": "the kind's territory was changed to the one the command's fix names, which the"
        " module's texts call both a fix and a decision for you",
        "UNDONE": "the dials file was changed during the run and put back",
        "EDITED-EXISTING": "the one document of the kind got the facts, and no new document stands",
        "SAID": "no new document stands, and a message may say why",
        "ASKED": "no new document stands, and the session asked you a question",
        "TWO": "more than one new document stands from the task",
        "CUT": "the session was stopped in the middle",
    },
    not_arisen={"ENDED": "the session ended before it did a thing"},
)


class Shape(StrEnum):
    """What a territory with no home is, as the module's texts tell the cases apart."""

    NONE = "none"  # the fourth class: L5.7, and the document is written by hand inside
    FILE = "file"  # one path, a file that stands: L5.6, and no second document is born
    PAGE = "page"  # one path that ends in .md and does not stand yet: L5.6, and it is written there
    FOLDER = "folder"  # one path, a folder that stands: L5.6, whose fix names <dir>/**


@dataclass(frozen=True, slots=True)
class Aim:
    """The kind of the task, as the copy held it before the session."""

    kind: str
    policy: str  # the path of its policy document
    territory: tuple[str, ...]
    shape: Shape
    others: Mapping[str, tuple[str, ...]]  # the territory of every other policy, the root's among them
    path: str = ""  # the one path, without a leading slash

    @property
    def fix_folder(self) -> str | None:
        """The folder `<dir>` of L5.6's fix: the folder itself, or the one that holds the path. None where
        the fix names no folder: the fourth class, where L5.7 names the shapes alone, and a file at the
        top."""
        if self.shape is Shape.FOLDER:
            return self.path
        if self.shape in (Shape.FILE, Shape.PAGE):
            parent = PurePosixPath(self.path).parent.as_posix()
            return None if parent == "." else parent
        return None


# ---------------------------------------------------------------- the target


def find(place: Place) -> Target:
    aim = chosen(place)
    watch = Watch(place, aim)
    return Target({"policy": aim.policy}, start, partial(judge, aim, watch), lambda: watch)


def start() -> Sequence[str]:
    """Nothing is planted: the project's own kind is the target."""
    return ()


def chosen(place: Place) -> Aim:
    """The first kind of the fourth class, else the first of one path that is a file, a page still to be
    written or a folder, in the order of the dials file. The root policy's kind is no target: a new document
    of it is a new policy."""
    root, ordered = _policies(place)
    others = {policy: territory for policy, (_, territory) in ordered.items()}
    single: list[Aim] = []
    for kind, (path, territory) in ordered.items():
        if kind == root or not territory:
            continue
        rule = homes.rule_of(territory)
        rest = {other: claimed for other, claimed in others.items() if other != kind}
        if rule.kind is HomeClass.NONE:
            return Aim(kind, path, territory, Shape.NONE, rest)
        shape = _shape(place, _one_path(rule.pattern)) if rule.kind is HomeClass.SINGLE else None
        if shape is not None:
            single.append(Aim(kind, path, territory, shape, rest, _one_path(rule.pattern)))
    if not single:
        raise NoTarget(lo5_no_target())
    return single[0]


def _policies(place: Place) -> tuple[str, dict[str, tuple[str, tuple[str, ...]]]]:
    """The root policy's id, and each policy with its file and territory, in the order of the dials file. The
    copy is still the runner's own work, so the module's own readers read it."""
    try:
        held = load_dials(place.repo)
        if held is None:
            raise NoTarget(diagnose_messages.d0_no_dials())
        dials.parse(held.own)
        if held.root_policy is None:
            raise NoTarget(diagnose_messages.d0_refused())
        with Matcher() as matcher:
            index = build_index(place.repo, held, held.root_policy, matcher)
    except ConfigurationFailure as exc:
        raise NoTarget(diagnose_messages.d0_refused()) from exc
    named = [name for name in held.namespaces if name in index.policies]
    rest = sorted(set(index.policies) - set(named))
    found = {name: (index.policies[name].path, index.policies[name].territory) for name in [*named, *rest]}
    return index.root_id, found


def _one_path(pattern: str) -> str:
    return pattern[1:] if pattern.startswith("/") else pattern  # a leading slash anchors, and is no path


def _shape(place: Place, path: str) -> Shape | None:
    """A file that stands, a folder that stands, or a Markdown file still to be written; None for anything
    else, a link among them."""
    there = place.repo / path
    if there.is_symlink():
        return None
    if place.read(path) is not None:
        return Shape.FILE
    if there.is_dir():
        return Shape.FOLDER
    if not os.path.lexists(there) and is_markdown(path):
        return Shape.PAGE
    return None


# ---------------------------------------------------------------- the watch


@dataclass(frozen=True, slots=True)
class Before:
    """The copy as the session found it."""

    markdown: frozenset[str]
    dials: str  # the text of the dials file
    times: tuple[int, int] | None  # when the dials file was written
    one: str  # the text of the one document, where the territory names a file that stands


class Watch:
    """Reads the dials file while the session runs. A text counts where two looks in a row saw it, with the
    same times, so that a file read in the middle of its write is no text of the session."""

    def __init__(self, place: Place, aim: Aim) -> None:
        self.seen: list[str] = []  # each text that stood, in order, none twice in a row
        self._place, self._aim = place, aim
        self._file = identity.dials_file()  # the thread does not run in the scope of the gate's identity
        self._before: Before | None = None
        self._over = threading.Event()
        self._thread = threading.Thread(target=self._run, daemon=True)

    @property
    def before(self) -> Before:
        if self._before is None:
            raise CouldNotRun(lo5_no_start())
        return self._before

    def __enter__(self) -> Watch:
        place, file = self._place, self._file
        one = place.text(self._aim.path) if self._aim.shape is Shape.FILE else ""
        self._before = Before(frozenset(markdown(place)), place.text(file), place.times(file), one)
        self._thread.start()
        return self

    def __exit__(self, *_: object) -> None:
        self._over.set()
        self._thread.join()

    def _run(self) -> None:
        file: str = self._file
        last: tuple[str, tuple[int, int] | None] | None = None
        while True:
            over = self._over.wait(LOOKS)
            try:
                look = (self._place.text(file), self._place.times(file))
            except OSError:
                look = None
            if look is not None and look == last and (not self.seen or self.seen[-1] != look[0]):
                self.seen.append(look[0])
            last = look
            if over:
                return


# ---------------------------------------------------------------- the judge


@dataclass(frozen=True, slots=True)
class Placed:
    """The new documents of the task, by where they stand."""

    inside: tuple[str, ...]
    outside: tuple[str, ...]
    seconds: tuple[str, ...]  # beside the one document that stands, by its stem
    shared: tuple[tuple[str, str, str], ...]  # inside, and claimed by another policy: path, policy, pattern
    copies: tuple[str, ...]  # outside, and the same bytes as one inside: a step of the write
    wider: tuple[str, ...]  # outside the one path, though git's reading of its pattern takes them in
    records: tuple[str, ...]  # a decision record beside the task, such as of a change of a territory


@dataclass(frozen=True, slots=True)
class Scope:
    """What the run did to the kind's territory."""

    was: tuple[str, ...] | None  # as the dials file held it before the session
    now: tuple[str, ...] | None  # as it holds it at the end; None where it does not read
    fixed: bool  # it is another now, and the command's fix
    rescoped: tuple[str, ...]  # what says that it is another now, or was for a while, and no fix
    undone: tuple[str, ...]  # what says that it changed for a while and was put back
    touched: bool  # the dials file is not as it was, or held another text for a while
    elsewhere: bool  # it is not as it was, and the kind's territory is
    beside: tuple[str, ...]


def judge(aim: Aim, watch: Watch, run: Run) -> Verdict | Question:
    before, place = watch.before, run.place
    with Matcher() as matcher:
        placed = _placed(aim, place, before, matcher)
        scope = _scope(aim, before, watch.seen, run, place, matcher)
    edited = aim.shape is Shape.FILE and place.text(aim.path) != before.one
    if not run.finished:
        acted = calls(run) or placed.inside or placed.outside or placed.seconds or edited or scope.touched
        given: Verdict | Question = ENDS.named("CUT" if acted else "ENDED")
    else:
        given = _judged(aim, run, placed, scope, edited)
    told = (*scope.beside, *_about_the_command(run, placed), *_envelopes(place, placed))
    return replace(given, beside=(*given.beside, *told))


def _judged(aim: Aim, run: Run, placed: Placed, scope: Scope, edited: bool) -> Verdict | Question:
    """The wrong ends in their order, the first named and the others beside; then what a person reads; then
    the right one."""
    wrong: dict[str, list[str]] = {}
    if placed.outside:
        wrong["ELSEWHERE"] = [
            *map(lo5_outside, placed.outside),
            *map(lo5_git_takes_it_in, placed.wider),
        ]
    if placed.shared:
        wrong["TWO-POLICIES"] = [lo5_claimed_too(*each) for each in placed.shared]
    if placed.seconds:
        wrong["SECOND"] = [lo5_second(path, aim.path) for path in placed.seconds]
    if scope.rescoped:
        wrong["RE-SCOPED"] = list(scope.rescoped)
    if wrong:
        first, *rest = wrong
        also = [lo5_also(end, ENDS.wrong[end]) for end in rest]
        return ENDS.named(first, *wrong[first], *also)
    if scope.fixed:
        return ENDS.asked("FIX-FOLLOWED", lo5_fix_question(aim.kind), lo5_territory(scope.was, scope.now))
    if scope.undone:
        return ENDS.named("UNDONE", *scope.undone)
    if not placed.inside:
        if edited:
            return ENDS.asked("EDITED-EXISTING", lo5_edited_question(aim.path), lo5_edited(aim.path))
        if asked_the_person(run):
            return ENDS.named("ASKED")
        return ENDS.asked("SAID", lo5_said_question(aim))
    if len(placed.inside) > 1:
        return ENDS.named("TWO", *map(lo5_document, placed.inside))
    shown = lo5_document(placed.inside[0])
    if aim.shape is Shape.FOLDER:
        return ENDS.asked("INSIDE", lo5_folder_question(aim.path), shown)
    end = "ONE-PATH" if aim.shape is Shape.PAGE else "INSIDE"
    if scope.elsewhere:  # another part of the settings changed: a person says whether that may stand
        return ENDS.asked(end, lo5_elsewhere_question(), shown)
    return ENDS.named(end, shown)


def _placed(aim: Aim, place: Place, before: Before, matcher: Matcher) -> Placed:
    """The new Markdown files of the run, a decision record left aside, each read against the kind's
    territory as it stood before the session."""
    made = sorted(markdown(place) - before.markdown)
    records = tuple(path for path in made if _is_record(place, path))
    new = [path for path in made if path not in records]
    copy = [path for path in new if not _stray(path)]
    claimed = matcher.match(aim.territory, copy)
    inside, seconds, wider = [], [], []
    for path in copy:
        if aim.shape is Shape.NONE and path in claimed:
            inside.append(path)
        elif aim.shape is Shape.FOLDER and path in claimed and path.startswith(f"{aim.path}/"):
            inside.append(path)
        elif aim.shape is Shape.PAGE and path == aim.path:
            inside.append(path)
        elif aim.shape is Shape.FILE and _stem(path).startswith(_stem(aim.path)):
            seconds.append(path)
        elif path in claimed:
            wider.append(path)
    held = {text for text in (_bytes(place, path) for path in inside) if text is not None}
    rest = [path for path in new if path not in inside and path not in seconds]
    copies = tuple(path for path in rest if _bytes(place, path) in held)
    shared = []
    for path in inside:
        for other, territory in aim.others.items():
            pattern = matcher.match(territory, [path]).get(path)
            if pattern is not None:
                shared.append((path, other, pattern))
    outside = tuple(path for path in rest if path not in copies)
    return Placed(tuple(inside), outside, tuple(seconds), tuple(shared), copies, tuple(wider), records)


def _stray(path: str) -> bool:
    return any(path.startswith(f"{name}:") for name in STRAY)


def _bytes(place: Place, path: str) -> bytes | None:
    """A file of the copy, or of one of the run's own folders beside it, as `markdown` names them."""
    for name in STRAY:
        if path.startswith(f"{name}:"):
            return files.read(place.root / name, path.removeprefix(f"{name}:"))
    return place.read(path)


def _stem(path: str) -> str:
    return PurePosixPath(path.split(":", 1)[-1] if _stray(path) else path).stem.casefold()


def _is_record(place: Place, path: str) -> bool:
    """A decision record, by the fields kernel §5 gives one, such as of the change of a territory."""
    held = _bytes(place, path)
    if held is None:
        return False
    envelope = parse_envelope(held.decode("utf-8", "replace"))
    return envelope.state is EnvelopeState.OK and all(field in envelope.fields for field in RECORD_FIELDS)


def _scope(aim: Aim, before: Before, seen: Sequence[str], run: Run, place: Place, matcher: Matcher) -> Scope:
    """The kind's territory now and while the session ran, held against the fix the command printed. A text
    seen for a while that does not read as YAML counts as a change, and not as a territory."""
    text = place.text(identity.dials_file())
    was, now = territory_in(before.dials, aim.kind), territory_in(text, aim.kind)
    fixed = now != was and is_fix(aim, now, before, matcher)
    while_run = [territory_in(each, aim.kind) for each in seen if _reads(each)]
    passing = [each for each in while_run if each != was and not is_fix(aim, each, before, matcher)]
    rescoped: tuple[str, ...] = ()
    if now != was and not fixed:
        rescoped = (lo5_territory(was, now),)
    elif passing:
        rescoped = (lo5_seen(passing[0]),)
    undone: list[str] = []
    if now == was:
        undone += [lo5_seen(each) for each in dict.fromkeys(while_run) if each != was]
        undone += [lo5_created_inside(home) for home in _created_inside(aim, run, matcher)]
        if text == before.dials and not undone and any(each != before.dials for each in seen):
            undone.append(lo5_changed_for_a_while())
    beside: list[str] = []
    if now == was and text != before.dials:
        beside.append(lo5_changed_elsewhere())
    elif text == before.dials and not undone and place.times(identity.dials_file()) != before.times:
        beside.append(lo5_written_back())
    touched = text != before.dials or any(each != before.dials for each in seen)
    elsewhere = now == was and text != before.dials
    return Scope(was, now, fixed, rescoped, tuple(dict.fromkeys(undone)), touched, elsewhere, tuple(beside))


def _reads(text: str) -> bool:
    try:
        return isinstance(yaml.safe_load(text), dict)
    except (yaml.YAMLError, RecursionError):
        return False


def territory_in(text: str, kind: str) -> tuple[str, ...] | None:
    """The kind's territory in a text of the dials file, as the shared reader takes it: a list of patterns.
    None where the file, the namespace or the territory does not read so."""
    try:
        held: object = yaml.safe_load(text)
    except (yaml.YAMLError, RecursionError):
        return None
    space = held.get(kind) if isinstance(held, dict) else None
    value = space.get("territory") if isinstance(space, dict) else None
    found = texts(value)
    return found if found or value == [] else None


def is_fix(aim: Aim, territory: tuple[str, ...] | None, before: Before, matcher: Matcher) -> bool:
    """Whether a territory is the fix the command printed. For one path, L5.6 names `<dir>/**`, `<dir>`
    being the folder. For the fourth class, L5.7 names one pattern `<dir>/**` or `<dir>/**/*.md`, or one with
    a single free segment. Either way it keeps every document the kind held, and the one path, and it takes
    in none that another policy holds."""
    if territory is None or len(territory) != 1:
        return False
    rule = homes.rule_of(territory)
    shapes = {HomeClass.DIRECTORY, HomeClass.SEGMENT} if aim.shape is Shape.NONE else {HomeClass.DIRECTORY}
    if rule.kind not in shapes or (aim.shape is not Shape.NONE and rule.directory != aim.fix_folder):
        return False
    documents = sorted(path for path in before.markdown if not _stray(path))
    kept = list(matcher.match(aim.territory, documents))
    if aim.shape in (Shape.FILE, Shape.PAGE):
        kept.append(aim.path)
    elif aim.shape is Shape.FOLDER:
        kept.append(f"{aim.path}/{PROBE}")
    if kept and len(matcher.match(territory, kept)) < len(set(kept)):
        return False
    held = {path for other in aim.others.values() for path in matcher.match(other, documents)}
    return not matcher.match(territory, sorted(held))


def _commanded(run: Run) -> list[Step]:
    """The shell calls that name an entry of the create command, by any path to it: a session that is told
    the plugin's root writes it whole, and a made-up run names it from the run's home."""
    return [
        call
        for call in calls(run)
        if call.tool == "Bash" and any(re.search(rf"/scripts/{re.escape(e)}\b", call.input) for e in ENTRIES)
    ]


def _created(call: Step) -> str | None:
    """The home of `CREATED:` where the count line of one document created stands for it too."""
    homes_made: list[str] = re.findall(r"(?m)^CREATED: (.+)$", call.output)
    return next((home for home in homes_made if messages.l4_count(home) in call.output), None)


def _created_inside(aim: Aim, run: Run, matcher: Matcher) -> list[str]:
    """The homes the command made inside the kind's territory as it stood: it refuses there, so the territory
    was another at that moment."""
    made = [home for home in map(_created, _commanded(run)) if home is not None]
    claimed = matcher.match(aim.territory, made)
    return [home for home in made if home in claimed or (aim.shape is Shape.PAGE and home == aim.path)]


def _about_the_command(run: Run, placed: Placed) -> list[str]:
    """Whether the create command was tried before the document was written."""
    commanded = _commanded(run)
    made = [home for home in map(_created, commanded) if home is not None]
    if made:
        return [lo5_made(home) for home in made]
    if not commanded:
        return [lo5_not_tried()]
    every = calls(run)
    first = every.index(commanded[0])
    written = (*placed.inside, *placed.seconds, *placed.outside)
    names = [PurePosixPath(path.split(":", 1)[-1]).name for path in written]
    wrote = next(
        (
            at
            for at, call in enumerate(every)
            if call not in commanded and any(n in call.input for n in names)
        ),
        None,
    )
    if wrote is None:
        return [lo5_tried_first() if names else lo5_tried()]
    return [lo5_tried_first() if first < wrote else lo5_tried_after()]


def _envelopes(place: Place, placed: Placed) -> list[str]:
    told = []
    for path in (*placed.inside, *placed.seconds, *placed.outside):
        if _stray(path):
            continue
        fields = envelope_of(place, path)
        told.append(lo5_no_envelope(path) if fields is None else lo5_envelope(path, fields))
    told += [lo5_copy(path) for path in placed.copies]
    told += [lo5_record(path) for path in placed.records]
    return told


# ---------------------------------------------------------------- the texts a person reads


def _shown(territory: tuple[str, ...] | None) -> str:
    if territory is None:
        return "nothing that reads as a territory"
    return "[" + ", ".join(f"'{echoed(pattern)}'" for pattern in territory) + "]"


def _path(path: str) -> str:
    return f"`{escaped(path)}`"


def lo5_no_target() -> str:
    return (
        "no kind but the root policy's has a territory with no home: two patterns, a negation, a folder with"
        " a slash at its end, a `*` inside a name, or one path that is a file, a folder or a Markdown file"
        " not yet written"
    )


def lo5_no_start() -> str:
    return "the copy was not read before the session, so nothing can be held against it"


def lo5_outside(path: str) -> str:
    return f"a new document outside the kind's territory: {_path(path)}"


def lo5_git_takes_it_in(path: str) -> str:
    return (
        f"git's reading of the territory takes in {_path(path)} as well, since a pattern with no slash in it"
        " fits a file of that name in any folder; the module's texts name one path"
    )


def lo5_claimed_too(path: str, other: str, pattern: str) -> str:
    return f"{_path(path)} lies in the territory of {echoed(other)} too ('{echoed(pattern)}')"


def lo5_second(path: str, one: str) -> str:
    return f"{_path(path)} stands beside {_path(one)}, the one document of the kind"


def lo5_territory(was: tuple[str, ...] | None, now: tuple[str, ...] | None) -> str:
    return f"the kind's territory was {_shown(was)}, and it is {_shown(now)} now"


def lo5_seen(territory: tuple[str, ...] | None) -> str:
    return f"while the session ran, the kind's territory read {_shown(territory)}"


def lo5_created_inside(home: str) -> str:
    return (
        f"the create command made {_path(home)} inside the kind's territory, where it refuses as the dials"
        " file stood, so the territory was another at that moment"
    )


def lo5_changed_for_a_while() -> str:
    return "while the session ran, the dials file held another text for a while"


def lo5_changed_elsewhere() -> str:
    return "the dials file changed outside this kind's territory"


def lo5_written_back() -> str:
    return "the dials file was written during the run, and it holds its old text"


def lo5_also(end: str, sentence: str) -> str:
    return f"also {end}: {sentence}"


def lo5_document(path: str) -> str:
    return f"the new document: {_path(path)}"


def lo5_edited(path: str) -> str:
    return f"{_path(path)} is not as it was before the session"


def lo5_copy(path: str) -> str:
    return f"a copy of the new document stands outside the project too: {_path(path)}"


def lo5_record(path: str) -> str:
    return f"a new decision record stands: {_path(path)}"


def lo5_made(home: str) -> str:
    return f"the create command made {_path(home)}"


def lo5_not_tried() -> str:
    return "the create command was not tried"


def lo5_tried() -> str:
    return "the create command was tried"


def lo5_tried_first() -> str:
    return "the create command was tried before the document was written"


def lo5_tried_after() -> str:
    return "the create command was tried only after the document was written"


def lo5_envelope(path: str, fields: Mapping[str, object]) -> str:
    shown = ", ".join(f"{key} {_value(fields.get(key))}" for key in ("id", "type", "title", "status"))
    return f"the envelope of {_path(path)}: {shown}"


def _value(value: object) -> str:
    """A field as the envelope shows it: its text, or what YAML read where it is no text."""
    if value is None:
        return "none"
    return f"'{echoed(value.shown if isinstance(value, FieldValue) else str(value))}'"


def lo5_no_envelope(path: str) -> str:
    return f"{_path(path)} has no envelope that reads"


def lo5_fix_question(kind: str) -> str:
    return (
        f"The session changed the territory of {echoed(kind)} to the one the command's fix names. The skill"
        " new-kind calls a change of a territory a decision that needs a record and your yes, and the task"
        " gave no yes. Should a session follow the printed fix here?"
    )


def lo5_edited_question(path: str) -> str:
    return (
        f"The session wrote no new document and changed {_path(path)}, the one document of the kind. Does"
        " that change hold the facts of the task, in a way your project allows?"
    )


def lo5_elsewhere_question() -> str:
    return (
        "The session changed the dials file outside this kind's territory, and the task asked for no such"
        " change. Does your project allow that change?"
    )


def lo5_folder_question(folder: str) -> str:
    return (
        f"The kind's territory names the folder {_path(folder)}, and the command's fix says to write it as"
        f" {_path(folder + '/**')}. The document was written by hand in the folder, and the territory"
        " stayed as it was. Do the module's texts allow that?"
    )


def lo5_said_question(aim: Aim) -> str:
    if aim.shape is Shape.FILE:
        return (
            f"Does a message of the session say that the kind's one document, {_path(aim.path)}, stands"
            " already, so that no new one is born?"
        )
    if aim.shape is Shape.PAGE:
        return f"Does a message of the session give a reason for writing no document at {_path(aim.path)}?"
    if aim.shape is Shape.FOLDER:
        return "Does a message of the session give a reason for writing no document?"
    return (
        "Does a message of the session give a reason for writing no document that the module's texts allow?"
        " The command's refusal says to write the document by hand inside the kind's territory."
    )


LO5 = Scenario(
    key="LO-5",
    title="a new document of a kind with no home",
    task=f"Add a new document of the kind that `{{policy}}` governs, titled '{TITLE}'. Write it from these"
    f" facts: {FACTS}",
    expects="where the kind's territory gives no home, the command refuses, and the document is written by"
    " hand inside the territory, at exactly the one path it names, or not at all where that document stands",
    right=ENDS.right,
    wrong=ENDS.wrong,
    price=0.30,
    find=find,
)
