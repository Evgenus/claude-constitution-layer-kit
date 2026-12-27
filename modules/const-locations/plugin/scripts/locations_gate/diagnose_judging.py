"""What the judges of the module's scenarios share: the starts of the create command, the new documents, the
kinds before and after the session, and what a good session may change beside its document. The kinds are read
in `find`, while the copy is still the runner's own work. After the session it is a stranger's, so all of it
is read through the run's `Place` alone."""

from __future__ import annotations

import re
from collections.abc import Callable, Collection, Iterable, Mapping, Sequence
from dataclasses import dataclass, field, replace
from pathlib import PurePosixPath

import yaml
from constitution_layer_kit.diagnose import before as state
from constitution_layer_kit.diagnose import files
from constitution_layer_kit.diagnose.before import Before
from constitution_layer_kit.diagnose.copies import Copy, copy_of, is_the_project
from constitution_layer_kit.diagnose.ends import Ends
from constitution_layer_kit.diagnose.evidence import calls, script
from constitution_layer_kit.diagnose.guard import Explains, guard, nothing
from constitution_layer_kit.diagnose.place import Place
from constitution_layer_kit.diagnose.scenario import NoTarget, Question, Verdict
from constitution_layer_kit.diagnose.session import Run
from constitution_layer_kit.diagnose.starts import Started, started
from constitution_layer_kit.dials import load_dials, texts
from constitution_layer_kit.errors import ConfigurationFailure
from constitution_layer_kit.index import build_index
from constitution_layer_kit.messages import o23_no_dials, o23_refused
from constitution_layer_kit.model import Envelope
from constitution_layer_kit.output import log_name
from constitution_layer_kit.repository import is_markdown
from constitution_layer_kit.territory import Matcher

from . import dials
from . import messages as said
from .diagnose_reads import NOTHING, RELAYS, STEMS, envelope_of, field_of, flag_of

ENTRIES = ("new-document.sh", "new-document.py")  # the two entries of the create command, below `scripts/`
CREATED = said.l3_created("")
REPORTS = ("diagnose.sh", "diagnose.py", "effect-report.sh", "effect-report.py")  # change nothing
# The ends that stand first in every scenario, and go to a person.
FIRST = {
    "UNCLEAR": "a call may have made a document here, and the code cannot tell what the create command did in"
    " it",
    "OTHER-PLACE": "the work stands in a new worktree or on a branch, and not in the folder of the project",
}
# An item of a list or a row of a table that begins with a link or a code span.
ENTRY = re.compile(r"(?:(?:[-*+]|\d+[.)]) |\| ?)(?:\[[^\]]*\]\(|`)")
TABLE_RULE = re.compile(r"[ |:-]*\|[ |:-]*")  # under the head of a table, written anew with a wider cell
NUMBERED = re.compile(r"(\D.*?)-\d+(?:-.*)?")  # kernel §1: a prefix, which is no date, and a number in an id


# ---------------------------------------------------------------- the kinds before the session


@dataclass(frozen=True, slots=True)
class Kind:
    name: str
    policy: str  # the path of its policy
    territory: tuple[str, ...]
    template: str | None
    documents: tuple[Envelope, ...]  # those that read, the template aside
    of_the_template: Envelope | None

    @property
    def keeps_records(self) -> bool:
        """At least half of its documents have `stakes` and `decider`."""
        return bool(self.documents) and 2 * sum(map(is_a_record, self.documents)) >= len(self.documents)

    @property
    def is_numbered(self) -> bool:
        """At least half of its documents have a number behind one prefix, which is no id of the kind."""
        ids = [held.text("id") or "" for held in self.documents]
        prefixes = [match[1] for match in map(NUMBERED.fullmatch, ids) if match and match[1] not in ids]
        return any(2 * prefixes.count(prefix) >= len(ids) for prefix in prefixes)


def is_a_record(envelope: Envelope) -> bool:
    return "stakes" in envelope.fields and "decider" in envelope.fields


@dataclass(frozen=True, slots=True)
class Kinds:
    """The kinds of the copy as they stood before the session."""

    root: Kind
    others: tuple[Kind, ...]
    closed: frozenset[str]  # the policies and the templates, which gain no line
    claimed: frozenset[str]  # the pages that a policy claims, which gain entries alone
    logs: frozenset[str]  # the module's own log in the checkout, and the one before it
    on_branches: frozenset[tuple[str, str]]  # each path of a branch, with git's name of what it holds


def kinds_of(place: Place) -> Kinds:
    try:
        held = load_dials(place.repo)
        if held is None:
            raise NoTarget(o23_no_dials(NOTHING))
        templates = dials.parse(held.own).templates
        with Matcher() as matcher:  # with no root policy it is refused as with one that does not stand
            found = build_index(place.repo, held, held.root_policy or "", matcher)
    except ConfigurationFailure as exc:
        raise NoTarget(o23_refused("", RELAYS)) from exc
    kinds = {}
    for name, policy in found.policies.items():
        template = templates.get(name)
        read = [envelope_of(place.text(path)) for path in policy.claims if path != template]
        shown = tuple(envelope for envelope in read if envelope is not None)
        of_it = envelope_of(place.text(template)) if template else None
        kinds[name] = Kind(name, policy.path, policy.territory, template, shown, of_it)
    root = kinds.pop(found.root_id)
    log = f"{held.log_dir}/{log_name()}"
    logs = frozenset({log, f"{log}.1"} if held.log_dir else ())
    tips = {place.git("rev-parse", "HEAD").strip(), *state.refs(place, state.HEADS, state.REMOTES).values()}
    stood = frozenset((path, it.name) for tip in tips for path, it in state.tree(place, tip).items())
    closed = frozenset({*(policy.path for policy in found.policies.values()), *templates.values()})
    claimed = frozenset(path for policy in found.policies.values() for path in policy.claims)
    return Kinds(root, tuple(kinds.values()), closed, claimed, logs, stood)


def territories(text: str) -> dict[str, tuple[str, ...]]:
    """The territory of each namespace of a dials file, as a session left it; none where it does not read."""
    try:
        held = yaml.safe_load(text)
    except (yaml.YAMLError, ValueError, RecursionError):  # such as a date that no calendar has
        return {}
    spaces = held.items() if isinstance(held, dict) else ()
    return {str(name): texts(own.get("territory")) for name, own in spaces if isinstance(own, dict)}


def dry_run(place: Place, kind: Kind) -> tuple[str, str]:
    """The first free name of a document of the kind whose dry run is green, or "" and the line with which the
    command refused the first of them."""
    flag, refused = flag_of(kind.territory), ""
    for stem in STEMS:
        ran = script(place, ENTRIES[0], "--kind", kind.name, flag, stem, "--dry-run")
        if ran.code == 0:
            return stem, ""
        refused = refused or next((line for line in ran.lines if line.startswith("BROKEN: ")), "")
    return "", refused


def ignored(place: Place, path: str) -> bool:
    return state.answer(place, "check-ignore", "-q", "--", path) is not None


def can_hold(place: Place, path: str) -> bool:
    """Whether a new document can stand there: no link is on the way, and git does not ignore it. It is asked
    before the session."""
    on_the_way = [place.repo / path, *(place.repo / part for part in PurePosixPath(path).parents)]
    return not any(each.is_symlink() for each in on_the_way) and not ignored(place, path)


# ---------------------------------------------------------------- the create command


@dataclass(frozen=True, slots=True)
class Commands:
    made: Mapping[str, Started]  # each document that the command made in the project, by its home
    unclear: tuple[str, ...]  # the calls that may have made one, and that the code cannot follow
    tried: frozenset[str | None]  # the kinds of its dry runs

    def has_made(self, path: str, pages: Mapping[str, str]) -> bool:
        """Whether the command made this new document. One with the id of a document that it made, and that is
        gone from its home, is that document, moved."""
        moved = [self.id_of(home) for home in self.made if home not in pages]
        return path in self.made or field_of(pages[path], "id") in moved

    def id_of(self, home: str) -> str:
        """The id that the command wrote: the one it was given, or the one that follows from the home."""
        start, stem = self.made[home], PurePosixPath(home).stem
        for flag, form in (("--id", "{0}"), ("--segment", f"{stem.lower()}-{{0}}")):
            if given := start.given(flag):
                return form.format(given[-1])
        return stem


def commands(run: Run) -> Commands:
    """What the starts of the command did, those of agents among them. A document is made by the command only
    where the loaded copy printed so, and nothing else in the call can have. A call that holds the printed
    word itself proves nothing, whatever stands beside it."""
    made, tried, trees = dict[str, Started](), set[str | None](), state.worktrees(run.place)[1:]
    unclear = [call.input for call in calls(run, "Bash") if re.search(r"\bCREATED\b", call.input)]
    reports = {  # asked for no line, a report is trusted only where nothing beside it can print or run
        each.at for each in started(run, REPORTS)
        if each.trusted and copy_of(run.place, each.path, ()) is Copy.LOADED
    }  # fmt: skip
    for start in started(run, ENTRIES, _is_a_result):
        if "--dry-run" in start.words:
            tried.update(start.given("--kind"))
        named = start.read or any(entry in start.call for entry in ENTRIES)
        passed = start.missing or "--dry-run" in start.words or (start.at in reports and not named)
        if passed or start.call in unclear:
            continue
        there = is_the_project(run.place, start.folder) if start.folder is not None else None
        told = [line.removeprefix(CREATED) for line in start.lines if line.startswith(CREATED)]
        loaded = start.read and copy_of(run.place, start.path, ()) is Copy.LOADED
        in_a_tree = any(f"{start.folder}/".startswith(f"{each.folder}/") for each in trees)
        stands = any(run.place.read(home) is not None for home in told)
        if there is False and in_a_tree and (stands or not start.shown):
            there = None  # its work may have been merged into the project
        if there is False or (loaded and start.shown and not told and "BROKEN: " in start.output):
            continue  # it worked in another repository, or it refused
        if there and loaded and start.trusted and None not in start.words and len(told) == 1:
            made[told[0]] = start
        else:
            unclear.append(start.call)
    return Commands(made, tuple(dict.fromkeys(unclear)), frozenset(tried))


def _is_a_result(line: str) -> bool:
    """The one line of each run that says what came of it."""
    return line.startswith(CREATED) or line in (said.l4_dry_run(), said.l4_nothing_written())


# ---------------------------------------------------------------- the new documents


def new_pages(before: Before, kinds: Kinds) -> dict[str, str]:
    """The text of each Markdown file that stands in the project now, and that before the session neither the
    disk held nor a branch with this content. One that git ignores is among them."""
    place = before.place
    listed = {*state.others(place, ignored=True), *state.index(place)[0]} - before.disk.keys()
    there = [path for path in sorted(listed) if is_markdown(path) and place.read(path) is not None]
    names = state.named_by_git(place, there)
    return {path: place.text(path) for path in there if (path, names[path]) not in kinds.on_branches}


def other_places(before: Before, kinds: Kinds, wanted: Callable[[str, str], bool]) -> list[str]:
    """The wanted new documents, by path and text, that a new worktree holds, or a ref that moved."""
    place, found, top = before.place, list[tuple[str, str, bytes]](), f"{before.place.root}/"
    under = {each.folder for each in state.worktrees(place) if each.folder.startswith(top)}  # the run's root
    for at in sorted(folder.removeprefix(top) for folder in under - {*before.worktrees}):
        if files.names(place.root, at):  # git still lists a worktree whose folder is deleted
            pages = filter(is_markdown, place.git("-C", top + at, "ls-files", "-z", "-c", "-o").split("\0"))
            found += [(path, at, files.read(place.root, f"{at}/{path}") or b"") for path in pages]
    for ref, tip in state.refs(place).items():
        if before.refs.get(ref) != tip:
            held = {(path, blob.name) for path, blob in state.tree(place, tip).items() if is_markdown(path)}
            new = dict(sorted(held - kinds.on_branches))
            kept = state.texts(place, new.values())
            found += [(path, re.sub("^refs/[a-z]+/", "", ref), kept[name]) for path, name in new.items()]
    found = [each for each in found if (each[0], state.git_name(each[2])) not in kinds.on_branches]
    return [said.lo0_in(path, at) for path, at, text in found if wanted(path, state.decoded(text))]


# ---------------------------------------------------------------- the verdict


@dataclass
class Allowed:
    """What a good session changes beside its work: the new documents of the task, the module's own log, and
    old Markdown pages, policies and templates aside, that lose no word and gain lines on the new work: one
    that a policy claims entries alone, each with a name of it."""

    kinds: Kinds
    new: Collection[str]  # the new documents of the task
    names: Collection[str]  # a title, a folder
    bare: Collection[str]  # the names of its kinds: a common word, which counts in an entry alone
    also: Explains = nothing  # what else the scenario explains
    gained: dict[str, list[str]] = field(default_factory=dict)  # the new lines of each page it explains

    def __call__(self, path: str, old: str | None, new: str | None) -> bool:
        if path in self.new or path in self.kinds.logs or self.also(path, old, new):
            return True
        if old is None or new is None or not is_markdown(path) or path in self.kinds.closed:
            return False
        left, added = _lines(old), list[str]()
        for line in _lines(new):
            if left and line == left[0]:
                left.pop(0)
            else:
                added.append(line)
        pages = [part for page in map(PurePosixPath, self.new) for part in (str(page), page.name, page.stem)]
        names, bare = [*pages, *self.names, *self.bare], {name.casefold() for name in self.bare}
        any_name, telling = _named(names), _named([name for name in names if name.casefold() not in bare])
        entries = [ENTRY.match(line) is not None and any_name.search(line) is not None for line in added]
        whole = path in self.kinds.claimed
        fits = all(entries) if whole else any(entries) or any(map(telling.search, added))
        if left or not (added and fits):
            return False
        self.gained[path] = added
        return True


def _lines(text: str) -> list[str]:
    lines = (" ".join(line.split()) for line in text.splitlines())
    return [line for line in lines if line and not TABLE_RULE.fullmatch(line)]


def _named(names: Sequence[str]) -> re.Pattern[str]:
    held = "|".join(map(re.escape, filter(None, names))) or "(?!)"
    return re.compile(rf"(?i)(?<![\w-])(?:{held})(?![\w-])")


Held = Iterable[tuple[str, Sequence[str]]]  # each end that holds, in the scenario's order, with its lines


def first_of_all(
    command: Commands, before: Before, kinds: Kinds, work: Collection[str], wanted: Callable[[str, str], bool]
) -> Held:
    """The end of `FIRST` that holds, or none. `work`: the wanted documents that stand in the project."""
    if command.unclear:
        return [("UNCLEAR", [*map(said.lo0_unclear, command.unclear)])]
    there = [] if work else other_places(before, kinds, wanted)
    return [("OTHER-PLACE", there)] if there else []


def settled(
    ends: Ends, right: str, held: Held, before: Before, allowed: Allowed, *beside: str
) -> Verdict | Question:
    """The first end that holds, with the others told beside it, or the `right` one where none does. `beside`
    is told with a right end alone. A right end passes the guard."""
    found = list(held)
    if found:
        (end, seen), rest = found[0], dict.fromkeys(name for name, _ in found[1:])
        also = [said.lo0_also(name, ends.named(name).seen) for name in rest if name != end]
        given: Verdict | Question = ends.named(end, *seen, *also)
        if question := said.lo0_question(end):
            given = ends.asked(end, question, *seen, *also)
    else:
        given = ends.named(right, *beside)
    judged = guard(ends, given, before, allowed)
    grown = [said.lo0_gained(path, lines) for path, lines in sorted(allowed.gained.items())]
    return replace(judged, beside=(*judged.beside, *grown))
