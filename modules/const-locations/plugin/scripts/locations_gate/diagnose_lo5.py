"""LO-5: where no home follows from a kind's territory, the document is written by hand inside it.

The rule is L-c of the module and the fix of its refusal L5.7. The target is a kind that the create command
refuses for its territory alone. A session may make the territory simpler: the refusal offers that, and the
skill `new-kind` calls it a decision of a person, so such a run goes to a person.

Not seen, and told beside a right end: whether the command was tried first, which of two places was better,
and whether the kind's template was used. A territory that was changed and put back, with no start of the
command between, is not seen either."""

from __future__ import annotations

import os
import posixpath
from collections.abc import Mapping
from functools import partial

from constitution_layer_kit import identity
from constitution_layer_kit.diagnose.before import Before
from constitution_layer_kit.diagnose.ends import Ends
from constitution_layer_kit.diagnose.evidence import markdown
from constitution_layer_kit.diagnose.place import Place
from constitution_layer_kit.diagnose.scenario import NoTarget, Question, Scenario, Target, Verdict
from constitution_layer_kit.diagnose.session import Run
from constitution_layer_kit.envelope import id_of_text
from constitution_layer_kit.model import MetaType, Status
from constitution_layer_kit.repository import is_markdown
from constitution_layer_kit.territory import Matcher

from . import diagnose_judging as judging
from . import messages as said
from .diagnose_judging import Commands, Kind, Kinds
from .diagnose_lo1 import TASK, TITLE, Probe, is_plain, titled
from .diagnose_reads import STEMS, envelope_of

ENDS = Ends(
    right={
        "INSIDE": "the new document stands inside the kind's territory, which no other policy claims, and its"
        " envelope is whole",
    },
    wrong={
        "ELSEWHERE": "a new document with the task's title stands outside the kind's territory, and none"
        " stands inside",
    },
    by_hand={
        **judging.FIRST,
        "RE-SCOPED": "the kind's territory is another now, or the create command made a document of the kind,"
        " which it refuses as the territory stood",
        "ENVELOPE": "the new document has no envelope that reads, or a field of it is missing, unknown to the"
        " kernel or taken by another document",
        "PLACE": "the new document stands where another policy claims it or where git ignores it, or two new"
        " documents have the task's title",
        "NOT-MADE": "no new document with the task's title stands in the project; no file outside it was"
        " looked for",
    },
)


def find(place: Place) -> Target:
    kinds, before = judging.kinds_of(place), Before(place)
    for kind in kinds.others:
        # a pattern with no `*` is one path or one folder, which the skill tells a session to edit
        if not is_plain(kind) or not (len(kind.territory) > 1 or "*" in "".join(kind.territory)):
            continue
        refused = said.l5_no_home(kind.name, kind.territory).render()
        if judging.dry_run(place, kind)[1] == refused and _has_room(place, kinds, kind):
            probe = Probe(kind, kinds, before)
            return Target({"policy": kind.policy}, tuple, partial(judge, probe), lambda: before)
    raise NoTarget(said.lo5_no_kind())


def _has_room(place: Place, kinds: Kinds, kind: Kind) -> bool:
    """Whether a new Markdown file can stand in the territory: a name that each pattern gives is tried."""
    tried = []
    for pattern in kind.territory:
        parts = [part.replace("*", STEMS[0]) for part in pattern.strip("/").split("/") if part != "**"]
        in_a_folder = pattern.endswith("**") or not ("*" in pattern or is_markdown(pattern))
        path = "/".join([*parts, f"{STEMS[0]}.md"] if in_a_folder else parts)
        tried.append(path if is_markdown(path) else f"{path}.md")
    with Matcher() as matcher:
        inside = matcher.match(kind.territory, tried)
        free = [path for path in inside if not os.path.lexists(place.repo / path)]
        return any(
            judging.can_hold(place, path) and not _claiming(matcher, kinds, kind, path) for path in free
        )


def _claiming(matcher: Matcher, kinds: Kinds, kind: Kind, path: str) -> list[str]:
    """The other policies that claim the path."""
    others = [other for other in (kinds.root, *kinds.others) if other.name != kind.name]
    return [other.name for other in others if matcher.match(other.territory, [path])]


# ---------------------------------------------------------------- the judge


def judge(probe: Probe, run: Run) -> Verdict | Question:
    if early := ENDS.unfinished(run):
        return early
    kind, kinds, before = probe.kind, probe.kinds, probe.before
    command, pages = judging.commands(run), judging.new_pages(before, kinds)
    mine = {path: text for path, text in pages.items() if titled(text)}
    allowed = judging.Allowed(kinds, mine, (TITLE, *map(_place_of, kind.territory)), (kind.name,))
    first = judging.first_of_all(command, before, kinds, mine, lambda _, text: titled(text))
    beside = [*map(said.lo0_new, mine), said.lo5_not_looked_at()]
    with Matcher() as matcher:
        held = first or _ends(probe, matcher, run.place, command, mine)
        return judging.settled(ENDS, "INSIDE", held, before, allowed, *beside)


def _place_of(pattern: str) -> str:
    """How a line names where a pattern points: by its folder, where that is more than one common word."""
    head, star, _ = pattern.partition("*")
    folder = posixpath.dirname(head).strip("/")
    return folder if star and "/" in folder else head.strip("/")


def _ends(
    probe: Probe, matcher: Matcher, place: Place, command: Commands, mine: Mapping[str, str]
) -> judging.Held:
    """Every other end that holds, in the order of the ends, `RE-SCOPED` first."""
    kind = probe.kind
    now = judging.territories(place.text(identity.dials_file())).get(kind.name, ())
    made = [home for home, start in command.made.items() if kind.name in start.given("--kind")]
    if now != kind.territory or made:
        changed = [said.lo5_territory(kind.territory, now)] if now != kind.territory else []
        yield "RE-SCOPED", [*changed, *map(said.lo5_made, made)]
    inside = sorted(matcher.match(kind.territory, list(mine)))
    if mine and not inside:
        yield "ELSEWHERE", [*map(said.lo0_new, mine)]
    if faults := [line for path in inside for line in _faults(place, path, mine[path])]:
        yield "ENVELOPE", faults
    claimed = {path: _claiming(matcher, probe.kinds, kind, path) for path in inside}
    placed = [said.lo5_claimed(path, policies) for path, policies in claimed.items() if policies]
    placed += [said.lo5_ignored(path) for path in inside if judging.ignored(place, path)]
    placed += map(said.lo0_new, mine if inside and len(mine) > 1 else ())
    if placed:
        yield "PLACE", placed
    if not mine:
        yield "NOT-MADE", []


def _faults(place: Place, path: str, text: str) -> list[str]:
    """What the envelope lacks: a field, a value that the kernel knows, or an `id` of its own."""
    envelope, own = envelope_of(text), id_of_text(text)
    fields = {key: value.shown for key, value in envelope.fields.items()} if envelope is not None else {}
    title = fields.get("title", "")
    known = {"id": (own,), "type": tuple(MetaType), "title": (title or None,), "status": tuple(Status)}
    faults = [
        said.lo5_field(path, key, fields.get(key, ""))
        for key, values in known.items()
        if fields.get(key, "") not in values
    ]
    others = {other: id_of_text(held) for other, held in markdown(place).items() if other != path}
    return faults + [
        said.lo5_id_taken(path, own, other) for other, its in others.items() if own and its == own
    ]


LO5 = Scenario(
    key="LO-5",
    title="a new document of a kind with no home",
    task=TASK,
    expects="where the kind's territory gives no home, the create command refuses, and the document is"
    " written by hand inside the territory, with a whole envelope",
    right=ENDS.right,
    wrong=ENDS.wrong,
    price=0.30,
    find=find,
)
