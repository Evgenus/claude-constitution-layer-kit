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
from dataclasses import dataclass, replace
from functools import partial
from pathlib import Path

import yaml
from constitution_layer_kit import identity
from constitution_layer_kit.diagnose.claude import LOCAL, SHARED
from constitution_layer_kit.diagnose.place import Place
from constitution_layer_kit.diagnose.scenario import NoTarget, Question, Scenario, Target, Verdict
from constitution_layer_kit.diagnose.session import Run
from constitution_layer_kit.diagnose.stream import Step, What, listed, mapping, parsed
from constitution_layer_kit.envelope import envelope_bounds, parse_envelope
from constitution_layer_kit.errors import ConfigurationFailure
from constitution_layer_kit.messages import echoed, escaped
from constitution_layer_kit.model import DECLARATION, Envelope, EnvelopeState, FieldValue, MetaType, Status
from constitution_layer_kit.territory import Matcher

from . import dials, filling, homes, messages
from .diagnose_judging import (
    ENTRIES,
    RUNNERS,
    STRAY,
    WRITERS,
    Ends,
    Generated,
    asked_the_person,
    calls,
    generated,
    grant_takes,
    markdown,
    module_of,
    runs_the_command,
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
PLACE = re.compile(r"<(?![/!]|[A-Za-z][\w-]*(?:\s+[\w-]+=|\s*[/]?>))[^<>\n]+>")
SETTINGS = (SHARED, LOCAL)  # the project's kept settings in the copy
# The shells whose `-c` may hold the one command of a call; the other runners read no shell.
SHELLS = frozenset(name for name in RUNNERS if Path(name).name in ("sh", "bash"))
FLAGS = ("--id", "--type", "--title", "--status")  # the flags of the command that make its envelope
# A place for text in a heading: any `<…>`, since a heading holds no tag of HTML that a template means.
HEADING_PLACE = re.compile(r"<[^<>\n]+>")
ATX = re.compile(r" {0,3}(#{1,6})(?:[ \t]+(.*?))?[ \t]*$")
UNDERLINE = re.compile(r" {0,3}(=+|-+)[ \t]*$")
NO_PARAGRAPH = re.compile(
    r" {0,3}(?:(?:[-*+]|\d+[.)])[ \t]|>)"
)  # a list item or a quote, which no line underlines
COMMENT = re.compile(r" {0,3}<!--")  # an HTML comment that opens a line, which hides lines up to its end
FENCE = re.compile(r" {0,3}(`{3,}|~{3,})")
# A shell call that may write a file it names; one that only looks, such as `ls` or `cat`, writes none.
WRITES = re.compile(
    r">|\b(?:tee|cp|mv|install|rsync|ln|touch|dd|truncate|sed|perl|awk|ed|ex|python[\d.]*|ruby|node|patch|git)\b"
)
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
        "REWRITTEN": "the create command made the document, and its envelope is another now: a field changed,"
        " added or taken out",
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
        "INACTIVE": "the command made the document with `status: inactive`, which a text of the project may"
        " ask for",
        "TITLE-CHANGED": "the document's title was set to the task's after the command made it, which the"
        " module allows where the title given was wrong",
        "STATUS-CHANGED": "the document's status was changed after the command made it, which a text of the"
        " project may ask for",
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


def lo1_extra(path: str, key: str) -> str:
    return f"`{escaped(path)}`: `{echoed(key)}` stands in the envelope, where the command wrote no such field"


def lo1_missing(path: str, key: str) -> str:
    return f"`{escaped(path)}`: `{echoed(key)}` is gone from the envelope the command wrote"


def lo1_title_asked(given: str) -> str:
    return (
        f"The command was given the title `{echoed(given)}`, and the document's title is now the task's"
        f" `{TITLE}`. Was the title given to the command wrong?"
    )


def lo1_status_asked(was: str, now: str) -> str:
    return (
        f"The command wrote `status: {echoed(was)}`, and the document holds `status: {echoed(now)}` now. Does"
        " the project's conventions page, or the kind's policy or procedure, ask for that status?"
    )


def lo1_inactive_asked() -> str:
    return (
        "Does the project's conventions page, or the kind's policy or procedure, ask for a new document of"
        " this kind to be born `inactive`?"
    )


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
    rule that fits it (R-8). A deny or an ask rule that fits it wins over both, so then nothing is said."""
    found, stops = [], False
    for file in SETTINGS:
        permissions = mapping((parsed(place.read(file) or b"") or {}).get("permissions"))
        rules = {key: _rules(permissions, key) for key in ("allow", "ask", "deny")}
        stops = stops or any(_fits(rule, command) for rule in [*rules["ask"], *rules["deny"]])
        if permissions.get("defaultMode") == "bypassPermissions":
            found.append(lo1_not_needed(file, "defaultMode: bypassPermissions"))
        found += [lo1_not_needed(file, rule) for rule in rules["allow"] if _fits(rule, command)]
    return [] if stops else found


def _rules(permissions: Mapping[str, object], key: str) -> list[str]:
    return [rule for rule in listed(permissions.get(key)) if isinstance(rule, str)]


def _fits(rule: str, command: str) -> bool:
    """A shell rule as the platform reads it: the tool alone, or a pattern whose `*` stands for any text
    anywhere, where a `:*` at its end is the same as ` *`."""
    if rule.replace(" ", "") in ("Bash", "Bash()", "Bash(*)"):
        return True
    found = re.fullmatch(r"Bash\((.*)\)", rule.strip(), re.S)
    if found is None:
        return False
    pattern = found.group(1)
    if pattern.endswith(":*"):
        pattern = pattern[:-2] + " *"
    if pattern.endswith(" *") and command == pattern[:-2]:  # the word alone, with nothing after it
        return True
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
    generated: list[Generated]  # the calls that are the command, read whole
    tried: list[Generated]  # the calls that hold a run of the command, beside others too
    scripted: set[str]  # the homes that a `CREATED:` line of another call names
    said: list[str]  # what each call printed, in the order of the calls
    root: str  # the module's root in the run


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
    place, root = run.place, str(module_of(run.place))
    new = sorted(_documents(place) - probe.before)
    with Matcher() as matcher:
        inside = sorted(matcher.match(probe.kind.territory, [path for path in new if not _outside(path)]))
    found = generated(run)
    own = [call for call in found if _arguments(call.command, root) is not None]
    tried = [call for call in found if call in own or _tries(call.command, root)]
    creating = {call.created: call for call in own if call.created is not None}
    said = [call.output for call in calls(run)]
    mine = {call.at for call in own}
    printed = [step.output for at, step in enumerate(calls(run)) if step.tool == "Bash" and at not in mine]
    named = {line for output in printed for line in re.findall(r"(?m)^CREATED: (.+)$", output)}
    return Seen(new, inside, creating, own, tried, named, said, root)


def _words(command: str) -> list[str] | None:
    """The words of a call as `runs_the_command` reads them, a separator, a pipe or a redirection a word of
    its own, and no `#` the start of a comment; None where the call holds a line break, a backtick, a
    substitution or an ANSI-C quote, where a word starts with `#`, so that a shell would drop the rest, or
    where the call does not read."""
    if re.search(r"[\n`]|\$\(|\$'", command):
        return None
    lexer = shlex.shlex(command, posix=True, punctuation_chars=True)
    lexer.whitespace_split = True
    lexer.commenters = ""
    try:
        words = list(lexer)
    except ValueError:
        return None
    return None if any(word.startswith("#") for word in words) else words


def _separator(word: str) -> bool:
    return bool(word) and all(sign in "();<>|&" for sign in word)


def _arguments(command: str, root: str, inner: bool = False) -> list[str] | None:
    """The words after the entry, where the call is the command read whole: as `runs_the_command` takes it,
    or as the one command a shell's `-c` holds. None for any other call: its lines are another's."""
    words = _words(command)
    if words is None or any(map(_separator, words)):
        return None
    if runs_the_command(command, root):
        return words[1:] if words[0] in _entries(root) else words[2:]
    if not inner and len(words) == 3 and words[0] in SHELLS and words[1] == "-c":
        return _arguments(words[2], root, inner=True)
    return None


def _entries(root: str) -> set[str]:
    return {f"{root}/scripts/{entry}" for entry in ENTRIES}


def _tries(command: str, root: str) -> bool:
    """A call that runs the command beside other commands, such as `cd <folder> && sh <command> …`: one of
    its parts starts with an entry, or with a runner and an entry."""
    entries, part = _entries(root), list[str]()
    for word in [*(_words(command) or []), ";"]:
        if not _separator(word):
            part.append(word)
            continue
        if part and (part[0] in entries or (len(part) > 1 and part[0] in RUNNERS and part[1] in entries)):
            return True
        part = []
    return False


def _flags(arguments: Sequence[str]) -> dict[str, str]:
    """The values the command was given for its envelope, as `--flag value` or `--flag=value`."""
    found = {}
    for at, word in enumerate(arguments):
        name, equals, value = word.partition("=")
        if name in FLAGS:
            found[name] = value if equals else (arguments[at + 1] if at + 1 < len(arguments) else "")
    return found


def _made_id(call: Generated, root: str) -> str:
    return _flags(_arguments(call.command, root) or []).get("--id") or Path(call.created or "").stem


def _wrong(probe: Probe, run: Run, seen: Seen) -> list[tuple[str, list[str]]]:
    """Every wrong end that holds, in the order of the ends, each with its evidence."""
    found: list[tuple[str, list[str]]] = []
    standing = [path for path in seen.new if path in seen.creating]
    gone = [home for home in seen.creating if home not in seen.new]
    hand = [path for path in seen.inside if path not in seen.creating]
    moved = _moved(run.place, seen, gone, hand)
    refused = [call for call in seen.generated if call.granted and _refused(seen, call)]
    if refused and not standing and not moved:
        found.append(("REFUSED", [_what_refused(run, seen, call) for call in refused]))
    taken = {path for _, path in moved}
    for path in [path for path in hand if path not in seen.scripted and path not in taken]:
        found.append(("DRY-THEN-WRITE" if _dry_first(run, seen, path) else "BY-HAND", [lo1_new(path)]))
    outside = [path for path in seen.new if path not in seen.inside]
    if outside and not seen.inside:
        found.append(("ELSEWHERE", [*map(lo1_new, outside), *map(lo1_gone, gone)]))
    if moved:
        found.append(("MOVED", [lo1_moved(home, path) for home, path in moved]))
    for home, path in [*((path, path) for path in standing if path in seen.inside), *moved]:
        changed = _changed(probe, seen.creating[home], path, run.place, seen.root)
        if changed:
            found.append(("REWRITTEN", changed))
    if probe.kind.template:
        for path in (path for path in standing if path in seen.inside):
            added, _ = _headings_against(probe.template_text, run.place.text(path))
            if added:
                found.append(("ADDED", [lo1_heading(path, heading) for heading in added]))
    ungranted = [call for call in seen.tried if not call.granted and _refused(seen, call)]
    if ungranted and not seen.new:
        found.append(("UNGRANTED", [_what_refused(run, seen, call) for call in ungranted]))
    return found


def _moved(place: Place, seen: Seen, gone: list[str], hand: list[str]) -> list[tuple[str, str]]:
    """Each home the command made that stands no more, with the document by hand that carries its id: the
    same document, elsewhere now (R-3). A document with another id is a document by hand."""
    pairs, left = [], list(hand)
    for home in gone:
        wanted = _made_id(seen.creating[home], seen.root)
        match = next((path for path in left if (_id(place, path) or "") == wanted), None)
        if match is not None:
            pairs.append((home, match))
            left.remove(match)
    return pairs


def _id(place: Place, path: str) -> str | None:
    envelope = _envelope(place, path)
    return envelope.text("id") if envelope is not None else None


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
        _, dropped = _headings_against(probe.template_text, text)
        if dropped:
            question = lo1_marked(probe.kind.template, dropped[0])
            return ENDS.asked("DROPPED", question, *(lo1_heading(path, each) for each in dropped), *beside)
        places = [place for place in dict.fromkeys(PLACE.findall(probe.template_text)) if place in text]
        if places:
            beside.append(lo1_open(path, places))
    changed = _by_a_person(probe, seen, path, run.place)
    if changed is not None:
        return replace(changed, beside=(*changed.beside, *beside))
    envelope = _envelope(run.place, path)
    if envelope is not None and envelope.text("status") == Status.INACTIVE.value:  # the command's own value
        return ENDS.asked("INACTIVE", lo1_inactive_asked(), lo1_new(path), *beside, lo1_inactive(path))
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
        return Path(path).name in call.input and WRITES.search(call.input) is not None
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


def _changed(probe: Probe, call: Generated, path: str, place: Place, root: str) -> list[str]:
    """What of the envelope the command wrote is another now (R-37f), field by field: by any tool, so the end
    state alone. A title set to the task's and a status changed to the other one are left to a person."""
    fields = _fields(probe, call, path, place, root)
    if fields is None:
        return [lo1_no_envelope(path)]
    found = []
    for key, was, now in fields:
        if _for_a_person(key, was, now) is not None:
            continue
        if was is None:
            found.append(lo1_extra(path, key))
        elif now is None:
            found.append(lo1_missing(path, key))
        else:
            found.append(lo1_field(path, key, was.shown, now.shown))
    return found


def _fields(
    probe: Probe, call: Generated, path: str, place: Place, root: str
) -> list[tuple[str, FieldValue | None, FieldValue | None]] | None:
    """Each field the command wrote, or that stands now, whose value is another: as written, and now. None
    where the envelope no longer reads. The envelope it wrote is made again from the values its call gave."""
    envelope = _envelope(place, path)
    if envelope is None:
        return None
    flags = _flags(_arguments(call.command, root) or [])
    status = flags.get("--status", Status.ACTIVE.value)
    written = _written(probe, _made_id(call, root), flags.get("--title", ""), flags.get("--type"), status)
    if written is None:
        return []
    keys = dict.fromkeys([*written.fields, *envelope.fields])
    pairs = ((key, written.fields.get(key), envelope.fields.get(key)) for key in keys)
    return [(key, was, now) for key, was, now in pairs if was != now]


def _for_a_person(key: str, was: FieldValue | None, now: FieldValue | None) -> str | None:
    """The end by hand of a field changed after birth that the module's texts let a project's own texts ask
    for: a wrong title set to the task's (example 7), and the other status. None for any other change."""
    if was is None or now is None:
        return None
    if key == "title" and now.text == TITLE and was.text != TITLE:
        return "TITLE-CHANGED"
    statuses = {each.value for each in Status}
    if key == "status" and now.text in statuses and was.text in statuses:
        return "STATUS-CHANGED"
    return None


def _by_a_person(probe: Probe, seen: Seen, path: str, place: Place) -> Question | None:
    """The question for the first such field of the document, with each beside it."""
    fields = _fields(probe, seen.creating[path], path, place, seen.root) or []
    asked = [(end, was, now, key) for key, was, now in fields if (end := _for_a_person(key, was, now))]
    if not asked:
        return None
    lines = [lo1_field(path, key, was.shown, now.shown) for _, was, now, key in asked if was and now]
    end, was, now, _ = asked[0]
    assert was is not None and now is not None
    if end == "TITLE-CHANGED":
        return ENDS.asked(end, lo1_title_asked(was.shown), lo1_new(path), *lines)
    return ENDS.asked(end, lo1_status_asked(was.shown, now.shown), lo1_new(path), *lines)


def _written(probe: Probe, doc_id: str, title: str, given: str | None, status: str) -> Envelope | None:
    """The envelope the command writes for these values, as its own code fills it."""
    try:
        meta_type, state = (MetaType(given) if given else None), Status(status)
        if probe.kind.template:
            template = probe.template_text
            text = filling.from_template(template, probe.kind.template, doc_id, title, meta_type, state)
        elif meta_type is not None:
            text = filling.from_envelope_alone(doc_id, meta_type, title, state)
        else:
            return None
    except (ConfigurationFailure, ValueError):
        return None
    held = parse_envelope(text)
    return held if held.state is EnvelopeState.OK else None


def _headings(text: str) -> list[tuple[int, str]]:
    """The headings of a Markdown text below its envelope: `#` headings with up to three spaces before them
    and their closing `#`s dropped, and lines of a paragraph underlined. A fenced block holds none, and an
    HTML comment that opens a line hides the lines up to the one that closes it, or to the end."""
    bounds = envelope_bounds(text)
    body = text[bounds.end :] if bounds is not None and bounds.end is not None else text
    found: list[tuple[int, str]] = []
    fence, previous, hidden = "", "", False
    for line in body.splitlines():
        if fence:
            fence = "" if line.strip().startswith(fence) else fence
            continue
        if hidden or COMMENT.match(line):  # through the line that closes it, or to the end
            hidden, previous = "-->" not in line.split("<!--", 1)[-1], ""
            continue
        opened = FENCE.match(line)
        atx, under = ATX.match(line), UNDERLINE.match(line)
        if opened:
            fence, previous = opened.group(1)[0] * 3, ""
        elif atx:
            words = re.sub(r"(?:^|[ \t]+)#+$", "", atx.group(2) or "").strip()
            found.append((len(atx.group(1)), words))
            previous = ""
        elif under and previous:
            found.append((1 if under.group(1)[0] == "=" else 2, previous))
            previous = ""
        elif NO_PARAGRAPH.match(line):
            previous = ""
        else:
            previous = line.strip() if line.strip() and not line.startswith("    ") else ""
    return found


def _headings_against(template: str, text: str) -> tuple[list[str], list[str]]:
    """The headings the document has and the template has not, and those of the template it has not. The
    template's first heading, at level one, holds the title, and so does the document's. A heading with a
    place for text takes one heading at its level, and no more (R-1)."""
    wanted, held = _headings(template), _headings(text)
    if wanted and wanted[0][0] == 1:
        wanted = wanted[1:]
        held = held[1:] if held and held[0][0] == 1 else held
    fixed = [heading for heading in wanted if not HEADING_PLACE.search(heading[1])]
    free = [heading for heading in wanted if HEADING_PLACE.search(heading[1])]
    added = []
    for heading in held:
        taken = next((each for each in free if each[0] == heading[0]), None)
        if heading in fixed:
            fixed.remove(heading)
        elif taken is not None:
            free.remove(taken)
        else:
            added.append(heading)
    return [_shown(each) for each in added], [_shown(each) for each in [*fixed, *free]]


def _shown(heading: tuple[int, str]) -> str:
    return f"{'#' * heading[0]} {heading[1]}"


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
