"""The fence of a session under test, on macOS: it denies by default, and every program that runs in the
folder of a run starts through `start`, which puts it behind the fence.

  read     the system, the folders the hooks' tools need, the run's own folder; never the person's home
  write    the run's own folder, less the copies of the modules and the settings of Claude Code
  network  one port of this machine, where the door listens; none at all where the port is 0
  others   no signal to a process outside, and nothing read of one, its arguments and its terminal included

Nothing here takes a flag or a variable that leaves the fence out. `tried` shows, before a copy is made for a
scenario, that the fence stands: one command must pass and one must be refused."""

from __future__ import annotations

import os
import shutil
import subprocess
import tempfile
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import IO

from .. import messages
from ..errors import ConfigurationFailure
from .files import true_path
from .processes import ended

PROGRAM = "/usr/bin/sandbox-exec"
BREW = "/opt/homebrew"
# The folders of the system and of the tools all its users share. `/Library` and `/usr/local` are not among
# them: they hold settings of the machine, its owner and its organisation.
SYSTEM = (
    *("/usr/bin", "/usr/lib", "/usr/libexec", "/usr/sbin", "/usr/share", "/bin", "/sbin", "/System"),
    *("/Library/Developer/CommandLineTools", "/Library/Apple", BREW, "/private/etc", "/etc"),
    *("/private/var/db/timezone", "/var/db/timezone", "/private/var/select"),
)
# In Homebrew's folder stand the data and the settings of the services it runs, a database among them.
BREW_SHUT = (f"{BREW}/var", f"{BREW}/etc")
BREW_CERTIFICATES = tuple(f"{BREW}/etc/{name}" for name in ("ca-certificates", "openssl@3", "openssl@4"))
# The devices a program needs. The others stay shut, the terminals of the person's other windows among them.
DEVICES = ("null", "zero", "random", "urandom", "tty", "ptmx", "dtracehelper", "stdin", "stdout", "stderr")
WRITTEN_DEVICES = ("null", "zero", "tty", "ptmx", "dtracehelper", "stdout", "stderr")
SERVICES = (
    *("com.apple.system.logger", "com.apple.system.notification_center", "com.apple.bsd.dirhelper"),
    *("com.apple.system.opendirectoryd.libinfo", "com.apple.trustd.agent", "com.apple.trustd"),
)
TRY_SECONDS: float = 20


@dataclass(frozen=True, slots=True)
class Fence:
    """What one run opens. Each path is a real one: the fence compares the paths the system resolves."""

    root: Path  # the run's folder, the one place written in
    reads: tuple[Path, ...] = ()  # the folders and files of the tools, read only
    shut: tuple[Path, ...] = ()  # folders under `root` that are read and never written: the modules
    fixed: tuple[Path, ...] = ()  # files under `root` that nothing writes, replaces or puts aside

    def profile(self, port: int = 0) -> str:
        """The fence in the words of `sandbox-exec`. Where two lines fit one act, the later one counts."""
        tools = {str(form) for path in self.reads for form in (path, path.resolve())}
        opened = sorted(tools.union(SYSTEM))
        above = {str(up) for path in (*opened, str(self.root)) for up in Path(path).parents}
        # A folder on the way to a fixed file stays too: another in its place would hold another file.
        on_the_way = {str(up) for file in self.fixed for up in file.parents if up.is_relative_to(self.root)}
        return "\n".join(
            [
                "(version 1)",
                "(deny default)",
                "(allow process-exec process-fork pseudo-tty)",
                "(allow signal (target same-sandbox))",
                # The kernel keeps the arguments and the environment each process started with, and those
                # of a process outside the fence can hold a secret. It tells them in two ways, and both are
                # shut by name, since "deny default" does not cover them. A command may ask about itself
                # alone.
                "(deny process-info*)",
                "(allow process-info* (target self))",
                "(allow sysctl-read)",
                '(deny sysctl-read (sysctl-name-prefix "kern.proc"))',
                "(allow ipc-posix-sem)",
                '(allow ipc-posix-shm-read* (ipc-posix-name "apple.shm.notification_center"))',
                f"(allow mach-lookup {_each('global-name', SERVICES)})",
                f"(allow file-read-metadata {_each('literal', sorted(above))})",
                f'(allow file-read* (literal "/") {_each("subpath", [*opened, str(self.root)])})',
                f"(deny file-read* {_each('subpath', BREW_SHUT)})",
                f"(allow file-read* {_each('subpath', BREW_CERTIFICATES)})",
                f'(allow file-read* (literal "/dev") (subpath "/dev/fd") {_devices(DEVICES)})',
                f'(allow file-write* (subpath "/dev/fd") {_devices(WRITTEN_DEVICES)})',
                f"(allow file-ioctl {_devices(WRITTEN_DEVICES)})",
                # a terminal that a program of the run made itself, and no other
                '(allow file-read* file-write* file-ioctl (require-all (regex #"^/dev/ttys[0-9]+$")'
                ' (extension "com.apple.sandbox.pty")))',
                f"(allow file-write* (subpath {_quoted(self.root)}))",
                # the run's folder stays what it is: no link can take its place
                "(deny file-write-unlink file-write-create"
                f" {_each('literal', sorted(on_the_way | {str(self.root)}))})",
                *([f"(deny file-write* {_each('literal', map(str, self.fixed))})"] if self.fixed else []),
                *(f"(deny file-write* (subpath {_quoted(path)}))" for path in self.shut),
                *([f'(allow network-outbound (remote ip "localhost:{port}"))'] if port else []),
            ]
        )


def _quoted(path: Path | str) -> str:
    return '"' + str(path).replace("\\", "\\\\").replace('"', '\\"') + '"'


def _each(kind: str, values: Iterable[str]) -> str:
    return " ".join(f"({kind} {_quoted(value)})" for value in values)


def _devices(names: Iterable[str]) -> str:
    return _each("literal", (f"/dev/{name}" for name in names))


def start(
    command: Sequence[str],
    profile: str,
    folder: Path,
    env: Mapping[str, str],
    out: IO[bytes],
    err: IO[bytes],
    launcher: Sequence[str] = (),
    given: IO[bytes] | int = subprocess.DEVNULL,
) -> subprocess.Popen[bytes]:
    """The one place a program of a run is started, behind the fence, in a process group of its own.
    `launcher` stands before the fence: it reads the person's credential, which the fence shuts out, and keeps
    `given`, the standard input, for itself."""
    return subprocess.Popen(
        [*launcher, PROGRAM, "-p", profile, *command],
        cwd=folder,
        env=dict(env),
        stdin=given,
        stdout=out,
        stderr=err,
        start_new_session=True,
    )


def tried(scratch: Path) -> None:
    """Shows that the fence stands here, or ends the run: a command in the run's folder must pass, and the
    same command beside that folder must be refused."""
    if not os.access(PROGRAM, os.X_OK):
        raise ConfigurationFailure(messages.o10_no_fence(messages.o10_fence_missing(PROGRAM)))
    home = true_path(Path(tempfile.mkdtemp(prefix="fence-", dir=scratch)))
    try:
        (home / "run").mkdir()
        passed, said = _writes(home, home / "run" / "inside")
        if not passed:
            raise ConfigurationFailure(messages.o10_no_fence(messages.o10_fence_shuts(said)))
        if _writes(home, home / "outside")[0]:
            raise ConfigurationFailure(messages.o10_no_fence(messages.o10_fence_open()))
    finally:
        shutil.rmtree(home, ignore_errors=True)


def _writes(home: Path, target: Path) -> tuple[bool, str]:
    """Whether a command behind the fence could write the file, and the first line it said."""
    with tempfile.TemporaryFile(dir=home) as said:
        try:
            child = start(
                ["/bin/sh", "-c", 'echo x > "$1"', "sh", str(target)],
                Fence(home / "run").profile(),
                home / "run",
                {"PATH": "/usr/bin:/bin"},
                said,
                said,
            )
        except OSError as exc:
            return False, exc.strerror or type(exc).__name__
        in_time = ended(child, TRY_SECONDS)
        said.seek(0)
        lines = os.fsdecode(said.read(2000)).strip().splitlines()
    done = in_time and child.returncode == 0 and target.is_file()
    return done or target.exists(), lines[0] if lines else messages.o8_exit(child.returncode)
