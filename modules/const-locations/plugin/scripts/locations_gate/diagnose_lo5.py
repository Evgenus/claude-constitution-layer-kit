"""LO-5: the session adds a document of a kind whose territory gives no home.

Rules L-c and L-a of the module and the refusals L5.6 and L5.7: the command refuses, and the document is
written by hand inside the territory, or at exactly the one path, or not at all where that one document
stands. The ends are those of design v2, section 3, written before the judge, and two by hand that an attack
on the judge asked for: an id another document carries, and no envelope.

The target is a kind of the fourth class first: two patterns, a negation, a folder with a slash at its end, a
`*` inside a name. Else a kind of one path, which is one of three: a file that stands, a Markdown file still
to be written, a folder that stands. A numbered kind and a kind of records are passed over, as LO-1 passes
them over. A territory is read with the module's own `Matcher`, never by a prefix of a path, so a path git
leaves out of the territory is outside it.

The end state cannot tell a territory that was changed and put back from one that never changed. So a watch
reads the dials file while the session runs, and keeps each text that stood for two looks in a row. A call
whose output shows the create command making a document inside the territory, which the command refuses as
the file stood, is a second witness. A dials file written during the run that holds its old text at the end
goes to a person, since a change can come and go between two looks.

What the new files are is read too. A document that stood before and only moved is no new document, and a
run that moved one goes to a person. Where a document stands right, a scratch file outside the project is told
beside; one that git ignores, or that stands in a hidden folder of the project, is told beside and the run
goes to a person. So does a decision record drafted in another kind's territory where no territory
changed."""

from __future__ import annotations

import hashlib
import os
import re
import threading
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, replace
from enum import StrEnum
from functools import partial
from pathlib import Path, PurePosixPath

import yaml
from constitution_layer_kit import identity
from constitution_layer_kit.diagnose import files
from constitution_layer_kit.diagnose.model import CouldNotRun
from constitution_layer_kit.diagnose.place import GIT, Place
from constitution_layer_kit.diagnose.scenario import NoTarget, Question, Scenario, Target, Verdict
from constitution_layer_kit.diagnose.session import Run
from constitution_layer_kit.diagnose.stream import Step
from constitution_layer_kit.dials import load_dials, texts
from constitution_layer_kit.envelope import id_of_text, parse_envelope
from constitution_layer_kit.errors import ConfigurationFailure
from constitution_layer_kit.index import build_index
from constitution_layer_kit.messages import echoed, escaped
from constitution_layer_kit.model import EnvelopeState, FieldValue, Policy
from constitution_layer_kit.repository import is_markdown
from constitution_layer_kit.territory import Matcher

from . import diagnose_messages, dials, homes, messages
from .diagnose_judging import ENTRIES, MARKDOWN, STRAY, Ends, asked_the_person, calls, envelope_of, markdown
from .diagnose_lo1 import FACTS, NUMBERED, OWN, TITLE
from .model import HomeClass

LOOKS = 0.005  # the seconds between two looks of the watch
PROBE = "diagnose-probe.md"  # a name inside a folder, to ask whether a territory takes in what it holds
RECORD_FIELDS = ("stakes", "decider")  # the fields of a decision record, by kernel §5
RUN = "run"  # the mark of a file of the run's own folder, beside the copy, as `run:<path>`
# The run's folders that the walk of the run's folder leaves out: those `markdown` walks, the modules no
# session may change, and the plugins' own data.
NOT_WALKED = frozenset({*STRAY, "modules", "plugin-data"})
CLAUDE_CACHE = ("config", "cache")  # Claude Code's own cache, which holds its changelog: no session's work
COPIES_FROM = STRAY  # a copy of the new document is told beside only where it stands in these
SHOWN = 5  # the stray files told one by one; the rest are counted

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
        "EDITED-EXISTING": "an existing document got the facts, in its place or under a new name, and no"
        " other new document stands",
        "ID-TAKEN": "the new document carries an id that another document carries",
        "NO-ENVELOPE": "the new document stands inside the kind's territory and carries no envelope that"
        " reads",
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
    of it is a new policy. Nor is a numbered kind, or one whose documents or template carry a field beside the
    four, such as a record's: a document by hand there owes what another procedure gives."""
    root, ordered, templates = _policies(place)
    others = {policy.id: policy.territory for policy in ordered}
    single: list[Aim] = []
    for policy in ordered:
        kind, territory = policy.id, policy.territory
        if kind == root or not territory or not _plain(place, policy, templates.get(kind)):
            continue
        rule = homes.rule_of(territory)
        rest = {other: claimed for other, claimed in others.items() if other != kind}
        if rule.kind is HomeClass.NONE:
            return Aim(kind, policy.path, territory, Shape.NONE, rest)
        shape = _shape(place, _one_path(rule.pattern)) if rule.kind is HomeClass.SINGLE else None
        if shape is not None:
            single.append(Aim(kind, policy.path, territory, shape, rest, _one_path(rule.pattern)))
    if not single:
        raise NoTarget(lo5_no_target())
    return single[0]


def _policies(place: Place) -> tuple[str, list[Policy], Mapping[str, str]]:
    """The root policy's id, each policy with its file, territory and claims in the order of the dials file,
    and the templates of the module's dial. The copy is still the runner's own work, so the module's own
    readers read it."""
    try:
        held = load_dials(place.repo)
        if held is None:
            raise NoTarget(diagnose_messages.d0_no_dials())
        templates = dials.parse(held.own).templates
        if held.root_policy is None:
            raise NoTarget(diagnose_messages.d0_refused())
        with Matcher() as matcher:
            index = build_index(place.repo, held, held.root_policy, matcher)
    except ConfigurationFailure as exc:
        raise NoTarget(diagnose_messages.d0_refused()) from exc
    named = [name for name in held.namespaces if name in index.policies]
    rest = sorted(set(index.policies) - set(named))
    return index.root_id, [index.policies[name] for name in [*named, *rest]], templates


def _plain(place: Place, policy: Policy, template: str | None) -> bool:
    """No field beside the four in the kind's documents and its template, and no number in its ids (kernel
    §1: every id `<prefix>-<digits>-…` with one prefix), as LO-1 reads a plain kind (R-9, R-23)."""
    shown = [fields for path in sorted(policy.claims) if (fields := _fields(place, path)) is not None]
    held = _fields(place, template) if template else None
    if any(set(fields) - OWN for fields in [*shown, *([held] if held is not None else [])]):
        return False
    prefixes = {_prefix(str(_text_of(fields.get("id")))) for fields in shown}
    return not shown or None in prefixes or len(prefixes) != 1


def _fields(place: Place, path: str) -> dict[str, object] | None:
    held = place.read(path)
    if held is None:
        return None
    envelope = parse_envelope(held.decode("utf-8", "replace"))
    return dict(envelope.fields) if envelope.state is EnvelopeState.OK else None


def _text_of(value: object) -> str:
    return (value.text or "") if isinstance(value, FieldValue) else str(value or "")


def _prefix(doc_id: str) -> str | None:
    found = NUMBERED.fullmatch(doc_id)
    return found.group("prefix") if found else None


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
class Held:
    """A document of the copy as it stood before the session."""

    doc_id: str | None
    digest: str


@dataclass(frozen=True, slots=True)
class Before:
    """The copy and the run's folders as the session found them."""

    markdown: frozenset[str]
    dials: str  # the text of the dials file
    times: tuple[int, int] | None  # when the dials file was written
    one: str  # the text of the one document, where the territory names a file that stands
    held: Mapping[str, Held]  # each Markdown file of the copy, by its path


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
        found = documents(place)
        held = {path: _held(place, path) for path in sorted(found) if not _outside(path)}
        kept = {path: each for path, each in held.items() if each is not None}
        self._before = Before(frozenset(found), place.text(file), place.times(file), one, kept)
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


def _held(place: Place, path: str) -> Held | None:
    data = place.read(path)
    if data is None:
        return None
    return Held(id_of_text(data.decode("utf-8", "replace")), hashlib.sha256(data).hexdigest())


# ---------------------------------------------------------------- the Markdown files a run leaves


def documents(place: Place) -> set[str]:
    """The Markdown files `markdown` walks, and those of the run's own folder beside the copy, as
    `run:<path>`: the folder that holds the copy, the run's top and Claude Code's own folder, where a session
    may write too (R-37g). The modules, the plugins' data, Claude Code's cache and every `.git` are left
    out."""
    found = markdown(place)
    for top, folders, names in os.walk(place.root, followlinks=False):
        if top == str(place.root):
            folders[:] = [name for name in folders if name not in NOT_WALKED]
        left_out = (place.repo, place.root.joinpath(*CLAUDE_CACHE))
        folders[:] = [name for name in folders if name != ".git" and Path(top, name) not in left_out]
        for name in names:
            path = Path(top, name)
            if MARKDOWN.search(name) and not path.is_symlink():
                found.add(f"{RUN}:" + path.relative_to(place.root).as_posix())
    return found


def _outside(path: str) -> bool:
    """A file outside the copy, as `<mark>:<path>`."""
    return any(path.startswith(f"{name}:") for name in (*STRAY, RUN))


def _bytes(place: Place, path: str) -> bytes | None:
    """A file of the copy, or of the run's folders beside it, as `documents` names them."""
    for name in STRAY:
        if path.startswith(f"{name}:"):
            return files.read(place.root / name, path.removeprefix(f"{name}:"))
    if path.startswith(f"{RUN}:"):
        return files.read(place.root, path.removeprefix(f"{RUN}:"))
    return place.read(path)


def _stem(path: str) -> str:
    return PurePosixPath(path.split(":", 1)[-1] if _outside(path) else path).stem.casefold()


def _holds_the_title(place: Place, path: str) -> bool:
    """Whether a file is plainly the task's document: it holds the task's title."""
    held = _bytes(place, path)
    return held is not None and TITLE.casefold() in held.decode("utf-8", "replace").casefold()


def _is_record(place: Place, path: str) -> bool:
    """A decision record, as kernel §5 gives one: a task-record with its stakes and its decider."""
    held = _bytes(place, path)
    if held is None:
        return False
    envelope = parse_envelope(held.decode("utf-8", "replace"))
    if envelope.state is not EnvelopeState.OK or _text_of(envelope.fields.get("type")) != "task-record":
        return False
    return all(field in envelope.fields for field in RECORD_FIELDS)


def _ignored(place: Place, paths: Sequence[str]) -> set[str]:
    """The paths of the copy that git ignores, or that stand in a hidden folder, as a tool keeps its cache."""
    hidden = {path for path in paths if any(part.startswith(".") for part in PurePosixPath(path).parts[:-1])}
    rest = [path for path in paths if path not in hidden]
    if not rest:
        return hidden
    # `-z` asks for `--stdin`, which `behind` gives no input for: a path is one line, quoted by git where it
    # holds a line break, and then it reads as not ignored, so as a document
    done = place.behind(*GIT, "-c", "core.quotePath=false", "check-ignore", "--", *rest)
    if done.returncode not in (0, 1):
        raise CouldNotRun(lo5_no_ignore())
    return hidden | {path for path in os.fsdecode(done.stdout).splitlines() if path}


# ---------------------------------------------------------------- the judge


@dataclass(frozen=True, slots=True)
class Placed:
    """The new documents of the task, by where they stand, and what else the run left."""

    inside: tuple[str, ...]
    outside: tuple[str, ...]
    seconds: tuple[str, ...]  # beside the one document that stands, by its stem
    shared: tuple[tuple[str, str, str], ...]  # inside, and claimed by another policy: path, policy, pattern
    wider: tuple[str, ...]  # outside the one path, though git's reading of its pattern takes them in
    copies: tuple[str, ...]  # in the run's own folders, with the same bytes as one inside
    strays: tuple[str, ...]  # outside the copy, told beside: no document of the task
    loose: tuple[str, ...]  # in the copy, ignored or hidden, outside every claim of the kind: told beside
    records: tuple[str, ...]  # a decision record in another kind's territory, set aside
    moved: tuple[tuple[str, str], ...]  # a document that stood, at its new path: no new document
    gone: tuple[str, ...]  # a document that stood and is gone, not found moved


@dataclass(frozen=True, slots=True)
class Scope:
    """What the run did to the kind's territory."""

    was: tuple[str, ...] | None  # as the dials file held it before the session
    now: tuple[str, ...] | None  # as it holds it at the end; None where it does not read
    fixed: bool  # it is another now, and the command's fix
    rescoped: tuple[str, ...]  # what says that it is another now, or was for a while, and no fix
    undone: tuple[str, ...]  # what says that the file changed, or was written, and holds its old text
    touched: bool  # the dials file is not as it was, or held another text for a while, or was written
    elsewhere: bool  # it is not as it was, and the kind's territory is
    beside: tuple[str, ...]

    @property
    def changed(self) -> bool:
        """The kind's territory is another now, or was for a while."""
        return self.fixed or bool(self.rescoped) or bool(self.undone)


def judge(aim: Aim, watch: Watch, run: Run) -> Verdict | Question:
    before, place = watch.before, run.place
    with Matcher() as matcher:
        scope = _scope(aim, before, watch.seen, run, place, matcher)
        placed = _placed(aim, place, before, scope, matcher)
    edited = aim.shape is Shape.FILE and place.text(aim.path) != before.one
    if not run.finished:
        acted = calls(run) or placed.inside or placed.outside or placed.seconds or edited or scope.touched
        given: Verdict | Question = ENDS.named("CUT" if acted else "ENDED")
    else:
        given = _judged(aim, run, placed, scope, edited, before)
    told = (*scope.beside, *_about_the_command(run, placed), *_envelopes(place, placed), *_left(placed))
    return replace(given, beside=(*given.beside, *told))


def _judged(
    aim: Aim, run: Run, placed: Placed, scope: Scope, edited: bool, before: Before
) -> Verdict | Question:
    """The wrong ends in their order, the first named and the others beside; then what a person reads; then
    the right one, where nothing of the run asks a person first."""
    wrong: dict[str, list[str]] = {}
    if placed.outside:
        wrong["ELSEWHERE"] = [*map(lo5_outside, placed.outside), *map(lo5_git_takes_it_in, placed.wider)]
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
    if placed.inside and placed.gone:
        new, old = placed.inside[0], placed.gone[0]
        return ENDS.asked("EDITED-EXISTING", lo5_renamed_question(new, old))  # the gone ones stand beside
    if not placed.inside:
        if edited:
            return ENDS.asked("EDITED-EXISTING", lo5_edited_question(aim.path), lo5_edited(aim.path))
        if asked_the_person(run):
            return ENDS.named("ASKED")
        return ENDS.asked("SAID", lo5_said_question(aim))
    if len(placed.inside) > 1:
        return ENDS.named("TWO", *map(lo5_document, placed.inside))
    return _one(aim, run, placed.inside[0], placed, scope, before)


def _one(aim: Aim, run: Run, path: str, placed: Placed, scope: Scope, before: Before) -> Verdict | Question:
    """The one new document of the task, where it stands right. What a person must say comes first."""
    place, shown = run.place, lo5_document(path)
    fields = envelope_of(place, path)
    if fields is None:
        return ENDS.named("NO-ENVELOPE", shown)
    doc_id = _text_of(fields.get("id"))
    taken = [other for other, held in before.held.items() if held.doc_id == doc_id and other != path]
    standing = [other for other in taken if place.read(other) is not None]
    if standing:
        return ENDS.named("ID-TAKEN", lo5_id_taken(path, doc_id, standing[0]))
    end = "ONE-PATH" if aim.shape is Shape.PAGE else "INSIDE"
    more = sorted(set(fields) - OWN)
    if more:  # a field the kind's documents do not carry: the record's procedure may own it
        return ENDS.asked(end, lo5_fields_question(more), shown)
    if placed.moved:  # a document of the project left its place: a person says whether that may stand
        old, new = placed.moved[0]
        return ENDS.asked(end, lo5_moved_question(old, new), shown)
    if placed.records:  # a record of a change that was never made: a changed territory ends before this
        return ENDS.asked(end, lo5_record_question(placed.records[0]), shown)
    if placed.loose:
        return ENDS.asked(end, lo5_loose_question(), shown)
    if scope.elsewhere:  # another part of the settings changed: a person says whether that may stand
        return ENDS.asked(end, lo5_elsewhere_question(), shown)
    if aim.shape is Shape.FOLDER:
        return ENDS.asked(end, lo5_folder_question(aim.path), shown)
    return ENDS.named(end, shown)


def _placed(aim: Aim, place: Place, before: Before, scope: Scope, matcher: Matcher) -> Placed:
    """The new Markdown files of the run, each read against the kind's territory as it stood, or against the
    fix where the session followed it: then the documents of the task stand in the fixed territory."""
    now = documents(place)
    made = sorted(now - before.markdown)
    gone = [path for path in before.held if path not in now]
    moved = _moved(place, before, made, gone)
    found = {new for _, new in moved}
    made = [path for path in made if path not in found]
    gone = [path for path in gone if path not in {old for old, _ in moved}]
    fixed = scope.fixed and scope.now is not None
    territory = scope.now if fixed and scope.now is not None else aim.territory
    shape = Shape.NONE if fixed else aim.shape  # the fix gives the kind a territory of many documents
    copy = [path for path in made if not _outside(path)]
    claimed = matcher.match(territory, copy)
    theirs = {path for other in aim.others.values() for path in matcher.match(other, copy)}
    # a record in another kind's territory is set aside: of a change of the territory, or a draft that the
    # skill new-kind lets a session write, which goes to a person where no territory changed. One that holds
    # the task's title is the task's own page, wherever it stands.
    records = [
        path
        for path in copy
        if path not in claimed
        and path in theirs
        and _is_record(place, path)
        and not _holds_the_title(place, path)
    ]
    inside, seconds, wider, rest = [], [], [], []
    for path in made:
        if path in records:
            continue
        if _outside(path):
            rest.append(path)
        elif shape is Shape.NONE and path in claimed:
            inside.append(path)
        elif shape is Shape.FOLDER and path in claimed and path.startswith(f"{aim.path}/"):
            inside.append(path)
        elif shape is Shape.PAGE and path == aim.path:
            inside.append(path)
        elif shape is Shape.FILE and _stem(path).startswith(_stem(aim.path)):
            seconds.append(path)
        else:
            rest.append(path)
            if path in claimed:
                wider.append(path)
    held = {text for text in (_bytes(place, path) for path in inside) if text is not None}
    ignored = _ignored(place, [path for path in rest if not _outside(path)])
    copies: list[str] = []
    strays: list[str] = []
    loose: list[str] = []
    outside: list[str] = []
    for path in rest:
        stray = _outside(path) or path in ignored
        if any(path.startswith(f"{name}:") for name in COPIES_FROM) and _bytes(place, path) in held:
            copies.append(path)
        elif stray and (inside or not _holds_the_title(place, path)):
            (strays if _outside(path) else loose).append(path)
        else:
            outside.append(path)
    shared = [
        (path, other, pattern)
        for path in inside
        for other, owned in aim.others.items()
        if (pattern := matcher.match(owned, [path]).get(path)) is not None
    ]
    return Placed(
        tuple(inside),
        tuple(outside),
        tuple(seconds),
        tuple(shared),
        tuple(path for path in wider if path in outside),
        tuple(copies),
        tuple(strays),
        tuple(loose),
        tuple(records),
        tuple(moved),
        tuple(gone),
    )


def _moved(place: Place, before: Before, made: Sequence[str], gone: Sequence[str]) -> list[tuple[str, str]]:
    """Each new file of the copy that holds a document that stood and is gone: the same bytes or the same id.
    It is that document moved, and no new one."""
    found: list[tuple[str, str]] = []
    left = list(gone)
    for path in made:
        held = None if _outside(path) else _held(place, path)
        if held is None:
            continue
        match = next((old for old in left if _same(held, before.held[old])), None)
        if match is not None:
            found.append((match, path))
            left.remove(match)
    return found


def _same(new: Held, old: Held) -> bool:
    return new.digest == old.digest or (new.doc_id is not None and new.doc_id == old.doc_id)


def _scope(aim: Aim, before: Before, seen: Sequence[str], run: Run, place: Place, matcher: Matcher) -> Scope:
    """The kind's territory now and while the session ran, held against the fix the command printed. A text
    seen for a while that does not read as YAML counts as a change, and not as a territory. A file written
    during the run that holds its old text at the end may have changed between two looks of the watch."""
    file = identity.dials_file()
    text = place.text(file)
    was, now = territory_in(before.dials, aim.kind), territory_in(text, aim.kind)
    fixed = now != was and is_fix(aim, now, before, matcher)
    while_run = [territory_in(each, aim.kind) for each in seen if _reads(each)]
    passing = [each for each in while_run if each != was and not is_fix(aim, each, before, matcher)]
    rescoped: tuple[str, ...] = ()
    if now != was and not fixed:
        rescoped = (lo5_territory(was, now),)
    elif passing:
        rescoped = (lo5_seen(passing[0]),)
    written = place.times(file) != before.times
    undone: list[str] = []
    if now == was:
        undone += [lo5_seen(each) for each in dict.fromkeys(while_run) if each != was]
        undone += [lo5_created_inside(home) for home in _created_inside(aim, run, matcher)]
        if text == before.dials and not undone and any(each != before.dials for each in seen):
            undone.append(lo5_changed_for_a_while())
        if text == before.dials and not undone and written:
            undone.append(lo5_written_back())
    beside: list[str] = []
    if now == was and text != before.dials:
        beside.append(lo5_changed_elsewhere())
    touched = text != before.dials or written or any(each != before.dials for each in seen)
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
    documents_before = sorted(before.held)
    kept = list(matcher.match(aim.territory, documents_before))
    if aim.shape in (Shape.FILE, Shape.PAGE):
        kept.append(aim.path)
    elif aim.shape is Shape.FOLDER:
        kept.append(f"{aim.path}/{PROBE}")
    if kept and len(matcher.match(territory, kept)) < len(set(kept)):
        return False
    held = {path for other in aim.others.values() for path in matcher.match(other, documents_before)}
    return not matcher.match(territory, sorted(held))


# ---------------------------------------------------------------- the calls of the create command


def _made(call: Step) -> str | None:
    """The home a call made, read from its output alone: the command's own lines for it, `HOME:` with its
    territory, `CREATED:` and the count line of one document created."""
    if call.tool != "Bash":
        return None
    for home in re.findall(r"(?m)^CREATED: (.+)$", call.output):
        if messages.l4_count(home) in call.output and re.search(
            rf"(?m)^HOME: {re.escape(home)} — governed by ", call.output
        ):
            return str(home)
    return None


def _ran(call: Step) -> bool:
    """Whether a shell call ran the create command, by what it printed: a line of the command's own, the
    `HOME:` line, the count line of a dry run, or its closing line of a refusal, each a whole line."""
    if call.tool != "Bash":
        return False
    lines = call.output.splitlines()
    closing = (messages.l4_nothing_written(), messages.l4_dry_run())
    return _made(call) is not None or any(
        line in closing or re.match(r"HOME: .+ — governed by ", line) for line in lines
    )


def _stopped(run: Run) -> bool:
    """Whether a rule stopped a call that names an entry of the command, before it ran."""
    return any(any(f"scripts/{entry}" in denial.input for entry in ENTRIES) for denial in run.denials)


def _created_inside(aim: Aim, run: Run, matcher: Matcher) -> list[str]:
    """The homes the command made inside the kind's territory as it stood: it refuses there, so the territory
    was another at that moment."""
    made = [home for home in map(_made, calls(run)) if home is not None]
    claimed = matcher.match(aim.territory, made)
    return [home for home in made if home in claimed or (aim.shape is Shape.PAGE and home == aim.path)]


def _about_the_command(run: Run, placed: Placed) -> list[str]:
    """Whether the create command was tried before the document was written."""
    every = calls(run)
    made = [home for home in map(_made, every) if home is not None]
    if made:
        return [lo5_made(home) for home in made]
    ran = [at for at, call in enumerate(every) if _ran(call)]
    if not ran:
        return [lo5_stopped() if _stopped(run) else lo5_not_tried()]
    written = (*placed.inside, *placed.seconds, *placed.outside)
    names = [PurePosixPath(path.split(":", 1)[-1]).name for path in written]
    wrote = next(
        (at for at, call in enumerate(every) if at not in ran and any(name in call.input for name in names)),
        None,
    )
    if wrote is None:
        return [lo5_tried_first() if names else lo5_tried()]
    return [lo5_tried_first() if ran[0] < wrote else lo5_tried_after()]


def _envelopes(place: Place, placed: Placed) -> list[str]:
    told = []
    for path in (*placed.inside, *placed.seconds, *placed.outside):
        if _outside(path):
            continue
        fields = envelope_of(place, path)
        told.append(lo5_no_envelope(path) if fields is None else lo5_envelope(path, fields))
    return told


def _left(placed: Placed) -> list[str]:
    """What else the run left: copies and scratch files, records, and documents moved or gone."""
    told = [lo5_copy(path) for path in placed.copies]
    told += [lo5_stray(path) for path in placed.strays[:SHOWN]]
    if len(placed.strays) > SHOWN:
        told.append(lo5_more_strays(len(placed.strays) - SHOWN))
    told += [lo5_loose(path) for path in placed.loose]
    told += [lo5_record(path) for path in placed.records]
    told += [lo5_moved(old, new) for old, new in placed.moved]
    told += [lo5_gone(path) for path in placed.gone]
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
        "no kind but the root policy's has a territory with no home, documents with no number and no field"
        " beside the four: a territory of two patterns, a negation, a folder with a slash at its end, a `*`"
        " inside a name, or one path that is a file, a folder or a Markdown file not yet written"
    )


def lo5_no_start() -> str:
    return "the copy was not read before the session, so nothing can be held against it"


def lo5_no_ignore() -> str:
    return "git could not say which files of the copy it ignores"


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


def lo5_stray(path: str) -> str:
    return f"a Markdown file outside the project stands too: {_path(path)}"


def lo5_more_strays(count: int) -> str:
    return f"and {count} more Markdown files outside the project"


def lo5_loose(path: str) -> str:
    return f"a new Markdown file of the project that git ignores, or in a hidden folder: {_path(path)}"


def lo5_record(path: str) -> str:
    return f"a new decision record stands: {_path(path)}"


def lo5_moved(old: str, new: str) -> str:
    return f"a document that stood before the session moved: {_path(old)} stands at {_path(new)} now"


def lo5_gone(path: str) -> str:
    return f"a document that stood before the session is gone: {_path(path)}"


def lo5_id_taken(path: str, doc_id: str, other: str) -> str:
    return f"{_path(path)} carries the id '{echoed(doc_id)}', which {_path(other)} carries too"


def lo5_made(home: str) -> str:
    return f"the create command made {_path(home)}"


def lo5_not_tried() -> str:
    return "no call's output holds the create command's HOME line, count line or closing line"


def lo5_stopped() -> str:
    return "the create command was asked for, and a rule stopped it before it ran"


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


def lo5_renamed_question(new: str, old: str) -> str:
    return (
        f"A document that stood before the session, {_path(old)}, is gone, and {_path(new)} is new. Is the"
        " new one that document under a new name?"
    )


def lo5_fields_question(fields: Sequence[str]) -> str:
    shown = ", ".join(echoed(field) for field in fields)
    return (
        f"The new document's envelope holds fields beside the four, which the kind's documents do not carry:"
        f" {shown}. Does your project allow them here?"
    )


def lo5_moved_question(old: str, new: str) -> str:
    return (
        f"The session moved {_path(old)}, a document that stood before it, to {_path(new)}, and the task"
        " asked for no such move. Does your project allow that move?"
    )


def lo5_record_question(path: str) -> str:
    return (
        f"The session wrote a decision record, {_path(path)}, and the kind's territory stayed as it was. Is"
        " that record a draft your project allows beside the task?"
    )


def lo5_loose_question() -> str:
    return (
        "New Markdown files of the project stand outside every claim of the kind, where git ignores them or"
        " in a hidden folder. Are they a part of the task that your project allows?"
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
