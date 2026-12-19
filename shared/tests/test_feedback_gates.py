"""The tool ``gates``: every check of each enabled plugin, started with --scan, shown by its exit code and its
counts of lines alone, never a line it printed. Run from the kit's top folder with the source first on the
path, never the installed package: ``PYTHONPATH=shared python3 -m pytest shared/tests -W error``.

Every expected line is typed by hand: an expectation built by a text's own function hides its defect."""

from __future__ import annotations

import json
import os
import shlex
import subprocess
import sys
from collections.abc import Sequence
from pathlib import Path

import pytest
from constitution_layer_kit.feedback.__main__ import main
from constitution_layer_kit.testing.harness import fake_program

SHARED = Path(__file__).resolve().parent.parent  # the folder that holds the package's source
ENTRY = "python3 -m constitution_layer_kit.feedback"
REAL_RUN = subprocess.run
MARKERS = [f"ZQ{n:02d}" for n in range(1, 12)]


def fake_claude(folder: Path, body: str) -> dict[str, str]:
    """The environment that puts a fake `claude` first on PATH, as the shared items' own does: CI has none."""
    where = folder / "fake-bin"
    where.mkdir()
    fake_program(where / "claude", body)
    return {"PATH": where.as_posix() + os.pathsep + os.environ.get("PATH", "")}


def _check(scripts: Path, name: str, lines: Sequence[str], code: int, log: Path) -> None:
    """A fake check: it logs its name, its arguments, its folder and its data directory, prints `lines`,
    the last one on standard error, and exits `code`."""
    scripts.mkdir(parents=True, exist_ok=True)
    said = scripts / f"{name}.said"
    said.write_text("".join(line + "\n" for line in lines[:-1]), encoding="utf-8")
    (scripts / name).write_text(
        f'printf "%s|%s|%s|%s\\n" {shlex.quote(name)} "$*" "$(pwd -P)" "$CLAUDE_PLUGIN_DATA"'
        f" >> {shlex.quote(str(log))}\n"
        f"cat {shlex.quote(str(said))}\n"
        f"printf '%s\\n' {shlex.quote(lines[-1])} >&2\n"
        f"exit {code}\n",
        encoding="utf-8",
    )


def _project(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> tuple[Path, Path, Path]:
    """A project with three enabled plugins: one with two checks and files that are no check, one with one
    check, one with no scripts folder. Returns the project, the checks' log and the plugins' folder."""
    top = tmp_path / "project"
    top.mkdir()
    REAL_RUN(["git", "init", "-q", str(top)], check=True)
    top = top.resolve()
    (top / "below").mkdir()
    log, folder = tmp_path / "checks.log", tmp_path / "plugins"
    first, second, bare = folder / "first", folder / "second", folder / "bare"
    bare.mkdir(parents=True)
    _check(
        first / "scripts",
        "check-zeta.sh",
        [
            "RED: docs/ZQ01.md: the envelope names no type",
            "  why: ZQ02 a governed document says what it is",
            "RED docs/ZQ03.md",
            "",
            "note: ZQ04 two files were skipped",
            "  fix: ZQ05",
            "count: 9 file(s) checked ZQ06",
        ],
        2,
        log,
    )
    _check(first / "scripts", "check-alpha.sh", ["all clean ZQ07", "GREEN ZQ08"], 0, log)
    (first / "scripts" / "effect-report.sh").write_text("exit 9\n", encoding="utf-8")
    (first / "scripts" / "check-folder.sh").mkdir()
    _check(
        second / "scripts",
        "check-mid.sh",
        ["BROKEN: ZQ09 the dials file", "  BROKEN ZQ10", "BROKEN ZQ11"],
        1,
        log,
    )
    roots = [("const-first@m", first), ("const-second@m", second), ("const-bare@m", bare)]
    listed = [{"id": i, "enabled": True, "installPath": str(r), "projectPath": str(top)} for i, r in roots]
    body = (
        f'[ "$1 $2 $3" = "plugin list --json" ] || exit 1\nprintf "%s\\n" {shlex.quote(json.dumps(listed))}\n'
    )
    monkeypatch.setenv("PATH", fake_claude(tmp_path, body)["PATH"])
    monkeypatch.chdir(top / "below")
    return top, log, folder


def test_gates_prints_each_check_by_its_counts_and_no_line_of_it(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    top, log, _ = _project(tmp_path, monkeypatch)
    assert main(["gates"]) == 0
    printed = capsys.readouterr()
    assert printed.err == ""
    assert printed.out.splitlines() == [
        "GATES: 3 check(s) of 3 enabled plugin(s), each run with --scan; no finding is shown",
        "const-first check-alpha.sh: exit 0; lines: RED 0, note 0, BROKEN 0, other 2",
        "const-first check-zeta.sh: exit 2; lines: RED 2, note 1, BROKEN 0, other 3",
        "const-second check-mid.sh: exit 1; lines: RED 0, note 0, BROKEN 3, other 0",
    ]
    for marker in MARKERS:
        assert marker not in printed.out, marker
    runs = [line.split("|") for line in log.read_text(encoding="utf-8").splitlines()]
    assert [(name, argv, where) for name, argv, where, _ in runs] == [
        ("check-alpha.sh", "--scan", str(top)),
        ("check-zeta.sh", "--scan", str(top)),
        ("check-mid.sh", "--scan", str(top)),
    ]
    data = [Path(folder) for *_, folder in runs]
    assert len(set(data)) == 3
    for folder in data:
        assert folder.is_absolute(), folder
        assert not folder.exists(), folder  # made for the run and removed after it
        assert top not in folder.resolve().parents


def test_a_check_that_runs_out_of_time_is_said(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    _project(tmp_path, monkeypatch)
    seen: list[float] = []

    def run(argv: Sequence[str], **kwargs: object) -> subprocess.CompletedProcess[bytes]:
        if argv[0] == "sh":
            seen.append(float(str(kwargs["timeout"])))
            raise subprocess.TimeoutExpired(argv, 300.0, output=b"RED: ZQ01 cut\n")
        return REAL_RUN(argv, **kwargs)  # type: ignore[call-overload, no-any-return]

    monkeypatch.setattr(subprocess, "run", run)  # the one the runner of the tools starts every script by
    assert main(["gates"]) == 0
    out = capsys.readouterr().out
    assert out.splitlines() == [
        "GATES: 3 check(s) of 3 enabled plugin(s), each run with --scan; no finding is shown",
        "const-first check-alpha.sh: no answer within 300 seconds; it was stopped, and counts as exit 1",
        "const-first check-zeta.sh: no answer within 300 seconds; it was stopped, and counts as exit 1",
        "const-second check-mid.sh: no answer within 300 seconds; it was stopped, and counts as exit 1",
    ]
    assert seen == [300.0, 300.0, 300.0]
    assert "ZQ01" not in out


@pytest.mark.skipif(os.geteuid() == 0, reason="root reads a folder its mode forbids")
def test_a_scripts_folder_nobody_can_read_is_said_never_passed_over(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    _, log, folder = _project(tmp_path, monkeypatch)
    shut = folder / "second" / "scripts"
    shut.chmod(0)
    try:
        assert main(["gates"]) == 0
    finally:
        shut.chmod(0o755)
    assert capsys.readouterr().out.splitlines() == [
        "GATES: 2 check(s) of 3 enabled plugin(s), each run with --scan; no finding is shown",
        "note: the scripts folder of const-second cannot be read (Permission denied); its checks were not"
        " run",
        "const-first check-alpha.sh: exit 0; lines: RED 0, note 0, BROKEN 0, other 2",
        "const-first check-zeta.sh: exit 2; lines: RED 2, note 1, BROKEN 0, other 3",
    ]
    assert len(log.read_text(encoding="utf-8").splitlines()) == 2


def test_a_plugin_list_that_cannot_be_read_is_a_could_not_run(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setenv("PATH", fake_claude(tmp_path, "printf 'not json\\n'\n")["PATH"])
    monkeypatch.chdir(tmp_path)
    assert main(["gates"]) == 1
    printed = capsys.readouterr()
    assert printed.out == ""
    assert printed.err == (
        "BROKEN: gates: the plugin list could not be read: exit 0, no JSON list — fix: install Claude Code"
        " with claude on PATH, then run claude plugin list --json in this project and read why it fails\n"
        "BROKEN: the feedback tool gates could not run — nothing was done; the line above says why\n"
    )


@pytest.mark.parametrize(
    ("argv", "refused"), [(["--scan"], "--scan"), (["--help", "x"], "x"), (["-h", "-h"], "-h")]
)
def test_an_argument_gates_does_not_take_is_a_could_not_run_never_exit_2(
    argv: list[str], refused: str, capsys: pytest.CaptureFixture[str]
) -> None:
    assert main(["gates", *argv]) == 1
    printed = capsys.readouterr()
    assert printed.out == ""
    assert printed.err.splitlines() == [
        f"BROKEN: gates takes no argument '{refused}' — fix: run {ENTRY} gates with no argument, or {ENTRY}"
        " gates --help",
        "BROKEN: the feedback tool gates could not run — nothing was done; the line above says why",
    ]


@pytest.mark.parametrize("flag", ["--help", "-h"])
def test_gates_help(flag: str, capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["gates", flag]) == 0
    assert capsys.readouterr().out.splitlines() == [
        f"usage: {ENTRY} gates [--help]",
        "  starts every check-*.sh of each enabled plugin with --scan in the repository's top folder, and"
        " prints per check its exit code and the count of its lines by their first word, never a line",
    ]


def test_gates_runs_through_the_entry_as_a_module(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    top, _, _ = _project(tmp_path, monkeypatch)
    done = REAL_RUN(
        [sys.executable, "-m", "constitution_layer_kit.feedback", "gates"],
        capture_output=True,
        text=True,
        env={**os.environ, "PYTHONPATH": str(SHARED)},
        cwd=top,
        timeout=120,
        check=False,
    )
    assert done.returncode == 0, done.stderr
    assert (
        done.stdout.splitlines()[3]
        == "const-second check-mid.sh: exit 1; lines: RED 0, note 0, BROKEN 3, other 0"
    )
    for marker in MARKERS:
        assert marker not in done.stdout + done.stderr, marker
