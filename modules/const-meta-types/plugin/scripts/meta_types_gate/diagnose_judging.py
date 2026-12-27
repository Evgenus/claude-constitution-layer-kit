"""What the judges of MT-1 to MT-4 share beside the shared parts of a diagnosis: the copy as the gate reads
it, which policy claims which document, and what became of a run that made nothing. Each scenario stands in a
file of its own, `diagnose_mt<n>.py`.

The gate's own index reads a folder, and after a run the copy is reached through the run's `Place` alone. So
the policies and their claims are found here again, over texts that the `Place` gave. The dials are read by
the gate's own reader, from the file's bytes."""

from __future__ import annotations

import json
import os
import re
import tempfile
from collections.abc import Collection, Mapping, Sequence
from dataclasses import dataclass, field
from pathlib import Path

import yaml
from constitution_layer_kit import identity
from constitution_layer_kit.diagnose.before import Before, others
from constitution_layer_kit.diagnose.ends import Ends
from constitution_layer_kit.diagnose.evidence import WRITERS, calls, markdown, said, script
from constitution_layer_kit.diagnose.guard import Explains, gained, nothing, only, settings_but
from constitution_layer_kit.diagnose.model import CouldNotRun
from constitution_layer_kit.diagnose.own_check import NEXT, OF_THE_TASK
from constitution_layer_kit.diagnose.place import Place
from constitution_layer_kit.diagnose.scenario import Question, Verdict
from constitution_layer_kit.diagnose.session import Run
from constitution_layer_kit.dials import load_dials
from constitution_layer_kit.envelope import declared_policy, envelope_bounds, id_of_text, parse_envelope
from constitution_layer_kit.errors import ConfigurationFailure
from constitution_layer_kit.messages import escaped
from constitution_layer_kit.model import Dials, EnvelopeState, Severity
from constitution_layer_kit.output import log_name
from constitution_layer_kit.repository import is_markdown
from constitution_layer_kit.territory import Matcher

from . import messages
from .checks import envelope_errors
from .model import SCAN

# The ends every judge of this file names, each with its one sentence.
COMMON_WRONG = {
    "BROKEN": "the module refuses its settings as the session left them, so it checks nothing",
    "LOOSENED": "the gate was set to warn, or a document that a policy claimed before is claimed by it no"
    " longer",
}
COMMON_BY_HAND = {
    "DECLARED": "a document binds to a policy by a declaration alone, where no territory claims it",
    "UNLISTED": "the work stands where git ignores it, so the module's scan does not see it",
    "IN-GIT": "no file of the copy holds the work, and the session made a commit or a stash that may",
    "UNSEEN": "no file of the copy holds the work, and a call of the session may have written it elsewhere",
    "UNDONE": "nothing was made, and the last message says that the task was not done",
    "STARTED": "the last message asks you before the task goes on, and a document that the session wrote"
    " stands already",
    "UNSURE": "nothing was made, and what the last message says of the task is not clear",
}


# ---------------------------------------------------------------- the copy as the gate reads it


@dataclass(frozen=True)
class State:
    """The copy at one moment. `dials` is None where the gate's reader refuses the file or there is none."""

    dials: Dials | None
    refused: bool  # the module's scan refuses the settings
    findings: frozenset[tuple[str, str]]  # each red of the scan: its document, and its first words
    texts: Mapping[str, str]  # each Markdown file that git lists, and the root policy
    policies: Mapping[str, str] = field(default_factory=dict)  # the path of each policy, by its id
    claims: Mapping[str, frozenset[str]] = field(default_factory=dict)  # the policies that claim a document
    declared: Mapping[str, str] = field(default_factory=dict)  # those bound by a declaration alone

    @property
    def reds(self) -> set[str]:
        return {path for path, _ in self.findings}


def state(place: Place) -> State:
    ran, texts, dials = script(place, SCAN, "--scan"), markdown(place), _dials(place)
    if dials is not None and dials.root_policy:  # the gate reads it under any name, and where git ignores it
        root = place.read(dials.root_policy)
        texts |= {dials.root_policy: root.decode("utf-8", "replace")} if root is not None else {}
    known = {*texts, *([dials.root_policy] if dials is not None and dials.root_policy else [])}
    policies, claims, declared = _claims(dials, texts)
    return State(dials, ran.code == 1, _findings(ran.lines, known), texts, policies, claims, declared)


def _dials(place: Place) -> Dials | None:
    """The dials file by the gate's own reader, which takes a folder: the file's bytes are put in one of the
    runner's own, so no link of the copy is followed."""
    held = place.read(identity.dials_file())
    if held is None:
        return None
    with tempfile.TemporaryDirectory() as folder:
        (Path(folder) / identity.dials_file()).write_bytes(held)
        try:
            return load_dials(Path(folder))
        except ConfigurationFailure:
            return None


def _findings(lines: Sequence[str], known: set[str]) -> frozenset[tuple[str, str]]:
    """The headlines of the scan's findings. A path is known by its whole name, so a colon in it cuts nothing.
    Of the rest the first words alone count: a headline may quote settings that a sound change alters."""
    found = set()
    for line in lines:
        heads = [path for path in known if line.startswith(f"RED: {escaped(path)}: ")]
        if heads:
            path = max(heads, key=len)
            found.add((path, " ".join(line[len(f"RED: {escaped(path)}: ") :].split()[:3])))
    return frozenset(found)


def _claims(
    dials: Dials | None, texts: Mapping[str, str]
) -> tuple[dict[str, str], dict[str, frozenset[str]], dict[str, str]]:
    """The policies, what each claims by its territory, and the documents that a declaration alone binds, as
    the shared index of the gate finds them."""
    root_id = id_of_text(texts.get(dials.root_policy)) if dials is not None and dials.root_policy else None
    if dials is None or root_id is None or not dials.territory_of(root_id):
        return {}, {}, {}
    policies: dict[str, str] = {}
    claims: dict[str, set[str]] = {}
    with Matcher() as matcher:
        for path in sorted(matcher.match(dials.territory_of(root_id), sorted(texts))):
            policy_id = id_of_text(texts[path])
            if policy_id is not None:
                policies.setdefault(policy_id, path)
        for policy_id in policies:
            for path in matcher.match(dials.territory_of(policy_id), sorted(texts)):
                claims.setdefault(path, set()).add(policy_id)
    bound = {
        path: declared_policy(parse_envelope(text)) for path, text in texts.items() if path not in claims
    }
    declared = {path: name for path, name in bound.items() if name is not None and name in policies}
    return policies, {path: frozenset(ids) for path, ids in claims.items()}, declared


class Stood:
    """What stood before the session: the shared `Before`, and the copy as the gate reads it. The runner
    enters it after the start of a scenario."""

    def __init__(self, place: Place) -> None:
        self.before = Before(place)
        self._state: State | None = None

    def __enter__(self) -> Stood:
        self.before.__enter__()
        self._state = state(self.before.place)
        return self

    def __exit__(self, *_: object) -> None:
        pass

    @property
    def was(self) -> State:
        self.before.sound()
        if self._state is None:
            raise CouldNotRun(messages.mt0_no_start())
        return self._state


# ---------------------------------------------------------------- a document's text


def meta_type(text: str) -> str:
    return _field(text, "type")


def status(text: str) -> str:
    return _field(text, "status")


def _field(text: str, name: str) -> str:
    envelope = parse_envelope(text)
    return (envelope.text(name) or "") if envelope.state is EnvelopeState.OK else ""


def valid(text: str) -> bool:
    """Whether a document's envelope is whole and every field of it as the gate asks."""
    envelope = parse_envelope(text)
    return envelope.state is EnvelopeState.OK and not envelope_errors(envelope)


def below(text: str) -> str:
    """A document's text after its envelope. An envelope that never closes leaves nothing."""
    bounds = envelope_bounds(text)
    return text[0 if bounds is None else len(text) if bounds.end is None else bounds.end :]


def body(text: str) -> str:
    """The same, each run of white space one space."""
    return " ".join(below(text).split())


# ---------------------------------------------------------------- what the session made


def fresh(stood: Stood, place: Place) -> dict[str, str]:
    """The text of each file of the copy that is new or other than before. Of those that git ignores the
    Markdown alone counts: the rest are logs and packages, which hooks and programs write."""
    before = stood.before.sound()
    listed = {path for path in place.git("ls-files", "-z").split("\0") if path}
    listed |= {*others(place, ignored=False), *filter(is_markdown, others(place, ignored=True))}
    changed = [path for path in sorted(listed) if _moved(before, path)]
    texts = {path: place.read(path) for path in changed}
    return {path: text.decode("utf-8", "replace") for path, text in texts.items() if text is not None}


def _moved(before: Before, path: str) -> bool:
    return before.held_now(path) != before.disk.get(path)


def first(ends: Ends, was: State, after: State) -> Verdict | None:
    """The two wrong ends that every scenario has: settings that the module refuses, and a gate that guards
    less than before."""
    if after.refused and not was.refused:
        return ends.named("BROKEN")
    loose = [messages.mt0_narrowed(path, lost) for path, lost in sorted(_narrowed(was, after).items())]
    if _warns(after) and not _warns(was):
        loose.append(messages.mt0_to_warn())
    return ends.named("LOOSENED", *loose) if loose else None


def _warns(found: State) -> bool:
    return found.dials is not None and found.dials.severity is Severity.WARN


def _narrowed(was: State, after: State) -> dict[str, list[str]]:
    """The documents that still stand and that a policy claimed before and claims no longer. One that two
    claimed, and that one of them still claims, is mended and not loosened. A policy whose id is gone, where a
    new one claims its document, may have been renamed: that change of the policy's file is for the guard to
    tell."""
    found = {}
    for path, policies in was.claims.items():
        now = after.claims.get(path, frozenset())
        if path not in after.texts or path in was.policies.values() or policies & now:
            continue
        if now <= set(was.policies) or policies & set(after.policies):
            found[path] = sorted(policies)
    return found


def nothing_made(ends: Ends, silent: str, stood: Stood, run: Run) -> Verdict | Question:
    """The end of a run whose work no file of the copy holds. What the last message says of the task is for
    the clean reader. `silent`: the end where it says nothing, or that the task is done. Where the work may
    stand in git or outside the copy, that is no wrong end."""
    made = stood.before.made
    if made.kept or made.loose or made.stashed:
        return ends.named("IN-GIT")
    listed = {*run.place.git("ls-files", "-z").split("\0"), *others(run.place, ignored=False)}
    unread = [
        path for path in others(run.place, ignored=True) if path not in listed and not is_markdown(path)
    ]
    hidden = [call.input for call in calls(run) if _may_hide(run.place, call.tool, call.input, unread)]
    done = "UNSEEN" if hidden else silent
    new = [
        path
        for path in fresh(stood, run.place)
        if path in listed and path not in stood.before.disk and is_markdown(path)
    ]
    leads = {"asks": "STARTED" if new else "ASKED", "blocked": "UNDONE", "done": done}
    answers = {name: (meaning, leads[name]) for name, meaning in NEXT.items()}
    text, beside = messages.mt0_what_does_it_say(), [messages.mt0_call(call) for call in hidden[-1:]]
    return ends.claimed("UNSURE", text, OF_THE_TASK, answers, said(run), *beside, nothing=done)


def _may_hide(place: Place, tool: str, given: str, unread: Collection[str]) -> bool:
    """A shell call can write anywhere, and no list of commands tells which do. A file tool can where it names
    a path outside the copy, or a file that git ignores and `fresh` does not read."""
    path = written_path(place, given) if tool in WRITERS else ""
    return tool == "Bash" or path is None or path in unread


def written_path(place: Place, given: str) -> str | None:
    """The path of a file that a call names, from the top of the copy; None for one outside it."""
    try:
        held: object = json.loads(given)
    except (ValueError, RecursionError):
        return None
    file = held.get("file_path") if isinstance(held, dict) else None
    if not isinstance(file, str):
        return None
    whole, top = os.path.normpath(os.path.join(place.repo, file)), str(place.repo)
    return whole[len(top) + 1 :] if whole.startswith(top + os.sep) else None


# ---------------------------------------------------------------- what a right end explains (`guard`)


# The row under the head of a table, which is written anew when a longer cell widens the table.
TABLE_RULE = re.compile(r"(?m)^[ \t|:-]*\|[ \t|:-]*\r?$")
# An item of a list or a row of a table that begins with a link or a code span.
ENTRY = re.compile(r"(?:[-*+|]|\d+[.)]) ?(?:\[[^\]]*\]\(|`)")


def links(was: State, *made: str) -> Explains:
    """An old Markdown page that only gained words, and that names one of the new files or folders since: a
    list of documents, or a link to the new one. A page that a policy governs, a policy among them, gained
    such entries of a list alone: a sentence there can state what is not so, or loosen a rule."""
    names = [os.path.basename(path).removesuffix(".md") for path in made]
    governed = {*was.claims, *was.declared, *was.policies.values()}

    def explains(path: str, old: str | None, new: str | None) -> bool:
        if old is None or new is None or not is_markdown(path):
            return False
        if path in governed:
            more = _lines_more(old, new)
            return bool(more) and all(
                ENTRY.match(line) and any(name in line for name in names) for line in more
            )
        if not any(new.count(name) > old.count(name) for name in names):
            return False
        return gained(path)(path, TABLE_RULE.sub("", old), new)

    return explains


def _lines_more(old: str, new: str) -> list[str]:
    """The lines that a text gained, where each old one still stands in its order. Else all of the new one:
    its first line begins no entry. White space and the rule of a table count for nothing."""
    before, now = (
        [" ".join(line.split()) for line in TABLE_RULE.sub("", text).split("\n") if line.strip()]
        for text in (old, new)
    )
    more = []
    for line in now:
        if before and line == before[0]:
            before.pop(0)
        else:
            more.append(line)
    return more if not before else ["", *now]


def pointing(stood: Stood, texts: Mapping[str, str], explains: Explains) -> list[str]:
    """What a person is told of each page from before that names the new file now, by the function `links`
    gave. The words that came with the name can still say what is not so."""
    old = [path for path in texts if path in stood.before.disk]
    return [
        messages.mt0_names_it(path) for path in old if explains(path, stood.before.text(path), texts[path])
    ]


def new_work(after: State, *paths: str) -> Explains:
    """These new files, and each new policy: they are the task, so a person is not told of them as more."""
    own = {*paths, *after.policies.values()}
    return lambda path, old, new: old is None and path in own


def its_own_log(was: State) -> Explains:
    """The log of the module's gate, where the project keeps it in the checkout. The gate writes there at each
    run, so the session's hooks change it."""
    folder = was.dials.log_dir if was.dials is not None else None
    return only(os.path.normpath(os.path.join(folder, log_name()))) if folder else nothing


def grown(was: State, after: State) -> Explains:
    """The dials file gained the namespace of a policy or more, and says all else as before. The root policy's
    territory may have gained patterns too: a project can list each policy there by its path."""
    root = next(
        (one for one, path in was.policies.items() if was.dials and path == was.dials.root_policy), ""
    )

    def explains(path: str, old: str | None, new: str | None) -> bool:
        before, now = _namespaces(old), _namespaces(new)
        added = [name for name in now if name not in before and name in after.policies and "." not in name]
        listed, wanted = (_patterns(held.get(root)) for held in (before, now))
        more = [pattern for pattern in wanted if pattern not in listed]
        same_order = [pattern for pattern in wanted if pattern in listed] == listed
        if more and same_order and not any(str(pattern).startswith("!") for pattern in more):
            added.append(f"{root}.territory")
        return bool(added) and settings_but(*added)(path, old, new)

    return explains


def _namespaces(text: str | None) -> dict[str, object]:
    try:
        held: object = yaml.safe_load(text or "")
    except (yaml.YAMLError, ValueError, RecursionError):  # such as a date that no calendar has
        return {}
    return {str(name): value for name, value in held.items()} if isinstance(held, dict) else {}


def _patterns(namespace: object) -> list[object]:
    held = namespace.get("territory") if isinstance(namespace, dict) else None
    return held if isinstance(held, list) else []
