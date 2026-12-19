"""The tool ``write``: one section of the feedback file, its text on standard input.

Flags: ``--file <path>`` and ``--section <name>``, both needed; ``--help`` or ``-h`` prints the usage (K58).
The sections are a closed list of nine, ``Section`` of ``texts``. The first call makes the file with its
fixed title (K55), the line that names the package's version (K56) and the nine headings (K57); every call
replaces the body of the one section it names with the text from standard input and leaves every other byte
of the file as it was. The format, and how a line of the text that reads as the title or a heading is kept,
are the helper ``sheet``'s. The new file is written whole, to a temporary file in the same folder and then
renamed over the old one, so that a stop in the middle leaves the old file. Done, it prints K50.

It is a gate, whose refusals are deterministic and teach their fix, and which writes nothing when it
refuses: a section outside the list (K52), a path that is a symbolic link, one that leads nowhere too
(K53), a path inside the repository of the current folder that git does not ignore (K51), and an existing
file that it did not make (K54). A path outside that repository, or a run in a folder that is in no
repository, is taken as it is. It could not run, K59, on a call it cannot use or a write the system
refuses: a folder that does not exist (it makes no folder), a path that is a folder, a folder it may not
write. A failure to ask git where the repository is, or what it ignores, is the shared package's own line.
The feedback file is the one file it writes; it changes no tracked file, no branch, no setting and no
index, and opens no connection.

Exit:   0 written; 2 refused; 1 could not run.
Output: the done line or the usage on stdout; a refusal, or a could-not-run text, on stderr.
"""

from __future__ import annotations

import errno
import os
import stat
import sys
import tempfile
from collections.abc import Sequence
from pathlib import Path

from .. import __version__, repository
from ..errors import ConfigurationFailure
from ..model import EXIT_BROKEN, EXIT_GREEN, EXIT_RED
from . import sheet, texts
from .texts import Section


class Refused(Exception):
    """A refusal of `write`, its text one of the K-texts."""


def _section(name: str) -> Section:
    try:
        return Section(name)
    except ValueError as exc:
        raise Refused(texts.k52_unknown_section(name)) from exc


def _ask_git(path: str) -> None:
    """K51 where `path` is inside the repository of the current folder and git does not ignore it."""
    here = repository.working_folder()
    root = repository.repo_root(here)
    if root is None:
        return  # a run in no repository: the path is taken as it is
    target = Path(os.path.realpath(here / Path(path).parent)) / Path(path).name
    try:
        rel = target.relative_to(root)
    except ValueError:
        return  # outside the repository: taken as it is
    if not repository.is_ignored(root, str(rel)):
        raise Refused(texts.k51_tracked_path(path))


def _old(path: str) -> tuple[sheet.Sheet, int] | None:
    """The file `write` made before and its mode, or None where none stands; K54 where something else stands
    there, and the system's own words, as a write would meet them, where a folder stands or none holds it."""
    try:
        found = os.stat(path)
    except FileNotFoundError:
        folder = os.path.dirname(path) or "."
        if not os.path.isdir(folder):
            raise FileNotFoundError(errno.ENOENT, os.strerror(errno.ENOENT), folder) from None
        return None
    if stat.S_ISDIR(found.st_mode):
        raise IsADirectoryError(errno.EISDIR, os.strerror(errno.EISDIR), path)
    if not stat.S_ISREG(found.st_mode):
        raise Refused(texts.k54_not_ours(path))
    with open(path, "rb") as handle:
        content = handle.read().decode(sheet.ENCODING, sheet.ERRORS)
    old = sheet.parse(content)
    if old is None:
        raise Refused(texts.k54_not_ours(path))
    return old, stat.S_IMODE(found.st_mode)


def _write_whole(path: str, content: str, mode: int | None) -> None:
    """The file written in one step: a temporary file in the same folder, then a rename over the old one."""
    folder = os.path.dirname(path) or "."
    try:
        descriptor, temporary = tempfile.mkstemp(dir=folder, prefix="." + os.path.basename(path) + ".")
    except OSError as exc:
        raise OSError(exc.errno, exc.strerror, folder) from exc  # the folder refused, not a name of ours
    try:
        with os.fdopen(descriptor, "wb") as handle:
            handle.write(content.encode(sheet.ENCODING, sheet.ERRORS))
            handle.flush()
            os.fsync(handle.fileno())
        if mode is not None:
            os.chmod(temporary, mode)
        os.replace(temporary, path)
    except BaseException:
        try:
            os.unlink(temporary)  # the temporary file is this run's own, never the feedback file
        except OSError:
            pass  # gone already: nothing of this run is left
        raise


def _run(path: str, name: str) -> None:
    section = _section(name)
    if os.path.islink(path):
        raise Refused(texts.k53_link(path))
    _ask_git(path)
    old = _old(path)
    text = sys.stdin.buffer.read().decode(sheet.ENCODING, sheet.ERRORS)
    base, mode = old if old is not None else (sheet.fresh(__version__), None)
    _write_whole(path, sheet.replaced(base, section, text), mode)
    print(texts.k50_written(section, path))


def main(argv: Sequence[str]) -> int:
    if any(argument in sheet.HELP for argument in argv):
        print(texts.k58_write_usage())
        return EXIT_GREEN
    try:
        given = sheet.flags("write", ("file", "section"), argv)
        _run(given["file"], given["section"])
    except sheet.BadCall as exc:
        print(texts.k59_write_could_not_run(str(exc)), file=sys.stderr)
        return EXIT_BROKEN
    except Refused as exc:
        print(str(exc), file=sys.stderr)
        return EXIT_RED
    except ConfigurationFailure as exc:
        print(exc.broken.render(), file=sys.stderr)
        return EXIT_BROKEN
    except OSError as exc:
        reason = exc.strerror or type(exc).__name__
        detail = f"{exc.filename}: {reason}" if exc.filename else reason
        print(texts.k59_write_could_not_run(detail), file=sys.stderr)
        return EXIT_BROKEN
    return EXIT_GREEN
