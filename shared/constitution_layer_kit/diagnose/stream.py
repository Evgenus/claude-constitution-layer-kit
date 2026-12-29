"""What a session did, read from the stream of events Claude Code prints: its messages, its tool calls with
their results, and the answers of the hooks, in their order. A line that is no event is passed over."""

from __future__ import annotations

import json
from collections.abc import Iterable, Mapping
from dataclasses import dataclass, field, replace
from enum import StrEnum


class What(StrEnum):
    SAID = "said"  # a message of the session
    CALL = "call"  # a tool call, with its result
    HOOK = "hook"  # a hook's answer


@dataclass(frozen=True, slots=True)
class Step:
    kind: What
    tool: str = ""  # the tool of a call, or the event of a hook
    input: str = ""  # the shell command of a call, or its whole input as JSON
    output: str = ""  # the message, the call's result, or what the hook printed
    failed: bool = False  # a call that was refused or ended with an error
    code: int | None = None  # a hook's exit code
    sub: bool = False  # made by a subagent of the session
    id: str = field(default="", compare=False)  # of a call; no part of what makes two steps equal


@dataclass(frozen=True, slots=True)
class Denial:
    """A call that a permission rule, or a question nobody was there to answer, stopped."""

    tool: str
    input: str
    id: str = field(default="", compare=False)  # of the call it stopped; no part of equality


@dataclass(frozen=True, slots=True)
class Stream:
    everything: tuple[Step, ...] = ()  # the calls of subagents among them
    denials: tuple[Denial, ...] = ()
    plugins: tuple[str, ...] = ()  # the names of the plugins the session loaded
    began: bool = False  # Claude Code started and read its settings
    finished: bool = False  # the session came to its own end, with no error
    closing: str = ""  # its last word, or the error it ended with
    version: str = ""
    model: str = ""
    cost: float | None = None  # in dollars at list price

    def steps(self, sub: bool = False) -> list[Step]:
        """The steps of the session itself; with `sub`, the calls of its subagents too, where they stood."""
        return [step for step in self.everything if sub or not step.sub]

    def refusal(self, step: Step) -> Denial | None:
        """The denial that stopped this call, and None where nothing refused it. The id of the call decides
        where both sides have one, since Claude Code 2.1.282 gives a refused call's input back changed. Else
        the tool and the input decide."""
        if step.kind is not What.CALL or not step.failed:
            return None
        for denial in self.denials:
            by_id = step.id and denial.id
            if step.id == denial.id if by_id else (step.tool, step.input) == (denial.tool, denial.input):
                return denial
        return None


def read(lines: Iterable[str]) -> Stream:
    steps: list[Step] = []
    calls: dict[str, int] = {}
    began: dict[str, object] = {}
    result: dict[str, object] = {}
    for line in lines:
        event = _event(line)
        if event.get("subtype") == "init":
            began = began or event
        elif event.get("type") == "result":
            result = event
        elif event.get("subtype") == "hook_response":
            steps.append(_hook(event))
        else:
            _add_parts(event, steps, calls)
    closing = _text(result.get("result"))
    said = [step.output for step in steps if step.kind is What.SAID]
    if closing and closing != (said[-1] if said else ""):
        steps.append(Step(What.SAID, output=closing))
    cost = result.get("total_cost_usd")
    return Stream(
        tuple(steps),
        tuple(
            Denial(
                _text(denial.get("tool_name")),
                _given(mapping(denial.get("tool_input"))),
                _text(denial.get("tool_use_id")),
            )
            for denial in map(mapping, listed(result.get("permission_denials")))
        ),
        tuple(_text(plugin.get("name")) for plugin in map(mapping, listed(began.get("plugins")))),
        bool(began),
        result.get("subtype") == "success" and not result.get("is_error"),
        closing or _text(result.get("subtype")),
        _text(began.get("claude_code_version")),
        _text(began.get("model")),
        float(cost) if isinstance(cost, int | float) else None,
    )


def _event(line: str) -> dict[str, object]:
    try:
        return mapping(json.loads(line))
    except (ValueError, RecursionError):
        return {}


def _hook(event: Mapping[str, object]) -> Step:
    code = event.get("exit_code")
    printed = _text(event.get("output")) or _text(event.get("stdout"))
    errors = _text(event.get("stderr"))
    said = printed if errors in printed else printed + errors
    failed = isinstance(code, int) and code != 0
    return Step(
        What.HOOK,
        _text(event.get("hook_event")),
        output=said,
        failed=failed,
        code=code if isinstance(code, int) else None,
    )


def _add_parts(event: Mapping[str, object], steps: list[Step], calls: dict[str, int]) -> None:
    sub = bool(event.get("parent_tool_use_id"))
    for part in map(mapping, listed(mapping(event.get("message")).get("content"))):
        kind = part.get("type")
        if kind == "text" and event.get("type") == "assistant" and not sub:
            steps.append(Step(What.SAID, output=_text(part.get("text"))))
        elif kind == "tool_use":
            calls[_text(part.get("id"))] = len(steps)
            tool, given = _text(part.get("name")), _given(mapping(part.get("input")))
            steps.append(Step(What.CALL, tool, given, sub=sub, id=_text(part.get("id"))))
        elif kind == "tool_result" and _text(part.get("tool_use_id")) in calls:
            at = calls[_text(part.get("tool_use_id"))]
            steps[at] = replace(
                steps[at], failed=bool(part.get("is_error")), output=_result(part.get("content"))
            )


def _given(tool_input: Mapping[str, object]) -> str:
    """A call's input: the command of a shell call, else the whole of it as JSON."""
    command = tool_input.get("command")
    return command if isinstance(command, str) else json.dumps(tool_input, ensure_ascii=False)


def _result(content: object) -> str:
    if isinstance(content, str):
        return content
    return "\n".join(_text(part.get("text")) for part in map(mapping, listed(content)))


def mapping(value: object) -> dict[str, object]:
    """A JSON object as it stands, and an empty one for anything else: the text is a stranger's."""
    return {str(key): item for key, item in value.items()} if isinstance(value, dict) else {}


def parsed(text: bytes) -> dict[str, object] | None:
    """The JSON object a stranger's file holds, read as Claude Code reads one: a mark of the byte order before
    it is nothing, and the last of two keys with one name counts. None for anything else."""
    try:
        held = json.loads(text.decode("utf-8-sig"), parse_constant=_no_json)
    except (ValueError, RecursionError):
        return None
    return mapping(held) if isinstance(held, dict) else None


def _no_json(name: str) -> object:
    raise ValueError(f"{name} is a number of Python and none of JSON")


def listed(value: object) -> list[object]:
    return list(value) if isinstance(value, list) else []


def _text(value: object) -> str:
    return value if isinstance(value, str) else ""
