"""What a person is told where the copy of the last commit is not the project as it stands: files that wait
for a commit, a project with no commit at all, and a folder that is no checkout. Each expected text is typed
by hand, and none holds a line of git's own."""

from __future__ import annotations

import os
import subprocess
from collections.abc import Callable, Iterator
from pathlib import Path

import pytest
from constitution_layer_kit.diagnose import edits, place, runs
from constitution_layer_kit.diagnose.model import Check, Seen
from constitution_layer_kit.diagnose.project import Project
from constitution_layer_kit.errors import ConfigurationFailure
from constitution_layer_kit.testing.player import PROGRAM
from constitution_layer_kit.testing.small_project import Small
from probe import small_with

HEADING = "What this run could not see here:"
SCOPE = "The module's scripts, its scan among them, run in a copy of the last commit"
MAY_NOT_HOLD = "good or bad, may not hold for the project as it is now."
NO_COMMIT = (
    "  - The project has no commit yet on its current branch. The module's scripts, its scan among them, run"
    " in a copy of the last commit, so here they see no file of the project save `constitution.yaml`. What a"
    f" script says, {MAY_NOT_HOLD} Once the files are committed, a new run sees them."
)
NO_SCENARIO = (
    "BROKEN: kit-probe: the project has no commit yet on its current branch, and a scenario plays in a copy"
    " of the last commit — fix: make the first commit, then run this again; the checks need no commit:"
    " diagnose.sh --checks"
)


def waiting(named: str) -> str:
    return (
        f"  - {SCOPE}. The copy does not hold these files as they are now: {named}. So what a script says,"
        f" {MAY_NOT_HOLD} Once they are committed, a new run sees them."
    )


def looks_in_the_copy(project: Project) -> Iterator[Seen]:
    """A check that runs something in the copy, as one that runs the module's scan does. It sees nothing."""
    assert project.copy.is_dir()
    yield from ()


def asks_the_history(project: Project) -> Iterator[Seen]:
    project.git("log", "-1")
    yield from ()


def asks_an_unknown_name(project: Project) -> Iterator[Seen]:
    project.git("rev-parse", "no-such-name")
    yield from ()


def asks_for_the_files(project: Project) -> Iterator[Seen]:
    assert project.tracked
    yield from ()


def asks_the_copy(project: Project) -> Iterator[Seen]:
    project.in_copy("rev-parse", "HEAD")
    yield from ()


COPY = Check("D1", "what runs in the copy", looks_in_the_copy)


@pytest.fixture
def small(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Small:
    """One commit, with every kind of thing that git can call changed still to come."""
    found = small_with(tmp_path.resolve(), monkeypatch)
    for path in ("changed.md", "gone.md", "moved.md"):
        found.write(path, f"{path}\n")
    found.write(".gitignore", "ignored.md\n")
    found.dials()
    found.commit("one")
    return found


def unborn(small: Small) -> None:
    """The project before its first commit, with a file that is staged and one that is not."""
    (small.root / ".git").rename(small.home / "before")
    small.git("init", "-q", "-b", "main")
    small.git("add", "changed.md")


# ---------------------------------------------------------------- files that wait for a commit


def test_a_file_that_waits_is_named(small: Small) -> None:
    """Each alone: changed, changed and staged, new, new and staged, deleted, and moved, by both its names."""

    def change(small: Small) -> None:
        small.write("changed.md", "as it is now\n")

    def staged(small: Small) -> None:
        change(small)
        small.git("add", "changed.md")

    def new(small: Small) -> None:
        small.write("docs/new.md", "new\n")

    def new_staged(small: Small) -> None:
        new(small)
        small.git("add", "docs/new.md")

    states: dict[Callable[[Small], object], str] = {
        change: "`changed.md`",
        staged: "`changed.md`",
        new: "`docs/new.md`",
        new_staged: "`docs/new.md`",
        lambda small: (small.root / "gone.md").unlink(): "`gone.md`",
        lambda small: small.git("mv", "moved.md", "to.md"): "`moved.md`, `to.md`",
    }
    for state, named in states.items():
        state(small)
        report = small.report(COPY)
        assert report[2:4] == [HEADING, waiting(named)]
        small.git("reset", "-q", "--hard")
        small.git("clean", "-q", "-f", "-d")


def test_names_are_cut_after_five(small: Small) -> None:
    for number in range(7):
        small.write(f"n{number}.md", "new\n")
    report = small.report(COPY, COPY)
    named = "`n0.md`, `n1.md`, `n2.md`, `n3.md`, `n4.md`, and 2 more"
    assert [line for line in report if SCOPE in line] == [waiting(named)]


def test_nothing_waits(small: Small) -> None:
    """The dials file and Claude Code's local settings are in the copy as they stand, and a file that git
    ignores is no change. Where no check used the copy, nothing was read at the last commit."""
    small.dials(coverage=[])
    small.write(".claude/settings.local.json", "{}")
    small.write("ignored.md", "x\n")
    assert HEADING not in small.report(COPY)
    small.write("changed.md", "as it is now\n")
    assert HEADING not in small.report(Check("D2", "no copy", lambda _: iter(())))


def test_a_copy_and_a_run_say_it_too(small: Small) -> None:
    small.write("changed.md", "as it is now\n")
    with small.opened() as project:
        copy = edits.copy_to(project, small.home / "try")
        assert [f"  - {text}" for text in project.limits] == [waiting("`changed.md`")]
        assert (copy / "changed.md").read_text() == "changed.md\n"
    with small.opened() as project:
        assert [f"  - {text}" for text in place.prepare(project).limits] == [waiting("`changed.md`")]


def test_what_waits_is_asked_with_no_filter(small: Small) -> None:
    """Git starts no filter to tell what waits, and leaves its index as it is."""
    ran = small.home / "ran"
    small.write(".gitattributes", "*.md filter=own\n")
    small.commit("a filter")
    small.git("config", "filter.own.clean", f"touch '{ran}'; cat")
    # Of the same length and another time: only then does git read the text of the file, through the filter.
    os.utime(small.write("changed.md", "CHANGED.md\n"), (1, 1))
    index = (small.root / ".git/index").read_bytes()
    assert any("`changed.md`" in line for line in small.report(COPY))
    assert (ran.exists(), (small.root / ".git/index").read_bytes() == index) == (False, True)
    small.git("status")
    assert ran.exists(), "the control: git starts the filter where nothing holds it"


# ---------------------------------------------------------------- a project with no commit


def test_checks_with_no_commit(small: Small) -> None:
    unborn(small)
    history = Check("D2", "the history", asks_the_history)
    of_the_copy = Check("D3", "the copy's history", asks_the_copy)
    reason = "  could not run: the project has no commit yet on its current branch, so git has no history to"
    assert small.report(COPY, history, of_the_copy) == [
        "D1  what runs in the copy",
        "  ran, nothing to report",
        "D2  the history",
        f"{reason} look at",
        "D3  the copy's history",
        f"{reason} look at",
        HEADING,
        NO_COMMIT,
        "1 of 3 checks ran, 2 could not, 0 had nothing to look at. finding: 0, fact: 0, relay: 0",
    ]


def test_scenarios_where_a_file_waits(small: Small) -> None:
    """A scenario may find no target since the copy does not hold a file, so the list names it."""
    small.write("changed.md", "changed\n")
    said: list[str] = []
    with small.opened() as project, pytest.MonkeyPatch.context() as patch:
        patch.setattr("constitution_layer_kit.diagnose.fence.tried", lambda _: None)
        patch.setattr("constitution_layer_kit.diagnose.tools.claude", lambda *_: (PROGRAM, ()))
        runs.offered(project, small.diagnosed.handed, said.append)
    assert said[-3].split("\n") == [HEADING, waiting("`changed.md`")]


def test_scenarios_with_no_commit(small: Small) -> None:
    """The list of the scenarios and a run give the same line, and the list gives no price."""
    unborn(small)
    said: list[str] = []
    with small.opened() as project, pytest.MonkeyPatch.context() as patch:
        patch.setattr("constitution_layer_kit.diagnose.fence.tried", lambda _: None)
        with pytest.raises(ConfigurationFailure) as listed:
            runs.offered(project, small.diagnosed.handed, said.append)
        with pytest.raises(ConfigurationFailure) as run:
            place.prepare(project)
        assert project.homes == []
    assert (said, listed.value.broken.render()) == ([], NO_SCENARIO)
    assert run.value.broken.render() == NO_SCENARIO


def test_another_failure_of_git_stays_told(small: Small) -> None:
    """With a commit, or where the command asks for none, the first line of git is the best that is known."""
    unknown = small.report(Check("D1", "a name", asks_an_unknown_name))
    assert unknown[1].startswith("  could not run: git rev-parse failed: fatal: ")
    unborn(small)
    (small.root / ".git/index").write_text("no index")
    files = small.report(Check("D1", "the files", asks_for_the_files))
    assert files[1].startswith("  could not run: git ls-files failed: ")


# ---------------------------------------------------------------- no checkout


@pytest.mark.parametrize("bare", [False, True])
def test_a_folder_that_is_no_checkout(small: Small, bare: bool) -> None:
    folder = small.home / "elsewhere"
    folder.mkdir()
    if bare:
        subprocess.run(["git", "init", "-q", "--bare", str(folder)], check=True)
    with pytest.raises(ConfigurationFailure) as refused, small.opened(at=folder):
        pass
    assert refused.value.broken.render() == (
        f"BROKEN: kit-probe: the project at {folder} cannot be read: no git repository is checked out there,"
        " nor in a folder above it — fix: name a folder of a git repository that git can read there, or run"
        " it from inside one"
    )
