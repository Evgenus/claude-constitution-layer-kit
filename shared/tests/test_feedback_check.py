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
SHARED = Path(__file__).resolve().parent.parent  # the folder that holds the package's source
K3 = "BROKEN: the feedback tool check could not run — nothing was done; the line above says why\n"
WHY = (
    "  why: the feedback file carries the kit's words alone, since the project's details are confidential\n"
    "  fix: rewrite that section in general words with write, then run check again\n"
)
REPOSITORY_VARIABLES = ("GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE", "GIT_COMMON_DIR", "GIT_PREFIX")
# The global configuration of every git call of a test, the tool's own included: no automatic maintenance and
# no automatic garbage collection. Git starts them in a detached process after a commit, among others, and
# they could change the `.git` folder after a test has listed it.
NO_MAINTENANCE = "[maintenance]\n\tauto = false\n[gc]\n\tauto = 0\n"
IDENTITY_VARIABLES = (
    "GIT_AUTHOR_NAME",
    "GIT_AUTHOR_EMAIL",
    "GIT_COMMITTER_NAME",
    "GIT_COMMITTER_EMAIL",
    "EMAIL",
)
AUTHOR = ("-c", "user.name=Ada Lovelace", "-c", "user.email=lovelace@engine.invalid")
FILE = str(Path("private", "feedback.md"))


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
    git(root, "remote", "add", "origin", "https://forge.quillwork.invalid/quillwork/orchard.git")
    git(root, "remote", "add", "mirrorhost", "git@mirror.quillwork.invalid:quillwork/orchard.git")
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
        f"RED: line 17, section friction: branch name 'lantern-room'\n{WHY}check: 1 hit(s); the file is not"
        " ready to send\n",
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


def tool_line(function: Callable[..., str], **given: object) -> str:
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
    return function(**{**arguments, **given})


def write_tool_output(monkeypatch: pytest.MonkeyPatch) -> None:
    """The sections `counts` and `gates` as the session writes them: the two tools' lines as printed."""
    counts = [tool_line(texts.k20_counts_headline), tool_line(texts.k22_report_failed)]
    counts += [texts.k21_withheld(PLUGIN, 4, kind) for kind in texts.Withheld]
    gate_texts: list[Callable[..., str]] = [texts.k30_gates_headline, texts.k31_check, texts.k32_timed_out]
    gates = [tool_line(function) for function in gate_texts]
    write_section(monkeypatch, "counts", "\n".join(counts))
    write_section(monkeypatch, "gates", "\n".join(gates))


def test_no_false_alarm_on_the_output_of_the_other_tools(
    repo: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    write_tool_output(monkeypatch)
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


def test_a_project_word_of_the_tools_fixed_output_is_no_hit(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """Top-level folders `project` and `report` and a branch `effect`, words of the lines `counts` and
    `gates` print, which the session writes as they are: the file is green, and so are the same words in
    another section, which is the price."""
    root = make_repository(tmp_path / "words", ("project", "report"), ("effect",))
    monkeypatch.chdir(root)
    write_tool_output(monkeypatch)
    assert checked(capsys)[0] == 0
    write_section(monkeypatch, "friction", "the project's effect report, and the projects, reports, effects")
    assert checked(capsys)[0] == 0
    assert {"project", "report", "effect"} <= check.FIXED


def test_a_word_of_a_text_that_never_reaches_the_file_is_a_hit(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """Top-level folders `calendar` and `repository`, words that stand only in texts of `counts` and `gates`
    the session never writes into the file, a refusal and a could-not-run fix: both are hits in a body."""
    root = make_repository(tmp_path / "unwritten", ("calendar", "repository"), ())
    monkeypatch.chdir(root)
    write_section(monkeypatch, "friction", "the calendar and the repository")
    assert red_lines(checked(capsys)[1]) == [
        "RED: line 17, section friction: top-level name 'calendar'",
        "RED: line 17, section friction: top-level name 'repository'",
    ]


def test_a_word_of_a_clause_printed_only_for_a_count_above_zero_is_no_hit(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """Top-level folders `passed` and `characters`, words of the clauses K20 and K30 print only where a
    plugin was passed over or a check not started: the tools' lines with those clauses are no hit."""
    root = make_repository(tmp_path / "clauses", ("passed", "characters"), ())
    monkeypatch.chdir(root)
    write_section(monkeypatch, "counts", tool_line(texts.k20_counts_headline))
    write_section(monkeypatch, "gates", tool_line(texts.k30_gates_headline))
    code, out, _ = checked(capsys)
    assert code == 0, out
    assert "other(s) passed over" in tool_line(texts.k20_counts_headline)
    assert "at most 64 characters" in tool_line(texts.k30_gates_headline)


def test_a_word_that_ends_in_s_takes_es_and_not_s(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """An author named Clas: the name is a hit, and `class` is not, since a word that ends in `s` takes no
    `s` after it. A top-level folder `glass`: `glasses` is a hit, since such a word takes an `es`."""
    root = make_repository(tmp_path / "plural", ("glass",), ())
    who = ("-c", "user.name=Clas Ohlson", "-c", "user.email=co@example.invalid")
    git(root, *who, "commit", "--allow-empty", "-qm", "x")
    monkeypatch.chdir(root)
    write_section(monkeypatch, "answers", "the class ran; the classes ran")
    assert checked(capsys)[0] == 0
    write_section(monkeypatch, "answers", "Clas said so")
    assert red_lines(checked(capsys)[1]) == ["RED: line 21, section answers: author 'Clas'"]
    write_section(monkeypatch, "answers", "the glasses ran")
    assert red_lines(checked(capsys)[1]) == ["RED: line 21, section answers: top-level name 'glasses'"]


def test_a_word_in_a_slot_of_the_tools_output_is_a_hit(
    repo: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """The variable slots stay searched: a plugin named after the repository."""
    write_section(monkeypatch, "gates", tool_line(texts.k31_check, plugin="orchard@market"))
    assert "RED: line 13, section gates: repository name 'orchard'\n" in checked(capsys)[1]


# ---------------------------------------------------------------- the lines write makes are never searched


def test_the_lines_write_makes_are_skipped_and_a_body_is_searched(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """A repository whose top-level folder and branches are named like the frame's words: a fresh file has no
    hit, since no line write makes is searched; the same words in a body are hits. The stop list and the
    fixed words are emptied, since they hold section names, which would hide the body's hits too; `tools`
    stands in the version line and on no list, so it shows the skip with the lists as they ship."""
    root = make_repository(tmp_path / "frame", ("tasks",), ("setup", "tools", "Feedback"))
    monkeypatch.chdir(root)
    monkeypatch.setattr(check, "STOP", frozenset())
    monkeypatch.setattr(check, "FIXED", frozenset())
    write_section(monkeypatch, "run", "")
    assert checked(capsys)[0] == 0
    write_section(monkeypatch, "run", "tasks, setup and tools; Feedback")
    code, out, _ = checked(capsys)
    assert code == 2
    assert [line for line in out.splitlines() if line.startswith("RED: ")] == [
        "RED: line 7, section run: top-level name 'tasks'",
        "RED: line 7, section run: branch name 'setup'",
        "RED: line 7, section run: branch name 'tools'",
        "RED: line 7, section run: branch name 'Feedback'",
    ]
    monkeypatch.undo()
    monkeypatch.chdir(root)
    write_section(monkeypatch, "run", "")
    assert checked(capsys)[0] == 0
    write_section(monkeypatch, "run", "the tools ran")
    assert checked(capsys)[1].startswith("RED: line 7, section run: branch name 'tools'\n")


# ---------------------------------------------------------------- every kind is caught


@pytest.mark.parametrize(
    ("kind", "word", "other_case", "longer"),
    [
        (texts.Hit.REPOSITORY, "orchard", "ORCHARD", "orchardist"),
        (texts.Hit.TOP_LEVEL, "pantry", "Pantry", "pantryman"),
        (texts.Hit.REMOTE, "quillwork", "QuillWork", "quillworker"),
        (texts.Hit.REMOTE, "mirrorhost", "MirrorHost", "mirrorhoster"),
        (texts.Hit.REMOTE, "forge.quillwork.invalid", "Forge.Quillwork.INVALID", "forgery.invalid"),
        (texts.Hit.REMOTE, "forge", "FORGE", "forgery"),
        (texts.Hit.BRANCH, "lantern-room", "Lantern-Room", "the-lantern-room"),
        (texts.Hit.AUTHOR, "Lovelace", "LOVELACE", "Lovelacean"),
        (texts.Hit.AUTHOR, "engine.invalid", "Engine.Invalid", "engineer.invalid"),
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
        assert f"RED: line {line}, section run: {kind} '" in out, out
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
        f"RED: line 19, section worked: repository name 'ORCHARD'\n{WHY}"
        f"RED: line 19, section worked: remote 'ORCHARD'\n{WHY}"
        f"RED: line 19, section worked: address 'someone@example.net'\n{WHY}"
        f"RED: line 19, section worked: link 'https://example.net'\n{WHY}"
        "check: 4 hit(s); the file is not ready to send\n"
    )


def test_the_stop_list_and_the_kit_prefix_are_not_hits(
    repo: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """The repository has a folder `docs`, branches under `feature` and `work`, a branch `const-trial`, and a
    remote `origin`: none is a hit."""
    write_section(monkeypatch, "answers", "docs, feature, work, const-trial, origin, main, HEAD, Ada, ada")
    assert checked(capsys)[0] == 0


def red_lines(out: str) -> list[str]:
    return [line for line in out.splitlines() if line.startswith("RED: ")]


def test_a_body_line_that_starts_with_a_hash_is_searched(
    repo: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    write_section(monkeypatch, "friction", "## pantry\n# pantry ##")
    assert red_lines(checked(capsys)[1]) == [
        "RED: line 17, section friction: top-level name 'pantry'",
        "RED: line 18, section friction: top-level name 'pantry'",
    ]


HEAD_FIX = (
    "  why: the feedback file carries the kit's words alone, since the project's details are confidential\n"
    "  fix: write every section again with write into a new file, since write never puts a word there, then"
    " run check again\n"
)


def test_the_version_line_is_skipped_only_at_its_place_and_with_a_version(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """A branch `tools` and a folder `pantry`: the version line at its own place, with a version in it, is not
    searched; a word in the version's place, or a version line elsewhere in the head, is."""
    root = make_repository(tmp_path / "head", ("pantry",), ("tools",))
    monkeypatch.chdir(root)
    write_section(monkeypatch, "run", "")
    made_by = "Made by the feedback tools of constitution-layer-kit {}."
    lines = (root / FILE).read_text(encoding="utf-8").split("\n")
    for version in ("2.10.0", "2.10.0rc1", "3.0.0.dev2", "1.2.post3"):
        lines[2] = made_by.format(version)
        (root / FILE).write_text("\n".join(lines), encoding="utf-8")
        assert checked(capsys)[0] == 0, version
    lines[2] = made_by.format("pantry")
    (root / FILE).write_text("\n".join(lines), encoding="utf-8")
    assert checked(capsys) == (
        2,
        f"RED: line 3, the head, above the first section: branch name 'tools'\n{HEAD_FIX}"
        f"RED: line 3, the head, above the first section: top-level name 'pantry'\n{HEAD_FIX}"
        "check: 2 hit(s); the file is not ready to send\n",
        "",
    )
    lines[2] = made_by.format("2.10.0")
    lines.insert(3, made_by.format("pantry"))
    (root / FILE).write_text("\n".join(lines), encoding="utf-8")
    assert red_lines(checked(capsys)[1]) == [
        "RED: line 4, the head, above the first section: branch name 'tools'",
        "RED: line 4, the head, above the first section: top-level name 'pantry'",
    ]


def test_a_private_forge_s_host_is_searched_and_the_public_ones_are_not(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """A host whose first label is `gitlab` is the host of a private forge, which holds an owner's name."""
    root = make_repository(tmp_path / "forges", (), ())
    git(root, "remote", "add", "work", "git@gitlab.initech.invalid:quillwork/orchard.git")
    git(root, "remote", "add", "public", "https://github.com/quillwork/orchard.git")
    monkeypatch.chdir(root)
    write_section(monkeypatch, "run", "initech; gitlab.initech.invalid; github.com and gitlab.com")
    assert red_lines(checked(capsys)[1]) == [
        "RED: line 7, section run: remote 'initech'",
        "RED: line 7, section run: remote 'gitlab.initech.invalid'",
    ]


@pytest.mark.parametrize(
    ("word", "kind"),
    [
        ("King", texts.Hit.AUTHOR),
        ("Noel", texts.Hit.AUTHOR),
        ("analytical-engine", texts.Hit.AUTHOR),
        ("analytical-engine.invalid", texts.Hit.AUTHOR),
        ("quince", texts.Hit.TAG),
        ("PAY-1234", texts.Hit.BRANCH),
        ("batches", texts.Hit.TOP_LEVEL),
        ("lanterns", texts.Hit.BRANCH),
    ],
)
def test_names_hosts_tags_tickets_and_plurals_are_caught(
    word: str,
    kind: texts.Hit,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """A double surname gives two words, an address its host, a tag its parts, a branch part its ticket id,
    and every word its plural."""
    branches = ("feature/PAY-1234-fix-login", "feature/add-user-login", "lantern")
    root = make_repository(tmp_path / "wide", ("batch",), branches)
    who = ("-c", "user.name=Ada King-Noel", "-c", "user.email=ada@analytical-engine.invalid")
    git(root, *who, "commit", "--allow-empty", "-qm", "x")
    git(root, "tag", "release/quince")
    monkeypatch.chdir(root)
    write_section(monkeypatch, "run", f"said {word} here")
    assert red_lines(checked(capsys)[1]) == [f"RED: line 7, section run: {kind} '{word}'"]


PUNCTUATED = (
    "Smith, Johnathan",
    "Dr. Ferdinand (Fred) Kowalczyk",
    "O'Brien-Nakamura, Siobhán",
    "Ann-(Beatrix) Smythe",
    "Lee, Ann",
    "Jdoe_ Kowalski",
    "Ann -Fredo-",
    "Mainz Smythe-",
)


def punctuated_repository(root: Path) -> Path:
    """A repository with one commit by each author of `PUNCTUATED`, names with punctuation around a word."""
    make_repository(root, (), ())
    for n, name in enumerate(PUNCTUATED):
        who = ("-c", f"user.name={name}", "-c", f"user.email=writer{n}@example.invalid")
        git(root, *who, "commit", "--allow-empty", "-qm", "x")
    return root


@pytest.mark.parametrize(
    "word",
    ["Smith", "Johnathan", "Ferdinand", "Fred", "Kowalczyk", "O'Brien", "Nakamura", "Siobhán", "Beatrix"],
)
def test_a_word_of_a_name_is_a_hit_without_the_punctuation_around_it(
    word: str, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """`Smith,` gives `Smith` and `(Fred)` gives `Fred`; `O'Brien-Nakamura,` gives `O'Brien` and `Nakamura`,
    since only the punctuation at a word's two ends is taken off; `Ann-(Beatrix)` gives `Beatrix`, since
    each part between `-` has its own ends taken off too."""
    monkeypatch.chdir(punctuated_repository(tmp_path / "names"))
    write_section(monkeypatch, "run", f"said {word} here")
    assert red_lines(checked(capsys)[1]) == [f"RED: line 7, section run: author '{word}'"]


@pytest.mark.parametrize("word", ["Lee,", "Jdoe_", "-Fredo-", "Smythe-"])
def test_a_word_of_a_name_as_it_is_written_is_still_a_hit(
    word: str, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """A word and its parts are kept as written beside their stripped forms: the whole-word bound reads `_`
    and `-` as part of a word, so `Jdoe` cannot find `Jdoe_`, and `Lee` is under 4 characters."""
    monkeypatch.chdir(punctuated_repository(tmp_path / "names"))
    write_section(monkeypatch, "run", f"said {word} here")
    assert red_lines(checked(capsys)[1]) == [f"RED: line 7, section run: author '{word}'"]


@pytest.mark.parametrize("word", ["Dr", "Brien"])
def test_dr_is_too_short_and_brien_alone_is_no_hit_since_the_apostrophe_inside_o_brien_stays(
    word: str, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """`Dr.` gives `Dr`, under 4 characters and dropped; the `'` inside `O'Brien` is no punctuation around
    a word, so `O'Brien` is searched whole and `Brien` alone is no hit."""
    monkeypatch.chdir(punctuated_repository(tmp_path / "names"))
    write_section(monkeypatch, "run", f"said {word} here")
    assert checked(capsys)[0] == 0


def test_a_branch_part_is_not_split_at_its_hyphens(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    root = make_repository(tmp_path / "split", (), ("feature/add-user-login", "work/text_edit"))
    monkeypatch.chdir(root)
    write_section(monkeypatch, "run", "the user can add a login; the text and the edit")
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
    for path, reason in (
        (str(Path("private", "none.md")), "No such file or directory"),
        ("private", "Is a directory"),
    ):
        assert checked(capsys, path) == (
            1,
            "",
            f"BROKEN: check: {path} cannot be read ({reason}) — fix: name with --file the feedback file that"
            f" write made, one that you may read\n{K3}",
        )


@pytest.mark.skipif(os.geteuid() == 0, reason="the system lets root read any file")
def test_a_file_the_system_will_not_let_be_read(
    repo: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    write_section(monkeypatch, "run", "x")
    (repo / FILE).chmod(0o200)
    try:
        assert checked(capsys) == (
            1,
            "",
            f"BROKEN: check: {FILE} cannot be read (Permission denied) — fix: name with --file the feedback"
            f" file that write made, one that you may read\n{K3}",
        )
    finally:
        (repo / FILE).chmod(0o600)


def test_a_path_with_no_git_ends_in_a_designed_line(tmp_path: Path, repo: Path) -> None:
    (repo / "private" / "feedback.md").write_text("# Feedback on the constitution kit\n", encoding="utf-8")
    empty = tmp_path / "no-git"
    empty.mkdir()
    env = {k: v for k, v in os.environ.items() if k not in REPOSITORY_VARIABLES}
    env.update(PYTHONPATH=str(SHARED), PATH=str(empty))
    done = subprocess.run(
        [sys.executable, "-m", "constitution_layer_kit.feedback", "check", "--file", FILE],
        capture_output=True,
        env=env,
        cwd=repo,
        timeout=60,
        check=False,
    )
    assert done.returncode == 1, done.stderr
    assert b"Traceback" not in done.stderr
    assert b"needs git on PATH" in done.stderr
    assert done.stderr.endswith(K3.encode())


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
        " failed: fatal: bad object refs/heads/broken — fix: outside this session, a person runs that call in"
        f" the current folder and repairs what its message names; then run check again\n{K3}"
    )


@pytest.mark.parametrize(
    ("argv", "detail"),
    [
        (["check"], "the following arguments are required: --file"),
        (["check", "--file", FILE, "--section", "run"], "unrecognized arguments: --section run"),
        (["check", "--file"], "argument --file: expected one argument"),
        (["check", "--file", FILE, "--file=other.md"], "argument --file: given more than once"),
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
    assert out.endswith("it writes no file itself, and it cannot catch a secret told in other words\n")
