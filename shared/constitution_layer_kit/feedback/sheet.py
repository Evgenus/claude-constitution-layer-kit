"""The feedback file's format, which ``write`` makes and ``check`` reads, and the flag parser both share.

The file is lines ended by ``\\n``: the title (K55), a blank line, the line that names the package's version
(K56), a blank line, then the nine headings (K57) in the order of ``Section``. After each heading stands a
blank line, then the section's body and a blank line where the body is not empty. A heading is a line equal
to one of the nine; the title is the first line. A body is kept as it was written, save two things. Its
trailing blank lines and its final line end are trimmed (``trim``), a ``\\r`` before a line end counting as
part of it. And a line that a Markdown reader would take for the title or one of the nine headings is kept
with one backslash before it (``escape``): a level-1 or level-2 heading, indented by up to three spaces, of
the same words in any letter case, with or without a closing run of ``#``. A line that is such a line behind
backslashes gains one more. So no body line written with ``#`` is read as the title or a heading by a
Markdown reader that ends lines at ``\\n``, Markdown shows such a line as the text it is, and
``read_sections`` gives every body back as it was written. The escape covers that form alone: a heading
written as a line of text with a line of ``=`` or ``-`` under it is kept as it is, and so is a line after a
lone ``\\r``, which a reader that also ends lines at ``\\r`` can take for a heading. The tools' own reader,
``parse``, is not misled by either, since it takes a heading only as a whole line equal to it.

The file is read and written as UTF-8 with ``surrogateescape``, so that every byte of it, and of the text
on standard input, survives as it was.
"""

from __future__ import annotations

import argparse
import re
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import NoReturn

from .texts import Section, k55_title, k56_made_by, k57_heading

ENCODING = "utf-8"
ERRORS = "surrogateescape"  # every byte survives a read and a write
HELP = ("--help", "-h")

TITLE = k55_title()
HEADINGS: Mapping[str, Section] = {k57_heading(section): section for section in Section}
_MADE_BY_HEAD, _, _MADE_BY_TAIL = k56_made_by("\0").partition("\0")  # the version line around its version
MADE_BY_LINE = 2  # the version line's place, from 0: after the title and a blank line
_VERSION = re.compile(r"[0-9]+(?:\.[0-9]+)*(?:(?:a|b|rc|\.post|\.dev)[0-9]+)*")

# A level-1 or level-2 ATX heading as CommonMark reads it: up to three spaces, one or two `#`, then a space,
# a tab or the line's end; a `\r` before the line end is the line end's.
_ATX = re.compile(r" {0,3}(#{1,2})(?:[ \t]+(.*?))?[ \t\r]*")
_CLOSING = re.compile(r"(?:^|[ \t]+)#+$")  # a closing run of `#`, which a reader does not show
_TITLE_WORDS = " ".join(TITLE.lstrip("#").split()).casefold()
_SECTION_WORDS = frozenset(str(section).casefold() for section in Section)


def _reads_as_frame(line: str) -> bool:
    """Whether a Markdown reader would take `line` for the title or one of the nine headings."""
    found = _ATX.fullmatch(line)
    if found is None:
        return False
    words = " ".join(_CLOSING.sub("", found.group(2) or "").split()).casefold()
    return words == _TITLE_WORDS if len(found.group(1)) == 1 else words in _SECTION_WORDS


def is_made_by(line: str) -> bool:
    """Whether `line` is the text K56 itself for some version: digits and dots, with an optional suffix of a
    pre-release, a post-release or a development release (``rc1``, ``.post2``, ``.dev3``), so that no word
    can stand there. The file keeps the version of its first write, which may be older than this one."""
    if not (line.startswith(_MADE_BY_HEAD) and line.endswith(_MADE_BY_TAIL)):
        return False
    version = line[len(_MADE_BY_HEAD) : len(line) - len(_MADE_BY_TAIL)]
    return _VERSION.fullmatch(version) is not None and line == k56_made_by(version)


def escape(line: str) -> str:
    """A body line as the file keeps it: one backslash before a line that reads as the frame."""
    return "\\" + line if _reads_as_frame(line.lstrip("\\")) else line


def unescape(line: str) -> str:
    """A body line as it was written: the one backslash `escape` put before it taken away."""
    return line[1:] if line.startswith("\\") and _reads_as_frame(line.lstrip("\\")) else line


def trim(text: str) -> list[str]:
    """The lines of a body: its trailing blank lines dropped, and a `\\r` that ends its last line."""
    lines = text.split("\n")
    while lines and not lines[-1].strip(" \t\r"):
        lines.pop()
    if lines:
        lines[-1] = lines[-1].rstrip("\r")
    return lines


@dataclass(frozen=True)
class Sheet:
    """A feedback file split at its line ends, and the line number, from 0, of each of the nine headings."""

    lines: tuple[str, ...]
    headings: tuple[int, ...]

    def region(self, section: Section) -> tuple[int, int]:
        """The lines after `section`'s heading, up to the next heading or the end: start and end."""
        index = list(Section).index(section)
        start = self.headings[index] + 1
        end = self.headings[index + 1] if index + 1 < len(self.headings) else len(self.lines)
        return start, end

    def frame(self) -> frozenset[int]:
        """The lines `write` made and no body holds: the title, the version line where it stands at its own
        place before the first heading, and the nine headings."""
        at = MADE_BY_LINE
        made_by = {at} if at < self.headings[0] and is_made_by(self.lines[at]) else set()
        return frozenset({0, *made_by, *self.headings})

    def section_at(self, line: int) -> Section | None:
        """The section whose heading or body holds `line`, from 0; None for a line of the head, above the
        first heading."""
        found: Section | None = None
        for section in Section:
            if self.headings[list(Section).index(section)] <= line:
                found = section
        return found


def parse(content: str) -> Sheet | None:
    """The file as `write` made it, or None where it is not: no title on its first line, or not each of the
    nine headings once and in the order of `Section`."""
    lines = tuple(content.split("\n"))
    if lines[0] != TITLE:
        return None
    found = [(n, HEADINGS[line]) for n, line in enumerate(lines) if line in HEADINGS]
    if [section for _, section in found] != list(Section):
        return None
    return Sheet(lines, tuple(n for n, _ in found))


def fresh(version: str) -> Sheet:
    """The file of a first write, before its section is written: the title, the version line, the nine
    headings, and every body empty."""
    lines = [TITLE, "", k56_made_by(version), ""]  # the version line at MADE_BY_LINE
    headings = []
    for section in Section:
        headings.append(len(lines))
        lines.extend([k57_heading(section), ""])
    return Sheet(tuple(lines), tuple(headings))


def replaced(sheet: Sheet, section: Section, text: str) -> str:
    """The file with `section`'s body replaced by `text`, every other line as it was."""
    body = [escape(line) for line in trim(text)]
    start, end = sheet.region(section)
    region = ["", *body, ""] if body else [""]
    return "\n".join([*sheet.lines[:start], *region, *sheet.lines[end:]])


def read_sections(content: str) -> dict[Section, str] | None:
    """Every section's body as it was written, or None where `write` did not make the file."""
    sheet = parse(content)
    if sheet is None:
        return None
    bodies: dict[Section, str] = {}
    for section in Section:
        start, end = sheet.region(section)
        lines = list(sheet.lines[start:end])
        if lines and not lines[0]:
            lines.pop(0)
        while lines and not lines[-1]:
            lines.pop()
        bodies[section] = "\n".join(unescape(line) for line in lines)
    return bodies


class BadCall(Exception):
    """A call the parser cannot use; its message is argparse's own words, or the tool's for a call argparse
    takes."""


class GitFailed(Exception):
    """A read of git that answered with an error, or a git that could not be started: the call as a person
    can run it, `git` first, and what went wrong."""

    def __init__(self, command: str, detail: str) -> None:
        super().__init__(command)
        self.command = command
        self.detail = detail


class Parser(argparse.ArgumentParser):
    """argparse that never exits: its exit 2 would read as "refused" or "found"."""

    def __init__(self, prog: str) -> None:
        super().__init__(prog=prog, add_help=False, allow_abbrev=False, exit_on_error=False)

    def error(self, message: str) -> NoReturn:
        raise BadCall(message)


class _Once(argparse.Action):
    """A flag's value, refused where the flag is given a second time: argparse would keep the last."""

    def __call__(
        self,
        parser: argparse.ArgumentParser,
        namespace: argparse.Namespace,
        values: object,
        option_string: str | None = None,
    ) -> None:
        if getattr(namespace, self.dest, None) is not None:
            raise argparse.ArgumentError(self, "given more than once")
        setattr(namespace, self.dest, values)


def flags(prog: str, names: Sequence[str], argv: Sequence[str]) -> dict[str, str]:
    """Each of `names`, a flag that takes one value and must be given once, with its value; BadCall where the
    call holds an argument the tool does not take, lacks one of them or its value, or gives one twice."""
    parser = Parser(prog)
    for name in names:
        parser.add_argument(f"--{name}", required=True, action=_Once)
    try:
        parsed = parser.parse_args(list(argv))
    except argparse.ArgumentError as exc:
        raise BadCall(str(exc)) from exc
    return {name: str(getattr(parsed, name)) for name in names}
