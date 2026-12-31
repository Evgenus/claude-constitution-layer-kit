"""The one place a run of the checks starts a process, git and the module's scripts alike, and the
environment each one gets: no git hook, no filter and no network of the project's, no variable that names
another repository, and no way to the module's real log."""

from __future__ import annotations

import os
import re
import signal
import subprocess
import sys
import tempfile
import time
from collections.abc import Callable, Iterator, Mapping, Sequence
from contextlib import contextmanager, suppress
from pathlib import Path
from typing import IO

from .. import messages
from .model import CouldNotRun

KEPT_GIT_VARIABLES = ("GIT_CONFIG_GLOBAL", "GIT_CONFIG_SYSTEM", "GIT_CONFIG_NOSYSTEM")
SESSION_VARIABLES = ("CLAUDE_PLUGIN_DATA", "CLAUDE_PLUGIN_ROOT", "CLAUDE_PROJECT_DIR")  # the log goes there
SCRIPT_SECONDS: float = 120
OF_A_COMMIT = frozenset("cat-file diff log ls-tree merge-base rev-list rev-parse show".split())
GIT_SECONDS: float = 300  # a clone of a large project is the longest; the matcher's own calls have no limit
PROC, LSOF = Path("/proc"), "/usr/sbin/lsof"
NOT_A_SESSIONS = re.compile("PYTHON(PATH|HOME)|PYENV_(VERSION|DIR)|_PYENV_.*")


def answer(
    command: Sequence[str],
    folder: Path,
    seconds: float,
    env: Mapping[str, str],
    stdin: str | IO[bytes] = "",
    named: str = "",
) -> subprocess.CompletedProcess[bytes]:
    """One process, in a group of its own, given a text or an open file. When it ends, or its time does, the
    whole group ends. A process that starts a session of its own leaves the group, and can outlive the call: a
    known limit. `named` is what a reason calls the command, where the name of its file would not tell it."""
    name = named or " ".join(Path(word).name for word in command[:2])
    pipe = subprocess.PIPE
    given: IO[bytes] | int = pipe if isinstance(stdin, str) else stdin
    text = os.fsencode(stdin) if isinstance(stdin, str) else None
    try:
        child = subprocess.Popen(
            command, cwd=folder, env=dict(env), stdin=given, stdout=pipe, stderr=pipe, start_new_session=True
        )
    except OSError as exc:
        raise CouldNotRun(messages.o8_not_started(name, exc.strerror or str(exc))) from exc
    with child:
        try:
            out, err = child.communicate(text, timeout=seconds)
        except subprocess.TimeoutExpired as exc:
            raise CouldNotRun(messages.o8_no_answer(name, seconds)) from exc
        finally:
            with suppress(OSError):
                os.killpg(child.pid, signal.SIGKILL)
    return subprocess.CompletedProcess(command, child.returncode, out, err)


def ended(child: subprocess.Popen[bytes], seconds: float) -> bool:
    """Waits for a process that writes to files and leads a group of its own; False where its time ran out.
    The whole group ends with it, also where the wait is broken off."""
    try:
        child.wait(seconds)
        return True
    except subprocess.TimeoutExpired:
        return False
    finally:
        with suppress(OSError):
            os.killpg(child.pid, signal.SIGKILL)
        child.wait()


def stop_in(folder: Path, env: Mapping[str, str]) -> bool:
    """Stops each process of the person whose working folder lies in `folder`, such as one that started a
    session of its own and so left every group. False where some still stand after that, and for a folder
    whose path the list of processes writes in other signs, such as one with a line break."""
    if not str(folder).isprintable():
        return False
    for _ in range(5):
        found = [pid for pid, at in _working_folders(env) if at.is_relative_to(folder) and pid != os.getpid()]
        if not found:
            return True
        for pid in found:
            with suppress(OSError):
                os.kill(pid, signal.SIGKILL)
        time.sleep(0.1)  # a process takes a moment to go
    return False


def _working_folders(env: Mapping[str, str]) -> Iterator[tuple[int, Path]]:
    """The person's processes with their working folders: from `/proc`, or from `lsof` where there is none."""
    if PROC.joinpath("self", "cwd").exists():
        for entry in PROC.glob("[0-9]*"):
            with suppress(OSError):
                yield int(entry.name), (entry / "cwd").readlink()
        return
    command = [LSOF, "-a", "-d", "cwd", "-u", str(os.getuid()), "-Fpn"]
    said = answer(command, Path("/"), GIT_SECONDS, {**env, "LC_ALL": "en_US.UTF-8"}).stdout
    pid = 0
    for line in os.fsdecode(said).splitlines():
        if line.startswith("p"):
            pid = int(line[1:])
        elif line.startswith("n"):
            yield pid, Path(line[1:])


def git(folder: Path, env: Mapping[str, str], *args: str, stdin: str = "") -> str:
    """What a git command prints; its refusal is a check that could not run."""
    done = answer(["git", *args], folder, GIT_SECONDS, env, stdin)
    if done.returncode != 0:
        if args[0] in OF_A_COMMIT and no_commit(folder, env):
            raise CouldNotRun(messages.o8_no_commit())
        said = os.fsdecode(done.stderr).strip().splitlines()
        if not said:
            raise CouldNotRun(messages.o8_git_ended(args[0], done.returncode))
        raise CouldNotRun(messages.o8_git_failed(args[0], said[0]))
    return os.fsdecode(done.stdout)


def no_commit(folder: Path, env: Mapping[str, str]) -> bool:
    """Whether `HEAD` names a branch that has no commit yet. Git then ends 1 and says nothing; any other
    trouble ends in another number."""
    ask = ["git", "rev-parse", "--verify", "--quiet", "HEAD"]
    return answer(ask, folder, GIT_SECONDS, env).returncode == 1


def environment() -> dict[str, str]:
    """What every process of a run gets. A variable that names another repository is dropped, and so is the
    folder of the module's real log: a line of a run made here would be counted as a session's."""
    kept = {
        name: value
        for name, value in os.environ.items()
        if (not name.startswith("GIT_") or name in KEPT_GIT_VARIABLES) and name not in SESSION_VARIABLES
    }
    settings = [
        ("core.hooksPath", "/dev/null"),  # no git hook of the project
        ("core.fsmonitor", "false"),  # it can name a program, which `git status` starts
        ("log.showSignature", "false"),  # it starts `gpg.program`
        ("i18n.logOutputEncoding", "UTF-8"),  # as the gates read a message
    ]
    return {
        **kept,
        **_configured(settings, 0),
        "GIT_OPTIONAL_LOCKS": "0",  # `git status` then leaves the index as it is
        "GIT_ALLOW_PROTOCOL": "file",  # no network
        "GIT_NO_LAZY_FETCH": "1",
        "GIT_LFS_SKIP_SMUDGE": "1",
        "GIT_TERMINAL_PROMPT": "0",
        "PYTHONDONTWRITEBYTECODE": "1",  # no compiled file beside the module's scripts
    }


def _configured(settings: Sequence[tuple[str, str]], first: int) -> dict[str, str]:
    """Git settings as the variables that stand over every configuration file, from the number `first` on."""
    entries = {"GIT_CONFIG_COUNT": str(first + len(settings))}
    for number, (key, value) in enumerate(settings, start=first):
        entries |= {f"GIT_CONFIG_KEY_{number}": key, f"GIT_CONFIG_VALUE_{number}": value}
    return entries


def filters_off(root: Path, env: Mapping[str, str]) -> dict[str, str]:
    """`git status` starts the filter of a file whose times changed, and a checkout starts it for each file.
    It can be a program of the project, so each filter git knows is emptied. The cost: git then calls such a
    file changed."""
    names = {
        name.rpartition(".")[0]
        for name in git(root, env, "config", "--list", "--name-only", "-z").split("\0")
        if name.startswith("filter.")
    }
    off = (("clean", ""), ("smudge", ""), ("process", ""), ("required", "false"))
    entries = [(f"{name}.{key}", value) for name in sorted(names) for key, value in off]
    return _configured(entries, int(env["GIT_CONFIG_COUNT"]))


def as_a_session(env: Mapping[str, str]) -> dict[str, str]:
    """The environment a session's hook has: without the import path of this run, and without what pyenv put
    there to start this run's own Python, the folder it sets first on `PATH` among them."""
    started = "PYENV_VERSION" in env or "PYENV_DIR" in env
    own = {str(Path(prefix) / "bin") for prefix in (sys.prefix, sys.base_prefix)} if started else set()
    path = env.get("PATH", "").split(os.pathsep)
    while path and path[0] in own:
        del path[0]
    kept = {name: value for name, value in env.items() if not NOT_A_SESSIONS.fullmatch(name)}
    return kept | {"PATH": os.pathsep.join(path)}


@contextmanager
def ended_by_signals() -> Iterator[Callable[[], None]]:
    """SIGTERM and SIGHUP end the run as an interrupt does, so that what it made and what it started go with
    it. The function handed over ignores all three from then on, for the cleaning, which a signal would cut
    short; the first signal calls it too. One the caller ignores already, as `nohup` does, stays ignored."""
    before = {sent: signal.getsignal(sent) for sent in (signal.SIGINT, signal.SIGTERM, signal.SIGHUP)}
    heard = {sent: handler for sent, handler in before.items() if handler is not signal.SIG_IGN}

    def ignore() -> None:
        for sent in heard:
            signal.signal(sent, signal.SIG_IGN)

    def interrupt(*_: object) -> None:
        ignore()
        raise KeyboardInterrupt

    try:
        for sent in heard:
            signal.signal(sent, interrupt)
        yield ignore
    finally:
        for sent, handler in heard.items():
            signal.signal(sent, handler)


@contextmanager
def in_this_process(env: Mapping[str, str], scratch: Path) -> Iterator[None]:
    """The same environment, and the scratch folder, for this process itself, put back at the end. The shared
    matcher and the module's own reader of git take neither: they hand git the variables of this process."""
    variables, folder = dict(os.environ), tempfile.tempdir
    try:
        os.environ.clear()
        os.environ.update(env)
        tempfile.tempdir = str(scratch)
        yield
    finally:
        os.environ.clear()
        os.environ.update(variables)
        tempfile.tempdir = folder
