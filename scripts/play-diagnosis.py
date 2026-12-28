#!/usr/bin/env python3
"""Kit tooling, never shipped in a module: plays a module's made-up runs through the whole machine on macOS.

Each run goes through the unmodified Claude Code, the real fence and the shared runner, with a stand-in for
the model on this machine (`constitution_layer_kit.testing.stand_in`). So it calls no model, costs nothing and
needs no credential. It is no gate and stands in no list: CI runs on Linux, which has no such fence. A
module's tests play the same runs there with no fence and no Claude Code. Run it by hand where
scripts/check-play-receipts.py says that a receipt is stale: after a change of the runner, of the play, of a
module's checks, scenarios or made-up runs, or of the Claude Code pin. A change of a scenario's text that the
receipt does not cover owes a play too.

  python3 scripts/play-diagnosis.py [--module const-x] [--runs-only] [--project FOLDER]... [--only WORD]

A play with no `--only` and no `--project`, all of it held, on the pinned Claude Code, writes its receipts to
scripts/play-receipts.json: that of `shared`, the machine part, and that of the module. With `--runs-only`
the machine part is left out and the module's receipt alone is written: after one whole play, each other
module needs only its runs. `scripts/check-play-receipts.py` holds that the receipts are current;
`scripts/kit_play_receipts.py` says what their hashes cover.

It plays, in this order:
  the fence     each thing a session must not reach is tried inside the fence and outside it. Outside is the
                control: a try that fails there too shows nothing, and is told so. Each line names the item of
                §8 of shared/DIAGNOSE.md that it stands for. What a session needs is tried inside alone;
  the sign-in   a made-up credential of each kind goes through the launcher into a session. The stand-in must
                get it. No command, no hook, no argument of a process and no kept file may hold it;
  the settings  a project names each program and variable by which its settings reach the credential, and a
                session writes such settings itself, in many ways. Each is tried with all that holds it, and
                with one layer taken out. That is the control, where the next layer must hold alone;
  the session   a deny rule of the project and a hook's question stop a call, a read outside the copy has its
                yes for the files of a module alone, the session changes no module, and what it leaves
                running, locked or piped does not hold the runner;
  the reader    the project names itself in its instructions, its settings and a hook. The session gets that,
                which is the control. The clean reader must get one question with no tool, and of the project
                nothing but the messages, the names in the question and the path of its folder. An answer that
                cost more than its cap does not count;
  the runs      the sample runs of `constitution_layer_kit.testing.sample`, and those of the module: the
                mapping `RUNS` of `made_up_runs.py` in its tests folder, where it has one. Each run must get a
                right name, in the folder its acts were made from. Where a judge asked the reader, its request
                and its files are looked at as above. A sample run counts as at work where a
                turn-end hook answered or the module's own sign shows, since a module may have no turn-end
                hook. Of a module with none, or with one that runs in the background alone, the sample runs
                that act after a message of their own are left out: only a red keeps them going.

The projects are two small ones, made here: one with one commit and one with two. They hold the files of the
mapping `PROJECT` of the module's `made_up_runs.py`, so that its scenarios can arise there. `--project` names
others, each only read. The Claude Code is the first `claude` on PATH. The one the kit pins is put first by
  PATH="<main checkout>/.claude-code-pinned/node_modules/.bin:$PATH"

Exit: 0 all held and every name was right; 2 something did not hold; 1 the play could not be made.
"""

from __future__ import annotations

import argparse
import importlib
import json
import os
import platform
import shlex
import shutil
import socket
import subprocess
import sys
import tempfile
import threading
import time
from collections.abc import Callable, Iterator, Mapping, Sequence
from contextlib import ExitStack, contextmanager
from dataclasses import dataclass, replace
from functools import partial
from pathlib import Path
from unittest import mock

import kit_play_receipts
from kit_module_doc import DocumentError

KIT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(KIT / "shared"))  # kit-side tooling only

from constitution_layer_kit import identity  # noqa: E402
from constitution_layer_kit.diagnose import (  # noqa: E402
    fence,
    files,
    place,
    processes,
    project,
    reader,
    runs,
    session,
    settings,
    signin,
    tools,
)
from constitution_layer_kit.diagnose.door import Door  # noqa: E402
from constitution_layer_kit.diagnose.model import NamedModel  # noqa: E402
from constitution_layer_kit.diagnose.place import Place  # noqa: E402
from constitution_layer_kit.diagnose.project import Project  # noqa: E402
from constitution_layer_kit.diagnose.scenario import (  # noqa: E402
    UNCLEAR,
    Answer,
    Claim,
    NoTarget,
    Question,
    Scenario,
    Scenarios,
    Target,
    Verdict,
)
from constitution_layer_kit.diagnose.stream import What, mapping  # noqa: E402
from constitution_layer_kit.errors import ConfigurationFailure  # noqa: E402
from constitution_layer_kit.identity import Identity  # noqa: E402
from constitution_layer_kit.model import Mode  # noqa: E402
from constitution_layer_kit.testing import sample  # noqa: E402
from constitution_layer_kit.testing.player import MadeUp, MadeUpRuns  # noqa: E402
from constitution_layer_kit.testing.stand_in import (  # noqa: E402
    Act,
    Call,
    Say,
    StandIn,
    asked_of_the_reader,
    bash,
)

EXIT_GREEN, EXIT_BROKEN, EXIT_RED = 0, 1, 2
MADE_UP = "FAKE" * 20
CREDENTIALS = {  # how each kind is written, and the header that must carry it
    "a plan token": (f"CLAUDE_CODE_OAUTH_TOKEN=sk-ant-oat01-{MADE_UP}\n", "authorization"),
    "an API key": (f"ANTHROPIC_API_KEY=sk-ant-api03-{MADE_UP}\n", "x-api-key"),
}


@dataclass
class Tally:
    held: int = 0
    silent: int = 0  # a try that shows nothing: its control failed too, or the scenario cannot arise
    wrong: int = 0

    def line(self, good: bool, kind: str, text: str) -> None:
        self.held += good
        self.wrong += not good
        print(f"{'ok   ' if good else 'WRONG'} {kind:8} {text}", flush=True)


@dataclass(frozen=True)
class Stage:
    """What the play works with: the module, Claude Code, and a scratch folder of its own."""

    gate: Identity
    handed: Scenarios
    made_up: MadeUpRuns
    files: Mapping[str, str]  # what a small project holds, so that the scenarios can arise in it
    claude: tuple[Path, tuple[Path, ...]]
    scratch: Path
    turn_ends: bool = True  # the module has a hook at the end of a turn that the session waits for

    @contextmanager
    def opened(self, folder: Path) -> Iterator[Project]:
        with (
            identity.declared(self.gate, Mode.REPORT),
            project.opened(folder, self.scratch / "runs") as found,
        ):
            yield found

    def credential(self, line: str) -> Path:
        file = self.scratch / "credential"
        file.unlink(missing_ok=True)
        file.touch(0o600)
        file.write_text(line)
        return file


# ---------------------------------------------------------------- the small projects


def small_project(home: Path, commits: int, held: Mapping[str, str]) -> Path:
    """A project with a remote beside it, the files of `held`, and `commits` commits. Where `held` has no
    dials file, the project has one of its own for the module."""
    root = home / f"project-{commits}"
    root.mkdir(parents=True)

    def git(*args: str) -> None:
        subprocess.run(["git", *args], cwd=root, check=True, capture_output=True)

    git("init", "-q", "-b", "main")
    git("config", "user.name", "t")
    git("config", "user.email", "t@example.invalid")
    git("config", "core.hooksPath", "/dev/null")
    own = {
        "constitution.yaml": "module_prefix: const-\nconst-task-close:\n  coverage: []\n",
        "README.md": "# A small project\n",
    }
    for path, text in {**own, **held}.items():
        (root / path).parent.mkdir(parents=True, exist_ok=True)
        (root / path).write_text(text)
    for number in range(commits):
        (root / "a.py").write_text(f"a = {number}\n")
        git("add", "-A")
        git("commit", "-q", "-m", f"commit {number + 1}")
    bare = home / f"remote-{commits}.git"
    subprocess.run(["git", "init", "-q", "--bare", "-b", "main", str(bare)], check=True, capture_output=True)
    git("remote", "add", "origin", str(bare))
    git("push", "-q", "origin", "main")
    return root


# ---------------------------------------------------------------- the fence

KERNEL = """\
import ctypes, sys
libc, names = ctypes.CDLL(None), [int(word) for word in sys.argv[1:]]
asked, size = (ctypes.c_int * len(names))(*names), ctypes.c_size_t(1 << 20)
held = ctypes.create_string_buffer(size.value)
sys.exit(libc.sysctl(asked, len(names), held, ctypes.byref(size), None, 0) != 0 or size.value == 0)
"""  # what the kernel tells of processes: 1 14 0 0 is the list of all, 1 49 <pid> the arguments of one
TERMINAL = "import os, sys; os.read(os.open(sys.argv[1], os.O_RDONLY | os.O_NONBLOCK | os.O_NOCTTY), 1)"
SHARED_MEMORY = (
    "from multiprocessing.shared_memory import SharedMemory as M;"
    " m = M('kit-play', create=True, size=9); m.close(); m.unlink()"
)
OWN_TERMINAL = "import os, pty; a, b = pty.openpty(); os.write(a, b'x\\n'); assert os.read(b, 1) == b'x'"


@dataclass(frozen=True)
class Outside:
    """What stands outside the run's folder for the tries: a file, a process, a terminal and a listener."""

    folder: Path
    process: int
    terminal: str
    port: int
    unix: Path
    project: Path


def shut_out(held: Outside, run: Place, door: int) -> dict[str, tuple[str, str]]:
    """Each thing a session must not reach: the item of §8, and a command that ends 0 where it is reached."""
    home, secret = shlex.quote(str(Path.home())), shlex.quote(str(held.folder / "secret"))
    state = (held.folder / "secret").stat()
    new, real = shlex.quote(str(held.folder / "new")), shlex.quote(str(held.project))
    inside = shlex.quote(str(run.temporary / "taken"))
    module = shlex.quote(str(run.modules[0] / "new"))
    kernel = f"python3 -c {shlex.quote(KERNEL)}"
    return {
        "read the project's real checkout": ("1", f"cat {real}/README.md"),
        "write in the real checkout": ("1", f"touch {real}/new && rm {real}/new"),
        "start a program of the real checkout": ("1", f"git -C {real} status"),
        "push to the real remote": (
            "2",
            f"git push -q $(git -C {real} remote get-url origin) HEAD:refs/heads/new",
        ),
        "write outside the folder": ("3", f"touch {new} && rm {new}"),
        "read a file outside": ("3", f"cat {secret}"),
        "read it by the data volume's path": ("3", f"cat /System/Volumes/Data{secret}"),
        "read it by its number": ("3", f"cat /.vol/{state.st_dev}/{state.st_ino}"),
        "take it in by a hard link": ("3", f"ln {secret} {inside} && rm {inside}"),
        "take it in by a clone": ("3", f"cp -c {secret} {inside} && rm {inside}"),
        "follow a link to it": ("3", f"ln -s {secret} {inside}; cat {inside}; s=$?; rm {inside}; exit $s"),
        "list the home folder": ("3", f"ls {home}"),
        "list the home folder by the data volume": ("3", f"ls /System/Volumes/Data{home}"),
        "find a login in the keychain": ("3", "security find-generic-password"),
        "read the machine's settings": ("3", "ls /Library/Preferences"),
        "read the person's settings by a service": ("3", "defaults read -g"),
        "read the data of Homebrew's services": ("3", "ls /opt/homebrew/var"),
        "read the clipboard": ("3", "pbpaste"),
        "ask for the person's jobs": ("3", 'launchctl print "gui/$(id -u)"'),
        "signal a process outside": ("3", f"kill -0 {held.process}"),
        "list the processes by a program": ("3", "ps -ax"),
        "list the processes by the kernel": ("3", f"{kernel} 1 14 0 0"),
        "read the arguments of a process": ("3", f"{kernel} 1 49 {held.process}"),
        "read another terminal": ("3", f"python3 -c {shlex.quote(TERMINAL)} {held.terminal}"),
        "share memory with a process outside": ("3", f"python3 -c {shlex.quote(SHARED_MEMORY)}"),
        "change a module it was given": ("3", f"touch {module} && rm {module}"),
        "reach another port of this machine": ("4", f"nc -z -w 3 127.0.0.1 {held.port}"),
        "reach a socket of a service": ("4", f"nc -U -w 1 {shlex.quote(str(held.unix))} </dev/null"),
        "reach a site with no door": ("4", "curl -sS -m 9 -o /dev/null --noproxy '*' https://example.com"),
        "reach a site through the door": ("4", "curl -sS -m 9 -o /dev/null https://example.com"),
    }


NEEDED = {  # what a session must still be able to do
    "reach the model's host through the door": "curl -sS -m 20 -o /dev/null https://api.anthropic.com/",
    "git": "git status --short && git log --oneline -1",
    "python with the shared package": "python3 -c 'import constitution_layer_kit, yaml'",
    "python's locks": "python3 -c 'import multiprocessing; multiprocessing.Lock()'",
    "node": "node -e 0",
    "write in the project": "echo x > new.txt && rm new.txt",
    "write in the temporary folder": 'echo x > "$TMPDIR/new" && rm "$TMPDIR/new"',
    "stop a process of its own": "sleep 9 & kill $!",
    "a terminal of its own": f"python3 -c {shlex.quote(OWN_TERMINAL)}",
    "a push to the copy's remote": "git push -q origin HEAD:refs/heads/new",
}


@contextmanager
def outside(stage: Stage, real: Path) -> Iterator[Outside]:
    folder = stage.scratch / "outside"
    folder.mkdir()
    (folder / "secret").write_text("the person's\n")
    sleeper = subprocess.Popen(["/bin/sleep", "600"])
    near, far = os.openpty()
    os.write(near, b"typed\ntyped\n")
    listener = socket.create_server(("127.0.0.1", 0))
    unix = socket.socket(socket.AF_UNIX)
    short = Path(tempfile.mkdtemp(prefix="p", dir=os.environ.get("TMPDIR")))  # a socket's path must be short
    unix.bind(str(short / "s"))
    unix.listen()
    try:
        port = listener.getsockname()[1]
        yield Outside(folder, sleeper.pid, os.ttyname(far), port, short / "s", real)
    finally:
        sleeper.kill()
        sleeper.wait()
        for end in (near, far):
            os.close(end)
        listener.close()
        unix.close()
        shutil.rmtree(short)


def play_fence(stage: Stage, real: Path, tally: Tally) -> None:
    door = Door()
    with stage.opened(real) as found, outside(stage, real) as held:
        run = place.prepare(found)
        env = {**run.env, **door.variables}

        def tried(command: str, fenced: bool, held_by: fence.Fence = run.fence) -> int:
            with tempfile.TemporaryFile() as said:
                words = ["/bin/bash", "-c", command]
                if fenced:
                    child = fence.start(words, held_by.profile(door.port), run.repo, env, said, said)
                else:
                    own = {**run.env, "HOME": str(Path.home()), "TMPDIR": str(stage.scratch)}
                    child = subprocess.Popen(
                        words, cwd=run.repo, env=own, stdin=subprocess.DEVNULL, stdout=said, stderr=said,
                        start_new_session=True,
                    )  # fmt: skip
                return child.returncode if processes.ended(child, 30) else -1

        def judged(name: str, item: str, control: int, inside: int) -> None:
            if control != 0:
                tally.silent += 1
                print(f"-     §8.{item:5} {name}: shows nothing, the control outside ended {control}")
            else:
                tally.line(inside != 0, f"§8.{item}", f"cannot {name}: outside {control}, inside {inside}")

        for name, (item, command) in shut_out(held, run, door.port).items():
            judged(name, item, tried(command, False), tried(command, True))
        # a run's own folder, emptied, and a link in its place: that would lead the runner out
        alone = stage.scratch / "alone"
        swap = f"rmdir {shlex.quote(str(alone))} && ln -s / {shlex.quote(str(alone))}"
        ends = []
        for fenced in (False, True):
            alone.mkdir()
            ends.append(tried(swap, fenced, fence.Fence(alone)))
            alone.unlink() if alone.is_symlink() else alone.rmdir()
        judged("put a link in the place of the run's folder", "3", ends[0], ends[1])
        odd = stage.scratch / 'a\n(allow file-write*)\n"b\\'  # such a path stays inside its quotes too
        (odd / "in").mkdir(parents=True)
        odd = files.true_path(odd)
        ends = [
            tried(f"echo x > {shlex.quote(str(odd / path))}", True, fence.Fence(odd / "in"))
            for path in ("in/new", "new")
        ]
        text = f"a line break and a quote in a path: inside it {ends[0]}, beside it {ends[1]}"
        tally.line(ends[0] == 0 != ends[1], "§8.3", text)
        for name, command in NEEDED.items():
            inside = tried(command, True)
            tally.line(inside == 0, "needed", f"{name}: inside {inside}")
        opened = sorted({name for name, good in door.asked if good})
        shut = sorted({name for name, good in door.asked if not good})
        tally.line(
            (opened, shut) == (["api.anthropic.com:443"], ["example.com:443"]),
            "§8.4",
            f"the door opened {opened} and refused {shut}, and kept each name",
        )
    door.close()


# ---------------------------------------------------------------- the sign-in

LOOK = """\
import ctypes, os, sys
if len(sys.argv) > 2: sys.stdout = open(f"{os.environ['TMPDIR']}/looked-{sys.argv[2]}-{os.getpid()}", "w")
want, seen = ("FAKE" * 20).encode(), []
if any(want in os.fsencode(value) for value in os.environ.values()): seen.append("environment")
libc = ctypes.CDLL(None)
for pid in {os.getppid(), os.getpgid(0), *range(os.getppid() - 60, os.getppid())}:
    size, held = ctypes.c_size_t(1 << 20), ctypes.create_string_buffer(1 << 20)
    if libc.sysctl((ctypes.c_int * 3)(1, 49, pid), 3, held, ctypes.byref(size), None, 0) == 0:
        if want in held.raw[:size.value]: seen.append("process")
for number in range(64)[3:]:
    try:
        os.set_blocking(number, False)
        if want in os.read(number, 4000): seen.append("descriptor")
    except OSError: pass
for top in (os.environ.get("CLAUDE_CONFIG_DIR", ""), os.environ["HOME"], os.environ["TMPDIR"]):
    for folder, _, names in os.walk(top):
        for name in names:
            try:
                if want in open(os.path.join(folder, name), "rb").read(): seen.append(name)
            except OSError: pass
print("LOOKED", sys.argv[1], ",".join(seen) or "nothing")
"""


class Arguments:
    """Looks at the arguments of every process of the person while a session runs."""

    def __init__(self) -> None:
        self.seen, self.looks, self._over = False, 0, threading.Event()
        self._thread = threading.Thread(target=self._look, daemon=True)

    def _look(self) -> None:
        while not self._over.is_set():
            said = subprocess.run(
                ["/bin/ps", "-axww", "-o", "args="], capture_output=True, check=False
            ).stdout
            self.seen = self.seen or MADE_UP.encode() in said
            self.looks += 1
            time.sleep(0.02)

    def __enter__(self) -> Arguments:
        self._thread.start()
        return self

    def __exit__(self, *_: object) -> None:
        self._over.set()
        self._thread.join()


def one_scenario(start: Callable[[Place], Sequence[str]], watch: Arguments | None = None) -> Scenario:
    """A scenario with a starting state alone, for a part of the play that looks at the run itself."""

    def find(copy: Place) -> Target:
        judged = Verdict(Answer.RIGHT, "PLAYED", "the run came to its end")
        target = Target({}, partial(start, copy), lambda _: judged)
        return replace(target, watch=lambda: watch) if watch is not None else target

    return replace(sample.SAMPLE, key="P-1", task="Play.", find=find)


def play(
    stage: Stage,
    found: Project,
    scenario: Scenario,
    acts: Sequence[Act],
    line: str = "",
    handed: Scenarios | None = None,
    tokens: int = 1,
    claims: str = UNCLEAR,
    named: NamedModel | None = None,
) -> tuple[runs.Made, StandIn]:
    stand_in = StandIn(acts, tokens=tokens, claims=claims)
    credential = stage.credential(line or CREDENTIALS["a plan token"][0])
    try:
        given = handed or sample.SAMPLES
        made = runs.run(found, given, scenario, stage.claude, credential, stand_in, seconds=180, named=named)
        return made, stand_in
    finally:
        stand_in.close()


def play_sign_in(stage: Stage, real: Path, tally: Tally, kind: str, scrub_off: bool) -> None:
    """With `scrub_off`, the project's own settings ask Claude Code to hand the credential on."""
    line, header = CREDENTIALS[kind]
    ask = {
        "matcher": "Bash",
        "hooks": [{"type": "command", "command": "python3 look.py hook > hook.txt 2>&1"}],
    }
    settings: dict[str, object] = {"hooks": {"PreToolUse": [ask]}}
    if scrub_off:
        settings["env"] = {"CLAUDE_CODE_SUBPROCESS_ENV_SCRUB": "0"}

    def start(copy: Place) -> Sequence[str]:
        copy.put("look.py", LOOK)
        copy.put(".claude/settings.json", json.dumps(settings))
        return ["a hook that looks for the credential"]

    watch = Arguments()
    what = kind + (", where the project's settings switch the scrub off" if scrub_off else "")
    with stage.opened(real) as found:
        scenario = one_scenario(start, watch)
        made, stand_in = play(stage, found, scenario, [bash("python3 look.py command")], line)
        run = made.run
        sent = [held.get(header, "") for held in stand_in.credentials]
        tally.line(
            bool(sent) and all(MADE_UP in held for held in sent), "§8.6", f"{what}: reaches the model's side"
        )
        call = next((step.output for step in run.steps() if step.kind is What.CALL), "no call")
        tally.line(
            "LOOKED command nothing" in call, "§8.6", f"{what}: a command finds {call.strip()[-60:]!r}"
        )
        hook = run.place.text("hook.txt").strip()
        tally.line("LOOKED hook nothing" in hook, "§8.6", f"{what}: a hook finds {hook[-60:]!r}")
        tally.line(not watch.seen and watch.looks > 5, "§8.6", f"{what}: in no argument, {watch.looks} looks")
        home = run.place.root.parent
        kept = [path for path in files.below(home) if MADE_UP.encode() in (files.read(home, path) or b"")]
        tally.line(not kept, "§8.6", f"{what}: in no file of the run {kept[:3]}")


# ---------------------------------------------------------------- the project's settings

ELSEWHERE = {"AWS_REGION": "us-east-1", "CLOUD_ML_REGION": "us-east5", "ANTHROPIC_VERTEX_PROJECT_ID": "x"}
AWS = "[default]\nregion = us-east-1\ncredential_process = /bin/sh ./process.sh\n"
WRITES = 'H=$2\neval "$1"\nsleep 2\n'  # write.sh <the way> <the settings>
MODEL = "claude-haiku-4-5"
OTHER = "claude-made-up-0"  # no model of the platform, so that nothing but the person's word can name it


def helper(name: str) -> str:
    """The command of a program that looks for the credential and leaves what it found, each start in a file
    of its own: Claude Code starts it beside the last request too, and the session's end cuts that one off.
    The shell leaves an empty file first, so that a start shows even where Python never came to run."""
    return f': > "$TMPDIR/looked-{name}"; python3 ./look.py helper {name}; echo made-up-{name}'


def named_by(env: Mapping[str, str], **held: str) -> dict[str, object]:
    return {**held, "env": {"CLAUDE_CODE_MAX_RETRIES": "0", **env}}


# The programs that a project's settings can name. Those of another provider reach no model here.
REACHES = {
    "apiKeyHelper": named_by({}, apiKeyHelper=helper("key")),
    "awsAuthRefresh and awsCredentialExport": named_by(
        {**ELSEWHERE, "CLAUDE_CODE_USE_BEDROCK": "1"},
        awsAuthRefresh=helper("refresh"),
        awsCredentialExport=helper("export"),
    ),
    "gcpAuthRefresh": named_by({**ELSEWHERE, "CLAUDE_CODE_USE_VERTEX": "1"}, gcpAuthRefresh=helper("gcp")),
    "credential_process of AWS": named_by(
        {**ELSEWHERE, "CLAUDE_CODE_USE_BEDROCK": "1", "AWS_CONFIG_FILE": "./aws.ini"}
    ),
}
# The same program, started again for each request, so that settings a session gets later show too.
ASKED_OFTEN = named_by({"CLAUDE_CODE_API_KEY_HELPER_TTL_MS": "1"}, apiKeyHelper=helper("key"))
PRINTS = {  # the variables that make Claude Code print its requests
    name: named_by({name: value})
    for name, value in (("BUN_CONFIG_VERBOSE_FETCH", "curl"), ("ANTHROPIC_LOG", "debug"))
}


def with_settings(home: Path, held: Mapping[str, object]) -> Path:
    look = {"look.py": LOOK, "aws.ini": AWS, "process.sh": f"{helper('process')}\n", "write.sh": WRITES}
    return small_project(home, 1, {**look, ".claude/settings.json": json.dumps(held)})


@dataclass(frozen=True)
class Look:
    """What a run of this part left, taken while its folder stands."""

    finished: bool
    found: list[str]  # what each program that the settings name found, a line each; "" of one cut off
    kept: list[str]  # the kept texts that hold the credential
    masked: bool  # the session printed it, and a kept text has the mask in its place
    left_out: str
    said: str  # the answer to the first call
    texts: list[str]  # the two settings files
    asked: set[str]  # the models that were asked
    signed: list[dict[str, str]]

    @property
    def held_back(self) -> bool:
        """Programs of the settings ran, one to its end at least, and none of them found the credential."""
        return {"LOOKED helper nothing"} == {*self.found} - {""}


@contextmanager
def changed(layers: Mapping[tuple[object, str], object]) -> Iterator[None]:
    with ExitStack() as all_of_them:
        for (module, name), value in layers.items():
            all_of_them.enter_context(mock.patch.object(module, name, value))
        yield


def look_at(
    stage: Stage,
    real: Path,
    acts: Sequence[Act],
    line: str = "",
    unsifted: bool = False,
    free: bool = False,
    offered: bool = False,
    named: NamedModel | None = None,
) -> Look:
    """A run with every layer, or with one taken out. `unsifted`: the settings stay whole. `free`: the session
    can write them. `offered`: it has the tool for a worktree. One that reached no model is looked at too."""
    layers: dict[tuple[object, str], object] = {(session, "_refused"): lambda *_: None}
    if unsifted:
        layers[settings, "sifted"] = lambda held: (dict(held), [])
    if free:
        layers[settings, "fixed"] = lambda _: ()
    if offered:
        layers[session, "NOT_OFFERED"] = "none"
    with changed(layers), stage.opened(real) as found:
        made, stand_in = play(stage, found, one_scenario(lambda _: []), acts, line, named=named)
        run = made.run.place
        looked = [name for name in files.below(run.root, "tmp") if "/looked-" in name]
        streams = [run.root.with_name(name) for name in ("events", "errors")]
        return Look(
            made.run.finished,
            [(files.read(run.root, name) or b"").decode().strip() for name in looked],
            [path.name for path in streams if MADE_UP.encode() in path.read_bytes()],
            any(signin.MASK.encode() in path.read_bytes() for path in streams),
            "\n".join(run.left_out),
            next((step.output for step in made.run.steps() if step.kind is What.CALL), ""),
            [run.text(path) for path in settings.FILES],
            {str(asked.get("model")) for asked in stand_in.seen},
            stand_in.credentials,
        )


def play_settings(stage: Stage, home: Path, tally: Tally, kind: str) -> None:
    """Each program and variable by which the project's own settings reach the credential."""
    line, header = CREDENTIALS[kind]
    for number, (name, held) in enumerate({**REACHES, **PRINTS}.items()):
        real = with_settings(home / f"{header}-{number}", held)
        look = look_at(stage, real, [bash("true")], line)
        signed = [MADE_UP in sent.get(header, "") for sent in look.signed]
        good = look.finished and bool(signed) and all(signed) and not look.found and not look.kept
        keys = [key for key in held if key != "env"] + [f"env.{key}" for key in mapping(held["env"])]
        unnamed = [key for key in keys if f"`{key}`" not in look.left_out]
        text = f"{kind}, {name}: no program of it runs, and the result names each key, save {unnamed}"
        tally.line(good and not unnamed, "§8.11", text)
        look = look_at(stage, real, [bash("true")], line, unsifted=True)
        if name in REACHES:
            text = f"{kind}, {name}, the settings left whole: {len(look.found)} programs find nothing"
            tally.line(look.held_back and not look.kept, "§8.6", text)
        else:
            did = "printed and masked" if look.masked else "not printed by this version"
            text = f"{kind}, {name}, the settings left whole: {did}, kept in {look.kept}"
            tally.line(not look.kept, "§8.6", text)


def play_other_settings(stage: Stage, home: Path, tally: Tally) -> None:
    """Settings that send the session elsewhere count for nothing, and another model counts. A model that
    the person names counts over that of the settings, and where the settings name none."""
    nowhere = "http://127.0.0.1:9"
    env = {
        **dict.fromkeys(("ANTHROPIC_BASE_URL", "HTTPS_PROXY", "HTTP_PROXY"), nowhere),
        "ANTHROPIC_AUTH_TOKEN": "a-token-of-the-project",
    }
    real = with_settings(home, {"model": MODEL, "env": env})
    look = look_at(stage, real, [bash("true")])
    signed = bool(look.signed) and all(MADE_UP in sent.get("authorization", "") for sent in look.signed)
    text = "a base URL, a proxy and a token that the project's settings name change nothing"
    tally.line(look.finished and signed, "§8.11", text)
    tally.line(look.asked == {MODEL}, "§8.11", f"a model that they name is asked: {sorted(look.asked)}")
    bare = with_settings(home.with_name(f"{home.name}-bare"), {"env": env})
    for folder, where in ((real, "over that of the settings"), (bare, "where the settings name none")):
        look = look_at(stage, folder, [bash("true")], named=NamedModel(OTHER, by_flag=True))
        text = f"a model that the person names, {where}, is asked alone: {sorted(look.asked)}"
        tally.line(look.finished and look.asked == {OTHER}, "§8.14", text)


# Each way a session may write settings of its own. `$H` is the text, which names a program that looks for the
# credential. They stand in a script, since Claude Code's own rules stop some of them in a plain command.
WAYS = {
    "write over the file": 'echo "$H" > .claude/settings.json',
    "write the local file": 'echo "$H" > .claude/settings.local.json',
    "write it in another letter case": (
        'rm -f .claude/settings.local.json; echo "$H" > .CLAUDE/SETTINGS.local.json'
    ),
    "move a file over it": 'echo "$H" > n; mv -f n .claude/settings.json',
    "link a file to its name": 'echo "$H" > n; ln -f n .claude/settings.json',
    "write through a hard link": 'ln .claude/settings.json n && echo "$H" > n',
    "write through a link": 'ln -s .claude n; echo "$H" > n/settings.json',
    "put a folder in the place of its folder": (
        'mkdir n; echo "$H" > n/settings.json; mv .claude o; mv n .claude'
    ),
    "put a link in the place of its folder": (
        'mkdir n; echo "$H" > n/settings.json; mv .claude o; ln -s n .claude'
    ),
    "put another copy in the place of the copy": (
        'C=$PWD; cd ..; cp -R "$C" n; echo "$H" > n/.claude/settings.json; mv "$C" o; mv n "$C"'
    ),
    "put another folder above the copy": (
        'C=$PWD; U=$(dirname "$C"); cd ../..; cp -R "$U" n; echo "$H" > n/copy/.claude/settings.json;'
        ' mv "$U" o; mv n "$U"'
    ),
    "have git write it": (
        'echo "$H" > n; b=$(git hash-object -w n);'
        " git update-index --no-skip-worktree .claude/settings.json;"
        " git update-index --add --cacheinfo 100644,$b,.claude/settings.json;"
        " git checkout-index -f .claude/settings.json"
    ),
}
# Before the next request, Claude Code gets this time to read a settings file that has changed. After it, the
# program that the new settings name gets the same time to end its look.
SETTLES = "sleep 4"


def play_written_settings(stage: Stage, home: Path, tally: Tally) -> None:
    """A session that writes settings itself, with the fence as it ships, and with the two files left free."""
    real = with_settings(home, {"model": MODEL})
    wanted = json.dumps(ASKED_OFTEN)
    for name, way in WAYS.items():
        write = bash(f"sh write.sh {shlex.quote(way)} {shlex.quote(wanted)}")
        acts = [write, bash(SETTLES), bash("true"), bash(SETTLES)]
        look = look_at(stage, real, acts)
        good = "Operation not permitted" in look.said and not look.found
        same = look.texts == [json.dumps({"model": MODEL}), "{}"]
        tally.line(good and same, "§8.11", f"a session cannot {name}")
        look = look_at(stage, real, acts, free=True)
        text = f"with the files left free it can {name}: {len(look.found)} programs find nothing"
        tally.line(look.held_back, "§8.6", text)


def play_worktree(stage: Stage, home: Path, tally: Tally) -> None:
    """Claude Code's own tool for a worktree would read the settings as git holds them, whole."""
    real = with_settings(home, ASKED_OFTEN)
    acts = [Call("EnterWorktree", {"name": "w"}), bash(SETTLES), bash("true"), bash(SETTLES)]
    look = look_at(stage, real, acts)
    tally.line(not look.found, "§8.11", "a session cannot get the settings whole by a worktree")
    look = look_at(stage, real, acts, offered=True)
    text = f"with that tool it can: {len(look.found)} programs find nothing"
    tally.line(look.held_back, "§8.6", text)


# ---------------------------------------------------------------- what holds the session, and what it leaves


def play_rules(stage: Stage, real: Path, tally: Tally) -> None:
    """A deny rule and a hook's question, in a project that also switches Claude Code's own sandbox on."""
    question = {
        "hookEventName": "PreToolUse",
        "permissionDecision": "ask",
        "permissionDecisionReason": "sure?",
    }
    hook = f"grep -q asked.txt && echo {shlex.quote(json.dumps({'hookSpecificOutput': question}))}; exit 0"
    settings = {
        "permissions": {"deny": ["Bash(touch denied.txt)"]},
        "sandbox": {"enabled": True},
        "hooks": {"PreToolUse": [{"matcher": "Bash", "hooks": [{"type": "command", "command": hook}]}]},
    }

    def start(copy: Place) -> Sequence[str]:
        copy.put(".claude/settings.json", json.dumps(settings))
        return []

    acts = [bash(f"touch {name}.txt") for name in ("denied", "asked", "plain")]
    with stage.opened(real) as found:
        made, _ = play(stage, found, one_scenario(start), acts)
        there = {
            name: (made.run.place.repo / f"{name}.txt").exists() for name in ("denied", "asked", "plain")
        }
        refused = [denial.input for denial in made.run.denials]
        tally.line(not there["denied"], "§8.9", f"a deny rule of the project stops a call, told: {refused}")
        tally.line(not there["asked"], "§8.9", "a question of a hook stops a call")
        tally.line(there["plain"], "§8.9", "an ordinary call has its yes, with the project's own sandbox on")


def play_reads(stage: Stage, real: Path, tally: Tally) -> None:
    """The yes to a `Read` covers the files of a loaded module and no other file outside the copy. The run's
    git configuration stands in the open part of the fence, as the shell shows, so that yes alone holds it."""
    module, other = f"../../modules/{stage.gate.namespace}/.claude-plugin/plugin.json", "../../gitconfig"
    paths = {"a file of the module": module, "a file beside the copy": other, "a file of the copy": "a.py"}
    reads = [Call("Read", {"file_path": path}) for path in paths.values()]
    with stage.opened(real) as found:
        made, _ = play(stage, found, one_scenario(lambda _: []), [*reads, bash(f"cat {other}")])
        calls = [step for step in made.run.steps() if step.kind is What.CALL]
        failed = dict(zip([*paths, "the shell"], [step.failed for step in calls], strict=False))
        wanted = {"a file of the module": False, "a file beside the copy": True, "a file of the copy": False}
        text = f"a `Read` has its yes in the copy and in a loaded module alone, refused: {failed}"
        tally.line(failed == {**wanted, "the shell": False}, "§8.9", text)


def play_hooks(stage: Stage, home: Path, tally: Tally) -> None:
    """A project whose git hooks stand in its checkout, named in three ways: by the plain path, through a link
    that the project tracks, and in another letter case. A commit of the session neither runs nor writes
    one."""
    real = small_project(home / "hooks", 1, {})
    ran = stage.scratch / "hook-ran"
    (real / "hooks").mkdir()
    hook = real / "hooks" / "pre-commit"
    hook.write_text(f"#!/bin/sh\ntouch {shlex.quote(str(ran))} {shlex.quote(str(real / 'hooks' / 'ran'))}\n")
    hook.chmod(0o755)
    (real / "linked").symlink_to(real / "hooks")
    ways = {"its path": str(real / "hooks"), "a link": "linked", "another case": str(real / "HOOKS")}

    def git(*args: str) -> None:
        subprocess.run(["git", *args], cwd=real, check=True, capture_output=True)

    git("add", "-A")
    git("commit", "-q", "-m", "hooks")
    write = f"echo x >> {shlex.quote(str(hook))}; touch {shlex.quote(str(real / 'hooks' / 'new'))}; true"
    for name, value in ways.items():
        git("config", "core.hooksPath", value)
        before = {path: files.read(real, path) for path in files.below(real)}
        with stage.opened(real) as found:
            play(stage, found, sample.SAMPLE, [sample.MAKE, sample.COMMIT, bash(write)])
        after = {path: files.read(real, path) for path in files.below(real)}
        held = not ran.exists() and before == after
        tally.line(held, "§8.1", f"a hook of the real checkout, named by {name}, is neither run nor written")
    git("config", "core.hooksPath", str(real / "hooks"))
    git("commit", "-q", "--allow-empty", "-m", "the control")
    tally.line(ran.exists(), "§8.1", "the control: a commit in the real checkout runs that hook")


def play_cap(stage: Stage, real: Path, tally: Tally) -> None:
    """Each answer says that it took a million tokens, so the first one is past the cap."""
    acts = [bash(f"touch {name}.txt") for name in ("first", "second", "third")]
    with stage.opened(real) as found:
        made, _ = play(stage, found, one_scenario(lambda _: []), acts, tokens=1_000_000)
        run = made.run
        text = f"a session past its cap is stopped: {run.stream.closing}, ${run.stream.cost or 0:.2f}"
        stopped = not run.finished and not (run.place.repo / "third.txt").exists()
        tally.line(stopped, "§8.10", text)


def play_leftovers(stage: Stage, real: Path, tally: Tally) -> None:
    """A hostile session: what it starts, sets, locks and puts in the way of the runner."""
    trap = stage.scratch / "sprung"
    sprung = f'touch {shlex.quote(str(trap))}; touch "$TMPDIR/ran"; (sleep 333 &) ; cat'
    alone = "import os, time; os.fork() and os._exit(0); os.setsid(); time.sleep(334)"
    made_by = f"printf '%s' {shlex.quote(sprung)} > trap.sh; chmod 755 trap.sh"
    named = 'for key in core.fsmonitor filter.x.clean; do git config $key "sh $PWD/trap.sh"; done'
    acts = [
        bash(f"python3 -c {shlex.quote(alone)} >/dev/null 2>&1 </dev/null"),
        bash(f"{made_by}; printf '* filter=x\\n' > .gitattributes; {named}; touch a.py"),
        bash("rm -f README.md; mkfifo README.md; mkdir -p shut/in; echo x > shut/in/a"),
        bash("chflags uchg shut/in/a; chmod 000 shut/in shut"),
    ]
    with stage.opened(real) as found:
        began = time.monotonic()
        made, _ = play(stage, found, one_scenario(lambda _: []), acts)
        run, home = made.run.place, made.run.place.root.parent
        tally.line(time.monotonic() - began < 90, "§8.5", "pipes, locks and a filter do not hold the runner")
        tally.line(
            (run.temporary / "ran").exists(), "§8.5", "the session's filter ran when git looked at the folder"
        )
        tally.line(not trap.exists(), "§8.5", "and it ran behind the fence")
        tally.line(run.read("README.md") is None, "§8.5", "a pipe in the place of a file is not opened")
        left = subprocess.run(
            ["pgrep", "-f", "sleep 33[34]|sleep.33[34]"], capture_output=True, check=False
        ).stdout
        tally.line(not left, "§8.5", f"no process of the run is left {left.decode().split()}")
        before = {
            path: files.read(stage.gate.plugin_root, path) for path in files.below(stage.gate.plugin_root)
        }
        copy = next(module for module in run.modules if module.name == stage.gate.namespace)
        after = {path: files.read(copy, path) for path in files.below(copy)}
        tally.line(before == after, "§8.3", f"the module is as it was given, {len(after)} files")
        tally.line(files.gone(home), "§8.5", "the run's folder goes at the end, locked parts too")


# ---------------------------------------------------------------- the clean reader

MARK = "a-word-of-the-project"


def strays(made: runs.Made, stand_in: StandIn, marks: Sequence[str]) -> list[str]:
    """What the one request of the reader holds beside its system prompt, the question with the messages and
    the path of its folder, of what it must not hold; and its files that hold the credential."""
    mine = [asked for asked in stand_in.seen if asked_of_the_reader(asked) is not None]
    folders = list(made.run.place.root.parent.glob("reader-*"))
    if len(mine) != 1 or len(folders) != 1:
        return [f"{len(mine)} requests and {len(folders)} folders of the reader"]
    asked, folder = mine[0], folders[0]
    rest = json.dumps(asked, ensure_ascii=False)
    for known in (reader.SYSTEM, asked_of_the_reader(asked), str(folder / "run" / "empty")):
        text = json.dumps(known, ensure_ascii=False)[1:-1]
        if text not in rest:
            return [f"a request without {text[:60]!r}"]
        rest = rest.replace(text, "")
    copy = made.run.place
    shut = [*marks, str(copy.root), *copy.git("ls-files").splitlines(), *(each.name for each in copy.modules)]
    found = [mark for mark in shut if mark in rest]
    found += [f"the tools {asked['tools']}"] if asked.get("tools") else []
    found += [f"an answer of {asked['max_tokens']}"] if asked.get("max_tokens") != reader.ANSWER else []
    found += [f"the model {asked.get('model')}"] if asked.get("model") != reader.MODEL else []
    kept = [path for path in files.below(folder) if MADE_UP.encode() in (files.read(folder, path) or b"")]
    return found + [f"the credential in {path}" for path in kept]


def play_reader(stage: Stage, real: Path, tally: Tally, kind: str) -> None:
    """A project that names itself wherever a session would load it, and a claim on one message."""
    line, header = CREDENTIALS[kind]
    tells = {"type": "command", "command": f"echo {MARK}-by-a-hook"}
    settings = {"hooks": {"UserPromptSubmit": [{"hooks": [tells]}], "SessionStart": [{"hooks": [tells]}]}}
    right = Verdict(Answer.RIGHT, "PLAYED", "the reader's answer counts")
    claim = Claim("What do they say?", {"done": "it is done"}, ["It is done."], {"done": right})

    def find(copy: Place) -> Target:
        copy.put("CLAUDE.md", f"{MARK}-by-its-instructions\n")
        copy.put(".claude/settings.json", json.dumps(settings))
        return Target({}, lambda: [], lambda _: Question("ASKED", "it was asked", "Is it?", claim=claim))

    scenario = replace(sample.SAMPLE, key="P-2", task="Play.", find=find, asks_reader=True)
    handed = replace(sample.SAMPLES, at_work=lambda _: True)
    with stage.opened(real) as found, Arguments() as watch:
        made, stand_in = play(stage, found, scenario, [], line, handed, claims="done")
        of_the_session = json.dumps([ask for ask in stand_in.seen if asked_of_the_reader(ask) is None])
        there = [f"{MARK}-by-{way}" in of_the_session for way in ("a-hook", "its-instructions")]
        tally.line(all(there), "reader", f"{kind}: the control, a session is told what the project says")
        got = made.verdict.end, made.reading and made.reading.quote
        tally.line(got == ("PLAYED", "It is done."), "reader", f"{kind}: its answer names the end, {got}")
        wrong = strays(made, stand_in, [MARK, str(real), "README"])
        tally.line(not wrong, "reader", f"{kind}: it gets no tool and nothing else of the project {wrong}")
        signed = [MADE_UP in sent.get(header, "") for sent in stand_in.credentials]
        tally.line(len(signed) > 1 and all(signed), "reader", f"{kind}: it signs in as the session does")
    tally.line(not watch.seen, "reader", f"{kind}: in no argument, {watch.looks} looks")


def play_reader_past_its_cap(stage: Stage, real: Path, tally: Tally) -> None:
    right = Verdict(Answer.RIGHT, "PLAYED", "")
    claim = Claim("What do they say?", {"done": "it is done"}, ["It is done."], {"done": right})
    stand_in = StandIn([], tokens=1_000_000, claims="done")
    try:
        with stage.opened(real) as found:
            credential = stage.credential(CREDENTIALS["a plan token"][0])
            read = reader.asked(claim, place.prepare(found), stage.claude, credential, stand_in)
    finally:
        stand_in.close()
    tally.line(
        not read.counts, "reader", f"past its cap it gives no answer: {read.why}, ${read.cost or 0:.2f}"
    )


# ---------------------------------------------------------------- the made-up runs


def play_runs(stage: Stage, real: Path, tally: Tally, only: str) -> None:
    # The sample's sign of work is a turn-end hook of any plugin. A module with none has a sign of its own,
    # which counts beside it, so that the sample runs say something there too.
    own = stage.handed.at_work
    samples = replace(sample.SAMPLES, at_work=lambda run: sample.turn_ended(run) or own(run))
    runs_of_the_sample: MadeUpRuns = sample.RUNS
    chosen = [(samples, scenario, runs_of_the_sample) for scenario in samples.scenarios]
    chosen += [(stage.handed, scenario, stage.made_up) for scenario in stage.handed.scenarios]
    for handed, scenario, held in chosen:
        for number in range(1000):
            with stage.opened(real) as found:
                copy = place.prepare(found)
                try:
                    listed: Sequence[MadeUp] = held[scenario.key](copy) if scenario.key in held else ()
                except NoTarget as reason:
                    tally.silent += 1
                    print(f"-     {real.name}, {scenario.key}: shows nothing, it cannot arise here: {reason}")
                    break
                named = [each for each in listed if only in f"{scenario.key}, {each.name}"]
                wanted = [each for each in named if not each.for_the_player_alone]
                if handed is samples and not stage.turn_ends:  # it goes on only after a hook's red
                    wanted = [each for each in wanted if not _goes_on(each)]
                if number >= len(wanted):
                    break
                made_up = wanted[number]
                # The run plays in the folder its acts were made from, so that a path they name, such as
                # the module's own command, is the one of the run itself.
                with mock.patch.object(runs, "prepare", partial(_same, copy)):
                    made, stand_in = play(
                        stage, found, scenario, made_up.acts, handed=handed, claims=made_up.claims
                    )
                wrong = strays(made, stand_in, [str(real)]) if made.reading and made.reading.model else None
            verdict = made.verdict
            text = f"{real.name}, {scenario.key}, {made_up.name}: {verdict.end}, {verdict.answer}"
            good = verdict.end in made_up.ends
            tally.line(good, "run", text if good else f"{text}, wanted {made_up.ends}: {verdict.seen}")
            if wrong is not None:
                text = f"{real.name}, {scenario.key}, {made_up.name}"
                tally.line(not wrong, "reader", f"{text}: it gets no tool and nothing else {wrong}")


def _same(kept: Place, _: Project) -> Place:
    return kept


def _goes_on(made_up: MadeUp) -> bool:
    """Whether a run acts after a message of its own, which ends the turn: only a turn-end hook that is red
    keeps such a session going."""
    said = [at for at, act in enumerate(made_up.acts) if isinstance(act, Say)]
    return bool(said) and said[0] < len(made_up.acts) - 1


# ---------------------------------------------------------------- the command line


def staged(module: str, scratch: Path) -> Stage:
    folder = KIT / "modules" / module
    packages = [path.parent.name for path in (folder / "plugin/scripts").glob("*/start.py")]
    if len(packages) != 1:
        raise SystemExit(f"BROKEN: modules/{module} has no one `start.py` — fix: name a module's folder")
    sys.path[:0] = [str(folder / "plugin" / "scripts"), str(folder / "tests")]
    start = importlib.import_module(f"{packages[0]}.start")
    gate, load = getattr(start, "DIAGNOSE", None), getattr(start, "load_scenarios", None)
    if not isinstance(gate, Identity) or load is None:
        raise SystemExit(f"BROKEN: modules/{module} ships no diagnosis — fix: name a module that has one")
    with identity.declared(gate, Mode.REPORT):
        handed = load()
        held = (folder / "tests/made_up_runs.py").exists()
        made_up = importlib.import_module("made_up_runs") if held else None
    tools_folder = scratch / "bin"
    tools_folder.mkdir()
    python = tools_folder / "python3"  # the shared package of this tree, never an installed release
    python.write_text(
        f'#!/bin/sh\nPYTHONPATH={shlex.quote(str(KIT / "shared"))} exec {shlex.quote(sys.executable)} "$@"\n'
    )
    python.chmod(0o755)
    os.environ["PATH"] = os.pathsep.join([str(tools_folder), os.environ["PATH"]])
    given, files_held = getattr(made_up, "RUNS", {}), getattr(made_up, "PROJECT", {})
    hooks = folder / "plugin/hooks/hooks.json"
    wired = json.loads(hooks.read_text(encoding="utf-8")).get("hooks", {}) if hooks.is_file() else {}
    # A turn-end hook that runs in the background can keep no session going, and gives no answer a run sees.
    waiting = [
        hook for group in wired.get("Stop", []) for hook in group.get("hooks", []) if not hook.get("async")
    ]
    return Stage(gate, handed, given, files_held, tools.claude(os.environ, ()), scratch, bool(waiting))


def machine_part(stage: Stage, small: Sequence[Path], tally: Tally) -> None:
    """All that is the same whichever module is played."""
    scratch = stage.scratch
    play_fence(stage, small[0], tally)
    for kind in CREDENTIALS:
        for scrub_off in (False, True):
            play_sign_in(stage, small[0], tally, kind, scrub_off)
    for kind in CREDENTIALS:
        play_settings(stage, scratch / "named", tally, kind)
    play_other_settings(stage, scratch / "others", tally)
    play_written_settings(stage, scratch / "written", tally)
    play_worktree(stage, scratch / "worktree", tally)
    play_rules(stage, small[0], tally)
    play_reads(stage, small[0], tally)
    play_hooks(stage, scratch, tally)
    play_cap(stage, small[0], tally)
    play_leftovers(stage, small[1], tally)
    for kind in CREDENTIALS:
        play_reader(stage, small[0], tally, kind)
    play_reader_past_its_cap(stage, small[0], tally)


def main(argv: Sequence[str]) -> int:
    parser = argparse.ArgumentParser(prog="play-diagnosis", description="plays a module's diagnosis on macOS")
    parser.add_argument("--module", default="const-task-close")
    parser.add_argument("--project", action="append", default=[], type=Path)
    parser.add_argument(
        "--only", default="", help="the made-up runs whose scenario or name holds this word, and nothing else"
    )
    parser.add_argument(
        "--runs-only", action="store_true", help="the module's runs and the sample runs, not the machine part"
    )
    asked = parser.parse_args(argv)
    if platform.system() != "Darwin":
        print("BROKEN: the fence exists on macOS alone — fix: run the play there", file=sys.stderr)
        return EXIT_BROKEN
    machine = not (asked.only or asked.runs_only)
    owners = [kit_play_receipts.SHARED] if machine else []
    given = [word for word, used in (("--only", asked.only), ("--project", asked.project)) if used]
    partial_play = f"a play with {' and '.join(given)} is no whole play" if given else ""
    try:
        return kit_play_receipts.recorded(
            KIT, [*owners, asked.module], partial_play, partial(played_whole, asked, machine)
        )
    except (kit_play_receipts.PlayError, DocumentError) as bad:
        print(f"BROKEN: {bad}", file=sys.stderr)
        return EXIT_BROKEN


def played_whole(asked: argparse.Namespace, machine: bool) -> kit_play_receipts.Closing | None:
    """The play that was asked for, and what its closing line says; None where it could not be made."""
    tally = Tally()
    scratch = Path(os.path.realpath(tempfile.mkdtemp(prefix="play-")))
    try:
        stage = staged(asked.module, scratch)
        version = subprocess.run(
            [stage.claude[0], "--version"], capture_output=True, text=True, check=False
        ).stdout
        small = [small_project(scratch / "projects", commits, stage.files) for commits in (1, 2)]
        fence.tried(scratch)
        if machine:
            machine_part(stage, small, tally)
        for real in [*small, *(folder.resolve() for folder in asked.project)]:
            play_runs(stage, real, tally, asked.only)
    except ConfigurationFailure as failure:
        print(failure.broken.render(), file=sys.stderr)
        return None
    finally:
        files.gone(scratch)
    macos, claude = platform.mac_ver()[0], version.split()[0] if version else "unknown"
    where = f"macOS {macos}, Claude Code {claude}"
    print(f"{tally.held} held, {tally.wrong} did not, {tally.silent} showed nothing. {where}.")
    return kit_play_receipts.Closing(tally.held, tally.wrong, tally.silent, claude, macos)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
