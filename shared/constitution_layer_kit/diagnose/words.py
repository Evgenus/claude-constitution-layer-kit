"""The text of a shell call, taken apart as the shell takes it: its words with their quotes, its operators and
its redirections. Nothing here knows what a command does (`shell`).

A text that this file cannot take apart is `Unreadable`, and the call is then one that the code could not
read. A quote, a bracket or a here-document that does not end is such a text."""

from __future__ import annotations

import re
from collections.abc import Iterator
from dataclasses import dataclass
from enum import StrEnum

OPERATORS = ("&&", "||", ";;", "|&", ";", "&", "|", "(", ")", "\n")
REDIRECTION = re.compile(r"(\d*)(&>>|&>|<<<|<<-|<<|<>|<&|>>|>&|>\||<|>)")
ENDS_A_WORD = frozenset(" \t\n;&|()<>")
OPENS_A_PART = frozenset("'\"\\$`")
NAME = re.compile(r"[A-Za-z_]\w*")
ASSIGNED = re.compile(r"([A-Za-z_]\w*)(\[[^\]]*\])?(\+?=)")


class Unreadable(Exception):
    """The text cannot be taken apart here."""


class Part(StrEnum):
    PLAIN = "plain"  # with no quotes: the shell looks for `~`, a pattern and braces in it
    QUOTED = "quoted"  # the letters as they stand
    NAME = "name"  # the value of a variable, in quotes
    SPLIT = "split"  # the same with no quotes: a space in the value makes two words of it
    COMMAND = "command"  # what a command prints
    OTHER = "other"  # any other form that begins with `$`


Parts = tuple[tuple[Part, str], ...]


@dataclass(frozen=True, slots=True)
class Word:
    text: str  # as the call writes it
    parts: Parts

    @property
    def assigns(self) -> tuple[str, Word] | None:
        """The variable and the value, where the word is an assignment. One that adds to a value, or that sets
        one of a list, counts too, with a value that nobody knows."""
        if not self.parts or self.parts[0][0] is not Part.PLAIN:
            return None
        found = ASSIGNED.match(self.parts[0][1])
        if found is None:
            return None
        rest = self.parts[0][1][found.end() :]
        first: Parts = ((Part.PLAIN, rest),) if rest else ()
        if found[2] or found[3] == "+=":
            first = ((Part.OTHER, ""),)
        return found[1], Word(self.text, (*first, *self.parts[1:]))


@dataclass(frozen=True, slots=True)
class Redirection:
    sign: str
    number: str  # that of the stream, where the call gives one
    target: Word
    body: str = ""  # the lines of a here-document

    @property
    def takes_the_output(self) -> bool:
        """Whether what the command prints goes there. `2>&1` and `>&2` leave it where it is shown."""
        if self.sign in (">", ">>", ">|"):
            return self.number in ("", "1")
        to_a_file = re.fullmatch(r"[\d-]", self.target.text) is None
        return self.sign in ("&>", "&>>") or (self.sign == ">&" and to_a_file)

    @property
    def hides_errors(self) -> bool:
        return self.sign in ("&>", "&>>") or (self.sign in (">", ">>", ">|") and self.number == "2")


Token = str | Word | Redirection  # an operator is a plain text


def taken_apart(text: str) -> list[Token]:
    """The call as a list of its words, operators and redirections."""
    return _Lexer(text).tokens()


class _Lexer:
    def __init__(self, text: str, at: int = 0) -> None:
        self.text, self.at = text, at
        self.waiting: list[tuple[int, Redirection]] = []  # the here-documents whose lines come next

    def tokens(self) -> list[Token]:
        found: list[Token] = []
        while self.at < len(self.text):
            sign = self.text[self.at]
            if self.text.startswith("((", self.at):  # a sum, which can set a variable
                raise Unreadable
            if sign in " \t":
                self.at += 1
            elif self.text.startswith("\\\n", self.at):
                self.at += 2
            elif sign == "#":
                end = self.text.find("\n", self.at)
                self.at = len(self.text) if end < 0 else end
            elif redirection := REDIRECTION.match(self.text, self.at):
                self.at = redirection.end()
                found.append(self._redirected(redirection[2], redirection[1], len(found)))
            elif operator := next((each for each in OPERATORS if self.text.startswith(each, self.at)), None):
                self.at += len(operator)
                found.append(operator)
                if operator == "\n":
                    self._documents(found)
            else:
                found.append(self._word())
        if self.waiting:
            raise Unreadable
        return found

    def _redirected(self, sign: str, number: str, place: int) -> Redirection:
        while self.text[self.at : self.at + 1] in (" ", "\t"):
            self.at += 1
        if self.at >= len(self.text) or self.text[self.at] in ENDS_A_WORD:  # `<(…)` among them
            raise Unreadable
        made = Redirection(sign, number, self._word())
        if sign in ("<<", "<<-"):
            self.waiting.append((place, made))
        return made

    def _documents(self, found: list[Token]) -> None:
        """The lines of each here-document that the line before began."""
        for place, given in self.waiting:
            end, lines = "".join(text for _, text in given.target.parts), list[str]()
            while True:
                if self.at >= len(self.text):
                    raise Unreadable
                line = self.text[self.at :].partition("\n")[0]
                self.at += len(line) + 1
                if (line.lstrip("\t") if given.sign == "<<-" else line) == end:
                    break
                lines.append(line)
            found[place] = Redirection(given.sign, given.number, given.target, "\n".join(lines))
        self.waiting.clear()

    def _word(self) -> Word:
        start, parts = self.at, list[tuple[Part, str]]()
        while self.at < len(self.text) and self.text[self.at] not in ENDS_A_WORD:
            if self.text[self.at] in OPENS_A_PART:
                parts += self._part()
                continue
            end = self.at
            while end < len(self.text) and self.text[end] not in ENDS_A_WORD | OPENS_A_PART:
                end += 1
            parts.append((Part.PLAIN, self.text[self.at : end]))
            self.at = end
        return Word(self.text[start : self.at], tuple(parts))

    def _part(self) -> Iterator[tuple[Part, str]]:
        """One part in quotes, one escaped letter, or one form that begins with `$` or a backtick."""
        sign = self.text[self.at]
        if sign == "'":
            return iter([(Part.QUOTED, self._until("'"))])
        if sign == '"':
            return iter(self._in_quotes())
        if sign == "\\":
            self.at += 2
            escaped = self.text[self.at - 1 : self.at]
            return iter([(Part.QUOTED, escaped)] if escaped != "\n" else [])
        return iter([self._dollar(quoted=False)])

    def _until(self, sign: str) -> str:
        """What stands between this place and the next such sign."""
        end = self.text.find(sign, self.at + 1)
        if end < 0:
            raise Unreadable
        held, self.at = self.text[self.at + 1 : end], end + 1
        return held

    def _in_quotes(self) -> list[tuple[Part, str]]:
        self.at += 1
        parts: list[tuple[Part, str]] = [(Part.QUOTED, "")]
        while self.at < len(self.text):
            sign = self.text[self.at]
            if sign == '"':
                self.at += 1
                return parts
            if sign in "$`":
                parts.append(self._dollar(quoted=True))
                continue
            after = self.text[self.at + 1 : self.at + 2]
            if sign == "\\" and after and after in '"\\$`\n':
                sign, self.at = "" if after == "\n" else after, self.at + 1
            parts.append((Part.QUOTED, sign))
            self.at += 1
        raise Unreadable

    def _dollar(self, quoted: bool) -> tuple[Part, str]:
        if self.text[self.at] == "`":
            return Part.COMMAND, self._until("`")
        if self.text.startswith("$(", self.at):
            held = self._bracketed()
            return (Part.OTHER if held.startswith("(") else Part.COMMAND), held
        self.at += 1
        named = Part.NAME if quoted else Part.SPLIT
        if self.text.startswith("{", self.at):
            held = self._until("}")
            return (named if NAME.fullmatch(held) else Part.OTHER), held
        if found := NAME.match(self.text, self.at):
            self.at = found.end()
            return named, found[0]
        if not quoted and self.text.startswith("'", self.at):  # this form of quotes has escapes of its own
            held = self._until("'")
            return (Part.OTHER if "\\" in held else Part.QUOTED), held
        special = self.text[self.at : self.at + 1]
        if special and special in "?!#$@*-0123456789":
            self.at += 1
            return Part.OTHER, special
        return Part.QUOTED, "$"

    def _bracketed(self) -> str:
        """What stands in the brackets of `$(…)`, where a bracket in quotes counts for nothing."""
        inner, depth = _Lexer(self.text, self.at + 1), 0
        while inner.at < len(inner.text):
            sign = inner.text[inner.at]
            if sign in OPENS_A_PART:
                inner._part()
                continue
            depth += {"(": 1, ")": -1}.get(sign, 0)
            inner.at += 1
            if depth == 0:
                held, self.at = self.text[self.at + 2 : inner.at - 1], inner.at
                return held
        raise Unreadable
