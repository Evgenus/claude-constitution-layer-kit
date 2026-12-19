"""The feedback tool ``check``: no false alarm on the tools' own output, every kind of hit caught as a whole
word in any letter case, the lines ``write`` makes never searched, and its could-not-run lines. Run from the
kit's top folder with the source first on the path, never the installed package:
``PYTHONPATH=shared python3 -m pytest shared/tests -W error``."""

from __future__ import annotations

import inspect
import io
import os
import subprocess
import sys
from collections.abc import Callable
from enum import StrEnum
from pathlib import Path

import pytest
from constitution_layer_kit.feedback import check, texts
from constitution_layer_kit.feedback.__main__ import main

# Typed by hand, as the texts below are: an expectation built by a text's own function hides its defect.
ENTRY = "python3 -m constitution_layer_kit.feedback"
K3 = "BROKEN: the feedback tool check could not run — nothing was done; the line above says why\n"
WHY = (
    "  why: the feedback file carries the kit's words alone, since the project's details are confidential\n"
    "  fix: rewrite that section in general words with write, then run check again\n"
)
REPOSITORY_VARIABLES = ("GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE", "GIT_COMMON_DIR", "GIT_PREFIX")
AUTHOR = ("-c", "user.name=Ada Lovelace", "-c", "user.email=lovelace@example.org")
FILE = str(Path("private", "feedback.md"))


@pytest.fixture(autouse=True)
def isolated(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Git as on a bare machine: no global or system configuration, no repository named by the environment."""
    home = tmp_path / "home"
    home.mkdir()
    monkeypatch.setenv("HOME", str(home))
    monkeypatch.setenv("XDG_CONFIG_HOME", str(home))
    monkeypatch.setenv("GIT_CONFIG_NOSYSTEM", "1")
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", os.devnull)
    for name in REPOSITORY_VARIABLES:
        monkeypatch.delenv(name, raising=False)


def git(root: Path, *args: str) -> None:
    subprocess.run(["git", *args], cwd=root, check=True, capture_output=True)


def make_repository(root: Path, folders: tuple[str, ...], branches: tuple[str, ...]) -> Path:
    """A repository at `root` that ignores the folder `private`, with a file in each of `folders`, a commit
    by Ada Lovelace, the branches named, and two remotes."""
    root.mkdir()
    git(root, "init", "-q", "-b", "main")
    (root / ".gitignore").write_text("private/\n", encoding="utf-8")
    (root / "private").mkdir()
    for folder in folders:
        (root / folder).mkdir()
        (root / folder / "list.txt").write_text("a list\n", encoding="utf-8")
    git(root, "add", "-A")
    git(root, *AUTHOR, "commit", "-qm", "start")
    for branch in branches:
        git(root, "branch", branch)
    git(root, "remote", "add", "origin", "https://forge.example.org/quillwork/orchard.git")
    git(root, "remote", "add", "mirrorhost", "git@mirror.example.net:quillwork/orchard.git")
    return root


@pytest.fixture
def repo(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    root = make_repository(
        tmp_path / "orchard", ("pantry", "docs"), ("feature/lantern-room", "work/const-trial")
    )
    monkeypatch.chdir(root)
    return root


def write_section(monkeypatch: pytest.MonkeyPatch, section: str, text: str, file: str = FILE) -> None:
    monkeypatch.setattr(sys, "stdin", io.TextIOWrapper(io.BytesIO(text.encode("utf-8")), encoding="utf-8"))
    assert main(["write", "--file", file, "--section", section]) == 0


def checked(capsys: pytest.CaptureFixture[str], file: str = FILE) -> tuple[int, str, str]:
    capsys.readouterr()
    code = main(["check", "--file", file])
    printed = capsys.readouterr()
    return code, printed.out, printed.err


def snapshot(folder: Path) -> dict[str, bytes]:
    return {
        str(path.relative_to(folder)): path.read_bytes()
        for path in sorted(folder.rglob("*"))
        if path.is_file()
    }


# ---------------------------------------------------------------- the red-then-green fixture (law 7)


def test_red_then_green_a_branch_name_in_a_section(
    repo: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """Red: a branch name of the repository in one section is a hit. Green: that section written again in
    general words."""
    write_section(monkeypatch, "friction", "the work on lantern-room was slow\n")
    assert checked(capsys) == (
        2,
        f"RED: line 17: branch name 'lantern-room'\n{WHY}check: 1 hit(s); the file is not ready to send\n",
        "",
    )
    write_section(monkeypatch, "friction", "the work on one branch was slow\n")
    assert checked(capsys) == (
        0,
        f"GREEN: check found no project word and nothing shaped like a path, an address or a link in"
        f" {FILE}\n",
        "",
    )


# ---------------------------------------------------------------- no false alarm on the tools' own output

PLUGIN = "const-example@some-market"
SCRIPT = "check-example.sh"
SAMPLES: dict[str, object] = {
    "reports": 3,
    "enabled": 5,
    "plugin": PLUGIN,
    "n": 4,
    "code": 2,
    "checks": 6,
    "plugins": 5,
    "script": SCRIPT,
    "red": 1,
    "note": 2,
    "broken": 0,
    "other": 7,
    "seconds": 300,
    "prefix": "const-",
    "unnamed": 2,
    "unstarted": 1,
}


def tool_line(function: Callable[..., str]) -> str:
    """A text of another tool with sample values by parameter name, so that a change of its signature
    adapts here. Seen: k20(reports, enabled, prefix), k21(plugin, n, kind), k22(plugin, code),
    k30(checks, plugins, enabled, prefix), k31(plugin, script, code, red, note, broken, other),
    k32(plugin, script, seconds)."""
    arguments: dict[str, object] = {}
    for name, parameter in inspect.signature(function).parameters.items():
        hint = parameter.annotation
        enum = getattr(texts, hint, None) if isinstance(hint, str) else hint
        arguments[name] = (
            next(iter(enum)) if isinstance(enum, type) and issubclass(enum, StrEnum) else SAMPLES[name]
        )
    return function(**arguments)


def test_no_false_alarm_on_the_output_of_the_other_tools(
    repo: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    counts = [tool_line(texts.k20_counts_headline), tool_line(texts.k22_report_failed)]
    counts += [texts.k21_withheld(PLUGIN, 4, kind) for kind in texts.Withheld]
    gate_texts: list[Callable[..., str]] = [texts.k30_gates_headline, texts.k31_check, texts.k32_timed_out]
    gates = [tool_line(function) for function in gate_texts]
    write_section(monkeypatch, "counts", "\n".join(counts))
    write_section(monkeypatch, "gates", "\n".join(gates))
    write_section(
        monkeypatch, "tasks", "T1: a rename across several files; done after rework\nT2: abandoned\n"
    )
    write_section(
        monkeypatch,
        "setup",
        "const-referencing 0.1.13, const-task-close; Claude Code 2.1.300; constitution.yaml sets"
        " const-language.severity to warning; the docs and tests of the work were the main part",
    )
    write_section(
        monkeypatch, "friction", "## tasks\n# Feedback on the constitution kit\nK61 and C12.16, R7\n"
    )
    code, out, err = checked(capsys)
    assert (code, err) == (0, ""), out
    assert out.startswith("GREEN: ")


# ---------------------------------------------------------------- the lines write makes are never searched


def test_the_lines_write_makes_are_skipped_and_a_body_is_searched(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """A repository whose top-level folder and branches are named like the frame's words: a fresh file has no
    hit, since no line write makes is searched; the same words in a body are hits. The stop list is emptied,
    since it holds the section names, which would hide the body's hits too; `tools` stands in the version
    line and on no list, so it shows the skip with the list as it ships."""
    root = make_repository(tmp_path / "frame", ("tasks",), ("setup", "tools", "Feedback"))
    monkeypatch.chdir(root)
    monkeypatch.setattr(check, "STOP", frozenset())
    write_section(monkeypatch, "run", "")
    assert checked(capsys)[0] == 0
    write_section(monkeypatch, "run", "tasks, setup and tools; Feedback")
    code, out, _ = checked(capsys)
    assert code == 2
    assert [line for line in out.splitlines() if line.startswith("RED: ")] == [
        "RED: line 7: top-level name 'tasks'",
        "RED: line 7: branch name 'setup'",
        "RED: line 7: branch name 'tools'",
        "RED: line 7: branch name 'Feedback'",
    ]
    monkeypatch.undo()
    monkeypatch.chdir(root)
    write_section(monkeypatch, "run", "")
    assert checked(capsys)[0] == 0
    write_section(monkeypatch, "run", "the tools ran")
    assert checked(capsys)[1].startswith("RED: line 7: branch name 'tools'\n")


# ---------------------------------------------------------------- every kind is caught


@pytest.mark.parametrize(
    ("kind", "word", "other_case", "longer"),
    [
        (texts.Hit.REPOSITORY, "orchard", "ORCHARD", "orchards"),
        (texts.Hit.TOP_LEVEL, "pantry", "Pantry", "pantryman"),
        (texts.Hit.REMOTE, "quillwork", "QuillWork", "quillworks"),
        (texts.Hit.REMOTE, "mirrorhost", "MirrorHost", "mirrorhosts"),
        (texts.Hit.REMOTE, "forge.example.org", "Forge.Example.ORG", "forge.example.org-x"),
        (texts.Hit.BRANCH, "lantern-room", "Lantern-Room", "the-lantern-room"),
        (texts.Hit.AUTHOR, "Lovelace", "LOVELACE", "Lovelaces"),
        (texts.Hit.AUTHOR, "Ada Lovelace", "ada lovelace", "Ada Lovelace_x"),
        (texts.Hit.LINK, "https://example.net/x", "HTTPS://EXAMPLE.NET", "awww.example.net"),
        (texts.Hit.LINK, "www.example.net", "WWW.Example.net", "xwww.example.net"),
        (texts.Hit.ADDRESS, "someone@example.net", "SOMEONE@EXAMPLE.NET", "someone@example"),
        (texts.Hit.PATH, "~/notes", "~/NOTES", "notes/"),
        (texts.Hit.PATH, "src/app", "SRC/APP", "src/"),
        (texts.Hit.PATH, "../up", "../UP", ".."),
    ],
)
def test_every_kind_is_caught_in_any_case_and_not_inside_a_longer_word(
    kind: texts.Hit,
    word: str,
    other_case: str,
    longer: str,
    repo: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    for written, line in ((word, 7), (f"(`{other_case}`).", 8)):
        write_section(monkeypatch, "run", f"first line\n{written}" if line == 8 else f"said {written} here")
        code, out, _ = checked(capsys)
        assert code == 2
        assert f"RED: line {line}: {kind} '" in out, out
    write_section(monkeypatch, "run", f"said {longer} here")
    code, out, _ = checked(capsys)
    assert f": {kind} '" not in out, out


def test_a_hit_line_names_the_word_as_the_file_has_it(
    repo: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    write_section(monkeypatch, "worked", "ORCHARD helped; mail someone@example.net, see https://example.net")
    code, out, err = checked(capsys)
    assert (code, err) == (2, "")
    assert out == (
        f"RED: line 19: repository name 'ORCHARD'\n{WHY}"
        f"RED: line 19: remote 'ORCHARD'\n{WHY}"
        f"RED: line 19: address 'someone@example.net'\n{WHY}"
        f"RED: line 19: link 'https://example.net'\n{WHY}"
        "check: 4 hit(s); the file is not ready to send\n"
    )


def test_the_stop_list_and_the_kit_prefix_are_not_hits(
    repo: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """The repository has a folder `docs`, branches under `feature` and `work`, a branch `const-trial`, and a
    remote `origin`: none is a hit."""
    write_section(monkeypatch, "answers", "docs, feature, work, const-trial, origin, main, HEAD, Ada, ada")
    assert checked(capsys)[0] == 0


def test_the_history_read_is_capped(
    repo: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    later = {
        **os.environ,
        "GIT_AUTHOR_DATE": "2099-01-01T00:00:00",
        "GIT_COMMITTER_DATE": "2099-01-01T00:00:00",
    }
    subprocess.run(
        ["git", "-c", "user.name=Grace Hopper", "-c", "user.email=hopper@example.org", "commit", "-qm", "x"]
        + ["--allow-empty"],
        cwd=repo,
        env=later,
        check=True,
        capture_output=True,
    )
    write_section(monkeypatch, "answers", "Lovelace and Hopper")
    assert [line.split("'")[1] for line in checked(capsys)[1].splitlines() if line.startswith("RED")] == [
        "Lovelace",
        "Hopper",
    ]
    monkeypatch.setattr(check, "HISTORY", 1)
    assert [line.split("'")[1] for line in checked(capsys)[1].splitlines() if line.startswith("RED")] == [
        "Hopper"
    ]


def test_check_writes_nothing(
    repo: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    write_section(monkeypatch, "run", "the orchard")
    before = snapshot(repo)
    assert checked(capsys)[0] == 2
    assert checked(capsys)[0] == 2
    assert snapshot(repo) == before


# ---------------------------------------------------------------- could not run: exit 1


def test_a_missing_file_or_a_folder(repo: Path, capsys: pytest.CaptureFixture[str]) -> None:
    for path in (str(Path("private", "none.md")), "private"):
        assert checked(capsys, path) == (
            1,
            "",
            f"BROKEN: check: {path} is no file — fix: name the feedback file that write made, with"
            f" --file\n{K3}",
        )


def test_a_file_write_did_not_make(repo: Path, capsys: pytest.CaptureFixture[str]) -> None:
    (repo / FILE).write_text("# Notes\n\nthe orchard\n", encoding="utf-8")
    assert checked(capsys) == (
        1,
        "",
        f"BROKEN: check: {FILE} is not a feedback file that write made — fix: name with --file the file that"
        f" write made, or make it with write first\n{K3}",
    )


def test_a_folder_in_no_repository(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    folder = tmp_path / "plain"
    folder.mkdir()
    monkeypatch.chdir(folder)
    write_section(monkeypatch, "run", "x", "feedback.md")
    assert checked(capsys, "feedback.md") == (
        1,
        "",
        "BROKEN: check: the current folder is in no git repository, so the project's words cannot be read —"
        f" fix: run check from the top folder of the project's clone\n{K3}",
    )


def test_git_that_does_not_answer(
    repo: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    write_section(monkeypatch, "run", "x")
    (repo / ".git" / "refs" / "heads" / "broken").write_text("12" * 20 + "\n", encoding="utf-8")
    code, out, err = checked(capsys)
    assert (code, out) == (1, "")
    assert err.startswith("BROKEN: check: git log --all -n 5000 --format=%an%x00%ae%x00")
    assert err.endswith(
        " failed: fatal: bad object refs/heads/broken — fix: run that call in this folder, repair what its"
        f" message names, then run check again\n{K3}"
    )


@pytest.mark.parametrize(
    ("argv", "detail"),
    [
        (["check"], "the following arguments are required: --file"),
        (["check", "--file", FILE, "--section", "run"], "unrecognized arguments: --section run"),
        (["check", "--file"], "argument --file: expected one argument"),
    ],
)
def test_a_call_check_cannot_use(
    argv: list[str], detail: str, repo: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert main(argv) == 1
    assert capsys.readouterr().err == (
        f"BROKEN: check could not run: {detail} — fix: run {ENTRY} check --file <path>, or {ENTRY} check"
        f" --help\n{K3}"
    )


@pytest.mark.parametrize("flag", ["--help", "-h"])
def test_help_prints_the_usage(flag: str, capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["check", flag]) == 0
    out = capsys.readouterr().out
    assert out.startswith(
        f"usage: {ENTRY} check --file <path> [--help]\n  searches the feedback file that write"
    )
    assert out.endswith("it changes nothing, and it cannot catch a secret told in other words\n")
