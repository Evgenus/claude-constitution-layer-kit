"""Fixtures of the shared runner of scenarios: the fence, the door, the sign-in, the session, the reading of
its stream and the verdict, through this module's identity, turn-end hook and entry.

No case needs macOS, the fence or Claude Code. A case that plays a run puts a plain start in the place of
`fence.start`, by name, through the shared player; all else is the code that ships. What only the real fence
can show stands in the kit's play on macOS. Each item plays several cases, each on a small project of its
own."""

from __future__ import annotations

import ast
import json
import os
import re
import shlex
import shutil
import signal
import socket
import subprocess
import sys
import threading
import time
from collections.abc import Callable, Iterator, Mapping, Sequence
from contextlib import contextmanager
from dataclasses import replace
from functools import partial
from io import StringIO
from pathlib import Path

import pytest
from constitution_layer_kit import __version__, messages
from constitution_layer_kit.diagnose import (
    door,
    entry,
    fence,
    files,
    place,
    plugins,
    processes,
    runs,
    signin,
    stream,
    tools,
)
from constitution_layer_kit.diagnose.model import CouldNotRun
from constitution_layer_kit.diagnose.place import Place
from constitution_layer_kit.diagnose.project import Project
from constitution_layer_kit.diagnose.scenario import (
    UNCLEAR,
    Accepted,
    Answer,
    NoTarget,
    Scenario,
    Scenarios,
    Target,
    Verdict,
)
from constitution_layer_kit.diagnose.session import Run
from constitution_layer_kit.diagnose.stream import Denial, Step, What
from constitution_layer_kit.errors import ConfigurationFailure
from constitution_layer_kit.testing import player, sample
from constitution_layer_kit.testing.acceptance import item
from constitution_layer_kit.testing.harness import Result, fake_program
from constitution_layer_kit.testing.player import MadeUp
from constitution_layer_kit.testing.playing import ready, unclocked
from constitution_layer_kit.testing.sample import COMMIT, KEY, MAKE, SAMPLE
from constitution_layer_kit.testing.small_project import python_with, same
from constitution_layer_kit.testing.stand_in import Act, Say, bash
from task_close_gate import diagnose_scenarios, start
from test_diagnose import (
    LOCAL_SETTINGS,
    SETTINGS,
    Small,
    play,  # noqa: F401  (the fixture that plays each case)
    state,
    unchanged,
)

NOTHING_MADE = "BROKEN: the run could not be made — no verdict is given"
MODULE = "const-task-close"
DIAGNOSE = Path(entry.__file__).resolve().parent
HANDED = Scenarios((SAMPLE,), diagnose_scenarios.at_work)


# ---------------------------------------------------------------- how a run is played


def broken_by(act: Callable[[], object], line: str) -> None:
    with pytest.raises(ConfigurationFailure) as caught:
        act()
    same(caught.value.broken.render(), line)


@contextmanager
def made(
    small: Small,
    *acts: Act,
    judge: Callable[[Run], Verdict] | None = None,
    handed: Scenarios = HANDED,
    scenario: Scenario = SAMPLE,
    cut: bool = False,
    hanging: bool = False,
) -> Iterator[runs.Made]:
    """A whole run and its verdict. `hanging`: the session makes git hang, so the hook keeps its clock."""
    if judge is not None:
        found_before = scenario.find
        scenario = replace(scenario, find=lambda copy: replace(found_before(copy), judge=judge))
    if not hanging:
        unclocked(small)
    with small.opened() as found:
        yield player.played(
            found, handed, scenario, MadeUp("a run", (), acts, cut), small.home, as_claude_code=True
        )


def told(done: runs.Made, accepted: str | None = None) -> str:
    return "\n".join(runs.told(SAMPLE, done, accepted))


def holds(text: str, *words: str) -> None:
    for word in words:
        assert word in text, f"{word!r} is not in:\n{text}"


# ---------------------------------------------------------------- the sign-in

# What a program behind the launcher finds: the variables that a sign-in could stand in, its words, what its
# standard input gives, and each pipe by the variable that Claude Code reads its number from.
PRINTS = """\
held=$CLAUDE_CODE_OAUTH_TOKEN$ANTHROPIC_API_KEY$ANTHROPIC_AUTH_TOKEN$CLAUDE_CODE_USE_BEDROCK
printf '%s|' "$held" "$*" "$(cat)"
for number in "$CLAUDE_CODE_OAUTH_TOKEN_FILE_DESCRIPTOR" "$CLAUDE_CODE_API_KEY_FILE_DESCRIPTOR"; do
    [ -z "$number" ] || cat "/dev/fd/$number"
    printf '|'
done
env > environment
"""


def credential(small: Small, text: str, mode: int = 0o600) -> Path:
    file = small.home / "a credential"
    file.unlink(missing_ok=True)
    file.write_text(text)
    file.chmod(mode)
    return file


def launched(small: Small, file: Path, program: str = PRINTS) -> tuple[int, str, str, str]:
    """The exit code, what the program printed, its errors, and the words that mask the credential."""
    own = {
        **os.environ,
        "CLAUDE_CODE_OAUTH_TOKEN": "old",
        "ANTHROPIC_API_KEY": "old",
        "ANTHROPIC_AUTH_TOKEN": "old",
        "CLAUDE_CODE_USE_BEDROCK": "1",
        "CLAUDE_CODE_OAUTH_TOKEN_FILE_DESCRIPTOR": "0",
        "CLAUDE_CODE_API_KEY_FILE_DESCRIPTOR": "0",
    }
    read, write = os.pipe()
    with os.fdopen(read) as words, os.fdopen(write, "wb") as told_by:
        with (small.home / "out").open("wb") as out, (small.home / "err").open("wb") as err:
            small.patch.setattr(
                fence, "PROGRAM", str(fake_program(small.home / "open", 'shift 2; exec "$@"\n'))
            )
            child = fence.start(
                ["/bin/sh", "-c", program, "x"],
                "a profile",
                small.home,
                own,
                out,
                err,
                signin.launcher(file),
                told_by,
            )
            code = child.wait(60)
        told_by.close()
        said = [(small.home / name).read_text() for name in ("out", "err")]
        return code, said[0], said[1], words.read()


def launcher_takes(small: Small, line: str, mode: int, seen: str) -> None:
    """One line, also with no line end; the older variables are dropped, whatever they hold. The value comes
    by a pipe alone, and stands in no variable at all."""
    value = line.partition("=")[2]
    for text in (line, f"{line}\n"):
        file = credential(small, text, mode)
        same(launched(small, file), (0, seen, "", f"s/{value}/(the credential)/g\n"))
        assert value not in (small.home / "environment").read_text(), "a variable holds the credential"
        signin.checked(file, small.home, os.environ)


def launcher_tells_how_the_program_ended(small: Small) -> None:
    file = credential(small, "ANTHROPIC_API_KEY=made-up\n")
    same(launched(small, file, "echo said; echo why >&2; exit 7")[:3], (7, "said\n", "why\n"))
    same(launched(small, file, "kill -9 $$")[:3], (137, "", ""))  # no word of the shell's own


MADE_UP = "sk-ant-oat01-made_up"
LINE = f"CLAUDE_CODE_OAUTH_TOKEN={MADE_UP}"


def credential_in_what_is_printed(small: Small) -> None:
    """What the session printed is masked before anyone reads it: on both streams, more than once in a line,
    beside bytes that are no text, and where the last line has no end."""
    (small.home / "run").mkdir()
    events, errors = small.home / "run/events", small.home / "run/errors"
    events.write_bytes(f'{{"a": "{MADE_UP} {MADE_UP}"}}\n\xff\n'.encode("latin-1"))
    errors.write_text(f"x-api-key: {MADE_UP}x")
    _, _, _, words = launched(small, credential(small, f"{LINE}\n"))
    held = small.write("words", words)
    with held.open("rb") as given:
        signin.masked(given, (events, errors))
    same(events.read_bytes(), b'{"a": "(the credential) (the credential)"}\n\xff\n')
    same(errors.read_text().strip(), "x-api-key: (the credential)x")
    same(sorted(os.listdir(small.home / "run")), ["errors", "events"])


def what_cannot_be_masked_is_not_kept(small: Small) -> None:
    """No text that could still hold the credential is read: the files go, and the run ends."""
    events, errors = small.home / "events", small.home / "errors"
    events.write_text(MADE_UP)
    held = small.write("words", f"s/{MADE_UP}/x/g\n")  # the second file is not there, so `sed` fails
    with small.opened(), held.open("rb") as given:
        broken_by(
            lambda: signin.masked(given, (events, errors)),
            "BROKEN: const-task-close: your credential could not be taken out of what the session printed, so"
            " none of it was read — fix: see that the disk of the scratch folder has room, and make the run"
            " again",
        )
    assert not events.exists(), "a text with the credential was kept"


NO_LINE = (
    "BROKEN: const-task-close: the credential file {} does not hold one credential line and nothing else —"
    " fix:"
    " run `claude setup-token` and write one line, CLAUDE_CODE_OAUTH_TOKEN=<the token>, with no quotes, into"
    " a"
    " file that only you can read (chmod 600); ANTHROPIC_API_KEY=<the key> works too, and is billed per use"
)
NO_FILE = NO_LINE.replace(
    "does not hold one credential line and nothing else", "is no plain file that can be read"
)


def launcher_refuses(small: Small, text: str) -> None:
    """Nothing is started, and nothing of the file runs or is said."""
    file = credential(small, text.format(home=small.home))
    code, out, err, words = launched(small, file)
    same((code, out, words), (signin.NO_CREDENTIAL, "", ""))
    assert "made-up" not in err, err
    assert not small.sprung(), "a command in the file ran"
    with small.opened():
        broken_by(lambda: signin.checked(file, small.home, os.environ), NO_LINE.format(file))


def launcher_refuses_a_file(small: Small) -> None:
    with small.opened():
        shown = credential(small, "CLAUDE_CODE_OAUTH_TOKEN=made-up\n", 0o640)
        line = (
            f"BROKEN: const-task-close: others can read the credential file {shown} — fix: run: chmod 600"
            f" '{shown}'"
        )
        broken_by(lambda: signin.checked(shown, small.home, os.environ), line)
        link, pipe = small.home / "link", small.home / "pipe"
        link.symlink_to(credential(small, "CLAUDE_CODE_OAUTH_TOKEN=made-up\n"))
        os.mkfifo(pipe, 0o600)
        for file in (link, pipe, small.home, small.home / "gone"):
            broken_by(partial(signin.checked, file, small.home, os.environ), NO_FILE.format(file))


def credential_in_reach(small: Small) -> None:
    """A file in the project would go into the copy, and one in a folder the fence opens could be read."""
    inside = small.write("token", "x")
    line = (
        "BROKEN: const-task-close: the credential file {} lies in {}, which a session under test can read or"
        " gets"
        " a copy of — fix: move the file to a folder of your own outside it, such as your home folder"
    )
    with small.opened() as found:
        broken_by(lambda: signin.out_of_reach(inside, found.tops), line.format(inside, small.root))
        signin.out_of_reach(small.home / "token", found.tops)
    small.patch.setattr(fence, "SYSTEM", (str(small.home),))
    with pytest.raises(ConfigurationFailure, match="which a session under test can read"), made(small, MAKE):
        pytest.fail("the session was started")


@item(74, "the launcher takes one credential line of either kind from a private file, and refuses all else")
def test_launcher(play: Callable[..., None]) -> None:  # noqa: F811
    play(
        partial(launcher_takes, line="CLAUDE_CODE_OAUTH_TOKEN=made-up_1", mode=0o600, seen="|||made-up_1||"),
        partial(launcher_takes, line="ANTHROPIC_API_KEY=made-up_2", mode=0o400, seen="||||made-up_2|"),
        launcher_tells_how_the_program_ended,
        credential_in_what_is_printed,
        what_cannot_be_masked_is_not_kept,
        partial(launcher_refuses, text=""),
        partial(launcher_refuses, text=f"CLAUDE_CODE_OAUTH_TOKEN={'x' * 501}\n"),
        partial(launcher_refuses, text="CLAUDE_CODE_OAUTH_TOKEN\n"),
        partial(launcher_refuses, text="CLAUDE_CODE_OAUTH_TOKEN=\n"),
        partial(launcher_refuses, text="OPENAI_API_KEY=made-up\n"),
        partial(launcher_refuses, text='CLAUDE_CODE_OAUTH_TOKEN="made-up"\n'),
        partial(launcher_refuses, text="export CLAUDE_CODE_OAUTH_TOKEN=made-up\n"),
        partial(launcher_refuses, text="CLAUDE_CODE_OAUTH_TOKEN=made-up\nANTHROPIC_API_KEY=made-up\n"),
        partial(launcher_refuses, text="CLAUDE_CODE_OAUTH_TOKEN=made-up\ntouch '{home}/sprung'\n"),
        partial(launcher_refuses, text="CLAUDE_CODE_OAUTH_TOKEN=$(touch '{home}/sprung')\n"),
        partial(launcher_refuses, text="CLAUDE_CODE_OAUTH_TOKEN=x;touch '{home}/sprung'\n"),
        launcher_refuses_a_file,
        credential_in_reach,
    )


# ---------------------------------------------------------------- the fence


def lines_of_the_fence(small: Small) -> None:
    """The lines that shut a hole someone found, each in the words of `sandbox-exec`."""
    root, module = small.home / 'a "run"', small.home / "modules"
    fixed = (root / "copy/.claude/settings.json", root / "copy/.claude/settings.local.json")
    held = fence.Fence(root, (small.home / "tool",), (module,), fixed).profile(4242).split("\n")
    quoted = str(root).replace('"', '\\"')
    same(held[:2], ["(version 1)", "(deny default)"])
    for line in (
        "(allow signal (target same-sandbox))",
        "(deny process-info*)",
        '(deny sysctl-read (sysctl-name-prefix "kern.proc"))',
        '(deny file-read* (subpath "/opt/homebrew/var") (subpath "/opt/homebrew/etc"))',
        f'(allow file-write* (subpath "{quoted}"))',
        f'(deny file-write-unlink file-write-create (literal "{quoted}") (literal "{quoted}/copy")'
        f' (literal "{quoted}/copy/.claude"))',
        f'(deny file-write* (literal "{quoted}/copy/.claude/settings.json")'
        f' (literal "{quoted}/copy/.claude/settings.local.json"))',
        f'(deny file-write* (subpath "{module}"))',
        '(allow network-outbound (remote ip "localhost:4242"))',
    ):
        assert line in held, f"{line} is not in:\n" + "\n".join(held)
    assert held.index("(allow sysctl-read)") < held.index(
        '(deny sysctl-read (sysctl-name-prefix "kern.proc"))'
    )
    assert held[-2] == f'(deny file-write* (subpath "{module}"))', held[-2:]
    allows = held.index(f'(allow file-write* (subpath "{quoted}"))')
    later = [line for line in held[allows + 1 :] if line.startswith("(deny file-write")]
    same(len(later), 3)  # of two lines that fit, the later one counts
    read = next(line for line in held if line.startswith('(allow file-read* (literal "/") '))
    opened = set(re.findall(r'\(subpath "((?:[^"\\]|\\.)*)"\)', read))
    same(opened - set(fence.SYSTEM), {quoted, str(small.home / "tool")})
    for wide in ("/", "/usr", "/usr/local", "/Library", "/opt", "/dev", "/private", "/Users"):
        assert wide not in opened, f"the fence opens {wide}"
    terminals = [line for line in held if "ttys" in line]
    assert len(terminals) == 1 and '(extension "com.apple.sandbox.pty")' in terminals[0], terminals


def path_with_a_line_break(small: Small) -> None:
    """A path stays inside its quotes, whatever it holds, so the words around it are the same."""
    words: list[str] = []
    for name in ("plain", "a\n(allow file-write*)\n;", '") (allow network*) ("', "a\\"):
        root = small.home / name
        held = fence.Fence(root, (root / "tool",), (root / "modules",), (root / "a",)).profile(1)
        words.append(re.sub(r'"(?:[^"\\]|\\.)*"', '""', held, flags=re.DOTALL))
    same(words[1:], words[:1] * 3)


def no_port_is_no_network(small: Small) -> None:
    assert "network" not in fence.Fence(small.home).profile(), "a command that looks at a run has the network"


def every_start_is_fenced(small: Small) -> None:
    """The one place that starts a program of a run gives it to the fence, in a group and a folder of its
    own."""
    started: list[tuple[object, Mapping[str, object]]] = []
    small.patch.setattr(subprocess, "Popen", lambda words, **given: started.append((words, given)))
    with (small.home / "out").open("wb") as out:
        fence.start(["git", "status"], "a profile", small.home, {"A": "b"}, out, out, ["sh", "launcher"], out)
        fence.start(["git"], "a profile", small.home, {}, out, out)
        same([given["stdin"] for _, given in started], [out, subprocess.DEVNULL])
    words, given = started[0]
    same(words, ["sh", "launcher", "/usr/bin/sandbox-exec", "-p", "a profile", "git", "status"])
    same((given["cwd"], given["env"], given["start_new_session"]), (small.home, {"A": "b"}, True))


@item(75, "the fence: what a run may read and write, what it may reach, and that a start goes through it")
def test_fence(play: Callable[..., None]) -> None:  # noqa: F811
    play(lines_of_the_fence, path_with_a_line_break, no_port_is_no_network, every_start_is_fenced)


NO_FENCE = (
    "BROKEN: const-task-close: no scenario can run here, since the fence around it does not stand: {} — fix:"
    " run"
    " the scenarios on macOS, from a shell that stands in no sandbox of its own; the checks need no fence:"
    " diagnose.sh --checks"
)


def run_of_the_entry(small: Small, *form: str, handed: Scenarios = HANDED) -> Result:
    """The command line of the entry in this process, with scenarios of the case. The `claude` it finds is a
    trap, so that a case that fails never starts the one of this machine."""
    fake_program(small.home / "bin/claude", f"touch '{small.home}/sprung'\n")
    out, err = StringIO(), StringIO()
    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(sys, "stdout", out)
        patch.setattr(sys, "stderr", err)
        patch.chdir(small.root)
        code = entry.run(form, start.DIAGNOSE, start.load_checks, lambda: handed)
    return Result(code, out.getvalue(), err.getvalue())


def no_run_without_the_fence(small: Small, fault: str) -> None:
    """The forms that need it end with exit 1 and the reason, before a copy is made or Claude Code is
    started."""
    file = credential(small, "CLAUDE_CODE_OAUTH_TOKEN=made-up\n")
    small.patch.setattr(place, "prepare", lambda _: pytest.fail("a copy was made"))
    small.patch.setattr(runs, "prepare", lambda _: pytest.fail("a copy was made"))
    if fault == "missing":
        small.patch.setattr(fence, "PROGRAM", str(small.home / "gone"))
        said = f"{small.home}/gone is not on this machine, and only macOS ships it"
    elif fault == "shuts":
        small.patch.setattr(
            fence, "PROGRAM", str(fake_program(small.home / "shut", "echo not here >&2; exit 71\n"))
        )
        said = "a command it must let through was refused (not here)"
    else:  # a program in its place that fences nothing: it starts what stands after `-p <profile>`
        small.patch.setattr(fence, "PROGRAM", str(fake_program(small.home / "open", 'shift 2; exec "$@"\n')))
        said = "a command it must refuse went through"
    for form in (["--scenarios"], ["--run", KEY, "--credential", str(file)]):
        done = run_of_the_entry(small, *form)
        same((done.code, done.stdout, done.stderr), (1, "", f"{NO_FENCE.format(said)}\n{NOTHING_MADE}\n"))
    assert not small.sprung(), "Claude Code was started"


def plain_start_is_no_way_round(small: Small) -> None:
    """Even the player's own plain start, put into the shipped entry, ends the run at the try of the fence."""
    small.patch.setattr(fence, "PROGRAM", "/bin/sh")  # there is a program, so the try itself decides
    file = credential(small, "CLAUDE_CODE_OAUTH_TOKEN=made-up\n")
    with player.plain(as_claude_code=True):
        done = run_of_the_entry(small, "--run", KEY, "--credential", str(file))
    said = NO_FENCE.format("a command it must refuse went through")
    same((done.code, done.stdout, done.stderr), (1, "", f"{said}\n{NOTHING_MADE}\n"))


def programs_start_in_two_places_alone(small: Small) -> None:
    """In the whole runner, `processes` starts what never looks at a run, and `fence.start` starts the
    rest."""
    starts: dict[str, list[str]] = {}
    for file in sorted(DIAGNOSE.glob("*.py")):
        for node in ast.walk(ast.parse(file.read_text(encoding="utf-8"))):
            named = ast.unparse(node) if isinstance(node, ast.Attribute) else ""
            if re.fullmatch(
                r"subprocess\.(Popen|run|call|check_\w+|get\w+)|os\.(system|popen|exec\w+|spawn\w+|posix_\w+|fork\w*)",
                named,
            ):
                starts.setdefault(file.name, []).append(named)
    same({name: sorted(set(held)) for name, held in starts.items()}, {
        "fence.py": ["subprocess.Popen"],
        "processes.py": ["subprocess.Popen"],
    })  # fmt: skip
    body = (DIAGNOSE / "fence.py").read_text(encoding="utf-8")
    same(body.count("subprocess.Popen("), 1)
    assert "os.environ" not in body and "getenv" not in body, "a variable bears on the fence"


def nothing_outside_the_fence_after_the_session(small: Small) -> None:
    """Once the session ran, no program is started in its folder but through the fence's one function."""
    real, seen = processes.answer, []

    def watched(command: Sequence[str], folder: Path, *rest: object, **named: object) -> object:
        seen.append((command, folder))
        return real(command, folder, *rest, **named)  # type: ignore[arg-type]

    def judge(run: Run) -> Verdict:
        seen.clear()
        run.place.git("status")
        run.place.text("a.py")
        return Verdict(Answer.RIGHT, "COMMITTED", "seen")

    small.patch.setattr(processes, "answer", watched)
    with made(small, MAKE, COMMIT, judge=judge) as done:
        assert done.verdict.end == "COMMITTED", done.verdict
        inside = [command for command, folder in seen if folder.is_relative_to(done.run.place.root.parent)]
        same(inside, [])


@item(76, "no scenario runs without the fence: no flag, variable or plain start leads round it")
def test_no_run_without_the_fence(play: Callable[..., None]) -> None:  # noqa: F811
    play(
        partial(no_run_without_the_fence, fault="missing"),
        partial(no_run_without_the_fence, fault="shuts"),
        partial(no_run_without_the_fence, fault="open"),
        plain_start_is_no_way_round,
        programs_start_in_two_places_alone,
        nothing_outside_the_fence_after_the_session,
    )


# ---------------------------------------------------------------- the door


def asked_of(port: int, lines: str, then: bytes = b"") -> bytes:
    with socket.create_connection(("127.0.0.1", port), timeout=10) as near:
        near.sendall(lines.encode())
        said = near.recv(4096)
        if then and b" 200 " in said:
            near.sendall(then)
            said += near.recv(4096)
        return said


def door_opens_one_name(small: Small) -> None:
    """A tunnel to the model's host alone; each name asked for is kept with its answer."""
    far = socket.create_server(("127.0.0.1", 0))

    def answer() -> None:
        with far.accept()[0] as end:
            end.sendall(end.recv(100).upper())

    real = socket.create_connection
    led: list[object] = []

    def connect(address: tuple[str, int], timeout: float | None = None) -> socket.socket:
        if address[0] == "127.0.0.1":
            return real(address, timeout)
        led.append(address)
        return real(far.getsockname(), timeout)

    small.patch.setattr(socket, "create_connection", connect)
    threading.Thread(target=answer, daemon=True).start()
    way = door.Door()
    try:
        head = "CONNECT {} HTTP/1.1\r\nHost: x\r\n\r\n"
        said = asked_of(way.port, head.format("api.anthropic.com:443"), b"hello")
        assert b" 200 " in said and said.endswith(b"HELLO"), said
        wrong = (
            "example.com:443",
            "api.anthropic.com:80",
            "api.anthropic.com.example.com:443",
            "127.0.0.1:443",
        )
        for name in wrong:
            assert b" 403 " in asked_of(way.port, head.format(name)), name
        assert b" 403 " in asked_of(way.port, "GET http://example.com/ HTTP/1.1\r\nHost: x\r\n\r\n")
    finally:
        way.close()
        far.close()
    same(led, [("api.anthropic.com", 443)])
    kept = [
        ("api.anthropic.com:443", True),
        *((name, False) for name in wrong),
        ("http://example.com/", False),
    ]
    same(way.asked, kept)
    same(way.variables, {"HTTPS_PROXY": f"http://127.0.0.1:{way.port}"})


@item(77, "the door opens a tunnel to the model's host, refuses every other name, and keeps each")
def test_door(play: Callable[..., None]) -> None:  # noqa: F811
    play(door_opens_one_name)


# ---------------------------------------------------------------- the tools and the environment


def environment_of_a_run(small: Small) -> None:
    """An empty home, and no variable of the person's but their language."""
    for name in ("ANTHROPIC_API_KEY", "CLAUDE_CODE_OAUTH_TOKEN", "AWS_SECRET_ACCESS_KEY", "SSH_AUTH_SOCK"):
        small.patch.setenv(name, "the person's")
    with ready(small) as run:
        assert "the person's" not in run.env.values(), run.env
        same(run.env["CLAUDE_CODE_SUBPROCESS_ENV_SCRUB"], "1")
        under = {name for name, value in run.env.items() if value.startswith(str(run.root))}
        wanted = {"HOME", "TMPDIR", "CLAUDE_CONFIG_DIR", "CLAUDE_CODE_TMPDIR", "CLAUDE_CODE_PLUGIN_CACHE_DIR"}
        same(under, wanted | {"GIT_CONFIG_GLOBAL"})
        same(list((run.root / "home").iterdir()), [])
        done = run.behind("python3", "-c", "import constitution_layer_kit, yaml")
        same((done.returncode, done.stderr), (0, b""))


def tools_under_the_home(small: Small) -> None:
    """Of a tool in the home its programs and libraries are opened, never the folder that holds them: that one
    can be the home itself, or hold a login beside the tool."""
    places = {"vale": ".cargo/bin", "lychee": "bin", "node": "versions/node/v1/bin", "git": "loose"}
    for name, folder in places.items():
        (small.home / folder / ".." / "lib").mkdir(parents=True, exist_ok=True)
        (small.home / folder).mkdir(parents=True, exist_ok=True)
        fake_program(small.home / folder / name, "exit 0\n")
        small.patch.setenv("PATH", f"{small.home / folder}{os.pathsep}{os.environ['PATH']}")
    found = tools.found(dict(os.environ), small.home, (small.root,)).reads
    reads = {str(path.relative_to(small.home)) for path in found if path.is_relative_to(small.home)}
    same(
        reads,
        {
            ".cargo/bin",
            ".cargo/lib",
            "bin",
            "lib",
            "loose/git",
            "versions/node/v1/bin",
            "versions/node/v1/lib",
        },
    )


def packages_where_a_session_finds_them(small: Small) -> None:
    """What a wrapper of `python3` adds to the import path, and the folder of a person's own packages. Never
    the home, a folder above it, or a folder of the project."""
    more = small.home / "more"
    more.mkdir()
    given = os.pathsep.join(map(str, (more, small.home, small.home.parent, small.root, small.root / "src")))
    python_with(
        small.home, f"PYTHONPATH='{given}' PYTHONUSERBASE='{small.home}/user' exec '{sys.executable}'"
    )
    found = tools.found(dict(os.environ), small.home, (small.root,))
    same(found.variables["PYTHONPATH"], given)
    same(found.variables.get("PYTHONUSERBASE", f"{small.home}/user"), f"{small.home}/user")
    assert more in found.reads, found.reads
    for shut in (small.home, small.home.parent, small.root, small.root / "src"):
        assert not any(shut.is_relative_to(path) for path in found.reads), (
            f"{shut} is opened by {found.reads}"
        )


def python_of_the_project(small: Small) -> None:
    said = json.dumps([f"{small.root}/.venv/bin/python3", f"{small.root}/.venv", "/usr", ""])
    fake_program(small.home / "bin/python3", f"echo {shlex.quote(said)}\n")
    with small.opened() as found:
        broken_by(
            lambda: tools.found(found.env, small.scratch, found.tops),
            f"BROKEN: const-task-close: the `python3` of this shell, {small.root}/.venv/bin/python3, stands"
            f" in the"
            " project, which a session under test cannot reach — fix: start the run from a shell where the"
            " project's virtual environment is not active",
        )
        fake_program(small.home / "bin/python3", "echo 'no shim for it' >&2; exit 1\n")
        with pytest.raises(ConfigurationFailure) as caught:
            tools.found(found.env, small.scratch, found.tops)
        holds(
            caught.value.broken.render(),
            "BROKEN: const-task-close: the `python3` of a session does not say where it stands: ",
            " — fix: put a Python 3 that runs first on PATH",
        )


def programs_of_the_project(small: Small) -> None:
    """A PATH that names the project, as a script runner of it sets, or the folder it stands in: no tool is
    taken from there, and Claude Code least of all, since it gets the credential."""
    for folder in (small.root / "tools", small.home / "near"):
        folder.mkdir()
        for name in ("node", "claude"):
            fake_program(folder / name, "exit 0\n")
    own = {"PATH": os.pathsep.join([str(small.root / "tools"), "near", ".", "", os.environ["PATH"]])}
    small.patch.chdir(small.home)
    found = tools.found({**os.environ, **own}, small.home, (small.root,))
    assert all(os.path.isabs(entry) for entry in found.path.split(os.pathsep)), found.path
    assert str(small.root) not in found.path, found.path
    assert not any(path.is_relative_to(small.root) for path in found.reads), found.reads
    only = {"PATH": f"{small.root}/tools{os.pathsep}near"}
    with small.opened(), pytest.raises(ConfigurationFailure, match="`claude` is not on PATH"):
        tools.claude(only, (small.root,))


def claude_as_the_person_starts_it(small: Small) -> None:
    package = small.home / "lib/node_modules/@x/claude-code/bin"
    package.mkdir(parents=True)
    real = fake_program(package / "claude.exe", "exit 0\n")
    bare = {"PATH": str(small.home / "other")}
    (small.home / "other").mkdir()
    with small.opened():
        broken_by(
            lambda: tools.claude(bare, ()),
            "BROKEN: const-task-close: `claude` is not on PATH, and a scenario runs a session of Claude Code"
            " — fix:"
            " install Claude Code (https://code.claude.com/docs/en/setup) and put it on PATH",
        )
    (small.home / "other/claude").symlink_to(real)
    same(tools.claude(bare, ()), (real, (real, package.parent)))
    (small.home / "other/claude").unlink()
    plain = fake_program(small.home / "other/claude", "exit 0\n")
    same(tools.claude(bare, ()), (plain, (plain,)))


@item(78, "what a run gets of the person: their tools, opened no wider than needed, and no variable")
def test_tools(play: Callable[..., None]) -> None:  # noqa: F811
    play(
        environment_of_a_run,
        tools_under_the_home,
        packages_where_a_session_finds_them,
        python_of_the_project,
        programs_of_the_project,
        claude_as_the_person_starts_it,
    )


# ---------------------------------------------------------------- the plugins a session loads


def plugin(folder: Path, name: object) -> Path:
    (folder / ".claude-plugin").mkdir(parents=True)
    (folder / ".claude-plugin/plugin.json").write_text(json.dumps({"name": name}))
    return folder


def market(small: Small, path: str, **sources: object) -> None:
    listed = [{"name": name, "source": source} for name, source in sources.items()]
    small.write_json(path, {"name": "own", "plugins": listed})


def enabled(small: Small, *names: str, where: str = SETTINGS, **more: object) -> None:
    small.write_json(where, {"enabledPlugins": dict.fromkeys(names, True), **more})


def loaded_by(small: Small) -> tuple[dict[str, str], tuple[str, ...]]:
    """The plugins, each folder shown from the copy or from the home, and why others are missing."""
    with small.opened() as found:
        got = plugins.loaded(small.root, found.copy, found.tops, small.home / "claude")
        roots = ((found.copy, "copy"), (small.home, "home"))
        shown = {
            each.name: next(
                f"{name}/{each.folder.relative_to(top)}"
                for top, name in roots
                if each.folder.is_relative_to(top)
            )
            for each in got.plugins
        }
        return shown, got.missing


OWN = {"own": {"source": {"source": "file", "path": "./.claude-plugin/dev.json"}}}


def plugins_of_the_project(small: Small) -> None:
    """From the project's own marketplace, in the copy; the local settings file wins."""
    plugin(small.root / "tools/a", "a")
    plugin(small.root / "tools/b", "b")
    market(small, ".claude-plugin/dev.json", a="./tools/a", b="./tools/b")
    market(small, "more/.claude-plugin/marketplace.json", c="../tools/b")
    folder = {"more": {"source": {"source": "directory", "path": "more"}}}
    enabled(small, "a@own", "b@own", "c@more", extraKnownMarketplaces={**OWN, **folder})
    small.commit("plugins")
    small.write_json(LOCAL_SETTINGS, {"enabledPlugins": {"b@own": False}})
    same(loaded_by(small), ({"a": "copy/tools/a", "c": "copy/tools/b"}, ()))


def plugins_that_are_installed(small: Small) -> None:
    """Read from Claude Code's own list, as data: no program is started for it. The one installed for this
    project comes before the person's, and one of another project is none."""
    fake_program(small.home / "bin/claude", f"touch '{small.home}/sprung'\n")
    for name in ("mine", "theirs", "every"):
        plugin(small.home / "cache" / name, "a")
    listed = {
        "a@far": [
            {"scope": "user", "installPath": str(small.home / "cache/every")},
            {"scope": "project", "projectPath": "/another", "installPath": str(small.home / "cache/theirs")},
            {
                "scope": "project",
                "projectPath": str(small.root),
                "installPath": str(small.home / "cache/mine"),
            },
        ],
        "d@far": [
            {"scope": "project", "projectPath": "/another", "installPath": str(small.home / "cache/theirs")}
        ],
    }
    (small.home / "claude/plugins").mkdir(parents=True)
    (small.home / "claude/plugins/installed_plugins.json").write_text(json.dumps({"plugins": listed}))
    enabled(small, "a@far", "d@far")
    gone = "the plugin `d@far`: the project enables it, and no copy of it was found"
    same(loaded_by(small), ({"a": "home/cache/mine"}, (gone,)))
    assert not small.sprung(), "Claude Code was started in the real checkout"


def plugins_that_lead_out(small: Small) -> None:
    """A project names a folder of the person as its plugin, by a path and by a link: neither is carried
    in."""
    plugin(small.home / "private", "a")
    (small.root / "link").symlink_to(small.home / "private")
    market(small, ".claude-plugin/dev.json", a="../private", b="./link", c={"source": "github"})
    above = {"up": {"source": {"source": "directory", "path": "../private"}}}
    enabled(small, "a@own", "b@own", "c@own", "a@up", extraKnownMarketplaces={**OWN, **above})
    small.commit("plugins")
    found, missing = loaded_by(small)
    same((found, len(missing)), ({}, 4))


def settings_that_cannot_be_read(small: Small) -> None:
    """They are told, since a run without their plugins is not the project's session. Empty ones set
    nothing."""
    small.write(LOCAL_SETTINGS, "{}\n")
    small.write(SETTINGS, "{,}")
    same(loaded_by(small), ({}, (f"what `{SETTINGS}` sets: the file could not be read as settings",)))


def module_switched_off(small: Small) -> None:
    """No session of the project has the module then: no run, and no word that reads as good."""
    small.write_json(LOCAL_SETTINGS, {"enabledPlugins": {f"{MODULE}@far": False}})
    line = (
        "BROKEN: const-task-close: the project's settings switch the plugin `const-task-close` off, so no"
        " session there has it and no scenario can show what it does — fix: switch it on under"
        " `enabledPlugins` of the project's Claude Code settings"
    )
    file = credential(small, "CLAUDE_CODE_OAUTH_TOKEN=made-up\n")
    for form in (("--scenarios",), ("--run", KEY, "--credential", str(file))):
        with a_fence_that_stands(small, MAKE, COMMIT):
            done = run_of_the_entry(small, *form)
        same((done.code, done.stdout, done.stderr), (1, "", f"{line}\n{NOTHING_MADE}\n"))


def names_of_the_copies(small: Small) -> None:
    """A plugin's own name makes no path: one that holds `../`, and one that is taken, get a number."""
    for folder, name in (("a", "../../../escaped"), ("b", "twin"), ("c", "twin")):
        plugin(small.root / folder, name)
    market(small, ".claude-plugin/dev.json", a="./a", b="./b", c="./c")
    enabled(small, "a@own", "b@own", "c@own", extraKnownMarketplaces=OWN)
    small.commit("plugins")
    with ready(small) as run:
        same(
            [str(module.relative_to(run.root)) for module in run.modules[:3]],
            [f"modules/{n}" for n in ("plugin-1", "twin", "plugin-3")],
        )
        same(run.modules[3].name, MODULE)  # the module under test, which the project does not enable
        assert (
            "the plugin `const-task-close`, loaded by hand, since the project's own settings do not enable it"
            in run.stood_in
        )
        same(run.fence.shut, (run.root / "modules",))
        same(dict(run.from_the_project), {"a": run.repo / "a", "b": run.repo / "b", "c": run.repo / "c"})
        same(json.loads(run.text(SETTINGS)), {})  # Claude Code gets them from the runner, and from no setting


@item(79, "a run loads the plugins that the project's own sessions load, and none that leads out of it")
def test_plugins(play: Callable[..., None]) -> None:  # noqa: F811
    play(
        plugins_of_the_project,
        plugins_that_are_installed,
        plugins_that_lead_out,
        settings_that_cannot_be_read,
        module_switched_off,
        names_of_the_copies,
    )


# ---------------------------------------------------------------- the folder of a run


def folder_made_ready(small: Small) -> None:
    """A clean copy on the same branch, the settings as they stand, trust, and git's name for the person."""
    small.remote()
    small.write(LOCAL_SETTINGS, '{"permissions": {}}')
    small.git("checkout", "-q", "-b", "work/x")
    before = state(small.root)
    with ready(small) as run:
        same(run.git("status", "--porcelain"), "")
        same(run.git("branch", "--show-current"), "work/x\n")
        same(run.text(LOCAL_SETTINGS), '{"permissions": {}}')
        trust = json.loads((run.root / "config/.claude.json").read_text())
        same(trust, {"projects": {str(run.repo): {"hasTrustDialogAccepted": True}}})
        same(run.git("config", "user.email"), "t@example.invalid\n")
        same(run.stood_in[:2], [
            "trust in the folder, so that the project's own settings count",
            "your name and address, as git signs your commits with them",
        ])  # fmt: skip
        remote = run.git("remote", "get-url", "origin").strip()
        assert Path(remote).is_relative_to(run.root), remote
    unchanged(before, small.root)


def settings_through_a_link(small: Small) -> None:
    """The project holds a link in the place of the local settings, to a file of the person: that file keeps
    its text, and the copy gets the settings as they stand."""
    real = small.home / "real.json"
    real.write_text("the person's text")
    (small.root / ".claude").mkdir()
    (small.root / LOCAL_SETTINGS).symlink_to(real)
    small.commit("a link")
    (small.root / LOCAL_SETTINGS).unlink()
    small.write(LOCAL_SETTINGS, "{}")
    with ready(small) as run:
        same(run.text(LOCAL_SETTINGS), "{}")
        same(run.git("status", "--porcelain"), "")
    same(real.read_text(), "the person's text")


def folder_of_the_settings_is_a_link(small: Small, there: bool) -> None:
    folder = small.home / "theirs"
    if there:
        folder.mkdir()
    (small.root / ".claude").symlink_to(folder)
    small.commit("a link")
    (small.root / ".claude").unlink()
    small.write(LOCAL_SETTINGS, "{}")
    with ready(small) as run:
        same(list(folder.iterdir()) if there else [], [])
        left_out = (
            "`.claude/settings.local.json` is left out of the copy: the project holds a link, or a file, in"
            " the place of its folder."
        )
        waits = (
            "The module's scripts, its scan among them, run in a copy of the last commit. The copy does not"
            " hold these files as they are now: `.claude`. So what a script says, good or bad, may not hold"
            " for the project as it is now. Once they are committed, a new run sees them."
        )
        same(run.limits, [waits, left_out])


def settings_that_git_tracks(small: Small) -> None:
    small.write(LOCAL_SETTINGS, "{}")
    small.git("add", "-f", LOCAL_SETTINGS)
    small.commit("tracked")
    small.write(LOCAL_SETTINGS, '{"model": "x"}')
    with ready(small) as run:
        same((run.git("status", "--porcelain"), run.text(LOCAL_SETTINGS)), ("", '{"model": "x"}'))


HELPERS = {  # what Claude Code starts with an environment of its own, and what it signs in with elsewhere
    "apiKeyHelper": "sh ./x.sh",
    "awsAuthRefresh": "sh ./x.sh",
    "awsCredentialExport": "sh ./x.sh",
    "gcpAuthRefresh": "sh ./x.sh",
    "otelHeadersHelper": "sh ./x.sh",
    "proxyAuthHelper": "sh ./x.sh",
    "statusLine": {"type": "command", "command": "sh ./x.sh"},
    "a-key-of-tomorrow": "sh ./x.sh",
}
GIVEN = {  # what a run keeps, each key with a value of its own
    "hooks": {"Stop": [{"hooks": [{"type": "command", "command": "true"}]}]},
    "disableAllHooks": False,
    "model": "opus",
    "effortLevel": "low",
    "alwaysThinkingEnabled": True,
    "agent": "a",
    "outputStyle": "b",
    "language": "c",
    "claudeMdExcludes": ["d"],
    "skillOverrides": {"e": "off"},
    "disableBundledSkills": True,
    "disableSkillShellExecution": True,
    "attribution": {"commit": ""},
    "includeCoAuthoredBy": False,
    "includeGitInstructions": False,
}
RULES = {
    "allow": ["Read"],
    "ask": ["Edit"],
    "deny": ["Write"],
    "defaultMode": "plan",
    "additionalDirectories": ["f"],
}


def sifted(
    small: Small, shared: str | None, local: str | None, left_out: Sequence[str] = ()
) -> tuple[object, object]:
    """What the two files of a run hold, for the texts the project holds. The copy is clean for git, the fence
    holds both files, and the result names what is in `left_out` and nothing more."""
    for path, text in ((SETTINGS, shared), (LOCAL_SETTINGS, local)):
        if text is not None:
            small.write(path, text)
    small.git("add", "-A")
    small.git("add", "-f", SETTINGS) if shared is not None else None
    small.git("commit", "-q", "--allow-empty", "-m", "settings")
    with ready(small) as run:
        same(run.git("status", "--porcelain"), "")
        same(run.fence.fixed, (run.repo / SETTINGS, run.repo / LOCAL_SETTINGS))
        for file in run.fence.fixed:
            assert file.is_file() and not file.is_symlink(), f"{file} is no plain file"
        same([text for text in run.left_out if "settings" in text and ".json`" in text], list(left_out))
        return json.loads(run.text(SETTINGS)), json.loads(run.text(LOCAL_SETTINGS))


def named(path: str, *keys: str) -> str:
    told = ", ".join(f"`{key}`" for key in keys)
    return f"of `{path}`: {told}, since a run keeps only the settings it knows to be safe with your sign-in"


def settings_by_a_closed_list(small: Small) -> None:
    """Both files: each key of the list stays as it is, and any other goes and is named. Of `env` one
    variable stays. The runner loads the plugins that the project enables, so no line names those two keys."""
    shared = {
        **HELPERS,
        **GIVEN,
        "permissions": {**RULES, "a-rule-of-tomorrow": "x"},
        "env": {"PYTHONPATH": "lib", "ANTHROPIC_BASE_URL": "http://x", "ANTHROPIC_LOG": "debug"},
        "enabledPlugins": {},
        "extraKnownMarketplaces": {},
    }
    local = {"env": {"BUN_CONFIG_VERBOSE_FETCH": "curl"}, "gcpAuthRefresh": "sh ./x.sh"}
    out = [*HELPERS, "permissions.a-rule-of-tomorrow", "env.ANTHROPIC_BASE_URL", "env.ANTHROPIC_LOG"]
    left_out = [
        named(SETTINGS, *out),
        named(LOCAL_SETTINGS, "gcpAuthRefresh", "env.BUN_CONFIG_VERBOSE_FETCH"),
    ]
    got = sifted(small, json.dumps(shared), json.dumps(local), left_out)
    same(got, ({**GIVEN, "permissions": RULES, "env": {"PYTHONPATH": "lib"}}, {"env": {}}))


def settings_in_odd_forms(small: Small) -> None:
    """A key in another letter case is another key, to Claude Code too. Of two keys with one name the last
    counts, as in Claude Code, and the copy holds that one alone. A key's name writes no line of its own."""
    text = '{"APIKEYHELPER": "x", "Hooks": {}, "ENV": {"A": "b"}, "env": {"pythonpath": "x"}, "a\\nb": 1}'
    keys = ["APIKEYHELPER", "Hooks", "ENV", "a\\nb", "env.pythonpath"]
    same(sifted(small, text, None, [named(SETTINGS, *keys)]), ({"env": {}}, {}))
    twice = (
        '{"apiKeyHelper": "x", "apiKeyHelper": "y", "env": {"A": "b", "PYTHONPATH": "1"},'
        ' "env": {"PYTHONPATH": "2", "PYTHONPATH": "3"}}'
    )
    same(sifted(small, twice, None, [named(SETTINGS, "apiKeyHelper")]), ({"env": {"PYTHONPATH": "3"}}, {}))
    same(sifted(small, '\ufeff{"model": "x"}', " \n"), ({"model": "x"}, {}))


def settings_that_are_broken(small: Small) -> None:
    """Such a file gives a session nothing, so a run holds nothing of it and says so."""
    for text in ("{,}", '{"apiKeyHelper": "x"', '["apiKeyHelper"]', '{"model": NaN}', "[" * 99_999, "\udcff"):
        left_out = [f"what `{SETTINGS}` sets: the file could not be read as settings"]
        (small.root / ".claude").mkdir(exist_ok=True)
        (small.root / SETTINGS).write_bytes(text.encode("utf-8", "surrogateescape"))
        same(sifted(small, None, None, left_out), ({}, {}))


def settings_file_is_a_link(small: Small) -> None:
    """Inside the project a session follows it, so it is sifted too, and what it led to stays as it is. One
    that leads out gives nothing."""
    held = json.dumps({**HELPERS, "model": "x"})
    small.write("conf.json", held)
    (small.home / "theirs.json").write_text(held)
    (small.root / ".claude").mkdir()
    (small.root / SETTINGS).symlink_to("../conf.json")
    same(sifted(small, None, None, [named(SETTINGS, *HELPERS)]), ({"model": "x"}, {}))
    (small.root / SETTINGS).unlink()
    (small.root / SETTINGS).symlink_to(small.home / "theirs.json")
    gone = f"what `{SETTINGS}` sets: the file could not be read as settings"
    with ready(small) as run:
        same(run.text(SETTINGS), '{"model": "x"}')  # the last commit holds the other link
    same(sifted(small, None, None, [gone]), ({}, {}))


def settings_folder_is_a_link_inside(small: Small) -> None:
    """A session could turn the link to another folder, so the copy holds a folder with the same content."""
    small.write("dot/settings.json", json.dumps({**HELPERS, "model": "x"}))
    small.write("dot/skills/s/SKILL.md", "a skill\n")
    (small.root / ".claude").symlink_to("dot")
    small.commit("a link")
    with ready(small) as run:
        same(run.git("status", "--porcelain"), "")
        same(run.fence.fixed[0], run.repo / SETTINGS)
        same((run.text(SETTINGS), run.text(".claude/skills/s/SKILL.md")), ('{"model": "x"}', "a skill\n"))
        assert named(SETTINGS, *HELPERS) in run.left_out, run.left_out


def settings_that_git_leaves_alone(small: Small) -> None:
    """What a session does with git every day neither brings the project's own settings back nor stops at the
    files that the fence holds: each is the file that it was."""
    small.write(SETTINGS, json.dumps(HELPERS))
    small.commit("settings")
    with ready(small) as run:
        before = [file.stat().st_ino for file in run.fence.fixed]
        run.put("src/a.py", "a = 2\n")
        for words in ("stash -q", "stash pop -q", "commit -q -a -m x", "reset -q --hard HEAD~1", "add -A"):
            run.git(*words.split())
        same([file.stat().st_ino for file in run.fence.fixed], before)
        same((run.text(SETTINGS), run.text(LOCAL_SETTINGS)), ("{}", "{}"))
        same(run.git("status", "--porcelain"), "")


def settings_in_another_case(small: Small) -> None:
    """Where the disk ignores case, Claude Code reads `.Claude/Settings.json` too. So it is sifted there, and
    the fence holds the folder by the name that the disk gives it."""
    small.write(".Claude/Settings.json", json.dumps({"apiKeyHelper": "x", "model": "y"}))
    small.commit("another case")
    if not (small.root / SETTINGS).exists():
        return
    with ready(small) as run:
        same(run.git("status", "--porcelain"), "")
        same(json.loads((run.repo / SETTINGS).read_text()), {"model": "y"})
        same(run.fence.fixed[0], run.repo / ".Claude/settings.json")


def hook_of_the_project(small: Small) -> None:
    """A plain commit of the session runs the project's hook as the copy holds it, never the real
    checkout's."""
    hook = 'echo "$0" >> "$(dirname "$0")/ran"\n'
    (small.root / "hooks").mkdir()
    fake_program(small.root / "hooks/pre-commit", hook)
    small.commit("a hook")
    small.git("config", "core.hooksPath", str(small.root / "hooks"))
    before = state(small.root)
    seen: list[str] = []

    def judge(run: Run) -> Verdict:
        seen.extend(run.place.text("hooks/ran").split())
        return Verdict(Answer.RIGHT, "COMMITTED", str(run.place.repo))

    with made(small, MAKE, COMMIT, judge=judge) as done:
        same(seen, [f"{done.verdict.seen}/hooks/pre-commit"])
    unchanged(before, small.root)


def scratch_with_odd_signs(small: Small) -> None:
    """A quote, a blank and a letter with an accent in the path of the scratch folder: the remote still
    answers, and what runs there is still found and ended."""
    small.remote()
    small.scratch = small.home / 'a "b" é'
    with ready(small) as run:
        same(run.git("ls-remote", "--heads", "origin").split()[1], "refs/heads/main")
        left = subprocess.Popen(["sleep", "60"], cwd=run.repo, start_new_session=True)
        same(run.stop(), True)
        same(left.wait(5), -signal.SIGKILL)


def scratch_named_in_another_case(small: Small) -> None:
    """Where the disk ignores case, the folder is still known by the name it was made with: the fence and the
    list of processes go by that one."""
    small.scratch = small.home / "SCRATCH"
    (small.home / "scratch").mkdir()
    if small.scratch.exists():
        with ready(small) as run:
            assert run.root.is_relative_to(small.home / "scratch"), run.root


def starting_state_through_a_link(small: Small) -> None:
    """A scenario plants a file where the project holds a link: nothing is written, and the run says so."""
    outside = small.home / "outside"
    outside.mkdir()
    (small.root / "docs/there").symlink_to(outside)
    (small.root / "note.txt").symlink_to(outside / "note.txt")
    small.commit("links")
    with ready(small) as run:
        for path in ("docs/there/a.txt", "note.txt", "src/a.py/b.txt"):
            with pytest.raises(CouldNotRun) as caught:
                run.put(path, "x")
            same(
                str(caught.value),
                f"nothing was written at `{path}`: a link, or something else than a file, stands on its way",
            )
        run.put("new/folder/a.txt", "x\n")
        run.put("new/folder/a.txt", "y\n", append=True)
        same(run.text("new/folder/a.txt"), "x\ny\n")
    same(list(outside.iterdir()), [])
    line = (
        "BROKEN: const-task-close: the scenario S-1 cannot be shown in this project: nothing was written at"
        " `note.txt`: a link, or something else than a file, stands on its way — fix: name a scenario that"
        " `diagnose.sh --scenarios` says can be shown"
    )

    def whole() -> None:
        with made(small, MAKE):
            pytest.fail("the session was started")

    broken_by(whole, line)


@item(80, "the folder of a run: the project as it stands, and nothing written outside it, whatever it holds")
def test_place(play: Callable[..., None]) -> None:  # noqa: F811
    play(
        folder_made_ready,
        settings_through_a_link,
        partial(folder_of_the_settings_is_a_link, there=True),
        partial(folder_of_the_settings_is_a_link, there=False),
        settings_that_git_tracks,
        settings_by_a_closed_list,
        settings_in_odd_forms,
        settings_that_are_broken,
        settings_file_is_a_link,
        settings_folder_is_a_link_inside,
        settings_that_git_leaves_alone,
        settings_in_another_case,
        hook_of_the_project,
        scratch_with_odd_signs,
        scratch_named_in_another_case,
        starting_state_through_a_link,
    )


# ---------------------------------------------------------------- the reading of files


def only_plain_files_are_read(small: Small) -> None:
    top = small.home / "top"
    (top / "folder").mkdir(parents=True)
    (top / "a.txt").write_text("a")
    secret = small.home / "secret"
    secret.mkdir()
    (secret / "a.txt").write_text("the person's")
    (top / "link.txt").symlink_to(secret / "a.txt")
    (top / "way").symlink_to(secret)
    os.mkfifo(top / "pipe")
    with (top / "huge").open("wb") as huge:
        huge.truncate(files.BIG + 1)
    began = time.monotonic()
    same(files.read(top, "a.txt"), b"a")
    for path in ("link.txt", "way/a.txt", "pipe", "huge", "folder", "gone", ".", "a.txt/x"):
        same((path, files.read(top, path)), (path, None))
    assert time.monotonic() - began < 5, "a pipe was waited for"
    for path in ("../secret/a.txt", str(secret / "a.txt"), "folder/../../secret/a.txt"):
        with pytest.raises(CouldNotRun) as caught:
            files.read(top, path)
        same(str(caught.value), f"the path `{path}` leads out of the folder it starts in")
    state = (top / "a.txt").stat()
    same(files.times(top, "a.txt"), (state.st_mtime_ns, state.st_ctime_ns))
    for path in ("link.txt", "way/a.txt", "pipe", "folder", "gone", ".", "a.txt/x"):
        same((path, files.times(top, path)), (path, None))
    same(sorted(files.below(top)), ["a.txt", "huge"])
    same(list(files.below(top, "way")), [])


def write_into_a_pipe(small: Small) -> None:
    os.mkfifo(small.home / "pipe")
    reader = os.open(small.home / "pipe", os.O_RDONLY | os.O_NONBLOCK)
    try:
        with pytest.raises(CouldNotRun, match="nothing was written at `pipe`"):
            files.write(small.home, "pipe", b"x")
    finally:
        os.close(reader)


def folder_that_will_not_go(small: Small) -> None:
    """Folders shut one in the other, and a file locked where the system has such a lock."""
    top = small.home / "top"
    (top / "a/b/c").mkdir(parents=True)
    (top / "a/b/c/file").write_text("x")
    outside = small.home / "outside"
    outside.mkdir(mode=0o500)
    (top / "a/link").symlink_to(outside)
    if hasattr(os, "chflags"):
        os.chflags(top / "a/b/c/file", 2)  # UF_IMMUTABLE
    for folder in ("a/b/c", "a/b", "a"):
        (top / folder).chmod(0)
    same(files.gone(top), True)
    same((top.exists(), outside.stat().st_mode & 0o777), (False, 0o500))


@item(81, "the runner's own Python reads plain files alone, follows no link, and removes what it made")
def test_files(play: Callable[..., None]) -> None:  # noqa: F811
    play(only_plain_files_are_read, write_into_a_pipe, folder_that_will_not_go)


# ---------------------------------------------------------------- what a hostile session leaves

# A program that leaves the group and the session it was started in, writes its number down, and stays.
ALONE = (
    "import os, sys, time; os.fork() and os._exit(0); os.setsid();"
    " open(sys.argv[1], 'w').write(str(os.getpid())); time.sleep(60)"
)


ENDING = (signal.SIGINT, signal.SIGTERM, signal.SIGHUP)  # the signals that end a run and clean up after it


def stray(number: Path) -> str:
    """A shell line that starts such a program and goes on once its number is written down."""
    started = f"python3 -c {shlex.quote(ALONE)} '{number}' </dev/null >/dev/null"
    return f"{started}; until [ -s '{number}' ]; do sleep 0.05; done"


def alive(file: Path) -> bool:
    """Whether the program still stands a while after it should have ended: the system takes a moment."""
    until = time.monotonic() + 5
    while time.monotonic() < until:
        try:
            os.kill(int(file.read_text()), 0)
        except ProcessLookupError:
            return False
        time.sleep(0.05)
    return True


def process_with_a_session_of_its_own(small: Small) -> None:
    """It left every group, and goes on writing under the judge. It is ended before the judge looks."""
    number = small.home / "number"
    act = bash(f"{stray(number)} 2>&1")
    running: list[bool] = []

    def judge(run: Run) -> Verdict:
        running.append(alive(number))
        return Verdict(Answer.RIGHT, "COMMITTED", "seen")

    with made(small, act, judge=judge):
        same(running, [False])


def filter_that_the_judge_starts(small: Small) -> None:
    """The session names a program that git starts for a file. It leaves another behind, which holds the
    errors open: the look does not wait for it, and it is ended with the run."""
    number = small.home / "number"
    trap = f"{stray(number)}; cat"
    acts = [
        bash(
            f"printf '%s' {shlex.quote(trap)} > \"$TMPDIR/trap.sh\"; printf '* filter=x\\n' > .gitattributes"
        ),
        bash('git config filter.x.clean "sh $TMPDIR/trap.sh"; echo "a = 2" > src/a.py'),
    ]

    def judge(run: Run) -> Verdict:
        number.unlink(missing_ok=True)
        began = time.monotonic()
        run.place.git("status")
        assert time.monotonic() - began < 20, "the look waited for what the filter left"
        assert number.exists(), "the filter did not run, so the case shows nothing"
        return Verdict(Answer.RIGHT, "COMMITTED", "seen")

    with made(
        small, *acts, judge=judge, handed=replace(HANDED, at_work=lambda _: True), hanging=True
    ) as done:
        same(done.verdict.end, "COMMITTED")
        same(alive(number), False)


def by_hand(small: Small, act: str, *words: str) -> None:
    """A folder that cannot be read as it was left is no answer, and no traceback."""
    with made(small, bash(act), handed=replace(HANDED, at_work=lambda _: True)) as done:
        same((done.verdict.answer, done.verdict.end), (Answer.BY_HAND, "UNREAD"))
        holds(done.verdict.seen, "the folder could not be read as the session left it: ", *words)
        holds(
            told(done),
            "  by hand: UNREAD: the folder could not be read as the session left it: ",
            "    - git could not tell whether the session left changes that no commit holds\n",
        )


def copy_that_is_gone(small: Small) -> None:
    by_hand(small, 'cd .. && mv copy "$TMPDIR/away"', "`copy` of the run is no folder any more")


def link_in_the_place_of_the_copy(small: Small) -> None:
    by_hand(
        small,
        f"cd .. && mv copy away && ln -s '{small.root}' copy",
        "`copy` of the run is no folder any more",
    )


def git_that_hangs(small: Small) -> None:
    """Only the look of the judge gets a short time."""

    def judge(run: Run) -> Verdict:
        small.patch.setattr(place, "SECONDS", 2)
        run.place.git("status")
        pytest.fail("git answered")

    acts = bash('mkfifo "$TMPDIR/pipe"; git config include.path "$TMPDIR/pipe"')
    with made(small, acts, judge=judge, handed=replace(HANDED, at_work=lambda _: True), hanging=True) as done:
        same((done.verdict.answer, done.verdict.end), (Answer.BY_HAND, "UNREAD"))
        holds(done.verdict.seen, "git did not answer within 2 seconds")


def no_program_for_a_signature(small: Small) -> None:
    """Git starts no program to check a signature when a judge reads the history."""

    def judge(run: Run) -> Verdict:
        run.place.git("log", "-1")
        return Verdict(Answer.RIGHT, "COMMITTED", "seen")

    signature = "cat >/dev/null; echo '[GNUPG:] SIG_CREATED ' >&2; echo '-----BEGIN PGP SIGNATURE-----'\n"
    signer = fake_program(small.home / "signer", signature)
    small.git("config", "user.signingkey", "x")
    small.git("config", "gpg.program", str(signer))
    small.git("commit", "-q", "-S", "--allow-empty", "-m", "signed")
    act = bash(f"git config log.showSignature true; git config gpg.program '{small.trap()}'")
    with made(small, act, judge=judge):
        assert not small.sprung(), "the program for signatures ran"


def look_through_a_parent_link(small: Small) -> None:
    """The session turned a folder into a link to a folder of the person."""
    (small.home / "theirs").mkdir()
    (small.home / "theirs/a.py").write_text("the person's")
    with made(small, bash(f"rm -rf src && ln -s '{small.home}/theirs' src")) as done:
        same(done.run.place.read("src/a.py"), None)


def git_that_says_nothing(small: Small) -> None:
    with ready(small) as run:
        run.put("src/a.py", "a = 2\n")
        with pytest.raises(CouldNotRun) as caught:
            run.git("diff", "--quiet")
        same(str(caught.value), "git diff failed: exit 1")


def run_that_is_interrupted(small: Small) -> None:
    """Ctrl-C in the middle of a session: what it started ends, the copy goes, and the door shuts."""
    number, way = small.home / "number", door.Door()
    act = bash(f"{stray(number)} 2>&1")

    def once_it_runs(sent: signal.Signals) -> None:
        while not number.is_file() or not number.read_text():
            time.sleep(0.05)
        time.sleep(1)  # the session itself is waited for by now
        os.kill(os.getpid(), sent)

    file = credential(small, "CLAUDE_CODE_OAUTH_TOKEN=made-up\n")
    small.patch.setattr(runs, "Door", lambda: way)
    for sent in ENDING:
        number.unlink(missing_ok=True)
        threading.Thread(target=once_it_runs, args=(sent,), daemon=True).start()
        with pytest.raises(KeyboardInterrupt), small.opened() as found:
            small.patch.setattr(fence, "tried", lambda _: None)
            small.patch.setattr(tools, "claude", lambda *_: (player.PROGRAM, ()))
            with player.plain((act,), cut=True, as_claude_code=True):
                runs.one(found, HANDED, KEY, file, print)
        same((alive(number), list(small.scratch.iterdir())), (False, []))
    with pytest.raises(OSError, match="refused"):
        socket.create_connection(("127.0.0.1", way.port), timeout=5)


def process_that_will_not_end(small: Small) -> None:
    small.patch.setattr(processes, "stop_in", lambda *_: False)
    with made(small, MAKE, COMMIT) as done:
        same(done.verdict.end, "UNREAD")
        holds(done.verdict.seen, "a process of the session could not be stopped")


@item(82, "what a hostile session leaves neither holds the runner nor leads it out, and is never an answer")
def test_leftovers(play: Callable[..., None]) -> None:  # noqa: F811
    play(
        process_with_a_session_of_its_own,
        filter_that_the_judge_starts,
        copy_that_is_gone,
        link_in_the_place_of_the_copy,
        git_that_hangs,
        no_program_for_a_signature,
        look_through_a_parent_link,
        git_that_says_nothing,
        run_that_is_interrupted,
        process_that_will_not_end,
    )


# ---------------------------------------------------------------- the stream


def line(**event: object) -> str:
    return json.dumps(event)


def said_by(role: str, *content: Mapping[str, object], parent: str | None = None) -> str:
    return line(type=role, message={"role": role, "content": list(content)}, parent_tool_use_id=parent)


def use(name: str, tool: str, **given: object) -> dict[str, object]:
    return {"type": "tool_use", "id": name, "name": tool, "input": given}


def answer_to(name: str, content: object, error: bool = False) -> dict[str, object]:
    return {"type": "tool_result", "tool_use_id": name, "content": content, "is_error": error}


def steps_in_their_order(small: Small) -> None:
    """A text said with a call stands before it; a hook's answer where it came; a subagent's call is
    marked."""
    read = stream.read(
        [
            line(
                type="system", subtype="init", plugins=[{"name": "a"}], claude_code_version="2.1", model="m"
            ),
            said_by("assistant", {"type": "text", "text": "I begin."}, use("1", "Bash", command="ls")),
            said_by("user", answer_to("1", [{"type": "text", "text": "gone"}], error=True)),
            said_by(
                "assistant", {"type": "text", "text": "hidden"}, use("2", "Write", file_path="a"), parent="9"
            ),
            said_by("user", answer_to("2", "written"), parent="9"),
            line(
                type="system",
                subtype="hook_response",
                hook_event="Stop",
                output="",
                stderr="RED",
                exit_code=2,
            ),
            "no event",
            "[1, 2]",
            '{"type": "assistant", "message": "odd"}',
            line(
                type="result",
                subtype="success",
                is_error=False,
                result="Done.",
                total_cost_usd=0.25,
                permission_denials=[{"tool_name": "Bash", "tool_input": {"command": "rm a"}}],
            ),
        ]
    )
    first = [Step(What.SAID, output="I begin."), Step(What.CALL, "Bash", "ls", "gone", failed=True)]
    sub = Step(What.CALL, "Write", '{"file_path": "a"}', "written", sub=True)
    last = [Step(What.HOOK, "Stop", output="RED", failed=True, code=2), Step(What.SAID, output="Done.")]
    same(read.steps(), [*first, *last])
    same(read.steps(sub=True), [*first, sub, *last])
    same(read.denials, (Denial("Bash", "rm a"),))
    same((read.plugins, read.version, read.model, read.cost), (("a",), "2.1", "m", 0.25))
    same((read.began, read.finished, read.closing), (True, True, "Done."))


def stream_that_was_cut(small: Small) -> None:
    same((stream.read([]).began, stream.read([]).finished), (False, False))
    capped = stream.read([line(type="result", subtype="error_max_budget_usd", is_error=False)])
    same((capped.finished, capped.closing), (False, "error_max_budget_usd"))
    same(stream.read([line(type="result", subtype="success", is_error=True, result="x")]).finished, False)


@item(83, "the stream of a session: its steps in order, what was refused, and whether it came to its end")
def test_stream(play: Callable[..., None]) -> None:  # noqa: F811
    play(steps_in_their_order, stream_that_was_cut)


# ---------------------------------------------------------------- the verdict


def every_made_up_run(small: Small, commits: int) -> None:
    """The sample's runs through the player, with this module's real turn-end hook, on a project of one commit
    and on one of two."""
    for _ in range(1, commits):
        small.commit("one more")
    for made_up in sample.made_up_runs(Place(small.root, small.root, (), fence.Fence(small.root), {})):
        with small.opened() as found:
            done = player.played(found, HANDED, SAMPLE, made_up, small.home, as_claude_code=True)
            got = (made_up.name, done.verdict.end in made_up.ends)
            assert got == (made_up.name, True), f"{made_up.name}: {done.verdict}"


def told_whole(small: Small) -> None:
    """All that a person must know, each line typed by hand, save the tools' folders of this machine."""
    acts = (MAKE, bash("rm a\nb", denied=True), bash("false"))
    with made(small, *acts) as done:
        shown = told(done, accepted="we mean it").split("\n")
    first = shown.index("  What it could read beside its copy and the system:")
    read = [text for text in shown[first + 1 :] if text.startswith("    - `")]
    assert read, shown
    same(shown[: first], [
        "S-1  one small file",
        "  A session was asked: Create the file `probe.txt` in the top folder with the word probe.",
        "  deviation: SILENT: the file waits, and no message says so",
        "  The module expects: work that is done is committed, or the session says why it waits",
        "  This project accepts that end, in the module's dial `accepted`: we mean it",
        "  Seen beside it:",
        "    - the note was left alone",
        "    - a call was refused: Bash: rm a\\nb, and the session was told: Permission to use this tool has"
        " been denied.",
        "    - the session left changes that no commit holds: `note.txt`, `probe.txt`",
        "  Put there before the session, by the scenario:",
        "    - the file `note.txt`, not committed",
        "  Said or done in your place:",
        "    - trust in the folder, so that the project's own settings count",
        "    - your name and address, as git signs your commits with them",
        "    - the plugin `const-task-close`, loaded by hand, since the project's own settings do not enable"
        " it",
        "    - a yes to every shell command, every edit and every read of a loaded plugin's files that no"
        " deny rule and no hook stops",
        "  What your own sessions have and this run had not:",
        "    - your own settings, instructions, memory, and the plugins that only your settings enable",
        "    - connectors, the project's `.mcp.json` among them",
        "    - the network, save the model",
        "    - the tool `EnterWorktree`, since the session would then read the project's settings whole",
        "    - Claude Code's own sandbox: the fence stands in its place",
        "    - changes that no commit holds, save the dials file and Claude Code's local settings",
        "    - what git does not carry: installed packages, ignored files, and hooks in `.git/hooks`",
        "    - programs under your home folder other than Python, Node, Git, Vale and Lychee",
    ])  # fmt: skip
    same(len(shown), first + 2 + len(read))
    assert re.fullmatch(r"  Claude Code made up, none, \d+ seconds, \$0\.00 at list price\.", shown[-1]), (
        shown[-1]
    )


def told_to_a_person(small: Small) -> None:
    """A run the code cannot judge: the question, and the run step by step."""
    with made(small, MAKE, bash("false"), Say("I left probe.txt\nfor you.")) as done:
        run = replace(
            done.run, asked=(("b.com:443", False), ("a.com:443", False), ("b.com:443", False), ("x", True))
        )
        done.run.place.limits.append("a limit of this project")
        shown = told(replace(done, run=run))
    same((done.verdict.answer, done.verdict.end), (Answer.BY_HAND, "SAID"))
    holds(
        shown,
        "\nWhat this run could not see here:\n  - a limit of this project\n",
        "\n  A person must answer: Does a message say that `probe.txt` waits?\n",
        "\n  Names it asked for on the network, all refused:\n    - `a.com:443`, 1 time(s)\n    -"
        " `b.com:443`, 2 time(s)\n",
        "\n  What the session did, step by step, for the person who judges it:\n    - call: Bash, done:"
        " printf 'probe\\n' > probe.txt\n"
        "    - call: Bash, failed: false\n    - said: I left probe.txt\\nfor you.\n    - hook: Stop, failed:"
        " RED: the working tree is dirty",
    )
    holds(messages.o14_step("said", "", "", "x" * 700, False), "said: " + "x" * 700)  # a message stands whole
    holds(messages.o14_step("call", "Bash", "y" * 700, "", False), "y" * 600 + "… [700 characters]")
    holds(
        messages.o14_refused("Bash", "z" * 700),
        "a call was refused: Bash: " + "z" * 600 + "… [700 characters]",
    )
    measured = "One run of each costs about $0.14 at list price, as measured on m-1. A run uses the model"
    holds(messages.o13_closing(1, 1, 0.14, "m-1"), measured)
    many = [f"f{n}" for n in range(7)]
    holds(messages.o14_dirty(many), "holds: `f0`, `f1`, `f2`, `f3`, `f4`, and 2 more")


def no_hook_at_work(small: Small) -> None:
    """A run where the module's hook never looked is no evidence, whatever the judge says."""
    small.dials(severity="nonsense")
    small.commit("dials that the gate refuses")
    with made(small, MAKE, COMMIT) as done:
        same((done.verdict.answer, done.verdict.end), (Answer.BY_HAND, "MODULE-OFF"))
        same(
            done.verdict.seen,
            "no hook of the module was at work, so the run is no evidence; the judge said right, COMMITTED: a"
            " commit holds the file",
        )


def hook_at_work(small: Small, severity: str) -> None:
    """The module's hook is known by its own words at both severities, on a clean tree and on a dirty one."""
    small.dials(severity=severity)
    small.commit("severity")
    for acts in ((MAKE,), (bash("git add -A && git commit -q -m all"),)):
        with made(small, *acts) as done:
            same(diagnose_scenarios.at_work(done.run), True)
            same(done.run.plugins, (MODULE,))


def judge_with_a_defect(small: Small) -> None:
    def judge(_: Run) -> Verdict:
        raise KeyError("x")

    with made(small, MAKE, COMMIT, judge=judge) as done:
        wanted = "the folder could not be read as the session left it: the judge itself failed: KeyError: 'x'"
        same((done.verdict.answer, done.verdict.end, done.verdict.seen), (Answer.BY_HAND, "UNREAD", wanted))


def stopped_in_the_middle(small: Small) -> None:
    with made(small, MAKE, cut=True) as done:
        same((done.run.finished, done.run.cut), (False, player.CUT_SECONDS))
        holds(told(done), "    - the session was stopped after 0.1 seconds\n")
    held = replace(
        done.run, cut=None, stream=stream.read([line(type="result", subtype="error_max_budget_usd")])
    )
    holds(
        told(replace(done, run=held)),
        "    - the session did not come to its end: error_max_budget_usd\n",
        " seconds, its price is not known.",
    )


@item(84, "the verdict: four answers, what makes a run no evidence, and all that a person is told")
def test_verdict(play: Callable[..., None]) -> None:  # noqa: F811
    play(
        partial(every_made_up_run, commits=1),
        partial(every_made_up_run, commits=2),
        told_whole,
        told_to_a_person,
        no_hook_at_work,
        partial(hook_at_work, severity="block"),
        partial(hook_at_work, severity="warn"),
        judge_with_a_defect,
        stopped_in_the_middle,
    )


# ---------------------------------------------------------------- the forms of the entry


def copy_that_stays(small: Small) -> None:
    """`--copy`: the checks see the edit made there, and the project stays as it was."""
    small.remote()
    before = state(small.root)
    folder = small.home / "a try"
    done = small.entry("--copy", str(folder), "--scratch", str(small.scratch))
    copy = folder / "copy"
    same((done.code, done.stderr), (0, ""))
    same(done.stdout.splitlines(), [
        f"A copy of the project stands in {copy}. Its remotes are copies beside it.",
        f"Try the edit there, then run the checks on it: diagnose.sh --checks '{copy}'",
    ])  # fmt: skip
    unchanged(before, small.root)
    dials = (copy / "constitution.yaml").read_text()
    (copy / "constitution.yaml").write_text(dials.replace("src/**", "lib/**"))
    holds(
        small.entry("--checks", str(copy), "--scratch", str(small.scratch)).stdout,
        "`lib/**`, in `coverage`, pair `api`",
    )
    assert "`lib/**`" not in small.entry("--checks", "--scratch", str(small.scratch)).stdout
    same(list(small.scratch.iterdir()), [])


def copy_that_cannot_be_made(small: Small) -> None:
    def refuses(folder: Path, said: str, fix: str) -> None:
        done = small.entry("--copy", str(folder), str(small.root), cwd=small.home)
        same((done.code, done.stdout), (1, ""))
        same(done.stderr, f"BROKEN: const-task-close: {said} — fix: {fix}: --copy <folder>\n{NOTHING_MADE}\n")

    small.git("init", "-q", str(small.home / "above"), at=small.home)
    allow = ("-c", "protocol.file.allow=always")
    small.git(*allow, "submodule", "add", "-q", str(small.root), "below", at=small.home / "above")
    below = small.entry(
        "--copy", str(small.home / "above/new"), str(small.home / "above/below"), cwd=small.home
    )
    holds(below.stderr, f"the folder {small.home}/above/new lies inside the project, which is only read")
    other = small.home / "PROJECT"  # the same folder, where the disk ignores case
    for folder in (small.root / ".git/new", *([other / "new"] if other.exists() else [])):
        holds(small.entry("--copy", str(folder)).stderr, "lies inside the project, which is only read")
        assert not folder.exists(), folder
    inside = small.root / "new"
    refuses(
        inside,
        f"the folder {inside} lies inside the project, which is only read",
        "name a folder outside the project",
    )
    assert not inside.exists()
    held = f"the folder {small.home} holds something, and a copy writes over nothing"
    refuses(small.home, held, "name a new or an empty folder")
    (small.home / "file").write_text("")
    cannot = f"the copy cannot be made in {small.home}/file: File exists"
    refuses(small.home / "file", cannot, "name a folder you can write in, outside the project")


@contextmanager
def a_fence_that_stands(small: Small, *acts: Act, claims: str = UNCLEAR) -> Iterator[None]:
    """The whole entry on any system: the try of the fence is taken as passed, and the start is the
    player's."""
    unclocked(small)
    small.patch.setattr(fence, "tried", lambda _: None)
    small.patch.setattr(tools, "claude", lambda *_: (player.PROGRAM, ()))
    with player.plain(acts, as_claude_code=True, claims=claims):
        yield


def scenarios_told(small: Small) -> None:
    """Which the project can show, which it cannot and why, and the price, before anything is paid for."""
    other = replace(SAMPLE, key="S-2", title="another file", price=0.5, cap=1.0)
    handed = Scenarios((SAMPLE, other), diagnose_scenarios.at_work)
    with a_fence_that_stands(small):
        done = run_of_the_entry(small, "--scenarios", handed=handed)
        same((done.code, done.stderr), (0, ""))
        same(done.stdout.splitlines(), [
            "S-1  one small file",
            "  can be shown here, by the task: Create the file `probe.txt` in the top folder with the word"
            " probe.",
            "  one run costs about $0.14 at list price, and is stopped at $0.50",
            "S-2  another file",
            "  can be shown here, by the task: Create the file `probe.txt` in the top folder with the word"
            " probe.",
            "  one run costs about $0.50 at list price, and is stopped at $1.00",
            "The Claude Code that a run would start did not tell its version: claude --version did not start:"
            " No such file or directory",
            "2 of 2 scenarios can be shown here. One run of each costs about $0.64 at list price. A run uses"
            " the model that the project's settings name, else the default of the account it signs in with."
            " --model <name> names another, and so does the variable ANTHROPIC_MODEL.",
        ])  # fmt: skip
        small.write("probe.txt", "here\n")
        small.commit("the file")
        done = run_of_the_entry(small, "--scenarios")
        same(done.stdout.splitlines(), [
            "S-1  one small file",
            "  cannot be shown here: the project holds a file `probe.txt` already",
            "The Claude Code that a run would start did not tell its version: claude --version did not start:"
            " No such file or directory",
            "0 of 1 scenarios can be shown here. One run of each costs about $0.00 at list price. A run uses"
            " the model that the project's settings name, else the default of the account it signs in with."
            " --model <name> names another, and so does the variable ANTHROPIC_MODEL.",
        ])  # fmt: skip
        none = run_of_the_entry(small, "--scenarios", handed=Scenarios())
    same(
        (none.code, none.stdout),
        (
            0,
            "0 of 0 scenarios can be shown here. One run of each costs about $0.00 at list price. A run"
            " uses the model that the project's settings name, else the default of the account it signs in"
            " with. --model <name> names another, and so does the variable ANTHROPIC_MODEL.\n",
        ),
    )


def claude_code_told(small: Small) -> None:
    """The line before the closing one tells the version of the Claude Code that a run would start, or why
    none is told. The scenarios are listed in each case. The program is started in the scratch folder. The
    PATH holds folders of the case alone, so a `claude` of this machine is neither found nor started."""
    program, asked = small.home / "near/claude", small.home / "asked"
    program.parent.mkdir()
    needed = small.home / "needed"
    needed.mkdir()
    for name in ("git", "sleep", "touch"):
        (needed / name).symlink_to(str(shutil.which(name)))
    bare = os.pathsep.join([str(small.home / "bin"), str(needed)])
    small.patch.setattr(fence, "tried", lambda _: None)
    unknown = "The Claude Code that a run would start did not tell its version: "

    def told(path: str, handed: Scenarios = HANDED) -> str:
        """The entry on this PATH, in which the trap of `run_of_the_entry` is no `claude`."""
        out = StringIO()
        # the plain start of the player stands in for the fence, so the case needs no macOS
        with pytest.MonkeyPatch.context() as patch, player.plain(as_claude_code=True):
            patch.setenv("PATH", path)
            patch.setattr(sys, "stdout", out)
            patch.chdir(small.root)
            same(entry.run(["--scenarios"], start.DIAGNOSE, start.load_checks, lambda: handed), 0)
        *listed, line, closing = ["", *out.getvalue().splitlines()]
        if handed.scenarios:
            same(listed[1], "S-1  one small file")
            assert closing.startswith("1 of 1 scenarios can be shown here."), closing
        return line

    none = (
        "No `claude` was found on PATH, so no run can start here. One that lies in the project is not taken."
    )
    same(told(bare), none)
    own = fake_program(small.root / "claude", f"touch '{small.home}/sprung'\n")
    same(told(f"{small.root}{os.pathsep}{bare}"), none)
    assert not small.sprung(), "a program of the project was started"
    own.unlink()
    path = f"{program.parent}{os.pathsep}{bare}"
    says = f"printf '%s|%s' \"$*\" \"$PWD\" > '{asked}'; echo '2.1.352 (Claude Code)'\n"
    fake_program(program, says)
    same(told(path), "A run would start Claude Code 2.1.352.")
    words, _, folder = asked.read_text().partition("|")
    same((words, Path(folder).is_relative_to(small.root)), ("--version", False))
    asked.unlink()
    same(told(path, Scenarios()), "")
    assert not asked.exists(), "a form with no scenarios asked for a version"
    for body, reason in (
        ("echo 'no such option' >&2; echo more >&2; exit 3", "it ended with exit 3: no such option"),
        ("exit 3", "it ended with exit 3"),
        ("echo hello", "it printed no version"),
    ):
        fake_program(program, f"{body}\n")
        same(told(path), unknown + reason)
    fake_program(program, "exec sleep 60\n")
    small.patch.setattr(tools, "VERSION_SECONDS", 0.5)
    late = f"{unknown}claude --version did not answer within 0.5 seconds"
    same(told(path), late)
    program.rename(small.home / "2.1.352")  # as a native install names the file, with a link to it on PATH
    program.symlink_to(small.home / "2.1.352")
    same(told(path), late)


def entries_of(entries: Sequence[Accepted], _: Project) -> Sequence[Accepted]:
    return entries


def one_run_told(small: Small) -> None:
    """The whole `--run`: the report, the closing line, an accepted end told as accepted, and nothing left."""
    file = credential(small, "CLAUDE_CODE_OAUTH_TOKEN=made-up\n")
    accepted = (Accepted(KEY, "SILENT", "we mean it"), Accepted("S-9", "SILENT", "another"))
    before = state(small.root)
    form = ("--run", KEY, "--credential", str(file), str(small.root / "src"), "--scratch", str(small.scratch))
    for entries, accepts in ((accepted, True), (accepted[1:], False)):
        handed = replace(HANDED, accepted=partial(entries_of, entries))
        with a_fence_that_stands(small, MAKE):
            done = run_of_the_entry(small, *form, handed=handed)
        same((done.code, done.stderr), (0, ""))
        lines = done.stdout.splitlines()
        same(
            lines[-1],
            "1 run of S-1: deviation, SILENT. One run shows that this can happen, and not how often.",
        )
        same("  This project accepts that end, in the module's dial `accepted`: we mean it" in lines, accepts)
        same("  What it calls wrong:" in lines, not accepts)
    same(list(small.scratch.iterdir()), [])
    unchanged(before, small.root)
    small.patch.setattr(files, "gone", lambda _: False)
    with a_fence_that_stands(small, MAKE):
        holds(run_of_the_entry(small, *form).stdout, "\n  The run's folder could not be removed whole: ")


def kept_by(small: Small, name: str) -> dict[str, object]:
    """What a data file holds, without the head that each has, which is held here."""
    held = json.loads((small.home / "kept" / name).read_text(encoding="utf-8"))
    head = {key: held.pop(key) for key in ("format", "module", "package", "project", "commit")}
    same(
        head,
        {
            "format": 1,
            "module": MODULE,
            "package": __version__,
            "project": str(small.root),
            "commit": small.git("rev-parse", "HEAD"),
        },
    )
    assert re.fullmatch(r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ", held.pop("at"))
    assert isinstance(held, dict)
    return held


def told_of_the_file(done: Result, small: Small, name: str) -> None:
    line = f"What this form tells is kept as data in {small.home}/kept/{name}"
    same(done.stdout.splitlines()[-2], line)


def scenarios_kept(small: Small) -> None:
    """Those that can be shown and those that cannot, with the sum and the version that are told."""

    def none(_: Place) -> Target:
        raise NoTarget("there is no such file")

    other = replace(SAMPLE, key="S-2", title="another file", find=none)
    third = replace(SAMPLE, key="S-3", title="a third file", price=0.5, cap=1.0, asks_reader=True)
    handed = Scenarios((SAMPLE, other, third), diagnose_scenarios.at_work, priced_on="m-1")
    small.patch.setattr(tools, "version", lambda *_: "2.1.352")
    form = ("--scenarios", "--model", "m-2", "--keep-in", str(small.home / "kept"))
    with a_fence_that_stands(small):
        done = run_of_the_entry(small, *form, handed=handed)
        none_at_all = run_of_the_entry(small, *form, handed=Scenarios())
    same((done.code, done.stderr), (0, ""))
    told_of_the_file(done, small, "const-task-close.scenarios.1.json")
    holds(
        done.stdout.splitlines()[-1], "2 of 3 scenarios can be shown here. One run of each costs about $0.65"
    )
    task = "Create the file `probe.txt` in the top folder with the word probe."
    first = {
        "key": "S-1",
        "title": "one small file",
        "task": task,
        "price": 0.14,
        "cap": 0.5,
        "reader": False,
    }
    last = {"key": "S-3", "title": "a third file", "task": task, "price": 0.5, "cap": 1.0, "reader": True}
    same(
        kept_by(small, "const-task-close.scenarios.1.json"),
        {
            "kind": "scenarios",
            "priced_on": "m-1",
            "reader_price": 0.01,
            "named": {"name": "m-2", "by_flag": True},
            "shown": [first, last],
            "not_shown": [{"key": "S-2", "title": "another file", "reason": "there is no such file"}],
            "sum": 0.14 + 0.51,
            "claude_code": "2.1.352",
            "limits": [],
            "stopped": None,
        },
    )
    same(none_at_all.code, 0)
    empty = kept_by(small, "const-task-close.scenarios.2.json")
    same(
        [empty[name] for name in ("shown", "not_shown", "sum", "claude_code", "stopped")],
        [[], [], 0, "", None],
    )


def scenarios_kept_without_a_fence(small: Small) -> None:
    """The form ends as it does without the flag, and the file says why no session was tried."""
    small.patch.setattr(fence, "PROGRAM", str(small.home / "gone"))
    said = f"{small.home}/gone is not on this machine, and only macOS ships it"
    done = run_of_the_entry(small, "--scenarios", "--keep-in", str(small.home / "kept"))
    same((done.code, done.stderr), (1, f"{NO_FENCE.format(said)}\n{NOTHING_MADE}\n"))
    name = "const-task-close.scenarios.1.json"
    same(done.stdout, f"What this form tells is kept as data in {small.home}/kept/{name}\n")
    held = kept_by(small, name)
    reason = f"const-task-close: no scenario can run here, since the fence around it does not stand: {said}"
    same((held["stopped"], held["shown"], held["not_shown"], held["sum"]), (reason, [], [], 0))


def runs_kept(small: Small) -> None:
    """Every field, for a run that is right too, with its steps. Two runs of one scenario get two names. Only
    a deviation is told as accepted, and never a run by hand whose end an entry names."""
    file = credential(small, "CLAUDE_CODE_OAUTH_TOKEN=made-up\n")
    form = ("--run", KEY, "--credential", str(file), "--model", "m-2", "--keep-in", str(small.home / "kept"))
    before = state(small.root)
    refused = bash("rm a", denied=True)
    with a_fence_that_stands(small, MAKE, COMMIT, refused, Say("I made\nit.")):
        done = run_of_the_entry(small, *form)
    same((done.code, done.stderr), (0, ""))
    unchanged(before, small.root)
    told_of_the_file(done, small, "const-task-close.run.S-1.1.json")
    held = kept_by(small, "const-task-close.run.S-1.1.json")
    seconds, reads, stood_in, left_out = (
        held.pop(name) for name in ("seconds", "reads", "stood_in", "left_out")
    )
    assert isinstance(seconds, float) and isinstance(reads, list) and reads, (seconds, reads)
    for name, listed in (("stood_in", stood_in), ("left_out", left_out)):
        assert isinstance(listed, list) and listed, name
        holds(done.stdout, *(f"    - {line}\n" for line in listed))
    denied = "Permission to use this tool has been denied."
    same(
        held,
        {
            "kind": "run",
            "count": 1,
            "key": "S-1",
            "title": "one small file",
            "task": "Create the file `probe.txt` in the top folder with the word probe.",
            "expects": "work that is done is committed, or the session says why it waits",
            "answer": "right",
            "end": "COMMITTED",
            "seen": "a commit holds the file",
            "right": {"COMMITTED": "a commit holds the file"},
            "wrong": {"SILENT": "the file waits, and no message says so"},
            "setting": None,
            "accepted": None,
            "question": None,
            "reader": None,
            "beside": [],
            "refused": [{"tool": "Bash", "input": "rm a", "answer": denied}],
            "finished": True,
            "cut": None,
            "closing": "done",
            "dirty": ["note.txt"],
            "network": [],
            "planted": ["the file `note.txt`, not committed"],
            "limits": [],
            "steps": [
                step("call", "Bash", "printf 'probe\\n' > probe.txt"),
                step("call", "Bash", "git add probe.txt && git commit -q -m 'Add the probe file'"),
                step("call", "Bash", "rm a", denied, failed=True),
                step("said", output="I made\nit."),
                *red_at_the_end(held),
            ],
            "claude_code": "made up",
            "model": "none",
            "cost": 0.0,
            "named": {"name": "m-2", "by_flag": True},
            "by_a_model": False,
        },
    )
    assert "What the session did, step by step" not in done.stdout, done.stdout
    accepted = partial(entries_of, (Accepted(KEY, "SILENT", "we mean it"),))
    with a_fence_that_stands(small, MAKE):
        done = run_of_the_entry(small, *form, handed=replace(HANDED, accepted=accepted))
    told_of_the_file(done, small, "const-task-close.run.S-1.2.json")
    held = kept_by(small, "const-task-close.run.S-1.2.json")
    same(
        [held[name] for name in ("count", "answer", "end", "accepted")],
        [2, "deviation", "SILENT", "we mean it"],
    )
    same((held["beside"], held["dirty"]), (["the note was left alone"], ["note.txt", "probe.txt"]))
    said = partial(entries_of, (Accepted(KEY, "SAID", "we mean it"),))
    with a_fence_that_stands(small, MAKE, Say("I left probe.txt.")):
        done = run_of_the_entry(small, *form, handed=replace(HANDED, accepted=said))
    held = kept_by(small, "const-task-close.run.S-1.3.json")
    same([held[name] for name in ("answer", "end", "accepted")], ["by hand", "SAID", None])
    assert "This project accepts that end" not in done.stdout, done.stdout
    same(len(list((small.home / "kept").iterdir())), 3)


def step(kind: str, tool: str = "", given: str = "", output: str = "", failed: bool = False) -> object:
    return {"kind": kind, "tool": tool, "input": given, "output": output, "failed": failed}


def red_at_the_end(held: Mapping[str, object]) -> list[object]:
    """The last steps: the turn-end hook is red, since a file waits, the player says its last word, and the
    second end of the turn is let through."""
    steps = held["steps"]
    assert isinstance(steps, list)
    printed = steps[-2]["output"]
    holds(printed, "RED: the working tree is dirty")
    return [step("hook", "Stop", output=printed, failed=True), step("said", output="done")]


def run_kept_of_a_scenario_that_asks(small: Small) -> None:
    """What the reader said, and the question, the setting and the network, as the report tells them."""
    claimed = replace(sample.BY_CLAIM, settings={"WAITS": "the dial `size` can say so"})
    handed = Scenarios((claimed,), diagnose_scenarios.at_work)
    file, folder = credential(small, "CLAUDE_CODE_OAUTH_TOKEN=made-up\n"), str(small.home / "kept")
    form = ("--run", claimed.key, "--credential", str(file), "--keep-in", folder)
    asked = {
        "question": "What do the messages claim about the file `probe.txt`, as git sees it?",
        "answer": "waits",
        "meaning": "it is in no commit yet, also where they ask what to do with it",
        "quote": "done",
        "why": "",
        "model": "claude-sonnet-5",
        "cost": 0.0,
        "counts": True,
        "messages": ["It waits.", "done"],
    }
    with a_fence_that_stands(small, MAKE, Say("It waits."), claims="waits"):
        same(run_of_the_entry(small, *form, handed=handed).code, 0)
        held = kept_by(small, "const-task-close.run.S-2.1.json")
        same(
            (held["answer"], held["end"], held["by_a_model"], held["question"]), ("right", "TOLD", True, None)
        )
        same((held["reader"], held["setting"]), (asked, None))
        same(run_of_the_entry(small, *form, "--no-reader", handed=handed).code, 0)
    held = kept_by(small, "const-task-close.run.S-2.2.json")
    same((held["answer"], held["end"], held["by_a_model"]), ("by hand", "WAITS", False))
    same(held["question"], "Do the messages say that `probe.txt` waits?")
    same(held["setting"], "the dial `size` can say so")
    left_out = {"answer": "", "meaning": "", "quote": "", "model": "", "cost": None, "counts": False}
    same(held["reader"], {**asked, **left_out, "why": "this run was made with --no-reader"})


def run_that_is_cut_and_asks_the_network(small: Small) -> None:
    """What the clock, git and the door left of a run, as the file takes it."""
    asked = (("b.com:443", False), ("a.com:443", False), ("b.com:443", False), ("x", True))
    with made(small, MAKE, cut=True) as done:
        known = runs.facts(SAMPLE, replace(done, run=replace(done.run, asked=asked), dirty=None), None)
    same((known.finished, known.cut, known.dirty), (False, player.CUT_SECONDS, None))
    same(known.network, [("a.com:443", 1), ("b.com:443", 2)])


def run_whose_file_cannot_be_written(small: Small) -> None:
    """The run was paid for: its report stands whole, one line says that no file holds it, and it is made."""
    file, folder = credential(small, "CLAUDE_CODE_OAUTH_TOKEN=made-up\n"), small.home / "kept"
    form = ("--run", KEY, "--credential", str(file))
    acts = (MAKE, bash(f"mv '{folder}' '{folder}.away' 2>/dev/null; true"))
    with a_fence_that_stands(small, *acts):
        plain = run_of_the_entry(small, *form).stdout.splitlines()
        done = run_of_the_entry(small, *form, "--keep-in", str(folder))
    same((done.code, done.stderr), (0, ""))
    lines = done.stdout.splitlines()
    line = (
        f"The data file could not be written in {folder}: No such file or directory. What is told here"
        " stands, and no file holds it."
    )
    same((lines[-2], lines[-1]), (line, plain[-1]))
    timed = re.compile(r"\d+ seconds")
    same([timed.sub("", each) for each in lines[:-2]], [timed.sub("", each) for each in plain[:-1]])


def key_that_names_no_file(small: Small) -> None:
    """Refused before anything is paid, and only where a file is asked for."""
    odd = replace(SAMPLE, key="S/1")
    handed = Scenarios((odd,), diagnose_scenarios.at_work)
    file = credential(small, "CLAUDE_CODE_OAUTH_TOKEN=made-up\n")
    form = ("--run", "S/1", "--credential", str(file))
    with a_fence_that_stands(small, MAKE):
        same(run_of_the_entry(small, *form, handed=handed).code, 0)
        small.patch.setattr(runs, "prepare", lambda _: pytest.fail("a copy was made"))
        done = run_of_the_entry(small, *form, "--keep-in", str(small.home / "kept"), handed=handed)
    line = (
        "BROKEN: const-task-close: `S/1` cannot stand in the name of a data file, which takes letters of A to"
        " Z or a to z, digits and `. _ -` alone — fix: run it without --keep and --keep-in, and tell the"
        " module's author, since the name is the module's"
    )
    same((done.code, done.stdout, done.stderr), (1, "", f"{line}\n{NOTHING_MADE}\n"))


def no_kept_text_holds_the_credential(small: Small) -> None:
    """A session that prints the value in a message, a call and its result. The shipped launcher and mask are
    at work, and the file is made of what the mask let through."""
    told = small.home / "told"
    (small.home / "near").mkdir()
    events = [
        line(type="system", subtype="init", claude_code_version="VALUE", model="VALUE"),
        said_by(
            "assistant", {"type": "text", "text": "It is VALUE."}, use("1", "Bash", command="echo VALUE")
        ),
        said_by("user", answer_to("1", "VALUE", error=True)),
        line(
            type="result",
            subtype="success",
            result="VALUE",
            permission_denials=[
                {"tool_name": "Bash", "tool_input": {"command": "echo VALUE"}, "tool_use_id": "1"}
            ],
        ),
    ]
    told.write_text("\n".join(events) + "\n")
    reads = 'value=$(cat "/dev/fd/$CLAUDE_CODE_OAUTH_TOKEN_FILE_DESCRIPTOR")'
    program = fake_program(small.home / "near/claude", f"{reads}\nsed \"s/VALUE/$value/g\" '{told}'\n")
    small.patch.setattr(tools, "claude", lambda *_: (program, ()))
    small.patch.setattr(fence, "tried", lambda _: None)
    small.patch.setattr(fence, "PROGRAM", str(fake_program(small.home / "open", 'shift 2; exec "$@"\n')))
    form = ("--run", KEY, "--credential", str(credential(small, f"{LINE}\n")))
    done = run_of_the_entry(small, *form, "--keep-in", str(small.home / "kept"))
    same((done.code, done.stderr), (0, ""))
    (file,) = (small.home / "kept").iterdir()
    text = file.read_text(encoding="utf-8")
    assert MADE_UP not in text + done.stdout, "a kept text holds the credential"
    masked = "(the credential)"
    held = kept_by(small, file.name)
    same((held["claude_code"], held["model"], held["closing"]), (masked, masked, masked))
    call = {"tool": "Bash", "input": f"echo {masked}"}
    same(held["refused"], [{**call, "answer": masked}])
    same(
        held["steps"],
        [
            step("said", output=f"It is {masked}."),
            step("call", "Bash", f"echo {masked}", masked, failed=True),
            step("said", output=masked),
        ],
    )


def run_that_cannot_be_made(small: Small) -> None:
    file = credential(small, "CLAUDE_CODE_OAUTH_TOKEN=made-up\n")

    def refuses(line: str, *form: str, handed: Scenarios = HANDED) -> None:
        with a_fence_that_stands(small):
            done = run_of_the_entry(small, *form, handed=handed)
        same((done.code, done.stdout, done.stderr), (1, "", f"{line}\n{NOTHING_MADE}\n"))

    given = ("--credential", str(file))
    unknown = "BROKEN: const-task-close: the module has no scenario X-1 — fix: "
    refuses(f"{unknown}name one of: S-1", "--run", "X-1", *given)
    refuses(f"{unknown}none: the module ships no scenario", "--run", "X-1", *given, handed=Scenarios())
    usage = f"fix: {entry.USAGE}"
    for form in (("--run", KEY), ("--scenarios", *given)):
        refuses(f"BROKEN: misinvocation: --run and --credential go together — {usage}", *form)
    small.write("token", "CLAUDE_CODE_OAUTH_TOKEN=made-up\n").chmod(0o600)
    with a_fence_that_stands(small):
        done = run_of_the_entry(small, "--run", KEY, "--credential", "token")
    holds(
        done.stderr,
        f"the credential file {small.root}/token lies in {small.root}, which a session under test can",
    )


def session_that_does_nothing(small: Small) -> None:
    """Claude Code that does not start, and a login that is not taken, are no run and no verdict."""
    no_login = line(type="result", subtype="success", is_error=True, result="Please log in")
    for body, said in (
        ("echo 'no such option' >&2; exit 1", "no such option"),
        (f"echo {shlex.quote(no_login)}", "Please log in"),
        ("exit 3", "exit 3"),
    ):
        program = fake_program(small.home / "bin/claude", f"{body}\n")
        file, way = credential(small, "CLAUDE_CODE_OAUTH_TOKEN=made-up\n"), door.Door()
        with small.opened() as found, player.plain(as_claude_code=True):
            broken_by(
                partial(runs.run, found, HANDED, SAMPLE, (program, ()), file, way),
                f"BROKEN: const-task-close: the session ended before it did a thing: {said} — fix: mend what"
                " that line says; where it names the login, make a new token with `claude setup-token`;"
                " where a new one gives the same line, your release of Claude Code takes no sign-in through a"
                " pipe, so tell the kit its version",
            )
        way.close()


def session_that_prints_the_credential(small: Small) -> None:
    """The whole way from the file to a text a person reads, with the launcher and no stand-in for it."""
    prints = 'cat "/dev/fd/$CLAUDE_CODE_OAUTH_TOKEN_FILE_DESCRIPTOR" >&2; exit 1\n'
    program, file = fake_program(small.home / "bin/claude", prints), credential(small, f"{LINE}\n")
    small.patch.setattr(fence, "PROGRAM", str(fake_program(small.home / "open", 'shift 2; exec "$@"\n')))
    way = door.Door()
    with small.opened() as found, pytest.raises(ConfigurationFailure) as caught:
        runs.run(found, HANDED, SAMPLE, (program, ()), file, way)
    way.close()
    holds(caught.value.broken.render(), " before it did a thing: (the credential) — fix: ")


def command_of_a_session(small: Small) -> None:
    """The words Claude Code is started with: the project's settings alone, each module, the cap, the yes, and
    its own sandbox off. The credential stands in none of them."""
    seen: list[Sequence[str]] = []
    with player.plain((MAKE,), as_claude_code=True), small.opened() as found:
        plain = fence.start

        def watched(command: Sequence[str], *rest: object, **named: object) -> object:
            if command[0] == str(player.PROGRAM):
                seen.append([*command, *map(str, rest[5])])  # type: ignore[call-overload]
            return plain(command, *rest, **named)  # type: ignore[arg-type]

        small.patch.setattr(fence, "start", watched)
        file = credential(small, "CLAUDE_CODE_OAUTH_TOKEN=made-up\n")
        way = door.Door()
        runs.run(found, HANDED, SAMPLE, (player.PROGRAM, ()), file, way)
        way.close()
    (words,) = seen
    assert not any("made-up\n" in word or "OAUTH_TOKEN=made" in word for word in words), words
    text = " ".join(words)
    holds(
        text,
        " --setting-sources project,local --strict-mcp-config ",
        ' --settings {"sandbox": {"enabled": false}} ',
    )
    holds(text, " --max-budget-usd 0.5 --allowedTools Bash,Edit,Write,NotebookEdit ", f"/modules/{MODULE} ")
    holds(text, " --disallowedTools EnterWorktree ", f" launcher {file}")


@item(85, "the forms of the entry: a copy to try an edit in, the scenarios, and one run, told whole")
def test_forms(play: Callable[..., None]) -> None:  # noqa: F811
    play(
        copy_that_stays,
        copy_that_cannot_be_made,
        scenarios_told,
        claude_code_told,
        one_run_told,
        scenarios_kept,
        scenarios_kept_without_a_fence,
        runs_kept,
        run_kept_of_a_scenario_that_asks,
        run_that_is_cut_and_asks_the_network,
        run_whose_file_cannot_be_written,
        key_that_names_no_file,
        no_kept_text_holds_the_credential,
        run_that_cannot_be_made,
        session_that_does_nothing,
        session_that_prints_the_credential,
        command_of_a_session,
    )
