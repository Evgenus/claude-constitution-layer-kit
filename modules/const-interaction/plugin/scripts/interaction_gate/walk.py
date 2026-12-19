"""A second reading of the shell command, which is asked where the first one finds nothing. The first
(`tokens`) reads by several walks, and each knows a part of the shell. So a `$'…'`, a blank in a `$(…)` or a
quote in a `${…}` can make it lose its place. This one goes by one walk with a stack, which takes each quote
and each expansion to its own end, as bash and zsh do. It can add a finding and never takes one away. What
neither sees is stated as the limit of the reading in the module's document."""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from enum import StrEnum

from .model import ReaderLists, Subcommand
from .tokens import BLANKS, MOST_READ, REDIRECT_BEFORE, REDIRECTIONS, Unread, _normalise

# The characters that separate simple commands: an operator of two cuts twice, and a subshell's
# parentheses cut too.
SEPARATORS = frozenset("&|;\n()")


@dataclass(slots=True)
class _Way:
    """One way of reading: how it takes a `'` in a `${…}` that stands in double quotes, the texts it has read,
    none of them read again, and whether one of them did not end cleanly. Shells differ on that `'`, and by
    the operator: in `"${v%'"'}"` it quotes for bash, in `"${v//'/}"` it is a character for zsh."""

    literal: bool  # such a `'` is a character, else it quotes
    left: list[int]  # one number, shared by the ways: the characters they may still go through
    lost: bool = False
    read: set[str] = field(default_factory=set)

    def spend(self, characters: int) -> None:
        """Takes the characters off what is left; `Unread` where nothing is."""
        self.left[0] -= characters
        if self.left[0] < 0:
            raise Unread


@dataclass(slots=True)
class _Unit:
    """A part of a text that the shell takes as one: a character outside quotes, an escape, a quoted string,
    a backtick pair, a `$(…)` or a `${…}`, the comments and heredoc bodies in it left out."""

    text: str
    commands: list[str] = field(default_factory=list)  # what the outermost `$(…)` and backticks in it hold
    closed: bool = True


def read(command: str, lists: ReaderLists) -> tuple[list[Subcommand], bool]:
    """The simple commands of the text without its comments, those in each `$(…)`, each backtick pair and
    each string a shell is told to run too, and whether a way of reading followed the text to its end.
    `Unread` past the bounds. They are those of `tokens.split`, counted anew, but a step to a heredoc's end
    word counts the characters it steps over, each for a fiftieth here."""
    found: list[Subcommand] = []
    left = [MOST_READ + 5 * len(command)]
    ways = [
        _Way(literal, left) for literal in ((False, True) if "${" in command and "'" in command else (False,))
    ]
    try:
        for way in ways:
            _collect(command, found, lists, way)
    except RecursionError:
        raise Unread from None
    return found, not all(way.lost for way in ways)


def _collect(text: str, found: list[Subcommand], lists: ReaderLists, way: _Way) -> None:
    """The subcommands of the text and of each text in it. A piece that holds a redirection is read as written
    and without it, as `tokens` reads one."""
    if text in way.read:
        return
    way.read.add(text)
    way.spend(len(text))
    units = _units(text, way)
    way.lost = way.lost or bool(units and not units[-1].closed)
    for piece in _pieces(units):
        for inner in [command for unit in piece for command in unit.commands]:
            _collect(inner, found, lists, way)
        written = "".join(unit.text for unit in piece).strip()
        if not written:
            continue
        place = found[-1].piece + 1 if found else 0  # the piece's number, shared by its readings
        readings: list[tuple[str, ...]] = []
        handed_on: list[str] = []
        for units_read in (piece, _unredirected(piece)):
            words, strings = _normalise(_unit_words(units_read), lists)
            if words and tuple(words) not in readings:
                readings.append(tuple(words))
            handed_on += [string for string in strings if string not in handed_on]
        found.extend(Subcommand(words, written, place) for words in readings)
        for string in handed_on:
            _collect(string, found, lists, way)


# An operator, whether it takes the tabs off the body (`<<-`), and the word after it, which ends the body:
# `<<EOF`, `<<\E-F`, `<<-'E F'`.
HEREDOC = re.compile(r"<<(?!<)(-?)[ \t]*((?:\\.|'[^'\n]*'|\"[^\"\n]*\"|[^\s;&|<>()'\"\\])+)")
# What the shell takes whole, with no look at what stands in it: `'…'`, `$'…'`, where a backslash escapes, and
# a backtick pair. One that never closes goes to the text's end.
QUOTED = re.compile(r"'(?P<held>[^']*)(?P<end>'|\Z)")
DOLLAR_QUOTED = re.compile(r"\$'(?P<held>(?:[^'\\]|\\(?:.|\Z))*)(?P<end>'|\Z)", re.DOTALL)
BACKTICKS = re.compile(r"`(?P<held>(?:[^`\\]|\\(?:.|\Z))*)(?P<end>`|\Z)", re.DOTALL)
# `((…))` on one line, with two more levels of parentheses in it: a `<<` there shifts a number.
ARITHMETIC = re.compile(r"\(\((?:[^()\n]|\((?:[^()\n]|\([^()\n]*\))*\))*\)\)")
# The words after which a command may still start, and the two that open and end a `case`.
KEYWORD = re.compile(r"(case|esac|if|then|else|elif|while|until|do|time|!|\{)(?=[\s;&|()]|\Z)")
ESCAPES = {
    "n": "\n",
    "t": "\t",
    "r": "\r",
    "a": "\a",
    "b": "\b",
    "f": "\f",
    "v": "\v",
    "e": "\x1b",
    "E": "\x1b",
}


class _Closes(StrEnum):
    """What ends the open thing the walk is in. A value is the character that ends it, which the walk compares
    with the text's; none ends the first and the last."""

    TEXT = ""  # nothing is open
    PARENTHESIS = ")"  # a `$(`, or a `(` in one: a shell text
    QUOTE = '"'
    BRACE = "}"  # a `${`
    BODY = "body"  # a heredoc body


@dataclass(slots=True)
class _Open:
    """What the walk is in: a `"`, a `$(`, a `(` in one, a `${` or a heredoc body."""

    closes: _Closes
    goes_on: bool  # the word goes on after it
    quoted: bool = False  # a `${` in double quotes, or in such a one
    cases: int = 0  # the `case` in it that no `esac` has ended: a `)` then ends a pattern, and closes nothing
    process: bool = False  # a `<(` or a `>(`


@dataclass(slots=True)
class _Walk:
    """The one walk over a text. A `#` is a comment and a `<<` an operator only where the innermost open thing
    is a shell text. A `'` is a quote there, or in a `${…}`, save as `_Way` says. A unit still open at the
    text's end is not `closed`."""

    text: str
    way: _Way
    i: int = 0
    units: list[_Unit] = field(default_factory=list)
    out: list[str] = field(default_factory=list)  # the unit being read
    commands: list[str] = field(default_factory=list)  # the substitutions in it
    opened: list[_Open] = field(default_factory=list)  # innermost last
    substituted: list[int] = field(default_factory=list)  # where the contents of each open `$(` start
    # of each body after this line: whether the tabs before its end word go, that word as written, and the
    # number of `$(`, `<(` and `>(` open at its operator: a body is the text's that holds the operator, and
    # ends with it
    waiting: list[tuple[str, str, int]] = field(default_factory=list)
    processes: int = 0  # the `<(` and `>(` open
    bare: list[bool] = field(default_factory=list)  # of each `(` open outside a `$(`: is it a `<(` or `>(`
    angle: int = -1  # just after the last `<` or `>` outside quotes
    operator: int = 0  # up to here no `<<` starts a heredoc: in a `<<<`, or in an arithmetic `((…))`
    in_word: bool = False
    command: bool = True  # the next word starts a command
    closed: bool = True

    def read(self) -> list[_Unit]:
        while self.i < len(self.text):
            self._step()
            if self.out and not self.opened:
                self._end(self.closed)
        if self.out:
            if self.substituted:
                self.commands.append(self.text[self.substituted[0] :])
            self._end(False)
        return self.units

    def _end(self, closed: bool) -> None:
        self.units.append(_Unit("".join(self.out), self.commands, closed))
        self.out, self.commands = [], []

    def _take(self, size: int, in_word: bool, command: bool = False) -> None:
        self.out.append(self.text[self.i : self.i + size])
        self.i += size
        self.in_word, self.command = in_word, command

    def _step(self) -> None:
        inner = self.opened[-1] if self.opened else _Open(_Closes.TEXT, False)
        ch = self.text[self.i]
        shell = inner.closes in (_Closes.TEXT, _Closes.PARENTHESIS)
        if ch == "\\":  # an escaped line break is no character
            joined = self.text.startswith("\\\n", self.i)
            self._take(2, self.in_word or not joined, self.command and joined)
        elif whole := self._whole(
            ch, shell or (inner.closes is _Closes.BRACE and not (self.way.literal and inner.quoted))
        ):
            self._take_whole(ch, whole)
        elif self.text.startswith("$(", self.i):
            self.opened.append(_Open(_Closes.PARENTHESIS, True))
            self.substituted.append(self.i + 2)
            self._arithmetic(self.i + 1)
            self._take(2, False, True)
        elif self.text.startswith("${", self.i):
            self.opened.append(_Open(_Closes.BRACE, True, inner.closes is _Closes.QUOTE or inner.quoted))
            self._take(2, True)
        elif ch == inner.closes:
            self._close()
        elif ch == '"':
            self.opened.append(_Open(_Closes.QUOTE, True))
            self._take(1, True)
        elif shell:
            self._shell(ch)
        else:
            self._take(1, True)

    def _whole(self, ch: str, quotes: bool) -> re.Match[str] | None:
        """What is taken whole here, if anything; `quotes` says that a `'` opens a quote."""
        if ch == "`":
            return BACKTICKS.match(self.text, self.i)
        if not quotes:
            return None
        return QUOTED.match(self.text, self.i) or DOLLAR_QUOTED.match(self.text, self.i)

    def _take_whole(self, ch: str, whole: re.Match[str]) -> None:
        self.closed = bool(whole["end"])
        self._take(len(whole.group()), True)
        if self.substituted:
            return
        if ch == "`":
            # in double quotes a backslash escapes a `"` in it too; in a `${…}` there shells differ, and so
            # they do above a heredoc body, where a `"` may be a plain character: read both ways there
            inner = self.opened[-1] if self.opened else _Open(_Closes.TEXT, False)
            quote = inner.closes is _Closes.QUOTE
            body = any(opened.closes is _Closes.BODY for opened in self.opened)
            ways = [r'`$\\"'] * (quote or inner.quoted) + [r"`$\\"] * (not quote or body)
            self.commands += [re.sub(rf"\\([{marks}])", r"\1", whole["held"]) for marks in ways]

    def _close(self) -> None:
        if self.opened[-1].cases:
            self._take(1, False, True)
            return
        closed = self.opened.pop()
        if closed.closes is _Closes.PARENTHESIS and closed.goes_on:
            start = self.substituted.pop()
            if not self.substituted:
                self.commands.append(self.text[start : self.i])
        if closed.closes is _Closes.PARENTHESIS and (closed.goes_on or closed.process):
            self._ended(closed.process)
        self._take(1, closed.goes_on, not closed.goes_on)

    def _ended(self, process: bool) -> None:
        """An operator in the `$(…)`, `<(…)` or `>(…)` that closes here, whose line did not end in it, has no
        body: `$(cat <<EOF)`."""
        self.processes -= process
        self.waiting = [one for one in self.waiting if one[2] <= len(self.substituted) + self.processes]

    def _arithmetic(self, i: int) -> None:
        if match := ARITHMETIC.match(self.text, i):
            self.operator = max(self.operator, match.end())

    def _shell(self, ch: str) -> None:
        """A character of a shell text, outside quotes."""
        if ch == "#" and not self.in_word:
            end = self.text.find("\n", self.i)
            self.i = len(self.text) if end == -1 else end
            return
        if self.opened and self.command and not self.in_word and (word := KEYWORD.match(self.text, self.i)):
            self.opened[-1].cases += {"case": 1, "esac": -1 if self.opened[-1].cases else 0}.get(word[1], 0)
            self._take(len(word[1]), True, word[1] not in ("case", "esac"))
            return
        if ch == "(":
            self._arithmetic(self.i)
            process = self.angle == self.i
            self.processes += process
            if self.opened:
                self.opened.append(_Open(_Closes.PARENTHESIS, False, process=process))
            else:
                self.bare.append(process)
        elif ch == ")" and self.bare and self.bare.pop():
            self._ended(True)
        elif ch == "<" and self.i >= self.operator:
            if match := HEREDOC.match(self.text, self.i):
                self.waiting.append((match[1], match[2], len(self.substituted) + self.processes))
            self.operator = self.i + (3 if self.text.startswith("<<<", self.i) else 2)
        if ch in "<>":
            self.angle = self.i + 1
        self._take(1, ch not in " \t\n;&|<>()", ch in "\n;&|()" or (self.command and ch in " \t"))
        if ch == "\n" and self.waiting:
            ends = [(tabs, written) for tabs, written, _ in self.waiting]
            self.i, bodies = _past_bodies(self.text, self.i, ends, self.way)
            self.waiting = []
            for body in [] if self.substituted else bodies:  # the contents of a `$(` are walked again whole
                in_body = _Open(_Closes.BODY, True, True)
                self.commands += _Walk(body, self.way, opened=[in_body]).read()[0].commands


def _units(text: str, way: _Way) -> list[_Unit]:
    return _Walk(text, way).read()


def _past_bodies(text: str, i: int, ends: list[tuple[str, str]], way: _Way) -> tuple[int, list[str]]:
    """Where the bodies of the heredocs that start at `i` end, one after another, and those in which the
    shell runs a `$(…)`. A body is data, up to the line that is exactly its end word. Its substitutions run
    where no part of that word is quoted. One whose end word no line holds drops nothing."""
    read: list[str] = []
    for tabs, written in ends:
        word = re.sub(r"\\(.)|['\"]", r"\1", written)
        start = at = i
        while at < len(text):
            end = text.find("\n", at)
            end = len(text) if end == -1 else end
            if (text[at:end].lstrip("\t") if tabs else text[at:end]) == word:
                if word == written and at > i:
                    read.append(text[i:at])
                i = min(end + 1, len(text))
                break
            at = end + 1
        way.spend((at - start) // 50)  # a step of the walk to the end word takes a fiftieth of reading one
    return i, read


def _pieces(units: list[_Unit]) -> list[list[_Unit]]:
    """Split at the operators and at a bare parenthesis: a subshell's or a group's commands are the text's
    own. An escaped or a quoted operator is a unit of more than one character, so it cuts nothing. `>&`,
    `&>`, `<&` and `>|` redirect."""
    pieces: list[list[_Unit]] = [[]]
    i = 0
    while i < len(units):
        unit = units[i].text
        before = pieces[-1][-1].text if pieces[-1] else ""
        after = units[i + 1].text if i + 1 < len(units) else ""
        pair = unit + after in ("&&", "||", "|&")
        redirects = (unit == "|" and before == ">") or (
            unit == "&" and (before in REDIRECT_BEFORE or after == ">")
        )
        if pair or (unit in SEPARATORS and not redirects):
            # a line break goes on into the next piece where the heredoc bodies after it run commands
            pieces.append([units[i]] if units[i].commands else [])
        else:
            pieces[-1].append(units[i])
        i += 2 if pair else 1
    return pieces


def _unit_words(units: list[_Unit]) -> list[str]:
    """The words of one simple command, as the shell cuts them: a blank inside a unit cuts nothing. Where a
    quote never closes, the text's words between blanks, never dropped."""
    if units and not units[-1].closed:
        return "".join(unit.text for unit in units).split()
    words: list[str] = []
    open_word = False
    for unit in units:
        if unit.text in BLANKS:
            open_word = False
        elif unit.text != "\\\n":  # a backslash-newline continues the line
            if not open_word:
                words.append("")
            open_word = True
            words[-1] += _plain(unit.text)
    return words


def _plain(unit: str) -> str:
    """A unit without its quoting."""
    if unit[0] == "'":
        return unit[1:-1]
    if unit[0] == '"':
        return re.sub(r'\\([$`"\\])|\\\n', r"\1", unit[1:-1])
    if unit.startswith("$'"):
        return re.sub(r"(?s)\\(.)", lambda match: ESCAPES.get(match.group(1), match.group(1)), unit[2:-1])
    return unit[1:] if unit[0] == "\\" else unit  # bash and zsh drop a lone one at the text's end


def _unredirected(units: list[_Unit]) -> list[_Unit]:
    """One simple command with every redirection taken out, as the shell reads it: an operator, the digits
    that open its word before it, and its target, the rest of the word or else the next word, quoted or
    not. `2>/dev/null git push -f` reads as `git push -f`, `git push --force>/dev/null` as
    `git push --force`, and `echo ">"` keeps its `>`. It is the second reading of a piece; the first is the
    piece as written (`_collect`)."""
    out: list[_Unit] = []
    word_start, digits = 0, True  # where the word being read starts in `out`, and whether it is digits alone
    i = 0
    while i < len(units):
        size = _operator(units, i)
        if not size:
            out.append(units[i])
            digits = digits and (units[i].text == "\\\n" or units[i].text.isdecimal())
            if units[i].text in BLANKS:
                word_start, digits = len(out), True
            i += 1
            continue
        if digits:
            del out[word_start:]  # `2>x`: a descriptor only as the whole start of a word
        i += size
        while i < len(units) and units[i].text in " \t":
            i += 1
        while i < len(units) and units[i].text not in BLANKS and not _operator(units, i):
            i += 1
    return out


def _operator(units: list[_Unit], i: int) -> int:
    """The length of the redirection operator that starts at the unit, or 0."""
    if units[i].text not in "&<>":
        return 0
    ahead = [unit.text for unit in units[i : i + 3]]
    return next((len(one) for one in REDIRECTIONS if ahead[: len(one)] == list(one)), 0)
