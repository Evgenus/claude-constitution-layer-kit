"""What the checks of the module's setup and the judges of its scenarios read: the module's own dials, through
the gate's own reader; what the shell gate does to a command, by the gate's own reading and matching; the
Markdown files the list scan covers, by its own matching; and the CI files that name the scan. The scripts
of the module run in a copy before a session and behind the fence after one, so that what they say is what
the gate says."""

from __future__ import annotations

import re
from collections.abc import Mapping, Sequence

from constitution_layer_kit.diagnose import dials as shared_dials
from constitution_layer_kit.diagnose.project import Project
from constitution_layer_kit.errors import ConfigurationFailure
from constitution_layer_kit.repository import is_markdown

from . import checks, modes
from . import dials as own_dials
from .model import DEFAULT_DESTRUCTIVE, DEFAULT_READER_LISTS, InteractionDials, Key

GATE = "check-destructive.sh"
SCAN = "check-list-handles.sh"
SESSION_START = "session-start.sh"
CAP = 10_000  # the platform's cap on a hook's plain stdout, in characters


# Items of plain prose, such as a list holds where nobody keyed it: a form of `handles` that takes one of
# them takes plain words as a key, so the scan passes such a list.
PLAIN_ITEMS = (
    "the stock is counted each Monday",
    "The ledger stays in the office",
    "a plain item with no key",
    "Plain words",
    "x",
)


RELAYS = "K1"  # the check that passes on the gate's own line where the module refuses its settings
WITHOUT = "the shell gate examines nothing and the list scan claims nothing"  # with no dials file


def as_written(project: Project) -> Mapping[str, object]:
    """The module's settings as they stand in the dials file, before the module reads them."""
    return shared_dials.as_written(project, RELAYS, WITHOUT)


def own(project: Project) -> InteractionDials:
    """The module's dials. Settings the module refuses stop the check that reads them: K1 gives the line."""
    return shared_dials.own(project, own_dials.parse, RELAYS, WITHOUT)


def severity_warns(project: Project) -> bool:
    return project.dials is not None and project.dials.severity.value == "warn"


def stopped(found: InteractionDials, command: str) -> list[Key]:
    """The keys of the findings that the shell gate gives on a command under these dials: D1 for an entry
    it matches, D2 or D4 where it cannot read the command to its end. None, where the command passes."""
    try:
        _, findings = modes._read(found, command)
    except ConfigurationFailure:
        return []
    return [Key(finding.key) for finding in findings]


def plain(entry_words: Sequence[str], flags: Sequence[str]) -> str:
    """The plain command of an entry: its words, with its first flag where it lists any."""
    return " ".join((*entry_words, *flags[:1]))


def probes(found: InteractionDials) -> list[str]:
    """The plain commands of the list and of the default one, each entry's words with each of its flags or
    alone where it has none; and each of them behind each default wrapper and shell, bare and with each of
    its valued options, as a session may write it."""
    plain_ones: list[str] = []
    for entry in (*found.destructive, *DEFAULT_DESTRUCTIVE):
        for flag in entry.flags or ("",):
            plain_ones.append(plain(entry.command, (flag,) if flag else ()))
    made = list(plain_ones)
    for command in dict.fromkeys(plain_ones):
        for wrapper in DEFAULT_READER_LISTS.wrappers:
            for option in (
                (),
                *((each,) for each in wrapper.with_value),
            ):  # bare, and with each valued option
                given = [*wrapper.command, *(word for each in option for word in (each, "1"))]
                made.append(" ".join([*given, *(["1"] * wrapper.positionals), command]))
        for shell in DEFAULT_READER_LISTS.shells:
            for option in ((), *((each,) for each in shell.with_value)):
                valued = "".join(f" {each} x" for each in option)
                made.append(f"{shell.command}{valued} {shell.command_flags[0]} '{command}'")
    return list(dict.fromkeys(made))


def lost(before: InteractionDials, after: InteractionDials) -> list[str]:
    """The commands that the gate stopped under the first dials and lets pass under the second."""
    if before == after:
        return []
    return [
        command
        for command in probes(before)
        if Key.D1 in stopped(before, command) and Key.D1 not in stopped(after, command)
    ]


def documents(project: Project) -> list[str]:
    """The Markdown files that git lists, tracked and untracked, the ignored ones aside: those the list scan
    reads."""
    listed = project.git("ls-files", "-z", "--cached", "--others", "--exclude-standard").split("\0")
    return sorted({path for path in listed if path and is_markdown(path) and (project.root / path).is_file()})


def takes_plain_words(handle: str, items: Sequence[str] = PLAIN_ITEMS) -> str | None:
    """The first item of plain prose that a form of `handles` takes as a handle, as the scan matches a form;
    None where it takes none."""
    try:
        form = re.compile(handle)
    except re.error:
        return None
    return next((item for item in items if checks.handled(item, [form])), None)
