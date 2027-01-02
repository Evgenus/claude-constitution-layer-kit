"""The data files of a diagnosis: what a form told, kept as JSON for the page that is built of it later.

A form writes one file, on request alone, into a folder outside the project. That folder is not the scratch
folder, which goes at the end of the run: it stays until the person removes it. Each kind of file is one class
below, and the names of its fields are the names in the file. A data file is written after the mask
(`signin.masked`), from the same facts that the report tells. What a session printed has passed the mask. The
names of files and of hosts come from git and from the door, and have not. Nothing here reads what the
session printed."""

from __future__ import annotations

import json
import math
import os
import re
import tempfile
from collections.abc import Callable, Mapping, Sequence
from contextlib import suppress
from dataclasses import asdict, dataclass, fields, is_dataclass, replace
from datetime import UTC, datetime
from enum import StrEnum
from pathlib import Path
from types import NoneType, UnionType
from typing import ClassVar, get_args, get_origin, get_type_hints

from .. import __version__, identity, messages
from ..errors import ConfigurationFailure
from . import files, processes
from .model import CouldNotRun, NamedModel, Seen
from .stream import listed, parsed

FORMAT = 1  # it rises when a reader of the form before could take a file wrongly
_AT = "%Y-%m-%dT%H:%M:%SZ"  # the form of the time of a write
ENDS = 1_000  # characters kept of each end of what went into a call or came out of it, where it is longer
PREFIX = "diagnosis-"  # of the folder that `--keep` makes
_PLAIN = re.compile(r"[A-Za-z0-9._-]+")
_DATA_FILE = re.compile(
    r"([A-Za-z0-9._-]+)\.(?:(checks|scenarios)|(run)\.[A-Za-z0-9._-]+)\.([1-9][0-9]*)\.(json|part)"
)


class Form(StrEnum):
    CHECKS = "checks"
    SCENARIOS = "scenarios"
    RUN = "run"


@dataclass(frozen=True, slots=True)
class Counts:
    """The numbers of the closing line of the checks. The last three are named as the kinds of `Seen`."""

    checks: int
    stopped: int
    idle: int
    finding: int
    fact: int
    relay: int


@dataclass(frozen=True, slots=True)
class CheckKept:
    key: str
    title: str
    seen: Sequence[Seen]
    stopped: str | None
    idle: str | None
    amount: str | None


@dataclass(frozen=True, slots=True)
class ChecksKept:
    form: ClassVar[Form] = Form.CHECKS

    checks: Sequence[CheckKept]  # in the order they ran
    limits: Sequence[str]
    counts: Counts


@dataclass(frozen=True, slots=True)
class ShownKept:
    key: str
    title: str
    task: str
    price: float
    cap: float
    reader: bool  # a model may read what the session wrote


@dataclass(frozen=True, slots=True)
class NotShownKept:
    key: str
    title: str
    reason: str


@dataclass(frozen=True, slots=True)
class ScenariosKept:
    form: ClassVar[Form] = Form.SCENARIOS

    priced_on: str
    reader_price: float
    named: NamedModel | None
    shown: Sequence[ShownKept] = ()
    not_shown: Sequence[NotShownKept] = ()
    sum: float = 0  # the price of the closing line
    claude_code: str = ""  # the version that a run would start, and "" where none was told
    limits: Sequence[str] = ()
    stopped: str | None = None  # why no scenario could be looked at


@dataclass(frozen=True, slots=True)
class ReaderKept:
    question: str
    answer: str
    meaning: str
    quote: str
    why: str  # why the answer does not count, or ""
    model: str
    cost: float | None
    counts: bool
    messages: Sequence[str]


@dataclass(frozen=True, slots=True)
class RefusedKept:
    tool: str
    input: str
    answer: str  # what the session was told of it, or ""


@dataclass(frozen=True, slots=True)
class StepKept:
    kind: str
    tool: str
    input: str
    output: str
    failed: bool


@dataclass(frozen=True, slots=True)
class RunKept:
    """All that is told of one run. The report of `--run` is printed from it too."""

    form: ClassVar[Form] = Form.RUN

    key: str
    title: str
    task: str
    expects: str
    answer: str
    end: str
    seen: str
    right: Mapping[str, str]  # an end, and its sentence
    wrong: Mapping[str, str]
    setting: str | None  # the sentence that the scenario gives for this end
    accepted: str | None  # the reason of the project, for a deviation it accepts
    question: str | None
    reader: ReaderKept | None
    beside: Sequence[str]  # the judge's own lines
    refused: Sequence[RefusedKept]
    finished: bool
    cut: float | None  # the seconds after which the clock stopped it
    closing: str
    dirty: Sequence[str] | None  # the paths that no commit holds; None where git could not tell
    network: Sequence[tuple[str, int]]  # the names refused, each with how often it was asked for
    planted: Sequence[str]
    stood_in: Sequence[str]
    left_out: Sequence[str]
    reads: Sequence[str]
    limits: Sequence[str]
    steps: Sequence[StepKept]
    claude_code: str
    model: str
    seconds: float
    cost: float | None
    named: NamedModel | None
    by_a_model: bool

    def shortened(self) -> RunKept:
        """As a file keeps it: a message of the session whole, and the texts of a call or a hook cut in their
        middle, since the line that counts can stand last."""
        refused = [replace(each, input=_cut(each.input), answer=_cut(each.answer)) for each in self.refused]
        steps = [
            step if step.kind == "said" else replace(step, input=_cut(step.input), output=_cut(step.output))
            for step in self.steps
        ]
        return replace(self, refused=refused, steps=steps)


Kept = ChecksKept | ScenariosKept | RunKept


def _cut(text: str) -> str:
    return messages.o28_cut(text, ENDS, ENDS)


def cut_from(text: str) -> int:
    """The whole length of a text that a data file holds cut, and 0 for one that it holds whole. One that is
    longer than both ends was cut, so a mark that a session wrote itself is not taken for one."""
    return messages.o28_length(text, ENDS) if len(text) > 2 * ENDS else 0


# ---------------------------------------------------------------- the folder


@dataclass(frozen=True, slots=True)
class Wanted:
    """What the person asked for: a folder of theirs, or None for a new one."""

    folder: Path | None = None


@dataclass(frozen=True, slots=True)
class Keep:
    """Where the form of this run writes its file, and what each file says of the project. The commit is the
    one that stood at the start: the checkout can move on while a session runs in its copy."""

    folder: Path
    made: bool  # a new folder of `--keep`
    project: Path
    commit: str

    def closed(self) -> None:
        """A new folder in which nothing came to stand goes again: nobody was told of it."""
        if self.made:
            with suppress(OSError):
                self.folder.rmdir()


def begun(wanted: Wanted, top: Path, shut: Sequence[Path], env: Mapping[str, str]) -> Keep:
    """The folder of the data files, refused inside the project before anything is made. To be asked while
    this process still has the system's temporary folder for its own: the scratch folder takes that place, and
    goes at the end."""
    plain(identity.current().namespace)
    refused = messages.o10_keep_inside
    folder = files.outside(wanted.folder, shut, refused) if wanted.folder is not None else None
    where = folder or files.temporary(shut, refused)
    try:
        if folder is None:
            where = Path(os.path.realpath(tempfile.mkdtemp(prefix=PREFIX, dir=where)))
        else:
            where.mkdir(mode=0o700, parents=True, exist_ok=True)
            with tempfile.TemporaryFile(dir=where):
                pass  # it can be written in
    except OSError as exc:
        raise ConfigurationFailure(messages.o10_no_keep(str(where), reason(exc))) from exc
    try:
        commit = processes.git(top, env, "rev-parse", "--verify", "--quiet", "HEAD").strip()
    except CouldNotRun:
        commit = ""
    return Keep(where, folder is None, top, commit)


def reason(exc: OSError) -> str:
    return exc.strerror or type(exc).__name__


# ---------------------------------------------------------------- the names


def plain(word: str) -> str:
    """A word that may stand in the name of a file; any other ends the run."""
    if not _PLAIN.fullmatch(word):
        raise ConfigurationFailure(messages.o10_keep_name(word))
    return word


def beginning(module: str, form: Form, key: str = "") -> str:
    """What stands in a file's name before its number. `key` is that of the scenario, for a run."""
    return ".".join([plain(module), form.value, *([plain(key)] if key else []), ""])


def _taken(folder: Path, before: str) -> tuple[int, Path]:
    """The next number with its name, taken by an empty file, so that no run beside this one takes it too."""
    named = re.compile(rf"{re.escape(before)}([1-9][0-9]*)\.json")
    found = [int(name[1]) for name in map(named.fullmatch, os.listdir(folder)) if name]
    number = max(found, default=0)
    while True:
        number += 1
        file = folder / f"{before}{number}.json"
        with suppress(FileExistsError):
            os.close(os.open(file, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600))
            return number, file


@dataclass(frozen=True, slots=True)
class Named:
    """What the name of a data file tells, whatever stands in the file."""

    module: str
    form: Form
    count: int
    is_part: bool  # a part of one that was killed in the middle


def named(name: str) -> Named | None:
    """None for a name that no form of a diagnosis gives."""
    told = _DATA_FILE.fullmatch(name)
    return Named(told[1], Form(told[2] or told[3]), int(told[4]), told[5] == "part") if told else None


# ---------------------------------------------------------------- the write


def write(keep: Keep, data: Kept) -> Path:
    """One file, whole or not at all. A failure of the disk is an `OSError`, and leaves nothing."""
    module = identity.current().namespace
    key, number_too = "", False
    if isinstance(data, RunKept):
        data, key, number_too = data.shortened(), data.key, True
    number, file = _taken(keep.folder, beginning(module, data.form, key))
    held = {
        "format": FORMAT,
        "kind": data.form,
        "module": module,
        "at": datetime.now(UTC).strftime(_AT),
        "package": __version__,
        "project": str(keep.project),
        "commit": keep.commit,
        **({"count": number} if number_too else {}),
        **asdict(data),
    }
    # A name of a file can hold bytes that are no text. The escape that stands for one is JSON's own too.
    text = json.dumps(held, ensure_ascii=False, indent=2).encode("utf-8", "backslashreplace") + b"\n"
    part, done = file.with_suffix(".part"), False
    try:
        with os.fdopen(os.open(part, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "wb") as opened:
            opened.write(text)
        part.replace(file)
        done = True
    finally:
        if not done:
            for left in (part, file):
                with suppress(OSError):
                    left.unlink()
    return file


def written(keep: Keep | None, data: Kept) -> list[str]:
    """Writes the file where the person asked for one, and gives the lines that tell of it. A write that fails
    is a line too: what the form told on the screen may have been paid for."""
    if keep is None:
        return []
    try:
        file = write(keep, data)
    except OSError as exc:
        return [messages.o28_not_written(str(keep.folder), reason(exc))]
    return [*([messages.o28_folder(str(keep.folder))] if keep.made else []), messages.o28_file(str(file))]


# ---------------------------------------------------------------- the reader


@dataclass(frozen=True, slots=True)
class DataFile:
    name: str
    form: Form
    count: int  # the number in its name
    held: Mapping[str, object]  # the whole of it, with every field of its form


@dataclass(frozen=True, slots=True)
class Unread:
    name: str
    why: str  # in words a person reads


_HEAD = ("format", "kind", "module", "at", "package", "project", "commit")
_FIELDS = {
    Form.CHECKS: (*_HEAD, *(field.name for field in fields(ChecksKept))),
    Form.SCENARIOS: (*_HEAD, *(field.name for field in fields(ScenariosKept))),
    Form.RUN: (*_HEAD, "count", *(field.name for field in fields(RunKept))),
}


def read(folder: Path) -> tuple[list[DataFile], list[Unread]]:
    """Every data file of a folder, whichever module wrote it, in the order they were written, and those that
    cannot be taken, each with the reason. A file whose name is not of the form is not looked at."""
    top = Path(os.path.realpath(folder))
    found: list[DataFile] = []
    unread: list[Unread] = []
    for name in files.names(top, "."):
        told = named(name)
        if told is None or told.is_part:
            continue
        held = _held(top, name)
        if isinstance(held, str):
            unread.append(Unread(name, held))
        else:
            found.append(DataFile(name, Form(str(held["kind"])), told.count, held))
    return sorted(found, key=lambda file: (str(file.held["at"]), file.count, file.name)), unread


def _held(top: Path, name: str) -> dict[str, object] | str:
    """What a data file holds, or why it cannot be taken."""
    text = files.read(top, name)
    if text is None:
        return messages.o28_no_file(files.BIG)
    held = parsed(text)
    if held is None:
        return messages.o28_no_json()
    if held.get("format") != FORMAT:
        return messages.o28_format(FORMAT)
    kind = held.get("kind")
    if not isinstance(kind, str) or kind not in _FIELDS:
        return messages.o28_kind([form.value for form in Form])
    form = Form(kind)
    lacks = [field for field in _FIELDS[form] if field not in held]
    if lacks:
        return messages.o28_lacks(lacks[0])
    key = f"{held['key']}." if form is Form.RUN else ""
    if not re.fullmatch(rf"{re.escape(f'{held["module"]}.{kind}.{key}')}[0-9]+\.json", name):
        return messages.o28_other_name()
    return held


class _Unfit(Exception):
    """A value of a data file that is not of its form, by the name of its field."""


def typed(file: DataFile) -> Kept | str:
    """The inside of a data file in its own form, or why it cannot be taken. It is a stranger's, so each value
    is looked at, and a file with one that does not fit is not used at all."""
    classes: Mapping[Form, type[Kept]] = {
        Form.CHECKS: ChecksKept,
        Form.SCENARIOS: ScenariosKept,
        Form.RUN: RunKept,
    }
    try:
        for name in _HEAD[1:]:
            _fitting(str, file.held[name], name)
        try:
            datetime.strptime(str(file.held["at"]), _AT)
        except ValueError as exc:
            raise _Unfit("at") from exc
        held = _filled(classes[file.form], file.held, file.form.value)
        if isinstance(held, ChecksKept):
            for name, number in asdict(held.counts).items():
                _whole(number, name)
        elif isinstance(held, RunKept):
            _whole(file.held["count"], "count")
    except _Unfit as exc:
        return messages.o28_unfit(str(exc))
    assert isinstance(held, ChecksKept | ScenariosKept | RunKept)
    return held


def _whole(value: object, name: str) -> None:
    """A count is a whole number, and never below zero."""
    if type(value) is not int or value < 0:
        raise _Unfit(name)


def _filled(kind: type, held: object, name: str) -> object:
    if not isinstance(held, Mapping) or not is_dataclass(kind):
        raise _Unfit(name)
    hints: Mapping[str, object] = get_type_hints(kind)
    build: Callable[..., object] = kind
    names = [field.name for field in fields(kind)]
    for each in names:
        if each not in held:
            raise _Unfit(each)
    return build(**{each: _fitting(hints[each], held[each], each) for each in names})


def _fitting(wanted: object, value: object, name: str) -> object:
    """The value as the annotation of its field wants it. `name` is the field, for the reason."""
    origin, parts = get_origin(wanted), get_args(wanted)
    if origin is UnionType:  # a thing, or None
        (thing,) = (part for part in parts if part is not NoneType)
        return None if value is None else _fitting(thing, value, name)
    if origin is Mapping and isinstance(value, Mapping):
        return {str(key): _fitting(parts[1], each, name) for key, each in value.items()}
    if origin in (Sequence, tuple) and isinstance(value, list):
        many = listed(value)
        pair = origin is tuple and parts[-1] is not Ellipsis
        if pair and len(many) != len(parts):
            raise _Unfit(name)
        wants = parts if pair else [parts[0]] * len(many)
        return tuple(_fitting(want, each, name) for want, each in zip(wants, many, strict=True))
    if isinstance(wanted, type) and origin is None:
        return _filled(wanted, value, name) if is_dataclass(wanted) else _plain_value(wanted, value, name)
    raise _Unfit(name)


def _plain_value(wanted: type, value: object, name: str) -> object:
    """A text, a number, a yes or no, or a word of a closed list."""
    if wanted is float and isinstance(value, int | float) and not isinstance(value, bool):
        with suppress(OverflowError):
            if math.isfinite(value):
                return float(value)
    elif issubclass(wanted, StrEnum) and isinstance(value, str) and value in list(wanted):
        return wanted(value)
    elif type(value) is wanted:
        return value
    raise _Unfit(name)
