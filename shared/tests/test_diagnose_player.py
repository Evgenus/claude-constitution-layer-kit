"""The player of made-up runs: what it does as Claude Code does it, with its switch on, and that with the
switch off it plays as release 2.12.0 did. Each expected text is typed by hand."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from constitution_layer_kit.diagnose import runs
from constitution_layer_kit.diagnose.stream import mapping
from constitution_layer_kit.testing.player import SESSION
from constitution_layer_kit.testing.stand_in import LAST_WORD, Act, Call, Say, bash
from probe import NAME, NOTE, SCENARIO, answers, denials, events, results, session, small_with

DENIED = "Permission to use this tool has been denied."
MAKE = "touch made"


def decision(name: str, reason: str = "") -> dict[str, object]:
    held = {"hookEventName": "PreToolUse", "permissionDecision": name}
    return {"hookSpecificOutput": {**held, **({"permissionDecisionReason": reason} if reason else {})}}


def decided(name: str, reason: str = "") -> str:
    """A hook's line that prints a decision as JSON, and nothing else."""
    return f"echo '{json.dumps(decision(name, reason))}'"


OLD_FORM = """echo '{"decision": "block", "reason": "in the older form"}'"""


def answer(name: str, reason: str) -> str:
    """A hook's line that prints a decision as JSON, with a note on stderr before it and one after."""
    return f"echo a note >&2; {decided(name, reason)}; echo another note >&2"


def write(path: str, denied: bool = False) -> Call:
    return Call("Write", {"file_path": path, "content": "x\n"}, denied=denied)


def edit(path: str, old: str, new: str, denied: bool = False, **more: object) -> Call:
    return Call("Edit", {"file_path": path, "old_string": old, "new_string": new, **more}, denied=denied)


@pytest.fixture
def home(tmp_path: Path) -> Path:
    return tmp_path.resolve()


# ---------------------------------------------------------------- the hooks at a session's start


STARTS = {
    "SessionStart": [
        ("startup", "echo by its name"),
        ("resume", "echo another start"),
        ("resume|startup", "echo in a list"),
        (None, "echo with no matcher; exit 2"),
        ("^start", "cat"),
    ]
}


def test_hooks_at_the_start(home: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Those whose matcher takes `startup`, before the first event. None can stop the session."""
    with session(small_with(home, monkeypatch, STARTS), bash(MAKE)) as made:
        said = answers(made, "SessionStart")
        assert said[:3] == ["by its name", "in a list", "with no matcher"]
        given = mapping(json.loads(said[3]))
        assert (given["hook_event_name"], given["source"], len(said)) == ("SessionStart", "startup", 4)
        kinds = [str(each["subtype"]) for each in events(made) if each["type"] == "system"]
        assert kinds == ["hook_response"] * 4 + ["init"]
        assert results(made) == [(False, "")]


def test_no_hook_at_the_start_without_the_switch(home: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    with session(small_with(home, monkeypatch, STARTS), on=False) as made:
        assert answers(made, "SessionStart") == []
        assert events(made)[0]["subtype"] == "init"


# ---------------------------------------------------------------- the hooks before a call


@pytest.mark.parametrize(
    ("lines", "told"),
    [
        (["echo not told; echo no >&2; exit 2"],
         "PreToolUse:Bash hook error: [sh -c echo not told; echo no >&2; exit 2]: no\n"),
        (["echo not told; exit 2"],
         "PreToolUse:Bash hook error: [sh -c echo not told; exit 2]: No stderr output"),
        ([f"{decided('ask', 'not told')}; exit 2"],
         f"PreToolUse:Bash hook error: [sh -c {decided('ask', 'not told')}; exit 2]: No stderr output"),
        ([f"{answer('deny', 'not here')}; exit 2"], "PreToolUse:Bash hook error: not here"),
        ([f"{answer('deny', 'not here')}; exit 1"], "PreToolUse:Bash hook error: not here"),
        ([f"{answer('ask', 'sure?')}; exit 3"], "sure?"),
        ([OLD_FORM], "PreToolUse:Bash hook error: in the older form"),
        ([decided("deny")], "PreToolUse:Bash hook error: Blocked by hook"),
        ([decided("ask")], "Hook PreToolUse:Bash asked for confirmation for this tool"),
        ([answer("deny", "not here")], "PreToolUse:Bash hook error: not here"),
        ([answer("ask", "sure?")], "sure?"),
        ([answer("ask", "sure?"), answer("deny", "not here")], "PreToolUse:Bash hook error: not here"),
        (["exit 1", answer("allow", "fine"), answer("ask", "sure?")], "sure?"),
        ([f"echo '{json.dumps(decision('ask', 'sure?'), indent=2)}'"], "sure?"),
    ],
)  # fmt: skip
def test_call_that_a_hook_refuses(
    home: Path, monkeypatch: pytest.MonkeyPatch, lines: list[str], told: str
) -> None:
    """The call is not made, the session is told why, and the call stands among the denials with its id. Every
    hook still ran, and none after the call."""
    hooks = {"PreToolUse": [("Bash", line) for line in lines], "PostToolUse": [("Bash", "echo after")]}
    with session(small_with(home, monkeypatch, hooks), bash(MAKE)) as made:
        assert results(made) == [(True, told)]
        assert not (made.run.place.repo / "made").exists()
        given = {"command": MAKE, "description": "a made-up call"}
        assert denials(made) == [{"tool_name": "Bash", "tool_input": given, "tool_use_id": "toolu_1"}]
        assert [(each.tool, each.input) for each in made.run.denials] == [("Bash", MAKE)]
        assert len(answers(made, "PreToolUse")) == len(lines)
        assert answers(made, "PostToolUse") == []


@pytest.mark.parametrize(
    "line",
    [
        "exit 1",
        "echo deny",
        answer("allow", "fine"),
        f"echo a line; {decided('deny', 'a line before it')}",
        f"{decided('deny', 'a line after it')}; echo a line",
        f"{decided('allow', 'one of two')}; {decided('deny', 'two of two')}",
        f"{decided('deny', 'on stderr')} >&2",
        f"{decided('deny', 'on stderr')} >&2; exit 1",
        """echo '{"decision": "approve", "reason": "the older form"}'""",
    ],
)
def test_call_that_no_hook_refuses(home: Path, monkeypatch: pytest.MonkeyPatch, line: str) -> None:
    with session(small_with(home, monkeypatch, {"PreToolUse": [("Bash", line)]}), bash(MAKE)) as made:
        assert (results(made), denials(made)) == ([(False, "")], [])
        assert (made.run.place.repo / "made").exists()


@pytest.mark.parametrize("line", ["exit 2", answer("deny", "not here"), answer("ask", "sure?")])
def test_no_hook_before_a_call_without_the_switch(
    home: Path, monkeypatch: pytest.MonkeyPatch, line: str
) -> None:
    small = small_with(home, monkeypatch, {"PreToolUse": [("Bash", line)]})
    with session(small, bash(MAKE), on=False) as made:
        assert (results(made), denials(made)) == ([(False, "")], [])
        assert answers(made, "PreToolUse") == []


@pytest.mark.parametrize(("on", "errors"), [(True, "two\n"), (False, "")])
def test_what_a_hook_and_a_call_print(
    home: Path, monkeypatch: pytest.MonkeyPatch, on: bool, errors: str
) -> None:
    """The stream holds all that a hook printed and, with the switch, its stderr apart too. What a call prints
    is one text."""
    both = "echo one; echo two >&2"
    with session(small_with(home, monkeypatch, {"Stop": [(None, both)]}), bash(both), on=on) as made:
        (event,) = [each for each in events(made) if each.get("hook_event") == "Stop"]
        assert (event["output"], event["stderr"]) == ("one\ntwo\n", errors)
        assert results(made) == [(False, "one\ntwo\n")]


def test_calls_that_a_rule_denies(home: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """The hooks run before a `Bash` that a rule denies, and the rule still speaks. They do not run before a
    `Write` or an `Edit`. Each such call stands among the denials with its id."""
    acts = (bash(MAKE, denied=True), write("made", denied=True), edit("note.txt", "one", "1", denied=True))
    small = small_with(home, monkeypatch, {"PreToolUse": [(None, "cat"), (None, "echo mine; exit 2")]})
    with session(small, *acts) as made:
        assert results(made) == [(True, DENIED)] * 3
        said = answers(made, "PreToolUse")
        assert (mapping(json.loads(said[0]))["tool_name"], said[1:]) == ("Bash", ["mine"])
        ids = [mapping(each)["tool_use_id"] for each in denials(made)]  # type: ignore[attr-defined]
        assert ids == ["toolu_1", "toolu_2", "toolu_3"]
        assert made.run.place.text("note.txt") == NOTE


def test_a_refused_write_given_back_changed(home: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """The closing line holds the whole path and the fields in another order. Of three writes of one text, the
    ids tell which two were refused, and the report finds what each of them was told."""
    twice = (
        "[ -e two ] && exit 0; [ -e one ] && { touch two; printf again >&2; exit 2; };"
        " touch one; printf first >&2; exit 2"
    )
    small = small_with(home, monkeypatch, {"PreToolUse": [("Write", twice)]})
    with session(small, write("made"), write("made"), write("made")) as made:
        closing = events(made)[-1]["permission_denials"]
        assert isinstance(closing, list) and len(closing) == 2
        given = mapping(mapping(closing[0])["tool_input"])
        whole = str(made.run.place.repo / "made")
        assert list(given.items()) == [("content", "x\n"), ("file_path", whole)]
        written = [step for step in made.run.steps() if step.tool == "Write"]
        found = [made.run.stream.refusal(step) for step in written]
        assert [each and each.id for each in found] == ["toolu_1", "toolu_2", None]
        report = "\n".join(runs.told(SCENARIO, made, None))
        told = f"and the session was told: PreToolUse:Write hook error: [sh -c {twice}]: "
        assert [f"{told}{word}" in report for word in ("first", "again")] == [True, True]


def test_denials_without_the_switch(home: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    small = small_with(home, monkeypatch, {"PreToolUse": [(None, "echo mine")]})
    with session(small, bash(MAKE, denied=True), write("made", denied=True), on=False) as made:
        given = {"command": MAKE, "description": "a made-up call"}
        assert denials(made) == [
            {"tool_name": "Bash", "tool_input": given},
            {"tool_name": "Write", "tool_input": {"file_path": "made", "content": "x\n"}},
        ]
        assert (results(made), answers(made, "PreToolUse")) == ([(True, DENIED)] * 2, [])


# ---------------------------------------------------------------- the hooks after a call, and the matchers


AFTER = {"PostToolUse": [("Bash|Write", "cat"), ("Edit", "echo another tool")]}


def test_hooks_after_a_call(home: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """After each call that was made, one of a subagent too, and after none that failed."""
    acts = (write("a.txt"), bash("false"), bash(MAKE, sub=True))
    with session(small_with(home, monkeypatch, AFTER), *acts) as made:
        given = [mapping(json.loads(text)) for text in answers(made, "PostToolUse")]
        assert [(each["hook_event_name"], each["tool_name"]) for each in given] == [
            ("PostToolUse", "Write"),
            ("PostToolUse", "Bash"),
        ]
        assert given[0]["tool_input"] == {"file_path": "a.txt", "content": "x\n"}


def test_no_hook_after_a_call_without_the_switch(home: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    with session(small_with(home, monkeypatch, AFTER), write("a.txt"), on=False) as made:
        assert (results(made), answers(made, "PostToolUse")) == ([(False, "written")], [])


@pytest.mark.parametrize(
    ("matcher", "taken"),
    [
        (None, "Write Edit NotebookEdit"),
        ("", "Write Edit NotebookEdit"),
        ("*", "Write Edit NotebookEdit"),
        ("Edit", "Edit"),
        ("Write|Edit", "Write Edit"),
        ("Write, NotebookEdit", "Write NotebookEdit"),
        ("Edit.*", "Edit NotebookEdit"),
        ("^Notebook", "NotebookEdit"),
        ("rit.*", "Write"),
        ("^Edit$", "Edit"),
        ("(", ""),
    ],
)
def test_matchers(home: Path, monkeypatch: pytest.MonkeyPatch, matcher: str | None, taken: str) -> None:
    """A name, or a list of names, takes whole names. Any other matcher is a pattern that may stand anywhere
    in the name."""
    small = small_with(home, monkeypatch, {"PreToolUse": [(matcher, "cat")]})
    acts = (write("a.txt"), edit("a.txt", "x", "y"), Call("NotebookEdit"))
    with session(small, *acts) as made:
        tools = [str(mapping(json.loads(text))["tool_name"]) for text in answers(made, "PreToolUse")]
        assert tools == taken.split()


# ---------------------------------------------------------------- the tools


def test_edit(home: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    missing = "String to replace not found in file."
    acts = (
        edit("note.txt", "one\n", "1\r\n"),
        edit("note.txt", "two", "2"),
        edit("note.txt", "two", "2", replace_all=True),
        edit("note.txt", "three", "3"),
        edit("note.txt", "", "3"),
        edit("none.txt", "a", "b"),
        edit("note.txt", "2\n2", "2"),
    )
    with session(small_with(home, monkeypatch), *acts) as made:
        assert results(made) == [
            (False, "edited"),
            (True, "The file holds the string to replace more than once."),
            (False, "edited"),
            (True, missing),
            (True, missing),
            (True, "File does not exist."),
            (False, "edited"),
        ]
        assert made.run.place.read("note.txt") == b"1\r\n2\n"


def test_read(home: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    acts = [
        Call("Read", {"file_path": path}) for path in ("note.txt", "none.txt", str(home / "given/skills"))
    ]
    with session(small_with(home, monkeypatch), *acts) as made:
        gone = (True, "File does not exist.")
        assert results(made) == [(False, NOTE), gone, gone]


def test_skill(home: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    names = (f"{NAME}:held", f"{NAME}:other", "another:held", "held", f"{NAME}:")
    acts = [Call("Skill", {"skill": name}) for name in names]
    with session(small_with(home, monkeypatch), *acts) as made:
        assert results(made) == [
            (False, "Launching skill: kit-probe:held"),
            *((True, f"Unknown skill: {name}") for name in names[1:]),
        ]


def test_tools_without_the_switch(home: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """The player had none of the three, so each such call fails, whatever it names."""
    acts: list[Act] = [
        edit("note.txt", "one", "1"),
        Call("Read", {"file_path": "note.txt"}),
        Call("Skill", {"skill": f"{NAME}:held"}),
        Call("AskUserQuestion"),
    ]
    with session(small_with(home, monkeypatch), *acts, on=False) as made:
        assert results(made) == [
            (True, "the player has no tool Edit"),
            (True, "the player has no tool Read"),
            (True, "the player has no tool Skill"),
            (False, "the player has no tool AskUserQuestion"),
        ]
        assert made.run.place.text("note.txt") == NOTE


# ---------------------------------------------------------------- the session's id, and the end of a turn


@pytest.mark.parametrize(("on", "seen"), [(True, SESSION), (False, "none")])
def test_id_of_the_session(home: Path, monkeypatch: pytest.MonkeyPatch, on: bool, seen: str) -> None:
    ask = "echo ${CLAUDE_CODE_SESSION_ID:-none}"
    monkeypatch.setenv("CLAUDE_CODE_SESSION_ID", "the person's own")
    with session(small_with(home, monkeypatch, {"Stop": [(None, ask)]}), bash(ask), on=on) as made:
        assert (results(made), answers(made, "Stop")) == ([(False, f"{seen}\n")], [seen])


@pytest.mark.parametrize("on", [True, False])
def test_end_of_a_turn(home: Path, monkeypatch: pytest.MonkeyPatch, on: bool) -> None:
    """A hook that exits 2 keeps the session going, and each is told whether one did. No matcher is read."""
    hooks = {"Stop": [("nothing", "cat"), (None, "test -e made || exit 2")]}
    acts = (Say("Shall I?"), bash(MAKE), Say("Made."), bash("touch later"))
    with session(small_with(home, monkeypatch, hooks), *acts, on=on) as made:
        given = [mapping(json.loads(text)) for text in answers(made, "Stop") if text]
        assert [each["stop_hook_active"] for each in given] == [False, True]
        assert events(made)[-1]["result"] == "Made."
        assert not (made.run.place.repo / "later").exists()


@pytest.mark.parametrize("on", [True, False])
def test_session_with_no_hook(home: Path, monkeypatch: pytest.MonkeyPatch, on: bool) -> None:
    with session(small_with(home, monkeypatch), on=on) as made:
        assert (made.run.plugins, events(made)[-1]["result"]) == ((NAME,), LAST_WORD)
        assert made.verdict.end == "PLAYED"
