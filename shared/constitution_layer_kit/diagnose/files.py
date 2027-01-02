"""How the runner's own Python reads and writes in a run's folder, which is a stranger's work: no link is
followed at any step of a path, and nothing but a plain file of a fair size is read. Each step is opened
inside the folder opened before it, so a folder that is changed into a link meanwhile leads nowhere."""

from __future__ import annotations

import fcntl
import os
import shutil
import stat
import tempfile
from collections.abc import Callable, Iterator, Sequence
from contextlib import contextmanager, suppress
from dataclasses import dataclass
from enum import StrEnum
from pathlib import Path, PurePosixPath

from .. import messages
from ..errors import ConfigurationFailure
from ..model import Broken
from .model import CouldNotRun

BIG = 5_000_000  # a file above it is not read
MANY = 50_000  # the most files one walk gives
TEMPORARY = ("TMPDIR", "TEMP", "TMP")  # the variables that name the system's temporary folder
_FOLDER = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW


def _parts(path: str) -> tuple[str, ...]:
    """The steps of a path below a folder; one that leaves the folder is refused."""
    pure = PurePosixPath(path)
    if pure.is_absolute() or ".." in pure.parts or "\0" in path:
        raise CouldNotRun(messages.o8_leads_out(path))
    return pure.parts


@contextmanager
def _folder(top: Path, steps: tuple[str, ...], make: bool = False) -> Iterator[int]:
    at = os.open(top, _FOLDER)
    try:
        for step in steps:
            if make:
                with suppress(FileExistsError):
                    os.mkdir(step, dir_fd=at)
            below = os.open(step, _FOLDER, dir_fd=at)
            os.close(at)
            at = below
        yield at
    finally:
        os.close(at)


def read(top: Path, path: str) -> bytes | None:
    """The bytes of a plain file below `top`. None for what is not there, and for a link, a pipe, a device, a
    folder or a huge file."""
    steps = _parts(path)
    if not steps:
        return None
    try:
        with _folder(top, steps[:-1]) as folder:
            file = os.open(steps[-1], os.O_RDONLY | os.O_NONBLOCK | os.O_NOFOLLOW, dir_fd=folder)
    except OSError:
        return None
    try:
        state = os.fstat(file)
        if not stat.S_ISREG(state.st_mode) or state.st_size > BIG:
            return None
        with os.fdopen(file, "rb", closefd=False) as opened:
            return opened.read(BIG)
    finally:
        os.close(file)


def times(top: Path, path: str) -> tuple[int, int] | None:
    """When a plain file below `top` was last written, and when it came to its place or was changed there:
    the file system's own times, in nanoseconds. None where `read` gives none for its kind."""
    steps = _parts(path)
    try:
        with _folder(top, steps[:-1]) as folder:
            state = os.stat(steps[-1], dir_fd=folder, follow_symlinks=False)
    except (OSError, IndexError):
        return None
    return (state.st_mtime_ns, state.st_ctime_ns) if stat.S_ISREG(state.st_mode) else None


class Kind(StrEnum):
    FILE = "file"
    LINK = "link"
    FOLDER = "folder"
    OTHER = "other"  # a pipe, a socket or a device


@dataclass(frozen=True, slots=True)
class Thing:
    """What stands at a path, with no link followed and nothing of it read."""

    kind: Kind
    runs: bool  # its owner may start it as a program
    size: int
    stamp: tuple[int, int, int]  # it changes with each write, and each move to the place


def thing(top: Path, path: str) -> Thing | None:
    """What stands at a path below `top`; None where nothing does, or a link or a file is on the way."""
    steps = _parts(path)
    try:
        with _folder(top, steps[:-1]) as folder:
            state = os.stat(steps[-1], dir_fd=folder, follow_symlinks=False)
    except (OSError, IndexError):
        return None
    tests = ((stat.S_ISREG, Kind.FILE), (stat.S_ISLNK, Kind.LINK), (stat.S_ISDIR, Kind.FOLDER))
    kind = next((kind for test, kind in tests if test(state.st_mode)), Kind.OTHER)
    stamp = (state.st_ino, state.st_mtime_ns, state.st_ctime_ns)
    return Thing(kind, bool(state.st_mode & stat.S_IXUSR), state.st_size, stamp)


def target(top: Path, path: str) -> bytes | None:
    """Where a link below `top` leads, as the link itself writes it; None for anything else."""
    steps = _parts(path)
    try:
        with _folder(top, steps[:-1]) as folder:
            return os.fsencode(os.readlink(steps[-1], dir_fd=folder))
    except (OSError, IndexError):
        return None


def names(top: Path, path: str) -> list[str]:
    """The names in a folder below `top`, links and folders among them; none where it is no folder."""
    try:
        with _folder(top, _parts(path)) as folder:
            return sorted(os.listdir(folder))
    except OSError:
        return []


def write(top: Path, path: str, data: bytes, append: bool = False) -> None:
    """Writes a file below `top`, its folders made where they are missing. A link or a file in the place of a
    folder, and anything but a plain file in the place of the file, is refused and nothing is written."""
    steps = _parts(path)
    flags = os.O_WRONLY | os.O_CREAT | os.O_NOFOLLOW | os.O_NONBLOCK | (os.O_APPEND if append else 0)
    try:
        with _folder(top, steps[:-1], make=True) as folder:
            file = os.open(steps[-1], flags, 0o644, dir_fd=folder)
        with os.fdopen(file, "wb") as opened:
            if not stat.S_ISREG(os.fstat(file).st_mode):
                raise CouldNotRun(messages.o8_no_place(path))
            if not append:
                os.ftruncate(file, 0)
            opened.write(data)
    except (OSError, IndexError) as exc:
        raise CouldNotRun(messages.o8_no_place(path)) from exc


def below(top: Path, path: str = ".") -> Iterator[str]:
    """The paths, from `top` on, of the plain files in a folder below it and in all its folders."""
    given = 0
    start = PurePosixPath(*_parts(path))
    with suppress(OSError), _folder(top, start.parts) as folder:
        for at, _, names, descriptor in os.fwalk(".", dir_fd=folder):
            for name in sorted(names):
                with suppress(OSError):
                    if not stat.S_ISREG(os.lstat(name, dir_fd=descriptor).st_mode):
                        continue
                    yield str(start / at / name)
                    given += 1
                if given >= MANY:
                    return


def above(place: Path, folders: Sequence[Path]) -> Path | None:
    """The part of a path that is one of these folders, as the path writes it; None where it lies in none. The
    disk is asked, since a folder can have two names: in another case where the disk ignores it, or by a
    second path of the system's."""
    parts = [path for path in (place, *place.parents) if os.path.exists(path)]
    there = [folder for folder in folders if os.path.exists(folder)]
    return next((path for path in parts for folder in there if os.path.samefile(path, folder)), None)


def lies_in(place: Path, folders: Sequence[Path]) -> bool:
    """Whether a path, every link on its way followed, lies in one of these folders."""
    return above(Path(os.path.realpath(place)), folders) is not None


def outside(place: Path, project: Sequence[Path], refused: Callable[[str], Broken]) -> Path:
    """The real path of a folder that a run is to write in. One in the project ends the run, and `refused`
    says it."""
    real = Path(os.path.realpath(place))
    if lies_in(real, project):
        raise ConfigurationFailure(refused(str(real)))
    return real


def temporary(project: Sequence[Path], refused: Callable[[str], Broken]) -> Path:
    """The system's temporary folder, refused in the project too. Python tries it by a file of its own, so
    the folders the environment names are asked about first."""
    for name in TEMPORARY:
        if os.environ.get(name):
            outside(Path(os.environ[name]), project, refused)
    return outside(Path(tempfile.gettempdir()), project, refused)


def true_path(folder: Path) -> Path:
    """The path of a folder as the system itself tells it, in the case it was made with. The fence and the
    list of processes know a folder by that path alone."""
    real = Path(os.path.realpath(folder))
    if not hasattr(fcntl, "F_GETPATH"):
        return real
    opened = os.open(real, os.O_RDONLY)
    try:
        return Path(os.fsdecode(fcntl.fcntl(opened, fcntl.F_GETPATH, bytes(1024)).partition(b"\0")[0]))
    finally:
        os.close(opened)


def gone(folder: Path) -> bool:
    """Removes the folder of a run whole, also where the session shut a folder in it or locked a file. False
    where something of it stands."""
    met: set[str] = set()

    def open_up(remove: Callable[[str], object], path: str, _: BaseException) -> None:
        if path in met:
            return
        met.add(path)
        for shut in (os.path.dirname(path), path):
            with suppress(OSError):
                if hasattr(os, "lchflags"):
                    os.lchflags(shut, 0)
                if not os.path.islink(shut):
                    os.chmod(shut, 0o700)
        with suppress(OSError):
            if os.path.isdir(path) and not os.path.islink(path):
                shutil.rmtree(path, onexc=open_up)
            else:
                os.unlink(path)

    if os.path.lexists(folder):
        with suppress(RecursionError):
            shutil.rmtree(folder, onexc=open_up)
    return not os.path.lexists(folder)
