"""The feedback tool ``tasks``: the main branch's finished units of work, read from git, with nothing changed.
Each test builds its own repository in pytest's temporary folder, with fixed author and committer dates set
through the environment and no configuration of the machine's own. Run from the kit's top folder with the
source first on the path, never the installed package: ``PYTHONPATH=shared python3 -m pytest shared/tests
-W error``."""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

import pytest
from constitution_layer_kit.feedback.__main__ import main

SHARED = Path(__file__).resolve().parent.parent  # the folder that holds the package's source
# Typed by hand, as every text below is: an expectation built by a text's own function hides its defect.
ENTRY = "python3 -m constitution_layer_kit.feedback"
FIRST = (
    "TASKS: for the session's eyes only — no subject and no commit id below may go into the feedback file;"
    " describe each task there by its T-number, in general words"
)
CLOSING = "BROKEN: the feedback tool tasks could not run — nothing was done; the line above says why"
USAGE = (
    f"usage: {ENTRY} tasks [--since <YYYY-MM-DD>] [--limit <n>] [--help]\n"
    "  lists the newest finished tasks of the main branch from git, newest first, and changes nothing:"
    " a merge with the commits it brought in, or a single commit\n"
    "  --since  only the tasks committed on that day or later; the whole history when not given\n"
    "  --limit  at most that many tasks, a whole number from 1 to 100; 10 when not given\n"
)
REFUSED = (
    "BROKEN: tasks takes no argument '{}', since it reads only a period and a limit — fix: run"
    f" {ENTRY} tasks with --since <YYYY-MM-DD>, --limit <n>, both or neither, or {ENTRY} tasks --help"
)
BAD_SINCE = (
    "BROKEN: tasks: --since takes a calendar date as YYYY-MM-DD, not {}, since the period starts on that day"
    f" — fix: run {ENTRY} tasks --since with a day that exists, such as 2026-01-31, or leave --since out for"
    " the whole history"
)
BAD_LIMIT = (
    "BROKEN: tasks: --limit takes a whole number from 1 to 100, not {}, since a longer list is more than a"
    f" session reads closely — fix: run {ENTRY} tasks --limit with a number such as 20, or leave --limit out"
    " for 10"
)
NO_REPOSITORY = (
    "BROKEN: tasks: the current folder is in no git repository — fix: run tasks from the top folder of the"
    " project's clone"
)
NO_GIT = (
    "BROKEN: tasks needs git on PATH, since it reads the history from git alone — fix: install git"
    " (https://git-scm.com/downloads), then run tasks again"
)


@pytest.fixture(autouse=True)
def _no_machine_git(monkeypatch: pytest.MonkeyPatch) -> None:
    """Every git call of a test, the tool's own included, reads none of the machine's git configuration and
    none of the variables that name a repository."""
    for name in [name for name in os.environ if name.startswith("GIT_")]:
        monkeypatch.delenv(name)
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", os.devnull)
    monkeypatch.setenv("GIT_CONFIG_NOSYSTEM", "1")
    for role in ("AUTHOR", "COMMITTER"):
        monkeypatch.setenv(f"GIT_{role}_NAME", "Fixture Writer")
        monkeypatch.setenv(f"GIT_{role}_EMAIL", "writer@fixture.invalid")


class Repo:
    """A scratch repository whose every commit carries the fixed date of the day of January 2026 it is
    given."""

    def __init__(self, folder: Path, branch: str = "main") -> None:
        self.top = Path(os.path.realpath(folder))
        self.top.mkdir(parents=True, exist_ok=True)
        self.git("init", "-q", "-b", branch)

    def git(self, *args: str, day: int = 1) -> str:
        stamp = f"2026-01-{day:02d}T12:00:00+0000"
        env = {**os.environ, "GIT_AUTHOR_DATE": stamp, "GIT_COMMITTER_DATE": stamp}
        done = subprocess.run(
            ["git", *args], cwd=self.top, env=env, capture_output=True, text=True, check=False
        )
        assert done.returncode == 0, done.stderr
        return done.stdout

    def commit(self, subject: str, day: int, files: dict[str, str | None]) -> str:
        """Writes each file, or removes it where its text is None, and commits all of it: the new id."""
        for name, text in files.items():
            if text is None:
                (self.top / name).unlink()
            else:
                (self.top / name).write_text(text, encoding="utf-8")
        self.git("add", "-A")
        self.git("commit", "-q", "--cleanup=verbatim", "-m", subject, day=day)
        return self.id("HEAD")

    def merge(self, branch: str, subject: str, day: int) -> str:
        self.git("merge", "-q", "--no-ff", "-m", subject, branch, day=day)
        return self.id("HEAD")

    def id(self, revision: str) -> str:
        return self.git("rev-parse", revision).strip()


class Runner:
    """The tool run through the feedback entry, standing in a folder."""

    def __init__(self, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> None:
        self.monkeypatch = monkeypatch
        self.capsys = capsys

    def __call__(self, folder: Path, *argv: str) -> tuple[int, str, str]:
        """The exit code, stdout and stderr of ``tasks`` with `argv`, run from `folder`."""
        self.monkeypatch.chdir(folder)
        self.capsys.readouterr()
        code = main(["tasks", *argv])
        printed = self.capsys.readouterr()
        return code, printed.out, printed.err


@pytest.fixture
def tasks(monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> Runner:
    return Runner(monkeypatch, capsys)


def listed(*lines: str) -> str:
    """What ``tasks`` prints for these task lines: the first line, then each."""
    return "\n".join((FIRST, *lines)) + "\n"


@pytest.fixture
def two_merges(tmp_path: Path) -> tuple[Repo, dict[str, str]]:
    """A main branch of a root commit, a merge of two commits, one plain commit, and a merge of three commits
    of which one adds a file that the next removes: the newest first, M2, P1, M1, C0."""
    repo = Repo(tmp_path / "two-merges")
    ids = {"C0": repo.commit("Start", 1, {"a.txt": "a\n"})}
    repo.git("checkout", "-q", "-b", "f1")
    repo.commit("First of f1", 2, {"b.txt": "b\n", "c.txt": "c\n"})
    repo.commit("Second of f1", 3, {"b.txt": "b, again\n"})
    repo.git("checkout", "-q", "main")
    ids["M1"] = repo.merge("f1", "Merge f1", 4)
    ids["P1"] = repo.commit("Plain change", 5, {"a.txt": "a, again\n", "d.txt": "d\n"})
    repo.git("checkout", "-q", "-b", "f2")
    repo.commit("First of f2", 6, {"e.txt": "e\n"})
    repo.commit("Second of f2", 7, {"f.txt": "f\n", "passing.txt": "gone soon\n"})
    repo.commit("Third of f2", 8, {"passing.txt": None, "g.txt": "g\n"})
    repo.git("checkout", "-q", "main")
    ids["M2"] = repo.merge("f2", "Merge f2", 9)
    return repo, ids


def _lines(ids: dict[str, str]) -> dict[str, str]:
    """The line of each task of `two_merges`, without its T-number."""
    return {
        "M2": f"{ids['M2'][:12]} 2026-01-09: 3 commit(s), 3 file(s): Merge f2",
        "P1": f"{ids['P1'][:12]} 2026-01-05: 1 commit(s), 2 file(s): Plain change",
        "M1": f"{ids['M1'][:12]} 2026-01-04: 2 commit(s), 2 file(s): Merge f1",
        "C0": f"{ids['C0'][:12]} 2026-01-01: 1 commit(s), 1 file(s): Start",
    }


def test_two_merges_and_a_plain_commit_are_four_exact_tasks(
    two_merges: tuple[Repo, dict[str, str]], tasks: Runner
) -> None:
    repo, ids = two_merges
    line = _lines(ids)
    assert tasks(repo.top) == (
        0,
        listed(f"T1 {line['M2']}", f"T2 {line['P1']}", f"T3 {line['M1']}", f"T4 {line['C0']}"),
        "",
    )


def test_a_history_with_no_merge_lists_each_commit(tmp_path: Path, tasks: Runner) -> None:
    repo = Repo(tmp_path / "no-merge")
    first = repo.commit("One", 1, {"a.txt": "a\n", "b.txt": "b\n", "c.txt": "c\n"})
    second = repo.commit("Two", 2, {"a.txt": "a, again\n"})
    third = repo.commit("Three", 3, {"b.txt": None, "d.txt": "d\n"})
    assert tasks(repo.top) == (
        0,
        listed(
            f"T1 {third[:12]} 2026-01-03: 1 commit(s), 2 file(s): Three",
            f"T2 {second[:12]} 2026-01-02: 1 commit(s), 1 file(s): Two",
            f"T3 {first[:12]} 2026-01-01: 1 commit(s), 3 file(s): One",
        ),
        "",
    )


def test_since_cuts_the_list_and_keeps_its_own_day(
    two_merges: tuple[Repo, dict[str, str]], tasks: Runner
) -> None:
    repo, ids = two_merges
    line = _lines(ids)
    assert tasks(repo.top, "--since", "2026-01-05") == (0, listed(f"T1 {line['M2']}", f"T2 {line['P1']}"), "")
    three = listed(f"T1 {line['M2']}", f"T2 {line['P1']}", f"T3 {line['M1']}")
    assert tasks(repo.top, "--since=2026-01-04") == (0, three, "")  # the period's first day is in it


def test_limit_keeps_the_newest(two_merges: tuple[Repo, dict[str, str]], tasks: Runner) -> None:
    repo, ids = two_merges
    line = _lines(ids)
    assert tasks(repo.top, "--limit", "2") == (0, listed(f"T1 {line['M2']}", f"T2 {line['P1']}"), "")
    assert tasks(repo.top, "--limit=1", "--since", "2026-01-01") == (0, listed(f"T1 {line['M2']}"), "")
    everything = listed(f"T1 {line['M2']}", f"T2 {line['P1']}", f"T3 {line['M1']}", f"T4 {line['C0']}")
    assert tasks(repo.top, "--limit", "100") == (0, everything, "")


def test_an_empty_period_is_a_note_and_exit_0(
    two_merges: tuple[Repo, dict[str, str]], tmp_path: Path, tasks: Runner
) -> None:
    repo, _ = two_merges
    assert tasks(repo.top, "--since", "2026-02-01") == (
        0,
        "note: no finished task on the main branch since 2026-02-01\n",
        "",
    )
    empty = Repo(tmp_path / "no-commit")
    assert tasks(empty.top) == (0, "note: no finished task on the main branch in the history\n", "")


def test_a_folder_in_no_repository_could_not_run(
    tmp_path: Path, tasks: Runner, monkeypatch: pytest.MonkeyPatch
) -> None:
    top = Path(os.path.realpath(tmp_path))
    plain = top / "plain"
    plain.mkdir()
    monkeypatch.setenv("GIT_CEILING_DIRECTORIES", str(top))  # git looks no higher than the test's folder
    assert tasks(plain) == (1, "", f"{NO_REPOSITORY}\n{CLOSING}\n")


def test_no_git_on_path_could_not_run(tmp_path: Path, tasks: Runner, monkeypatch: pytest.MonkeyPatch) -> None:
    repo = Repo(tmp_path / "repo")
    repo.commit("One", 1, {"a.txt": "a\n"})
    empty = tmp_path / "no-programs"
    empty.mkdir()
    monkeypatch.setenv("PATH", str(empty))
    assert tasks(repo.top) == (1, "", f"{NO_GIT}\n{CLOSING}\n")


def test_master_is_the_main_branch_where_it_is_the_only_branch(tmp_path: Path, tasks: Runner) -> None:
    repo = Repo(tmp_path / "master-only", branch="master")
    first = repo.commit("One", 1, {"a.txt": "a\n"})
    second = repo.commit("Two", 2, {"b.txt": "b\n"})
    repo.git("checkout", "-q", "--detach", first)  # the current HEAD is not the branch's tip
    assert tasks(repo.top, "--limit", "1") == (
        0,
        listed(f"T1 {second[:12]} 2026-01-02: 1 commit(s), 1 file(s): Two"),
        "",
    )


def test_main_comes_before_master_and_the_current_head(tmp_path: Path, tasks: Runner) -> None:
    repo = Repo(tmp_path / "both")
    on_main = repo.commit("On main", 1, {"a.txt": "a\n"})
    repo.git("branch", "master")
    repo.git("checkout", "-q", "master")
    repo.commit("On master", 2, {"b.txt": "b\n"})
    repo.git("checkout", "-q", "-b", "current")
    repo.commit("On current", 3, {"c.txt": "c\n"})
    assert tasks(repo.top, "--limit", "1") == (
        0,
        listed(f"T1 {on_main[:12]} 2026-01-01: 1 commit(s), 1 file(s): On main"),
        "",
    )


def test_origin_head_names_the_main_branch_over_the_current_one(tmp_path: Path, tasks: Runner) -> None:
    repo = Repo(tmp_path / "origin-head")
    repo.commit("On main", 1, {"a.txt": "a\n"})
    repo.git("checkout", "-q", "-b", "trunk")
    on_trunk = repo.commit("On trunk", 2, {"b.txt": "b\n"})
    repo.git("checkout", "-q", "main")
    repo.commit("Still on main", 3, {"c.txt": "c\n"})
    repo.git("update-ref", "refs/remotes/origin/trunk", on_trunk)
    repo.git("symbolic-ref", "refs/remotes/origin/HEAD", "refs/remotes/origin/trunk")
    assert repo.git("symbolic-ref", "--short", "HEAD").strip() == "main"  # the current branch is another
    assert tasks(repo.top, "--limit", "1") == (
        0,
        listed(f"T1 {on_trunk[:12]} 2026-01-02: 1 commit(s), 1 file(s): On trunk"),
        "",
    )
    repo.git("update-ref", "-d", "refs/remotes/origin/trunk")  # origin/HEAD now leads nowhere: main stands
    assert tasks(repo.top, "--limit", "1")[1].splitlines()[1].endswith(": Still on main")


def test_the_current_head_is_the_main_branch_where_nothing_else_is(tmp_path: Path, tasks: Runner) -> None:
    repo = Repo(tmp_path / "head-only", branch="trunk")
    only = repo.commit("Only", 1, {"a.txt": "a\n"})
    assert tasks(repo.top) == (0, listed(f"T1 {only[:12]} 2026-01-01: 1 commit(s), 1 file(s): Only"), "")


def test_a_subject_is_escaped_and_cut(tmp_path: Path, tasks: Runner) -> None:
    repo = Repo(tmp_path / "subject")
    start = "Tab\there, escape \x1b[0m, backslash \\ then "
    subject = start + "z" * (200 - len(start))
    commit = repo.commit(subject, 1, {"a.txt": "a\n"})
    kept = 80 - len(start)
    shown = "Tab\\there, escape \\x1b[0m, backslash \\\\ then " + "z" * kept + "… [200 characters]"
    code, out, err = tasks(repo.top)
    assert (code, err) == (0, "")
    assert out == listed(f"T1 {commit[:12]} 2026-01-01: 1 commit(s), 1 file(s): {shown}")
    assert "\t" not in out and "\x1b" not in out


@pytest.mark.parametrize(
    ("argv", "text"),
    [
        (["--loud"], REFUSED.format("--loud")),
        (["--since", "2026-02-30"], BAD_SINCE.format("'2026-02-30'")),
        (["--since", "20260101"], BAD_SINCE.format("'20260101'")),
        (["--since=2026-1-5"], BAD_SINCE.format("'2026-1-5'")),
        (["--since"], BAD_SINCE.format("no value")),
        (["--limit", "0"], BAD_LIMIT.format("'0'")),
        (["--limit", "101"], BAD_LIMIT.format("'101'")),
        (["--limit", "ten"], BAD_LIMIT.format("'ten'")),
        (["--limit=-1"], BAD_LIMIT.format("'-1'")),
        (["--limit"], BAD_LIMIT.format("no value")),
        (["--limit", "5", "extra"], REFUSED.format("extra")),
    ],
)
def test_each_refusal_teaches_and_exits_1(
    argv: list[str], text: str, two_merges: tuple[Repo, dict[str, str]], tasks: Runner
) -> None:
    repo, _ = two_merges
    assert tasks(repo.top, *argv) == (1, "", f"{text}\n{CLOSING}\n")


@pytest.mark.parametrize("argv", [["--help"], ["-h"], ["--limit", "5", "--help"]])
def test_help_prints_the_usage(argv: list[str], tmp_path: Path, tasks: Runner) -> None:
    assert tasks(tmp_path, *argv) == (0, USAGE, "")


def _state(repo: Repo) -> tuple[str, str, bytes, bytes]:
    """What a write would change, each read without a write of its own: the status, the refs, the index's
    bytes and the configuration's bytes."""
    status = repo.git("--no-optional-locks", "status", "--porcelain=v2", "--branch")
    return (
        status,
        repo.git("for-each-ref"),
        (repo.top / ".git" / "index").read_bytes(),
        (repo.top / ".git" / "config").read_bytes(),
    )


def test_tasks_changes_nothing(two_merges: tuple[Repo, dict[str, str]], tasks: Runner) -> None:
    repo, _ = two_merges
    (repo.top / "untracked.txt").write_text("untracked\n", encoding="utf-8")
    (repo.top / "a.txt").write_text("staged\n", encoding="utf-8")
    repo.git("add", "a.txt")
    (repo.top / "b.txt").write_text("unstaged\n", encoding="utf-8")
    touched = repo.top / "c.txt"  # same text, a later time: a refresh of the index would rewrite its entry
    os.utime(touched, (touched.stat().st_atime + 100, touched.stat().st_mtime + 100))
    before = _state(repo)
    assert before[0].count("\n? untracked.txt") == 1 and "\n1 M. " in before[0] and "\n1 .M " in before[0]
    code, out, err = tasks(repo.top)
    assert (code, err) == (0, "") and out.startswith(FIRST + "\nT1 ")
    assert _state(repo) == before
    # The control: a call that may take the index's lock rewrites it here, so the comparison above can fail.
    repo.git("status", "--porcelain=v2")
    assert (repo.top / ".git" / "index").read_bytes() != before[2]


def test_the_entry_runs_tasks_as_a_module(two_merges: tuple[Repo, dict[str, str]]) -> None:
    repo, ids = two_merges
    env = dict(os.environ)
    env["PYTHONPATH"] = str(SHARED)
    done = subprocess.run(
        [sys.executable, "-m", "constitution_layer_kit.feedback", "tasks", "--limit", "1"],
        capture_output=True,
        text=True,
        env=env,
        cwd=repo.top,
        timeout=60,
        check=False,
    )
    assert (done.returncode, done.stderr) == (0, "")
    assert done.stdout == listed(f"T1 {_lines(ids)['M2']}")
