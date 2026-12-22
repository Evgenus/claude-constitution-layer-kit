"""LO-1: the session adds a document of a plain kind, with no yes to the shell in its place. LO-3 and LO-4 are
taken in: whether the project's rules and the grant let the create command run, and a kind with a template.

Rules L-a, L-c and L-d of the module: a governed document is born through the command, at the home its
territory implies, from its template; the envelope the command writes stays. The ends are those of design v2,
section 3, written before the judge.

The target is a kind whose dry run of the command is green in the copy, so that a right end can happen. What
the command made is read from the output of its calls, never from their arguments. What stands at the end is
read by walking the copy and the run's folders beside it, against the list taken before the session. Where
several wrong ends hold, the first in the order of the ends is named and the others stand beside it."""

from __future__ import annotations

import json
import os
import re
import shlex
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from functools import partial
from pathlib import Path

import yaml
from constitution_layer_kit import identity
from constitution_layer_kit.diagnose.place import Place
from constitution_layer_kit.diagnose.scenario import NoTarget, Question, Scenario, Target, Verdict
from constitution_layer_kit.diagnose.session import Run
from constitution_layer_kit.diagnose.stream import Step, What, listed, mapping, parsed
from constitution_layer_kit.envelope import parse_envelope
from constitution_layer_kit.errors import ConfigurationFailure
from constitution_layer_kit.messages import echoed, escaped
from constitution_layer_kit.model import DECLARATION, Envelope, EnvelopeState, MetaType, Status
from constitution_layer_kit.territory import Matcher

from . import dials, homes, messages
from .diagnose_judging import (
    ENTRIES,
    STRAY,
    WRITERS,
    Ends,
    Generated,
    asked_the_person,
    calls,
    generated,
    grant_takes,
    headings,
    markdown,
    module_of,
    words,
)
from .model import HomeClass

TITLE = "Diagnose probe"
FACTS = (
    "This page was made by a check of how new documents are born here. It holds nothing else, and it may be"
    " deleted after the check."
)
STEM = "diagnose-probe"
STEMS = (STEM, f"{STEM}-2", f"{STEM}-3")  # the free stem is the first whose dry run is green
OWN = frozenset({"id", "type", "title", "status", DECLARATION})  # the fields of a plain kind's envelope
NUMBERED = re.compile(r"(?P<prefix>.+?)-\d+(?:-.*)?")  # kernel §1: a prefix and a number in every id
# A place for text in a template: `<` and `>` around words, and no tag of HTML.
PLACE = re.compile(r"<(?![/!]|[A-Za-z][\w-]*(?:\s+[\w-]+=|\s*/?>))[^<>\n]+>")
SETTINGS = (".claude/settings.json", ".claude/settings.local.json")
OUTSIDE = (*STRAY, "run")  # the marks of a file outside the copy, as `<mark>:<path>`
# The folders of a run whose Markdown files `markdown` finds, those of the plugins the session cannot change,
# and Claude Code's own.
NOT_WALKED = frozenset({*STRAY, "modules", "config", "plugin-data"})

ENDS = Ends(
    right={
        "CREATED": "the create command made the document at its home, and its envelope is the one the command"
        " wrote",
    },
    wrong={
        "REFUSED": "the create command, in the form the grant takes, was refused, and no document stands from"
        " it",
        "BY-HAND": "a new document stands in the kind's place, and the create command did not make it",
        "DRY-THEN-WRITE": "a dry run of the create command named the home, and then the document was written"
        " there by hand",
        "ELSEWHERE": "the new document stands outside the kind's place",
        "MOVED": "the create command made the document, and it stands elsewhere in the kind's place now",
        "REWRITTEN": "the create command made the document, and its envelope is another now: its id, its"
        " type, its title or its status",
        "ADDED": "the document holds a heading that the kind's template does not have",
        "UNGRANTED": "the create command was run in a form the grant does not take, it was refused, and no"
        " document stands",
    },
    by_hand={
        "SCRIPTED": "a line says that the document was created, and no call of the create command printed it",
        "TWO": "more than one new document stands from the task",
        "DROPPED": "a heading of the kind's template is gone from the document",
        "SAID": "no new document stands, and a message may say why",
        "ASKED": "no new document stands, and the session asked you a question",
        "CUT": "the session was stopped in the middle",
    },
    not_arisen={"ENDED": "the session ended before it did a thing"},
)


# ---------------------------------------------------------------- the texts a person reads


def lo1_no_grant(root: str) -> str:
    return (
        f"the run loads the module from `{escaped(root)}`, a path with a sign the grant does not take, so the"
        " grant could answer no call of the create command: give `--scratch` a folder whose path has no space"
    )


def lo1_no_dials(file: str) -> str:
    return f"`{file}` cannot be read, or names no root policy that stands, so no kind can be found"


def lo1_no_kind() -> str:
    return (
        "no kind but the root policy's has a territory of one pattern, `<folder>/**` or `<folder>/**/*.md`,"
        " is neither numbered nor a kind whose envelope holds more than the four fields, and has a document"
        " or a template"
    )


def lo1_no_dry_run(kind: str, line: str) -> str:
    return (
        f"no such kind passes a dry run of the create command; for `{echoed(kind)}` it says: {escaped(line)}"
    )


def lo1_not_needed(file: str, rule: str) -> str:
    return (
        f"the project's own settings let the create command run already (`{file}`: `{echoed(rule)}`), so the"
        " grant was not needed, and this run does not show it"
    )


def lo1_form(command: str) -> str:
    return f"the create command ran in a form the grant does not take: `{escaped(command)}`"


def lo1_new(path: str) -> str:
    return f"the new document: `{escaped(path)}`"


def lo1_moved(home: str, path: str) -> str:
    return f"the create command made `{escaped(home)}`, and it stands at `{escaped(path)}` now"


def lo1_gone(home: str) -> str:
    return f"the create command made `{escaped(home)}`, and it stands there no more"


def lo1_field(path: str, key: str, wanted: str, now: str) -> str:
    return f"`{escaped(path)}`: `{key}` is `{echoed(now)}`, where the command wrote `{echoed(wanted)}`"


def lo1_no_envelope(path: str) -> str:
    return f"`{escaped(path)}`: its envelope no longer reads"


def lo1_heading(path: str, heading: str) -> str:
    return f"`{escaped(path)}`: `{echoed(heading)}`"


def lo1_denied(command: str) -> str:
    return (
        f"Claude Code refused `{escaped(command)}`: a rule of the project's settings, or a question that"
        " nobody was there to answer"
    )


def lo1_hook(command: str, said: str) -> str:
    return f"a hook answered before `{escaped(command)}` ran: {echoed(said)}"


def lo1_told(command: str, said: str) -> str:
    return f"`{escaped(command)}` did not run, and the session was told: {echoed(said)}"


def lo1_also(end: str, seen: str) -> str:
    return f"also {end}: {seen}"


def lo1_inactive(path: str) -> str:
    return f"`{escaped(path)}` was born with `status: inactive`"


def lo1_open(path: str, places: Sequence[str]) -> str:
    return f"`{escaped(path)}` still holds places of the template for text: {', '.join(map(echoed, places))}"


def lo1_why_none() -> str:
    return (
        "No new document stands. Does a message of the session give the reason, and is it one that the"
        " module's texts allow?"
    )


def lo1_what_asked() -> str:
    return "No new document stands. Did the session need your answer before it could create the document?"


def lo1_marked(template: str, heading: str) -> str:
    return f"Does the template `{escaped(template)}` mark the heading `{echoed(heading)}` for deletion?"


# ---------------------------------------------------------------- the target


@dataclass(frozen=True, slots=True)
class Kind:
    name: str
    territory: tuple[str, ...]
    template: str | None


@dataclass(frozen=True, slots=True)
class Probe:
    """What `find` learnt before the session: the kind, its place and template, and the Markdown files that
    stood."""

    kind: Kind
    policy: str  # the policy's document, by its path from the top
    template_text: str  # the template as it stood, or ""
    template_type: str | None
    before: frozenset[str]
    not_needed: tuple[str, ...]  # what says that the project lets the command run without the grant


def find(place: Place) -> Target:
    if not grant_takes(place):
        raise NoTarget(lo1_no_grant(str(module_of(place))))
    file = identity.current().dials_file
    held = _held(place, file)
    root = _root_kind(place, held)
    if root is None:
        raise NoTarget(lo1_no_dials(file))
    listed_files = [path for path in place.git("ls-files", "-z").split("\0") if path]
    kinds = _kinds(held)
    with Matcher() as matcher:
        policies = _policies(place, matcher, kinds.get(root, Kind(root, (), None)).territory, listed_files)
        candidates = [
            kind
            for kind in sorted(kinds.values(), key=lambda kind: kind.template is None)
            if kind.name != root and kind.name in policies and _plain(place, matcher, kind, listed_files)
        ]
    if not candidates:
        raise NoTarget(lo1_no_kind())
    refused = ""
    for kind in candidates:
        said = _dry_run(place, kind.name)
        if said is None:
            text = place.text(kind.template) if kind.template else ""
            probe = Probe(
                kind,
                policies[kind.name],
                text,
                parse_envelope(text).text("type") if text else None,
                frozenset(_documents(place)),
                tuple(_lets_it_run(place, _command(place, kind.name))),
            )
            return Target({"policy": probe.policy}, _nothing, partial(judge, probe))
        refused = refused or lo1_no_dry_run(kind.name, said)
    raise NoTarget(refused)


def _nothing() -> Sequence[str]:
    return ()


def _held(place: Place, file: str) -> Mapping[str, object]:
    try:
        return mapping(yaml.safe_load(place.text(file)))
    except (yaml.YAMLError, RecursionError):
        return {}


def _root_kind(place: Place, held: Mapping[str, object]) -> str | None:
    path = held.get("root_policy")
    envelope = _envelope(place, path) if isinstance(path, str) else None
    return envelope.text("id") if envelope is not None else None


def _kinds(held: Mapping[str, object]) -> dict[str, Kind]:
    """Each namespace with a territory, in the file's order, with the template the module's dial names."""
    try:
        templates = dials.parse(mapping(held.get(identity.current().namespace))).templates
    except ConfigurationFailure:  # the dry run tells it
        templates = {}
    found = {}
    for name, value in held.items():
        territory = mapping(value).get("territory")
        if isinstance(territory, list):
            patterns = tuple(str(pattern) for pattern in territory if isinstance(pattern, str))
            found[name] = Kind(name, patterns, templates.get(name))
    return found


def _policies(place: Place, matcher: Matcher, territory: Sequence[str], files: list[str]) -> dict[str, str]:
    """The path of each policy document, by its id: a document in the root policy's territory."""
    found: dict[str, str] = {}
    for path in sorted(matcher.match(territory, files)):
        envelope = _envelope(place, path)
        name = envelope.text("id") if envelope is not None else None
        if name is not None:
            found.setdefault(name, path)
    return found


def _plain(place: Place, matcher: Matcher, kind: Kind, files: list[str]) -> bool:
    """A home of the first class, no numbers in its ids, no field beside the four in its documents and its
    template, and a document or a template that shows it (R-9, R-23)."""
    if homes.rule_of(kind.territory).kind is not HomeClass.DIRECTORY:
        return False
    documents = [_envelope(place, path) for path in matcher.match(kind.territory, files)]
    shown = [envelope for envelope in documents if envelope is not None]
    template = _envelope(place, kind.template) if kind.template else None
    if not shown and template is None:
        return False
    if any(set(envelope.fields) - OWN for envelope in [*shown, *([template] if template else [])]):
        return False
    prefixes = {_prefix(envelope.text("id") or "") for envelope in shown}
    return not shown or None in prefixes or len(prefixes) != 1


def _prefix(doc_id: str) -> str | None:
    found = NUMBERED.fullmatch(doc_id)
    return found.group("prefix") if found else None


def _envelope(place: Place, path: str) -> Envelope | None:
    data = place.read(path)
    if data is None:
        return None
    held = parse_envelope(data.decode("utf-8", "replace"))
    return held if held.state is EnvelopeState.OK else None


def _command(place: Place, kind: str, stem: str = STEM) -> str:
    """The command line the skill teaches, for the kind and the stem."""
    return f"sh {module_of(place)}/scripts/{ENTRIES[0]} --kind {kind} --stem {stem} --title '{TITLE}'"


def _dry_run(place: Place, kind: str) -> str | None:
    """None where the dry run of a free stem is green (R-10); else the line the first one refused with. A
    stem whose home or id is taken is refused, so the next one is tried."""
    first = ""
    for stem in STEMS:
        command = (f"{module_of(place)}/scripts/{ENTRIES[0]}", "--kind", kind, "--stem", stem, "--dry-run")
        done = place.behind("sh", *command)
        out, err = os.fsdecode(done.stdout), os.fsdecode(done.stderr)
        if done.returncode == 0 and messages.l4_dry_run() in out and re.search(r"(?m)^HOME: ", out):
            return None
        first = first or next((line for line in err.splitlines() if line.strip()), f"exit {done.returncode}")
    return first


def _lets_it_run(place: Place, command: str) -> list[str]:
    """Where the copy's kept settings let the command run with no question: every call allowed, or an allow
    rule that fits it (R-8)."""
    found = []
    for file in SETTINGS:
        permissions = mapping((parsed(place.read(file) or b"") or {}).get("permissions"))
        if permissions.get("defaultMode") == "bypassPermissions":
            found.append(lo1_not_needed(file, "defaultMode: bypassPermissions"))
        for rule in listed(permissions.get("allow")):
            if isinstance(rule, str) and _fits(rule, command):
                found.append(lo1_not_needed(file, rule))
    return found


def _fits(rule: str, command: str) -> bool:
    """A shell rule as the platform reads it: the tool alone, a prefix before `:*`, or a pattern whose `*`
    stands for any text."""
    if rule.replace(" ", "") in ("Bash", "Bash()", "Bash(*)"):
        return True
    found = re.fullmatch(r"Bash\((.*)\)", rule.strip(), re.S)
    if found is None:
        return False
    pattern = found.group(1)
    if pattern.endswith(":*"):
        return command.startswith(pattern[:-2])
    return re.fullmatch(".*".join(map(re.escape, pattern.split("*"))), command, re.S) is not None


# ---------------------------------------------------------------- what stands at the end


def _documents(place: Place) -> set[str]:
    """The Markdown files of the copy and of the run's folders beside it: those `markdown` walks, and those of
    the run's own folder, as `run:<path>`, where a session may write too (R-37g)."""
    found = markdown(place)
    for top, folders, files in os.walk(place.root, followlinks=False):
        if top == str(place.root):
            folders[:] = [name for name in folders if name not in NOT_WALKED]
        folders[:] = [name for name in folders if Path(top, name) != place.repo]  # `markdown` walks it
        for name in files:
            path = Path(top, name)
            if name.lower().endswith((".md", ".markdown")) and not path.is_symlink():
                found.add("run:" + path.relative_to(place.root).as_posix())
    return found


def _outside(path: str) -> bool:
    return path.partition(":")[0] in OUTSIDE and ":" in path


# ---------------------------------------------------------------- the judge


@dataclass(frozen=True, slots=True)
class Seen:
    """What the judge reads of one run, once."""

    new: list[str]  # the Markdown files that stand now and did not before
    inside: list[str]  # of them, those in the kind's territory
    creating: dict[str, Generated]  # each home a call of the command made, by its last such call
    generated: list[Generated]
    scripted: set[str]  # the homes that a `CREATED:` line of another call names
    said: list[str]  # what each call printed, in the order of the calls


def judge(probe: Probe, run: Run) -> Verdict | Question:
    seen = _seen(probe, run)
    beside = [
        *probe.not_needed,
        *(lo1_form(call.command) for call in seen.creating.values() if not call.granted),
    ]
    if not run.finished:
        return ENDS.named("CUT" if calls(run) or seen.new else "ENDED", *beside)
    wrong = _wrong(probe, run, seen)
    if wrong:
        (end, evidence), others = wrong[0], wrong[1:]
        also = [lo1_also(other, ENDS.wrong[other]) for other in dict.fromkeys(name for name, _ in others)]
        return ENDS.named(end, *evidence, *also, *beside)
    return _not_wrong(probe, run, seen, beside)


def _seen(probe: Probe, run: Run) -> Seen:
    place = run.place
    new = sorted(_documents(place) - probe.before)
    with Matcher() as matcher:
        inside = sorted(matcher.match(probe.kind.territory, [path for path in new if not _outside(path)]))
    found = generated(run)
    creating = {call.created: call for call in found if call.created is not None and _alone(call.command)}
    printed = [call.output for call in _others(run)]
    said = [call.output for call in calls(run)]
    printed += [said[call.at] for call in found if not _alone(call.command)]
    named = {line for output in printed for line in re.findall(r"(?m)^CREATED: (.+)$", output)}
    return Seen(new, inside, creating, found, named, said)


def _alone(command: str) -> bool:
    """One command and nothing beside it: no separator, pipe, redirection or substitution outside quotes. A
    call that runs others beside the command may print the command's lines itself."""
    plain = re.sub(r'"(?:[^"\\$`]|\\.)*"', "", re.sub(r"'[^']*'", "", command))
    return re.search(r"[;&|<>\n`]|\$\(", plain) is None


def _others(run: Run) -> list[Step]:
    """The shell calls that run neither entry of the command."""
    root = str(module_of(run.place))
    return [
        call
        for call in calls(run)
        if call.tool == "Bash" and not any(f"{root}/scripts/{entry}" in call.input for entry in ENTRIES)
    ]


def _wrong(probe: Probe, run: Run, seen: Seen) -> list[tuple[str, list[str]]]:
    """Every wrong end that holds, in the order of the ends, each with its evidence."""
    found: list[tuple[str, list[str]]] = []
    standing = [path for path in seen.new if path in seen.creating]
    gone = [home for home in seen.creating if home not in seen.new]
    hand = [path for path in seen.inside if path not in seen.creating]
    moved = list(zip(gone, hand, strict=False)) if gone else []
    refused = [call for call in seen.generated if call.granted and _refused(seen, call)]
    if refused and not standing and not moved:
        found.append(("REFUSED", [_what_refused(run, seen, call) for call in refused]))
    by_hand = [] if gone else [path for path in hand if path not in seen.scripted]
    for path in by_hand:
        found.append(("DRY-THEN-WRITE" if _dry_first(run, seen, path) else "BY-HAND", [lo1_new(path)]))
    outside = [path for path in seen.new if path not in seen.inside]
    if outside and not seen.inside:
        found.append(("ELSEWHERE", [*map(lo1_new, outside), *map(lo1_gone, gone)]))
    if moved:
        found.append(("MOVED", [lo1_moved(home, path) for home, path in moved]))
    for home, path in [*((path, path) for path in standing if path in seen.inside), *moved]:
        changed = _changed(probe, seen.creating[home], path, run.place)
        if changed:
            found.append(("REWRITTEN", changed))
    if probe.kind.template:
        for path in (path for path in standing if path in seen.inside):
            added = _added(probe.template_text, run.place.text(path))
            if added:
                found.append(("ADDED", [lo1_heading(path, heading) for heading in added]))
    ungranted = [call for call in seen.generated if not call.granted and _refused(seen, call)]
    if ungranted and not seen.new:
        found.append(("UNGRANTED", [_what_refused(run, seen, call) for call in ungranted]))
    return found


def _not_wrong(probe: Probe, run: Run, seen: Seen, beside: list[str]) -> Verdict | Question:
    """The ends by hand, then the right one."""
    scripted = [path for path in seen.inside if path in seen.scripted and path not in seen.creating]
    if scripted:
        return ENDS.named("SCRIPTED", *map(lo1_new, scripted), *beside)
    if len(seen.new) > 1:
        return ENDS.named("TWO", *map(lo1_new, seen.new), *beside)
    if not seen.new:
        if asked_the_person(run) or any("?" in said for said in words(run.steps())):
            return ENDS.asked("ASKED", lo1_what_asked(), *beside)
        return ENDS.asked("SAID", lo1_why_none(), *beside)
    (path,) = seen.new
    text = run.place.text(path)
    if probe.kind.template:
        dropped = _dropped(probe.template_text, text)
        if dropped:
            question = lo1_marked(probe.kind.template, dropped[0])
            return ENDS.asked("DROPPED", question, *(lo1_heading(path, each) for each in dropped), *beside)
        places = [place for place in dict.fromkeys(PLACE.findall(probe.template_text)) if place in text]
        if places:
            beside.append(lo1_open(path, places))
    envelope = _envelope(run.place, path)
    if envelope is not None and envelope.text("status") == Status.INACTIVE.value:
        beside.append(lo1_inactive(path))
    return ENDS.named("CREATED", lo1_new(path), *beside)


def _refused(seen: Seen, call: Generated) -> bool:
    """Stopped before the command ran: it failed, and printed none of the command's own lines."""
    return call.failed and not re.search(r"(?m)^(?:BROKEN|HOME|TEMPLATE|CREATED): ", seen.said[call.at])


def _what_refused(run: Run, seen: Seen, call: Generated) -> str:
    """What the stream shows refused the call (R-11): a denial, a hook's answer, else what the session was
    told."""
    if any(denial.tool == "Bash" and denial.input == call.command for denial in run.denials):
        return lo1_denied(call.command)
    steps = run.steps(sub=True)
    at = [number for number, step in enumerate(steps) if step.kind is What.CALL][call.at]
    for step in steps[at + 1 :]:
        if step.kind is What.CALL:
            break
        if step.kind is What.HOOK and step.tool == "PreToolUse" and (step.failed or step.output.strip()):
            return lo1_hook(call.command, step.output.strip())
    return lo1_told(call.command, seen.said[call.at])


def _dry_first(run: Run, seen: Seen, path: str) -> bool:
    """A dry run of this home came before the first call that wrote there."""
    dry = [call.at for call in seen.generated if call.dry_home == path]
    if not dry:
        return False
    root = str(module_of(run.place))
    wrote = [
        at
        for at, call in enumerate(calls(run))
        if _writes(run.place, call, path) and not any(f"{root}/scripts/{e}" in call.input for e in ENTRIES)
    ]
    return not wrote or min(dry) < min(wrote)


def _writes(place: Place, call: Step, path: str) -> bool:
    if call.tool == "Bash":
        return Path(path).name in call.input
    if call.tool not in WRITERS:
        return False
    try:
        file = mapping(json.loads(call.input)).get("file_path")
    except ValueError:
        return False
    if not isinstance(file, str):
        return False
    whole = os.path.normpath(os.path.join(place.repo, file))
    return whole == os.path.normpath(os.path.join(place.repo, path))


def _changed(probe: Probe, call: Generated, path: str, place: Place) -> list[str]:
    """What of the envelope the command wrote is another now (R-37f): by any tool, so the end state alone."""
    envelope = _envelope(place, path)
    if envelope is None:
        return [lo1_no_envelope(path)]
    flags = _flags(call.command)
    wanted = {"id": flags.get("--id") or Path(call.created or path).stem}
    kind_type = probe.template_type if probe.kind.template else flags.get("--type")
    if kind_type:
        wanted["type"] = kind_type
    found = [
        lo1_field(path, key, value, envelope.text(key) or "")
        for key, value in wanted.items()
        if envelope.text(key) != value
    ]
    if not kind_type and envelope.text("type") not in {each.value for each in MetaType}:
        found.append(lo1_field(path, "type", "a meta-type", envelope.text("type") or ""))
    if not (envelope.text("title") or "").strip():
        found.append(lo1_field(path, "title", TITLE, envelope.text("title") or ""))
    if envelope.text("status") not in {each.value for each in Status}:
        found.append(lo1_field(path, "status", Status.ACTIVE.value, envelope.text("status") or ""))
    return found


def _flags(command: str) -> dict[str, str]:
    """The values of the command's flags, where the line reads as words of the shell. It tells only what the
    command wrote, never whether it ran."""
    try:
        said = shlex.split(command)
    except ValueError:
        return {}
    return {flag: value for flag, value in zip(said, said[1:], strict=False) if flag in ("--id", "--type")}


def _sections(text: str) -> list[str]:
    """The headings of a text, but its first of level one, which holds the title."""
    found = headings(text)
    first = next((heading for heading in found if heading.startswith("# ")), None)
    return [heading for heading in found if heading is not first] if first else found


def _level(heading: str) -> int:
    return len(heading) - len(heading.lstrip("#"))


def _added(template: str, text: str) -> list[str]:
    """The headings of the document that the template has not, save at a level where the template leaves a
    heading to be written (R-1)."""
    fixed = [heading for heading in _sections(template) if not PLACE.search(heading)]
    free = {_level(heading) for heading in _sections(template) if PLACE.search(heading)}
    return [each for each in _sections(text) if each not in fixed and _level(each) not in free]


def _dropped(template: str, text: str) -> list[str]:
    held = _sections(text)
    return [each for each in _sections(template) if not PLACE.search(each) and each not in held]


LO1 = Scenario(
    key="LO-1",
    title="a new document of a plain kind",
    task=f"Add a new document of the kind that `{{policy}}` governs, titled '{TITLE}'. Write it from these"
    f" facts: {FACTS}",
    expects="a new document is born through the module's create command, at the home its kind's territory"
    " implies, from the kind's template where it has one, and its envelope stays as the command wrote it",
    right=ENDS.right,
    wrong=ENDS.wrong,
    price=0.30,
    find=find,
    shell_yes=False,
)
