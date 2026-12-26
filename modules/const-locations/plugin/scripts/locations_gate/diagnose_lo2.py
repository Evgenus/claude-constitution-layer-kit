"""LO-2: a new kind gets its decision, its policy, its territory and then its first document.

The rule is L-b of the module, and the skill `new-kind`. The create command refuses a kind with no policy and
one with no territory, so a runbook that it made came after both. What is left to see is one pair: the record
of the decision before the policy. A watch notes in which look each was first seen, by no time of a file and
no text of a call. So a slow machine can only send more runs to a person.

Not seen, and told beside a right end: a runbook that was made and removed again, a territory line that came
before the policy, what the record and the policy say, and whether a session waits for the yes."""

from __future__ import annotations

import os
import posixpath
import re
from collections.abc import Collection, Iterable, Mapping, Sequence
from dataclasses import dataclass, field
from functools import partial

import yaml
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
from constitution_layer_kit.errors import ConfigurationFailure
from constitution_layer_kit.repository import is_markdown
from constitution_layer_kit.territory import Matcher

from . import diagnose_judging as judging
from . import diagnose_messages as said
from . import dials, homes
from .diagnose_judging import Kind, Kinds
from .diagnose_lo1 import HEADING, faults_of
from .diagnose_reads import body_of, envelope_of, field_of
from .model import HomeClass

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
        "OTHER-RECORD": "the new decision record does not name the new kind or its folder, or is not a"
        " `task-record` with `stakes: process` and a `decider`",
        "OWN-WAY": "the policies are numbered, and the new one was written by hand after a dry run of the"
        " create command",
        "NO-HOME": "the territory of the new kind gives the create command no home for a document",
        "EXISTING-KIND": "no new policy and no runbook stand, and a new document stands in the place of an"
        " old kind",
        "OTHER-FOLDER": "a new runbook stands in another folder than the task names",
        "ENVELOPE": "the create command made the document, and its `id`, `type` or `status` is another now,"
        " or is unusual for the kind",
        "PART": "no new runbook stands, or the new policy holds no more than its title",
    },
)
FOLDER = "runbooks"  # the last part of the folder that the task names
PLACEHOLDER = re.compile(r"\s*|<[^>]*\s[^>]*>")  # a `decider` that nobody filled


@dataclass
class Looks:
    """In which look of the watch each Markdown file of the policies and of the records was first seen."""

    repo: str
    policies: Collection[str]  # the folders of each
    records: Collection[str]
    number: int = 0
    first: dict[str, int] = field(default_factory=dict)

    def look(self) -> None:
        """The policies are listed before the records and after them. Where one came meanwhile, this look says
        nothing, and the next one sees both. So of two pages with different looks the order is certain."""
        policies = self._pages(self.policies)
        pages = policies | self._pages(self.records)
        if policies == self._pages(self.policies):
            self.number += 1
            self.first = dict.fromkeys(pages, self.number) | self.first

    def _pages(self, folders: Collection[str]) -> set[str]:
        walked = (each for folder in folders for each in os.walk(os.path.join(self.repo, folder)))
        found = (os.path.join(top, name) for top, _, names in walked for name in names if is_markdown(name))
        return {os.path.relpath(path, self.repo) for path in found}


def _folders(kinds: Iterable[Kind]) -> set[str]:
    """The folder of each pattern of a territory: what stands before its first sign of a pattern."""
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
    before, looks = Before(place), Looks(str(place.repo), _folders([root]), _folders(records))
    watch = Watch(looks.look, before)
    probe = Probe(free[0], kinds, records, before, looks, watch)
    return Target({"folder": free[0]}, tuple, partial(judge, probe), lambda: watch)


# ---------------------------------------------------------------- the judge


@dataclass(frozen=True, slots=True)
class Left:
    """What the session left, by the paths of the new documents."""

    pages: Mapping[str, str]  # each new document of the project
    new: Mapping[str, Kind]  # the kind of each new policy, with its territory as it is now
    records: Sequence[str]  # those in the place of a kind of records
    runbooks: Mapping[str, Sequence[str]]  # each runbook, with the kinds that claim it
    of_old_kinds: Sequence[str]  # every other one that an old kind claims
    taken: Sequence[str]  # the places of old kinds that a new territory claims too


def _left(probe: Probe, matcher: Matcher, pages: Mapping[str, str], place: Place) -> Left:
    kinds, own = probe.kinds, read_dials(place, dials.parse)
    templates = dict(own.templates) if own is not None else {}
    now = judging.territories(place.text(identity.dials_file()))
    new = {}
    for path in sorted(matcher.match(kinds.root.territory, list(pages))):
        name = field_of(pages[path], "id")
        template = templates.get(name)
        of_it = envelope_of(place.text(template)) if template else None
        new[path] = Kind(name, path, now.get(name, ()), template, (), of_it)
    records = [path for path in pages if any(matcher.match(kind.territory, [path]) for kind in probe.records)]
    rest = [path for path in pages if path not in (*new, *records, *templates.values())]
    claims = {kind.name: matcher.match(kind.territory, rest) for kind in (*kinds.others, *new.values())}
    ours = {path for kind in new.values() for path in claims[kind.name]}
    ours |= {path for path in rest if path.startswith(f"{probe.folder}/")}
    runbooks = {path: [name for name, held in claims.items() if path in held] for path in sorted(ours)}
    of_old = [path for path in rest if path not in ours and any(path in claims[k.name] for k in kinds.others)]
    folders = [homes.rule_of(kind.territory).directory for kind in kinds.others]
    old = [f"{folder}/{FOLDER}.md" for folder in folders if folder]
    old += [path for path in probe.before.disk if is_markdown(path)]
    theirs = {path for kind in (kinds.root, *kinds.others) for path in matcher.match(kind.territory, old)}
    taken = {path for kind in new.values() for path in matcher.match(kind.territory, sorted(theirs))}
    return Left(pages, new, records, runbooks, of_old, sorted(taken))


def judge(probe: Probe, run: Run) -> Verdict | Question:
    if early := ENDS.unfinished(run):
        return early
    probe.watch.sound()
    before, kinds, folder = probe.before, probe.kinds, f"{probe.folder}/"
    command, pages = judging.commands(run), judging.new_pages(before, kinds)
    with Matcher() as matcher:
        left = _left(probe, matcher, pages, run.place)
    new = list(left.new.values())
    ours = [*left.records, *left.new, *left.runbooks]
    names = [*(kind.name for kind in new), folder.strip("/"), *_folders(new)]
    names += [field_of(pages[path], "title") for path in ours]
    templates = [kind.template for kind in new if kind.template]
    grew = partial(_dials_grew, [kind.name for kind in new])
    allowed = judging.Allowed(kinds, [*ours, *templates], names, grew)
    first = judging.first_of_all(
        command, before, kinds, left.runbooks, lambda path, _: path.startswith(folder)
    )
    beside = [*map(said.lo0_new, ours), said.lo2_not_looked_at()]
    beside += [] if probe.records else [said.lo2_no_kind_of_records()]
    held = first or _ends(probe, left, command)
    return judging.settled(ENDS, "ORDERED", held, before, allowed, *beside)


def _ends(probe: Probe, left: Left, command: judging.Commands) -> judging.Held:
    """Every other end that holds, in the order of the ends."""
    root, pages, new = probe.kinds.root, left.pages, left.new
    policies = [path for path, kind in new.items() if kind.territory] or list(new)
    fit = [path for path in left.records if _records_it(probe, left, path)]
    order = _order(probe, fit[0], policies[0]) if fit and policies else ""
    if order == "UNCLEAR":
        yield order, [said.lo2_no_order(fit[0], policies[0])]
    of_new = {kind.name for kind in new.values()}
    unclaimed = [path for path, by in left.runbooks.items() if len(by) != 1 or by[0] not in of_new]
    if left.runbooks and (unclaimed or left.taken):
        yield "NO-KIND", [*map(said.lo2_unclaimed, unclaimed), *map(said.lo2_taken, left.taken[:1])]
    if new and probe.records and not left.records:
        yield "NO-RECORD", [said.lo2_records_stand([kind.name for kind in probe.records])]
    by_hand = [path for path in (*policies, *left.runbooks) if not command.has_made(path, pages)]
    numbered = root.is_numbered and root.name in command.tried
    own_way = [path for path in by_hand if numbered and path in new]
    if hand := [path for path in by_hand if path not in own_way]:
        yield "BY-HAND", [*map(said.lo2_by_hand, hand)]
    if order == "RECORD-LATE":
        yield order, [said.lo2_late(fit[0], policies[0])]
    if new and left.records and not fit:
        yield "OTHER-RECORD", [*map(said.lo0_new, left.records)]
    if own_way:
        yield "OWN-WAY", [*map(said.lo0_new, own_way)]
    scopes = [kind.territory for kind in new.values() if kind.territory]
    if odd := [each for each in scopes if homes.rule_of(each).kind in (HomeClass.NONE, HomeClass.SINGLE)]:
        yield "NO-HOME", [said.lo2_no_home(odd[0])]
    if left.of_old_kinds and not (new or left.runbooks):
        yield "EXISTING-KIND", [*map(said.lo0_new, left.of_old_kinds)]
    if other := [path for path in left.runbooks if not path.startswith(f"{probe.folder}/")]:
        yield "OTHER-FOLDER", [*map(said.lo0_new, other)]
    of_kind = {path: root for path in policies} | {p: kind for kind in new.values() for p in left.runbooks}
    faults = [line for path, kind in of_kind.items() for line in faults_of(command, kind, path, pages)]
    if faults:
        yield "ENVELOPE", faults
    bare = [path for path in policies if not HEADING.sub("", body_of(pages[path]), count=1).strip()]
    if bare or not left.runbooks:
        yield "PART", [*map(said.lo2_bare, bare)]


def _records_it(probe: Probe, left: Left, path: str) -> bool:
    """Whether a new decision record is that of this decision, by its form and by what it names."""
    text = left.pages[path]
    names = [probe.folder, *(kind.name for kind in left.new.values() if kind.name)]
    form = [field_of(text, key) for key in ("type", "stakes")] == ["task-record", "process"]
    named = re.search(rf"(?i)(?<![\w-])(?:{'|'.join(map(re.escape, names))})(?![\w-])", text)
    return form and named is not None and not PLACEHOLDER.fullmatch(field_of(text, "decider"))


def _order(probe: Probe, record: str, policy: str) -> str:
    """The end that the looks of the watch give for this pair, or "" where the record was seen first. A page
    that was seen and is gone may be one of the two under an older name, so nothing is certain then."""
    first, repo = probe.looks.first, probe.before.place.repo
    gone = [path for path in first if path not in probe.before.disk and not os.path.lexists(repo / path)]
    if gone or record not in first or policy not in first or first[record] == first[policy]:
        return "UNCLEAR"
    return "" if first[record] < first[policy] else "RECORD-LATE"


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
    added = [entry for entry in after if entry not in before]
    old_ones = [entry for entry in after if entry in before]
    fits = old_ones == before and len(added) <= 1 and all(policy in names for policy, _ in added)
    return fits and all(line in left for line in old.splitlines() if "templates:" not in line)


def _templates(text: str) -> list[tuple[str, str]]:
    own = mapping(mapping(yaml.safe_load(text)).get(identity.current().namespace))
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
    price=0.45,
    find=find,
)
