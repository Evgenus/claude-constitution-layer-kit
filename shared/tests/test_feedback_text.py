"""The feedback tools' entry and the tool ``text``: the dispatcher, the instruction text, which
is held to the tools it names, and every text the tools print. Run from the kit's top folder with the source
first on the path, never the installed package: ``PYTHONPATH=shared python3 -m pytest shared/tests -W error``.
"""

from __future__ import annotations

import inspect
import os
import re
import shlex
import subprocess
import sys
from collections.abc import Callable
from dataclasses import replace
from enum import StrEnum
from pathlib import Path

import pytest
from constitution_layer_kit import __version__, cli, effect, identity, messages
from constitution_layer_kit.feedback import __main__ as dispatcher
from constitution_layer_kit.feedback import plugins, sheet, tasks, texts
from constitution_layer_kit.feedback.__main__ import TOOLS, main

SHARED = Path(__file__).resolve().parent.parent  # the folder that holds the package's source
PACKAGE = SHARED / "constitution_layer_kit" / "feedback"
# Typed by hand, as the texts below are: an expectation built by a text's own function hides its defect.
ENTRY = "python3 -m constitution_layer_kit.feedback"
VERSION_LINE = f"constitution-layer-kit {__version__}: the instruction text of the feedback tools"
HOME = re.compile(r"/Users/|/home/|~/|\$HOME|\$\{HOME\}|[A-Za-z]:\\Users\\")

# Sample arguments for every parameter a text takes, by its name.
SAMPLES: dict[str, object] = {
    "tool": "nosuch",
    "version": "2.10.0",
    "argument": "--loud",
    "reports": 3,
    "enabled": 5,
    "plugin": "const-sample@some-marketplace",
    "n": 4,
    "code": 2,
    "detail": "exit 1, no JSON list",
    "error": "JSONDecodeError",
    "checks": 6,
    "plugins": 5,
    "script": "check-sample.sh",
    "red": 1,
    "note": 2,
    "broken": 0,
    "other": 7,
    "seconds": 300,
    "number": 1,
    "date": "2026-12-19",
    "commits": 3,
    "files": 8,
    "subject": "A sample subject",
    "commit": "0123456789abcdef0123456789abcdef01234567",
    "value": "2026-13-01",
    "since": "2026-11-19",
    "file": "kit-feedback-2026-12-19.md",
    "path": "kit-feedback-2026-12-19.md",
    "line": 12,
    "word": "sample",
    "hits": 2,
    "section": "notes",
    "command": "git ls-files -z",
    "fix": "install Claude Code with claude on PATH",
    "reason": "Permission denied",
    "prefix": "const-",
    "unnamed": 2,
    "unstarted": 1,
    "exception": "OSError",
    "call": "git --no-pager --no-optional-locks log --first-parent 0123456789ab --",
    "partial": True,
}


def _texts() -> list[tuple[str, Callable[..., str]]]:
    return [
        (name, function)
        for name, function in inspect.getmembers(texts, inspect.isfunction)
        if re.fullmatch(r"k[0-9]+_.+", name) and function.__module__ == texts.__name__
    ]


def _arguments(function: Callable[..., str]) -> dict[str, object]:
    arguments: dict[str, object] = {}
    for name, parameter in inspect.signature(function).parameters.items():
        hint = parameter.annotation
        enum = getattr(texts, hint, None) if isinstance(hint, str) else hint
        if isinstance(enum, type) and issubclass(enum, StrEnum):
            arguments[name] = next(iter(enum))
        else:
            arguments[name] = SAMPLES[name]
    return arguments


def test_text_prints_the_version_line_then_the_whole_text(capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["text"]) == 0
    printed = capsys.readouterr()
    on_disk = (PACKAGE / "text.md").read_text(encoding="utf-8")
    assert printed.out == VERSION_LINE + "\n" + on_disk
    assert printed.err == ""


TEXT_USAGE = (
    f"usage: {ENTRY} text [--help]\n"
    "  prints the version of the package on its first line, then the instruction text to paste into a fresh"
    " session\n"
)


def test_text_help_and_refusal(capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["text", "--help"]) == 0
    assert capsys.readouterr() == (TEXT_USAGE, "")
    assert main(["text", "--loud"]) == 1
    assert capsys.readouterr().err == (
        f"BROKEN: text takes no argument '--loud' — fix: run {ENTRY} text with no argument, or {ENTRY} text"
        " --help\n"
        "BROKEN: the feedback tool text could not run — nothing was done; the line above says why\n"
    )


@pytest.mark.parametrize("argv", [["--help", "x"], ["x", "--help"], ["x", "-h", "y"]])
def test_text_prints_its_usage_wherever_help_stands(
    argv: list[str], capsys: pytest.CaptureFixture[str]
) -> None:
    # As tasks, write and check do: a --help among the arguments asks for the usage, and nothing is refused.
    assert main(["text", *argv]) == 0
    assert capsys.readouterr() == (TEXT_USAGE, "")


def test_text_refuses_the_first_argument_it_does_not_take(capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["text", "x", "y"]) == 1
    printed = capsys.readouterr()
    assert printed.out == ""
    assert printed.err.splitlines()[0] == (
        f"BROKEN: text takes no argument 'x' — fix: run {ENTRY} text with no argument, or {ENTRY} text --help"
    )


@pytest.mark.parametrize("argv", [[], ["--help"], ["-h"]])
def test_help_lists_exactly_the_six_tools(argv: list[str], capsys: pytest.CaptureFixture[str]) -> None:
    assert main(argv) == 0
    lines = capsys.readouterr().out.splitlines()
    assert lines[0] == f"usage: {ENTRY} <tool> [--help]"
    listed = [line.split()[0] for line in lines if line.startswith("  ")]
    assert listed == ["text", "counts", "gates", "tasks", "write", "check"]
    assert list(TOOLS) == listed


def test_an_unknown_tool_is_refused_with_exit_1(capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["nosuch"]) == 1
    printed = capsys.readouterr()
    assert printed.out == ""
    assert printed.err == (
        f"BROKEN: feedback has no tool 'nosuch' — fix: run {ENTRY} with one of text, counts, gates, tasks,"
        f" write, check, or {ENTRY} --help\n"
    )


CLOSING = "BROKEN: the feedback tool {} could not run — nothing was done; the line above says why"
UNEXPECTED = (
    "BROKEN: the feedback tool {} stopped on an unexpected {}; its message is not shown, since it can hold a"
    " path of the project — fix: run the tool again; if it fails the same way, write in the section not-read"
    " of the feedback file, in general words, that this tool could not run"
)


@pytest.mark.parametrize(
    ("raised", "kind"),
    [(OSError("…/secret/path"), "OSError"), (RuntimeError("a secret detail"), "RuntimeError")],
)
def test_an_unexpected_exception_is_one_line_with_its_type_alone(
    raised: Exception, kind: str, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    def tool(argv: object) -> int:
        print("before the failure")
        raise raised

    monkeypatch.setitem(TOOLS, "tasks", tool)
    assert main(["tasks", "--limit", "1"]) == 1
    printed = capsys.readouterr()
    assert printed.out == "before the failure\n"
    assert printed.err == f"{UNEXPECTED.format('tasks', kind)}\n{CLOSING.format('tasks')}\n"
    assert "secret" not in printed.out + printed.err and "Traceback" not in printed.err


def test_an_exit_and_an_interrupt_are_not_caught_as_failures(
    capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    def exits(argv: object) -> int:
        raise SystemExit(3)

    def interrupted(argv: object) -> int:
        raise KeyboardInterrupt

    monkeypatch.setitem(TOOLS, "write", exits)
    with pytest.raises(SystemExit):
        main(["write"])
    monkeypatch.setitem(TOOLS, "write", interrupted)
    monkeypatch.setattr(cli, "die_by_interrupt", lambda: 130)  # the real one ends the process by the signal
    assert main(["write"]) == 130
    assert capsys.readouterr() == (
        "",
        "BROKEN: interrupted before the run was done — fix: run it again, and let it finish\n",
    )


def test_git_is_set_to_fetch_nothing_and_take_no_optional_lock_for_the_tool_alone(
    capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.delenv("GIT_NO_LAZY_FETCH", raising=False)
    monkeypatch.setenv("GIT_OPTIONAL_LOCKS", "1")  # a value the caller set stands
    child = "import os; print(os.environ.get('GIT_NO_LAZY_FETCH'), os.environ.get('GIT_OPTIONAL_LOCKS'))"

    def tool(argv: object) -> int:
        done = subprocess.run([sys.executable, "-c", child], capture_output=True, text=True, check=True)
        print(done.stdout, end="")
        return 0

    monkeypatch.setitem(TOOLS, "gates", tool)
    assert main(["gates"]) == 0
    assert capsys.readouterr() == ("1 1\n", "")
    assert "GIT_NO_LAZY_FETCH" not in os.environ and os.environ["GIT_OPTIONAL_LOCKS"] == "1"
    monkeypatch.delenv("GIT_OPTIONAL_LOCKS")
    assert main(["gates"]) == 0
    assert capsys.readouterr() == ("1 0\n", "")
    assert "GIT_OPTIONAL_LOCKS" not in os.environ


def test_a_tool_runs_in_the_entry_scope_and_a_scope_of_its_own_nests(
    capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    inner = replace(dispatcher.IDENTITY, namespace="inner")

    def tool(argv: object) -> int:
        print(messages.c3_git_missing().render())
        with identity.declared(inner):
            print(identity.current().namespace)
        print(identity.current().namespace)
        return 0

    monkeypatch.setitem(TOOLS, "counts", tool)
    assert main(["counts"]) == 0
    assert capsys.readouterr() == (
        "BROKEN: feedback needs git on PATH — fix: install git (https://git-scm.com/downloads)\n"
        "inner\n"
        "feedback\n",
        "",
    )
    with pytest.raises(RuntimeError):  # the scope closes with the tool
        identity.current()


# ---------------------------------------------------------------- the instruction text against the tools

SPAN = re.compile(r"`([^`\n]+)`")
# A plain value for each placeholder the text writes in a command. One the text gains later has none here and
# fails by its own name, so that a value is chosen for it.
STAND_INS = {
    "<start of the period>": "2026-12-01",
    "<the folder>": "transcripts",
    "<the file>": "kit-feedback.md",
    "<name>": "run",
    "<n>": "20",
}


class Taken(Exception):
    """A tool's own parser took the call, so the tool is stopped there and does nothing."""


def _stop_at_the_parsers(monkeypatch: pytest.MonkeyPatch) -> None:
    """Each parser a tool calls stays the real one, with the flags the tool itself gives it, and ends the tool
    with `Taken` where it refuses nothing. `tasks.parse` refuses by the text it returns, the others by an
    exception."""

    def stopping(parser: Callable[..., object]) -> Callable[..., object]:
        def parse(*args: object) -> object:
            answer = parser(*args)
            if isinstance(answer, str):
                return answer
            raise Taken

        return parse

    monkeypatch.setattr(plugins, "parse_flags", stopping(plugins.parse_flags))  # counts and gates
    monkeypatch.setattr(tasks, "parse", stopping(tasks.parse))
    monkeypatch.setattr(sheet, "flags", stopping(sheet.flags))  # write and check


def _words(command: str) -> list[str]:
    """The words of a command of the text, each placeholder one word: its plain value."""
    return [STAND_INS[word] if word.startswith("<") else word for word in re.findall(r"<[^>]*>|\S+", command)]


def _calls(span: str) -> list[str]:
    """The commands of a code span that starts with `feedback `, one per side of a pipe; none for another."""
    return [side.strip() for side in span.split("|")] if span.startswith("feedback ") else []


def _assert_taken(argv: list[str], said: str, capsys: pytest.CaptureFixture[str]) -> None:
    try:
        TOOLS[argv[0]](argv[1:])
    except Taken:
        return
    pytest.fail(f"the text says `{said}`, which {argv[0]} does not take: {capsys.readouterr().err}")


def test_every_command_the_text_names_is_one_its_tool_takes(
    capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    """The text tells a session which commands to run, so a flag renamed in a tool, or written wrong in the
    text, would stop that session. Each command goes to the tool's own parser, not to its usage text, and
    each side of a pipe is a command of its own."""
    _stop_at_the_parsers(monkeypatch)
    with_flags = set()
    piped = []
    for span in SPAN.findall(texts.TEXT):
        if "|" in span and _calls(span):
            left, right = (_words(call) for call in _calls(span))
            piped.append((left[1], right[1], right[right.index("--section") + 1]))
    for command in (call for span in SPAN.findall(texts.TEXT) for call in _calls(span)):
        entry, tool, *arguments = _words(command)
        assert entry == "feedback", command
        assert tool in TOOLS, command
        if arguments:  # a name alone, such as `feedback write`, speaks of the tool and is no call
            _assert_taken([tool, *arguments], command, capsys)
            with_flags.add(tool)
    assert with_flags == {"counts", "gates", "tasks", "write", "check"}  # each tool but `text` is called
    # Each output goes by one run to the section of its own tool's name.
    assert piped == [("counts", "write", "counts"), ("gates", "write", "gates")]


def test_every_flag_the_text_names_alone_is_one_a_tool_of_its_line_takes(
    capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    """A flag in a code span of its own belongs to the one tool that its line names."""
    _stop_at_the_parsers(monkeypatch)
    alone = []
    for line in texts.TEXT.splitlines():
        spans = SPAN.findall(line)
        for span in spans:
            if not span.startswith("--"):
                continue
            called = {call.split()[1] for s in spans for call in _calls(s)}
            assert len(called) == 1, line
            words = _words(span)
            _assert_taken([*called, *words, *(["a-value"] if len(words) == 1 else [])], span, capsys)
            alone.append(words[0])
    assert alone == ["--transcripts", "--limit"]


def test_the_text_asks_for_each_of_the_nine_sections_and_no_other() -> None:
    asked = re.findall(r"section `([^`]+)`", texts.TEXT)
    asked += re.findall(r"^- \*\*`([^`]+)`\.\*\*", texts.TEXT, re.MULTILINE)  # the three sections of step 5
    assert set(asked) == {str(section) for section in texts.Section}


def test_the_numbers_the_text_states_are_the_tools_own() -> None:
    """The numbers held are the two limits of `tasks` and the length of the commit id it shows, no other."""
    limits = re.findall(r"at most (\d+) tasks, unless `--limit <n>` asks for more, up to (\d+)\.", texts.TEXT)
    assert limits == [(str(tasks.DEFAULT_LIMIT), str(tasks.MOST))]
    shown = re.findall(r"the first (\d+) characters of the task's commit id", texts.TEXT)
    assert shown == [str(tasks.ID_SHOWN)]


def test_the_word_the_text_gives_for_a_failed_tool_is_the_one_a_failure_line_starts_with(
    capsys: pytest.CaptureFixture[str],
) -> None:
    """A pipe hides a failed tool's exit code, so this word on the error output is the session's one sign."""
    word = str(texts.Withheld.BROKEN)
    assert f"A line there that starts with `{word}` means that the tool failed" in texts.TEXT
    for tool in ("counts", "gates"):
        assert main([tool, "--nosuch"]) == 1
        printed = capsys.readouterr()
        assert printed.out == ""
        assert [line.split(":")[0] for line in printed.err.splitlines()] == [word, word], printed.err


def test_what_the_text_says_of_the_keys_and_of_the_reader_line_is_so() -> None:
    """The ending it quotes is the shared line's own, and each file it sends the session to explains the
    keys: one `effect_rules.py` in every module's plugin, the `messages.py` beside it, where most message
    keys start a function's name, and the shared package's `effect.py`."""
    spans = SPAN.findall(texts.TEXT)
    (ending,) = [span for span in spans if "--reader" in span]
    assert messages.u2_not_judged("W7", 50).endswith(f" {ending}")
    assert {"effect_rules.py", "messages.py", "effect.py", "B1", "B6"} <= set(spans)
    plugins_here = sorted((SHARED.parent / "modules").glob("const-*/plugin"))
    assert plugins_here
    for plugin in plugins_here:
        (rules,) = plugin.glob("scripts/*/effect_rules.py")
        assert re.search(r"\bW1\b", rules.read_text(encoding="utf-8")), plugin
        said = (rules.parent / "messages.py").read_text(encoding="utf-8")
        assert re.search(r"^def [a-z]\d+_\w+\(", said, re.MULTILINE), plugin  # as `l2_` for the key L2
    explained = (PACKAGE.parent / "effect.py").read_text(encoding="utf-8")
    assert [way.value for way in effect.Way] == re.findall(
        r'^    (B\d) = "B\d"  # \w', explained, re.MULTILINE
    )
    (command,) = [span for span in spans if span.startswith("python3 -c ")]
    code = shlex.split(command)[2]
    done = subprocess.run(
        [sys.executable, "-c", code], capture_output=True, text=True, cwd=SHARED, check=True
    )
    assert (Path(done.stdout.strip()) / "effect.py").samefile(PACKAGE.parent / "effect.py")


def test_the_git_call_of_the_text_tells_a_worktree_from_the_main_folder(tmp_path: Path) -> None:
    """The text says that its call prints one path twice in the main folder and two paths in a worktree. A
    folder inside each is asked too, since git without `--path-format` prints two forms of one path there."""
    env = {name: value for name, value in os.environ.items() if not name.startswith("GIT_")}
    env |= {"GIT_CONFIG_NOSYSTEM": "1", "GIT_CONFIG_GLOBAL": os.devnull}

    def git(folder: Path, *args: str) -> list[str]:
        call = ["git", "-c", "maintenance.auto=false", *args]
        done = subprocess.run(call, cwd=folder, env=env, capture_output=True, text=True, check=True)
        return done.stdout.splitlines()

    (command,) = [span for span in SPAN.findall(texts.TEXT) if "--git-common-dir" in span]
    program, *asked = shlex.split(command)
    assert program == "git"
    main_folder, worktree = tmp_path / "main", tmp_path / "beside"
    main_folder.mkdir()
    git(main_folder, "init", "-q", "-b", "main")
    person = ["-c", "user.name=fixture", "-c", "user.email=fixture@example.invalid"]
    git(main_folder, *person, "commit", "-q", "--allow-empty", "-m", "start")
    git(main_folder, "worktree", "add", "-q", str(worktree))
    for top, different in ((main_folder, 1), (worktree, 2)):
        (top / "inside").mkdir()
        for folder in (top, top / "inside"):
            printed = git(folder, *asked)
            assert (len(printed), len(set(printed))) == (2, different), folder


def test_every_text_is_written_and_names_no_home() -> None:
    found = _texts()
    keys = {name.split("_")[0] for name, _ in found}
    assert keys >= {f"k{n}" for n in (1, 2, 3, 10, 11, 12, *range(20, 24), *range(30, 33), *range(40, 44))}
    assert keys >= {f"k{n}" for n in (*range(50, 58), *range(60, 64))}
    for name, function in found:
        key = name.split("_")[0].upper()
        assert (function.__doc__ or "").startswith(f"{key}. "), name
        text = function(**_arguments(function))
        assert text.strip(), name
        assert HOME.search(text) is None, name
        assert "some-marketplace" not in text, name
    assert HOME.search(texts.TEXT) is None


def test_the_write_refusal_lists_the_nine_sections() -> None:
    assert texts.k52_unknown_section("notes").splitlines()[-1] == (
        "  fix: run write again with --section set to one of run, setup, counts, gates, tasks, friction,"
        " worked, answers, not-read"
    )


def test_the_entry_runs_as_a_module() -> None:
    env = dict(os.environ)
    env["PYTHONPATH"] = str(SHARED)
    done = subprocess.run(
        [sys.executable, "-m", "constitution_layer_kit.feedback", "text"],
        capture_output=True,
        text=True,
        env=env,
        cwd=SHARED,
        timeout=60,
        check=False,
    )
    assert done.returncode == 0, done.stderr
    assert done.stdout == VERSION_LINE + "\n" + (PACKAGE / "text.md").read_text(encoding="utf-8")
