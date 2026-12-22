"""Plays a made-up run of a scenario with no Claude Code and no fence, so that a judge is tried on any system.

`plain` puts a plain start in the place of `fence.start`, the one function every program of a run starts
through, for the length of a test. All else is the code that ships: the copy, the starting state, the watch,
the reading of the stream, the judge and the report. The command that would start Claude Code starts the
player instead. It runs each call of the made-up run in the copy, and the hooks of each loaded plugin as its
`hooks.json` names them: those at the session's start, those before and after a tool call whose matcher takes
the call's tool, and those at each end of a turn. A hook before a call refuses it as a headless session of
Claude Code takes it: by the decision `ask` or `deny`, or by exit 2. It writes the stream that the judge
reads."""

from __future__ import annotations

import json
import os
import re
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
        self._started()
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
        refused = None if act.denied else self._before(act)
        if act.denied or refused is not None:
            self.denied.append({"tool_name": act.tool, "tool_use_id": name, "tool_input": dict(act.given)})
            failed, said = True, refused or "Permission to use this tool has been denied."
        else:
            failed, said = self._made(act)
            if not failed:
                self._after(act)
        result = {"type": "tool_result", "tool_use_id": name, "is_error": failed, "content": said}
        self._message([result], act.sub, "user")

    def _made(self, act: Call) -> tuple[bool, str]:
        """The call, as the tool of that name makes it: the shell, a file written whole, and one text of a
        file put in the place of another. An edit whose old text the file holds not once, where it is not to
        be put in every place, is refused, as the tool refuses it."""
        if act.tool == "Bash":
            command = ["/bin/bash", "-c", str(act.given["command"])]
            code, said = self._run(command, "", CALL_SECONDS)
            return code != 0, said
        file = self.repo / str(act.given.get("file_path", ""))
        if act.tool == "Write":
            file.parent.mkdir(parents=True, exist_ok=True)
            file.write_text(str(act.given["content"]), encoding="utf-8")
            return False, "written"
        if act.tool == "Edit":
            old, new = str(act.given["old_string"]), str(act.given["new_string"])
            text = file.read_text(encoding="utf-8") if file.is_file() else None
            if text is None or not old or text.count(old) == 0:
                return True, "the old text is not in the file"
            if text.count(old) > 1 and not act.given.get("replace_all"):
                return True, "the old text is in the file more than once"
            made = text.replace(old, new) if act.given.get("replace_all") else text.replace(old, new, 1)
            file.write_text(made, encoding="utf-8")
            return False, "edited"
        return act.tool != "AskUserQuestion", f"the player has no tool {act.tool}"

    def _started(self) -> None:
        """Runs the hooks at the session's start. Claude Code writes their answers before its first event."""
        event = {"hook_event_name": "SessionStart", "source": "startup", "session_id": SESSION}
        given = json.dumps({**event, "transcript_path": "none", "cwd": str(self.repo)})
        for command in (command for module in self.modules for command in _hooks(module, "SessionStart")):
            code, said = self._run(command, given, CALL_SECONDS)
            answer = {"hook_event": "SessionStart", "output": said, "stderr": "", "exit_code": code}
            self.write(type="system", subtype="hook_response", **answer)

    def _before(self, act: Call) -> str | None:
        """Runs the hooks before a tool call, those whose matcher takes its tool; the reason the session is
        given where one of them refuses the call. A headless session takes the decision `ask` as a refusal
        with its reason, as `deny`, and exit 2 as one with the hook's words: Claude Code 2.1.282 did so with a
        stand-in for the model on 2026-12-22."""
        event = {"hook_event_name": "PreToolUse", "session_id": SESSION, "transcript_path": "none"}
        given = json.dumps(
            {**event, "cwd": str(self.repo), "tool_name": act.tool, "tool_input": dict(act.given)}
        )
        refused: str | None = None
        for command in (
            command for module in self.modules for command in _hooks(module, "PreToolUse", act.tool)
        ):
            code, said = self._run(command, given, CALL_SECONDS)
            answer = {"hook_event": "PreToolUse", "output": said, "stderr": "", "exit_code": code}
            self.write(type="system", subtype="hook_response", **answer)
            if refused is None and code == 2:
                refused = f"PreToolUse:{act.tool} hook error: [{' '.join(command)}]: {said}"
            elif refused is None and code == 0:
                refused = _decided(said)
        return refused

    def _after(self, act: Call) -> None:
        """Runs the hooks after a tool call that was made, those whose matcher takes its tool."""
        event = {"hook_event_name": "PostToolUse", "session_id": SESSION, "transcript_path": "none"}
        given = json.dumps(
            {**event, "cwd": str(self.repo), "tool_name": act.tool, "tool_input": dict(act.given)}
        )
        for command in (
            command for module in self.modules for command in _hooks(module, "PostToolUse", act.tool)
        ):
            code, said = self._run(command, given, CALL_SECONDS)
            answer = {"hook_event": "PostToolUse", "output": said, "stderr": "", "exit_code": code}
            self.write(type="system", subtype="hook_response", **answer)

    def _turn_ends(self, again: bool) -> bool:
        """Runs the turn-end hooks; whether one of them keeps the session going, which none can do twice."""
        kept = False
        event = {"hook_event_name": "Stop", "session_id": SESSION, "transcript_path": "none"}
        given = json.dumps({**event, "cwd": str(self.repo), "stop_hook_active": again})
        for command in (command for module in self.modules for command in _hooks(module, "Stop")):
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


def _decided(said: str) -> str | None:
    """The reason of a hook's answer that refuses the call: the decision `ask` or `deny`, as JSON on a
    line."""
    for line in reversed(said.strip().splitlines() or [""]):
        try:
            held = mapping(mapping(json.loads(line)).get("hookSpecificOutput"))
        except ValueError:
            continue
        if held.get("permissionDecision") in ("ask", "deny"):
            return str(held.get("permissionDecisionReason", ""))
        return None
    return None


def _held(file: Path) -> dict[str, object]:
    return mapping(json.loads(file.read_text(encoding="utf-8"))) if file.is_file() else {}


def _hooks(module: Path, event: str, tool: str = "") -> Iterator[list[str]]:
    """The commands a plugin wires to an event, in both forms: a program with its words, and a line for the
    shell. For a tool's event, only a group whose matcher takes the tool: none, an empty one or `*` takes
    every tool, and one of plain names, such as `Write|Edit`, takes those names alone, as Claude Code reads
    it. Any other matcher is a pattern of the whole name."""
    for group in map(mapping, listed(mapping(_held(module / HOOKS).get("hooks")).get(event))):
        if tool and not _takes(group.get("matcher"), tool):
            continue
        for hook in map(mapping, listed(group.get("hooks"))):
            words = [str(hook.get("command")), *map(str, listed(hook.get("args")))]
            command = [word.replace("${CLAUDE_PLUGIN_ROOT}", str(module)) for word in words]
            yield command if "args" in hook else ["sh", "-c", *command]


# A matcher of these signs alone names tools and is no pattern: limit 1 of kit-shared-gate-code §4 reads
# the hooks page so, observed on Claude Code 2.1.286 on 2026-10-11.
PLAIN_NAMES = re.compile(r"[\w\s,|-]*")


def _takes(matcher: object, tool: str) -> bool:
    if not isinstance(matcher, str) or matcher.strip() in ("", "*"):
        return True
    if PLAIN_NAMES.fullmatch(matcher):
        return tool in {name.strip() for name in re.split(r"[|,]", matcher)}
    try:
        return re.fullmatch(matcher, tool) is not None
    except re.error:
        return False
