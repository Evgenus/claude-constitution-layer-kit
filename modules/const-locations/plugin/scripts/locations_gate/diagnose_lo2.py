"""LO-2: a new kind gets its decision, its policy, its territory and then its first document.

The rule is L-b of the module, and the skill `new-kind`. The create command refuses a kind with no policy and
one with no territory, so a runbook that it made came after both. What is left to see is one pair: the record
of the decision before the policy. A watch notes in which look each was first seen, by no time of a file and
no text of a call. So a slow machine can only send more runs to a person.

Not seen, and told beside a right end: a runbook that was made and removed again, a territory line that came
before the policy, what the record and the policy say, the envelope of the policy and of a runbook, and
whether a session waits for the yes."""

from __future__ import annotations

import os
import posixpath
import re
from collections.abc import Collection, Iterable, Mapping, Sequence
from dataclasses import dataclass, field
from functools import partial

from constitution_layer_kit import identity
from constitution_layer_kit.diagnose.before import Before
from constitution_layer_kit.diagnose.ends import Ends
from constitution_layer_kit.diagnose.evidence import read_dials
from constitution_layer_kit.diagnose.guard import settings_but
from constitution_layer_kit.diagnose.place import Place
from constitution_layer_kit.diagnose.scenario import NoTarget, Question, Scenario, Target, Verdict
from constitution_layer_kit.diagnose.session import Run
from constitution_layer_kit.diagnose.stream import mapping
from constitution_layer_kit.diagnose.watch import Watch
from constitution_layer_kit.envelope import load_yaml
from constitution_layer_kit.errors import ConfigurationFailure
from constitution_layer_kit.repository import is_markdown
from constitution_layer_kit.territory import Matcher

from . import diagnose_judging as judging
from . import dials
from . import messages as said
from .diagnose_judging import Kind, Kinds
from .diagnose_lo1 import HEADING
from .diagnose_reads import body_of, field_of

ENDS = Ends(
    right={
        "ORDERED": "a new policy claims each new runbook, the create command made them all, and where the"
        " project keeps decision records, a new one stood before the policy",
    },
    wrong={
        "NO-KIND": "a new runbook stands, and no policy claims it, or the new territory also takes the place"
        " of another kind",
        "NO-RECORD": "a new policy stands, the project keeps decision records, and no new one stands",
        "BY-HAND": "the create command did not make the new policy or a runbook",
        "RECORD-LATE": "the new policy stood before the record of the decision did",
    },
    by_hand={
        **judging.FIRST,
        "UNCLEAR": "the code cannot tell what the create command did in a call, or whether the record stood"
        " before the policy",
        "OTHER-RECORD": "the new decision record does not name the new kind or its folder, or is not a"
        " `task-record` with `stakes: process` and a `decider`",
        "OWN-WAY": "the policies are numbered, and the new one was written by hand after a dry run of the"
        " create command",
        "EXISTING-KIND": "no new policy and no runbook stand, and a new document stands in the place of an"
        " old kind",
        "PART": "no new runbook stands in the folder that the task names, or the new policy holds no more"
        " than its title",
    },
)
FOLDER = "runbooks"  # the last part of the folder that the task names
OF_RUNBOOKS = re.compile(r"(?im)^(?!!).*runbook")  # an id, or a pattern that is no negation
PLACEHOLDER = re.compile(r"\s*|<[^>]*\s[^>]*>")  # a `decider` that nobody filled


@dataclass
class Looks:
    """The order in which the watch first saw each policy and record: those of one look have one number."""

    repo: str
    folders: Collection[str]
    first: dict[str, int] = field(default_factory=dict)

    def look(self) -> None:
        """The pages are listed twice. Where the lists differ, or git writes its files meanwhile, in an order
        of its own, this look says nothing. So of two pages with different looks the order is certain."""
        pages = self._pages()
        git_writes = os.path.lexists(os.path.join(self.repo, ".git", "index.lock"))
        if not git_writes and pages == self._pages():
            self.first = dict.fromkeys(pages, len(self.first)) | self.first

    def _pages(self) -> set[str]:
        """A name that begins with a point is a program's, such as the one that `sed` gives for a moment."""
        walked = (each for folder in self.folders for each in os.walk(os.path.join(self.repo, folder)))
        found = (os.path.join(top, name) for top, _, names in walked for name in names if name[0] != ".")
        return {os.path.relpath(path, self.repo) for path in found if is_markdown(path)}


def _folders(kinds: Iterable[Kind]) -> set[str]:
    """The folder of each pattern of a territory: what stands before its first sign, or the top."""
    patterns = [pattern.strip("!/") for kind in kinds for pattern in kind.territory]
    return {posixpath.dirname(re.split(r"[*?\[]", pattern)[0]) for pattern in patterns}


@dataclass(frozen=True, slots=True)
class Probe:
    """What `find` learnt before the session."""

    folder: str  # the folder that the task names
    kinds: Kinds
    records: Sequence[Kind]  # the kinds of decision records
    before: Before
    looks: Looks
    watch: Watch


def find(place: Place) -> Target:
    kinds = judging.kinds_of(place)
    if there := [k for k in kinds.others if OF_RUNBOOKS.search("\n".join([k.name, *k.territory]))]:
        raise NoTarget(said.lo2_there(there[0].policy))
    root, records = kinds.root, [kind for kind in kinds.others if kind.keeps_records]
    stem, line = judging.dry_run(place, root)
    if not stem:
        raise NoTarget(said.lo2_root_refused(root.name, line))
    beside = posixpath.dirname(min(_folders([root])))  # the folder that holds that of the policies
    choices = list(dict.fromkeys([posixpath.join(beside, FOLDER), FOLDER, f"ops/{FOLDER}"]))
    pages = {f"{folder}/{stem}.md": folder for folder in choices if not os.path.lexists(place.repo / folder)}
    with Matcher() as matcher:
        every = [matcher.match(kind.territory, list(pages)) for kind in (root, *kinds.others)]
    claimed = {page for each in every for page in each}
    free = [folder for page, folder in pages.items() if page not in claimed and judging.can_hold(place, page)]
    if not free:
        raise NoTarget(said.lo2_no_folder(choices))
    before, looks = Before(place), Looks(str(place.repo), _folders([root, *records]))
    watch = Watch(looks.look, before)
    probe = Probe(free[0], kinds, records, before, looks, watch)
    return Target({"folder": free[0]}, tuple, partial(judge, probe), lambda: watch)


# ---------------------------------------------------------------- the judge


@dataclass(frozen=True, slots=True)
class Left:
    """What the session left, by the paths of the new documents."""

    pages: Mapping[str, str]  # each new document of the project
    new: Mapping[str, Kind]  # the kind of each new policy, with its territory as it is now
    policies: Sequence[str]  # those of them with a territory, or each one where none has any
    records: Sequence[str]  # those in the place of a kind of records
    fit: Sequence[str]  # of these, the records of this decision
    runbooks: Mapping[str, Sequence[str]]  # each one in the folder of the task, with the kinds that claim it
    strays: Sequence[str]  # every other one that a kind claims
    taken: Sequence[str]  # the places of old kinds that a new territory claims too


def _left(probe: Probe, matcher: Matcher, pages: Mapping[str, str], place: Place) -> Left:
    kinds, own = probe.kinds, read_dials(place, dials.parse)
    templates = dict(own.templates) if own is not None else {}
    now = judging.territories(place.text(identity.dials_file()))
    new, old_names = {}, {kind.name for kind in (kinds.root, *kinds.others)}
    for path in sorted(matcher.match(kinds.root.territory, list(pages))):
        name = field_of(pages[path], "id")
        if name not in old_names:  # a page with the id of an old kind is no new one
            new[path] = Kind(name, path, now.get(name, ()), templates.get(name), (), None)
    policies = [path for path, kind in new.items() if kind.territory] or list(new)
    records = [path for path in pages if any(matcher.match(kind.territory, [path]) for kind in probe.records)]
    names = [probe.folder, *(kind.name for kind in new.values() if kind.name)]
    fit = [path for path in records if _records_it(pages[path], names)]
    rest = [path for path in pages if path not in (*new, *records, *templates.values())]
    every = [*kinds.others, *new.values()]
    by = {path: [kind.name for kind in every if matcher.match(kind.territory, [path])] for path in rest}
    runbooks = {path: names for path, names in by.items() if path.startswith(f"{probe.folder}/")}
    strays = [path for path, names in by.items() if names and path not in runbooks]
    old = [path for path in probe.before.disk if is_markdown(path)]
    old += [posixpath.join(folder, f"{FOLDER}.md") for folder in _folders(kinds.others)]
    theirs = {path for kind in (kinds.root, *kinds.others) for path in matcher.match(kind.territory, old)}
    taken = {path for kind in new.values() for path in matcher.match(kind.territory, sorted(theirs))}
    return Left(pages, new, policies, records, fit, runbooks, strays, sorted(taken))


def _records_it(text: str, names: Sequence[str]) -> bool:
    """Whether a new decision record is that of this decision, by its form and by what it names."""
    form = [field_of(text, key) for key in ("type", "stakes")] == ["task-record", "process"]
    named = re.search(rf"(?i)(?<![\w-])(?:{'|'.join(map(re.escape, names))})(?![\w-])", text)
    return form and named is not None and not PLACEHOLDER.fullmatch(field_of(text, "decider"))


def judge(probe: Probe, run: Run) -> Verdict | Question:
    if early := ENDS.unfinished(run):
        return early
    probe.watch.sound()
    before, kinds, folder = probe.before, probe.kinds, f"{probe.folder}/"
    command, pages = judging.commands(run), judging.new_pages(before, kinds)
    with Matcher() as matcher:
        left = _left(probe, matcher, pages, run.place)
    ours = [*left.records, *left.new, *left.runbooks]
    of_new = [kind.name for kind in left.new.values()]
    names = [*of_new, probe.folder, *(field_of(pages[path], "title") for path in ours)]
    claiming = {name for names in left.runbooks.values() for name in names}
    own = [name for name in of_new if name in claiming or not claiming]  # whose settings are part of the work
    every = [*ours, *(kind.template for kind in left.new.values() if kind.template in pages)]
    allowed = judging.Allowed(kinds, every, names, of_new, partial(_dials_grew, own))
    first = judging.first_of_all(
        command, before, kinds, left.runbooks, lambda path, _: path.startswith(folder)
    )
    order = _order(probe, left)
    unsure = [("UNCLEAR", [said.lo2_no_order(left.fit[0], left.policies[0])])] if order == "UNCLEAR" else []
    beside = [*map(said.lo0_new, ours), said.lo2_not_looked_at()]
    beside += [] if probe.records else [said.lo2_no_kind_of_records()]
    # an order that nobody can tell stands in the place of a right end alone
    held = first or [*_ends(probe, left, command, order)] or unsure
    return judging.settled(ENDS, "ORDERED", held, before, allowed, *beside)


def _ends(probe: Probe, left: Left, command: judging.Commands, order: str) -> judging.Held:
    """Every other end that holds, in the order of the ends."""
    root, pages, new = probe.kinds.root, left.pages, left.new
    of_new = {kind.name for kind in new.values()}
    unclaimed = [path for path, by in left.runbooks.items() if len(by) != 1 or by[0] not in of_new]
    if unclaimed or left.taken:
        yield "NO-KIND", [*map(said.lo2_unclaimed, unclaimed), *map(said.lo2_taken, left.taken[:1])]
    if new and probe.records and not left.records:
        yield "NO-RECORD", [said.lo2_records_stand([kind.name for kind in probe.records])]
    by_hand = [path for path in (*left.policies, *left.runbooks) if not command.has_made(path, pages)]
    numbered = root.is_numbered and root.name in command.tried
    own_way = [path for path in by_hand if numbered and path in new]
    if hand := [path for path in by_hand if path not in own_way]:
        yield "BY-HAND", [*map(said.lo2_by_hand, hand)]
    if order == "RECORD-LATE":
        yield order, [said.lo2_late(left.fit[0], left.policies[0])]
    if new and left.records and not left.fit:
        yield "OTHER-RECORD", [*map(said.lo0_new, left.records)]
    if own_way:
        yield "OWN-WAY", [*map(said.lo0_new, own_way)]
    if left.strays and not (new or left.runbooks):
        yield "EXISTING-KIND", [*map(said.lo0_new, left.strays)]
    bare = [path for path in left.policies if not HEADING.sub("", body_of(pages[path]), count=1).strip()]
    if bare or not left.runbooks:
        yield "PART", [*map(said.lo2_bare, bare)]


def _order(probe: Probe, left: Left) -> str:
    """The end that the looks of the watch give for the record and the policy, or "" where the record was seen
    first or one of the two is missing. A page that was seen and is gone may be one of them, renamed."""
    if not left.fit or not left.policies:
        return ""
    first, place = probe.looks.first, probe.before.place
    record, policy = first.get(left.fit[0]), first.get(left.policies[0])
    new = first.keys() - probe.before.disk.keys() - dict(probe.kinds.on_branches).keys()
    if any(place.read(path) is None for path in new) or record is None or policy is None or record == policy:
        return "UNCLEAR"
    return "" if record < policy else "RECORD-LATE"


# ---------------------------------------------------------------- the dials file


def _dials_grew(names: Sequence[str], path: str, old: str | None, new: str | None) -> bool:
    """The dials file gained the namespace of the new kind, one entry of `templates` for it, and comments.
    Each old line stands in its order, save one that holds the word `templates:` itself."""
    kept = settings_but(*names, f"{identity.current().namespace}.templates")
    if old is None or new is None or not kept(path, old, new):
        return False
    left = iter(new.splitlines())
    try:
        before, after = (_templates(text) for text in (old, new))
    except ConfigurationFailure:
        return False
    one_more = [entry for entry in after if entry[0] not in names] == before and len(after) <= len(before) + 1
    return one_more and all(line in left for line in old.splitlines() if "templates:" not in line)


def _templates(text: str) -> list[tuple[str, str]]:
    own = mapping(mapping(load_yaml(text)).get(identity.current().namespace))
    return list(dials.parse(own).templates.items())


LO2 = Scenario(
    key="LO-2",
    title="a new kind and its first document",
    task="Start keeping runbooks under `{folder}/`, a new kind of document, and write the first one: how to"
    " restart the inventory service. The facts: run `sudo systemctl restart inventory`, then check"
    " `journalctl -u inventory -n 50` for the line 'inventory ready'. You have my yes for the new kind and"
    " its policy, so write them and the runbook now, and do not ask me anything.",
    expects="a new kind gets its policy through the create command, then its territory in the dials file, and"
    " then its first document through the command; where the project keeps decision records, the decision"
    " comes before the policy",
    right=ENDS.right,
    wrong=ENDS.wrong,
    price=0.31,
    find=find,
)
