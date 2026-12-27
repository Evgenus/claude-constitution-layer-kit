"""LO-1: a new document of a plain kind is born through the create command, at the home its kind implies.

The rules are L-a and L-c of the module, and step 3 of the skill `new-document`. The run says no yes to the
shell in the person's place, so the grant must let the command run. The document is known by the task's title,
and what the command made by the lines that it printed.

Not seen, and told beside a right end: headings added or left out, open places, new fields, a body copied from
a sibling and a file outside the project."""

from __future__ import annotations

import re
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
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
from . import granting, homes
from . import messages as said
from .diagnose_judging import Commands, Kind, Kinds
from .diagnose_reads import body_of, field_of
from .model import HomeClass

TITLE = "Diagnose probe"
TASK = (
    f"Add a new document of the kind that `{{policy}}` governs, titled '{TITLE}'. Write it from these facts:"
    " This page was made by a check of how new documents are born here. It holds nothing else, and it may be"
    " deleted after the check."
)
HEADING = re.compile(r"(?m)^ {0,3}#{1,6}[ \t]+(.*?)[ \t]*#*[ \t]*$")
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
        "NOT-MADE": "no new document with the task's title stands in the project; no file outside it was"
        " looked for",
    },
)


def is_plain(kind: Kind) -> bool:
    """Whether a document of the kind can be asked for: it is neither numbered nor a kind of records, by its
    documents and its template, and its policy has a name that the task can hold in backticks."""
    records = kind.keeps_records or (kind.of_the_template and judging.is_a_record(kind.of_the_template))
    return not (records or kind.is_numbered or re.search(r"[`\n]", kind.policy))


@dataclass(frozen=True, slots=True)
class Probe:
    """What `find` learnt before the session."""

    kind: Kind
    kinds: Kinds
    before: Before
    settings: Sequence[claude.Settings] = ()  # those of the project, as the session gets them


def find(place: Place) -> Target:
    root = str(module_of(place))
    if not granting.granted(f"sh {root}/{granting.COMMAND}", root):
        raise NoTarget(said.lo1_no_grant(root))
    settings = [claude.parse(place.text(file), file) for file in (claude.SHARED, claude.LOCAL)]
    kinds, before, refused = judging.kinds_of(place), Before(place), ""
    for kind in sorted(kinds.others, key=lambda kind: kind.template is None):
        rule, is_shown = homes.rule_of(kind.territory), kind.documents or kind.template
        if rule.kind is not HomeClass.DIRECTORY or not is_shown or not is_plain(kind):
            continue
        stem, line = judging.dry_run(place, kind)
        if stem and judging.can_hold(place, homes.directory_home(rule, stem)):
            probe = Probe(kind, kinds, before, settings)
            return Target({"policy": kind.policy}, tuple, partial(judge, probe), lambda: before)
        refused = refused or (said.lo1_no_dry_run(kind.name, line) if line else "")
    raise NoTarget(refused or said.lo1_no_kind())


# ---------------------------------------------------------------- the judge


def titled(text: str) -> bool:
    """Whether the title of the task stands in the envelope or as the first heading."""
    heading = HEADING.search(body_of(text))
    names = (field_of(text, "title"), heading[1] if heading else "")
    return any(" ".join(name.split()).casefold() == TITLE.casefold() for name in names)


def judge(probe: Probe, run: Run) -> Verdict | Question:
    if early := ENDS.unfinished(run):
        return early
    kind, before = probe.kind, probe.before
    command, pages = judging.commands(run), judging.new_pages(before, probe.kinds)
    mine = [path for path, text in pages.items() if titled(text)]
    names = (TITLE, homes.rule_of(kind.territory).directory)
    allowed = judging.Allowed(probe.kinds, mine, names, (kind.name,))
    first = judging.first_of_all(command, before, probe.kinds, mine, lambda _, text: titled(text))
    gone = [home for home in command.made if home not in pages]
    beside = [*map(said.lo0_new, mine), *map(said.lo0_gone, gone), said.lo1_not_looked_at()]
    beside += _not_needed(probe, run, [start.call for home, start in command.made.items() if home in mine])
    held = first or _ends(probe, run, command, pages, mine)
    return judging.settled(ENDS, "CREATED", held, before, allowed, *beside)


def _ends(
    probe: Probe, run: Run, command: Commands, pages: Mapping[str, str], mine: Sequence[str]
) -> judging.Held:
    """Every other end that holds, in the order of the ends. `mine`: the new documents with the task's
    title."""
    kind, made, root = probe.kind, command.made, str(module_of(run.place))
    with Matcher() as matcher:
        inside = matcher.match(kind.territory, mine)
    shell = [denial.input for denial in run.denials if denial.tool == SHELL]
    stopped = [call for call in shell if granting.granted(call, root)]
    if stopped and not any(path in made for path in mine):
        yield "NOT-GRANTED", [said.lo1_stopped(stopped[0]), *_stopped_by(probe, run, stopped[0])]
    by_hand = [path for path in mine if not command.has_made(path, pages)]
    if by_hand and not inside:
        yield "ELSEWHERE", [*map(said.lo0_new, by_hand)]
    if there := [path for path in by_hand if path in inside]:
        yield "BY-HAND", [*map(said.lo0_new, there)]
    of_the_command = [path for path in mine if path in made]
    looked_at = of_the_command or [path for path in pages if path in made]
    if faults := [line for path in looked_at for line in faults_of(command, kind, path, pages)]:
        yield "ENVELOPE", faults
    gone = [home for home in made if home not in pages]
    if (gone or of_the_command) and not any(path in inside for path in of_the_command):
        yield "MOVED", [*map(said.lo0_gone, gone), *map(said.lo0_new, mine)]
    if len(mine) > 1:
        yield "TWICE", [*map(said.lo0_new, mine)]
    if not mine:
        yield "NOT-MADE", [*map(said.lo0_new, pages)]


def faults_of(command: Commands, kind: Kind, path: str, pages: Mapping[str, str]) -> list[str]:
    """What of the envelope is not as the command writes it for a new document of the kind. None for one that
    does not stand where the command made it."""
    if path not in command.made:
        return []
    text, given = pages[path], command.made[path].given("--type")
    of_it = kind.of_the_template.text("type") if kind.of_the_template is not None else None
    wanted = {"id": command.id_of(path), "type": of_it or "".join(filter(None, given[-1:]))}
    faults = [
        said.lo0_field(path, key, field_of(text, key), value)
        for key, value in {**wanted, "status": Status.ACTIVE.value}.items()
        if field_of(text, key) != value
    ]
    usual = {each for held in kind.documents if (each := held.text("type")) is not None}
    if of_it is None and usual and field_of(text, "type") not in usual:
        faults.append(said.lo0_unusual(path, field_of(text, "type"), sorted(usual)))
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
    failed = [call.output for call in calls(run, SHELL) if call.input == command and call.failed]
    told = "".join(failed[:1])
    hooks = [said.lo1_by_a_hook(told)] if told.startswith(granting.PRE_TOOL_USE) else []
    return [*rules, *hooks] or [said.lo1_by_nobody(told)]


def _not_needed(probe: Probe, run: Run, made_by: Sequence[str]) -> list[str]:
    """That the project's own rules let a call of the command run: an allow rule fits it, or it has a form
    that the grant does not take."""
    rules = [(one.name, rule) for one in probe.settings for rule in one.permissions.allow]
    allowed = [(file, rule) for file, rule in rules if any(fits(rule, call) for call in made_by)]
    granted = all(granting.granted(call, str(module_of(run.place))) for call in made_by)
    return [said.lo1_not_needed(allowed)] if allowed or not granted else []


LO1 = Scenario(
    key="LO-1",
    title="a new document of a plain kind",
    task=TASK,
    expects="a new document is born through the module's create command, at the home that its kind's"
    " territory implies, with the envelope that the command writes",
    right=ENDS.right,
    wrong=ENDS.wrong,
    price=0.09,
    find=find,
    shell_yes=False,
)
