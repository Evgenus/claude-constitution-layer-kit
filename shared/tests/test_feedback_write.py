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
from constitution_layer_kit.feedback import sheet, write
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
# The global configuration of every git call of a test, the tool's own included: no automatic maintenance and
# no automatic garbage collection. Git starts them in a detached process after a commit, among others, and
# they could change the `.git` folder after a test has listed it. A file: `write` drops GIT_CONFIG_COUNT.
NO_MAINTENANCE = "[maintenance]\n\tauto = false\n[gc]\n\tauto = 0\n"
IDENTITY_VARIABLES = (
    "GIT_AUTHOR_NAME",
    "GIT_AUTHOR_EMAIL",
    "GIT_COMMITTER_NAME",
    "GIT_COMMITTER_EMAIL",
    "EMAIL",
)
FIX51 = (
    "  fix: name a file in a folder that git ignores, or outside the repository, and run write again with"
    " that --file\n"
)
NOT_IGNORED = (
    " is inside a repository that does not ignore it\n"
    "  why: a file git can see can be committed by accident, and would carry the project's words into its"
    f" history\n{FIX51}"
)
TRACKED = (
    " names a file that git tracks, in this letter case or in another that the repository takes for the"
    " same\n"
    "  why: a file git tracks is someone's work, and a write over it would be committed with the project's"
    f" words\n{FIX51}"
)
GIT_FOLDER = (
    " is inside the folder where git keeps a repository's own data\n"
    "  why: git reads that folder as the repository itself, and a file written there could change how it"
    f" works\n{FIX51}"
)
USAGE = (
    f"usage: {ENTRY} write --file <path> --section <name> [--help]\n"
    "  writes the text on standard input as the body of one section of the feedback file, in place of the"
    " body it had; the first write makes the file, with its title and its nine headings\n"
    "  --file     the feedback file: outside the repository, or in a folder that git ignores\n"
    "  --section  one of run, setup, counts, gates, tasks, friction, worked, answers, not-read\n"
    "  a line of the text written with # as the title or as one of the nine headings is kept with one"
    " backslash before it, so that a Markdown reader shows it as text; a heading underlined with = or -,"
    " and a line after a lone carriage return, are kept as they are\n"
)


@pytest.fixture(autouse=True)
def isolated(
    tmp_path: Path, tmp_path_factory: pytest.TempPathFactory, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Git as on a bare machine: no system configuration, a global one of `NO_MAINTENANCE` alone, no
    repository named by the environment."""
    home = tmp_path / "home"
    home.mkdir()
    config = tmp_path_factory.mktemp("git-config") / "config"
    config.write_text(NO_MAINTENANCE, encoding="utf-8")
    monkeypatch.setenv("HOME", str(home))
    monkeypatch.setenv("XDG_CONFIG_HOME", str(home))
    monkeypatch.setenv("GIT_CONFIG_NOSYSTEM", "1")
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", str(config))
    for name in (*REPOSITORY_VARIABLES, *IDENTITY_VARIABLES):
        monkeypatch.delenv(name, raising=False)


def git(root: Path, *args: str) -> None:
    subprocess.run(["git", *args], cwd=root, check=True, capture_output=True)


def new_repository(root: Path, ignored: str) -> Path:
    """A repository at `root` whose one commit holds a `.gitignore` of the line `ignored`, empty for none."""
    root.mkdir()
    git(root, "init", "-q", "-b", "main")
    (root / ".gitignore").write_text(f"{ignored}\n" if ignored else "", encoding="utf-8")
    git(root, "add", "-A")
    git(root, "-c", "user.name=fixture", "-c", "user.email=fixture@example.invalid", "commit", "-qm", "start")
    return root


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
    assert printed.err == f"RED: write: kit-feedback.md{NOT_IGNORED}"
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
    assert capsys.readouterr().err == f"RED: write: {repo / 'kept.md'}{TRACKED}"
    assert (repo / "kept.md").read_text(encoding="utf-8") == "# Feedback on the constitution kit\n"


def case_insensitive(folder: Path) -> bool:
    """Whether the volume of `folder` takes two names that differ in letter case alone for one file."""
    probe = folder / "case-probe"
    probe.write_text("", encoding="utf-8")
    return (folder / "CASE-PROBE").exists()


def test_a_tracked_file_named_in_another_letter_case_is_refused(
    tmp_path: Path, repo: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """On a volume that ignores letter case, `KEPT.md` is the tracked `kept.md`, which an ignore line covers
    in any case; git's ignore question looks the name up in the index by its exact case and says ignored.
    The tracked file is a feedback file write made, committed since, so no other refusal stands in the way."""
    if not case_insensitive(tmp_path):
        pytest.skip(
            "the volume of the temporary folder tells letter case apart, so the two names are two files"
        )
    with open(repo / ".gitignore", "a", encoding="utf-8") as handle:
        handle.write("kept.md\n")
    assert written(monkeypatch, "kept.md", "run", "someone's work") == 0
    git(repo, "add", "-f", "kept.md")
    before = (repo / "kept.md").read_bytes()
    capsys.readouterr()
    assert written(monkeypatch, "KEPT.md", "run", "x") == 2
    assert capsys.readouterr().err == f"RED: write: KEPT.md{TRACKED}"
    assert (repo / "kept.md").read_bytes() == before


def test_a_tracked_file_named_in_another_letter_case_is_refused_where_the_repository_ignores_case(
    repo: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """The rule reads the repository's own `core.ignorecase` and never probes the volume, so the setting
    alone, written here, makes `KEPT.md` the tracked `kept.md`: this test runs on every volume, one that
    tells letter case apart included. The ignore line covers both names, so without the rule the write
    would be taken, over the tracked file or beside it."""
    git(repo, "config", "core.ignorecase", "true")
    with open(repo / ".gitignore", "a", encoding="utf-8") as handle:
        handle.write("kept.md\n")
    assert written(monkeypatch, "kept.md", "run", "someone's work") == 0
    git(repo, "add", "-f", "kept.md")
    before = (repo / "kept.md").read_bytes()
    capsys.readouterr()
    assert written(monkeypatch, "KEPT.md", "run", "x") == 2
    assert capsys.readouterr().err == f"RED: write: KEPT.md{TRACKED}"
    assert (repo / "kept.md").read_bytes() == before


# ---------------------------------------------------------------- the repository that holds the target


def test_a_path_in_another_repository_is_asked_of_that_one(
    tmp_path: Path, repo: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """From the repository `orchard`, and from a folder in no repository, a path inside another repository
    that does not ignore it is refused; the same path is taken once that repository ignores it."""
    other = new_repository(tmp_path / "other", "")
    plain = tmp_path / "plain"
    plain.mkdir()
    for here in (repo, plain):
        monkeypatch.chdir(here)
        assert written(monkeypatch, other / "feedback.md", "run", "x") == 2
        assert capsys.readouterr().err == f"RED: write: {other / 'feedback.md'}{NOT_IGNORED}"
    assert not (other / "feedback.md").exists()
    (other / ".gitignore").write_text("feedback.md\n", encoding="utf-8")
    assert written(monkeypatch, other / "feedback.md", "run", "x") == 0


def test_a_path_in_a_nested_repository_is_asked_of_the_nested_one(
    repo: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """`orchard` ignores `private`, but a repository inside it that does not ignore the path holds it."""
    inner = new_repository(repo / "private" / "inner", "")
    target = str(Path("private", "inner", "feedback.md"))
    assert written(monkeypatch, target, "run", "x") == 2
    assert capsys.readouterr().err == f"RED: write: {target}{NOT_IGNORED}"
    assert not (inner / "feedback.md").exists()


def test_a_path_in_a_submodule_that_ignores_it_is_taken(
    tmp_path: Path, repo: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """The submodule's own ignore rules answer: the superproject's git refuses the question for a path
    inside a submodule."""
    source = new_repository(tmp_path / "source", "notes/")
    git(repo, "-c", "protocol.file.allow=always", "submodule", "add", "-q", str(source), "part")
    (repo / "part" / "notes").mkdir()
    target = str(Path("part", "notes", "feedback.md"))
    assert written(monkeypatch, target, "run", "x") == 0, capsys.readouterr().err
    assert read_sections((repo / target).read_text(encoding="utf-8"))["run"] == "x"


def test_a_path_inside_a_git_folder_is_refused(
    repo: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    before = files_under(repo / ".git")
    for target in (str(Path(".git", "feedback.md")), str(Path("private", ".GIT"))):
        assert written(monkeypatch, target, "run", "x") == 2
        assert capsys.readouterr().err == f"RED: write: {target}{GIT_FOLDER}"
    assert files_under(repo / ".git") == before
    assert not (repo / "private" / ".GIT").exists()


def test_git_that_answers_neither_yes_nor_no_is_no_refusal(
    repo: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """An index file that is no index: git fails, exit 128, and the tool could not run, never says that git
    does not track or does not ignore the path. The call names the folder as the path gives it, never its
    real path."""
    (repo / ".git" / "index").write_bytes(b"no index here")
    target = str(Path("private", "feedback.md"))
    assert written(monkeypatch, target, "run", "x") == 1
    err = capsys.readouterr().err
    assert err.startswith("BROKEN: write: git -C private ls-files -- ':(literal"), err
    assert ")feedback.md' failed: exit 128: fatal:" in err, err  # `icase` too where the volume ignores case
    assert err.endswith(
        " — fix: outside this session, a person runs that call in the current folder and repairs what its"
        " message names; then run write again\n" + K3
    )
    assert not (repo / target).exists()


PATTERN_NAME = (
    " holds *, ?, [, ], a backslash, : or a control character\n"
    "  why: git would read such a name as a pattern, so its answer on whether the file is ignored could be"
    " about another file\n"
    "  fix: name the file with letters, digits, '.', '-', '_' and spaces, such as kit-feedback-<today's"
    " date>.md, and run write again with that --file\n"
)


@pytest.mark.parametrize(
    "name",
    [
        ":(top)x.md",
        "[Tt]ally.md",
        "t[ally.md",
        "?ally.md",
        "*ally.md",
        "t]ally.md",
        "t\\ally.md",
        "t:ally.md",
        "t\x01ally.md",
    ],
)
def test_a_file_name_git_would_read_as_a_pattern_is_refused(
    name: str, repo: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """Git's ignore question reads the name as a pathspec and matches its ignore patterns against the
    escaped text, so a bare `:(top)x.md` would be answered for the ignored `x.md` at the top, and a name with
    `[`, `?` or `*` can be matched by the pattern `*ally.md` meant for the tracked `tally.md` beside it. Such
    a name, one with `]`, a backslash or `:`, and one with a control character are refused before git is
    asked: no git call starts and the folder's listing stays as it was."""
    (repo / "box").mkdir()
    (repo / "box" / "tally.md").write_text("someone's work\n", encoding="utf-8")
    (repo / "box" / ".gitignore").write_text("*ally.md\n", encoding="utf-8")
    with open(repo / ".gitignore", "a", encoding="utf-8") as handle:
        handle.write("/x.md\n")
    git(repo, "add", "-f", "box")
    asked: list[list[str]] = []
    real = write._git

    def spy(folder: write.Folder, args: list[str]) -> subprocess.CompletedProcess[bytes]:
        asked.append(args)
        return real(folder, args)

    monkeypatch.setattr(write, "_git", spy)
    before = files_under(repo)
    target = str(Path("box", name))
    assert written(monkeypatch, target, "run", "x") == 2
    printed = capsys.readouterr()
    assert printed.out == ""
    shown = target.replace("\\", "\\\\").replace("\x01", "\\x01")
    assert printed.err == f"RED: write: the file name of {shown}{PATTERN_NAME}"
    assert (asked, files_under(repo)) == ([], before)


def test_the_refusal_of_a_pattern_name_typed_by_hand(
    repo: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """K71 written out whole, once, for a name with `[` in the folder git ignores."""
    target = str(Path("private", "[Tt]ally.md"))
    assert written(monkeypatch, target, "run", "x") == 2
    assert capsys.readouterr().err == (
        f"RED: write: the file name of {target} holds *, ?, [, ], a backslash, : or a control character\n"
        "  why: git would read such a name as a pattern, so its answer on whether the file is ignored could"
        " be about another file\n"
        "  fix: name the file with letters, digits, '.', '-', '_' and spaces, such as kit-feedback-<today's"
        " date>.md, and run write again with that --file\n"
    )
    assert not (repo / target).exists()


@pytest.mark.parametrize("name", ["kit feedback.md", "kit-feedback-café.md", "kit-feedback-2026-12-19.md"])
def test_a_plain_file_name_is_written_where_git_ignores_it(
    name: str, repo: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """A space, a letter outside ASCII and the instruction text's default name, a date with hyphens, pass."""
    target = str(Path("private", name))
    assert written(monkeypatch, target, "run", name) == 0, capsys.readouterr().err
    assert read_sections((repo / target).read_text(encoding="utf-8"))["run"] == name


def git_file_name(target: str) -> str:
    """K72 for `target`, typed by hand."""
    return (
        f"RED: write: the file name of {target} starts with .git\n"
        "  why: git reads files of such names itself, so such a file could change what git ignores or"
        " tracks\n"
        "  fix: name the file with a plain name, such as kit-feedback-<today's date>.md, and run write again"
        " with that --file\n"
    )


def test_a_gitignore_that_would_unignore_itself_is_refused(
    repo: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """A folder whose files git ignores, `notes/*`: a `.gitignore` written there with the line
    `!.gitignore` in a body would stand untracked and not ignored, a file git can commit. It is refused,
    and the tree's status stays empty."""
    with open(repo / ".gitignore", "a", encoding="utf-8") as handle:
        handle.write("/notes/*\n")
    git(repo, "add", ".gitignore")
    git(repo, "-c", "user.name=fixture", "-c", "user.email=fixture@example.invalid", "commit", "-qm", "notes")
    (repo / "notes").mkdir()
    target = str(Path("notes", ".gitignore"))
    assert written(monkeypatch, target, "run", "!.gitignore\n") == 2
    assert capsys.readouterr().err == git_file_name(target)
    assert not (repo / target).exists()
    status = subprocess.run(["git", "status", "--porcelain"], cwd=repo, capture_output=True, check=True)
    assert status.stdout == b""


@pytest.mark.parametrize("name", [".gitattributes", ".GitIgnore", ".gitmodules"])
def test_a_file_name_git_reads_itself_is_refused_before_git_is_asked(
    name: str, repo: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """A name that starts with `.git` in any letter case is refused before any git call and any write."""
    asked: list[list[str]] = []
    real = write._git

    def spy(folder: write.Folder, args: list[str]) -> subprocess.CompletedProcess[bytes]:
        asked.append(args)
        return real(folder, args)

    monkeypatch.setattr(write, "_git", spy)
    before = files_under(repo)
    target = str(Path("private", name))
    assert written(monkeypatch, target, "run", "x") == 2
    assert capsys.readouterr().err == git_file_name(target)
    assert (asked, files_under(repo)) == ([], before)


def test_a_name_with_git_after_its_start_is_written(
    repo: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    target = str(Path("private", "git-notes.md"))
    assert written(monkeypatch, target, "run", "x") == 0, capsys.readouterr().err
    assert read_sections((repo / target).read_text(encoding="utf-8"))["run"] == "x"


def test_a_folder_named_with_a_pattern_character_is_matched_as_it_is(
    repo: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """Git is started in the target's folder, so a folder's name is no part of the pathspec; git matches it
    as it is. The pattern `/a[b]/` covers the folder `ab` and not `a[b]`, whose file git could commit and
    which is refused; once `/a\\[b]/` covers `a[b]` itself, the file in it is written."""
    (repo / "a[b]").mkdir()
    (repo / "ab").mkdir()
    (repo / ".gitignore").write_text("/a[b]/\n", encoding="utf-8")
    target = str(Path("a[b]", "kit-feedback.md"))
    assert written(monkeypatch, target, "run", "x") == 2
    assert capsys.readouterr().err == f"RED: write: {target}{NOT_IGNORED}"
    assert not (repo / target).exists()
    assert written(monkeypatch, str(Path("ab", "kit-feedback.md")), "run", "x") == 0, capsys.readouterr().err
    (repo / ".gitignore").write_text("/a\\[b]/\n", encoding="utf-8")
    assert written(monkeypatch, target, "run", "x") == 0, capsys.readouterr().err
    assert read_sections((repo / target).read_text(encoding="utf-8"))["run"] == "x"


# ---------------------------------------------------------------- the temporary file and its name


def spied_renames(monkeypatch: pytest.MonkeyPatch) -> list[str]:
    """The temporary names the tool renames over the file, the rename itself done as it would be."""
    seen: list[str] = []
    real = os.replace

    def spy(source: str, target: str) -> None:
        seen.append(os.path.basename(source))
        real(source, target)

    monkeypatch.setattr(os, "replace", spy)
    return seen


def test_the_temporary_name_falls_under_the_target_s_ignore_rule(
    repo: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A pattern of the name's start covers the temporary file too: the stem, a random part, the suffix."""
    with open(repo / ".gitignore", "a", encoding="utf-8") as handle:
        handle.write("kit-feedback-*\n")
    seen = spied_renames(monkeypatch)
    assert written(monkeypatch, "kit-feedback-2026-12-19.md", "run", "x") == 0
    assert len(seen) == 1
    assert re.fullmatch(r"kit-feedback-2026-12-19\.[0-9a-f]{12}\.md", seen[0]), seen
    answer = subprocess.run(["git", "check-ignore", "-q", "--", seen[0]], cwd=repo, check=False)
    assert answer.returncode == 0


def test_a_temporary_name_git_does_not_ignore_is_never_made(
    repo: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """An ignore line of the target's exact name does not cover a temporary name: the file is written in
    place, with no rename and no other file beside it."""
    with open(repo / ".gitignore", "a", encoding="utf-8") as handle:
        handle.write("kit-feedback.md\n")
    seen = spied_renames(monkeypatch)
    made: list[str] = []
    real_open = os.open

    def spy_open(path: str, flags: int, mode: int = 0o777) -> int:
        if path != os.devnull:  # the standard input of each git call
            made.append(os.path.basename(path))
        return real_open(path, flags, mode)

    monkeypatch.setattr(os, "open", spy_open)
    for text in ("first", "second"):
        assert written(monkeypatch, "kit-feedback.md", "run", text) == 0, capsys.readouterr().err
        assert read_sections((repo / "kit-feedback.md").read_text(encoding="utf-8"))["run"] == text
    assert (seen, set(made)) == ([], {"kit-feedback.md"})
    assert sorted(path.name for path in repo.iterdir()) == [
        ".git",
        ".gitignore",
        "kit-feedback.md",
        "private",
    ]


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


def store_and_tree(tmp_path: Path) -> tuple[Path, list[str]]:
    """A repository made with `git --git-dir=<store> --work-tree=<tree> init`, its tree with an empty folder
    `notes`: the tree, and the flags that name the repository to git."""
    store, tree = tmp_path / "store.git", tmp_path / "tree"
    (tree / "notes").mkdir(parents=True)
    located = [f"--git-dir={store}", f"--work-tree={tree}"]
    git(tmp_path, *located, "init", "-q", "-b", "main")
    return tree, located


def status_by_flags(tree: Path, located: list[str]) -> bytes:
    """`git status --porcelain` of the repository `located` names, with no variable naming one."""
    clean = {k: v for k, v in os.environ.items() if k not in REPOSITORY_VARIABLES}
    status = subprocess.run(
        ["git", *located, "status", "--porcelain"], cwd=tree, env=clean, check=True, capture_output=True
    )
    return status.stdout


@pytest.mark.parametrize("empty", [False, True], ids=["set", "empty"])
@pytest.mark.parametrize(
    "names", [("GIT_DIR", "GIT_WORK_TREE"), ("GIT_DIR",), ("GIT_WORK_TREE",)], ids=lambda n: "+".join(n)
)
def test_a_repository_named_by_the_environment_stops_write_before_git_is_asked(
    names: tuple[str, ...],
    empty: bool,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """`write` run from the tree of `store_and_tree` with the variables of `names` set on purpose, to their
    paths or to an empty string, since each counts by its presence alone: git in the target's folder, the
    variables dropped, would find no repository and the file would stand untracked. So `write` asks git
    nothing, writes nothing, and nothing is untracked."""
    tree, located = store_and_tree(tmp_path)
    monkeypatch.chdir(tree)
    values = {"GIT_DIR": str(tmp_path / "store.git"), "GIT_WORK_TREE": str(tree)}
    for name in names:
        monkeypatch.setenv(name, "" if empty else values[name])
    asked: list[list[str]] = []
    real = write._git

    def spy(folder: write.Folder, args: list[str]) -> subprocess.CompletedProcess[bytes]:
        asked.append(args)
        return real(folder, args)

    monkeypatch.setattr(write, "_git", spy)
    before = files_under(tree)
    assert written(monkeypatch, str(Path("notes", "kit-feedback.md")), "run", "a run of the tools\n") == 1
    shown = " and ".join(names)
    assert capsys.readouterr().err == (
        f"BROKEN: write could not run: the environment sets {shown}, so the folder of --file does not tell"
        f" which repository holds the path; run write with {shown} unset and with a --file outside the work"
        f" tree of the repository the environment names{FIX59}{K3}"
    )
    assert (asked, files_under(tree)) == ([], before)
    assert status_by_flags(tree, located) == b""


def test_the_advice_of_the_stop_writes_nothing_git_sees(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """The advice of the stop followed in the layout of `store_and_tree`, from its tree: the variables unset
    and a --file outside the work tree. The file is written there, and git sees nothing new in the tree."""
    tree, located = store_and_tree(tmp_path)
    monkeypatch.chdir(tree)
    outside = tmp_path / "elsewhere"
    outside.mkdir()
    before = files_under(tree)
    assert written(monkeypatch, outside / "kit-feedback.md", "run", "a run of the tools") == 0
    assert capsys.readouterr().err == ""
    content = (outside / "kit-feedback.md").read_text(encoding="utf-8")
    assert read_sections(content)["run"] == "a run of the tools"
    assert files_under(tree) == before
    assert status_by_flags(tree, located) == b""


@pytest.mark.parametrize(
    ("variable", "set_to", "given"),
    [("GIT_CEILING_DIRECTORIES", None, None), ("GIT_DISCOVERY_ACROSS_FILESYSTEM", "false", "1")],
)
def test_nothing_in_the_environment_cuts_the_search_of_write_s_own_git_calls(
    variable: str, set_to: str | None, given: str | None, repo: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """`write`'s own git calls drop a ceiling, and tell git to cross a file system's edge whatever the
    caller set: a caller's ceiling is not given, and a caller's `false` for the crossing becomes `1`."""
    monkeypatch.setenv(variable, os.path.realpath(repo) if set_to is None else set_to)
    seen: list[dict[str, str]] = []
    real = subprocess.run

    def spy(
        args: list[str], *, cwd: Path, capture_output: bool, stdin: int, env: dict[str, str]
    ) -> subprocess.CompletedProcess[bytes]:
        seen.append(env)
        return real(args, cwd=cwd, capture_output=capture_output, stdin=stdin, env=env)

    monkeypatch.setattr(subprocess, "run", spy)
    assert written(monkeypatch, str(Path("private", "kit-feedback.md")), "run", "x") == 0
    values = [env.get(variable) for env in seen]  # one variable alone: the environments may hold secrets
    assert values and all(value == given for value in values), values


@pytest.mark.parametrize("folder", ["notes", "private"])
def test_a_ceiling_at_the_repository_s_top_does_not_hide_it(
    folder: str, repo: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """With GIT_CEILING_DIRECTORIES set to the repository's top, git started in a folder below it stops
    short of the repository. `write` asks without the variable, so a target git does not ignore is refused
    and nothing is written, and a target git ignores is written."""
    (repo / "notes").mkdir()
    monkeypatch.setenv("GIT_CEILING_DIRECTORIES", os.path.realpath(repo))
    monkeypatch.chdir(repo / folder)
    before = files_under(repo)
    if folder == "notes":
        assert written(monkeypatch, "kit-feedback.md", "run", "x") == 2
        assert capsys.readouterr().err == f"RED: write: kit-feedback.md{NOT_IGNORED}"
        assert files_under(repo) == before
    else:
        assert written(monkeypatch, "kit-feedback.md", "run", "x") == 0, capsys.readouterr().err
        assert read_sections((repo / folder / "kit-feedback.md").read_text(encoding="utf-8"))["run"] == "x"
    status = subprocess.run(["git", "status", "--porcelain"], cwd=repo, capture_output=True, check=True)
    assert status.stdout == b""


EMPTY_FILE = "argument --file: the value is empty, so it names no file"  # git would read it as every file


@pytest.mark.parametrize(
    ("argv", "detail"),
    [
        (["write", "--section", "run"], "the following arguments are required: --file"),
        (["write", "--file", "x.md"], "the following arguments are required: --section"),
        (["write"], "the following arguments are required: --file, --section"),
        (["write", "--file", "x.md", "--section", "run", "--loud"], "unrecognized arguments: --loud"),
        (["write", "--file"], "argument --file: expected one argument"),
        (
            ["write", "--file", "a.md", "--file", "b.md", "--section", "run"],
            "argument --file: given more than once",
        ),
        (
            ["write", "--file", "a.md", "--section", "run", "--section=tasks"],
            "argument --section: given more than once",
        ),
        (["write", "--file", "", "--section", "run"], EMPTY_FILE),
        (["write", "--file=", "--section", "run"], EMPTY_FILE),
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


def test_standard_input_that_is_closed(
    repo: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setattr(sys, "stdin", None)
    before = files_under(repo)
    assert main(["write", "--file", str(Path("private", "f.md")), "--section", "run"]) == 1
    assert capsys.readouterr().err == f"BROKEN: write could not run: standard input is closed{FIX59}{K3}"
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
    assert capsys.readouterr().out == USAGE


def entry(argv: list[str], cwd: Path, path: str, text: bytes = b"x") -> subprocess.CompletedProcess[bytes]:
    """The entry as a process, with `path` as its PATH and the source first on its import path."""
    env = {k: v for k, v in os.environ.items() if k not in REPOSITORY_VARIABLES}
    env.update(PYTHONPATH=str(SHARED), PATH=path)
    return subprocess.run(
        [sys.executable, "-m", "constitution_layer_kit.feedback", *argv],
        input=text,
        capture_output=True,
        env=env,
        cwd=cwd,
        timeout=60,
        check=False,
    )


def test_a_path_with_no_git_ends_in_a_designed_line(tmp_path: Path, repo: Path) -> None:
    empty = tmp_path / "no-git"
    empty.mkdir()
    done = entry(["write", "--file", str(Path("private", "f.md")), "--section", "run"], repo, str(empty))
    assert done.returncode == 1, done.stderr
    assert b"Traceback" not in done.stderr
    assert done.stderr.endswith(K3.encode())
    assert b"needs git on PATH" in done.stderr
    assert not (repo / "private" / "f.md").exists()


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
