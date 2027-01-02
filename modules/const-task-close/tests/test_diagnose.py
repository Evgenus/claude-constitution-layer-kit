"""Fixtures of the checks of the module's setup, D1 to D16, and of the shared runner that makes them.

Each item plays several cases, each on a small project of its own; a failure names its case. For each check a
case shows the fault and another shows its absence. The cases of the shared half hold its promises: the real
checkout is only read, nothing of the project runs, and a check that could not look is never counted as good.

No case reads the person's own git configuration or Claude Code folder: each small project names its own. The
`python3` that the module's scripts meet there imports the shared package of this tree, as a session's does
where the package is installed."""

from __future__ import annotations

import json
import os
import re
import shutil
import signal
import subprocess
import sys
import tempfile
import threading
import time
from collections.abc import Callable, Iterator, Mapping
from dataclasses import replace
from functools import partial
from pathlib import Path

import pytest
from constitution_layer_kit import identity
from constitution_layer_kit.diagnose import claude, copying, files, processes, project, report
from constitution_layer_kit.diagnose.model import (
    Check,
    CouldNotRun,
    Kind,
    Looked,
    NothingToLookAt,
    Seen,
)
from constitution_layer_kit.diagnose.project import Project
from constitution_layer_kit.errors import ConfigurationFailure
from constitution_layer_kit.model import Mode
from constitution_layer_kit.testing import accepting, small_project
from constitution_layer_kit.testing.acceptance import item
from constitution_layer_kit.testing.harness import SHARED, Result, fake_program
from constitution_layer_kit.testing.small_project import (
    Diagnosed,
    idle,
    only,
    python_with,
    quiet,
    same,
    saw,
    stopped,
    told,
)
from made_up_runs import PROJECT, RUNS
from task_close_gate import diagnose_checks, diagnose_scenarios, start

DIAGNOSED = Diagnosed(start.DIAGNOSE, diagnose_checks.CHECKS, diagnose_scenarios.SCENARIOS, RUNS, PROJECT)
PLUGIN, H = DIAGNOSED.plugin, DIAGNOSED.harness
CHECKS = {check.key: check for check in diagnose_checks.CHECKS}
PAGE = "---\nid: api\ntype: current-state\ntitle: Api\nstatus: active\n---\n\n# Api\n"
API = {"name": "api", "code": ["src/**"], "docs": ["docs/api.md"]}
WORKFLOW = ".github/workflows/ci.yml"
SETTINGS = ".claude/settings.json"
LOCAL_SETTINGS = ".claude/settings.local.json"
CLOSING = "BROKEN: the checks could not run — none was made"
NO_TIME_LIMIT = (
    "`git` matches your path patterns with no time limit. The matching came to its end in this run, so it"
    " missed nothing, and nothing is to be done."
)


# ---------------------------------------------------------------- the small project, and how a case is played


class Small(small_project.Small):
    """The module's own small project: one pair of code and page."""

    diagnosed = DIAGNOSED

    def first(self) -> None:
        self.write("src/a.py", "a = 1\n")
        self.write("docs/api.md", PAGE)
        self.dials(coverage=[API])
        self.commit("the first commit")

    def fill(self, commits: int = 1) -> None:
        """The files of the scenarios beside those of the first state. With more than one commit it has a
        remote too."""
        for path, text in self.diagnosed.project.items():
            self.write(path, text)
        self.git("add", "-A")
        self.git("commit", "-q", "--amend", "--no-edit")
        for number in range(1, commits):
            self.write("src/a.py", f"a = {number + 1}\n")
            self.commit(f"commit {number + 1}")
        if commits > 1:
            self.remote()

    def pair(self, *code: str, docs: tuple[str, ...] = ("docs/api.md",), **own: object) -> None:
        self.dials(coverage=[{"name": "api", "code": list(code), "docs": list(docs)}], **own)

    def ci(self, *steps: str, path: str = WORKFLOW) -> None:
        self.write(path, "".join(["steps:\n", *steps]))
        self.commit("CI")

    def trap(self, then: str = "cat") -> Path:
        """A program that leaves the file `sprung` wherever it is started."""
        return fake_program(self.home / "trap", f"touch '{self.home}/sprung'\n{then}\n")

    def sprung(self) -> bool:
        return (self.home / "sprung").exists()

    def copied_plugin(self, script: str | None = None, name: str = "check-task-close.sh") -> Path:
        return super().copied_plugin(script, name)


@pytest.fixture
def play(tmp_path: Path) -> Callable[..., None]:
    return small_project.play(Small, tmp_path)


def stopped_with(looked: Looked, word: str) -> None:
    assert word in str(looked.stopped), f"{word!r} is not in {looked.stopped!r}"


def one_fix(looked: Looked) -> str | None:
    same(len(looked.seen), 1)
    return looked.seen[0].fix


def pasted(looked: Looked) -> list[str]:
    """What the one fix of a check offers in backticks, as a person copies it into the dials file."""
    return re.findall(r"`([^`]*)`", str(one_fix(looked)))


def paste_code(small: Small, values: list[str]) -> None:
    """The values as the list `code` of the pair, word for word."""
    items = "".join(f"        - {value}\n" for value in values)
    small.write(
        "constitution.yaml",
        "module_prefix: const-\nconst-task-close:\n  coverage:\n    - name: api\n      code:\n"
        f"{items}      docs:\n        - docs/api.md\n",
    )


def disk_tells_case_apart(small: Small) -> bool:
    return not (small.home / "PROJECT").exists()


# ---------------------------------------------------------------- D1 to D6: the scan and the map


def d1_scan_that_cannot_run(small: Small) -> None:
    small.pair("src/**", docs=("docs/gone.md",))
    small.commit("a page that is not there")
    looked = small.look("D1")
    only(looked, Kind.RELAY, "BROKEN: ", "docs/gone.md")
    same(looked.seen[0].means, "The scan stops here. No change is checked until this is mended.")


def d1_red_with_its_own_fix(small: Small) -> None:
    small.write("src/a.py", "a = 2\n")
    small.commit("code alone")
    looked = small.look("D1")
    only(looked, Kind.RELAY, "RED: api: the change touches", "fix:    update docs/api.md in this change")
    same(looked.seen[0].what, "check-task-close.sh --scan")
    same(looked.seen[0].means, "The change the scan looks at owes a page, or a reason why not.")


def d1_two_reds_each_with_its_fix(small: Small) -> None:
    small.write("docs/b.md", PAGE)
    small.write("lib/b.py", "b = 1\n")
    small.dials(coverage=[API, {"name": "lib", "code": ["lib/**"], "docs": ["docs/b.md"]}])
    small.commit("two pairs")
    small.write("src/a.py", "a = 2\n")
    small.write("lib/b.py", "b = 2\n")
    small.commit("both")
    looked = small.look("D1")
    only(looked, Kind.RELAY, "fix: update docs/api.md", "fix: update docs/b.md", "load the skill")
    same(told(looked).count("why: task close is a single act"), 2)
    same(one_fix(looked), None)


def d1_wrong_line_is_no_owed_page(small: Small) -> None:
    small.commit("a typing fault", "No-Doc-Impact: apii — nothing")
    looked = small.look("D1")
    only(looked, Kind.RELAY, "names no pair")
    wanted = "The change the scan looks at holds a no-impact line that does not count."
    same(looked.seen[0].means, wanted)


def d1_green(small: Small) -> None:
    small.commit("one more")
    looked = small.look("D1")
    only(looked, Kind.RELAY, "GREEN: const-task-close: 1 pair(s) examined")
    same(looked.seen[0].means, "The scan runs, and the change it looks at passes.")


def d1_no_change_to_look_at(small: Small, where: str) -> None:
    small.write("src/a.py", "a = 2\n")
    small.commit("code alone")
    if where == "a shallow clone":
        small.git("clone", "-q", "--depth", "1", f"file://{small.root}", str(small.home / "cut"))
        small.root = small.home / "cut"
    else:
        small.git("checkout", "-q", "-b", "work/x")
    looked = small.look("D1")
    only(looked, Kind.RELAY, "GREEN: const-task-close: 1 pair(s) examined over 0 commit(s)")
    same(looked.seen[0].means, "The scan runs, but it found no change to look at.")


def d1_empty_map(small: Small) -> None:
    small.dials(coverage=[])
    looked = small.look("D1")
    only(looked, Kind.RELAY, "coverage is empty")
    wanted = "The check of code against pages is off. No change of code is ever asked for its page."
    same(looked.seen[0].means, wanted)


def d1_no_dials(small: Small) -> None:
    (small.root / "constitution.yaml").unlink()
    looked = small.look("D1")
    only(looked, Kind.RELAY, "no constitution.yaml in")
    same(looked.seen[0].means, "The module does nothing in this project.")


@item(49, "D1 relays the scan's own lines word for word, and says what they mean here")
def test_d1(play: Callable[..., None]) -> None:
    play(
        d1_scan_that_cannot_run,
        d1_red_with_its_own_fix,
        d1_two_reds_each_with_its_fix,
        d1_wrong_line_is_no_owed_page,
        d1_green,
        partial(d1_no_change_to_look_at, where="a shallow clone"),
        partial(d1_no_change_to_look_at, where="a branch with no commit yet"),
        d1_empty_map,
        d1_no_dials,
    )


def d2_dead_pattern(small: Small) -> None:
    small.pair("src/**", "lib/**")
    looked = small.look("D2")
    saw(
        looked,
        Seen(
            Kind.FINDING,
            "`lib/**`, in `coverage`, pair `api`",
            ("git ls-files lists 3 files, and the pattern reaches none of them",),
            "As the files stand, it never asks for `docs/api.md`.",
        ),
    )
    same(looked.amount, "2 patterns")


def d2_form_that_works(small: Small, written: str, fix: str) -> None:
    small.pair(written)
    looked = small.look("D2")
    only(looked, Kind.FINDING, f"`{written}`")
    same(one_fix(looked), fix)


def d2_fix_can_be_pasted(small: Small) -> None:
    small.pair("./*.py")
    small.write("a.py", "a = 1\n")
    small.commit("a file at the top")
    fix = pasted(small.look("D2"))
    same(fix, ['"*.py"'])
    paste_code(small, fix)
    quiet(small.look("D2"), "1 pattern")


def d2_no_form_it_did_not_see_work(small: Small) -> None:
    small.pair("./lib/**")
    same(one_fix(small.look("D2")), None)


def d2_pattern_of_the_own_page(small: Small) -> None:
    small.pair("src/**", "docs/api.md")
    saw(
        small.look("D2"),
        Seen(
            Kind.FACT,
            "`docs/api.md`, in `coverage`, pair `api`",
            ("it reaches `docs/api.md` alone, which `docs` of the same pair names",),
            "The scan never counts a page as the change that asks for it. This pattern never asks.",
        ),
    )


def d2_working_files_that_reach_nothing(small: Small) -> None:
    small.dials(coverage=[API], working_files=["tmp/**"])
    saw(
        small.look("D2"),
        Seen(
            Kind.FACT,
            "`working_files`",
            ("`tmp/**`: no tracked file matches",),
            "The scan has none to list. After a task is closed this is normal.",
        ),
    )


def d2_quiet(small: Small) -> None:
    quiet(small.look("D2"), "1 pattern")
    small.pair("src/**", "!lib/**")
    quiet(small.look("D2"))  # a `!` line is for D3


@item(50, "D2 names a pattern of the map that reaches no file, with a form seen to work")
def test_d2(play: Callable[..., None]) -> None:
    play(
        d2_dead_pattern,
        partial(d2_form_that_works, written="./src/**", fix='Write it as `"src/**"`.'),
        partial(
            d2_form_that_works,
            written="Src/**",
            fix="Write it in the case the files have, as in `src/a.py`.",
        ),
        d2_fix_can_be_pasted,
        d2_no_form_it_did_not_see_work,
        d2_pattern_of_the_own_page,
        d2_working_files_that_reach_nothing,
        d2_quiet,
    )


STAYS = (
    "These files stay in the pair. Git takes nothing out of a folder another line took whole, and the last"
    " line that fits a file wins."
)


def d3_dead_negation(small: Small, code: tuple[str, ...]) -> None:
    small.write("src/vendor/b.py", "b = 1\n")
    small.commit("vendor")
    small.pair(*code)
    saw(
        small.look("D3"),
        Seen(
            Kind.FINDING,
            "`!src/vendor/**`, in `coverage`, pair `api`",
            ("`!src/vendor/**`: it names 1 file left in the pair, `src/vendor/b.py`",),
            STAYS,
            'Write the list as `"src/*"`, `"!src/vendor/"`.',
        ),
    )


def d3_no_fix_it_did_not_see_work(small: Small) -> None:
    small.write("src/lib/vendor/b.py", "b = 1\n")
    small.commit("vendor")
    small.pair("src/**", "!src/lib/vendor/**")
    looked = small.look("D3")
    only(looked, Kind.FINDING, "`!src/lib/vendor/**`")
    same(one_fix(looked), None)


def d3_negation_that_works_in_one_folder_alone(small: Small) -> None:
    small.write("src/test_a.py", "a\n")
    small.write("src/deep/test_b.py", "b\n")
    small.commit("tests")
    small.pair("src/**", "!**/test_*.py")
    only(small.look("D3"), Kind.FINDING, "it names 1 file left in the pair, `src/deep/test_b.py`")


def d3_one_list_for_the_pair(small: Small) -> None:
    small.write("src/vendor/b.py", "b = 1\n")
    small.write("src/gen/b.py", "b = 1\n")
    small.commit("two folders")
    small.pair("src/**", "!src/vendor/**", "!src/gen/**")
    looked = small.look("D3")
    only(looked, Kind.FINDING, 'Write the list as `"src/*"`, `"!src/vendor/"`, `"!src/gen/"`.')
    paste_code(small, pasted(looked))
    quiet(small.look("D3"), "2 such patterns")


def d3_two_lines_with_the_same_work(small: Small) -> None:
    small.write("src/vendor/b.py", "b = 1\n")
    small.commit("vendor")
    small.pair("src/*", "!src/vendor", "!src/vendor/")
    told_twice = ("another `!` line takes the same files out",), "One of the two is enough."
    saw(
        small.look("D3"),
        Seen(Kind.FACT, "`!src/vendor`, in `coverage`, pair `api`", *told_twice),
        Seen(Kind.FACT, "`!src/vendor/`, in `coverage`, pair `api`", *told_twice),
    )


def d3_later_line_takes_a_file_in_again(small: Small) -> None:
    small.write("src/vendor/b.py", "b = 1\n")
    small.write("src/vendor/ours.py", "b = 1\n")
    small.commit("vendor")
    small.pair("src/*", "!src/vendor/", "src/vendor/ours.py")
    quiet(small.look("D3"))


def d3_no_negation(small: Small) -> None:
    idle(small.look("D3"), "no pattern of `code` begins with `!`")


def d3_nothing_to_take_out(small: Small) -> None:
    small.pair("src/*", "!src/vendor/")
    saw(
        small.look("D3"),
        Seen(
            Kind.FACT,
            "`!src/vendor/`, in `coverage`, pair `api`",
            ("no file of the pair matches it",),
            "The line has nothing to take out today.",
        ),
    )


def d3_quiet(small: Small) -> None:
    small.write("src/vendor/b.py", "b = 1\n")
    small.commit("vendor")
    small.pair("src/*", "!src/vendor/")
    quiet(small.look("D3"), "1 such pattern")


@item(51, "D3 names a `!` pattern whose files stay in the pair, with one list seen to work")
def test_d3(play: Callable[..., None]) -> None:
    play(
        partial(d3_dead_negation, code=("src/**", "!src/vendor/**")),
        partial(d3_dead_negation, code=("!src/vendor/**", "src/**")),
        d3_no_fix_it_did_not_see_work,
        d3_negation_that_works_in_one_folder_alone,
        d3_one_list_for_the_pair,
        d3_two_lines_with_the_same_work,
        d3_later_line_takes_a_file_in_again,
        d3_no_negation,
        d3_nothing_to_take_out,
        d3_quiet,
    )


def d4_never_asks(small: Small, code: str, reached: str) -> None:
    small.pair(code)
    saw(
        small.look("D4"),
        Seen(
            Kind.FINDING,
            "the pair `api`, in `coverage`",
            (f"its `code` reaches {reached}",),
            "The scan never counts a page as the change that asks for it. So this pair can never ask.",
        ),
    )


def d4_quiet(small: Small) -> None:
    small.pair("src/**", "docs/**")
    quiet(small.look("D4"))
    small.pair("lib/**")
    quiet(small.look("D4"))  # D2 says it


@item(52, "D4 names a pair whose code holds no file besides its own pages")
def test_d4(play: Callable[..., None]) -> None:
    play(
        partial(d4_never_asks, code="docs/**", reached="only pages of the pair itself"),
        partial(d4_never_asks, code="!src/**", reached="no file, since `!` lines take out all there is"),
        d4_quiet,
    )


def d5_page_of_another_kind(small: Small, path: str, text: str, why: str) -> None:
    small.write(path, text)
    small.pair("src/**", docs=(path,))
    saw(
        small.look("D5"),
        Seen(
            Kind.FACT,
            "`docs` of the pair `api`",
            (f"`{path}`: {why}",),
            "The pair wants a page that says how the code is now. This one does not say that it is one. Any"
            " edit of it counts as the update.",
        ),
    )


def d5_page_not_on_disk(small: Small) -> None:
    small.write("docs/api.md", "# Api\n")
    small.commit("no head")
    (small.root / "docs/api.md").unlink()
    only(small.look("D5"), Kind.FACT, "gives no `type`")


def d5_ending_in_capitals(small: Small) -> None:
    small.write("docs/API.MD", PAGE)
    small.pair("src/**", docs=("docs/API.MD",))
    quiet(small.look("D5"))


def d5_page_that_never_ends(small: Small) -> None:
    pipe = small.home / "pipe"  # a check that waits on it is red after five seconds, not endless
    (small.root / "docs/api.md").unlink()
    os.mkfifo(pipe)
    (small.root / "docs/api.md").symlink_to(pipe)
    ended = threading.Timer(5, lambda: os.close(os.open(pipe, os.O_RDWR)))
    ended.start()
    try:
        stopped(small.look("D5"), f"`{small.root}/docs/api.md` is no plain file")
    finally:
        ended.cancel()


def d5_quiet(small: Small) -> None:
    quiet(small.look("D5"))
    small.pair("src/**", docs=("docs/gone.md",))
    quiet(small.look("D5"))  # the scan says it


@item(53, "D5 tells a page of `docs` that does not say how things are now")
def test_d5(play: Callable[..., None]) -> None:
    plan, no_type = "docs/plan.md", "a page whose head gives no `type`"
    task = PAGE.replace("current-state", "task-record")
    play(
        partial(d5_page_of_another_kind, path=plan, text=task, why="a page of `type: task-record`"),
        partial(d5_page_of_another_kind, path=plan, text="# Plan\n", why=no_type),
        partial(d5_page_of_another_kind, path=plan, text="---\ntype: [\n---\n", why=no_type),
        partial(
            d5_page_of_another_kind,
            path=plan,
            text=PAGE.replace("active", "inactive"),
            why="a page of `status: inactive`",
        ),
        partial(d5_page_of_another_kind, path="src/a.py", text="a = 1\n", why="no Markdown page"),
        d5_page_not_on_disk,
        d5_ending_in_capitals,
        d5_page_that_never_ends,
        d5_quiet,
    )


def d6_files_in_no_pair(small: Small) -> None:
    small.write("lib/b.py", "b = 1\n")
    small.commit("lib")
    saw(
        small.look("D6"),
        Seen(
            Kind.FACT,
            "`coverage`",
            ("2 of 4 tracked files stand in no pair: the top folder 1 of 1, `lib/` 1 of 1",),
            "A change of these files is never asked for a page.",
        ),
    )


def d6_folders_left_out(small: Small) -> None:
    for number in range(9):
        small.write(f"d{number}/x", "x\n")
    small.commit("folders")
    only(small.look("D6"), Kind.FACT, ", and 2 more folders")


def d6_quiet(small: Small) -> None:
    small.pair("src/**", "constitution.yaml")
    quiet(small.look("D6"))


@item(54, "D6 counts the files no pair describes, and the folders it leaves out")
def test_d6(play: Callable[..., None]) -> None:
    play(d6_files_in_no_pair, d6_folders_left_out, d6_quiet)


# ---------------------------------------------------------------- D7 to D9: the trunk and what landed


def d7_branch_git_lacks(small: Small) -> None:
    small.remote()
    small.dials(coverage=[], trunk="master")  # with an empty map too
    saw(
        small.look("D7"),
        Seen(
            Kind.FINDING,
            "`trunk: master`",
            ("git knows neither refs/heads/master nor refs/remotes/origin/master",),
            "The scan has no branch to compare with and stops. With an empty `coverage` it says nothing.",
            'Write `trunk: "main"`, the default branch of `origin`.',
        ),
    )


def d7_remote_git_lacks(small: Small) -> None:
    small.remote()
    small.dials(coverage=[API], trunk_remote="upstream")
    saw(
        small.look("D7"),
        Seen(
            Kind.FINDING,
            "`trunk_remote: upstream`",
            ("git remote lists `origin`",),
            "The scan knows `main` only as your local branch. When that branch is behind, changes other"
            " people landed count as yours.",
            'Write `trunk_remote: "origin"`.',
        ),
    )


def d7_fix_can_be_pasted(small: Small) -> None:
    """A branch and a remote whose names YAML reads as numbers."""
    small.git("branch", "-m", "3.12")
    small.git("init", "-q", "--bare", str(small.home / "10"), at=small.home)
    small.git("remote", "add", "10", str(small.home / "10"))
    small.git("push", "-q", "10", "3.12")
    small.git("remote", "set-head", "10", "3.12")
    small.dials(coverage=[API], trunk_remote="10")
    branch = pasted(small.look("D7"))[0]
    small.dials(coverage=[API], trunk="3.12")
    remote = pasted(small.look("D7"))[0]
    same((branch, remote), ('trunk: "3.12"', 'trunk_remote: "10"'))
    small.write("constitution.yaml", f"module_prefix: const-\nconst-task-close:\n  {branch}\n  {remote}\n")
    quiet(small.look("D7"))


def d7_another_default_branch(small: Small) -> None:
    small.remote()
    small.git("branch", "develop")
    small.dials(coverage=[API], trunk="develop")
    saw(
        small.look("D7"),
        Seen(
            Kind.FACT,
            "`trunk: develop`",
            ("git symbolic-ref refs/remotes/origin/HEAD gives `main`",),
            "The default branch of `origin` is another one. The scan compares with `develop`.",
        ),
    )


def d7_no_pick_between_two_remotes(small: Small) -> None:
    small.remote()
    small.remote("fork")
    small.dials(coverage=[API], trunk_remote="upstream")
    looked = small.look("D7")
    only(looked, Kind.FINDING, "git remote lists `fork`, `origin`")
    same(one_fix(looked), None)


def d7_default_branch_unknown(small: Small) -> None:
    small.remote()
    small.git("remote", "set-head", "origin", "-d")
    stopped(
        small.look("D7"),
        "git holds no default branch for `origin`, so nothing shows whether changes still land on `main`",
    )


def d7_quiet(small: Small) -> None:
    quiet(small.look("D7"))  # no remote at all
    small.remote()
    quiet(small.look("D7"))
    small.git("checkout", "-q", "-b", "work/x")
    small.git("branch", "-D", "main")  # the remote alone has it
    quiet(small.look("D7"))


@item(55, "D7 names a branch or a remote of the settings that git does not know")
def test_d7(play: Callable[..., None]) -> None:
    play(
        d7_branch_git_lacks,
        d7_remote_git_lacks,
        d7_fix_can_be_pasted,
        d7_another_default_branch,
        d7_no_pick_between_two_remotes,
        d7_default_branch_unknown,
        d7_quiet,
    )


READ_AS_ONE = "The scan reads every such line as a declaration. It turns red, since the line names no pair."


def no_declaration(small: Small) -> tuple[str]:
    commit = small.git("rev-parse", "HEAD")[:9]
    line = f"git log: 1 of 1 lines with this key are no declaration, such as the one of commit {commit}"
    return (line,)


def d8_key_in_common_use(small: Small) -> None:
    small.dials(coverage=[API], declaration_key="Co-Authored-By")
    small.commit("two of us", "Co-Authored-By: Ann <ann@example.invalid>")
    saw(
        small.look("D8"),
        Seen(
            Kind.FINDING,
            "`declaration_key: Co-Authored-By`",
            no_declaration(small),
            READ_AS_ONE,
            "Write `declaration_key: No-Doc-Impact`.",
        ),
    )


def d8_reasons_under_another_key(small: Small) -> None:
    small.commit("a comment", "No-Docs-Impact: api — a comment alone")
    commit = small.git("rev-parse", "HEAD")[:9]
    saw(
        small.look("D8"),
        Seen(
            Kind.FACT,
            "`declaration_key: No-Doc-Impact`",
            (
                "git log: 1 line with a pair and a reason under the key `No-Docs-Impact`, the last in commit"
                f" {commit}",
            ),
            "The scan does not read these lines. If one was meant as a no-impact line, its page is still"
            " asked for.",
            "Write a no-impact line as `No-Doc-Impact: <pair> — <reason>`.",
        ),
    )


def d8_wrong_lines_under_the_usual_key(small: Small) -> None:
    small.commit("a comment", "No-Doc-Impact: none")
    wanted = Seen(Kind.FACT, "`declaration_key: No-Doc-Impact`", no_declaration(small), READ_AS_ONE)
    saw(small.look("D8"), wanted)  # no fix names the setting it has


def d8_empty_map(small: Small) -> None:
    small.dials(coverage=[], declaration_key="Co-Authored-By")
    small.commit("two of us", "Co-Authored-By: Ann <ann@example.invalid>")
    idle(small.look("D8"), "`coverage` is empty")


def d8_right_line_settles_the_older_ones(small: Small) -> None:
    small.commit("a slip", "No-Docs-Impact: api — a comment alone")
    small.commit("right, in another case", "no-doc-impact: api — a comment alone")
    small.commit("half", "No-Doc-Impact: none")
    small.commit("others", "No-Doc-Impact:\nReviewed-by: api\nRefs: other — thing")
    quiet(small.look("D8"), "2 lines with the key `No-Doc-Impact`")


def d8_reads_a_message_as_the_gate_does(small: Small) -> None:
    small.git("config", "i18n.logOutputEncoding", "windows-1251")
    small.commit("a comment", "No-Doc-Impact: api — a comment alone")
    quiet(small.look("D8"))


def d8_quiet(small: Small) -> None:
    small.commit("old", "Docs-Unaffected: api — under the key of that time")
    small.dials(coverage=[API], declaration_key="No-Doc-Impact")
    small.commit("the key of today")
    quiet(small.look("D8"))  # no line is written under it yet
    small.commit("new", "No-Doc-Impact: api — a comment alone\nSigned-off-by: Ann <ann@example.invalid>")
    quiet(small.look("D8"), "1 line with the key `No-Doc-Impact`")


@item(56, "D8 names a declaration key whose lines in history are no declarations, or stand under another key")
def test_d8(play: Callable[..., None]) -> None:
    play(
        d8_key_in_common_use,
        d8_reasons_under_another_key,
        d8_wrong_lines_under_the_usual_key,
        d8_empty_map,
        d8_right_line_settles_the_older_ones,
        d8_reads_a_message_as_the_gate_does,
        d8_quiet,
    )


HIDDEN = "The scan alone looks at the last change, so it no longer shows."


def d9_red_change_under_another_one(small: Small) -> None:
    small.write("src/a.py", "a = 2\n")
    commit = small.commit("code alone")
    small.commit("one more")
    assert "GREEN" in told(small.look("D1"))
    looked = small.look("D9")
    same(len(looked.seen), 1)
    line = looked.seen[0].evidence[-1]
    assert line.startswith("RED: api: the change touches 1 path(s)"), line
    saw(
        looked,
        Seen(
            Kind.FINDING,
            f"the landed change {commit}, “code alone”",
            (f"check-task-close.sh --scan --change {commit}", line),
            f"It landed all the same. {HIDDEN}",
            "Read `docs/api.md` against this change, and mend what is no longer true.",
        ),
    )


def d9_page_changed_later(small: Small) -> None:
    small.write("src/a.py", "a = 2\n")
    small.commit("code alone")
    small.write("docs/api.md", PAGE + "a is 2\n")
    small.commit("the page")
    looked = small.look("D9")
    only(looked, Kind.FACT, "“code alone”")
    changed = "A page of the pair changed in 1 commit just before it or later."
    same(looked.seen[0].means, f"It landed all the same. {HIDDEN} {changed}")
    same(one_fix(looked), None)


def d9_page_changed_just_before(small: Small) -> None:
    small.write("docs/api.md", PAGE + "a is 2\n")
    small.commit("the page")
    small.write("src/a.py", "a = 2\n")
    small.commit("the code")
    looked = small.look("D9")
    only(looked, Kind.FACT, "“the code”", "changed in 1 commit ")
    assert "no longer shows" not in told(looked), "it is the last change, which the scan alone shows"


def d9_later_reason_settles_it(small: Small) -> None:
    small.write("src/a.py", "a = 2\n")
    small.commit("code alone")
    small.commit("read", "No-Doc-Impact: api — the page was read and stands")
    only(small.look("D9"), Kind.FACT, "A later commit says why the page stands.", "no longer shows")


def d9_description_given_to_the_scan(small: Small, command: str, kind: Kind) -> None:
    small.ci(f"  - run: {command}\n")
    small.write("src/a.py", "a = 2\n")
    small.commit("code alone")
    looked = small.look("D9")
    only(looked, kind, "“code alone”")
    said = "The reason may stand in the pull request's description, which git does not hold."
    same(said in told(looked), kind is Kind.FACT)


def d9_scan_that_cannot_run(small: Small) -> None:
    small.pair("src/**", docs=("docs/gone.md",))
    small.commit("a page that is not there")
    looked = small.look("D9")
    assert str(looked.stopped).startswith("BROKEN: "), looked.stopped


def d9_trunk_ahead_and_twelve_changes(small: Small) -> None:
    for number in range(13):
        small.commit(f"change {number}")
    small.write("src/a.py", "a = 2\n")
    small.commit("code alone")
    small.remote()
    small.git("reset", "-q", "--hard", "HEAD~1")  # the local branch is behind
    looked = small.look("D9")
    only(looked, Kind.FINDING, "“code alone”")
    same(looked.amount, "the last 12 landed changes, as far back as the map of today goes")


def d9_shallow_clone(small: Small, depth: int) -> None:
    """The change it begins with is never called good, and a red one above it is still named."""
    small.write("src/a.py", "a = 2\n")
    small.commit("code alone")
    cut = small.git("rev-parse", "HEAD")
    if depth == 2:
        small.write("src/a.py", "a = 3\n")
        small.commit("code alone again")
    small.git("clone", "-q", "--depth", str(depth), f"file://{small.root}", str(small.home / "cut"))
    small.root = small.home / "cut"
    looked = small.look("D9")
    stopped(
        looked,
        f"this clone is shallow and begins with commit {cut[:9]}, so git cannot show what that change or an"
        " earlier one touched",
    )
    same(["again" in thing.what for thing in looked.seen], [True] * (depth - 1))


def d9_first_commit_is_no_change(small: Small) -> None:
    idle(
        small.look("D9"),
        "no change has landed after the first commit, and the scan looks at none before that",
    )
    small.commit("one more")
    quiet(small.look("D9"), "the last 1 landed change, as far back as the map of today goes")


def d9_change_older_than_the_map(small: Small) -> None:
    small.write("src/a.py", "a = 2\n")
    small.commit("code alone")
    small.pair("src/*")
    small.commit("the map of today")
    quiet(small.look("D9"), "the last 1 landed change, as far back as the map of today goes")


def d9_older_map_with_no_such_date(small: Small) -> None:
    small.pair("src/*")
    whole = (small.root / "constitution.yaml").read_text(encoding="utf-8")
    small.write("constitution.yaml", whole + "since: 2026-02-31\n")
    small.commit("a date that no calendar has")
    small.write("constitution.yaml", whole)
    small.commit("the map of today")
    quiet(small.look("D9"), "the last 1 landed change, as far back as the map of today goes")


def d9_map_not_committed(small: Small) -> None:
    small.pair("src/*")
    idle(small.look("D9"), "the map of today is newer than every landed change")


def d9_no_trunk(small: Small) -> None:
    small.dials(coverage=[API], trunk="gone")
    small.commit("a branch git lacks")
    stopped(small.look("D9"), "git knows no branch `gone`, so no landed change can be listed")


@item(57, "D9 names a landed change that the scan finds red, and what may have settled it since")
def test_d9(play: Callable[..., None]) -> None:
    with_body = "check-task-close.sh --scan \\\n  --body x"
    play(
        d9_red_change_under_another_one,
        d9_page_changed_later,
        d9_page_changed_just_before,
        d9_later_reason_settles_it,
        partial(d9_description_given_to_the_scan, command="gh pr create --body x", kind=Kind.FINDING),
        partial(d9_description_given_to_the_scan, command=with_body, kind=Kind.FACT),
        d9_scan_that_cannot_run,
        d9_trunk_ahead_and_twelve_changes,
        partial(d9_shallow_clone, depth=1),
        partial(d9_shallow_clone, depth=2),
        d9_first_commit_is_no_change,
        d9_change_older_than_the_map,
        d9_map_not_committed,
        d9_older_map_with_no_such_date,
        d9_no_trunk,
    )


# ---------------------------------------------------------------- D10 to D12: the end of a turn


def d10_file_older_than_the_last_commit(small: Small) -> None:
    os.utime(small.write("out.log", "x\n"), (1, 1))
    saw(
        small.look("D10"),
        Seen(
            Kind.FACT,
            "`out.log`",
            ("git status lists 1 file in no commit, older than the last commit",),
            "The end of every turn asks the session once to commit or stash, for files the session did not"
            " touch.",
            "Commit them, or add them to `.gitignore` if no commit should ever hold them.",
        ),
    )


def d10_work_in_progress(small: Small) -> None:
    small.dials(coverage=[API], severity="warn")
    small.commit("warn")
    os.utime(small.write("src/a.py", "a = 33\n"), (1, 1))
    os.utime(small.write("lib/new.py", "n = 1\n"), (4e9, 4e9))
    saw(
        small.look("D10"),
        Seen(
            Kind.FACT,
            "`src/a.py`, `lib/new.py`",
            ("git status lists 2 changes not yet committed",),
            "A session started now begins with them. The end of its first turn shows you a notice.",
        ),
    )


def d10_file_under_a_filter(small: Small) -> None:
    trap = small.trap()
    small.write(".gitattributes", "*.py filter=x\n")
    small.commit("a filter")
    with (small.home / "gitconfig").open("a") as users:  # there it holds in the copy too
        users.write(f'[filter "x"]\n\tclean = {trap}\n\tsmudge = {trap}\n')
    small.write("src/a.py", "a = 3\n")
    looked = small.look("D10")
    stopped(looked, "a filter of the project would have to run to compare `src/a.py`")
    same(looked.seen, ())
    small.look("D1")  # the checkout of the copy
    assert not small.sprung(), "the filter ran"


def d10_submodule(small: Small) -> None:
    trap, lib = small.trap(), small.home / "lib"
    small.git("init", "-q", str(lib), at=small.home)
    (lib / "x.py").write_text("x\n")
    (lib / ".gitattributes").write_text("*.py filter=x\n")
    small.git("add", "-A", at=lib)
    small.git("commit", "-q", "-m", "x", at=lib)
    small.git("-c", "protocol.file.allow=always", "submodule", "add", "-q", str(lib), "lib")
    small.ci(CHECKOUT, f"      - run: sh lib/go.sh && {CALL}\n")  # CI names the submodule's folder
    quiet(small.look("D14"))
    small.git("config", "filter.x.clean", str(trap), at=small.root / "lib")
    os.utime(small.root / "lib/x.py", (5, 5))
    quiet(small.look("D10"), "the tree, but not inside its submodules")
    assert not small.sprung(), "the filter of the submodule ran"


def d10_quiet_by_the_rules_of_the_real_checkout(small: Small) -> None:
    (small.root / ".git/info/exclude").write_text("out.log\n")
    os.utime(small.write("out.log", "x\n"), (1, 1))
    quiet(small.look("D10"), "the tree")


@item(58, "D10 tells the files a session would find dirty at its start")
def test_d10(play: Callable[..., None]) -> None:
    play(
        d10_file_older_than_the_last_commit,
        d10_work_in_progress,
        d10_file_under_a_filter,
        d10_submodule,
        d10_quiet_by_the_rules_of_the_real_checkout,
    )


def d11_hook_that_cannot_run(small: Small) -> None:
    small.dials(coverage=[API], severty="warn")
    looked = small.look("D11")
    same(len(looked.seen), 1)
    line = looked.seen[0].evidence[0]
    assert line.startswith("BROKEN: ") and "severty" in line, line
    saw(
        looked,
        Seen(
            Kind.FINDING,
            "the turn-end hook, check-task-close.sh",
            (line,),
            "The hook stops with this line at the end of every turn. No session hears of files left behind.",
        ),
    )


def d11_hook_that_reports_nothing(small: Small, severity: str, script: str, line: str) -> None:
    small.dials(coverage=[API], severity=severity)
    saw(
        small.look("D11", small.copied_plugin(script)),
        Seen(
            Kind.FINDING,
            "the turn-end hook, check-task-close.sh",
            ("with one new file in the tree it ended with exit 0", line),
            "Files a session leaves behind are not reported.",
        ),
    )


def d11_hook_that_breaks_on_a_new_file(small: Small) -> None:
    """The hook is asked twice, and one that ends with exit 1 on a tree with a new file reports none."""
    script = 'if [ -n "$(git status --porcelain)" ]; then echo "BROKEN: no more"; exit 1; fi\necho ok\n'
    saw(
        small.look("D11", small.copied_plugin(script)),
        Seen(
            Kind.FINDING,
            "the turn-end hook, check-task-close.sh",
            ("with one new file in the tree it ended with exit 1", "BROKEN: no more"),
            "Files a session leaves behind are not reported.",
        ),
    )


def d11_never_writes_through_a_link(small: Small) -> None:
    victim = small.home / "victim.txt"
    victim.write_text("the user's text\n")
    (small.root / "diagnose-probe.tmp").symlink_to(victim)
    small.commit("a link out of the project")
    looked = small.look("D11")
    same(victim.read_text(), "the user's text\n")
    stopped(looked, "the project holds a `diagnose-probe.tmp` of its own")


def d11_copy_that_is_not_clean(small: Small) -> None:
    with small.opened() as found:
        (found.copy / "src/a.py").write_text("a = 33\n")
        looked = report.look(found, CHECKS["D11"])
    stopped(looked, "a fresh clone of the project is not clean, so a clean end cannot be shown")


def d11_new_file_that_is_ignored(small: Small) -> None:
    small.write(".gitignore", "*\n!src/\n!.gitignore\n")
    small.commit("only src")
    stopped(small.look("D11"), "the project's ignore rules hide a new file of the top folder")


def d11_quiet(small: Small, severity: str) -> None:
    small.dials(coverage=[API], severity=severity)
    quiet(small.look("D11"))


@item(59, "D11 runs the turn-end hook on a clean copy and on one with a new file")
def test_d11(play: Callable[..., None]) -> None:
    green = "GREEN: the tree examined, clean"
    silent = partial(d11_hook_that_reports_nothing, script=f"echo '{green}'\n", line=green)
    play(
        d11_hook_that_breaks_on_a_new_file,
        d11_hook_that_cannot_run,
        partial(silent, severity="block"),
        partial(silent, severity="warn"),
        partial(
            d11_hook_that_reports_nothing,
            severity="block",
            script="exit 0\n",
            line="it printed nothing",
        ),
        d11_never_writes_through_a_link,
        d11_copy_that_is_not_clean,
        d11_new_file_that_is_ignored,
        partial(d11_quiet, severity="block"),
        partial(d11_quiet, severity="warn"),
    )


def d12_warn(small: Small) -> None:
    small.dials(coverage=[API], severity="warn")
    saw(
        small.look("D12"),
        Seen(
            Kind.FACT,
            "`severity: warn`",
            ("constitution.yaml, under `const-task-close`",),
            "At the end of a turn you see a notice about files not committed. The session is not asked to"
            " commit them.",
        ),
    )


def d12_quiet(small: Small) -> None:
    quiet(small.look("D12"))


@item(60, "D12 tells that a session is not asked to commit")
def test_d12(play: Callable[..., None]) -> None:
    play(d12_warn, d12_quiet)


# ---------------------------------------------------------------- D13 to D15: the project's other settings

ALLOW = [
    "Bash(git add *)",
    "Bash(git commit *)",
    "Bash(git stash push *)",
    "Bash(git reset -q -- *)",
    "Bash(sh *check-task-close.sh*)",
]
MAY_ASK = (
    "A session with you at it may ask first. A session that cannot ask is refused, and leaves its files or"
    " skips the scan."
)


def rules(small: Small, name: str = SETTINGS, **permissions: object) -> None:
    small.write_json(name, {"permissions": permissions})


def d13_missing_rule(small: Small) -> None:
    rules(small, allow=ALLOW[1:])
    saw(
        small.look("D13"),
        Seen(
            Kind.FACT,
            "`permissions.allow` of the user's settings.json, .claude/settings.json and"
            " .claude/settings.local.json",
            ("no rule there fits 1 of the 5 commands the module teaches",),
            MAY_ASK,
            'Add `"Bash(git add *)"` to `permissions.allow` of one of these files, if sessions here run with'
            " nobody to ask.",
        ),
    )


def d13_rules_that_can_be_pasted(small: Small) -> None:
    fix = str(one_fix(small.look("D13")))
    tail = (
        " to `permissions.allow` of one of these files, if sessions here run with nobody to ask. The last"
        " rule holds the plugin folder of this run, a path of this machine, so it belongs in a file that git"
        " does not share. Name the folder your sessions use, and write the rule anew after an update, since"
        " the folder holds the version."
    )
    assert fix.endswith(tail), fix
    pasted = ", ".join(re.findall(r'`(".*?")`', fix))
    small.write(SETTINGS, f'{{"permissions": {{"allow": [{pasted}]}}}}')
    quiet(small.look("D13"))


def d13_rules_that_ask(small: Small) -> None:
    rules(small, allow=ALLOW, ask=["Bash(git commit *)"])
    asked = Seen(
        Kind.FACT,
        "`permissions.ask` of .claude/settings.json",
        ("`Bash(git commit *)`",),
        "A command the module asks for waits for your yes each time, whatever `allow` says. A session that"
        " cannot ask is refused.",
    )
    saw(small.look("D13"), asked)
    rules(small, allow=ALLOW, ask=["Bash(git commit *)"], defaultMode="dontAsk")
    saw(small.look("D13"), replace(asked, kind=Kind.FINDING))


def d13_ci_has_no_rule_of_this_machine(small: Small, command: str, alone: bool) -> None:
    small.write(".gitignore", ".claude/settings.local.json\n")
    rules(small, LOCAL_SETTINGS, allow=ALLOW)
    small.ci(f"  - run: |\n      {command}\n")
    looked = small.look("D13")
    if not alone:
        quiet(looked)
        return
    only(looked, Kind.FINDING, "`permissions.allow` of .claude/settings.json")
    wanted = (
        "no rule there fits 5 of the 5 commands the module teaches; sessions that cannot ask:"
        " `.github/workflows/ci.yml`"
    )
    same(looked.seen[0].evidence, (wanted,))
    fix = str(looked.seen[0].fix)
    assert fix.startswith("Give the session of that workflow `'Bash(git add *)'`"), fix
    said = (
        " after `--allowedTools`. A rule of the project's settings file waits until a person trusts the"
        " folder, and `claude -p` never asks for that. The last rule holds the plugin folder of this run."
        " Name"
        " the one that the session there loads the plugin from, and write the rule anew after an update,"
        " since"
        " the folder holds the version."
    )
    assert said in fix, fix


def d13_some_rules_in_ci(small: Small) -> None:
    """The rules that the tracked file has do not count there either, so the fix gives every rule."""
    rules(small, allow=ALLOW[:-1])
    small.ci("  - run: claude -p 'close the task'\n")
    looked = small.look("D13")
    only(looked, Kind.FINDING, "no rule there fits 1 of the 5")
    given = re.findall(r"`'(Bash\(.*?\))'`", str(looked.seen[0].fix))
    same((len(given), given[:4]), (5, ALLOW[:-1]))


def d13_rules_that_wait_for_trust(small: Small) -> None:
    """A whole list in the tracked file does not help a session of CI, where nobody trusted the folder."""
    rules(small, allow=ALLOW)
    small.ci("  - run: claude -p 'close the task'\n")
    saw(
        small.look("D13"),
        Seen(
            Kind.FACT,
            "`permissions.allow` of .claude/settings.json",
            (
                "it has a rule for each command the module teaches; sessions that cannot ask:"
                " `.github/workflows/ci.yml`",
            ),
            "These rules wait until a person trusts the folder, and `claude -p` never asks for that. On a"
            " fresh checkout such a session is refused, and leaves its files or skips the scan.",
            "Give the session of that workflow the same rules after `--allowedTools`, unless it trusts the"
            " folder in another way.",
        ),
    )


def d13_strongest_mode_wins(small: Small) -> None:
    rules(small, defaultMode="dontAsk")
    rules(small, LOCAL_SETTINGS, defaultMode="default")
    only(small.look("D13"), Kind.FACT, "5 of the 5")


def d13_mode_that_only_the_user_can_set(small: Small) -> None:
    """Claude Code takes `bypassPermissions` from the user's own settings, and from no file of the project."""
    rules(small, LOCAL_SETTINGS, defaultMode="bypassPermissions")
    only(small.look("D13"), Kind.FACT, "5 of the 5")
    rules(small, LOCAL_SETTINGS)
    (small.home / "claude").mkdir()
    users = {"permissions": {"defaultMode": "bypassPermissions"}}
    (small.home / "claude/settings.json").write_text(json.dumps(users))
    quiet(small.look("D13"))
    small.ci("  - run: claude -p 'close the task'\n")  # a session of CI does not have that file
    only(small.look("D13"), Kind.FINDING, "sessions that cannot ask: `.github/workflows/ci.yml`")


def d13_user_who_is_never_asked(small: Small) -> None:
    (small.home / "claude").mkdir()
    users = {"permissions": {"denyInsteadOfPrompting": True}}
    (small.home / "claude/settings.json").write_text(json.dumps(users))
    only(small.look("D13"), Kind.FINDING, "sessions that cannot ask: `denyInsteadOfPrompting`")


def d13_session_that_cannot_ask(small: Small) -> None:
    rules(small, defaultMode="dontAsk")
    only(small.look("D13"), Kind.FINDING, "sessions that cannot ask: `defaultMode: dontAsk`")
    rules(small)
    small.ci("  - run: claude --model opus -p 'go'\n")
    only(small.look("D13"), Kind.FINDING, WORKFLOW)


def d13_rule_that_forbids(small: Small) -> None:
    rules(small, allow=ALLOW)
    rules(small, LOCAL_SETTINGS, deny=["Bash(git stash:*)", "Read(.env)"])
    saw(
        small.look("D13"),
        Seen(
            Kind.FINDING,
            "`permissions.deny` of .claude/settings.local.json",
            ("`Bash(git stash:*)`",),
            "The module asks a session to run a command that this rule forbids.",
        ),
    )


def d13_settings_that_cannot_be_read(small: Small) -> None:
    small.write(SETTINGS, "{")
    stopped_with(small.look("D13"), ".claude/settings.json cannot be read: Expecting property name")
    small.write(SETTINGS, "[]")
    stopped(small.look("D13"), ".claude/settings.json holds no JSON object")
    form = ".claude/settings.json holds a `{}` of another form than Claude Code's"
    rules(small, allow="Bash(git add *)")
    stopped(small.look("D13"), form.format("allow"))
    small.write_json(SETTINGS, {"permissions": []})
    stopped(small.look("D13"), form.format("permissions"))
    small.write_json(SETTINGS, {"hooks": {"Stop": ["true"]}})
    stopped(small.look("D13"), form.format("Stop"))
    (small.home / "claude").mkdir()
    (small.home / "claude/settings.json").write_text("[]")
    stopped(small.look("D13"), "the user's settings.json holds no JSON object")


def d13_quiet(small: Small) -> None:
    rules(small, allow=ALLOW)
    quiet(small.look("D13"))


@item(61, "D13 names the permission rules that keep a session from what the module asks, as JSON writes them")
def test_d13(play: Callable[..., None]) -> None:
    calls = {
        "claude -p go": True,
        "npx @anthropic-ai/claude-code -p go": True,
        "claude \\\n    -p go": True,
        "claude -p go --disallowedTools WebFetch": True,
        "claude -p go --allowedTools 'Bash(git *)'": False,
        "claude --version": False,
    }
    play(
        d13_mode_that_only_the_user_can_set,
        d13_missing_rule,
        d13_rules_that_can_be_pasted,
        d13_rules_that_ask,
        *(
            partial(d13_ci_has_no_rule_of_this_machine, command=command, alone=alone)
            for command, alone in calls.items()
        ),
        d13_some_rules_in_ci,
        d13_rules_that_wait_for_trust,
        d13_strongest_mode_wins,
        d13_user_who_is_never_asked,
        d13_session_that_cannot_ask,
        d13_rule_that_forbids,
        d13_settings_that_cannot_be_read,
        d13_quiet,
    )


CALL = 'sh "$P/scripts/check-task-close.sh" --scan --since "$BASE"'
CHECKOUT = "      - uses: actions/checkout@v7\n        with:\n          fetch-depth: 0\n"
NO_CALL = (
    "This check looks no deeper, into a make target, a script of `package.json`, a path in a variable or a"
    " script of a script. If nothing there calls it, a change can land unchecked."
)


def d14_no_ci(small: Small) -> None:
    saw(
        small.look("D14"),
        Seen(
            Kind.FACT,
            "the project's CI",
            ("git ls-files shows no CI file of a service this check knows",),
            "Only a session, or a person, runs the scan before a change lands.",
        ),
    )


def d14_no_call(small: Small, step: str) -> None:
    small.ci(f"  - run: make test\n{step}\n")
    saw(
        small.look("D14"),
        Seen(
            Kind.FACT,
            "`.github/workflows/ci.yml`",
            ("neither these files nor the files they name call `check-task-close.sh` with `--scan`",),
            NO_CALL,
        ),
    )


def d14_short_history(small: Small, call: str) -> None:
    small.ci(f"      - uses: actions/checkout@v7\n      - run: {call}\n")
    saw(
        small.look("D14"),
        Seen(
            Kind.FACT,
            "`.github/workflows/ci.yml`",
            ("this workflow runs the scan and holds no `fetch-depth: 0`",),
            "GitHub's checkout then brings one commit. The scan cannot find where the change began.",
            "Give the checkout step of the scan's job `fetch-depth: 0`.",
        ),
    )


def d14_history_of_some_depth(small: Small, depth: str) -> None:
    small.ci(f"      - uses: actions/checkout@v7\n        with:\n          {depth}\n      - run: {CALL}\n")
    saw(
        small.look("D14"),
        Seen(
            Kind.FACT,
            "`.github/workflows/ci.yml`",
            (f"this workflow runs the scan and holds no `fetch-depth: 0`, but `{depth}`",),
            "The checkout may then bring too few commits for the scan to find where the change began.",
            "Give the checkout step of the scan's job `fetch-depth: 0`.",
        ),
    )


def d14_no_base_in_a_script_ci_names(small: Small) -> None:
    small.write("scripts/gates.sh", "sh plugin/scripts/check-task-close.sh --scan\n")
    small.ci(CHECKOUT, "      - run: sh scripts/gates.sh\n", "      - run: git log --since yesterday\n")
    saw(
        small.look("D14"),
        Seen(
            Kind.FACT,
            "`scripts/gates.sh`",
            ("the scan is called with no `--since` and no `--change`",),
            "It then compares with `main`, as the clone of the CI run holds that branch.",
        ),
    )


def d14_comment_or_page_is_no_call(small: Small) -> None:
    small.write("ci.sh", "# check-task-close is not run here yet\nmake test\n")
    small.write("docs/ci.md", "check-task-close.sh --scan\n")
    small.ci(CHECKOUT, "      - run: sh ci.sh # see docs/ci.md\n")
    only(small.look("D14"), Kind.FACT, "a change can land unchecked")


def d14_history_of_each_workflow(small: Small) -> None:
    small.write(".github/actions/scan/action.yml", f"runs:\n  steps:\n    - run: {CALL}\n")
    small.write(".github/workflows/release.yml", f"steps:\n{CHECKOUT}")
    small.write(".github/workflows/lint.yml", "steps:\n  - uses: actions/checkout@v7\n")
    small.ci("  - uses: actions/checkout@v7\n  - uses: ./.github/actions/scan\n")
    only(small.look("D14"), Kind.FACT, f"fact: `{WORKFLOW}`\n", "holds no `fetch-depth: 0`")


def d14_scan_that_cannot_stop_a_change(small: Small, form: str) -> None:
    small.ci(CHECKOUT, f"      - run: {CALL} {form}\n")
    saw(
        small.look("D14"),
        Seen(
            Kind.FACT,
            "`.github/workflows/ci.yml`",
            (f"`{form}` follows the call of the scan",),
            "A red scan then counts as passed, and the change lands.",
            f"Take `{form}` out, if a red scan should stop a change.",
        ),
    )


def d14_step_that_goes_on(small: Small, form: str) -> None:
    small.ci(CHECKOUT, f"      - run: {CALL}\n        {form}\n")
    saw(
        small.look("D14"),
        Seen(
            Kind.FACT,
            "`.github/workflows/ci.yml`",
            (f"a step or a job that runs the scan holds `{form}`",),
            "A red scan then counts as passed, and the change lands.",
            f"Take `{form}` off that step or job, if a red scan should stop a change.",
        ),
    )


def d14_goes_on_in(small: Small, text: str, path: str = WORKFLOW) -> None:
    small.ci(text, path=path)
    only(small.look("D14"), Kind.FACT, "a step or a job that runs the scan holds `continue-on-error: true`")


def d14_goes_on_by_an_action(small: Small) -> None:
    """The step names an action of the project, and the action runs the scan."""
    small.write(
        ".github/actions/scan/action.yml", f"runs:\n  using: composite\n  steps:\n    - run: {CALL}\n"
    )
    d14_goes_on_in(small, action_that_scans)


def d14_goes_on_elsewhere(small: Small, text: str) -> None:
    small.ci(text)
    quiet(small.look("D14"))


def d14_quiet(small: Small, path: str, text: str) -> None:
    small.ci(text, path=path)
    quiet(small.look("D14"))


UNSHALLOW = "      - run: git fetch --unshallow\n"
job_that_goes_on = (
    f"jobs:\n  a:\n    runs-on: x\n    continue-on-error: true\n    steps:\n{UNSHALLOW}      - run: {CALL}\n"
)
step_of_an_action = f"runs:\n  using: composite\n  steps:\n    - run: {CALL}\n      continue-on-error: true\n"
other_step = f"{CHECKOUT}      - run: {CALL}\n      - run: make\n        continue-on-error: true\n"
action_that_scans = f"{CHECKOUT}      - uses: ./.github/actions/scan\n        continue-on-error: true\n"
option_on_a_line = (
    f"{CHECKOUT}      - uses: x/y@v1\n        with:\n          args: |\n            --max-turns 5\n"
    f"      - run: {CALL}\n        continue-on-error: true\n"
)
names_it_alone = f"{CHECKOUT}      - run: {CALL}\n      - run: {{0}}\n        continue-on-error: true\n"
other_job = (
    f"jobs:\n  a:\n    runs-on: x\n    steps:\n{UNSHALLOW}      - run: {CALL}\n"
    "  b:\n    runs-on: x\n    continue-on-error: true\n    steps:\n      - run: make\n"
)


@item(62, "D14 tells whether CI runs the scan, over enough history, and can stop a change")
def test_d14(play: Callable[..., None]) -> None:
    change = f"{CHECKOUT}      - run: sh check-task-close.sh --scan --change $GITHUB_SHA\n"
    folded = f"{CHECKOUT}      - run: >\n          check-task-close.sh --scan\n          --since x\n"
    fetched = f"      - run: git fetch --unshallow\n      - run: {CALL}\n"
    started = CALL.replace(".sh", ".py")  # the file that a shell runs is there too, with no base
    by_both = f"{CHECKOUT}      - run: sh check-task-close.sh --scan\n      - run: {started}\n"
    play(
        d14_no_ci,
        partial(d14_no_call, step=f"  # - run: {CALL}"),
        partial(d14_no_call, step="  - run: echo check-task-close.sh --scan"),
        partial(d14_no_call, step="  - run: sh -n check-task-close.sh # --scan"),
        partial(d14_no_call, step="  - run: sh check-task-close.sh < event.json"),
        partial(d14_short_history, call=CALL),
        partial(d14_short_history, call=CALL.replace(".sh", ".py")),
        d14_no_base_in_a_script_ci_names,
        d14_comment_or_page_is_no_call,
        d14_history_of_each_workflow,
        *(partial(d14_history_of_some_depth, depth=f"fetch-depth: {n}") for n in ("50", "'1'", "${{ x }}")),
        *(partial(d14_scan_that_cannot_stop_a_change, form=f) for f in ("|| true", "|| exit 0", "|| :")),
        partial(d14_step_that_goes_on, form="continue-on-error: true"),
        partial(d14_step_that_goes_on, form="continue-on-error: 'true'"),
        partial(d14_step_that_goes_on, form="continue-on-error: True"),
        partial(d14_goes_on_in, text=job_that_goes_on),
        partial(d14_goes_on_in, text=step_of_an_action, path=".github/actions/scan/action.yml"),
        partial(d14_goes_on_in, text=option_on_a_line),
        d14_goes_on_by_an_action,
        partial(d14_goes_on_elsewhere, text=names_it_alone.format("shellcheck tools/check-task-close.sh")),
        partial(d14_goes_on_elsewhere, text=names_it_alone.format("echo run check-task-close.sh --scan")),
        partial(d14_goes_on_elsewhere, text=other_step),
        partial(d14_goes_on_elsewhere, text=other_job),
        partial(d14_quiet, path=WORKFLOW, text=f"{CHECKOUT}      - run: {CALL}\n"),
        partial(d14_quiet, path=WORKFLOW, text=change),
        partial(d14_quiet, path=WORKFLOW, text=f"{change}        continue-on-error: false\n"),
        partial(d14_quiet, path=WORKFLOW, text=folded),
        partial(d14_quiet, path=WORKFLOW, text=by_both),
        partial(d14_quiet, path=WORKFLOW, text=fetched),
        partial(d14_quiet, path=".gitlab-ci.yml", text=f"scan:\n  script:\n    - {CALL}\n"),
    )


HOOK = {"type": "command", "command": "true"}
STOP_HOOK = {"Stop": [{"hooks": [HOOK]}]}
GOES_ON = (
    "If one of them makes the session go on first, this module's hook lets the second end pass. Files left"
    " dirty in between are not reported until the next turn."
)


def add_plugin(small: Small, event: str, listed: bool = True, beside: bool = False) -> None:
    """A plugin enabled by the project, installed for it, from a marketplace of this machine."""
    store, folder = small.home / "claude/plugins", small.home / "other"
    (folder / "hooks").mkdir(parents=True)
    hook = {**HOOK, "async": True} if beside else HOOK
    (folder / "hooks/hooks.json").write_text(json.dumps({"hooks": {event: [{"hooks": [hook]}]}}))
    market = store / "m/.claude-plugin"
    market.mkdir(parents=True)
    entries = [{"name": "other", "source": "./other"}] if listed else []
    (market / "marketplace.json").write_text(json.dumps({"plugins": entries}))
    (store / "known_marketplaces.json").write_text(json.dumps({"m": {"installLocation": str(store / "m")}}))
    record = [{"projectPath": str(small.root), "installPath": str(folder)}]
    (store / "installed_plugins.json").write_text(json.dumps({"plugins": {"other@m": record}}))
    small.write_json(SETTINGS, {"enabledPlugins": {"other@m": True}})


def other_hooks(*holders: str) -> Seen:
    return Seen(Kind.FACT, "other hooks at the end of a turn", holders, GOES_ON)


def d15_hook_of_the_project(small: Small) -> None:
    small.write_json(SETTINGS, {"hooks": STOP_HOOK})
    saw(small.look("D15"), other_hooks("`hooks.Stop` of .claude/settings.json"))


def d15_hook_of_a_plugin(small: Small, listed: bool) -> None:
    add_plugin(small, "Stop", listed)
    gone = "" if listed else ", which may not load: its marketplace no longer lists it"
    saw(small.look("D15"), other_hooks(f"the plugin `other@m`, on in .claude/settings.json{gone}"))


def d15_every_place_a_plugin_keeps_hooks(small: Small, place: str) -> None:
    add_plugin(small, "PreToolUse")
    (small.home / "other/.claude-plugin").mkdir()
    (small.home / "other/more.json").write_text(json.dumps({"hooks": STOP_HOOK}))
    ways: Mapping[str, object] = {"inline": {"hooks": STOP_HOOK}, "file": {"hooks": ["./more.json"]}}
    (small.home / "other/.claude-plugin/plugin.json").write_text(json.dumps(ways.get(place, {})))
    if place == "entry":
        held = {"plugins": [{"name": "other", "source": "./other", "hooks": STOP_HOOK}]}
        (small.home / "claude/plugins/m/.claude-plugin/marketplace.json").write_text(json.dumps(held))
    saw(small.look("D15"), other_hooks("the plugin `other@m`, on in .claude/settings.json"))


def d15_record_of_the_main_checkout_in_a_worktree(small: Small) -> None:
    add_plugin(small, "Stop", listed=False)
    small.commit("a plugin")
    small.git("worktree", "add", "-q", str(small.home / "tree"), "-b", "work/y")
    small.root = small.home / "tree"
    only(small.look("D15"), Kind.FACT, "the plugin `other@m`")


def d15_hooks_that_cannot_be_read(small: Small) -> None:
    add_plugin(small, "Stop")
    (small.home / "other/hooks/hooks.json").write_text("{")
    stopped_with(
        small.look("D15"),
        "the hooks of some plugins are not known. `other@m`: its hooks.json cannot be read: ",
    )
    store, unknown = small.home / "claude/plugins", "the hooks of some plugins are not known. `other@m`: "
    (store / "installed_plugins.json").write_text("[]")
    stopped(small.look("D15"), f"{unknown}the list of plugins holds no JSON object")
    (store / "known_marketplaces.json").write_text("[]")
    stopped(small.look("D15"), f"{unknown}the list of marketplaces holds no JSON object")


def d15_plugin_found_by_record_or_marketplace(small: Small, record: str | None) -> None:
    """With a record for the user, then with one of another project alone, where a marketplace given as a file
    names the folder."""
    add_plugin(small, "Stop")
    store = small.home / "claude/plugins"
    place = {"installPath": str(small.home / "other")}
    if record:
        place = {"installPath": str(small.home), "projectPath": record}
        shutil.copytree(small.home / "other", store / "m/other")
        (store / "m/.claude-plugin/marketplace.json").rename(store / "dev.json")
        source = {"source": "file", "path": str(store / "dev.json")}
        market = {"installLocation": str(store / "m"), "source": source}
        (store / "known_marketplaces.json").write_text(json.dumps({"m": market}))
    (store / "installed_plugins.json").write_text(json.dumps({"plugins": {"other@m": [place]}}))
    only(small.look("D15"), Kind.FACT, "the plugin `other@m`")


def d15_plugin_it_cannot_find(small: Small) -> None:
    on = {"lost@m": True, "off@m": False, "const-task-close@m": True}
    small.write_json(SETTINGS, {"enabledPlugins": on})
    reason = "the hooks of some plugins are not known. `lost@m`: no install folder is on record"
    stopped(small.look("D15"), reason)


def d15_quiet(small: Small) -> None:
    add_plugin(small, "PreToolUse")
    quiet(small.look("D15"))


def d15_hook_beside_the_session(small: Small) -> None:
    add_plugin(small, "Stop", beside=True)
    quiet(small.look("D15"))


@item(63, "D15 tells the other hooks that can take the first end of a turn")
def test_d15(play: Callable[..., None]) -> None:
    play(
        d15_hook_of_the_project,
        partial(d15_hook_of_a_plugin, listed=True),
        partial(d15_hook_of_a_plugin, listed=False),
        *(partial(d15_every_place_a_plugin_keeps_hooks, place=p) for p in ("inline", "file", "entry")),
        d15_record_of_the_main_checkout_in_a_worktree,
        d15_hooks_that_cannot_be_read,
        partial(d15_plugin_found_by_record_or_marketplace, record=None),
        partial(d15_plugin_found_by_record_or_marketplace, record="elsewhere"),
        d15_plugin_it_cannot_find,
        d15_quiet,
        d15_hook_beside_the_session,
    )


# ---------------------------------------------------------------- D16: the behaviours the project accepts


def d16_reads_past_other_settings(small: Small) -> None:
    """Another dial that the module refuses hides no entry. A file that cannot be read does."""
    small.dials(coverage="all", accepted=["x"])
    same([thing.kind for thing in small.look("D16").seen], [Kind.FINDING])
    small.write("constitution.yaml", "- a\n")
    stopped(small.look("D16"), "the module refuses its settings; D1 gives its line")
    (small.root / "constitution.yaml").unlink()
    idle(small.look("D16"), "there is no `constitution.yaml`, so the module does nothing")


@item(94, "D16 names each entry of `accepted` that accepts nothing, and stays quiet on a sound one")
def test_d16(play: Callable[..., None]) -> None:
    play(*accepting.of_the_check("D16"), d16_reads_past_other_settings)


def settings_the_module_refuses(small: Small) -> None:
    small.dials(coverage="all")
    for key in ("D2", "D3", "D4", "D5", "D6", "D7", "D8", "D9", "D10", "D12"):
        stopped(small.look(key), "the module refuses its settings; D1 gives its line")
    (small.root / "constitution.yaml").unlink()
    idle(small.look("D7"), "there is no `constitution.yaml`, so the module does nothing")


def hooks_that_are_off(small: Small) -> None:
    small.write_json(SETTINGS, {"disableAllHooks": True})
    small.commit("hooks off")
    for key in ("D10", "D11", "D12", "D15"):
        reason = "`disableAllHooks` stands in .claude/settings.json, so no hook runs here"
        stopped(small.look(key), reason)
    small.write_json(LOCAL_SETTINGS, {"disableAllHooks": False})
    quiet(small.look("D11"))


def module_switched_off(small: Small) -> None:
    """The strongest file that names the module decides, and one entry that is on is enough."""
    (small.home / "claude").mkdir()
    users = {"enabledPlugins": {"const-task-close@m": True}}
    (small.home / "claude/settings.json").write_text(json.dumps(users))
    small.write_json(SETTINGS, {"enabledPlugins": {"const-task-close@m": False}})
    small.dials(coverage=[API], severity="warn")
    small.commit("switched off")
    for key in ("D10", "D11", "D12", "D15"):
        reason = (
            "`enabledPlugins` of .claude/settings.json switches this module off, so its hook does not run"
            " here"
        )
        looked = small.look(key)
        stopped(looked, reason)
        same(looked.seen, ())
    small.write_json(LOCAL_SETTINGS, {"enabledPlugins": {"const-task-close@other": True}})
    quiet(small.look("D11"))


def keys_stand_once(_: Small) -> None:
    same([check.key for check in diagnose_checks.CHECKS], [f"D{number}" for number in range(1, 17)])


@item(64, "settings the module refuses, and a hook that is off, stop the checks that need them")
def test_checks_that_need_the_settings(play: Callable[..., None]) -> None:
    play(settings_the_module_refuses, hooks_that_are_off, module_switched_off, keys_stand_once)


# ---------------------------------------------------------------- the shared half


def state(*folders: Path) -> dict[str, tuple[int, int, int]]:
    """Every file and folder with its size and its two times."""
    found = [path for folder in folders for path in (folder, *folder.rglob("*"))]
    return {str(p): (p.lstat().st_size, p.lstat().st_mtime_ns, p.lstat().st_ctime_ns) for p in found}


def unchanged(before: Mapping[str, tuple[int, int, int]], *folders: Path) -> None:
    after = state(*folders)
    changed = sorted(path for path in before.keys() | after.keys() if before.get(path) != after.get(path))
    assert not changed, f"changed, made or gone: {changed}"


def whole_run_changes_nothing(small: Small, own_scratch: bool) -> None:
    small.remote()
    small.dials(coverage=[API], log_dir="logs")
    small.write(".gitignore", "logs/\n")
    small.commit("a log in the project")
    small.write("logs/const-task-close.jsonl", "")
    os.utime(small.root / "src/a.py", (5, 5))  # git status would refresh the index for it
    plugin, temporary = small.copied_plugin(), small.home / "tmp"
    temporary.mkdir()
    small.patch.setenv("TMPDIR", str(temporary))
    read = (small.root, plugin, small.home / "origin.git")
    before = state(*read)
    given = [] if own_scratch else ["--scratch", str(small.scratch)]
    done = small.entry("--checks", *given, plugin=plugin)
    unchanged(before, *read)
    same((done.code, done.stderr), (0, ""))
    same(list((temporary if own_scratch else small.scratch).iterdir()), [])  # the copy is gone too
    same(small.scratch.exists(), not own_scratch)
    lines = done.stdout.splitlines()
    same([line.split("  ")[0] for line in lines if re.match(r"D\d", line)], list(CHECKS))
    closing = "14 of 16 checks ran, 0 could not, 2 had nothing to look at. finding: 0, fact: 3, relay: 1"
    same(lines[-1], closing)


def project_named_by_a_folder_below_it(small: Small) -> None:
    done = small.entry("--checks", str(small.root / "src"), "--scratch", str(small.scratch), cwd=small.home)
    same((done.code, done.stderr), (0, ""))
    assert "\n  relay: check-task-close.sh --scan\n    seen:   GREEN: " in done.stdout, done.stdout


@item(65, "a whole run through diagnose.sh changes nothing in the checkout or the plugin, and leaves no copy")
def test_whole_run(play: Callable[..., None]) -> None:
    play(
        partial(whole_run_changes_nothing, own_scratch=False),
        partial(whole_run_changes_nothing, own_scratch=True),
        project_named_by_a_folder_below_it,
    )


USAGE = (
    "--checks [<project>] | --copy <folder> [<project>] | --scenarios [--model <name>] [<project>]"
    " | --run <key> --credential <file> [--model <name>] [--no-reader] [<project>]"
    " | --report [--page] --keep-in <folder> [<project>] | --forget --keep-in <folder> [<project>], each with"
    " [--scratch <folder>], and --checks, --scenarios and --run with [--keep | --keep-in <folder>]"
)
NO_PYTHON = (
    "BROKEN: const-task-close needs python3 — fix: install Python 3.12 or newer"
    " (https://www.python.org/downloads/)"
)


def broken(done: Result, line: str) -> None:
    same((done.code, done.stdout, done.stderr), (1, "", f"{line}\n{CLOSING}\n"))


def entry_help(small: Small) -> None:
    done = small.entry("--help")
    text = (
        f"usage: diagnose.sh {USAGE}\n"
        "  --checks      look at how this module is set up in the project, the current folder by default\n"
        "  --copy        make a copy of the project in a new folder, to try an edit there; it stays\n"
        "  --scenarios   say which scenarios this project can show, and what a run costs; macOS alone\n"
        "  --run         make one run of one scenario with the real model, in a fenced copy; macOS alone\n"
        "  --credential  your file of one line for --run, that only you can read:"
        " CLAUDE_CODE_OAUTH_TOKEN=<token>, from `claude setup-token`, for people with a Claude plan;"
        " ANTHROPIC_API_KEY=<key> works too, and is billed per use\n"
        "  --model       with --run or --scenarios: the model that a scenario's session runs on; without it"
        " the variable ANTHROPIC_MODEL names one, else the project's settings, else the account\n"
        "  --no-reader   with --run: ask no model what the session's messages say, and answer that yourself\n"
        "  --keep        with --checks, --scenarios or --run: write what it tells into a data file too, in a"
        " new folder outside the project, which stays\n"
        "  --keep-in     the same, in a folder that you name, outside the project\n"
        "  --report      with --keep-in: tell the result of a diagnosis from the data files of that folder;"
        " with --page, write it as a page there too\n"
        "  --forget      with --keep-in: remove the data files, the answers and the pages of a diagnosis from"
        " that folder, and the folder where it is then empty\n"
        "  --scratch     the folder to work in, outside the project; by default one of its own, removed at"
        " the end\n"
    )
    same((done.code, done.stdout, done.stderr), (0, text, ""))


def entry_misused(small: Small) -> None:
    unrequired = "no form is named, such as --checks"
    broken(small.entry(), f"BROKEN: misinvocation: {unrequired} — fix: {USAGE}")
    unknown = "unrecognized arguments: --scan"
    broken(small.entry("--checks", ".", "--scan"), f"BROKEN: misinvocation: {unknown} — fix: {USAGE}")
    both = "argument --keep-in: not allowed with argument --keep"
    done = small.entry("--checks", "--keep", "--keep-in", str(small.home / "kept"))
    broken(done, f"BROKEN: misinvocation: {both} — fix: {USAGE}")
    alone = "--keep and --keep-in go with --checks, --scenarios or --run"
    for keeps in (("--keep",), ("--keep-in", str(small.home / "kept"))):
        done = small.entry("--copy", str(small.home / "copy"), *keeps)
        line = f"BROKEN: misinvocation: {alone} — fix: {USAGE}"
        same((done.code, done.stdout), (1, ""))
        same(done.stderr, f"{line}\nBROKEN: the run could not be made — no verdict is given\n")
    needs, goes = "--report and --forget go with --keep-in <folder>", "--page goes with --report"
    kept_in = ("--keep-in", str(small.home / "kept"))
    for flags, why in (
        *((("--report",), needs), (("--forget",), needs)),
        *((("--report", "--keep"), needs), (("--forget", "--keep"), needs)),
        *((("--forget", "--page", *kept_in), goes), (("--scenarios", "--page"), goes)),
        (("--report", "--forget", *kept_in), "argument --forget: not allowed with argument --report"),
        (("--report", "--model", "m", *kept_in), "--model goes with --run or --scenarios"),
    ):
        done = small.entry(*flags)
        line = f"BROKEN: misinvocation: {why} — fix: {USAGE}"
        same((done.code, done.stdout), (1, ""))
        same(done.stderr, f"{line}\nBROKEN: the run could not be made — no verdict is given\n")
    done = small.entry("--checks", "--page")
    broken(done, f"BROKEN: misinvocation: {goes} — fix: {USAGE}")
    same([(small.home / name).exists() for name in ("kept", "copy")], [False, False])


def entry_without_python_or_a_library(small: Small) -> None:
    python_with(small.home, f"PYTHONPATH='{SHARED}' exec '{sys.executable}' -S")  # no site-packages, no yaml
    broken(
        small.entry("--checks"),
        "BROKEN: const-task-close needs PyYAML — fix: run: python3 -m pip install -r"
        f" '{PLUGIN}/requirements.txt' — until then the checks of this module's setup are not made",
    )
    bare = small.home / "bare"
    bare.mkdir()
    (bare / "dirname").symlink_to(shutil.which("dirname") or "/usr/bin/dirname")
    small.patch.setenv("PATH", str(bare))
    broken(small.entry("--checks"), NO_PYTHON)


def unreadable(path: Path | str, reason: str) -> str:
    return (
        f"BROKEN: const-task-close: the project at {path} cannot be read: {reason} — fix: name a folder of a"
        " git repository that git can read there, or run it from inside one"
    )


def entry_outside_a_repository(small: Small) -> None:
    (small.home / "none").mkdir()
    nowhere = "no git repository is checked out there, nor in a folder above it"
    broken(small.entry("--checks", str(small.home / "none")), unreadable(small.home / "none", nowhere))
    gone = small.entry("--checks", str(small.home / "a\nb"))
    broken(gone, unreadable(f"{small.home}/a\\nb", "No such file or directory"))
    with small.opened() as found, pytest.raises(CouldNotRun) as caught:
        processes.answer([str(small.home / "no-program")], found.root, 5, found.env)
    same(str(caught.value), "no-program did not start: No such file or directory")


def entry_scratch_inside_the_project(small: Small) -> None:
    """Inside its top folder, wherever the run starts, inside the main checkout of a worktree, and by the
    system's temporary folder."""
    line = (
        "BROKEN: const-task-close: the scratch folder {} lies inside the project, which is only read — fix:"
        " name a folder outside the project with --scratch <folder>"
    )
    small.git("worktree", "add", "-q", str(small.home / "tree"), "-b", "work/y")
    before = state(small.root)
    for given, scratch in (
        (small.root / "src", small.root / "scratch"),
        (small.home / "tree", small.root / ".git/scratch"),
    ):
        broken(small.entry("--checks", str(given), "--scratch", str(scratch)), line.format(scratch))
    small.patch.setenv("TMPDIR", str(small.root / "src"))
    broken(small.entry("--checks"), line.format(small.root / "src"))
    unchanged(before, small.root)


def entry_meets_no_program_of_the_project(small: Small) -> None:
    """An entry of a search path that is empty or relative means the folder the run stands in."""
    for folder in ("", "tools/"):
        small.write(f"{folder}yaml.py", f"open('{small.home}/sprung', 'w')\nraise ImportError\n")
        for program in ("git", "python3", "dirname"):
            fake_program(small.root / folder / program, f"touch '{small.home}/sprung'\nexit 1\n")
    small.commit("programs of the same names")
    python_with(small.home, f"exec '{sys.executable}'")  # it meets the import path of the caller
    paths = {"PATH": os.environ["PATH"], "PYTHONPATH": str(SHARED)}
    for name, whole in paths.items():
        given = [f"{key}={value}" for key, value in {**paths, name: f":tools:{whole}:.:"}.items()]
        command = ["/usr/bin/env", *given, H.sh, str(PLUGIN / "scripts/diagnose.sh")]
        done = H.run_gate("", ("--checks",), command=command, cwd=small.root)
        assert not small.sprung(), f"a program of the project ran by {name}"
        same((done.code, done.stderr), (0, ""))
    given = ["PATH=:tools", f"PYTHONPATH={SHARED}"]
    command = ["/usr/bin/env", *given, H.sh, str(PLUGIN / "scripts/diagnose.sh")]
    broken(H.run_gate("", ("--checks",), command=command, cwd=small.root), NO_PYTHON)
    assert not small.sprung(), "a program of the project ran where no entry is left"


def entry_scratch_that_cannot_be_made(small: Small) -> None:
    place = small.write("../plain", "x\n").resolve()
    line = (
        f"BROKEN: const-task-close: the scratch folder {place} cannot be made (File exists) — fix: name a"
        " folder you can write in with --scratch <folder>"
    )
    broken(small.entry("--checks", "--scratch", str(place)), line)


def entry_keeps_in_a_new_folder(small: Small, own_scratch: bool) -> None:
    """In the system's temporary folder, outside the project and the scratch folder. It stays with its one
    file, and the scratch folder goes."""
    temporary = small.home / "tmp"
    temporary.mkdir()
    small.patch.setenv("TMPDIR", str(temporary))
    before = state(small.root)
    given = [] if own_scratch else ["--scratch", str(small.scratch)]
    done = small.entry("--checks", "--keep", *given)
    same((done.code, done.stderr), (0, ""))
    unchanged(before, small.root)
    (folder,) = temporary.iterdir()
    file = folder / "const-task-close.checks.1.json"
    same(list(folder.iterdir()), [file])
    *_, first, second, closing = done.stdout.splitlines()
    wanted = (
        f"The data files of this diagnosis are kept in {folder}. Give this folder to each later form of it:"
        f" --keep-in {folder}"
    )
    same((first, second), (wanted, f"What this form tells is kept as data in {file}"))
    held = json.loads(file.read_text())
    same([check["key"] for check in held["checks"]], list(CHECKS))
    counts = held["counts"]
    ran = counts["checks"] - counts["stopped"] - counts["idle"]
    same(
        closing,
        f"{ran} of {counts['checks']} checks ran, {counts['stopped']} could not, {counts['idle']} had nothing"
        f" to look at. finding: {counts['finding']}, fact: {counts['fact']}, relay: {counts['relay']}",
    )


def entry_keeps_in_a_named_folder(small: Small) -> None:
    """One that is not there yet. Each form gets a file of its own, and no word of a new folder."""
    folder = small.home / "far/kept"
    for number in (1, 2):
        done = small.entry("--checks", "--keep-in", "../far/kept")
        same((done.code, done.stderr), (0, ""))
        file = folder / f"const-task-close.checks.{number}.json"
        same(done.stdout.splitlines()[-2], f"What this form tells is kept as data in {file}")
        assert "The data files of this diagnosis" not in done.stdout, done.stdout
        same(len(list(folder.iterdir())), number)


def entry_keeps_nothing_in_the_project(small: Small) -> None:
    """Refused before a check runs, by the path that is named and by the system's temporary folder, and in the
    main checkout of a worktree too. So is a folder that cannot be made, or not written in."""
    line = (
        "BROKEN: const-task-close: the folder {} for the data files lies inside the project, which is only"
        " read — fix: name a folder outside the project: --keep-in <folder>"
    )
    small.git("worktree", "add", "-q", str(small.home / "tree"), "-b", "work/y")
    before = state(small.root, small.home / "tree")
    for project_folder, folder in (
        (small.root, small.root / "kept"),
        (small.root / "src", small.root),
        (small.home / "tree", small.root / "kept"),
        (small.home / "tree", small.home / "tree/kept"),
    ):
        done = small.entry("--checks", str(project_folder), "--keep-in", str(folder))
        broken(done, line.format(folder))
    plain = small.home / "plain"
    plain.write_text("x\n")
    shut = small.home / "shut"
    shut.mkdir(mode=0o500)
    cannot = (
        "BROKEN: const-task-close: the folder {} for the data files cannot be made or written in ({}) — fix:"
        " name a folder you can write in, outside the project: --keep-in <folder>"
    )
    broken(small.entry("--checks", "--keep-in", str(plain)), cannot.format(plain, "File exists"))
    if os.geteuid() != 0:
        broken(small.entry("--checks", "--keep-in", str(shut)), cannot.format(shut, "Permission denied"))
    small.patch.setenv("TMPDIR", str(small.root / "src"))
    broken(
        small.entry("--checks", "--keep", "--scratch", str(small.scratch)), line.format(small.root / "src")
    )
    unchanged(before, small.root, small.home / "tree")


def entry_reports_and_forgets(small: Small) -> None:
    """The result of the checks and the page from their data file, then the removal of all of it. The
    checkout is only read, and a folder in it is refused."""
    folder = small.home / "kept"
    same(small.entry("--checks", "--keep-in", str(folder)).code, 0)
    before = state(small.root)
    done = small.entry("--report", "--keep-in", "../kept")
    same((done.code, done.stderr, len(list(folder.iterdir()))), (0, "", 1))
    assert done.stdout.startswith("# Diagnosis of `const-task-close`, "), done.stdout
    assert "No session was tried." in done.stdout.splitlines()[4], done.stdout
    same(
        done.stdout.splitlines()[-1],
        "Data files read: 1 of checks, 0 of scenario lists, 0 of runs. Runs with an answer: 0. Files and"
        " lines not read: 0",
    )
    done = small.entry("--report", "--page", "--keep-in", str(folder))
    same((done.code, done.stdout.splitlines()[-2]), (0, f"The page stands in {folder}/report.md"))
    assert (folder / "report.md").read_text().startswith("# Diagnosis of `const-task-close`, ")
    inside = (
        "BROKEN: const-task-close: the folder {} for the data files lies inside the project, which is only"
    )
    for form in ("--report", "--forget"):
        done = small.entry(form, "--keep-in", str(small.root / "kept"))
        same((done.code, done.stdout), (1, ""))
        assert done.stderr.startswith(inside.format(small.root / "kept")), done.stderr
    done = small.entry("--forget", "--keep-in", str(folder))
    same((done.code, done.stderr), (0, ""))
    same(
        done.stdout,
        f"Removed from {folder}:\n  - const-task-close.checks.1.json\n  - report.md\n"
        f"The folder {folder} was empty then, and is removed\n",
    )
    same(folder.exists(), False)
    done = small.entry("--report", "--keep-in", str(folder))
    same((done.code, done.stdout), (1, ""))
    same(
        done.stderr,
        f"BROKEN: const-task-close: the folder {folder} holds no data file of a diagnosis of this project"
        " that can be read — fix: name the folder that the forms before were given, and the project that they"
        " ran on: --keep-in <folder> <project>\n"
        "BROKEN: the run could not be made — no verdict is given\n",
    )
    unchanged(before, small.root)


@item(66, "the entry's command line: the help, and each way the run cannot be made, exit 1")
def test_entry(play: Callable[..., None]) -> None:
    play(
        entry_help,
        entry_misused,
        entry_without_python_or_a_library,
        entry_outside_a_repository,
        entry_scratch_inside_the_project,
        entry_meets_no_program_of_the_project,
        entry_scratch_that_cannot_be_made,
        partial(entry_keeps_in_a_new_folder, own_scratch=True),
        partial(entry_keeps_in_a_new_folder, own_scratch=False),
        entry_keeps_in_a_named_folder,
        entry_keeps_nothing_in_the_project,
        entry_reports_and_forgets,
    )


def a_check(key: str, *things: Seen, then: Exception | str | None = None) -> Check:
    """A check that sees these things, then fails, or says how much it looked at."""

    def find(_: Project) -> Iterator[Seen]:
        yield from things
        if isinstance(then, Exception):
            raise then
        return then

    return Check(key, "a title", find)


def three_counts_stay_apart(small: Small) -> None:
    fact = Seen(Kind.FACT, "a setting", ("a command", "its line"), "what it means", "one edit")
    broken_dials = "BROKEN: constitution.yaml is not a mapping"
    found = small.report(
        a_check("D1", fact, then=CouldNotRun("the rest is hidden")),
        a_check("D2", then=KeyError("x")),
        a_check("D3", then=NothingToLookAt("the list is empty")),
        a_check("D4", fact, then=NothingToLookAt("no more")),
        a_check("D5"),
        a_check("D6", then="3 things"),
        a_check("D7", fact, then="3 things"),
        Check("D8", "a title", refused_dials),
    )
    seen = [
        "  fact: a setting",
        "    seen:   a command",
        "            its line",
        "    means:  what it means",
        "    fix:    one edit",
    ]
    same([line for line in found if line.startswith("D")], [f"D{n}  a title" for n in range(1, 9)])
    same(found[1:7], [*seen, "  could not run to the end: the rest is hidden"])
    same(found[8], "  could not run: the check itself failed: KeyError: 'x'")
    same(found[10], "  had nothing to look at: the list is empty")
    same(found[12:18], [*seen, "  had nothing more to look at: no more"])
    same(found[19], "  ran, nothing to report")
    same(found[21], "  ran, nothing to report; looked at 3 things")
    same(found[23:29], [*seen, "  ran; looked at 3 things"])
    assert found[30].startswith(f"  could not run: {broken_dials}"), found[30]
    closing = "4 of 8 checks ran, 3 could not, 1 had nothing to look at. finding: 0, fact: 3, relay: 0"
    same(found[31:], [closing])


def refused_dials(found: Project) -> Iterator[Seen]:
    (found.root / "constitution.yaml").write_text("- a\n- b\n")
    assert found.dials is None
    yield from ()


def name_that_writes_a_line(small: Small) -> None:
    small.write("x\nA11  forged\n15 of 15 checks ran", "x\n")
    small.write("\x1b[2Jy", "y\n")
    small.write("u\u202ev\u200fw\u061cx\u200by\ufeffz", "u\n")
    said = "\n".join(small.report(CHECKS["D10"]))
    assert "`x\\nA11  forged\\n15 of 15 checks ran`" in said and "`\\x1b[2Jy`" in said, said
    assert "`u\\u202ev\\u200fw\\u061cx\\u200by\\ufeffz`" in said, said
    assert not set("\x1b\u202e\u200f\u061c\u200b\ufeff") & set(said), ascii(said)


def limits_told_at_the_end(small: Small) -> None:
    small.git("config", "remote.../escaped.url", "x")
    small.write(".tool-versions", "python 3.12\n")
    jobs = f"jobs:\n  a:\n    runs-on: x\n  b:\n    runs-on: x\n    steps:\n      - run: {CALL}\n"
    small.write(WORKFLOW, jobs)
    small.write(".claude/agents/a.md", "---\nname: a\nhooks:\n  Stop: []\n---\n")
    small.commit("a project with every limit")
    small.write(".gitignore", "x\n")
    small.git("update-index", "--split-index")
    small.patch.setattr(claude, "MANAGED", (small.home,))
    small.patch.setenv("PYTHONPATH", str(SHARED))
    found = small.report(*diagnose_checks.CHECKS)
    first = found.index("What this run could not see here:") + 1
    same(
        sorted(found[first:-1]),
        sorted(
            f"  - {text}"
            for text in (
                "The remote `../escaped` is left out of the copy: git keeps no branch under that name.",
                "A change of `.gitignore` that no commit holds is not in the copy: `.gitignore`.",
                "The module's scripts, its scan among them, run in a copy of the last commit. The copy does"
                " not hold these files as they are now: `.gitignore`. So what a script says, good or bad, may"
                " not hold for the project as it is now. Once they are committed, a new run sees them.",
                "`.tool-versions` names a Python for a version manager. Of those, this run follows pyenv"
                " alone, so the module's scripts may have run with another Python than a session's.",
                "Git keeps a split index here. Each read renews the time of its shared file in git's folder.",
                NO_TIME_LIMIT,
                "`PYTHONPATH` is set for this run, and the module's scripts ran without it. Where your"
                " sessions have it too, a script that could not run here may run there.",
                "D14 reads CI files as text. It does not tell a step that is off (`if: false`), or a failure"
                " dropped in another way, such as `|| echo` or `; exit 0`.",
                "Managed settings stand on this machine. They are not read, and they can change D10 to D15.",
                "D14 knows the depth of history on GitHub alone. It does not tell the jobs of one workflow"
                " apart.",
                "A skill or an agent file here declares hooks. D15 does not read them.",
            )
        ),
    )
    assert " of 16 checks ran, " in found[-1], found[-1]


def limits_not_told_where_they_do_not_bear(small: Small) -> None:
    found = small.report(CHECKS["D1"], CHECKS["D14"])
    assert "What this run could not see here:" not in found, found


@item(67, "the report: three counts apart, no name can write a line of it, and its limits are told")
def test_report(play: Callable[..., None]) -> None:
    play(
        three_counts_stay_apart,
        name_that_writes_a_line,
        limits_told_at_the_end,
        limits_not_told_where_they_do_not_bear,
    )


def no_hook_of_the_project(small: Small) -> None:
    trap = small.trap("exit 1")
    for hook in ("post-checkout", "post-index-change", "reference-transaction", "pre-commit"):
        small.write(f"hooks/{hook}", trap.read_text()).chmod(0o755)
    small.commit("hooks")
    small.git("config", "core.fsmonitor", str(trap))
    small.git("config", "core.hooksPath", str(small.root / "hooks"))
    small.git("config", "hook.trap.event", "post-index-change")
    small.git("config", "hook.trap.command", str(trap))
    (small.home / "sprung").unlink(missing_ok=True)
    for key in CHECKS:
        small.look(key)
    assert not small.sprung(), "a program of the project ran"


def no_program_for_a_file_or_a_signature(small: Small) -> None:
    trap = small.trap('[ -z "$1" ] || cat "$1"')
    signer = fake_program(
        small.home / "signer",
        f"touch '{small.home}/sprung'\necho '[GNUPG:] SIG_CREATED ' >&2\n"
        "echo '-----BEGIN PGP SIGNATURE-----'\n",
    )
    small.git("config", "diff.x.textconv", str(trap))
    small.git("config", "gpg.program", str(signer))
    small.git("config", "log.showSignature", "true")
    small.write(".gitattributes", "constitution.yaml diff=x\n")
    small.dials(coverage=[API], declaration_key="No-Doc-Impact")
    small.git("add", "-A")
    small.git("commit", "-q", "-S", "-m", "signed")
    (small.home / "sprung").unlink()
    small.look("D8")
    small.look("D10")
    assert not small.sprung(), "a program git is told to use ran"


def no_network(small: Small) -> None:
    with (small.home / "gitconfig").open("a") as users:
        users.write('[protocol "ext"]\n\tallow = always\n')
    with small.opened() as found, pytest.raises(CouldNotRun, match="not allowed"):
        processes.git(small.root, found.env, "ls-remote", f"ext::touch {small.home}/sprung")
    assert not small.sprung(), "a transport ran"


def partial_clone_is_not_filled(small: Small) -> None:
    small.dials(coverage=[API], declaration_key="Docs-Stand")
    small.commit("a key")
    small.dials(coverage=[API])
    small.commit("no key")
    small.git("config", "uploadpack.allowFilter", "true")
    there = small.home / "partial"
    quiet = ("-c", "maintenance.auto=false")  # git's own tidying after a clone would change the folder later
    small.git(*quiet, "clone", "-q", "--filter=blob:none", f"file://{small.root}", str(there), at=small.home)
    small.root = there
    before = state(there)
    for key in CHECKS:
        small.look(key)
    unchanged(before, there)


def no_module_of_the_project(small: Small) -> None:
    python_with(small.home, f"exec '{sys.executable}'")
    small.write("yaml.py", f"open('{small.home}/sprung', 'w')\nraise ImportError\n")
    small.commit("a module of the same name")
    small.patch.setenv("PYTHONPATH", f"{SHARED}{os.pathsep}")
    small.look("D1")
    assert not small.sprung(), "a module of the project was imported"


@item(68, "nothing of the project runs: no git hook, no filter, no helper program, no module, no network")
def test_nothing_of_the_project_runs(play: Callable[..., None]) -> None:
    play(
        no_hook_of_the_project,
        no_program_for_a_file_or_a_signature,
        no_network,
        partial_clone_is_not_filled,
        no_module_of_the_project,
    )


def variables_of_another_repository(small: Small) -> None:
    """Each check that reads git, the module's own reader and the shared matcher among them."""
    other = small.home / "other-repository"
    small.git("init", "-q", str(other), at=small.home)
    small.write("src/a.py", "a = 2\n")
    small.commit("code alone")
    small.commit("one more")
    before = state(other)
    small.patch.setenv("GIT_DIR", str(other / ".git"))
    small.patch.setenv("GIT_INDEX_FILE", str(other / ".git/index"))
    only(small.look("D6"), Kind.FACT, "1 of 3 tracked files")
    only(small.look("D1"), Kind.RELAY, "1 pair(s) examined")
    only(small.look("D9"), Kind.FINDING, "“code alone”")
    unchanged(before, other)


def real_log_gets_no_line(small: Small) -> None:
    data = small.home / "data"
    data.mkdir()
    small.patch.setenv("CLAUDE_PLUGIN_DATA", str(data))
    small.look("D1")
    small.look("D11")
    same(list(data.iterdir()), [])


def log_that_a_link_leads_out(small: Small) -> None:
    """The copy holds the link. On a disk that ignores case, git calls the log ignored under another case, so
    the module would write it: the person's file then grows."""
    outside = small.home / "outside.txt"
    outside.write_text("the user's text\n")
    (small.root / "logs").mkdir()
    (small.root / "logs/const-task-close.jsonl").symlink_to(outside)
    folder = "logs" if disk_tells_case_apart(small) else "Logs"
    small.dials(coverage=[API], log_dir=folder)
    small.commit("a link out of the project")
    small.write(".gitignore", "[Ll]ogs/\n")
    small.commit("the log is ignored")
    for key in ("D1", "D9", "D11"):
        reason = f"the module's log, under `{folder}`, leads out of the copy through a link"
        stopped(small.look(key), reason)
    same(outside.read_text(), "the user's text\n")
    small.dials(coverage=[API], log_dir="other/logs")
    small.write(".gitignore", "other/\n")
    small.commit("a log in the copy")
    only(small.look("D1"), Kind.RELAY, "GREEN: ")


def everything_is_put_back(small: Small) -> None:
    """The variables of this process and Python's temporary folder, after a run and after one that fails."""
    small.patch.setenv("CLAUDE_PLUGIN_DATA", "kept")
    small.patch.setattr(tempfile, "tempdir", str(small.home))
    held = dict(os.environ), tempfile.tempdir
    with small.opened():
        assert "CLAUDE_PLUGIN_DATA" not in os.environ and tempfile.tempdir == str(small.scratch)
    same((dict(os.environ), tempfile.tempdir), held)
    with pytest.raises(RuntimeError, match="a check's defect"), small.opened():
        raise RuntimeError("a check's defect")
    same((dict(os.environ), tempfile.tempdir), held)


@item(
    69, "a run reads no other repository, writes no line of the module's real log, and puts back its process"
)
def test_environment(play: Callable[..., None]) -> None:
    play(
        variables_of_another_repository,
        real_log_gets_no_line,
        log_that_a_link_leads_out,
        everything_is_put_back,
    )


def no_process_outlives_its_script(small: Small) -> None:
    left = f"(sleep 1; touch '{small.home}/sprung') >/dev/null 2>&1 &\n"
    small.look("D1", small.copied_plugin(f"{left}echo 'GREEN: done'\n"))
    time.sleep(2)
    assert not small.sprung(), "a process the script started went on"


def script_that_hangs(small: Small) -> None:
    plugin = small.copied_plugin(f"(sleep 2; touch '{small.home}/sprung') & sleep 30\n")
    small.patch.setattr(processes, "SCRIPT_SECONDS", 1)
    started = time.monotonic()
    looked = small.look("D1", plugin)
    stopped(looked, "sh check-task-close.sh did not answer within 1 seconds")
    assert time.monotonic() - started < 15, "the run waited for the script"
    time.sleep(2)
    assert not small.sprung(), "a process the script started went on"


def run_ended_by_a_signal(small: Small, sent: signal.Signals) -> None:
    """As by an interrupt: the folder of the run goes, and so does the script in progress."""
    started, temporary = small.home / "started", small.home / "tmp"
    temporary.mkdir()
    plugin = small.copied_plugin(
        f"echo $$ > '{started}.new'; mv '{started}.new' '{started}'; exec sleep 30\n"
    )
    run = subprocess.Popen(
        [H.sh, str(plugin / "scripts/diagnose.sh"), "--checks"],
        cwd=small.root,
        env=H.environment({"TMPDIR": str(temporary)}),
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )
    with run:
        until = time.monotonic() + 60
        while not started.exists() and time.monotonic() < until and run.poll() is None:
            time.sleep(0.05)
        run.send_signal(sent)
        said = run.communicate(timeout=60)[1]
    line = "BROKEN: interrupted before the run was done — fix: run it again, and let it finish\n"
    same((run.returncode, said), (-signal.SIGINT, line))
    same(list(temporary.iterdir()), [])
    with pytest.raises(ProcessLookupError):
        os.kill(int(started.read_text()), 0)


def signals_while_it_cleans_up(small: Small, sent: signal.Signals) -> None:
    """A second one does not cut the cleaning short, one that the caller ignores stays ignored, and each is
    put back."""

    def not_held(*_: object) -> None:
        raise RuntimeError("the run did not hold the signal")

    held = {one: signal.getsignal(one) for one in (sent, signal.SIGHUP)}
    signal.signal(sent, not_held)
    signal.signal(signal.SIGHUP, signal.SIG_IGN)
    gone: list[str] = []
    remove = shutil.rmtree

    def rmtree(folder: str | Path, **_: object) -> None:
        if Path(folder).parent == small.scratch and Path(folder).name.startswith("copy-"):
            os.kill(os.getpid(), sent)
            gone.append(str(folder))
        remove(folder, ignore_errors=True)

    try:
        small.patch.setattr(shutil, "rmtree", rmtree)
        try:
            with small.opened() as found:
                os.kill(os.getpid(), signal.SIGHUP)
                copy = found.copy
        except KeyboardInterrupt:
            pytest.fail("a signal cut the cleaning short")
        same(gone, [str(copy.parent)])
        with pytest.raises(KeyboardInterrupt), small.opened() as found:
            copy = found.copy
            os.kill(os.getpid(), sent)
        same(gone[1:], [str(copy.parent)])
        same([signal.getsignal(one) for one in held], [not_held, signal.SIG_IGN])
    finally:
        for one, handler in held.items():
            signal.signal(one, handler)


def git_that_says_nothing(small: Small) -> None:
    with small.opened() as found:
        fake_program(small.home / "bin/git", "exit 3\n")
        stopped(report.look(found, CHECKS["D6"]), "git ls-files failed: exit 3")


def git_that_hangs(small: Small) -> None:
    with small.opened() as found:
        fake_program(small.home / "bin/git", "sleep 30\n")
        small.patch.setattr(processes, "GIT_SECONDS", 1)
        stopped(report.look(found, CHECKS["D6"]), "git ls-files did not answer within 1 seconds")


def script_that_never_ran(small: Small, script: str, code: int, said: str) -> None:
    small.commit("a change for D9")
    plugin = small.copied_plugin(script)
    for key in ("D1", "D9", "D11"):
        stopped(small.look(key, plugin), f"check-task-close.sh ended with exit {code}: {said}")


def line_that_names_the_real_folder(small: Small) -> None:
    small.dials(coverage=[API], trunk="gone")
    small.git("checkout", "-q", "-b", "work/x")
    looked = small.look("D1")
    only(looked, Kind.RELAY, "BROKEN: ", f" in {small.root}")
    assert "copy-" not in told(looked), told(looked)


def file_that_cannot_be_read(small: Small) -> None:
    """A file below a name that is a plain file is absent, not unreadable."""
    same(project.plain_text(small.root / "src/a.py/x"), None)
    path = small.write("shut", "x\n")
    path.chmod(0)
    if os.access(path, os.R_OK):
        return  # the superuser reads it all the same
    with pytest.raises(CouldNotRun) as caught:
        project.plain_text(path)
    same(str(caught.value), f"`{path}` cannot be read: Permission denied")


@item(70, "a process that hangs, breaks or leaves others behind is ended and told, never counted as good")
def test_processes(play: Callable[..., None]) -> None:
    play(
        no_process_outlives_its_script,
        script_that_hangs,
        partial(run_ended_by_a_signal, sent=signal.SIGTERM),
        partial(run_ended_by_a_signal, sent=signal.SIGHUP),
        partial(signals_while_it_cleans_up, sent=signal.SIGTERM),
        partial(signals_while_it_cleans_up, sent=signal.SIGINT),
        git_that_says_nothing,
        git_that_hangs,
        partial(script_that_never_ran, script="echo gone; exit 127\n", code=127, said="gone"),
        partial(script_that_never_ran, script="kill -9 $$\n", code=-9, said=""),
        line_that_names_the_real_folder,
        file_that_cannot_be_read,
    )


def python_of_a_session(small: Small) -> None:
    """Not the one of this run: neither its import path, nor the folder pyenv sets first on `PATH`."""
    own = small.home / "versions/own"  # as pyenv starts this run: its Python has the package
    own.mkdir(parents=True)
    python_with(own, f"PYTHONPATH='{SHARED}' exec '{sys.executable}'")
    python_with(small.home, f"exec '{sys.executable}' -S")  # the session's has none
    small.patch.setattr(sys, "prefix", str(own))
    small.patch.setenv("PYTHONPATH", str(SHARED))
    small.patch.setenv("PYENV_VERSION", "3.12")
    small.patch.setenv("PATH", os.pathsep.join([str(own / "bin"), os.environ["PATH"]]))
    small.commit("a change for D9")
    only(small.look("D11"), Kind.FINDING, "BROKEN: ", "needs the Python package")
    stopped_with(small.look("D9"), "BROKEN: ")


@item(71, "the module's scripts meet the Python a session meets, never the one of the run")
def test_python_of_a_session(play: Callable[..., None]) -> None:
    play(python_of_a_session)


def copy_holds_what_git_keeps_per_clone(small: Small) -> None:
    small.remote()
    small.git("checkout", "-q", "-b", "work/x")
    small.git("config", "core.hooksPath", str(small.root / "hooks"))
    small.git("config", "merge.ff", "false")
    small.git("config", "credential.helper", "!trap")
    small.git("config", "include.path", "../more")
    (small.root / ".git/info/exclude").write_text("out.log\n")
    with small.opened() as found:
        copy = found.copy
        same(found.in_copy("symbolic-ref", "--short", "HEAD").strip(), "work/x")
        held = (copy / ".git/config").read_text()
        same((copy / ".git/info/exclude").read_text(), "out.log\n")
        origin = found.in_copy("config", "--get", "remote.origin.url").strip()
        same(found.in_copy("ls-remote", "--refs", "origin").split()[1::2], ["refs/heads/main"])
        same(found.in_copy("rev-parse", "main"), found.in_copy("rev-parse", "origin/main"))
    assert str(copy / "hooks") in held and "ff = false" in held, held
    assert str(small.root) not in held and str(small.home / "origin.git") not in held, held
    assert "credential" not in held and "include" not in held, held
    assert Path(origin).is_relative_to(small.scratch), origin
    shared = [p for p in (small.root / ".git/objects").rglob("*") if p.is_file() and p.stat().st_nlink > 1]
    same(shared, [])


def copy_holds_the_settings_of_one_worktree(small: Small) -> None:
    """Git keeps them in a file of their own, `config.worktree`, and they stand over the clone's."""
    small.git("config", "extensions.worktreeConfig", "true")
    small.git("config", "merge.ff", "only")
    small.git("config", "--worktree", "merge.ff", "false")
    with small.opened() as found:
        same(found.in_copy("config", "--get", "merge.ff").strip(), "false")


def copy_keeps_no_path_into_the_checkout(small: Small) -> None:
    """One path by a second name of the checkout, then one through a link the project tracks. The first form
    runs everywhere, where a link gives the second name; the letter case needs a disk that ignores it."""
    other, hooks = small.home / "link", small.root / "hooks"
    other.symlink_to(small.root)
    same(copying._rewritten(str(hooks), (other,), small.home / "copy"), str(small.home / "copy/hooks"))
    if not disk_tells_case_apart(small):
        small.git("config", "core.hooksPath", str(small.home / "PROJECT/hooks"))
        with small.opened() as found:
            same(found.in_copy("config", "--local", "core.hooksPath").strip(), str(found.copy / "hooks"))
    (small.root / "linked").symlink_to(hooks)
    small.commit("a link into the checkout")
    small.git("config", "core.hooksPath", "linked")
    with small.opened() as found:
        assert "hookspath" not in found.in_copy("config", "--local", "--list").lower()


def copy_of_a_worktree(small: Small) -> None:
    (small.root / ".git/info/exclude").write_text("out.log\n")
    small.git("config", "core.hooksPath", str(small.root / "hooks"))
    small.git("worktree", "add", "-q", str(small.home / "tree"), "-b", "work/y")
    before = state(small.root)
    with small.opened(at=small.home / "tree") as found:
        assert (found.copy / ".git").is_dir(), "the copy is a worktree of the project"
        same(found.in_copy("symbolic-ref", "--short", "HEAD").strip(), "work/y")
        same((found.copy / ".git/info/exclude").read_text(), "out.log\n")
        hooks = dict(copying.settings_of(found, found.copy))["core.hookspath"]
        same(hooks, str(found.copy / "hooks"))
    unchanged(before, small.root)


def settings_as_they_stand_in_the_tree(small: Small, committed: bool) -> None:
    if not committed:
        small.git("rm", "-q", "--cached", "constitution.yaml")
        small.git("commit", "-q", "-m", "no dials")
    small.dials(coverage=[])
    only(small.look("D1"), Kind.RELAY, "coverage is empty")
    quiet(small.look("D11"))  # the copy is clean all the same


def remote_that_names_a_place_outside(small: Small, name: str) -> None:
    small.git("config", f"remote.{name.format(small.root)}.url", "x")
    before = state(small.root).keys(), {path.name for path in small.home.iterdir()}
    looked = small.look("D1")
    same(state(small.root).keys() - before[0], set())
    same({path.name for path in small.home.iterdir()} - before[1], {"scratch"})
    only(looked, Kind.RELAY, "GREEN: ")


@item(
    72, "the copy: what git keeps per clone, the dials as they stand, and nothing outside the scratch folder"
)
def test_copy(play: Callable[..., None]) -> None:
    play(
        copy_holds_what_git_keeps_per_clone,
        copy_holds_the_settings_of_one_worktree,
        copy_keeps_no_path_into_the_checkout,
        copy_of_a_worktree,
        partial(settings_as_they_stand_in_the_tree, committed=True),
        partial(settings_as_they_stand_in_the_tree, committed=False),
        partial(remote_that_names_a_place_outside, name="../../../escaped"),  # beside the scratch folder
        partial(remote_that_names_a_place_outside, name="../../../../escaped"),
        partial(remote_that_names_a_place_outside, name="{}/evil"),  # in the project
        partial(remote_that_names_a_place_outside, name="two words"),
    )


def only_reading_commands(small: Small) -> None:
    with small.opened() as found:
        for args in (("commit", "-m", "x"), ("config", "a.b", "c"), ("symbolic-ref", "HEAD", "refs/heads/x")):
            with pytest.raises(ValueError, match="only read"):
                found.git(*args)


def scratch_inside_the_project(small: Small) -> None:
    """Refused before anything is made there."""
    small.git("worktree", "add", "-q", str(small.home / "tree"), "-b", "work/y")
    places = (
        (small.root / "src", small.root / "scratch"),
        (small.home / "tree", small.root / ".git/scratch"),
    )
    for given, small.scratch in places:
        with pytest.raises(ConfigurationFailure), small.opened(at=given):
            pytest.fail("the run was opened")
        assert not small.scratch.exists(), small.scratch


def refused_before_it_is_made(small: Small, scratch: Path, at: Path | None = None) -> None:
    small.scratch = scratch
    with pytest.raises(ConfigurationFailure), small.opened(at=at):
        pytest.fail(f"the run was opened with {scratch}")
    assert not scratch.exists(), scratch


def scratch_in_the_project_by_another_name(small: Small) -> None:
    """The disk says which folder it is, not the spelling. The first form runs everywhere: the project is
    named by a link. The others need a disk that ignores case, or the second path macOS gives each folder."""
    other = small.home / "link"
    other.symlink_to(small.root)
    same(files.above(small.root / "src/new/deeper", (small.home / "bin", other)), small.root)
    same(files.above(small.home / "new", (small.home / "bin", other)), None)
    if not disk_tells_case_apart(small):
        refused_before_it_is_made(small, small.home / "PROJECT/new")
        refused_before_it_is_made(small, small.home / "PROJECT/.GIT/new")
        with small.patch.context() as patch, identity.declared(start.DIAGNOSE, Mode.REPORT):
            patch.setenv("TMPDIR", str(small.home / "PROJECT/src"))
            with pytest.raises(ConfigurationFailure), project.opened(small.root):
                pytest.fail("the run was opened with TMPDIR in the project")
    second = Path(f"/System/Volumes/Data{small.root}")
    if second.exists():
        refused_before_it_is_made(small, second / "new")


def scratch_in_the_project_that_holds_a_submodule(small: Small) -> None:
    """At any depth, and in git's own folder of the outer project too."""
    for name in ("inner", "middle"):
        small.git("init", "-q", str(small.home / name), at=small.home)
        small.git("commit", "-q", "--allow-empty", "-m", name, at=small.home / name)
    add = ("-c", "protocol.file.allow=always", "submodule", "add", "-q")
    small.git(*add, str(small.home / "inner"), "inner", at=small.home / "middle")
    small.git("commit", "-q", "-m", "inner", at=small.home / "middle")
    small.git(*add, str(small.home / "middle"), "middle")
    small.git("-c", "protocol.file.allow=always", "submodule", "update", "-q", "--init", "--recursive")
    for scratch in (small.root / "new", small.root / ".git/new", small.root / "middle/new"):
        refused_before_it_is_made(small, scratch, at=small.root / "middle/inner")
    small.commit("the submodule")
    tree = small.home / "tree"
    small.git("worktree", "add", "-q", str(tree), "-b", "work/y")
    small.git("-c", "protocol.file.allow=always", "submodule", "update", "-q", "--init", at=tree)
    refused_before_it_is_made(small, small.root / "new", at=tree / "middle")  # the main checkout of `tree`


def scratch_around_a_submodule_whose_git_is_a_folder(small: Small) -> None:
    """`git submodule add` leaves a repository that already stood there with its own `.git` folder."""
    inner = small.root / "inner"
    small.git("init", "-q", str(inner))
    (inner / "a.txt").write_text("a\n")
    for args in (("add", "a.txt"), ("commit", "-qm", "one")):
        small.git("-C", str(inner), *args)
    small.git("submodule", "--quiet", "add", "./inner", "inner")
    assert (inner / ".git").is_dir()
    refused_before_it_is_made(small, small.root / "new", at=inner)


@item(73, "no command that can write reaches the real checkout, and no scratch folder lies in it")
def test_reading_only(play: Callable[..., None]) -> None:
    play(
        only_reading_commands,
        scratch_inside_the_project,
        scratch_in_the_project_by_another_name,
        scratch_in_the_project_that_holds_a_submodule,
        scratch_around_a_submodule_whose_git_is_a_folder,
    )
