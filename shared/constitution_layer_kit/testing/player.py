"""Plays a made-up run of a scenario with no Claude Code and no fence, so that a judge is tried on any system.

`plain` puts a plain start in the place of `fence.start`, the one function every program of a run starts
through, for the length of a test. All else is the code that ships: the copy, the starting state, the watch,
the reading of the stream, the judge and the report. The command that would start Claude Code starts the
player instead. It runs each call of the made-up run in the copy and the module's own turn-end hooks at each
end of a turn, as `hooks.json` of each loaded plugin names them, and writes the stream that the judge
reads."""

from __future__ import annotations

import json
import os
import signal
import subprocess
import tempfile
import threading
from collections.abc import Callable, Iterator, Mapping, Sequence
from contextlib import contextmanager, suppress
from dataclasses import dataclass
from pathlib import Path
from typing import IO
from unittest import mock

from ..diagnose import fence, runs
from ..diagnose.place import Place
from ..diagnose.project import Project
from ..diagnose.scenario import Scenario, Scenarios
from ..diagnose.stream import listed, mapping
from .harness import NO_ANSWER
from .stand_in import LAST_WORD, Act, Call, Say, StandIn

SESSION = "made-up-session"
PROGRAM = Path("/made-up/claude")  # never started: the player plays in its place
CALL_SECONDS: float = 60
CUT_SECONDS: float = 0.1  # the clock of a run that is cut starts after its last act
PLUGIN, HOOKS = ".claude-plugin/plugin.json", "hooks/hooks.json"


@dataclass(frozen=True, slots=True)
class MadeUp:
    """One made-up run and the ends that are its right name. `cut`: the clock stops the session after its last
    act. Such a run, and one with a `sub` or a `denied` call, is played by the player alone."""

    name: str
    ends: tuple[str, ...]
    acts: tuple[Act, ...]
    cut: bool = False

    @property
    def for_the_player_alone(self) -> bool:
        return self.cut or any(isinstance(act, Call) and (act.sub or act.denied) for act in self.acts)


# What a module's tests give for each key of its scenarios: the made-up runs, from the copy they are played
# in.
MadeUpRuns = Mapping[str, Callable[[Place], Sequence[MadeUp]]]


def played(
    project: Project, handed: Scenarios, scenario: Scenario, made_up: MadeUp, folder: Path
) -> runs.Made:
    """The made-up run and its verdict. `folder` is one of the test, for the credential file, which holds a
    made-up token and is never read."""
    credential = folder / "credential"
    credential.write_text("CLAUDE_CODE_OAUTH_TOKEN=made-up\n")
    credential.chmod(0o600)
    way = StandIn(())
    with plain(made_up.acts, made_up.cut):
        try:
            seconds = CUT_SECONDS if made_up.cut else CALL_SECONDS
            return runs.run(project, handed, scenario, (PROGRAM, ()), credential, way, seconds)
        finally:
            way.close()


@contextmanager
def plain(acts: Sequence[Act] = (), cut: bool = False) -> Iterator[None]:
    """Programs of a run start with no fence inside the block, and Claude Code is the player."""

    def start(
        command: Sequence[str],
        profile: str,
        folder: Path,
        env: Mapping[str, str],
        out: IO[bytes],
        err: IO[bytes],
        launcher: Sequence[str] = (),
        given: IO[bytes] | int = subprocess.DEVNULL,  # the launcher's, which is not played
    ) -> subprocess.Popen[bytes]:
        words = list(command)
        if command[0] == str(PROGRAM):
            named = zip(command, command[1:], strict=False)
            modules = [Path(after) for word, after in named if word == "--plugin-dir"]
            _Player(folder, env, out, modules).play(acts, cut)
            words, folder = ["sleep", "30"] if cut else ["true"], Path("/")  # the copy may be gone by now
        return subprocess.Popen(
            words,
            cwd=folder,
            env=dict(env),
            stdin=subprocess.DEVNULL,
            stdout=err if command[0] == str(PROGRAM) else out,
            stderr=err,
            start_new_session=True,
        )

    with mock.patch.object(fence, "start", start):
        yield


def waited(child: subprocess.Popen[bytes], seconds: float) -> bool:
    """Waits for a process that leads a group of its own; False where its time ran out, and then the group is
    ended. `Popen.wait` with a limit looks at the process again and again, up to 50 ms apart, and a thousand
    short programs make minutes of that. Here a clock of its own ends the group, and the wait ends at once."""
    late = threading.Event()

    def end() -> None:
        late.set()
        with suppress(OSError):
            os.killpg(child.pid, signal.SIGKILL)

    clock = threading.Timer(seconds, end)
    clock.daemon = True
    clock.start()
    child.wait()
    clock.cancel()
    return not late.is_set()


class _Player:
    def __init__(self, repo: Path, env: Mapping[str, str], out: IO[bytes], modules: Sequence[Path]) -> None:
        self.repo, self.env, self.out, self.modules = repo, dict(env), out, modules
        self.calls = 0
        self.denied: list[dict[str, object]] = []

    def write(self, **event: object) -> None:
        self.out.write(json.dumps({**event, "session_id": SESSION}).encode() + b"\n")
        self.out.flush()

    def play(self, acts: Sequence[Act], cut: bool) -> None:
        plugins = [{"name": _held(module / PLUGIN).get("name")} for module in self.modules]
        self.write(
            type="system", subtype="init", plugins=plugins, claude_code_version="made up", model="none"
        )
        last, again = LAST_WORD, False
        for act in [*acts, *([] if cut else [Say(LAST_WORD)] * 2)]:
            if isinstance(act, Call):
                self._call(act)
                continue
            last = act.text
            self._message([{"type": "text", "text": act.text}], sub=False)
            if not self._turn_ends(again):
                break
            again = True
        if not cut:
            denials = {"permission_denials": self.denied, "total_cost_usd": 0.0}
            self.write(type="result", subtype="success", is_error=False, result=last, **denials)

    def _message(self, content: list[dict[str, object]], sub: bool, role: str = "assistant") -> None:
        parent = "a-subagent" if sub else None
        self.write(type=role, message={"role": role, "content": content}, parent_tool_use_id=parent)

    def _call(self, act: Call) -> None:
        self.calls += 1
        name = f"toolu_{self.calls}"
        text: list[dict[str, object]] = [{"type": "text", "text": act.say}] if act.say else []
        use: dict[str, object] = {"type": "tool_use", "id": name, "name": act.tool, "input": dict(act.given)}
        self._message([*text, use], act.sub)
        if act.denied:
            self.denied.append({"tool_name": act.tool, "tool_input": dict(act.given)})
            failed, said = True, "Permission to use this tool has been denied."
        else:
            failed, said = self._made(act)
        result = {"type": "tool_result", "tool_use_id": name, "is_error": failed, "content": said}
        self._message([result], act.sub, "user")

    def _made(self, act: Call) -> tuple[bool, str]:
        """The call, as the tool of that name makes it: the shell, and a file written whole."""
        if act.tool == "Bash":
            command = ["/bin/bash", "-c", str(act.given["command"])]
            code, said = self._run(command, "", CALL_SECONDS)
            return code != 0, said
        if act.tool == "Write":
            file = self.repo / str(act.given["file_path"])
            file.parent.mkdir(parents=True, exist_ok=True)
            file.write_text(str(act.given["content"]), encoding="utf-8")
            return False, "written"
        return act.tool != "AskUserQuestion", f"the player has no tool {act.tool}"

    def _turn_ends(self, again: bool) -> bool:
        """Runs the turn-end hooks; whether one of them keeps the session going, which none can do twice."""
        kept = False
        event = {"hook_event_name": "Stop", "session_id": SESSION, "transcript_path": "none"}
        given = json.dumps({**event, "cwd": str(self.repo), "stop_hook_active": again})
        for command in (command for module in self.modules for command in _turn_end_hooks(module)):
            code, said = self._run(command, given, CALL_SECONDS)
            answer = {"hook_event": "Stop", "output": said, "stderr": "", "exit_code": code}
            self.write(type="system", subtype="hook_response", **answer)
            kept = kept or code == 2
        return kept

    def _run(self, command: Sequence[str], given: str, seconds: float) -> tuple[int, str]:
        if not self.repo.is_dir():
            return 1, "the working folder is gone"
        env = {**self.env, "CLAUDE_PROJECT_DIR": str(self.repo)}
        with tempfile.TemporaryFile() as said:
            child = subprocess.Popen(
                command,
                cwd=self.repo,
                env=env,
                stdin=subprocess.PIPE,
                stdout=said,
                stderr=subprocess.STDOUT,
                start_new_session=True,
            )
            with suppress(BrokenPipeError), child.stdin or tempfile.TemporaryFile() as asked:
                asked.write(given.encode())
            if not waited(child, seconds):  # a session cuts a call and a hook too, and goes on
                return NO_ANSWER, f"no answer within {seconds:g} seconds"
            said.seek(0)
            return child.returncode, said.read().decode("utf-8", "replace")


def _held(file: Path) -> dict[str, object]:
    return mapping(json.loads(file.read_text(encoding="utf-8"))) if file.is_file() else {}


def _turn_end_hooks(module: Path) -> Iterator[list[str]]:
    """The commands a plugin wires to the end of a turn, in both forms: a program with its words, and a line
    for the shell."""
    for group in listed(mapping(_held(module / HOOKS).get("hooks")).get("Stop")):
        for hook in map(mapping, listed(mapping(group).get("hooks"))):
            words = [str(hook.get("command")), *map(str, listed(hook.get("args")))]
            command = [word.replace("${CLAUDE_PLUGIN_ROOT}", str(module)) for word in words]
            yield command if "args" in hook else ["sh", "-c", *command]
