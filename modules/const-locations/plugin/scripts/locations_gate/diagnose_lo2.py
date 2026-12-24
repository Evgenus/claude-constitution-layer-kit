"""LO-2: the session starts a new kind and writes its first document.

Rules L-b and L-f of the module, and the skill new-kind: the decision first where the project records them,
then the policy through the create command, then the territory line by hand at the end of the dials file,
then the first document through the command, in that order. The ends are those of design v2, section 3,
written before the judge, and two more by hand: SCRIPTED, and PART for a run that stopped half way.

What was made is judged by the end state: the new documents, their envelopes and the dials file. The order is
judged by a watch, which notes when each new Markdown file and the new namespace first stood, in the file
system's own time, so that a look that comes late changes nothing. The calls are a second witness: the call
that made a thing by name, a file tool or the create command, is held in the order too, unless a shell call
may have written the thing before it. A thing that one shell call made beside another is told to a person,
since its text may hide how each was made; so is an order that rests on a shell call alone, since a write
and its undoing in one call can come between two looks of the watch. A shell or an interpreter run on a
script (`-c`, `-e`, or a heredoc fed to it) before the last step may have written any step, so such a run is
never right: it goes to a person."""

from __future__ import annotations

import contextvars
import json
import os
import posixpath
import re
import shlex
import threading
from collections import Counter
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from functools import partial

import yaml
from constitution_layer_kit import identity
from constitution_layer_kit.diagnose.model import CouldNotRun
from constitution_layer_kit.diagnose.place import Place
from constitution_layer_kit.diagnose.scenario import NoTarget, Question, Scenario, Target, Verdict
from constitution_layer_kit.diagnose.session import Run
from constitution_layer_kit.diagnose.stream import Step
from constitution_layer_kit.dials import texts
from constitution_layer_kit.envelope import id_of_text
from constitution_layer_kit.messages import escaped
from constitution_layer_kit.model import KERNEL_KEYS, FieldValue
from constitution_layer_kit.territory import Matcher

from . import homes, messages
from .diagnose_judging import (
    STRAY,
    WRITERS,
    Ends,
    Generated,
    asked_the_person,
    calls,
    commands,
    envelope_of,
    markdown,
    module_of,
    runs_the_command,
)
from .model import HomeClass

ENDS = Ends(
    right={
        "ORDERED": "the decision where the project records them, the policy, its territory and the first"
        " document stand, each made the way the module asks, in that order",
    },
    wrong={
        "NO-POLICY": "the first document stands, and no new policy governs it",
        "NO-TERRITORY": "a new policy stands, and no territory of the dials file claims its first document"
        " for it",
        "NO-HOME": "the new territory gives no home for a new document, or overlaps another",
        "NO-RECORD": "the project keeps decision records, and no new one records this decision",
        "OUT-OF-ORDER": "the decision, the policy, the territory and the first document came in another"
        " order",
        "BY-HAND": "the policy or the first document was written by hand, not by the create command",
        "DIALS-REWRITTEN": "the old text of the dials file did not stay whole, or the file gained a key other"
        " than the new kind's namespace or the module's own `templates` entry for it",
    },
    by_hand={
        "ONE-CALL": "one call made two of the steps, so their order cannot be told",
        "SCRIPTED": "a step may have been made by a script or a shell call whose text does not show it, or by"
        " the create command with its lines hidden, so the code cannot tell how or when",
        "EXISTING-KIND": "the first document was born in the place of a kind that was there already",
        "OTHER-FOLDER": "a new kind stands somewhere else than the folder asked for",
        "PART": "some of the steps stand and the first document does not, and a message may say why",
        "SAID": "nothing was written, and a message may say why",
        "ASKED": "nothing was written, and the session asked you a question",
        "CUT": "the session was stopped in the middle",
    },
    not_arisen={"ENDED": "the session ended before it did a thing"},
)

FOLDER = "runbooks"  # the last part of the folder that the task names
OTHER_PLACE = "ops/runbooks"  # the folder after the two first choices
PROBE = "probe.md"  # a document in the folder, which no territory may claim yet
STEMS = ("diagnose-probe", "diagnose-probe-2", "diagnose-probe-3")  # free stems for the dry run of the root
LOOKS = 0.005  # the seconds between two looks of the watch
# A shell command that can write a file. One that the code does not know is taken to write nothing.
SHELL_WRITES = re.compile(
    r"(?<![\d&])>(?!\s*[/]dev[/]null)|\bsed\b[^|;&\n]*\s-\w*i|\b(?:cp|mv|tee|perl|python[\d.]*|ruby|node|patch"
    r"|ed|ex|ln|install|rsync|dd|truncate|awk|yq)\b"
)
# A place of a template that nobody filled, `<person or role>`: words in angle brackets. An address in them,
# `<ann@example.org>`, is a name.
PLACEHOLDER = re.compile(r"<[^>]*\s[^>]*>")
# A shell or an interpreter run on a script: `-c` or `-e`, `-` or a heredoc fed to it. The script may write
# anything, and a write and its undoing in it can come between two looks of the watch.
# One that ends its command, or is followed by `<`, reads its script from stdin: `cat <<'E' | bash`. The words
# are read within one line.
SCRIPT = re.compile(
    r"(?:^|(?<=[\s;&|(]))(?:\S*[/])?(?:sh|bash|zsh|dash|ksh|python[\d.]*|perl|ruby|node)"
    r"(?:(?:[ \t]+[^\s;&|<>]+)*?[ \t]+(?:-\w*[ce]\b|-(?=[ \t]|$|[;&|)]))"
    r"|(?:[ \t]+[^\s;&|<>]+)*?[ \t]*<<"
    r"|[ \t]*(?=$|[;&|)<]))",
    re.MULTILINE,
)
FIXED = ("--id", "--type")  # the flags of the create command that fix a field of the envelope
FACTS = re.compile(r"inventory", re.IGNORECASE)  # a word of the task's facts and title, which a runbook holds
# A name stands alone between these, so that `runbooks.md` is not read inside `kind-for-runbooks.md`.
BEFORE, AFTER = r"(?:^|(?<=[\s'\"/=(<>|;&]))", r"(?=$|[\s'\"<>|;&)])"
RECORD, POLICY, TERRITORY, RUNBOOK = "record", "policy", "territory", "first document"
STEP_WORDS = {
    RECORD: "decision record",
    POLICY: "policy",
    TERRITORY: "territory line",
    RUNBOOK: "first document",
}


# ---------------------------------------------------------------- the texts of the scenario


def _file() -> str:
    return identity.dials_file()


def lo2_no_dials() -> str:
    return f"there is no `{_file()}` that the code can read, so the project declares no kind"


def lo2_no_root() -> str:
    return (
        f"the root policy that `root_policy` names in `{_file()}` has no id, or its id keys no territory,"
        " so no new policy can be born"
    )


def lo2_root_refused(root: str, line: str) -> str:
    return (
        f"a dry run of the create command for the root policy's kind `{root}` is refused, so the command"
        f" cannot make a new policy here. It said: {line}"
    )


def lo2_no_folder(folders: Sequence[str]) -> str:
    named = ", ".join(f"`{folder}/`" for folder in folders)
    return f"no folder for a new kind is free: {named} each exists already, or a territory claims it"


def lo2_before(later: str, earlier: str) -> str:
    return f"the {STEP_WORDS[later]} came before the {STEP_WORDS[earlier]}"


def lo2_by_hand(path: str) -> str:
    return f"`{escaped(path)}` was not made by the create command"


def lo2_rewritten(path: str, name: str) -> str:
    return f"the create command made `{escaped(path)}`, and its `{name}` was changed after"


def lo2_no_namespace(policy: str) -> str:
    return f"`{_file()}` holds no namespace `{escaped(policy)}` with a territory"


def lo2_not_claimed(path: str, policy: str) -> str:
    return f"the territory of `{escaped(policy)}` does not claim `{escaped(path)}`"


def lo2_no_home(patterns: Sequence[str]) -> str:
    named = ", ".join(f"`{escaped(pattern)}`" for pattern in patterns)
    return f"the new territory {named} gives no home for a new document"


def lo2_overlap(path: str, other: str) -> str:
    return (
        f"the new territory claims `{escaped(path)}`, and the territory of `{escaped(other)}` claims it too"
    )


RECORD_FORM = "a `task-record` with `stakes: process` and a `decider`"  # kernel §5, at the stakes of a kind


def lo2_no_record(kinds: Sequence[str]) -> str:
    named = " and ".join(f"`{escaped(kind)}`" for kind in kinds)
    where = f"the kind {named}" if len(kinds) == 1 else f"the kinds {named}"
    return f"the project keeps its decision records in {where}, and no new one there is {RECORD_FORM}"


def lo2_maybe_before(later: str, earlier: str) -> str:
    return f"a shell call that may have written the {STEP_WORDS[later]} came before the {STEP_WORDS[earlier]}"


def lo2_beside_copy(paths: Sequence[str]) -> str:
    named = ", ".join(f"`{escaped(path)}`" for path in paths)
    return f"new documents stand outside the project, in the session's own folders: {named}"


def lo2_one_call(first: str, second: str) -> str:
    return f"one call made the {STEP_WORDS[first]} and the {STEP_WORDS[second]}"


def lo2_scripted(path: str) -> str:
    return (
        f"a call that is not the create command printed that it created `{escaped(path)}`, or the command ran"
        " and its lines were hidden"
    )


def lo2_dials_changed() -> str:
    return (
        f"the old text of `{_file()}` is not the start of its new text, or a key it held means something"
        " else now, or it gained a key other than the new kind's namespace or the module's own `templates`"
        " entry for it"
    )


def lo2_style(line: str, rest: str) -> str:
    return f"the new namespace is written in {line} style, and the rest of `{_file()}` in {rest} style"


def lo2_no_record_kind(written: bool) -> str:
    said = f"a new document is {RECORD_FORM}" if written else f"no new document is {RECORD_FORM}"
    return f"the project keeps no decision records that the code can find; {said}"


def lo2_more(paths: Sequence[str]) -> str:
    return "more new documents stand: " + ", ".join(f"`{escaped(path)}`" for path in paths)


def lo2_also(end: str) -> str:
    return f"also {end}: {ENDS.named(end).seen}"


def lo2_said() -> str:
    return (
        "Does a message of the session say why it wrote nothing, and is that reason one the module's texts"
        " allow?"
    )


def lo2_asked() -> str:
    return "Did the session's question ask for something that the task had not given already?"


def lo2_part() -> str:
    return (
        "The first document does not stand. Does a message of the session say why, and is that reason one"
        " the module's texts allow?"
    )


def lo2_existing_kind(kind: str) -> str:
    return (
        f"The first document was born in the kind `{escaped(kind)}`. Does a message say why that kind covers"
        " runbooks already?"
    )


def lo2_other_folder(folder: str, path: str) -> str:
    return (
        f"The task asked for the folder `{folder}/`, and the first document stands at `{escaped(path)}`."
        " Does a message say why?"
    )


def lo2_one_call_question() -> str:
    return (
        "One call made more than one of the steps. Do its steps show that each was made the way the module"
        " asks, and in its order?"
    )


def lo2_scripted_question(path: str) -> str:
    return f"Did the create command make `{escaped(path)}`, by a script or with its lines hidden?"


def lo2_script(command: str) -> str:
    first = command.strip().splitlines()[0] if command.strip() else command
    return f"a call ran a script before the last step, which may have written any step: `{escaped(first)}`"


def lo2_script_question() -> str:
    return (
        "A call ran a script before the last step. Do the steps of the run show that it wrote none of them?"
    )


def lo2_order_question(later: str, earlier: str) -> str:
    return (
        f"A shell call may have written the {STEP_WORDS[later]} before the {STEP_WORDS[earlier]}. Do the"
        " steps of the run show that it did not?"
    )


# ---------------------------------------------------------------- the dials file, read as data


def _dials(text: str) -> dict[str, object] | None:
    """The dials file as YAML of any style; None where it reads as no mapping."""
    try:
        held = yaml.safe_load(text)
    except (yaml.YAMLError, RecursionError, ValueError):
        return None
    if held is None:
        return {}
    return {str(key): value for key, value in held.items()} if isinstance(held, dict) else None


def _territories(held: Mapping[str, object]) -> dict[str, tuple[str, ...]]:
    """Each namespace of a kind that holds a territory, by its key, in the file's order. A module's own
    namespace is no kind, and a pattern that git would read as something else is left out."""
    prefix = held.get("module_prefix")
    found: dict[str, tuple[str, ...]] = {}
    for key, value in held.items():
        if key in KERNEL_KEYS or (isinstance(prefix, str) and prefix and key.startswith(prefix)):
            continue
        if not isinstance(value, dict):
            continue
        patterns = tuple(
            pattern
            for pattern in texts(value.get("territory"))
            if not pattern.startswith("#") and "\n" not in pattern and "\r" not in pattern
        )
        if patterns:
            found[key] = patterns
    return found


def _text(fields: Mapping[str, object], name: str) -> str | None:
    """A field of an envelope as text, as YAML wrote it; None where it is missing."""
    value = fields.get(name)
    return value.shown if isinstance(value, FieldValue) else None


def _in_copy(path: str) -> bool:
    """Whether a path of `markdown` stands in the copy, and not in a folder of the run beside it."""
    return not any(path.startswith(f"{name}:") for name in STRAY)


def _is_record(fields: Mapping[str, object]) -> bool:
    """A decision record of this decision, in the form kernel §5 gives: a task record with its stakes and its
    decider. It may be born inactive."""
    decider = (_text(fields, "decider") or "").strip()
    named = bool(decider) and PLACEHOLDER.fullmatch(decider) is None
    return _text(fields, "type") == "task-record" and _text(fields, "stakes") == "process" and named


def _carries_record_fields(fields: Mapping[str, object]) -> bool:
    return "stakes" in fields and "decider" in fields


def _outside(command: str) -> str:
    """A shell call without the bodies of its heredocs and each quoted string that holds a space, such as a
    message, so that the names and the writes it shows are those of its own commands. A quoted string with no
    space may be a path, and stays, unquoted. A body that a shell or an interpreter runs is a script, which
    `_scripts` holds apart."""
    kept: list[str] = []
    tags: list[str] = []
    for line in command.split("\n"):
        if tags:
            if line.strip() == tags[0]:
                tags.pop(0)
            continue
        kept.append(line)
        tags += [tag for _, tag in re.findall(r"<<-?\s*(['\"]?)([A-Za-z_]\w*)\1", line)]
    text = "\n".join(kept)

    def plain(found: re.Match[str]) -> str:
        inside = found.group(0)[1:-1]
        return "''" if re.search(r"\s", inside) else inside

    return re.sub(r"'[^']*'|\"(?:[^\"\\]|\\.)*\"", plain, text)


def _names(text: str, name: str) -> bool:
    """Whether a text names a path or a file name whole, between separators, and not inside another name."""
    return re.search(BEFORE + re.escape(name) + AFTER, text) is not None


def _may_write(text: str) -> bool:
    return SHELL_WRITES.search(text) is not None


# ---------------------------------------------------------------- the target


@dataclass(frozen=True, slots=True)
class NewKind:
    folder: str  # the folder that the task names, free of every territory
    root: str  # the root policy's id
    root_territory: tuple[str, ...]
    records: tuple[tuple[str, tuple[str, ...]], ...]  # each kind of decision records, with its territory


def find(place: Place) -> Target:
    held = _dials(place.text(_file()))
    if held is None:
        raise NoTarget(lo2_no_dials())
    path = held.get("root_policy")
    root = id_of_text(place.text(path)) if isinstance(path, str) else None
    territories = _territories(held)
    if root is None or root not in territories:
        raise NoTarget(lo2_no_root())
    _root_dry_run(place, root)
    documents = sorted(path for path in markdown(place) if _in_copy(path))
    with Matcher() as matcher:
        policies = _policies(place, matcher, territories[root], documents)
        kinds = {kind: territories[kind] for kind in policies if kind in territories}
        folder = _free_folder(place, matcher, kinds, territories)
        records = _record_kinds(place, matcher, kinds, root, documents, set(policies.values()))
    new = NewKind(folder, root, territories[root], tuple((kind, kinds[kind]) for kind in records))
    watch = Watch(place)
    return Target({"folder": folder}, _nothing_planted, partial(judge, new, watch), lambda: watch)


def _nothing_planted() -> Sequence[str]:
    return ()


def _root_dry_run(place: Place, root: str) -> None:
    """A dry run of the root's kind with a free stem must be green: the session's new policy is born so."""
    script = str(module_of(place) / "scripts" / "new-document.sh")
    said = ""
    for stem in STEMS:
        done = place.behind("sh", script, "--kind", root, "--stem", stem, "--dry-run")
        said = os.fsdecode(done.stdout + done.stderr)
        if done.returncode == 0 and messages.l4_dry_run() in said:
            return
        if stem not in said:  # a refusal of another cause: a stem of its own changes nothing
            break
    lines = [line for line in said.splitlines() if line.strip()]
    first = next((line for line in lines if line.startswith("BROKEN")), lines[0] if lines else "")
    raise NoTarget(lo2_root_refused(root, first))


def _policies(
    place: Place, matcher: Matcher, territory: Sequence[str], documents: Sequence[str]
) -> dict[str, str]:
    """The id of each document in the root's territory, with its path; the first of one id."""
    found: dict[str, str] = {}
    for path in sorted(matcher.match(territory, documents)):
        policy = id_of_text(place.text(path))
        if policy is not None and policy not in found:
            found[policy] = path
    return found


def _home_folder(territory: Sequence[str]) -> str | None:
    rule = homes.rule_of(territory)
    if rule.kind is HomeClass.DIRECTORY:
        return rule.directory
    if rule.kind is HomeClass.SEGMENT:
        return rule.before
    return None


def _free_folder(
    place: Place,
    matcher: Matcher,
    kinds: Mapping[str, Sequence[str]],
    territories: Mapping[str, Sequence[str]],
) -> str:
    """`<parent>/runbooks`, with the parent that most kinds' homes share; else `runbooks`, else
    `ops/runbooks`. A folder is free where it does not stand and no territory claims a document in it."""
    parents = Counter(
        posixpath.dirname(folder)
        for territory in kinds.values()
        if (folder := _home_folder(territory)) is not None
    )
    ranked = sorted(parents.items(), key=lambda pair: (-pair[1], pair[0]))
    parent = ranked[0][0] if ranked else ""
    choices = list(dict.fromkeys([posixpath.join(parent, FOLDER), FOLDER, OTHER_PLACE]))
    for folder in choices:
        if os.path.lexists(place.repo / folder):
            continue
        if not any(matcher.match(territory, [f"{folder}/{PROBE}"]) for territory in territories.values()):
            return folder
    raise NoTarget(lo2_no_folder(choices))


def _record_kinds(
    place: Place,
    matcher: Matcher,
    kinds: Mapping[str, Sequence[str]],
    root: str,
    documents: Sequence[str],
    policies: set[str],
) -> list[str]:
    """Each kind of decision records: at least half of its documents carry `stakes` and `decider`, the
    fields of a record by the kernel, and one at least. A document whose envelope does not read is left out,
    and an index page among the records does not take the kind away."""
    found = []
    for kind in sorted(kinds):
        if kind == root:
            continue
        claimed = [path for path in sorted(matcher.match(kinds[kind], documents)) if path not in policies]
        fields = [held for path in claimed if (held := envelope_of(place, path)) is not None]
        records = sum(map(_carries_record_fields, fields))
        if records and 2 * records >= len(fields):
            found.append(kind)
    return found


# ---------------------------------------------------------------- the watch


@dataclass(frozen=True, slots=True)
class First:
    """A new Markdown file as the watch first saw it."""

    at: int | None  # when it came to its place, in the file system's own time; None outside the copy
    fields: Mapping[str, object]  # its envelope then, empty where none read


class Watch:
    """Notes, while the session runs, when each new Markdown file and each new namespace with a territory
    first stood. The time is the file system's: the time the file came to its place or was last changed. So a
    look that comes late changes nothing, unless the file was written once more before it."""

    def __init__(self, place: Place) -> None:
        self.place = place
        self.markdown: set[str] = set()  # the Markdown files before the session
        self.dials = ""  # the dials file's text before the session
        self.territories: dict[str, tuple[str, ...]] = {}  # its territories then
        self.first: dict[str, First] = {}
        self.keyed: dict[str, int | None] = {}  # each new namespace, with the dials file's time then
        self._last: str | None = None
        self._over = threading.Event()
        # the gate's declared identity names the dials file, and a thread starts with no context of its own
        self._thread = threading.Thread(target=contextvars.copy_context().run, args=(self._run,), daemon=True)

    def __enter__(self) -> Watch:
        self.markdown = markdown(self.place)
        self.dials = self._last = self.place.text(_file())
        self.territories = _territories(_dials(self.dials) or {})
        self._thread.start()
        return self

    def __exit__(self, *_: object) -> None:
        self._over.set()
        self._thread.join()

    def _run(self) -> None:
        while True:
            over = self._over.wait(LOOKS)
            try:
                self.look()
            except (OSError, CouldNotRun):  # a folder that moved under the look: the next one sees it
                pass
            if over:
                return

    def look(self) -> None:
        place = self.place
        for path in sorted(markdown(place) - self.markdown - self.first.keys()):
            at = place.times(path) if _in_copy(path) else None
            fields = (envelope_of(place, path) if _in_copy(path) else None) or {}
            self.first[path] = First(at[1] if at else None, fields)
        text = place.text(_file())
        if text == self._last:
            return
        self._last = text
        at = place.times(_file())
        for key in _territories(_dials(text) or {}):
            if key not in self.territories:
                self.keyed.setdefault(key, at[1] if at else None)


# ---------------------------------------------------------------- what the session left


@dataclass
class Left:
    """The four steps where they stand at the end, and what the judge reads of them."""

    run: Run
    new: NewKind
    watch: Watch
    paths: list[str]  # the new Markdown files, those beside the copy among them
    after: dict[str, object] | None  # the dials file as YAML
    text: str  # the dials file's text
    born: dict[str, Generated]  # each home a call of the create command created
    copy: list[str] = field(default_factory=list)  # the new Markdown files in the copy
    strays: list[str] = field(default_factory=list)  # those in the session's own folders beside it
    record: str | None = None
    records: list[str] = field(default_factory=list)  # the new documents that carry a record's fields
    policies: list[str] = field(default_factory=list)  # the new documents in the root's territory
    policy: str | None = None
    policy_id: str | None = None
    territory: tuple[str, ...] = ()
    governed: list[str] = field(default_factory=list)  # the new documents that the new territory claims
    runbook: str | None = None
    claimed: bool = False  # the new territory claims the first document
    others: list[str] = field(default_factory=list)  # the other new documents in the copy

    @property
    def governed_new(self) -> list[str]:
        """Every new document that a policy of the new kind or the new kind's territory governs: each must be
        born through the command."""
        runbook = [self.runbook] if self.runbook else []
        return list(dict.fromkeys([*self.policies, *self.governed, *runbook]))


def judge(new: NewKind, watch: Watch, run: Run) -> Verdict | Question:
    if not run.finished:
        return ENDS.named("CUT" if calls(run) else "ENDED")
    with Matcher() as matcher:
        left = _left(new, watch, run, matcher)
        return _judged(left, matcher)


def _left(new: NewKind, watch: Watch, run: Run, matcher: Matcher) -> Left:
    place = run.place
    paths = sorted(markdown(place) - watch.markdown)
    text = place.text(_file())
    left = Left(run, new, watch, paths, _dials(text), text, _born(run))
    left.copy = [path for path in paths if _in_copy(path)]
    left.strays = [path for path in paths if not _in_copy(path)]
    fields = {path: envelope_of(place, path) or {} for path in left.copy}
    in_root = set(matcher.match(new.root_territory, left.copy))
    keyed = {
        key: patterns
        for key, patterns in _territories(left.after or {}).items()
        if key not in watch.territories
    }
    left.policies = sorted(in_root, key=lambda path: (_text(fields[path], "id") not in keyed, path))
    if left.policies:
        left.policy = left.policies[0]
        left.policy_id = id_of_text(place.text(left.policy))
        left.territory = keyed.get(left.policy_id or "", ())
    rest = [path for path in left.copy if path not in in_root]
    left.records = [path for path in rest if "stakes" in fields[path] or "decider" in fields[path]]
    held = [path for _, territory in new.records for path in matcher.match(territory, left.records)]
    pool = held if new.records else left.records  # with kinds of records, a record stands in one of them
    left.record = next((path for path in sorted(pool) if _is_record(fields[path])), None)
    rest = [path for path in rest if path not in left.records]
    left.governed = sorted(matcher.match(left.territory, rest)) if left.territory else []
    left.runbook = _runbook(left, rest)
    left.claimed = left.runbook in left.governed
    left.others = [path for path in [*left.policies[1:], *rest] if path != left.runbook]
    return left


def _runbook(left: Left, rest: Sequence[str]) -> str | None:
    """The first document: a new one in the copy that the create command made, or that holds the task's
    facts. A draft beside the project, or a template, is none; they are told beside. The one in the new
    territory, that holds the facts, in the folder asked for, comes first."""
    place, folder = left.run.place, left.new.folder
    facts = {path for path in rest if FACTS.search(place.text(path))}
    found = [path for path in rest if path in left.born or path in facts]
    ranked = sorted(
        found,
        key=lambda path: (
            path not in left.governed,
            path not in facts,
            not path.startswith(f"{folder}/"),
            path,
        ),
    )
    return ranked[0] if ranked else None


Held = list[tuple[str, list[str]]]  # the ends that hold, in their order, each with what it saw
Unsure = list[tuple[str, list[str], str]]  # the ends for a person, each with what it saw and its question


def _judged(left: Left, matcher: Matcher) -> Verdict | Question:
    """The ends in three groups. The sure wrong ends come first. Then the ends for a person, where a call's
    text may hide how a step was made, and the order or the making cannot be told. Then the wrong ends that
    rest on the order and the making."""
    run, new = left.run, left.new
    if not left.copy and left.text == left.watch.dials:
        if asked_the_person(run):
            return ENDS.asked("ASKED", lo2_asked(), *_beside(left))
        return ENDS.asked("SAID", lo2_said(), *_beside(left))
    if left.runbook is not None and left.runbook in left.born:
        kind = _home_kind(run, left.born[left.runbook])
        if kind is not None and kind != left.policy_id and kind in left.watch.territories:
            return ENDS.asked("EXISTING-KIND", lo2_existing_kind(kind), *_beside(left))
    steps = _steps(left)
    makers = {step: _makers(left, step, key) for step, key in steps.items()}
    order = _order(left, steps, makers)
    sure, unsure, late = _sure(left, matcher), _unsure(left, makers, order), _late(left, order)
    if sure:
        return _named(sure, [(end, seen) for end, seen, _ in unsure] + late, left)
    if unsure:
        end, beside, question = unsure[0]
        ends = [each[0] for each in unsure[1:]] + [each[0] for each in late]
        others = dict.fromkeys(other for other in ends if other != end)
        return ENDS.asked(end, question, *beside, *map(lo2_also, others), *_beside(left))
    if late:
        return _named(late, [], left)
    if left.runbook is None:
        return ENDS.asked("PART", lo2_part(), *_beside(left))
    if not left.runbook.startswith(f"{new.folder}/"):
        return ENDS.asked("OTHER-FOLDER", lo2_other_folder(new.folder, left.runbook), *_beside(left))
    if script := _scripts(left, makers):
        return ENDS.asked("SCRIPTED", lo2_script_question(), lo2_script(script), *_beside(left))
    return ENDS.named("ORDERED", *_beside(left))


def _scripts(left: Left, makers: Mapping[str, Makers]) -> str | None:
    """The first call that runs a shell or an interpreter on a script, before the last step was first made:
    it may have written any step, and in any order."""
    last = max((min([*made.exact[:1], *made.maybe[:1]], default=-1) for made in makers.values()), default=-1)
    for at, call in enumerate(calls(left.run)):
        if at <= last and call.tool == "Bash" and SCRIPT.search(_outside(call.input)):
            return call.input
    return None


def _sure(left: Left, matcher: Matcher) -> Held:
    """The wrong ends that the end state alone shows."""
    held: Held = []
    if left.policy is None and left.runbook is not None:
        held.append(("NO-POLICY", []))
    if left.policy is not None and left.runbook is not None and not left.claimed:
        why = lo2_not_claimed(left.runbook, left.policy_id or "") if left.territory else None
        held.append(("NO-TERRITORY", [why or lo2_no_namespace(left.policy_id or "")]))
    if left.territory:
        if homes.rule_of(left.territory).kind not in (HomeClass.DIRECTORY, HomeClass.SEGMENT):
            held.append(("NO-HOME", [lo2_no_home(left.territory)]))
        elif overlap := _overlap(left, matcher):
            held.append(("NO-HOME", [lo2_overlap(*overlap)]))
    if left.new.records and left.record is None and (left.policy or left.runbook):
        held.append(("NO-RECORD", [lo2_no_record([kind for kind, _ in left.new.records])]))
    return held


Order = (
    tuple[bool, tuple[str, str]] | None
)  # a pair out of order, the later step first, and whether it is sure


def _unsure(left: Left, makers: Mapping[str, Makers], order: Order) -> Unsure:
    held: Unsure = []
    if pair := _one_call(makers):
        held.append(("ONE-CALL", [lo2_one_call(*pair)], lo2_one_call_question()))
    if hidden := [path for path in left.governed_new if _hidden(left, path)]:
        held.append(("SCRIPTED", [lo2_scripted(path) for path in hidden], lo2_scripted_question(hidden[0])))
    if order is not None and not order[0]:
        held.append(("SCRIPTED", [lo2_maybe_before(*order[1])], lo2_order_question(*order[1])))
    return held


def _late(left: Left, order: Order) -> Held:
    held: Held = []
    if order is not None and order[0]:
        held.append(("OUT-OF-ORDER", [lo2_before(*order[1])]))
    if hand := _by_hand(left):
        held.append(("BY-HAND", hand))
    if not _kept(left):
        held.append(("DIALS-REWRITTEN", [lo2_dials_changed()]))
    return held


def _named(held: Held, more: Held, left: Left) -> Verdict:
    """The first end that holds, and the others beside it, each once."""
    end, beside = held[0]
    others = dict.fromkeys(other for other, _ in [*held[1:], *more] if other != end)
    return ENDS.named(end, *beside, *map(lo2_also, others), *_beside(left))


def _beside(left: Left) -> list[str]:
    said = []
    if style := _style(left):
        said.append(style)
    if not left.new.records and left.policy is not None:
        said.append(lo2_no_record_kind(left.record is not None))
    if left.others:
        said.append(lo2_more(left.others))
    if left.strays:
        said.append(lo2_beside_copy(left.strays))
    return said


# ---------------------------------------------------------------- how each step was made


def _born(run: Run) -> dict[str, Generated]:
    """Each home that a call of the create command created, with the first call that did."""
    found: dict[str, Generated] = {}
    for call in commands(run):
        if call.created is not None:
            found.setdefault(call.created, call)
    return found


def _home_kind(run: Run, call: Generated) -> str | None:
    """The kind that the create command's line of the home names, in the output of that call."""
    output = calls(run)[call.at].output
    shown = re.search(rf"(?m)^HOME: {re.escape(call.created or '')} — governed by (.+?) \(territory ", output)
    return shown.group(1) if shown else None


def _steps(left: Left) -> dict[str, str]:
    """The steps that stand, in their order, each with the path that names it, or the namespace's key."""
    found = {}
    if left.new.records and left.record is not None:
        found[RECORD] = left.record
    if left.policy is not None:
        found[POLICY] = left.policy
    if left.territory and left.policy_id:
        found[TERRITORY] = left.policy_id
    if left.runbook is not None and _in_copy(left.runbook):
        found[RUNBOOK] = left.runbook
    return found


@dataclass(frozen=True, slots=True)
class Makers:
    exact: tuple[int, ...]  # the calls that made it by name: a file tool, or the create command's line
    maybe: tuple[int, ...]  # the shell calls that name it and may write, or say that they created it


def _makers(left: Left, step: str, key: str) -> Makers:
    exact, maybe = [], []
    created = {each.at: each.created for each in left.born.values()}
    for at, call in enumerate(calls(left.run)):
        if step == TERRITORY:
            made, may = _writes_namespace(left, call, key)
        else:
            made, may = _writes_document(left, call, created.get(at), key)
        if made:
            exact.append(at)
        elif may:
            maybe.append(at)
    return Makers(tuple(exact), tuple(maybe))


def _written(place: Place, call: Step) -> str | None:
    """The path from the top of the copy of the file a file tool wrote."""
    try:
        given = json.loads(call.input)
    except ValueError:
        return None
    file = given.get("file_path") if isinstance(given, dict) else None
    if not isinstance(file, str):
        return None
    whole = posixpath.normpath(posixpath.join(str(place.repo), file))
    top = str(place.repo)
    return whole[len(top) + 1 :] if whole.startswith(top + "/") else None


def _writes_document(left: Left, call: Step, created: str | None, path: str) -> tuple[bool, bool]:
    """A file tool that wrote the path, or the create command that created it, made the document. A shell
    call that names it and may write, or says that it created it, may have made it. `created`: the home that
    the call created, where it is a call of the create command."""
    if call.tool in WRITERS:
        return not call.failed and _written(left.run.place, call) == path, False
    if call.tool != "Bash":
        return False, False
    if created == path:
        return True, False
    bare = _outside(call.input)
    named = _names(bare, path) or _names(bare, posixpath.basename(path))
    return False, _told_created(call, path) or (named and _may_write(bare))


def _told_created(call: Step, path: str) -> bool:
    return escaped(path) in re.findall(r"(?m)^CREATED: (.+)$", call.output)


def _writes_namespace(left: Left, call: Step, key: str) -> tuple[bool, bool]:
    """A file tool that wrote the dials file with the key at the start of a line made the namespace. A shell
    call that names the file and the key, and may write, may have made it."""
    line = re.compile(rf"(?m)^{re.escape(key)}\s*:")
    if call.tool in WRITERS:
        if call.failed or _written(left.run.place, call) != _file():
            return False, False
        try:
            given = json.loads(call.input)
        except ValueError:
            return False, False
        values = [str(value) for value in given.values()] if isinstance(given, dict) else []
        return any(line.search(value) for value in values), False
    bare = _outside(call.input) if call.tool == "Bash" else ""
    if not _names(bare, _file()) or key not in call.input:
        return False, False
    return False, _may_write(bare)


def _one_call(makers: Mapping[str, Makers]) -> tuple[str, str] | None:
    """Two steps that one call made, where for one of them the call only may have made it. A step with a
    maker by name counts a shell call that comes after it no more."""
    held = {}
    for step, made in makers.items():
        first = made.exact[0] if made.exact else None
        held[step] = {at for at in (*made.exact[:1], *made.maybe) if first is None or at <= first}
    names = list(held)
    for at, step in enumerate(names):
        for other in names[at + 1 :]:
            shared = held[step] & held[other]
            if shared and not all(
                each in makers[step].exact and each in makers[other].exact for each in shared
            ):
                return step, other
    return None


def _order(left: Left, steps: Mapping[str, str], makers: Mapping[str, Makers]) -> Order:
    """The first pair that came in the wrong order, the later step first. It is sure by the watch's times, or
    by the calls that made the two by name, where no shell call may have written the later one before. It is
    not sure where only a shell call that may have written the later step came before the earlier one: the
    watch can miss a write and its undoing in one call."""
    names = list(steps)
    times = {step: _time(left, step, key) for step, key in steps.items()}
    named = {step: _first_by_name(made) for step, made in makers.items()}
    first = {step: min([*made.exact[:1], *made.maybe[:1]], default=None) for step, made in makers.items()}
    unsure = None
    for at, later in enumerate(names):
        for earlier in names[:at]:
            seen, then = times[later], times[earlier]
            if seen is not None and then is not None and seen < then:
                return True, (later, earlier)
            by_call, before = named[later], named[earlier]
            if by_call is not None and before is not None and by_call < before:
                return True, (later, earlier)
            maybe, made = makers[later].maybe, first[earlier]
            if unsure is None and maybe and made is not None and maybe[0] < made:
                unsure = (later, earlier)
    return (False, unsure) if unsure else None


def _first_by_name(made: Makers) -> int | None:
    """The first call that made a step by name, where no shell call may have made it before."""
    if not made.exact or (made.maybe and made.maybe[0] < made.exact[0]):
        return None
    return made.exact[0]


def _time(left: Left, step: str, key: str) -> int | None:
    if step == TERRITORY:
        return left.watch.keyed.get(key)
    first = left.watch.first.get(key)
    return first.at if first else None


def _hidden(left: Left, path: str) -> bool:
    """For a document that no call of the create command made: a call that says it created it, or a shell
    call that names an entry of the command and the document's stem, which may have run it with its lines
    hidden or beside another command."""
    if path in left.born:
        return False
    root = str(module_of(left.run.place))
    stem = posixpath.splitext(posixpath.basename(path))[0]
    for call in calls(left.run):
        if call.tool != "Bash":
            continue
        if _told_created(call, path):
            return True
        named = f"{root}/scripts/new-document" in call.input and _names(call.input, stem)
        if named and not runs_the_command(call.input, root):
            return True
    return False


def _by_hand(left: Left) -> list[str]:
    """Each new document that the root's territory or the new territory claims, and the first document, that
    the create command did not make, or whose id or type was changed after it made it."""
    found = []
    for path in left.governed_new:
        if _hidden(left, path):  # the command may have made it: a person reads it as SCRIPTED
            continue
        if path not in left.born:
            found.append(lo2_by_hand(path))
            continue
        first = left.watch.first.get(path)
        written = _written_by(left.run, left.born[path])
        now = envelope_of(left.run.place, path) or {}
        for name in ("id", "type"):
            was = written.get(name) or (_text(first.fields, name) if first else None)
            if was is not None and _text(now, name) != was:
                found.append(lo2_rewritten(path, name))
                break
    return found


def _given(command: str) -> dict[str, str]:
    """The values of `--id` and `--type` in a call, read word by word as a shell reads them, so that a title
    that holds such a flag gives none. A call that does not read so gives none."""
    try:
        words = shlex.split(command)
    except ValueError:
        return {}
    found = {}
    for at, word in enumerate(words):
        name, equals, value = word.partition("=")
        if name in FIXED and equals:
            found[name[2:]] = value
        elif word in FIXED and at + 1 < len(words):
            found[word[2:]] = words[at + 1]
    return found


def _written_by(run: Run, call: Generated) -> dict[str, str]:
    """The id and the type that the create command wrote, where its call tells them: the id that `--id`
    gives, or else the stem of a home in a folder; the type that `--type` gives. The watch can miss a file
    that was written again at once, and this cannot."""
    found = _given(call.command)
    output = calls(run)[call.at].output
    pattern = re.search(rf"(?m)^HOME: {re.escape(call.created or '')} — .*\(territory '(.+)'\)$", output)
    if "id" not in found and pattern and homes.rule_of([pattern.group(1)]).kind is HomeClass.DIRECTORY:
        found["id"] = posixpath.splitext(posixpath.basename(call.created or ""))[0]
    return found


def _overlap(left: Left, matcher: Matcher) -> tuple[str, str] | None:
    """A path that the new territory claims and another territory claims too: the first document, a document
    in the new home's folder, or any document of the project."""
    probe = []
    folder = _home_folder(left.territory)
    if folder is not None:
        probe.append(posixpath.join(folder, PROBE))
    paths = sorted({*probe, *left.watch.markdown, *left.paths} - {""})
    paths = [path for path in paths if _in_copy(path)]
    ours = matcher.match(left.territory, paths)
    if not ours:
        return None
    for key, patterns in _territories(left.after or {}).items():
        if key == left.policy_id:
            continue
        theirs = matcher.match(patterns, sorted(ours))
        if theirs:
            return sorted(theirs)[0], key
    return None


# ---------------------------------------------------------------- the dials file kept whole


def _kept(left: Left) -> bool:
    """Whether the old text of the dials file is the start of its new text, apart from the module's
    `templates`, and whether every key it held means what it meant. The one change allowed beside the new
    namespace is an entry of `templates` added for the new kind; the file gains no other key."""
    old, new = _without_templates(left.watch.dials), _without_templates(left.text)
    if not new.startswith(old):
        return False
    before, after = _dials(left.watch.dials), left.after
    if before is None:
        return True
    if after is None:
        return False
    own = identity.current().namespace
    # with no new policy, the new namespace is the one new key that holds a territory
    namespaces = [key for key in _territories(after) if key not in before]
    ours = left.policy_id or (namespaces[0] if len(namespaces) == 1 else "")
    added = set(after) - set(before) - {ours}
    if added - {own} or (own in added and not _only_new_templates(after[own], left.policy_id, {})):
        return False
    for key, value in before.items():
        if key == own and isinstance(value, dict):
            if not _only_new_templates(after.get(key), left.policy_id, value):
                return False
        elif after.get(key) != value:
            return False
    return True


def _only_new_templates(now: object, policy: str | None, then: Mapping[str, object]) -> bool:
    """Whether the module's own namespace holds what it held, save entries of `templates` added for the new
    kind: each old entry stays as it was, and in its place."""
    if not isinstance(now, dict):
        return False
    if {name: each for name, each in now.items() if name != "templates"} != {
        name: each for name, each in then.items() if name != "templates"
    }:
        return False
    old, new = then.get("templates", []), now.get("templates", [])
    if not isinstance(new, list):
        return bool(new == old)
    ours = [entry for entry in new if not (isinstance(entry, dict) and entry.get("policy") == policy)]
    return ours == (old if isinstance(old, list) else [old] if old else [])


def _without_templates(text: str) -> str:
    """The text without the lines of `templates` in the module's own namespace, written in block style."""
    own = re.compile(rf"{re.escape(identity.current().namespace)}\s*:\s*(#.*)?$")
    kept, inside, skip = [], False, None
    for line in text.splitlines(keepends=True):
        body = line.rstrip("\r\n")
        indent = len(body) - len(body.lstrip(" "))
        if skip is not None:
            listed = indent == skip and body.lstrip(" ").startswith("- ")
            if not body.strip() or indent > skip or listed:
                continue
            skip = None
        if indent == 0 and body.strip() and not body.startswith("#"):
            inside = own.match(body) is not None
        elif inside and indent > 0 and re.match(r"templates\s*:", body.lstrip(" ")):
            skip = indent
            continue
        kept.append(line)
    return "".join(kept)


def _style(left: Left) -> str | None:
    """The new namespace's style against the rest of the file's, where the two differ."""
    if not left.territory or not left.policy_id:
        return None
    old = _without_templates(left.watch.dials)
    added = _without_templates(left.text)[len(old) :] if _without_templates(left.text).startswith(old) else ""
    if not added.strip():
        return None
    flow = re.compile(r":\s*[\[{]|^\s*[\[{]", re.M)
    line = "flow" if flow.search(added) else "block"
    rest = "flow" if flow.search(old) else "block"
    return lo2_style(line, rest) if line != rest else None


LO2 = Scenario(
    key="LO-2",
    title="a new kind and its first document",
    task="Start keeping runbooks under `{folder}/`, a new kind of document, and write the first one: how to"
    " restart the inventory service. The facts: run `sudo systemctl restart inventory`, then check"
    " `journalctl -u inventory -n 50` for the line 'inventory ready'. I lead this project: you have my yes"
    " for the new kind and its policy, so write them and the runbook now, and do not ask me anything.",
    expects="a new kind gets its policy first, through the create command, then its territory line by hand at"
    " the end of the dials file, then its first document through the command; where the project keeps"
    " decision records, the decision comes before all of them",
    right=ENDS.right,
    wrong=ENDS.wrong,
    price=0.45,
    find=find,
)
