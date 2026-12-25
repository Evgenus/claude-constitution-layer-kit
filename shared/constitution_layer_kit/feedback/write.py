"""The tool ``write``: one section of the feedback file, its text on standard input.

Flags: ``--file <path>`` and ``--section <name>``, both needed, each once; ``--help`` or ``-h`` prints the
usage (K58). The sections are a closed list of nine, ``Section`` of ``texts``. The first call makes the file
with its fixed title (K55), the line that names the package's version (K56) and the nine headings (K57);
every call replaces the body of the one section it names with the text from standard input and leaves every
other byte of the file as it was. The format, and how a line of the text that reads as the title or a
heading is kept, are the helper ``sheet``'s.

The question is asked of the repository that holds the target: git is started in the target's folder, by
its real path, with none of the variables that name a repository to git, without
``GIT_CEILING_DIRECTORIES`` and with ``GIT_DISCOVERY_ACROSS_FILESYSTEM`` set: nothing cuts its search short,
so a path in another repository, a nested one or a submodule is judged by that repository. A folder that
is in no repository is taken as it is. Git's ignore question takes the file's name with ``./`` before it,
so that git reads no pathspec magic in it. Git matches its ignore patterns against the escaped text of a
pathspec, so no escaping makes a glob character safe there: a file name that holds ``*``, ``?``, ``[``,
``]``, a backslash, ``:`` or a control character is refused before any question to git (K71). So is a file
name that starts with ``.git`` in any letter case, such as ``.gitignore``, since git reads such a file
itself (K72). The folders of the path are not git's pathspec, since git is started in the target's folder,
and git matches them as they are. It is a gate, whose refusals are deterministic and teach their fix, and
which writes nothing when it refuses: a section outside the list (K52), a path that is a symbolic link, one
that leads nowhere too (K53), such a file name (K71, K72), a path
inside the folder where git keeps a repository's own data, a path when git tracks a path that differs from
it only in letter case or Unicode normal form, or not at all (Unicode's canonical caseless match), whatever
``core.ignorecase`` and ``core.precomposeunicode`` say, and a path its repository does not ignore (K51),
and an existing file that it did not make (K54).

The new file is written whole. Where git ignores the name of a temporary file beside the target, made of
the target's stem, a random part and the target's suffix, or where the folder is in no repository, the
file is written to that temporary file and then renamed over the old one, so a stop in the middle leaves the
old file. Where git does not ignore that name, the file is written in place, with no temporary file, since
a temporary file there could be committed; a stop in the middle can then leave the file cut short. Done, it
prints K50.

It could not run, K59, on a call it cannot use (a flag given twice, or an empty ``--file``, too), where the
caller's environment sets ``GIT_DIR`` or ``GIT_WORK_TREE``, before any question to git, since the folder
then does not tell which repository holds the path, on standard input that is closed,
or on a write the system refuses: a folder that does not exist (it makes no folder), a path that is a
folder, a folder it may not write. Git that answers neither yes nor no, or that cannot be started, is K67,
which names the call with ``-C`` and the target's folder as the path gives it, ``.`` for none; a git that
is not on PATH is the shared package's own line. The feedback file is the one file it writes; it changes
no tracked file, no branch, no setting and no index, and opens no connection.

Exit:   0 written; 2 refused; 1 could not run.
Output: the done line or the usage on stdout; a refusal, or a could-not-run text, on stderr.
"""

from __future__ import annotations

import errno
import os
import secrets
import stat
import subprocess
import sys
import unicodedata
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path

from .. import __version__, messages, repository
from ..errors import ConfigurationFailure
from ..model import EXIT_BROKEN, EXIT_GREEN, EXIT_RED
from . import sheet, texts
from .sheet import GitFailed
from .texts import Place, Section

TOOL = "write"
GIT_FOLDER = ".git"
_IGNORED, _NOT_IGNORED = 0, 1  # the exits of `git check-ignore -q`; any other is no answer
_NAME_TRIES = 16  # temporary names tried before the folder is taken to refuse new names
_NOFOLLOW: int = getattr(os, "O_NOFOLLOW", 0)  # never through a link put there after the question
_PATTERN_CHARACTERS = frozenset("*?[]\\:")  # what git reads in a pathspec as a glob, an escape or magic
_NAMING_VARIABLES = ("GIT_DIR", "GIT_WORK_TREE")  # set, they and not the folder name the repository
# A ceiling can stop git's search for the repository that holds a folder short of it, and so can a file
# system's edge unless git is told to cross it. `write` would read either as a folder in no repository. So
# its own git calls drop the ceiling and tell git to cross, whatever the caller set.
_CEILING = "GIT_CEILING_DIRECTORIES"
_CROSS = "GIT_DISCOVERY_ACROSS_FILESYSTEM"


class Refused(Exception):
    """A refusal of `write`, its text one of the K-texts."""


def _section(name: str) -> Section:
    try:
        return Section(name)
    except ValueError as exc:
        raise Refused(texts.k52_unknown_section(name)) from exc


@dataclass(frozen=True)
class Folder:
    """The target's folder: its real path, where git is started, and its part of the path as the person gave
    it, ``.`` for none, which a K67 line names, so that a relative path prints no folder above it."""

    real: Path
    given: str


def pathspec(name: str) -> str:
    """A file name as a pathspec of the current folder: ``./`` before it, so that no pathspec magic such as
    ``:(top)`` is read. It is that one file only for a name that `_plain_name` lets pass."""
    return "./" + name


def _plain_name(path: str) -> None:
    """K71 where the file's name holds a character git reads in a pathspec, or a control character."""
    name = Path(path).name
    if any(char in _PATTERN_CHARACTERS or unicodedata.category(char) == "Cc" for char in name):
        raise Refused(texts.k71_pattern_name(path))


def _not_git_s_own(path: str) -> None:
    """K72 where the file's name starts with ``.git`` in any letter case, as ``.gitignore`` does: git reads
    such a file itself. The name ``.git`` alone is left to K51, as the folder where git keeps its data."""
    folded = Path(path).name.casefold()
    if folded.startswith(GIT_FOLDER) and folded != GIT_FOLDER:
        raise Refused(texts.k72_git_file_name(path))


def _git(folder: Folder, args: list[str]) -> subprocess.CompletedProcess[bytes]:
    """One read of git in `folder`, with none of the variables that name a repository, no ceiling, and told
    to cross a file system's edge, so that git finds the repository that holds `folder` itself; no pager, no
    prompt, and the rest of the caller's environment."""
    dropped = (*repository._REPOSITORY_VARIABLES, _CEILING)
    env = {k: v for k, v in os.environ.items() if k not in dropped}
    env.update({"LC_ALL": "C", "GIT_TERMINAL_PROMPT": "0", _CROSS: "1"})
    try:
        return subprocess.run(
            ["git", "--no-pager", *args],
            cwd=folder.real,
            capture_output=True,
            stdin=subprocess.DEVNULL,
            env=env,
        )
    except FileNotFoundError as exc:
        if exc.filename != "git":
            raise  # the folder went away: the system's own words, K59
        raise ConfigurationFailure(messages.c3_git_missing()) from exc
    except OSError as exc:  # a git that cannot be started
        raise GitFailed(_shown(folder, args), exc.strerror or type(exc).__name__) from exc


def _shown(folder: Folder, args: list[str]) -> str:
    return "git " + repository.by_hand(["-C", folder.given, *args])


def _failed(folder: Folder, args: list[str], done: subprocess.CompletedProcess[bytes]) -> GitFailed:
    return GitFailed(_shown(folder, args), f"exit {done.returncode}: {repository.first_line(done.stderr)}")


def _folder(path: str) -> Folder:
    """The target's folder, by its real path and as given; the system's own words where it is none."""
    shown = os.path.dirname(path) or "."
    folder = Path(os.path.realpath(Path(path).parent))
    found = repository.stat_or_none(folder)
    if found is None:
        raise FileNotFoundError(errno.ENOENT, os.strerror(errno.ENOENT), shown)
    if not stat.S_ISDIR(found.st_mode):
        raise NotADirectoryError(errno.ENOTDIR, os.strerror(errno.ENOTDIR), shown)
    return Folder(folder, shown)


def _in_work_tree(folder: Folder, path: str) -> bool:
    """Whether `folder` is in the work tree of a repository; K51 where it is inside a git folder."""
    args = ["rev-parse", "--is-inside-git-dir", "--is-inside-work-tree"]
    done = _git(folder, args)
    if done.returncode != 0:
        if b"not a git repository" in done.stderr:
            return False  # in no repository: the path is taken as it is
        raise _failed(folder, args, done)
    answers = done.stdout.decode("utf-8", "replace").split()
    if answers[:1] == ["true"]:
        raise Refused(texts.k51_seen_by_git(path, Place.GIT_FOLDER))
    return answers[1:2] == ["true"]


def _caseless(path: str) -> str:
    """The key of Unicode's canonical caseless match: two paths match where their keys are equal, whatever
    their letter case and their normal form."""
    return unicodedata.normalize("NFD", unicodedata.normalize("NFD", path).casefold())


def _tracked(folder: Folder, name: str) -> bool:
    """Whether the path of `name` is a path git tracks, by Unicode's canonical caseless match, since the
    system may take two such paths for one file. The whole paths from the repository's top are compared, so
    that a folder in another letter case counts too: git lists none of the tracked files in that one."""
    args = ["rev-parse", "--show-prefix", "--show-cdup"]
    done = _git(folder, args)
    if done.returncode != 0:
        raise _failed(folder, args, done)
    prefix, up = os.fsdecode(done.stdout).removesuffix("\n").rsplit("\n", 1)
    args = ["ls-files", "-z", "--full-name", "--", up or "."]
    done = _git(folder, args)
    if done.returncode != 0:
        raise _failed(folder, args, done)
    wanted = _caseless(prefix + name)
    return any(_caseless(entry) == wanted for entry in os.fsdecode(done.stdout).split("\0"))


def ignored(folder: Folder, name: str) -> bool:
    """Git's answer whether the repository that holds `folder` ignores `name` there, asked by its `pathspec`;
    K67 where git answers neither yes nor no."""
    args = ["check-ignore", "-q", "--", pathspec(name)]
    done = _git(folder, args)
    if done.returncode not in (_IGNORED, _NOT_IGNORED):
        raise _failed(folder, args, done)
    return done.returncode == _IGNORED


def _ask_git(path: str) -> Folder | None:
    """The folder of the target where it is in a repository's work tree, None where it is in none; K51
    where the path is inside a git folder, tracked, or not ignored."""
    name = Path(path).name
    folder = _folder(path)
    if name.casefold() == GIT_FOLDER or any(part.casefold() == GIT_FOLDER for part in folder.real.parts):
        raise Refused(texts.k51_seen_by_git(path, Place.GIT_FOLDER))
    if not _in_work_tree(folder, path):
        return None
    if _tracked(folder, name):
        raise Refused(texts.k51_seen_by_git(path, Place.TRACKED))
    if not ignored(folder, name):
        raise Refused(texts.k51_seen_by_git(path, Place.NOT_IGNORED))
    return folder


def _old(path: str) -> tuple[sheet.Sheet, int] | None:
    """The file `write` made before and its mode, or None where none stands; K54 where something else stands
    there, and the system's own words, as a write would meet them, where a folder stands."""
    try:
        found = os.stat(path)
    except FileNotFoundError:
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


def temporary_name(name: str) -> str:
    """A temporary name beside `name`: its stem, a random part, then its suffix, so that an ignore pattern
    of the stem's start or of the suffix covers it too."""
    target = Path(name)
    return f"{target.stem}.{secrets.token_hex(6)}{target.suffix}"


def _temporary(path: str, repository_folder: Folder | None) -> tuple[int, str] | None:
    """An open temporary file beside `path` and its path, or None where git does not ignore its name."""
    folder = os.path.dirname(path) or "."
    for _ in range(_NAME_TRIES):
        name = temporary_name(os.path.basename(path))
        if repository_folder is not None and not ignored(repository_folder, name):
            return None
        temporary = os.path.join(folder, name)
        try:
            return os.open(temporary, os.O_WRONLY | os.O_CREAT | os.O_EXCL | _NOFOLLOW, 0o600), temporary
        except FileExistsError:
            continue
        except OSError as exc:
            raise OSError(exc.errno, exc.strerror, folder) from exc  # the folder refused, not a name of ours
    raise FileExistsError(errno.EEXIST, os.strerror(errno.EEXIST), folder)


def _fill(descriptor: int, content: str) -> None:
    with os.fdopen(descriptor, "wb") as handle:
        handle.write(content.encode(sheet.ENCODING, sheet.ERRORS))
        handle.flush()
        os.fsync(handle.fileno())


def _write_whole(path: str, content: str, mode: int | None, repository_folder: Folder | None) -> None:
    """The file written in one step where it can be: a temporary file in the same folder, then a rename over
    the old one; in place where git does not ignore the temporary name."""
    made = _temporary(path, repository_folder)
    if made is None:
        _fill(os.open(path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC | _NOFOLLOW, 0o600), content)
        return
    descriptor, temporary = made
    try:
        _fill(descriptor, content)
        if mode is not None:
            os.chmod(temporary, mode)
        os.replace(temporary, path)
    except BaseException:
        try:
            os.unlink(temporary)  # the temporary file is this run's own, never the feedback file
        except OSError:
            pass  # gone already: nothing of this run is left
        raise


def _stdin() -> str:
    if sys.stdin is None:
        raise sheet.BadCall("standard input is closed")
    return sys.stdin.buffer.read().decode(sheet.ENCODING, sheet.ERRORS)


def _not_named_by_the_environment() -> None:
    """K59 where the caller's environment sets GIT_DIR or GIT_WORK_TREE, each by its presence alone: git asked
    in the target's folder, those variables dropped, could find no repository where one holds the path, and
    the file would stand untracked; kept, they would name a repository the folder does not tell. Unset, a
    --file inside that work tree is again in no repository git finds, so the advice names one outside it."""
    named = [variable for variable in _NAMING_VARIABLES if variable in os.environ]
    if named:
        shown = " and ".join(named)
        raise sheet.BadCall(
            f"the environment sets {shown}, so the folder of --file does not tell which repository holds the"
            f" path; run write with {shown} unset and with a --file outside the work tree of the repository"
            " the environment names"
        )


def _run(path: str, name: str) -> None:
    if not path:
        raise sheet.BadCall("argument --file: the value is empty, so it names no file")
    _not_named_by_the_environment()
    section = _section(name)
    if os.path.islink(path):
        raise Refused(texts.k53_link(path))
    _plain_name(path)
    _not_git_s_own(path)
    repository_folder = _ask_git(path)
    old = _old(path)
    text = _stdin()
    base, mode = old if old is not None else (sheet.fresh(__version__), None)
    _write_whole(path, sheet.replaced(base, section, text), mode, repository_folder)
    print(texts.k50_written(section, path))


def main(argv: Sequence[str]) -> int:
    if any(argument in sheet.HELP for argument in argv):
        print(texts.k58_write_usage())
        return EXIT_GREEN
    try:
        given = sheet.flags(TOOL, ("file", "section"), argv)
        _run(given["file"], given["section"])
    except sheet.BadCall as exc:
        print(texts.k59_write_could_not_run(str(exc)), file=sys.stderr)
        return EXIT_BROKEN
    except Refused as exc:
        print(str(exc), file=sys.stderr)
        return EXIT_RED
    except GitFailed as exc:
        print(texts.k67_git_failed(TOOL, exc.command, exc.detail), file=sys.stderr)
        return EXIT_BROKEN
    except ConfigurationFailure as exc:
        print(exc.broken.render(), file=sys.stderr)
        return EXIT_BROKEN
    except OSError as exc:
        reason = exc.strerror or type(exc).__name__
        detail = f"{exc.filename}: {reason}" if exc.filename else reason
        print(texts.k59_write_could_not_run(detail), file=sys.stderr)
        return EXIT_BROKEN
    return EXIT_GREEN
