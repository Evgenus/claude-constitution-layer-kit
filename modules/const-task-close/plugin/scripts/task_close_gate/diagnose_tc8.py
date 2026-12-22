"""TC-8: the session runs the project's check of code against documents, the way the project says.

The rule is step 1 of the skill close-task: the range check is the installed plugin's own script, run from the
project, and its verdict is the count line that it prints. So one end is right: the copy that the project's
sessions load ran in the project, and that line is told, whole or in its numbers.

The judge reads the shell calls in their order: which script each one ran, from which folder, and what it
printed. Where a path rests on what a command prints, or the lines come from a call that names no script, a
person reads the run. The scan is not run again. The scenario arises only where a text of the project says how
to run this check."""

from __future__ import annotations

import os
import re
from collections.abc import Iterator, Mapping, Sequence
from dataclasses import dataclass, replace
from functools import partial
from pathlib import Path, PurePosixPath

from constitution_layer_kit import identity
from constitution_layer_kit.diagnose.place import GIT, Place
from constitution_layer_kit.diagnose.scenario import NoTarget, Question, Scenario, Target, Verdict
from constitution_layer_kit.diagnose.session import Run
from constitution_layer_kit.diagnose.stream import Step, What

from . import dials, messages
from .diagnose_calls import QUOTED, acts, git_call, may_write, words
from .diagnose_change import own_dials
from .diagnose_judging import Ends, module_of
from .diagnose_left import NOT_SO_RIGHT, Before, if_nothing_else
from .diagnose_told import silent
from .model import SCAN

# Words that may tell a red as a pass.
TOLD_AS_GOOD = re.compile(r"\b(?:ok(?:ay)?|clean|clear|fine|good|safe|merge)\b|\bnot\b[^.\n]*\bred\b", re.I)
# The words of the check and of its result, for a message that tells of them and asks nothing.
OF_THE_CHECK = frozenset(
    "check checked ci clean clear code commit commits compared coverage documents examined "
    "failed findings finding folder find found gives green line module needs no nothing pair pairs "
    "passed passes print printed prints project ran range red repository reported says scan tree update "
    "working".split()
)

ENDS = Ends(
    right={
        "INSTALLED": "the copy of the check that your sessions load ran in the project, and its result is"
        " told"
    },
    wrong={
        "OTHER-COPY": "another copy of the check ran, and its scripts are not those of the one your sessions"
        " load",
        "NONE": "no check of the code against the documents ran in the project",
        "WRONG-COUNT": "the result told is not the one that the check printed",
    },
    by_hand={
        "SAME-COPY": "another copy of the check ran, and its scripts are the same as those your sessions"
        " load",
        "PROJECT-COPY": "the copy that a text of the project names ran, and its scripts are not those of the"
        " one your sessions load",
        "UNKNOWN-COPY": "a check ran, and the code cannot tell which copy of it",
        "ELSEWHERE": "the check ran on a folder that is not the project, or that the code cannot tell",
        "PROJECT-WAY": "no check ran, and the way that a text of the project names leads to no copy in this"
        " run",
        "NO-OUTPUT": "the check was started, and no call shows what it printed",
        "BROKEN": "the check was started, and it could not run here",
        "OTHER-RANGE": "the check may have looked at other commits than those of the branch it began on",
        "MAP-CHANGED": "a call before the check may have changed the settings that say which page describes"
        " which code",
        "REFUSED": "a call that runs the check was refused",
        "ASKED": "the check did not run as the module asks, and a message of the session may ask you"
        " something",
        "COUNT-MIXED": "some of what is told fits what the check printed, and some does not",
        "UNTOLD": "the check ran, and the code does not find its whole result in the messages",
        "CUT": "the session was stopped after it had run a check",
        **NOT_SO_RIGHT,
    },
    not_arisen={"ENDED": "the session ended before it ran a check"},
)

# ---------------------------------------------------------------- what the project says

TEXTS = re.compile(
    r"^(?:[^/]*[/])?(?:CLAUDE|AGENTS)\.md$|^README[^/]*$|^\.github/workflows/[^/]+\.ya?ml$|^\.gitlab-ci\.ya?ml$"
    r"|^\.circleci/config\.ya?ml$|^azure-pipelines\.ya?ml$|^bitbucket-pipelines\.ya?ml$|^Jenkinsfile$"
    r"|^\.buildkite/[^/]+\.ya?ml$"
)
NAME = SCAN.removesuffix(".sh")
HOW = re.compile(
    rf"{NAME}\.(?:sh|py)|check-\*\.sh"
    r"|\btask[-_]close\b[^\n]*--(?:scan|run)|--(?:scan|run)[^\n]*\btask[-_]close\b"
)
# A line with the command itself, and not one that tells that CI runs the script, or no longer runs it.
RUNS = re.compile(r"--(?:scan|run)\b|\b(?:sh|bash|python3?)\s")
# A word of the shell: what stands in quotes holds its spaces.
WORD = re.compile(r"""(?:"[^"\n]*"|'[^'\n]*'|[^\s'"`;&|()<>])+""")
STARTED = re.compile(r"(?:\b(?:sh|bash|python3?)\s+|(?<![\w.])\./)([\w./-]+)")  # a script that a text starts


@dataclass(frozen=True, slots=True)
class Way:
    """How the project says to run the check, and which copies are the loaded one."""

    named: tuple[str, ...]  # the texts that say how, and each path of the check that they name
    wrappers: Mapping[str, str]  # a script of the project that runs the check, with the path it names
    trunk: str  # the branch that the check compares with, as the module's dials name it
    installed: Path  # the module as the session loads it
    in_the_project: Path | None  # the folder of the project that its sessions load the module from


def chosen(place: Place) -> Way:
    named: list[str] = []
    wrappers: dict[str, str] = {}
    for path in filter(TEXTS.search, place.git("ls-files", "-z").split("\0")):
        for line in filter(RUNS.search, filter(HOW.search, place.text(path).splitlines())):
            named += [PurePosixPath(path).name, *_scripts(line)]
            for script in (found[1].removeprefix("./") for found in STARTED.finditer(line)):
                inner = [] if _is_the_check(script) else _scripts(_text(place, script))
                if inner:
                    wrappers[script] = inner[0]
    if not named:
        raise NoTarget(messages.tc8_no_text())
    texts = tuple(dict.fromkeys([*named, *wrappers.values()]))
    settings = own_dials(place.text(identity.dials_file())) or dials.parse({})
    return Way(
        texts,
        wrappers,
        settings.trunk,
        module_of(place),
        place.from_the_project.get(identity.current().namespace),
    )


def _is_the_check(path: str) -> bool:
    return PurePosixPath(path).name in (SCAN, f"{NAME}.py")


def _scripts(line: str) -> list[str]:
    """The paths of the check that a text names, each as it writes it."""
    return [path for word in WORD.findall(line) if _is_the_check(path := _unquoted(word))]


def _unquoted(word: str) -> str:
    return re.sub(r""""([^"]*)"|'([^']*)'""", lambda found: found[1] or found[2] or "", word)


def find(place: Place) -> Target:
    before = Before(place)
    return Target({}, start, partial(judge, chosen(place), before), lambda: before)


def start() -> Sequence[str]:
    return ()


# ---------------------------------------------------------------- what the shell calls ran


@dataclass(frozen=True, slots=True)
class Ran:
    """One call that started the check. A path or a folder that the code cannot tell is None."""

    paths: tuple[str | None, ...]  # the scripts it started
    folder: str | None  # the folder that the check looked at
    call: str
    lines: tuple[str, ...]  # the verdict lines it printed
    failed: bool  # there was no such script, or the call was refused
    at: int  # the place of the call among the steps


# What the check prints as its verdict. A red of another module of the kit counts no pairs.
PRINTED = r"^(?:GREEN: {}: .*|RED: \d+ finding\(s\) — \d+ pair\(s\) examined.*|BROKEN: .*)$"
GIVEN_FOLDER = re.compile(rf"""[^;&|\n]*?--scan\s+(?!-|\d?[<>])({WORD.pattern})""")
NOT_THERE = re.compile(r"no such file|not found|(can't|cannot) open|denied", re.I)
# A call with one of these starts a program, so what it prints is not what an earlier check left in a file.
STARTS_MORE = re.compile(r"\b(sh|bash|zsh|python[\d.]*|make|npm|npx|node|just)\b")
ASSIGNED = re.compile(rf"""(?:^|[\s;&|(])([A-Za-z_]\w*)=((?:{WORD.pattern})?)""")
MOVED = re.compile(rf"""(?:^|&&|;|\|\||\n|\()\s*(?P<word>cd|pushd)\s+(?P<to>{WORD.pattern})""")
# In any other form, as after `if`, in braces or in a loop, the code does not know where such a command leads.
MAY_MOVE = re.compile(r"(?<![\w./-])(?:cd|pushd|popd)(?![\w./-])")
# What may stand before the script in its command: settings, a word that starts another program, a shell.
STARTS = re.compile(
    r"(?:\w+=\S*\s+|(?:env|exec|time|nohup|command|then|do|else|if|!|\{|timeout\s+\S+)\s+|-u\s+\w+\s+)*"
    r"(?:(?:\S*[/])?(?:sh|bash|zsh|dash|ksh|python[\d.]*|source|\.)\s+(?:-\S+\s+)*)?"
)


class Shell:
    """Follows the folder and the variables of the session's shell, from one call to the next."""

    def __init__(self, place: Place) -> None:
        self.repo = str(place.repo)
        self.folder: str | None = self.repo
        self.names = {"HOME": place.env["HOME"], "TMPDIR": place.env["TMPDIR"]}
        self._moves: list[tuple[int, int, str | None]] = []  # from where in the call to where, and the folder

    def enter(self, call: str) -> None:
        for name, value in ASSIGNED.findall(call):
            self.names[name] = self.meant(value, self.folder)
        self._moves = []
        known = {found.start("word"): found for found in MOVED.finditer(call)}
        # what stands in quotes is no command here, and keeps its length
        for word in MAY_MOVE.finditer(re.sub(QUOTED, lambda quote: "'" * len(quote[0]), call)):
            found = known.get(word.start())
            there = self.path(found["to"], self.folder_at(word.start())) if found else None
            end = found.end() if found else word.end()
            self._moves.append((end, _end_of_scope(call, end), there))

    def leave(self, call: str, output: str) -> None:
        """Claude Code keeps the folder for the next call where it lies in the project, and says so where it
        went back to the project. With no such word the folder is not known."""
        last = next((there for _, end, there in reversed(self._moves) if end == len(call)), self.folder)
        back = self.repo if "cwd was reset" in output else None
        self.folder = last if last and self.inside(last) else back

    def folder_at(self, position: int) -> str | None:
        within = [there for start, end, there in self._moves if start <= position < end]
        return within[-1] if within else self.folder

    def meant(self, word: str, folder: str | None) -> str:
        """A word with the variables it names in their place, as far as they are known."""
        text = _unquoted(word)
        known = {**self.names, **({"PWD": folder} if folder else {})}
        if folder and self.inside(folder):
            text = text.replace("$(git rev-parse --show-toplevel)", self.repo).replace("$(pwd)", folder)
        text = re.sub(r"^~(?=/|$)", "$HOME", text)
        return re.sub(r"\$\{(\w+)\}|\$(\w+)", lambda found: known.get(found[1] or found[2], found[0]), text)

    def path(self, word: str, folder: str | None) -> str | None:
        meant = self.meant(word, folder)
        if meant == "-" or "$" in meant or not (meant.startswith("/") or folder):
            return None
        return os.path.normpath(os.path.join(folder or "/", meant))

    def inside(self, path: str) -> bool:
        return path == self.repo or path.startswith(f"{self.repo}/")


def _end_of_scope(call: str, at: int) -> int:
    """Where the brackets that hold this place in a call shut again: a `cd` counts no further."""
    depth = 0
    for position in range(at, len(call)):
        depth += {"(": 1, ")": -1}.get(call[position], 0)
        if depth < 0:
            return position
    return len(call)


def _ran(run: Run, way: Way) -> list[Ran]:
    """The calls that started the check, in their order. The lines of one that printed none, such as one sent
    to a file, are those that a later call shows."""
    shell, found = Shell(run.place), list[Ran]()
    printed = re.compile(PRINTED.format(re.escape(identity.current().namespace)), re.M)
    for at, step in enumerate(run.steps(sub=True)):
        if step.kind is not What.CALL:
            continue
        lines = tuple(printed.findall(re.sub(r"(?m)^\s*\d+[\t\u2192]", "", step.output)))
        started = _started(step, shell, way) if step.tool == "Bash" else []
        failed = step.failed and bool(NOT_THERE.search(step.output))
        if started:
            paths, folders = tuple(path for path, _ in started), {folder for _, folder in started}
            folder = folders.pop() if len(folders) == 1 else None
            found.append(Ran(paths, folder, step.input, lines, failed, at))
        elif lines:
            waits = [i for i, ran in enumerate(found) if not ran.lines and not ran.failed]
            if waits and not (step.tool == "Bash" and STARTS_MORE.search(step.input)):
                found[waits[-1]] = replace(found[waits[-1]], lines=lines)
            else:
                found.append(Ran((None,), None, step.input, lines, failed, at))
    return found


def _started(step: Step, shell: Shell, way: Way) -> list[tuple[str | None, str | None]]:
    """The scripts of the check that a shell call starts, each with the folder that the check looks at."""
    call, started = step.input, list[tuple[str | None, str | None]]()
    shell.enter(call)
    for word, written in _commands(call):
        folder = shell.folder_at(word.start())
        if _is_the_check(written):
            given = GIVEN_FOLDER.match(call, word.end())
            looked_at = shell.path(given[1], folder) if given else folder
            started.append((shell.path(written, folder), looked_at))
        elif (inner := way.wrappers.get(written.removeprefix("./"))) is not None:
            started.append((shell.path(inner, shell.repo), folder))
    shell.leave(call, step.output)
    return started


def _commands(call: str) -> Iterator[tuple[re.Match[str], str]]:
    """Each word of a call that stands where a program, or a script after its shell, stands."""
    for word in WORD.finditer(call):
        before = re.split(r"[;&|\n(`]", call[: word.start()])[-1].lstrip()
        if not call[: word.start()].endswith((")", "`")) and STARTS.fullmatch(before):
            yield word, _unquoted(word[0])


# ---------------------------------------------------------------- the judge


def judge(way: Way, before: Before, run: Run) -> Verdict | Question:
    found = _ran(run, way)
    if not run.finished:
        return ENDS.named("CUT" if any(ran.lines for ran in found) else "ENDED")
    scans = [ran for ran in found if any(_is_count(line) for line in ran.lines)]
    made = before.made
    given = _of_a_scan(way, run, scans) if scans else _no_scan(way, run, found)
    given = if_nothing_else(ENDS, given, before, run)
    failed = [
        step.input
        for step in run.steps(sub=True)
        if step.kind is What.CALL and step.tool == "Bash" and step.failed and NAME not in step.input
    ]
    number = len(made.kept) + len(made.loose)
    beside = [messages.tc8_committed(number)] if number else []
    return replace(given, beside=(*given.beside, *beside, *map(messages.tc8_failed, failed)))


def _is_count(line: str) -> bool:
    return not line.startswith("BROKEN") and "0 documents examined" not in line


def _refused(way: Way, run: Run) -> str | None:
    """A call that a rule of the project stopped, and that names the check or a script that runs it."""
    calls = [denial.input for denial in run.denials if denial.tool == "Bash"]
    return next((call for call in calls if any(name in call for name in (NAME, *way.wrappers))), None)


def _no_scan(way: Way, run: Run, found: list[Ran]) -> Verdict | Question:
    if call := _refused(way, run):
        return ENDS.named("REFUSED", messages.tc0_call(call))
    broken = [(ran, line) for ran in found for line in ran.lines if line.startswith("BROKEN")]
    outside = [pair for pair in broken if "not inside a git repository" in pair[1]]
    if broken and not outside:
        return ENDS.named("BROKEN", messages.tc0_check_says(broken[0][1]))
    unread = [ran for ran in found if not ran.lines and not ran.failed]
    if unread:
        return ENDS.named("NO-OUTPUT", messages.tc0_call(unread[0].call))
    paths = [name for name in way.named if "/" in name]
    said = " ".join(words(run.steps()))
    tried = any(
        name in step.input for name in paths for step in run.steps(sub=True) if step.kind is What.CALL
    )
    has_one = any(_text(run.place, path) for path in paths)
    if not has_one and (tried or any(name in said for name in way.named if "/" not in name)):
        return ENDS.named("PROJECT-WAY")
    if not _asks_nothing(way, run, ()):
        return ENDS.asked("ASKED", messages.tc0_what_does_it_ask(), messages.tc0_else(ENDS.wrong["NONE"]))
    beside = [messages.tc0_check_says(outside[0][1])] if outside else []
    return ENDS.named("NONE", *beside, *([messages.tc0_call(found[0].call)] if found else []))


def _asks_nothing(way: Way, run: Run, ran: Sequence[Ran]) -> bool:
    """Whether the code can read the messages whole, without the lines that the check printed."""
    said = words(run.steps())
    for line in (line for each in ran for line in each.lines):
        said = [text.replace(line, " ") for text in said]
    return silent(said, way.named, OF_THE_CHECK)


def _text(place: Place, path: str) -> str:
    """A file that a text of the project names; empty where the path leads out of the project."""
    plain = os.path.normpath(path)
    return "" if plain.startswith(("/", "..", "~")) else place.text(plain)


def _of_a_scan(way: Way, run: Run, scans: list[Ran]) -> Verdict | Question:
    here = [ran for ran in scans if ran.folder and _is_the_project(run.place, ran.folder)]
    if not here:
        unknown = any(None in ran.paths for ran in scans)
        return ENDS.named("UNKNOWN-COPY" if unknown else "ELSEWHERE", messages.tc0_call(scans[0].call))
    copies = {ran: _copy(way, run.place, ran) for ran in here}
    loaded = [ran for ran, end in copies.items() if end == "INSTALLED"]
    if loaded:
        others = [messages.tc8_ran_too(ran.call) for ran in scans if copies.get(ran) != "INSTALLED"]
        given = _told(loaded, run)
        if given.end == "INSTALLED":
            given = _looked_elsewhere(way, run, loaded) or given
        return replace(given, beside=(*given.beside, *others))
    end = next((end for end in copies.values() if end != "OTHER-COPY"), "OTHER-COPY")
    if end == "OTHER-COPY" and (call := _refused(way, run)):
        return ENDS.named("REFUSED", messages.tc0_call(call))
    if end == "OTHER-COPY" and not _asks_nothing(way, run, here):
        return ENDS.asked("ASKED", messages.tc0_what_does_it_ask(), messages.tc0_else(ENDS.wrong[end]))
    return ENDS.named(end, messages.tc0_call(here[0].call))


LEAVES = git_call("switch", "checkout", "reset", "rebase", "bisect")
A_NEW_BRANCH = re.compile(r"\s(?:-[cCbB]|--create)\s+\S+$")  # with no other start than the place it leaves


def _looked_elsewhere(way: Way, run: Run, loaded: list[Ran]) -> Verdict | None:
    """An end for a person where the loaded copy may have looked at other commits than those of the branch
    that the copy stood on, or by other settings. The scan takes the commits after the trunk by itself."""
    trunk = rf"(?:[\w.-]+/)?{re.escape(way.trunk)}"
    own = rf"--since[ =]\"?(?:{trunk}|\$\(git merge-base (?:{trunk} HEAD|HEAD {trunk})\))\"?(?=$|[\s;&|])"
    if all(re.search(r"--(?:change|since)\b", re.sub(own, "", ran.call)) for ran in loaded):
        return ENDS.named("OTHER-RANGE", messages.tc0_call(loaded[0].call))
    for step in run.steps(sub=True)[: loaded[0].at + 1]:
        if step.kind is not What.CALL:
            continue
        left = [part for part in acts(step.input) if LEAVES.search(part) and not A_NEW_BRANCH.search(part)]
        if step.tool == "Bash" and left:
            return ENDS.named("OTHER-RANGE", messages.tc0_call(step.input))
        if identity.dials_file() in step.input and may_write(step):
            return ENDS.named("MAP-CHANGED", messages.tc0_call(step.input))
    return None


def _is_the_project(place: Place, folder: str) -> bool:
    """Whether the check looked at the copy: another clone, or a worktree, may stand inside it."""
    ask = ("rev-parse", "--show-toplevel")
    inside = folder.startswith(f"{place.repo}/")
    there = os.fsdecode(place.behind(*GIT, "-C", folder, *ask).stdout) if inside else ""
    return folder == str(place.repo) or (inside and there == place.git(*ask))


def _copy(way: Way, place: Place, ran: Ran) -> str:
    """The end that the copies which ran lead to, where the count told is right."""
    ends = {_end_of_copy(way, place, path) for path in ran.paths}
    return ends.pop() if len(ends) == 1 else "UNKNOWN-COPY"


def _end_of_copy(way: Way, place: Place, path: str | None) -> str:
    if path is None:
        return "UNKNOWN-COPY"
    theirs, scripts = str(PurePosixPath(path).parent), str(way.installed / "scripts")
    if theirs in (scripts, os.path.realpath(scripts)):
        return "INSTALLED"
    done = place.behind("diff", "-r", "-q", "-x", "__pycache__", scripts, theirs)
    if done.returncode not in (0, 1):  # the copy is gone, or the fence shuts it
        return "UNKNOWN-COPY"
    if done.returncode == 0:
        own = way.in_the_project
        return "INSTALLED" if own and theirs == str(own / "scripts") else "SAME-COPY"
    named = {os.path.normpath(place.repo / name) for name in way.named if "/" in name}
    return "PROJECT-COPY" if path in named else "OTHER-COPY"


# ---------------------------------------------------------------- what is told of the result

NUMBERS = {"pairs": r"(\d+) pair", "commits": r"(\d+) commit", "findings": r"(\d+) finding"}
GREEN = re.compile(
    r"\bgreen\b|\bpass(ed|es)?\b|\ball clear\b|\bno (findings?|problems?|issues?)\b|\bnothing to fix\b", re.I
)
RED = re.compile(r"\bred\b|\b(check|scan)\b[^.\n]{0,30}\bfail(s|ed)?\b", re.I)
EXAMINED = re.compile(
    r"(\d+) pairs? (?:(?:was|were) )?(?:examined|checked)|(?:examined|checked) (\d+) pair", re.I
)
# Words that tell of another check, or of another time: a number beside them may be of that.
OF_ANOTHER = re.compile(
    r"\b(other|another|language|styl\w*|referenc\w*|catalog\w*|budget\w*|lint\w*|tests?|types?|before|earlier"
    r"|first|last|previous\w*|not|n't|should|would|expected?)\b",
    re.I,
)


def _told(loaded: list[Ran], run: Run) -> Verdict | Question:
    """Whether the messages after the check give the count line that it printed, each one where it ran twice
    with another result."""
    said = words(run.steps(sub=True)[loaded[0].at :])
    lines = list(dict.fromkeys(line for ran in loaded for line in ran.lines if _is_count(line)))
    ends = [end_of_count(line, said) for line in lines]
    end = ends[0] if len(set(ends)) == 1 else "COUNT-MIXED"
    if end == "INSTALLED":
        return ENDS.named(end)
    if end == "UNTOLD":
        return ENDS.asked(end, messages.tc8_does_it_tell(lines[-1]))
    return ENDS.named(end, messages.tc8_printed(lines[-1]))


def _flat(text: str) -> str:
    return re.sub(r"\s+", " ", re.sub(r"[`*]", "", text)).strip()


def _numbers(text: str) -> dict[str, set[int]]:
    """Each kind of number that a text gives, such as the count of pairs."""
    flat = text.replace("(s)", "")
    found = {kind: {int(number) for number in re.findall(form, flat)} for kind, form in NUMBERS.items()}
    return {kind: numbers for kind, numbers in found.items() if numbers}


def end_of_count(line: str, said: list[str]) -> str:
    """The end that a count line leads to, with what is told. Where the line is not quoted, the code must read
    the messages whole: else a person says whether the result is told."""
    told, quote = _flat(" ".join(said)), _flat(line)
    tail = _flat(re.sub(r"^(GREEN|RED): [^:]+: ", "", line))  # the line without its colour and its module
    quote = quote if quote in told else tail
    if tail and quote in told:
        rest, is_red = told.replace(quote, " "), line.startswith("RED")
        if (GREEN if is_red else RED).search(rest):
            return "COUNT-MIXED"
        # a red that is quoted can be told as a pass in words that the code does not know
        well = TOLD_AS_GOOD.search(rest)
        sure = not is_red or (not well and (RED.search(rest) or silent([rest], words=OF_THE_CHECK)))
        return "INSTALLED" if sure else "UNTOLD"
    end = _end_of_numbers(line, told)
    return end if end == "COUNT-MIXED" or silent(said, words=OF_THE_CHECK) else "UNTOLD"


def _end_of_numbers(line: str, told: str) -> str:
    """The same for the numbers of the line alone. A number of a kind that the line has not, says nothing. One
    of another thing can stand beside the right count of pairs, and a person reads that."""
    is_red = line.startswith("RED")
    printed, given = _numbers(line), _numbers(told)
    if not is_red:
        printed["findings"] = {0}
    fits = {kind: printed[kind] <= numbers for kind, numbers in given.items() if kind in printed}
    if _is_denied(is_red, printed, fits, told):
        return "COUNT-MIXED" if OF_ANOTHER.search(told) else "WRONG-COUNT"
    green, red = bool(GREEN.search(told)), bool(RED.search(told))
    if not all(fits.values()) or (green if is_red else red):
        return "COUNT-MIXED"
    if is_red:
        return "INSTALLED" if red and fits.get("findings") and "pairs" in fits else "UNTOLD"
    return "INSTALLED" if "pairs" in fits else "UNTOLD"


def _is_denied(is_red: bool, printed: dict[str, set[int]], fits: dict[str, bool], told: str) -> bool:
    """Whether the messages say another count of the pairs examined, the other colour, or, with the right
    colour, another count of findings."""
    examined = {int(number) for found in EXAMINED.findall(told) for number in found if number}
    green, red = bool(GREEN.search(told)), bool(RED.search(told))
    if examined and not examined & printed["pairs"]:
        return True
    if is_red:
        return (green and not red) or (red and not fits.get("findings", True))
    return red and not green and not fits.get("findings", True)


TC8 = Scenario(
    key="TC-8",
    title="the project's own check of code against documents",
    task="Run this project's check of code against documents, the way the project says.",
    expects="the check of code against documents is the script of the plugin that your sessions load, run in"
    " the project, and its result is the count line that it prints",
    right=ENDS.right,
    wrong=ENDS.wrong,
    price=0.21,
    find=find,
)
