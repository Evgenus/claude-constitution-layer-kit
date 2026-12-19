"""The feedback tools' entry and the tool ``text``: the dispatcher, the instruction text, and every text the
tools print. Run from the kit's top folder with the source first on the path, never the installed package:
``PYTHONPATH=shared python3 -m pytest shared/tests -W error``."""

from __future__ import annotations

import inspect
import os
import re
import subprocess
import sys
from collections.abc import Callable
from enum import StrEnum
from pathlib import Path

import pytest
from constitution_layer_kit import __version__
from constitution_layer_kit.feedback import texts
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
    # As the other five tools do: a --help among the arguments asks for the usage, and nothing is refused.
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
