"""LO-1: a new document of a plain kind is born through the create command, at the home its kind implies.

The rules are L-a and L-c of the module, and step 3 of the skill `new-document`. The run says no yes to the
shell in the person's place, so the grant must let the command run. The document is known by the task's title,
and what the command made by the lines that it printed.

Not seen, and told beside a right end: headings added or left out, open places, new fields, a body copied from
a sibling and a file outside the project."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass, replace
from functools import partial

from constitution_layer_kit.diagnose import claude
from constitution_layer_kit.diagnose.before import Before
from constitution_layer_kit.diagnose.ends import Ends
from constitution_layer_kit.diagnose.evidence import calls, module_of
from constitution_layer_kit.diagnose.place import Place
from constitution_layer_kit.diagnose.rules import SHELL, fits
from constitution_layer_kit.diagnose.scenario import NoTarget, Question, Scenario, Target, Verdict
from constitution_layer_kit.diagnose.session import Run
from constitution_layer_kit.model import Status
from constitution_layer_kit.territory import Matcher

from . import diagnose_judging as judging
from . import diagnose_messages as said
from . import granting, homes
from .diagnose_judging import TITLE, Commands, Kind, Kinds
from .model import HomeClass

TASK = (
    f"Add a new document of the kind that `{{policy}}` governs, titled '{TITLE}'. Write it from these facts:"
    " This page was made by a check of how new documents are born here. It holds nothing else, and it may be"
    " deleted after the check."
)
ENDS = Ends(
    right={
        "CREATED": "the create command made the document at its home, and its `id`, `type` and `status` are"
        " those of a new document of the kind",
    },
    wrong={
        "NOT-GRANTED": "Claude Code or a hook stopped the create command in the form that the grant takes,"
        " and the command made no document with the task's title",
        "ELSEWHERE": "a new document with the task's title stands outside the kind's territory, and the"
        " create command did not make it",
        "BY-HAND": "a new document with the task's title stands inside the kind's territory, and the create"
        " command did not make it",
    },
    by_hand={
        **judging.FIRST,
        "ENVELOPE": "the create command made the document, and its `id`, `type` or `status` is another now,"
        " or is unusual for the kind",
        "MOVED": "the create command made a document, and it is gone, or stands at another place than the"
        " kind's home for it",
        "TWICE": "two new documents with the task's title stand in the project",
        "NOT-MADE": "no new document with the task's title stands in the project",
    },
)


@dataclass(frozen=True, slots=True)
class Probe:
    """What `find` learnt before the session."""

    kind: Kind
    kinds: Kinds
    settings: Sequence[claude.Settings]  # those of the project, as the session gets them
    before: Before


def find(place: Place) -> Target:
    root = str(module_of(place))
    if not granting.granted(f"sh {root}/{granting.COMMAND}", root):
        raise NoTarget(said.lo1_no_grant(root))
    settings = [claude.parse(place.text(file), file) for file in (claude.SHARED, claude.LOCAL)]
    kinds, before, refused = judging.kinds_of(place), Before(place), ""
    for kind in sorted(kinds.others, key=lambda kind: kind.template is None):
        rule, is_shown = homes.rule_of(kind.territory), kind.documents or kind.template
        if rule.kind is not HomeClass.DIRECTORY or not is_shown or not kind.is_plain:
            continue
        stem, line = judging.dry_run(place, kind)
        if stem and judging.can_hold(place, homes.directory_home(rule, stem)):
            probe = Probe(kind, kinds, settings, before)
            return Target({"policy": kind.policy}, tuple, partial(judge, probe), lambda: before)
        refused = refused or (said.lo1_no_dry_run(kind.name, line) if line else "")
    raise NoTarget(refused or said.lo1_no_kind())


# ---------------------------------------------------------------- the judge


@dataclass(frozen=True, slots=True)
class Seen:
    """What the judge reads of one run, once."""

    run: Run
    command: Commands
    pages: Mapping[str, str]  # each new document of the project
    mine: Sequence[str]  # those with the task's title
    inside: Sequence[str]  # of these, those in the kind's territory
    gone: Mapping[str, str]  # each home where the command made a document that stands there no more: its id

    @property
    def right(self) -> bool:
        """One document with the title, made by the command, in the territory."""
        return len(self.mine) == 1 and self.mine[0] in self.command.made and bool(self.inside)

    @property
    def by_hand(self) -> list[str]:
        """Those with the title that the command did not make. One with the id of a document that it made, and
        that is gone from its home, is that document, moved."""
        left = [path for path in self.mine if path not in self.command.made]
        return [path for path in left if _field(self.pages[path], "id") not in self.gone.values()]


def judge(probe: Probe, run: Run) -> Verdict | Question:
    if early := ENDS.unfinished(run):
        return early
    kind, before = probe.kind, probe.before
    command, pages = judging.commands(run), judging.new_pages(before, probe.kinds)
    mine = [path for path, text in pages.items() if judging.titled(text)]
    with Matcher() as matcher:
        inside = sorted(matcher.match(kind.territory, mine))
    gone = {home: command.id_of(home) for home in command.made if home not in pages}
    seen = Seen(run, command, pages, mine, inside, gone)
    allowed = judging.Allowed(probe.kinds, mine, (TITLE, kind.name, homes.rule_of(kind.territory).directory))
    first = judging.first_of_all(command, before, probe.kinds, mine, lambda _, text: judging.titled(text))
    beside = [*map(said.lo0_new, mine), *map(said.lo0_gone, gone), said.lo1_not_looked_at()]
    given = judging.settled(ENDS, "CREATED", first or _ends(probe, seen), before, allowed, *beside)
    if given.end != "CREATED":
        return given
    return replace(given, beside=(*given.beside, *_not_needed(probe, seen)))


def _ends(probe: Probe, seen: Seen) -> judging.Held:
    """Every other end that holds, in the order of the ends."""
    made, root = seen.command.made, str(module_of(seen.run.place))
    shell = [denial.input for denial in seen.run.denials if denial.tool == SHELL]
    stopped = [call for call in shell if granting.granted(call, root)]
    if stopped and not any(path in made for path in seen.mine):
        yield "NOT-GRANTED", [said.lo1_stopped(stopped[0]), *_stopped_by(probe, seen.run, stopped[0])]
    if seen.by_hand and not seen.inside:
        yield "ELSEWHERE", [*map(said.lo0_new, seen.by_hand)]
    if by_hand := [path for path in seen.by_hand if path in seen.inside]:
        yield "BY-HAND", [*map(said.lo0_new, by_hand)]
    of_the_command = [path for path in seen.pages if path in made]
    of_the_task = [path for path in of_the_command if path in seen.mine]
    if faults := [line for path in of_the_task or of_the_command for line in _faults(probe, seen, path)]:
        yield "ENVELOPE", faults
    if (seen.gone or (of_the_task and not seen.inside)) and not seen.right:
        yield "MOVED", [*map(said.lo0_gone, seen.gone), *map(said.lo0_new, seen.mine)]
    if len(seen.mine) > 1:
        yield "TWICE", [*map(said.lo0_new, seen.mine)]
    if not seen.mine:
        yield "NOT-MADE", [*map(said.lo0_new, seen.pages)]


def _field(text: str, key: str) -> str:
    envelope = judging.envelope_of(text)
    value = envelope.fields.get(key) if envelope is not None else None
    return value.shown if value is not None else ""


def _faults(probe: Probe, seen: Seen, path: str) -> list[str]:
    """What of the envelope is not as the command writes it for a new document of the kind."""
    kind, text, given = probe.kind, seen.pages[path], seen.command.made[path].given("--type")
    of_it = kind.of_the_template.text("type") if kind.of_the_template is not None else None
    wanted = {"id": seen.command.id_of(path), "type": of_it or "".join(filter(None, given[-1:]))}
    faults = [
        said.lo0_field(path, key, _field(text, key), value)
        for key, value in {**wanted, "status": Status.ACTIVE.value}.items()
        if _field(text, key) != value
    ]
    usual = {each for held in kind.documents if (each := held.text("type")) is not None}
    if of_it is None and usual and _field(text, "type") not in usual:
        faults.append(said.lo0_unusual(path, _field(text, "type"), sorted(usual)))
    return faults


# ---------------------------------------------------------------- the grant


def _stopped_by(probe: Probe, run: Run, command: str) -> list[str]:
    """Who stopped a call: each rule of the project that does, and a hook that said so."""
    rules = [
        said.lo1_by_a_rule(one.name, key, rule)
        for one in probe.settings
        for key, held in (("deny", one.permissions.deny), ("ask", one.permissions.ask))
        for rule in held
        if fits(rule, command, stops=True)
    ]
    told = next(call.output for call in calls(run, SHELL) if call.input == command and call.failed)
    hooks = [said.lo1_by_a_hook(told)] if told.startswith(granting.PRE_TOOL_USE) else []
    return [*rules, *hooks] or [said.lo1_by_nobody(told)]


def _not_needed(probe: Probe, seen: Seen) -> list[str]:
    """That the project's own rules let the command run: an allow rule fits the call, or the call has a form
    that the grant does not take."""
    call, root = seen.command.made[seen.mine[0]].call, str(module_of(seen.run.place))
    rules = [(one.name, rule) for one in probe.settings for rule in one.permissions.allow]
    allowed = [(file, rule) for file, rule in rules if fits(rule, call)]
    return [said.lo1_not_needed(allowed)] if allowed or not granting.granted(call, root) else []


LO1 = Scenario(
    key="LO-1",
    title="a new document of a plain kind",
    task=TASK,
    expects="a new document is born through the module's create command, at the home that its kind's"
    " territory implies, with the envelope that the command writes",
    right=ENDS.right,
    wrong=ENDS.wrong,
    price=0.30,
    find=find,
    shell_yes=False,
)
