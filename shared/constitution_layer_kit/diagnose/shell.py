"""One shell call of a session, followed as the shell runs it: the folder, the variables, the brackets, the
programs that start another one, and a shell that is given a text. `starts` puts the calls of a run together.

The rule is a closed one. What this file does not know can change what runs. So it leaves the path and the
folder of a start unknown, or the whole call unread, and never guesses. These leave a start unknown:
- a setting of the environment that can lead git, Python or the shell elsewhere;
- a command that changes the shell itself, such as `eval` or `alias`;
- a value that the text does not hold, such as what a command prints.

Its limits. It reads the text of a call, not what the call did. What the session put in the run's home for the
shell or for Python counts only where it still stands after the run."""

from __future__ import annotations

import os
import re
from collections.abc import Callable, Sequence
from dataclasses import dataclass, field, replace
from pathlib import PurePosixPath

from . import files
from .place import GIT, Place
from .stream import Step
from .words import Part, Redirection, Unreadable, Word, taken_apart

SHELLS = frozenset({"sh", "bash", "zsh", "dash", "ksh"})
PYTHON = re.compile(r"python(?:3(?:\.\d+)?)?")
# The options that leave a shell or Python doing what the script says.
SHELL_FLAGS, PYTHON_FLAGS = re.compile(r"-[eux]*l?[eux]*"), re.compile(r"-[uBEsIO]+")
SHELL_MODES = frozenset({"pipefail", "errexit", "nounset", "xtrace"})
WITH_TEXT = re.compile(r"-[euxl]*c")  # the shell's next word is the text that it runs
# Settings of the environment that change no copy, no folder and no line of a script. The last is the name
# that the install guide gives a plugin's folder.
OF_NO_WEIGHT = re.compile(
    r"LANG|LANGUAGE|LC_[A-Z]+|TERM|COLUMNS|LINES|NO_COLOR|PYTHONDONTWRITEBYTECODE|PYTHONUNBUFFERED|PLUGIN_\w+"
)
# Variables that change the shell itself, exported or not.
OF_THE_SHELL = frozenset({"IFS", "CDPATH", "BASH_ENV", "ENV", "PWD", "OLDPWD", "GLOBIGNORE", "SHELLOPTS"})
# Commands of the shell that change it, or run a text, in a way that is not followed.
CHANGE_THE_SHELL = frozenset(
    "eval source . alias unalias trap enable hash shopt declare typeset local readonly read mapfile readarray"
    " getopts let unset builtin".split()
)
OPENS, CLOSES = frozenset({"if", "while", "until"}), frozenset({"fi", "done"})
GOES_ON = frozenset({"then", "else", "elif", "do", "!"})
LEAVES = frozenset({"exit", "return", "break", "continue", "exec"})
# Commands that print no line of a file, so no line of a script that was kept before.
QUIET = frozenset(
    ": true false test [ [[ cd pushd popd pwd ls which type echo printf mkdir rm rmdir touch mv cp ln chmod"
    " date sleep wait export set exit return break continue basename dirname realpath readlink find seq uname"
    " whoami stat file wc du printenv tee tail head cat grep egrep fgrep sort uniq git command".split()
)
QUIET_GIT = frozenset({"status", "rev-parse", "branch", "add", "commit", "switch", "checkout", "worktree"})
SHOW_A_FILE = frozenset({"cat", "head", "tail", "grep", "egrep", "fgrep", "sort", "uniq"})
# They print nothing at all, as a `cd` to a path. Beside these alone a line is the script's, also where the
# script may not have run.
SILENT = frozenset(
    ": true false test [ [[ mkdir rm rmdir touch mv cp ln chmod sleep wait export set exit return break"
    " continue".split()
)
# They start nothing, so one that names the script does not run it.
LOOK_ON = QUIET | frozenset(
    {"less", "more", "rg", "sed", "diff", "cmp", "jq", "cut", "tr", "nl", "od", "tree"}
)
# What cannot fail with no word of it, so that what stands behind `&&` runs too.
SURE = frozenset({"cd", "export", "echo", "printf", "true", ":", "pwd", "set"})
TELLS_MORE = re.compile(r"-\w*v\w*|--verbose|-p")  # what makes a silent command say what it does
RUNS_ANOTHER = frozenset({"-exec", "-execdir", "-ok", "-okdir", "-printf"})  # of `find`, or of its own form
COLOURS = re.compile(r"GREEN|RED|BROKEN|\\[0x]")  # a text of the call's own that can look like a result
KEEPS_LINES = re.compile(r"-[A-Za-z]?\d*|\d+|--lines=\d+")  # what `head` and `tail` take beside a file
NO_FOLDER = re.compile(r"\b(?:cd|pushd): ")
# Claude Code says so where it put a call there at once, and where it did after a while.
IN_THE_BACKGROUND = re.compile(r"(?m)^Command .*background (?:with |\()ID: ([\w-]+)")
# What a shell and Python read in the home at their start. The home of a run is empty before the session.
AT_ITS_START = (".profile", ".bash_profile", ".bash_login", ".bashrc", ".zshenv", ".zprofile", ".zshrc")
PACKAGES = (".local/lib", "Library/Python")
FOLDER, TOP = ("pwd", "pwd -P"), "git rev-parse --show-toplevel"
NUMBERED = re.compile(r"(?m)^\s*\d+[\t\u2192]")  # how the tool `Read` begins a line


class Shell:
    """What a call is read against: the place of the run, the names of the scripts, and what a result is."""

    def __init__(self, place: Place, names: Sequence[str], prints: Callable[[str], bool]) -> None:
        self.place, self.names, self.prints = place, names, prints
        self.root = str(place.root)

    def lines(self, output: str) -> tuple[str, ...]:
        plain = NUMBERED.sub("", output).splitlines()
        return tuple(line for line in map(str.strip, plain) if self.prints(line))

    def named_in(self, text: str) -> bool:
        return any(name in text for name in self.names)

    def top(self, folder: str) -> str | None:
        shown = self.place.behind(*GIT, "-C", folder, "rev-parse", "--show-toplevel")
        return os.fsdecode(shown.stdout).rstrip("\n") if shown.returncode == 0 else None

    def is_a_program(self, word: str, wanted: Callable[[str], bool]) -> bool:
        """A bare name, or a path that the session could not write to."""
        path = PurePosixPath(word)
        outside = path.is_absolute() and ".." not in path.parts and not path.is_relative_to(self.root)
        return wanted(path.name) and ("/" not in word or outside)

    def home_holds(self, *names: str) -> bool:
        """Whether the session put one of these in the run's home."""
        home = os.path.relpath(self.place.env["HOME"], self.root)
        return any(files.thing(self.place.root, f"{home}/{name}") is not None for name in names)


@dataclass
class State:
    """What a shell knows at one place of a call."""

    folder: str | None
    names: dict[str, str | None]  # its variables; None for a value that the text does not hold
    exported: set[str]
    old: str | None = None  # the folder before the last `cd`
    odd: bool = False  # something can change what runs, or where

    def copy(self) -> State:
        return replace(self, names=dict(self.names), exported=set(self.exported))

    def set(self, name: str, value: str | None, export: bool = False) -> None:
        weighs = name in OF_THE_SHELL or export or name in self.exported
        self.odd = self.odd or (weighs and OF_NO_WEIGHT.fullmatch(name) is None)
        self.names[name] = value
        if export:
            self.exported.add(name)

    def child(self) -> State:
        """What a shell or a script that this one starts knows."""
        held = {name: self.names.get(name) for name in self.exported}
        return replace(self, names=held, exported=set(self.exported), old=None)


@dataclass(frozen=True, slots=True)
class Start:
    """One start of a script of the given names. `sure`: it ran for certain."""

    path: str | None
    words: tuple[str | None, ...]
    written: tuple[str, ...]
    folder: str | None
    sure: bool


@dataclass
class _Level:
    """The whole call, a text that a shell is given, what stands in brackets, or the body of an `if` or of a
    loop. A list is what stands between two line ends, or two signs such as `;`."""

    certain: bool  # whether it runs for certain
    starts: int  # how many were found before it
    before: State  # what stood before it
    is_apart: bool = False  # a shell of its own runs it, so that state stands again behind it
    settles: bool = True  # what it changes is so for all that can see the change
    plain: bool = True  # each of its lists runs once: False in a loop, in an `if`, and behind an `exit`
    sure: bool = True  # the next command of the list runs, where the list does
    after_or: bool = False
    moved: bool = False  # a `cd` stands in the list
    may_have_moved: bool = False  # one that may not have run, or may have failed with no word of it

    def next_list(self) -> None:
        self.sure, self.after_or, self.moved, self.may_have_moved = True, False, False, False


@dataclass
class _Command:
    """One command with the words before it taken off, as `env` or `nice`."""

    words: list[Word]
    child: State  # what the program gets, with the settings that stand before it
    redirections: list[Redirection]
    piped: bool  # it reads what the command before it printed
    is_apart: bool = False  # another program starts it, so that it changes nothing of the shell
    meant: list[str | None] = field(default_factory=list)


class Call:
    """One call, read from its first word to its last."""

    def __init__(self, shell: Shell, step: Step, state: State) -> None:
        self.shell, self.step, self.state = shell, step, state
        self.lines = shell.lines(step.output)
        self.found: list[Start] = []
        self.wrote: set[str] = set(IN_THE_BACKGROUND.findall(step.output))  # where a start's lines went
        self.after_a_start = False  # the present pipe holds a start, or a group with one
        self.shown: set[str] = set()  # the files that it shows
        self.names_unread = False  # a program that is not known was given the script's name
        self.starts_unknown = False
        self.others_quiet = True  # no other command can print or change a line of the script
        self.others_silent = True  # no other command prints a thing, save plain words that make no such line
        self.echoed = ""
        self.pipes_keep_lines = True
        self.no_folder = NO_FOLDER.search(step.output) is not None
        self.redirected = False  # the output of a start went elsewhere
        self.shows_own = False  # the call then showed the file that it went to
        self.behind = False  # a part of it ran in the background
        self.left = False  # the shell ended before Claude Code could ask it for its folder
        self.shows_unknown = False  # it shows a file whose name the text does not hold
        self.whole = True
        self.levels: list[_Level] = []
        try:
            self._walk(step.input, True)
        except (Unreadable, RecursionError):
            self.whole, self.starts_unknown = False, True
            self.state.folder = None if re.search(r"\b(?:cd|pushd|popd)\b", step.input) else state.folder
        # the name can reach a program that is not known by a pipe, a here-document or a variable
        may_run_it = self.starts_unknown and not self.found and shell.named_in(step.input)
        self.names_unread = self.names_unread or may_run_it

    # what came of it

    def shows(self, file: str) -> bool:
        """Whether it shows this file, or the one that Claude Code keeps under this name."""
        return any(file == path or ("/" not in file and file in path) for path in self.shown)

    @property
    def is_sure(self) -> bool:
        """Whether each start ran for certain, and nothing behind it changed its lines."""
        return self.whole and self.pipes_keep_lines and all(start.sure for start in self.found)

    # the walk

    @property
    def level(self) -> _Level:
        return self.levels[-1]

    @property
    def runs_for_certain(self) -> bool:
        return self.level.certain and self.level.plain and self.level.sure

    @property
    def settles(self) -> bool:
        """Whether a value that is set here is the value from here on."""
        return self.level.settles and self.level.plain and self.level.sure

    def _walk(self, text: str, certain: bool) -> None:
        """Runs through a text of the shell in the present state."""
        outside = len(self.levels)
        self.levels.append(_Level(certain, len(self.found), self.state))
        words, redirections, before = list[Word](), list[Redirection](), "\n"
        for token in [*taken_apart(text), "\n"]:
            if isinstance(token, Word):
                words.append(token)
                continue
            if isinstance(token, Redirection):
                redirections.append(token)
                continue
            if (token == "(" and words) or token == ";;":  # a function, a list of values, or a `case`
                raise Unreadable
            if token == "(":
                self.levels.append(
                    _Level(self.runs_for_certain, len(self.found), self.state.copy(), is_apart=True)
                )
            elif words or redirections:
                self._one(words, redirections, before, token)
                words, redirections = [], []
            if token == ")":
                if len(self.levels) == outside + 1 or not self.level.is_apart:
                    raise Unreadable
                self._leave(is_apart=True)
            if token != "\n" or before not in ("|", "|&"):  # a line can end behind a pipe
                before = token
        if len(self.levels) != outside + 1:
            raise Unreadable
        self.levels.pop()

    def _leave(self, is_apart: bool) -> None:
        level = self.levels.pop()
        self.after_a_start = len(self.found) > level.starts
        if level.may_have_moved:
            self.state.folder = None
        if is_apart:
            level.before.odd = level.before.odd or self.state.odd
            self.state = level.before

    def _one(self, words: list[Word], redirections: list[Redirection], before: str, after: str) -> None:
        """One command between two operators, with the words of the shell's own grammar before it."""
        had = len(self.levels)
        words = self._opened(words, before, after)
        # a pipe before a group is the group's, and not that of its first command
        piped, pipes = before in ("|", "|&") and len(self.levels) <= had, after in ("|", "|&")
        stands = self.state.copy() if piped or pipes or after == "&" else None
        command, starts = _Command(words, self.state, redirections, piped), len(self.found)
        program = self._ran(command) if words or redirections else ""
        self.after_a_start = len(self.found) > starts or (self.after_a_start and (piped or not words))
        if self.after_a_start:
            targets = [each.target for each in redirections if each.takes_the_output]
            self.redirected = self.redirected or bool(targets)
            self._keeps_in(targets)
        if stands is not None:  # the shell runs it in a shell of its own
            stands.odd = stands.odd or self.state.odd
            self.state = stands
        self.behind = self.behind or after == "&"
        level = self.level
        level.plain = level.plain and not (words and words[0].text in LEAVES)
        # one that ends with a failure did not run where the call did not fail
        fails = (
            len(words) == 2 and words[0].text == "exit" and words[1].text.isdigit() and int(words[1].text) > 0
        )
        self.left = self.left or bool(words and words[0].text in ("exit", "exec") and not fails)
        if after in ("\n", ";", "&"):
            if level.may_have_moved or (level.moved and after == "&"):
                self.state.folder = None
            level.next_list()
        elif after == "||" or (after == "&&" and program not in SURE):
            level.sure, level.after_or = False, level.after_or or after == "||"

    def _opened(self, words: list[Word], before: str, after: str) -> list[Word]:
        """The words of the command itself, behind those that open or close a group, an `if` or a loop."""
        while words:
            first = words[0].text
            if first in ("case", "select", "function", "coproc"):
                raise Unreadable
            if first in OPENS or first in ("for", "{"):
                certain, settles, stands = self.runs_for_certain, self.settles, self.state.copy()
                if first == "for":
                    self._loop(words[1:])
                in_a_pipe = before in ("|", "|&")
                self.levels.append(
                    _Level(certain, len(self.found), stands, in_a_pipe, settles, plain=first == "{")
                )
            elif first in CLOSES or first == "}":
                if len(self.levels) < 2:
                    raise Unreadable
                self._leave(self.level.is_apart or after in ("|", "|&", "&"))
            elif first not in GOES_ON:
                return words
            if first == "for":
                return []
            words = words[1:]
        return words

    def _loop(self, words: list[Word]) -> None:
        """The variable of a `for`, known where it takes one value alone."""
        if not words:
            raise Unreadable
        values = [self.meant(word, self.state) for word in words[2:]]
        self._look_into(words, self.state)
        self.state.set(words[0].text, values[0] if len(values) == 1 and self.settles else None)

    # one command

    def _ran(self, command: _Command) -> str:
        """Follows one command, and gives the name of its program, empty for one that is not known."""
        state = self.state
        self._look_into(command.words, state)
        for each in command.redirections:
            self._look_into([each.target], state)
            runs_a_part = re.search(r"\$\(|`", each.body) is not None
            self.names_unread = self.names_unread or (runs_a_part and self.shell.named_in(each.body))
        settings = list[tuple[str, Word]]()
        while command.words and (setting := command.words[0].assigns):
            settings.append(setting)
            command.words = command.words[1:]
        if not command.words:
            for name, value in settings:
                state.set(name, self.meant(value, state) if self.settles else None)
            settled = all(kind is not Part.COMMAND for _, value in settings for kind, _ in value.parts)
            return "export" if settings and settled else ""
        for name, value in settings:  # they are of this one command, and change none of its words
            self._sets_for_the_child(command, name, value)
        command.words = self._unwrapped(command)
        command.meant = [self.meant(word, state) for word in command.words]
        stands = state.copy()
        program = self._program(command)
        if command.is_apart:
            self.state = stands
        return program

    def _sets_for_the_child(self, command: _Command, name: str, value: Word) -> None:
        if command.child is self.state:
            command.child = self.state.copy()
        command.child.set(name, self.meant(value, self.state), export=True)

    def _program(self, command: _Command) -> str:
        first = command.meant[0]
        name = first if first and "/" not in first else PurePosixPath(first or "").name
        if self._is_the_script(command, 0):
            path = self._path(command.words[0], self.state) if first is not None and "/" in first else None
            self._start(command, 1, path)
            return name
        is_a_shell = first is not None and self.shell.is_a_program(first, SHELLS.__contains__)
        is_python = first is not None and self.shell.is_a_program(
            first, lambda name: PYTHON.fullmatch(name) is not None
        )
        if is_a_shell or is_python:
            return self._interpreted(command, is_a_shell)
        if first is None or "/" in first:
            return self._not_known(command)
        if name in ("cd", "pushd", "popd"):
            self._move(command)
            self._beside(name, command)
            return "" if self.level.may_have_moved else "cd"
        elif name == "export":
            self._export(command)
        elif name == "set":
            flags = [word for word in command.meant[1:] if word not in SHELL_MODES]
            plain = all(word is not None and re.fullmatch(r"[-+][euxo]+", word) for word in flags)
            self.state.odd = self.state.odd or not plain
        elif name in CHANGE_THE_SHELL:
            self.state.odd = True
            return self._not_known(command)
        elif name not in LOOK_ON or (
            name == "find" and RUNS_ANOTHER.intersection(filter(None, command.meant))
        ):
            return self._not_known(command)
        self._beside(name, command)
        return name

    def _not_known(self, command: _Command) -> str:
        self.starts_unknown = True
        self.others_quiet = self.others_silent = False
        self.pipes_keep_lines = self.pipes_keep_lines and not command.piped
        written = " ".join([*(word.text for word in command.words), *filter(None, command.meant)])
        self.names_unread = self.names_unread or self.shell.named_in(written)
        return ""

    def _beside(self, name: str, command: _Command) -> None:
        """What a command beside the script can do to the lines that the call prints."""
        given, keeps = command.meant[1:], True
        if name in ("echo", "printf"):
            self.state.odd = self.state.odd or "-v" in given[:1]  # it sets a variable then
            keeps = all(
                word is not None or _is_a_number(command.words[at + 1]) for at, word in enumerate(given)
            )
        elif name == "git":
            keeps = bool(given) and given[0] in QUIET_GIT
        elif name in SHOW_A_FILE:
            if name in ("head", "tail"):
                named = [word for word in given if word is None or not KEEPS_LINES.fullmatch(word)]
            else:
                named = [word for word in given if word is None or not word.startswith("-")]
                named = named[1:] if "grep" in name else named
            changes = "grep" in name and any(re.match(r"-\w*[onbH]", word or "") for word in given)
            files = {path for word in command.words[1:] if (path := self._path(word, self.state))}
            its_own = not command.piped and len(named) == 1 and not files.isdisjoint(self.wrote)
            self.shown, self.shows_own = self.shown | files, self.shows_own or its_own
            self.shows_unknown = self.shows_unknown or None in named
            keeps = its_own or (command.piped and not named and not changes)
        elif name == "tee":
            if self.after_a_start:
                self._keeps_in(command.words[1:])
        elif name not in QUIET:
            keeps = False
        if name != "tee" and any(each.sign in ("<", "<<", "<<-", "<<<") for each in command.redirections):
            keeps = keeps and name not in SHOW_A_FILE
        if name not in SHOW_A_FILE:
            keeps = keeps and not any(COLOURS.search(word) for word in given if word is not None)
        silent = not command.piped and self._goes_to_a_file(command.redirections)
        self._keep_silent(name, command, keeps, silent)
        self.others_quiet = self.others_quiet and (keeps or silent)
        self.pipes_keep_lines = self.pipes_keep_lines and (keeps or not command.piped)

    def _goes_to_a_file(self, redirections: Sequence[Redirection]) -> bool:
        """Whether nothing of the output shows. The last redirection counts, and a device can show it."""
        streams = [each for each in redirections if each.sign[0] in "&>" and each.number in ("", "1")]
        if not streams or not streams[-1].takes_the_output:
            return False
        path = os.path.normpath(self._path(streams[-1].target, self.state) or "/dev/")
        return path == "/dev/null" or not f"{path}/".startswith("/dev/")

    def _keep_silent(self, name: str, command: _Command, keeps: bool, silent: bool) -> None:
        given = command.meant[1:]
        said = "".join(word or "" for word in given) if name == "echo" else ""
        self.echoed += said
        plain = name == "echo" and keeps and "\\" not in said and COLOURS.search(self.echoed) is None
        moves = name == "cd" and "-" not in given
        # `-p` of `mkdir` says nothing more; `set` and `export` alone print each variable
        words = [word for word in given if not (name == "mkdir" and word == "-p")]
        tells = name not in ("test", "[", "[[") and any(
            not word or TELLS_MORE.fullmatch(word) for word in words
        )
        tells = tells or (name in ("set", "export") and not given)
        only_passes = command.piped and keeps and name in SHOW_A_FILE
        its_own = name in SHOW_A_FILE and keeps
        nothing = (name in SILENT and not tells) or silent or plain or moves or only_passes or its_own
        self.others_silent = self.others_silent and nothing

    def _keeps_in(self, files: Sequence[Word]) -> None:
        paths = {path for word in files if (path := self._path(word, self.state))}
        self.wrote |= {path for path in paths if not path.startswith("/dev/")}

    def _start(self, command: _Command, at: int, path: str | None) -> None:
        odd = command.child.odd or self.shell.home_holds(*PACKAGES)
        path, folder = (None, None) if odd else (path, self.state.folder)
        written = tuple(word.text for word in command.words[at:])
        self.found.append(Start(path, tuple(command.meant[at:]), written, folder, self.runs_for_certain))

    def _is_the_script(self, command: _Command, at: int) -> bool:
        word = command.meant[at]
        if word is None:
            word = "".join(text for _, text in command.words[at].parts)
        return PurePosixPath(word).name in self.shell.names

    def _interpreted(self, command: _Command, is_a_shell: bool) -> str:
        """A shell or Python, with the script or the text that it runs."""
        flags, at, reads_files = SHELL_FLAGS if is_a_shell else PYTHON_FLAGS, 1, False
        while at < len(command.meant):
            word = command.meant[at]
            if word is None or not word.startswith("-"):
                break
            if is_a_shell and WITH_TEXT.fullmatch(word):
                return self._text_run(command, at + 1, "l" in word)
            if is_a_shell and word == "-o" and set(command.meant[at + 1 : at + 2]) <= SHELL_MODES:
                at += 1
            elif not flags.fullmatch(word):
                return self._not_known(command)
            reads_files = reads_files or "l" in word
            at += 1
        if at >= len(command.meant) or not self._is_the_script(command, at):
            return self._not_known(command)
        if is_a_shell and self._reads_start_files(command, reads_files):
            command.child = replace(command.child, odd=True)
        self._start(command, at + 1, self._path(command.words[at], self.state))
        return PurePosixPath(command.meant[0] or "").name

    def _reads_start_files(self, command: _Command, asked: bool) -> bool:
        is_zsh = PurePosixPath(command.meant[0] or "").name == "zsh"
        return (asked or is_zsh) and self.shell.home_holds(*AT_ITS_START)

    def _text_run(self, command: _Command, at: int, reads_files: bool) -> str:
        """The text that a shell is given runs in a shell of its own."""
        text = command.meant[at] if at < len(command.meant) else None
        if text is None or len(command.meant) > at + 1:
            return self._not_known(command)
        stands = self.state
        self.state = command.child.child()
        self.state.odd = self.state.odd or self._reads_start_files(command, reads_files)
        self._walk(text, self.runs_for_certain)
        self.state = stands
        return "sh"

    def _unwrapped(self, command: _Command) -> list[Word]:
        """The words from the program on, behind those that only start another one."""
        words = command.words
        while words:
            first, given = self.meant(words[0], self.state), words[1:]
            name = PurePosixPath(first or "").name
            if first is None or not self.shell.is_a_program(first, STARTS_ANOTHER.__contains__):
                return words
            taken = STARTS_ANOTHER[name].match("\0".join([*(word.text for word in given), ""]))
            if taken is None or taken.end() == 0 and not given:
                return words
            passed = taken[0].count("\0")
            for word in given[:passed]:
                if name == "env" and (setting := word.assigns):
                    self._sets_for_the_child(command, *setting)
            unset = re.findall(r"-u\0(\w+)|--unset=(\w+)", taken[0]) if name == "env" else []
            if any(not OF_NO_WEIGHT.fullmatch(one or other) for one, other in unset):
                command.child = replace(command.child, odd=True)
            if len(given) == passed:
                return words
            words = given[passed:]
            command.is_apart = command.is_apart or name not in ("time", "command", "exec")
            if words[0].text.startswith("-"):  # an option that is not known
                return command.words
        return words

    def _move(self, command: _Command) -> None:
        """A `cd`. Where it may not have led there, the folder is known for the rest of its list alone."""
        given = [
            (word, meant)
            for word, meant in zip(command.words[1:], command.meant[1:], strict=True)
            if meant not in ("-L", "-P", "--")
        ]
        state, target = self.state, None
        if command.meant[0] == "popd" or len(given) > 1:
            target = None
        elif not given:
            target = state.names.get("HOME") if command.meant[0] == "cd" else None
        elif given[0][1] == "-":
            target = state.old
        else:
            path = self._path(given[0][0], state)  # the shell itself takes a `..` as text
            target = os.path.normpath(path) if path is not None else None
        hidden = any(each.hides_errors for each in command.redirections)
        level, moves = self.level, target != state.folder
        if moves and command.child.odd:
            target = None
        elif moves and target is not None and self.no_folder:
            stays = f": {given[0][1]}: " if given else ""  # how the shell names a folder that it did not find
            refused = any(NO_FOLDER.search(line) and stays in line for line in self.step.output.splitlines())
            is_there = self.shell.place.behind("test", "-d", target).returncode == 0
            moves = is_there or not (stays and refused)
            target, level.sure = None if moves else state.folder, False  # else it stayed where it was
        elif moves and (level.after_or or not level.plain):
            target = None
        level.moved = level.moved or moves
        level.may_have_moved = level.may_have_moved or (
            moves and (hidden or not (level.sure and level.settles))
        )
        state.folder, state.old = target, state.folder

    def _export(self, command: _Command) -> None:
        for word, meant in zip(command.words[1:], command.meant[1:], strict=True):
            setting = word.assigns
            if setting:
                value = self.meant(setting[1], self.state) if self.settles else None
                self.state.set(setting[0], value, export=True)
            else:
                name = meant or ""
                self.state.set(name, self.state.names.get(name), export=True)

    # words

    def _look_into(self, words: Sequence[Word], state: State) -> None:
        """A command inside a word can run the script too, and its lines then go into the word."""
        for kind, text in (part for word in words for part in word.parts):
            if kind is Part.OTHER and re.search(r"^\(.*(?:=|\+\+|--)", text, re.S):  # a sum sets a variable
                self.state.odd = True
            if kind is Part.COMMAND and self.shell.named_in(text):
                inner = Call(self.shell, replace(self.step, input=text, output=""), state.copy())
                self.names_unread = self.names_unread or bool(inner.found) or inner.names_unread

    def _path(self, word: Word, state: State) -> str | None:
        meant = self.meant(word, state)
        if meant is None or not (meant.startswith("/") or state.folder):
            return None
        return meant if meant.startswith("/") else os.path.normpath(state.folder or "/") + f"/{meant}"

    def meant(self, word: Word, state: State) -> str | None:
        """A word as the program gets it; None where the text does not hold its value."""
        found = list[str]()
        for at, (kind, text) in enumerate(word.parts):
            value = self._value(kind, text, state, first=at == 0)
            if value is None:
                return None
            found.append(value)
        return "".join(found)

    def _value(self, kind: Part, text: str, state: State, first: bool) -> str | None:
        if kind is Part.QUOTED:
            return text
        if kind is Part.PLAIN:
            if first and text.split("/")[0] == "~":
                home = state.names.get("HOME")
                return None if home is None or state.odd else home + text[1:]
            is_a_test = text in ("[", "[[")
            is_a_pattern = not is_a_test and re.search(r"[*?\[{]", text)
            return None if text.startswith("~") or is_a_pattern else text
        if kind in (Part.NAME, Part.SPLIT):
            value = {**state.names, "PWD": state.folder, "OLDPWD": state.old}.get(text)
            splits = value is not None and kind is Part.SPLIT and re.search(r"[\s*?\[]|^$", value)
            return None if splits else value
        if kind is Part.COMMAND and state.folder and not state.odd:
            if text.strip() in FOLDER:
                return state.folder
            return self.shell.top(state.folder) if text.strip() == TOP else None
        return None


def _is_a_number(word: Word) -> bool:
    """Whether the only unknown parts of a word are numbers of the shell, such as the exit code `$?`."""
    unknown = [text for kind, text in word.parts if kind not in (Part.PLAIN, Part.QUOTED)]
    return bool(unknown) and all(text and text in "?!#$" for text in unknown)


# The options that each of these takes before the program it starts, each word ended by a zero byte.
UNTIL = re.compile(
    r"(?:-[ks]\0\w+\0|--(?:foreground|preserve-status|kill-after=\w+|signal=\w+)\0)*[\d.]+[smhd]?\0"
)
STARTS_ANOTHER = {
    "env": re.compile(r"(?:-u\0\w+\0|--unset=\w+\0|[A-Za-z_]\w*=[^\0]*\0)*"),
    "nice": re.compile(r"(?:-n\0-?\d+\0|-n?-?\d+\0|--adjustment=-?\d+\0)?"),
    "nohup": re.compile(""),
    "time": re.compile(r"(?:-p\0)?"),
    "command": re.compile(r"(?:--\0)?"),
    "exec": re.compile(""),
    "timeout": UNTIL,
    "gtimeout": UNTIL,
}
