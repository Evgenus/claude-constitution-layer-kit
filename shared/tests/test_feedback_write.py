"""The feedback tool ``write``: its refusals, its could-not-run lines, the file it makes, and the property
that every section reads back as it was last written while the other eight stay as they were. Run from the
kit's top folder with the source first on the path, never the installed package:
``PYTHONPATH=shared python3 -m pytest shared/tests -W error``."""

from __future__ import annotations

import io
import os
import random
import re
import subprocess
import sys
from collections.abc import Iterator
from pathlib import Path

import pytest
from constitution_layer_kit import __version__
from constitution_layer_kit.feedback import sheet
from constitution_layer_kit.feedback.__main__ import main

SHARED = Path(__file__).resolve().parent.parent  # the folder that holds the package's source
# Typed by hand, as the texts below are: an expectation built by a text's own function hides its defect.
ENTRY = "python3 -m constitution_layer_kit.feedback"
NAMES = ("run", "setup", "counts", "gates", "tasks", "friction", "worked", "answers", "not-read")
TITLE = "# Feedback on the constitution kit"
MADE_BY = f"Made by the feedback tools of constitution-layer-kit {__version__}."
K3 = "BROKEN: the feedback tool write could not run — nothing was done; the line above says why\n"
FIX59 = (
    f" — fix: run {ENTRY} write --file <path> --section <name> with the section's text on standard input,"
    " naming a file in a folder that exists and that you may write, since write makes no folder\n"
)
REPOSITORY_VARIABLES = ("GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE", "GIT_COMMON_DIR", "GIT_PREFIX")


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


@pytest.fixture
def repo(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """A repository that ignores the folder `private`, the current folder of the test."""
    root = tmp_path / "orchard"
    root.mkdir()
    git(root, "init", "-q", "-b", "main")
    (root / ".gitignore").write_text("private/\n", encoding="utf-8")
    (root / "private").mkdir()
    git(root, "add", "-A")
    git(root, "-c", "user.name=fixture", "-c", "user.email=fixture@example.invalid", "commit", "-qm", "start")
    monkeypatch.chdir(root)
    return root


def run(monkeypatch: pytest.MonkeyPatch, argv: list[str], text: bytes = b"") -> int:
    monkeypatch.setattr(sys, "stdin", io.TextIOWrapper(io.BytesIO(text), encoding="utf-8"))
    return main(argv)


def written(monkeypatch: pytest.MonkeyPatch, file: Path | str, section: str, text: str | bytes) -> int:
    data = text.encode("utf-8") if isinstance(text, str) else text
    return run(monkeypatch, ["write", "--file", str(file), "--section", section], data)


def files_under(folder: Path) -> dict[str, bytes]:
    return {
        str(path.relative_to(folder)): path.read_bytes()
        for path in sorted(folder.rglob("*"))
        if path.is_file() and not path.is_symlink()
    }


# ---------------------------------------------------------------- a reader of the test's own


def read_sections(content: str) -> dict[str, str]:
    """Each body of a feedback file, read by the format's own words and not by the tool's code."""
    lines = content.split("\n")
    assert lines[0] == TITLE
    at = [lines.index(f"## {name}") for name in NAMES]
    assert at == sorted(at)
    bodies: dict[str, str] = {}
    for n, name in enumerate(NAMES):
        chunk = lines[at[n] + 1 : at[n + 1] if n + 1 < len(NAMES) else len(lines)]
        assert chunk[0] == "", name  # a blank line under every heading
        chunk = chunk[1:]
        while chunk and chunk[-1] == "":
            chunk.pop()
        bodies[name] = "\n".join(unescaped(line) for line in chunk)
    return bodies


def looks_like_frame(line: str) -> bool:
    """A level-1 or level-2 heading of the title's or a section's words, as a Markdown reader takes it."""
    indent = len(line) - len(line.lstrip(" "))
    rest = line[indent:]
    level = len(rest) - len(rest.lstrip("#"))
    if indent > 3 or level not in (1, 2):
        return False
    after = rest[level:].rstrip(" \t\r")
    if after and after[0] not in " \t":
        return False
    words = after.split()
    if words and set(words[-1]) == {"#"}:
        words.pop()  # a closing run of `#`
    folded = " ".join(words).casefold()
    return folded == "feedback on the constitution kit" if level == 1 else folded in NAMES


def unescaped(line: str) -> str:
    return line[1:] if line.startswith("\\") and looks_like_frame(line.lstrip("\\")) else line


def trimmed(text: str) -> str:
    """The text as write keeps it: trailing blank lines and the final line end dropped."""
    lines = text.split("\n")
    while lines and lines[-1].strip(" \t\r") == "":
        lines.pop()
    return "\n".join(lines).rstrip("\r")


# ---------------------------------------------------------------- the red-then-green fixture (law 7)


def test_red_then_green_a_path_git_does_not_ignore(
    repo: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """Red: a path inside the repository that git does not ignore is refused, and no file appears. Green:
    the same call after a `.gitignore` line covers the path writes the file."""
    assert written(monkeypatch, "kit-feedback.md", "run", "a run of the tools\n") == 2
    printed = capsys.readouterr()
    assert printed.out == ""
    assert printed.err == (
        "RED: write: kit-feedback.md is inside the repository, and git does not ignore it\n"
        "  why: a file git can see can be committed by accident, and would carry the project's words into its"
        " history\n"
        "  fix: name a file in a folder that git ignores, or outside the repository, and run write again with"
        " that --file\n"
    )
    assert not (repo / "kit-feedback.md").exists()

    with open(repo / ".gitignore", "a", encoding="utf-8") as handle:
        handle.write("kit-feedback.md\n")
    assert written(monkeypatch, "kit-feedback.md", "run", "a run of the tools\n") == 0
    printed = capsys.readouterr()
    assert printed.out == "done: the section run is written in kit-feedback.md\n"
    assert printed.err == ""
    assert (
        read_sections((repo / "kit-feedback.md").read_text(encoding="utf-8"))["run"] == "a run of the tools"
    )


# ---------------------------------------------------------------- the file it makes


def test_the_first_write_makes_the_title_the_version_line_and_the_nine_headings(
    repo: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    file = repo / "private" / "feedback.md"
    assert written(monkeypatch, file, "counts", "COUNTS: 3 of 5\nwithheld: 2\n\n\n") == 0
    assert file.read_bytes().decode("utf-8") == (
        f"{TITLE}\n\n{MADE_BY}\n\n"
        "## run\n\n## setup\n\n## counts\n\nCOUNTS: 3 of 5\nwithheld: 2\n\n## gates\n\n## tasks\n\n"
        "## friction\n\n## worked\n\n## answers\n\n## not-read\n"
    )
    assert written(monkeypatch, file, "not-read", "nothing") == 0
    assert file.read_bytes().decode("utf-8").endswith("## answers\n\n## not-read\n\nnothing\n")


def test_a_write_replaces_one_body_and_leaves_every_other_byte(
    repo: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    file = repo / "private" / "feedback.md"
    for name in NAMES:
        assert written(monkeypatch, file, name, f"first {name}\r\nsecond line  \n") == 0
    before = file.read_bytes()
    head, _, rest = before.partition(b"## tasks\n")
    _, _, tail = rest.partition(b"\n## friction\n")
    assert written(monkeypatch, file, "tasks", "T1: done after rework\nT2: abandoned\n") == 0
    assert (
        file.read_bytes()
        == head + b"## tasks\n\nT1: done after rework\nT2: abandoned\n\n## friction\n" + tail
    )
    assert written(monkeypatch, file, "tasks", "") == 0
    assert file.read_bytes() == head + b"## tasks\n\n## friction\n" + tail


def test_bytes_that_are_not_utf8_survive_as_they_were(repo: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    file = repo / "private" / "feedback.md"
    assert written(monkeypatch, file, "worked", b"caught \xff\xfe a real problem\n") == 0
    assert b"\n## worked\n\ncaught \xff\xfe a real problem\n\n## answers\n" in file.read_bytes()


@pytest.mark.parametrize(
    ("text", "kept"),
    [
        ("", ""),
        ("   ", ""),
        ("no final line end", "no final line end"),
        ("a\r\nb\r\n", "a\r\nb"),
        ("x\n\n  \n\t\n", "x"),
        ("\n\nleading blank lines", "\n\nleading blank lines"),
        ("trailing spaces   \nkept", "trailing spaces   \nkept"),
    ],
)
def test_the_trim_drops_trailing_blank_lines_alone(
    text: str, kept: str, repo: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    file = repo / "private" / "feedback.md"
    assert written(monkeypatch, file, "friction", text) == 0
    assert read_sections(file.read_bytes().decode("utf-8"))["friction"] == kept
    assert trimmed(text) == kept


def test_a_line_that_reads_as_the_frame_is_kept_behind_a_backslash(
    repo: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    file = repo / "private" / "feedback.md"
    text = (
        "## run\n  ## Setup ##\n# Feedback on the constitution kit\n\\## counts\n## gates\r\n"
        "### run\n#run\n## runs\n# notes\n\\plain"
    )
    assert written(monkeypatch, file, "answers", text) == 0
    content = file.read_bytes().decode("utf-8")
    assert (
        "\n## answers\n\n\\## run\n\\  ## Setup ##\n\\# Feedback on the constitution kit\n\\\\## counts\n"
        "\\## gates\r\n### run\n#run\n## runs\n# notes\n\\plain\n\n## not-read\n"
    ) in content
    assert read_sections(content)["answers"] == text
    assert sheet.read_sections(content) == read_sections(content)


# ---------------------------------------------------------------- the property


def texts_to_write() -> Iterator[str]:
    yield ""
    yield "no final line end"
    yield "a sentence: a rename across several files; done after rework\n"
    yield "# a heading of its own\n## another one\n### run\n#run\n## run of the tools\n"
    yield "Windows\r\nline ends\r\n\r\n"
    yield "non-ASCII: Grüße, 東京, ünïcödé — ✓ ∑\n"
    yield "\n\n  leading blank lines, trailing spaces   "
    yield "## run\n## SETUP\n   ## not-read ##\n# Feedback on the constitution kit\n\\## run\n\\\\# x"
    yield "0123456789" * 20_000
    yield ("a long line " * 40 + "\n") * 400


def random_text(rng: random.Random) -> str:
    pieces = ["## run", "## setup", "# Feedback on the constitution kit", "#", "\\", " ", "\t", "\r", "\n"]
    pieces += ["word", "é", "東", "## other", "-", "_"]
    return "".join(rng.choice(pieces) for _ in range(rng.randrange(0, 60)))


def test_every_section_reads_back_as_last_written_and_the_others_stay(
    repo: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    file = repo / "private" / "feedback.md"
    rng = random.Random(165)
    fixed = list(texts_to_write())
    expected = dict.fromkeys(NAMES, "")
    for step in range(120):
        name = rng.choice(NAMES)
        text = fixed[step] if step < len(fixed) else random_text(rng) if step % 2 else rng.choice(fixed)
        assert written(monkeypatch, file, name, text) == 0, capsys.readouterr().err
        expected[name] = trimmed(text)
        content = file.read_bytes().decode("utf-8")
        assert read_sections(content) == expected, f"step {step}: {text[:80]!r}"
    assert sheet.read_sections(file.read_bytes().decode("utf-8")) == expected


# ---------------------------------------------------------------- the refusals: exit 2, nothing written


def test_a_section_outside_the_list_is_refused(
    repo: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    file = repo / "private" / "feedback.md"
    assert written(monkeypatch, file, "notes", "anything") == 2
    assert capsys.readouterr().err == (
        "RED: write: there is no section 'notes'\n"
        "  why: the feedback file has a closed list of sections, so that its readers know where each thing"
        " stands\n"
        "  fix: run write again with --section set to one of run, setup, counts, gates, tasks, friction,"
        " worked, answers, not-read\n"
    )
    assert not file.exists()


@pytest.mark.parametrize("dangling", [False, True])
def test_a_link_is_refused_also_one_that_leads_nowhere(
    dangling: bool, repo: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    target = repo / "private" / "target.md"
    if not dangling:
        assert written(monkeypatch, target, "run", "the target's own text") == 0
        capsys.readouterr()
    (repo / "private" / "link.md").symlink_to(target)
    before = files_under(repo)
    assert written(monkeypatch, str(Path("private", "link.md")), "run", "through the link") == 2
    assert capsys.readouterr().err == (
        f"RED: write: {Path('private', 'link.md')} is a link\n"
        "  why: a link can lead the write to another file than the one named, a tracked one too\n"
        "  fix: name the file itself with --file, never a link to it\n"
    )
    assert files_under(repo) == before
    assert target.exists() is not dangling


def test_a_tracked_file_is_refused_though_an_ignore_line_covers_it(
    repo: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    (repo / "kept.md").write_text("# Feedback on the constitution kit\n", encoding="utf-8")
    git(repo, "add", "kept.md")
    with open(repo / ".gitignore", "a", encoding="utf-8") as handle:
        handle.write("kept.md\n")
    assert written(monkeypatch, repo / "kept.md", "run", "x") == 2
    assert "is inside the repository, and git does not ignore it\n" in capsys.readouterr().err
    assert (repo / "kept.md").read_text(encoding="utf-8") == "# Feedback on the constitution kit\n"


@pytest.mark.parametrize(
    "content",
    [
        "# Someone's notes\n",
        "",
        "# Feedback on the constitution kit\n\n## run\n\n## setup\n",  # the title, and not the nine headings
        "# Feedback on the constitution kit\n" + "".join(f"## {n}\n" for n in reversed(NAMES)),
    ],
)
def test_a_file_write_did_not_make_is_refused(
    content: str, repo: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    file = repo / "private" / "notes.md"
    file.write_text(content, encoding="utf-8")
    assert written(monkeypatch, file, "run", "x") == 2
    assert capsys.readouterr().err == (
        f"RED: write: {file} exists, and write did not make it\n"
        "  why: write changes only a feedback file of its own, so that it never overwrites someone's work\n"
        "  fix: name a new file with --file, or a feedback file that write made before\n"
    )
    assert file.read_text(encoding="utf-8") == content


# ---------------------------------------------------------------- outside a repository: taken as it is


def test_a_path_outside_the_repository_is_taken(
    tmp_path: Path, repo: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    outside = tmp_path / "elsewhere"
    outside.mkdir()
    assert written(monkeypatch, outside / "feedback.md", "setup", "two plugins") == 0
    assert read_sections((outside / "feedback.md").read_text(encoding="utf-8"))["setup"] == "two plugins"


def test_a_run_in_no_repository_takes_the_path(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    folder = tmp_path / "plain"
    folder.mkdir()
    monkeypatch.chdir(folder)
    assert written(monkeypatch, "feedback.md", "gates", "GATES: 0") == 0
    assert read_sections((folder / "feedback.md").read_text(encoding="utf-8"))["gates"] == "GATES: 0"


# ---------------------------------------------------------------- could not run: exit 1, nothing written


@pytest.mark.parametrize(
    ("argv", "detail"),
    [
        (["write", "--section", "run"], "the following arguments are required: --file"),
        (["write", "--file", "x.md"], "the following arguments are required: --section"),
        (["write"], "the following arguments are required: --file, --section"),
        (["write", "--file", "x.md", "--section", "run", "--loud"], "unrecognized arguments: --loud"),
        (["write", "--file"], "argument --file: expected one argument"),
    ],
)
def test_a_call_write_cannot_use(
    argv: list[str],
    detail: str,
    repo: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    before = files_under(repo)
    assert run(monkeypatch, argv, b"x") == 1
    printed = capsys.readouterr()
    assert printed.out == ""
    assert printed.err == f"BROKEN: write could not run: {detail}{FIX59}{K3}"
    assert files_under(repo) == before


def test_a_folder_that_does_not_exist_is_not_made(
    repo: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    missing = Path("private", "new")
    assert written(monkeypatch, missing / "feedback.md", "run", "x") == 1
    assert (
        capsys.readouterr().err
        == f"BROKEN: write could not run: {missing}: No such file or directory{FIX59}{K3}"
    )
    assert not (repo / missing).exists()


def test_a_path_that_is_a_folder(
    repo: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    box = Path("private", "box")
    (repo / box).mkdir()
    assert written(monkeypatch, box, "run", "x") == 1
    assert capsys.readouterr().err == f"BROKEN: write could not run: {box}: Is a directory{FIX59}{K3}"
    assert list((repo / box).iterdir()) == []


@pytest.mark.skipif(os.geteuid() == 0, reason="the system lets root write any folder")
def test_a_folder_the_system_will_not_let_be_written(
    repo: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    shut = Path("private", "shut")
    (repo / shut).mkdir()
    (repo / shut).chmod(0o500)
    try:
        assert written(monkeypatch, shut / "feedback.md", "run", "x") == 1
        assert capsys.readouterr().err == f"BROKEN: write could not run: {shut}: Permission denied{FIX59}{K3}"
        assert list((repo / shut).iterdir()) == []
    finally:
        (repo / shut).chmod(0o700)


def test_a_stop_in_the_middle_leaves_the_old_file(
    repo: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    file = repo / "private" / "feedback.md"
    assert written(monkeypatch, file, "run", "the old text") == 0
    before = files_under(repo)

    def refused(source: str, target: str) -> None:
        raise OSError(28, "No space left on device", target)

    monkeypatch.setattr(os, "replace", refused)  # the one `os` the tool calls, for this test alone
    assert written(monkeypatch, file, "run", "the new text") == 1
    assert capsys.readouterr().err.startswith(
        f"BROKEN: write could not run: {file}: No space left on device — "
    )
    assert files_under(repo) == before  # the old file, and no temporary file left beside it


# ---------------------------------------------------------------- help, and the entry as a process


@pytest.mark.parametrize("flag", ["--help", "-h"])
def test_help_prints_the_usage(
    flag: str, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    assert run(monkeypatch, ["write", flag]) == 0
    lines = capsys.readouterr().out.splitlines()
    assert lines[0] == f"usage: {ENTRY} write --file <path> --section <name> [--help]"
    assert (
        lines[3]
        == "  --section  one of run, setup, counts, gates, tasks, friction, worked, answers, not-read"
    )


def test_the_entry_writes_from_standard_input(repo: Path) -> None:
    env = {k: v for k, v in os.environ.items() if k not in REPOSITORY_VARIABLES}
    env["PYTHONPATH"] = str(SHARED)
    file = str(Path("private", "f.md"))
    done = subprocess.run(
        [
            sys.executable,
            "-m",
            "constitution_layer_kit.feedback",
            "write",
            "--file",
            file,
            "--section",
            "tasks",
        ],
        input=b"T1: a rename across several files; done after rework\r\n",
        capture_output=True,
        env=env,
        cwd=repo,
        timeout=60,
        check=False,
    )
    assert done.returncode == 0, done.stderr
    assert done.stdout == f"done: the section tasks is written in {file}\n".encode()
    content = (repo / file).read_bytes().decode("utf-8")
    assert read_sections(content)["tasks"] == "T1: a rename across several files; done after rework"
    assert re.search(r"^## tasks\n\nT1: .*\n\n## friction$", content, re.MULTILINE)
