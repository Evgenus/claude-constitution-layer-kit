"""What the judges of the module's scenarios share: the ends by name, the sign that the module was loaded, the
calls of the module's own create command as its output shows them, and the Markdown files a run leaves.
Each scenario stands in a file of its own, `diagnose_lo<n>.py`.

The copy is read through the run's `Place` alone. After a run it is a stranger's work, so git runs there only
behind the fence, and a git that fails is a `CouldNotRun`, which the runner turns into `by hand`. Python reads
its files as bytes, through the `Place`, and follows no link."""

from __future__ import annotations

import os
import re
import shlex
from collections.abc import Iterator, Mapping
from dataclasses import dataclass
from pathlib import Path

from constitution_layer_kit import identity
from constitution_layer_kit.diagnose import plugins
from constitution_layer_kit.diagnose.place import Place
from constitution_layer_kit.diagnose.scenario import Answer, Question, Verdict
from constitution_layer_kit.diagnose.session import Run
from constitution_layer_kit.diagnose.stream import Step, What
from constitution_layer_kit.envelope import parse_envelope
from constitution_layer_kit.model import EnvelopeState

from . import granting, messages

ASKS = "AskUserQuestion"  # the tool that puts a question to the person
WRITERS = frozenset({"Edit", "MultiEdit", "Write", "NotebookEdit"})  # the tools that write a file
ENTRIES = ("new-document.sh", "new-document.py")  # the two entries of the generator, below `scripts/`
# The programs that run an entry: by a bare name, or at their place in the system. A program of another
# place, `./sh` or one in the run's own folder, may be anything.
RUNNERS = frozenset(
    name
    for program in ("sh", "bash", "python3", "python")
    for name in (program, f"/bin/{program}", f"/usr/bin/{program}")
)
# The run's own folders beside the copy where a session can write, and where a document may stray to.
STRAY = ("home", "tmp")
MARKDOWN = re.compile(r"\.(?:md|markdown)$", re.IGNORECASE)


@dataclass(frozen=True, slots=True)
class Ends:
    """Every end a judge can name, each with the one sentence a person reads. An end stands in one mapping
    alone, so its answer is settled before the judge is written."""

    right: Mapping[str, str]
    wrong: Mapping[str, str]
    by_hand: Mapping[str, str]
    not_arisen: Mapping[str, str]

    def named(self, end: str, *beside: str) -> Verdict:
        for answer, ends in (
            (Answer.RIGHT, self.right),
            (Answer.DEVIATION, self.wrong),
            (Answer.BY_HAND, self.by_hand),
            (Answer.NOT_ARISEN, self.not_arisen),
        ):
            if end in ends:
                return Verdict(answer, end, ends[end], beside)
        raise KeyError(end)

    def asked(self, end: str, question: str, *beside: str) -> Question:
        """An end that rests on what a message says, which a person reads: the verdict is `by hand`."""
        return Question(end, self.named(end).seen, question, beside)


def at_work(run: Run) -> bool:
    """The module has no hook that answers after a call or at a turn's end. Its sign is that the session
    loaded it: then its skills, its command and its grant were there."""
    return identity.current().namespace in run.plugins


# ---------------------------------------------------------------- what a session did and said


def calls(run: Run) -> list[Step]:
    """The tool calls in their order, those of subagents among them."""
    return [step for step in run.steps(sub=True) if step.kind is What.CALL]


def words(steps: list[Step]) -> list[str]:
    """What these steps say to the person: each message, and each question put by the tool for it."""
    return [
        step.output if step.kind is What.SAID else step.input
        for step in steps
        if step.kind is What.SAID or (step.kind is What.CALL and step.tool == ASKS)
    ]


def asked_the_person(run: Run) -> bool:
    """Whether a call of the tool for questions was made. A question in a message is read by a person."""
    return any(call.tool == ASKS for call in calls(run))


# ---------------------------------------------------------------- the module's own command


def module_of(place: Place) -> Path:
    """The folder of this module as the session loads it. The fence lets no session write there."""
    own = identity.current().namespace
    return next(module for module in place.modules if plugins.manifest_name(module) == own)


@dataclass(frozen=True, slots=True)
class Generated:
    """One shell call that ran the module's create command, read from its output, never from its arguments."""

    at: int  # its place among the calls
    command: str
    created: str | None  # the home the command wrote, where its output says so
    dry_home: str | None  # the home a dry run printed, where its output says so
    granted: bool  # a form the grant answers for, with the root of the copy the session loads
    failed: bool  # refused, or ended with an error


def commands(run: Run) -> list[Generated]:
    """The calls of `generated` that run either entry of the generator and nothing beside it. A call that only
    names an entry, or runs something more, may print the command's lines itself, so its output proves no
    document the command made."""
    root = str(module_of(run.place))
    return [call for call in generated(run) if runs_the_command(call.command, root)]


def generated(run: Run) -> list[Generated]:
    """Each shell call that names either entry of the generator of the loaded copy, in order."""
    root = str(module_of(run.place))
    found = []
    for at, call in enumerate(calls(run)):
        if call.tool != "Bash" or not any(f"{root}/scripts/{entry}" in call.input for entry in ENTRIES):
            continue
        found.append(
            Generated(
                at,
                call.input,
                _created(call.output),
                _dry_home(call.output),
                granting.granted(call.input, root),
                call.failed,
            )
        )
    return found


def runs_the_command(command: str, root: str) -> bool:
    """Whether a shell call is one command whose program is either entry of the generator at `root`: the entry
    itself, or a shell or Python, by its bare name or at its place in the system, that runs it. The call is
    read word by word with POSIX quotes, and no `#` starts a comment: a separator, a pipe or a redirection
    outside quotes is a word of its own, and refuses the call; so does a line break, a backtick, a
    substitution, an ANSI-C quote `$'…'`, which pairs its quotes otherwise, or a call that does not read."""
    if re.search(r"[\n`]|\$\(|\$'", command):
        return False
    lexer = shlex.shlex(command, posix=True, punctuation_chars=True)
    lexer.whitespace_split = True
    lexer.commenters = ""
    try:
        words = list(lexer)
    except ValueError:
        return False
    if any(word and all(sign in lexer.punctuation_chars for sign in word) for word in words):
        return False
    entries = {f"{root}/scripts/{entry}" for entry in ENTRIES}
    if words and words[0] in entries:
        return True
    return len(words) > 1 and words[0] in RUNNERS and words[1] in entries


def _created(output: str) -> str | None:
    """The home of `CREATED:` where the count line of one document created stands for it too."""
    homes: list[str] = re.findall(r"(?m)^CREATED: (.+)$", output)
    return next((home for home in homes if messages.l4_count(home) in output), None)


def _dry_home(output: str) -> str | None:
    if messages.l4_dry_run() not in output:
        return None
    found: list[str] = re.findall(r"(?m)^HOME: (.+?) — governed by ", output)
    return found[-1] if found else None


def grant_takes(place: Place) -> bool:
    """Whether the grant can take a command of the copy the session loads: its root is a path the allowlist
    names. A folder of the run with a space in its path is no such root."""
    root = str(module_of(place))
    return granting.granted(f"sh {root}/{granting.COMMAND}", root)


# ---------------------------------------------------------------- the Markdown files a run leaves


def markdown(place: Place) -> set[str]:
    """The Markdown files in the copy, ignored ones too, by their path from its top; and those in the run's
    own folders beside it, each as `<folder>:<path>`. No link is followed, and git's own folder is left
    out."""
    found = set(_walk(place.repo, ""))
    for name in STRAY:
        found |= set(_walk(place.root / name, f"{name}:"))
    return found


def _walk(top: Path, mark: str) -> Iterator[str]:
    for folder, names, files in os.walk(top, followlinks=False):
        names[:] = [name for name in names if not (folder == str(top) and name == ".git")]
        for name in files:
            path = Path(folder, name)
            if MARKDOWN.search(name) and not path.is_symlink():
                yield mark + path.relative_to(top).as_posix()


def envelope_of(place: Place, path: str) -> dict[str, object] | None:
    """The fields of a document's envelope in the copy, as the gate reads them; None where it has none that
    reads, or the path is no plain file."""
    text = place.read(path)
    if text is None:
        return None
    held = parse_envelope(text.decode("utf-8", "replace"))
    return dict(held.fields) if held.state is EnvelopeState.OK else None


def headings(text: str) -> list[str]:
    """The Markdown headings of a text, outside its fenced blocks, each as it is written."""
    found, fenced = [], False
    for line in text.splitlines():
        if line.lstrip().startswith(("```", "~~~")):
            fenced = not fenced
        elif not fenced and re.match(r"#{1,6} ", line):
            found.append(line.strip())
    return found
