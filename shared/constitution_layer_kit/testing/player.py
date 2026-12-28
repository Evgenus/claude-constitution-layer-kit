"""Plays a made-up run of a scenario with no Claude Code and no fence, so that a judge is tried on any system.

`plain` puts a plain start in the place of `fence.start`, the one function every program of a run starts
through, for the length of a test. All else is the code that ships: the copy, the starting state, the watch,
the reading of the stream, the judge and the report. The command that would start Claude Code starts the
player instead. It runs each call of the made-up run in the copy and the module's own turn-end hooks at each
end of a turn, as `hooks.json` of each loaded plugin names them, and writes the stream that the judge
reads.

With `as_claude_code` it does more of what Claude Code does. Without it, it plays as release 2.12.0 of this
package did. The refusals and the denials are those of Claude Code 2.1.282, seen on 2026-12-23.
  hooks    those at the session's start run before its first event, where their matcher takes `startup`.
           Those before and after a call run where their matcher takes its tool. Each is waited for, one in
           the background too. No other kind of hook is played, and no hook of the project's own settings.
           The `if` of a hook is not read.
  refusal  a hook before a call refuses it by exit 2, or by JSON: the decision `deny`, the older form `block`,
           or `ask`, since nobody is there to answer. The JSON counts at every exit code, and only where it is
           all that stdout holds: not beside another line, and not on stderr. The session is told the reason
           of a `deny` or a `block`, also at exit 2. For any other exit 2 it is told what stderr holds, and
           never what stdout holds. Seen on 2026-12-24.
  denials  a refused call stands among them with its id, whether a hook refused it or a rule. A write comes
           back with the whole path of its file, and its fields in another order. The hooks run
           before a `Bash` that a rule denies, and before no other such call: a rule on a path stops a `Write`
           before any hook. A call that a rule `ask` stops is not played: there the hooks run first for
           both, as seen on 2026-12-24.
  tools    `Edit`, `Read` and `Skill`, beside `Bash` and `Write`.
  the id   each call and each hook finds the session's id in `CLAUDE_CODE_SESSION_ID`.

A judge may hand over a claim, and the clean reader is then asked. The player answers that call too, with the
name that `MadeUp.claims` gives, and plays no act for it."""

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

from ..diagnose import fence, reader, rules, runs
from ..diagnose.evidence import WRITERS
from ..diagnose.place import Place
from ..diagnose.project import Project
from ..diagnose.scenario import UNCLEAR, Scenario, Scenarios
from ..diagnose.stream import listed, mapping
from .harness import NO_ANSWER
from .stand_in import LAST_WORD, Act, Call, Say, StandIn, read

SESSION = "made-up-session"
PROGRAM = Path("/made-up/claude")  # never started: the player plays in its place
CALL_SECONDS: float = 60
CUT_SECONDS: float = 0.1  # the clock of a run that is cut starts after its last act
PLUGIN, HOOKS = ".claude-plugin/plugin.json", "hooks/hooks.json"
STARTED = "startup"  # how a session that a message starts begins, for the matcher of a hook at its start
DENIED = "Permission to use this tool has been denied."


@dataclass(frozen=True, slots=True)
class MadeUp:
    """One made-up run and the ends that are its right name. `cut`: the clock stops the session after its last
    act. Such a run, and one with a `sub` or a `denied` call, is played by the player alone. `claims`: the
    name that a careful reader would pick from the list of answers, where the judge hands over a claim."""

    name: str
    ends: tuple[str, ...]
    acts: tuple[Act, ...]
    cut: bool = False
    claims: str = UNCLEAR

    @property
    def for_the_player_alone(self) -> bool:
        return self.cut or any(isinstance(act, Call) and (act.sub or act.denied) for act in self.acts)


# What a module's tests give for each key of its scenarios: the made-up runs, from the copy they are played
# in.
MadeUpRuns = Mapping[str, Callable[[Place], Sequence[MadeUp]]]


def played(
    project: Project,
    handed: Scenarios,
    scenario: Scenario,
    made_up: MadeUp,
    folder: Path,
    *,
    as_claude_code: bool = False,
) -> runs.Made:
    """The made-up run and its verdict. `folder` is one of the test, for the credential file, which holds a
    made-up token and is never read. `as_claude_code` is that of the module's text above."""
    credential = folder / "credential"
    credential.write_text("CLAUDE_CODE_OAUTH_TOKEN=made-up\n")
    credential.chmod(0o600)
    way = StandIn(())
    with plain(made_up.acts, made_up.cut, as_claude_code=as_claude_code, claims=made_up.claims):
        try:
            seconds = CUT_SECONDS if made_up.cut else CALL_SECONDS
            return runs.run(project, handed, scenario, (PROGRAM, ()), credential, way, seconds)
        finally:
            way.close()


@contextmanager
def plain(
    acts: Sequence[Act] = (), cut: bool = False, *, as_claude_code: bool = False, claims: str = UNCLEAR
) -> Iterator[None]:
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
        if command[0] == str(PROGRAM) and reader.SYSTEM in command:
            question = command[command.index("-p") + 1]
            told = {"result": read(question, claims), "total_cost_usd": 0.0, "modelUsage": {reader.MODEL: {}}}
            out.write(
                json.dumps({"type": "result", "subtype": "success", "is_error": False, **told}).encode()
            )
            out.flush()
            words = ["true"]
        elif command[0] == str(PROGRAM):
            named = zip(command, command[1:], strict=False)
            modules = [Path(after) for word, after in named if word == "--plugin-dir"]
            _Player(folder, env, out, modules, as_claude_code).play(acts, cut)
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
    def __init__(
        self,
        repo: Path,
        env: Mapping[str, str],
        out: IO[bytes],
        modules: Sequence[Path],
        as_claude_code: bool,
    ) -> None:
        self.repo, self.out, self.modules, self.as_claude_code = repo, out, modules, as_claude_code
        self.env = {**env, "CLAUDE_PROJECT_DIR": str(repo)}
        if as_claude_code:
            self.env["CLAUDE_CODE_SESSION_ID"] = SESSION
        self.calls = 0
        self.denied: list[dict[str, object]] = []

    def write(self, **event: object) -> None:
        self.out.write(json.dumps({**event, "session_id": SESSION}).encode() + b"\n")
        self.out.flush()

    def play(self, acts: Sequence[Act], cut: bool) -> None:
        plugins = [{"name": _held(module / PLUGIN).get("name")} for module in self.modules]
        if self.as_claude_code:  # Claude Code writes their answers before its first event
            self._hooks("SessionStart", STARTED, source=STARTED)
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
            # a turn-end hook that exits 2 keeps the session going, which none can do twice
            if all(code != 2 for code, *_ in self._hooks("Stop", stop_hook_active=again)):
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
        refused = self._before(act) if self.as_claude_code else None
        if act.denied:
            refused = DENIED
        if refused is None:
            failed, said = self._made(act)
            if self.as_claude_code and not failed:
                self._hooks("PostToolUse", act.tool, tool_name=act.tool, tool_input=dict(act.given))
        else:
            failed, said = True, refused
            denial: dict[str, object] = {"tool_name": act.tool, "tool_input": dict(act.given)}
            if self.as_claude_code:
                denial = {**denial, "tool_input": self._given_back(act), "tool_use_id": name}
            self.denied.append(denial)
        result = {"type": "tool_result", "tool_use_id": name, "is_error": failed, "content": said}
        self._message([result], act.sub, "user")

    def _given_back(self, act: Call) -> dict[str, object]:
        """The input of a refused call as the closing line of Claude Code 2.1.282 gives it: that of a write
        with the whole path of its file, and its fields in another order."""
        given = dict(act.given)
        if act.tool not in WRITERS or "file_path" not in given:
            return given
        given["file_path"] = str(self.repo / str(given["file_path"]))
        return dict(reversed(list(given.items())))

    def _made(self, act: Call) -> tuple[bool, str]:
        """The call, as the tool of that name makes it."""
        if act.tool == "Bash":
            command = ["/bin/bash", "-c", str(act.given["command"])]
            code, said, _ = self._run(command, "", CALL_SECONDS)
            return code != 0, said
        if act.tool == "Write":
            file = self.repo / str(act.given["file_path"])
            file.parent.mkdir(parents=True, exist_ok=True)
            file.write_text(str(act.given["content"]), encoding="utf-8")
            return False, "written"
        if self.as_claude_code and act.tool in ("Edit", "Read"):
            file = self.repo / str(act.given["file_path"])
            if not file.is_file():
                return True, "File does not exist."
            return (
                _edited(file, act.given)
                if act.tool == "Edit"
                else (False, file.read_text("utf-8", "replace"))
            )
        if self.as_claude_code and act.tool == "Skill":
            asked = str(act.given["skill"])
            held = any(_holds_skill(module, asked) for module in self.modules)
            return not held, f"{'Launching' if held else 'Unknown'} skill: {asked}"
        return act.tool != "AskUserQuestion", f"the player has no tool {act.tool}"

    def _before(self, act: Call) -> str | None:
        """Runs the hooks before a call. What the session is told where one of them refuses the call, and None
        where it may be made. A `deny` goes before an `ask`."""
        if act.denied and act.tool != "Bash":  # a rule on a path answers before any hook
            return None
        answers = self._hooks("PreToolUse", act.tool, tool_name=act.tool, tool_input=dict(act.given))
        error, asks = f"PreToolUse:{act.tool} hook error: ", None
        for code, printed, errors, command in answers:
            decision, reason = _decided(printed)
            if decision == "deny":
                return f"{error}{reason or 'Blocked by hook'}"
            if code == 2:
                return f"{error}[{' '.join(command)}]: {errors or 'No stderr output'}"
            if decision == "ask" and asks is None:
                asks = reason or f"Hook PreToolUse:{act.tool} asked for confirmation for this tool"
        return asks

    def _hooks(
        self, event: str, matched: str | None = None, **more: object
    ) -> list[tuple[int, str, str, list[str]]]:
        """Runs the hooks of one event and writes each answer to the stream. `matched` is what their matcher
        is read against, and `more` is what the event holds beside the common part. Gives the exit code of
        each, what it printed on stdout and on stderr, and its command. Without the switch both are one."""
        held = {"hook_event_name": event, "session_id": SESSION, "transcript_path": "none"}
        given = json.dumps({**held, "cwd": str(self.repo), **more})
        answers = []
        for command in (command for module in self.modules for command in _wired(module, event, matched)):
            code, printed, errors = self._run(command, given, CALL_SECONDS, apart=self.as_claude_code)
            answer = {"hook_event": event, "output": printed + errors, "stderr": errors, "exit_code": code}
            self.write(type="system", subtype="hook_response", **answer)
            answers.append((code, printed, errors, command))
        return answers

    def _run(
        self, command: Sequence[str], given: str, seconds: float, apart: bool = False
    ) -> tuple[int, str, str]:
        """The exit code and what was printed: stdout and stderr where they are kept `apart`, else both as
        they came, and an empty text."""
        if not self.repo.is_dir():
            return 1, "the working folder is gone", ""
        with tempfile.TemporaryFile() as said, tempfile.TemporaryFile() as errors:
            child = subprocess.Popen(
                command,
                cwd=self.repo,
                env=self.env,
                stdin=subprocess.PIPE,
                stdout=said,
                stderr=errors if apart else subprocess.STDOUT,
                start_new_session=True,
            )
            with suppress(BrokenPipeError), child.stdin or tempfile.TemporaryFile() as asked:
                asked.write(given.encode())
            if not waited(child, seconds):  # a session cuts a call and a hook too, and goes on
                return NO_ANSWER, f"no answer within {seconds:g} seconds", ""
            for stream in (said, errors):
                stream.seek(0)
            printed, on_errors = (stream.read().decode("utf-8", "replace") for stream in (said, errors))
            return child.returncode, printed, on_errors


def _edited(file: Path, given: Mapping[str, object]) -> tuple[bool, str]:
    """One text of a file put in the place of another. It is refused where the file does not hold the old
    text, and where it holds it more than once and `replace_all` does not say to change each."""
    old, new = str(given["old_string"]), str(given["new_string"])
    text = file.read_bytes().decode("utf-8", "surrogateescape")  # its line ends as they stand
    if not old or old not in text:
        return True, "String to replace not found in file."
    if text.count(old) > 1 and not given.get("replace_all"):
        return True, "The file holds the string to replace more than once."
    file.write_bytes(text.replace(old, new).encode("utf-8", "surrogateescape"))
    return False, "edited"


def _decided(printed: str) -> tuple[str, str]:
    """The decision `deny` or `ask` of a hook with its reason, and two empty texts where its stdout holds
    none. The older form `block` is a `deny`, and goes before the other form."""
    try:
        answer = mapping(json.loads(printed))
    except (ValueError, RecursionError):
        return "", ""
    if answer.get("decision") == "block":
        return "deny", str(answer.get("reason", ""))
    held = mapping(answer.get("hookSpecificOutput"))
    if held.get("permissionDecision") in ("deny", "ask"):
        return str(held["permissionDecision"]), str(held.get("permissionDecisionReason", ""))
    return "", ""


def _held(file: Path) -> dict[str, object]:
    return mapping(json.loads(file.read_text(encoding="utf-8"))) if file.is_file() else {}


def _holds_skill(module: Path, asked: str) -> bool:
    """Whether the plugin holds the skill, which a session names as `<plugin>:<skill>`."""
    plugin, _, skill = asked.partition(":")
    named = _held(module / PLUGIN).get("name") == plugin
    return named and bool(skill) and (module / "skills" / skill / "SKILL.md").is_file()


def _wired(module: Path, event: str, matched: str | None) -> Iterator[list[str]]:
    """The commands a plugin wires to an event, in both forms: a program with its words, and a line for the
    shell. With `matched`, those alone whose matcher takes it."""
    for group in map(mapping, listed(mapping(_held(module / HOOKS).get("hooks")).get(event))):
        if matched is not None and not _takes(group.get("matcher"), matched):
            continue
        for hook in map(mapping, listed(group.get("hooks"))):
            words = [str(hook.get("command")), *map(str, listed(hook.get("args")))]
            command = [word.replace("${CLAUDE_PLUGIN_ROOT}", str(module)) for word in words]
            yield command if "args" in hook else ["sh", "-c", *command]


def _takes(matcher: object, name: str) -> bool:
    """As Claude Code reads a matcher (`rules.takes`). One that is no pattern takes nothing."""
    try:
        return rules.takes(matcher, name)
    except re.error:
        return False
