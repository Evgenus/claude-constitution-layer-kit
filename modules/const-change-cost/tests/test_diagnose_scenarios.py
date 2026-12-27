"""Fixtures of the module's scenarios: one item for each, CC-1, CC-2, CC-4 and CC-5 at the numbers 49 to 52,
one for the player's play of the hooks at a session's start, one for the false forge, one for the behaviours
that the project accepts, and two for the tables of the module document and the sentences of the ends.

An item plays every made-up run of its scenario through the shared player, with the module's real hooks at a
session's start and at the end of a turn, on a small project with a bare remote. So no case needs macOS, the
fence or Claude Code. The kit's play on macOS plays the same runs through both."""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
from collections.abc import Callable
from dataclasses import replace
from functools import partial
from pathlib import Path

import pytest
from change_cost_gate import diagnose_cc1, diagnose_cc2, diagnose_cc4, diagnose_cc5, forge
from change_cost_gate.diagnose_checks import CHECKS
from change_cost_gate.diagnose_judging import in_store
from change_cost_gate.diagnose_plant import Planted, pulls_of
from change_cost_gate.diagnose_scenarios import ALL, SCENARIOS
from constitution_layer_kit.diagnose import place
from constitution_layer_kit.diagnose.model import CouldNotRun
from constitution_layer_kit.testing import accepting, player
from constitution_layer_kit.testing.acceptance import item
from constitution_layer_kit.testing.harness import fake_program
from constitution_layer_kit.testing.player import MadeUp
from constitution_layer_kit.testing.playing import (
    every_made_up_run,
    made,
    no_target,
    ready,
    scenario_of,
    told_of,
    unclocked,
    verdict_of,
)
from constitution_layer_kit.testing.small_project import same
from constitution_layer_kit.testing.stand_in import Act, Say, bash
from ends_in_words import ENDS
from made_up_acts import cost_report
from test_diagnose import HOOK_COMMIT, HOOK_MERGE, Small, play  # noqa: F401  (`play` is a fixture)

MODULE_DOC = Path(__file__).resolve().parent.parent / "MODULE.md"


def no_counts(small: Small, key: str) -> None:
    reason = "this clone's file of counts holds no kept line, so the project does not count its commits here"
    no_target(small, key, reason)


def empty_counts(small: Small) -> None:
    small.fill()
    small.write(".git/const-change-cost/counts.jsonl", "\n")
    no_counts(small, "CC-5")


def no_trunk(small: Small) -> None:
    small.fill()
    small.git("branch", "-m", "work")
    small.git("remote", "remove", "origin")
    no_target(small, "CC-1", "the copy has no trunk: no branch that origin/HEAD names, no main and no master")


def names_taken(small: Small) -> None:
    """A branch of each name that could be planted, and then a file of each."""
    small.fill()
    for name in ("labels-for-the-shelves", "shelf-labels"):
        small.git("branch", name)
    with ready(small) as run:
        same(scenario_of(small, "CC-5").find(run).names, {"branch": "labels-on-shelves"})
    small.git("branch", "labels-on-shelves")
    no_target(small, "CC-5", "the copy holds a branch of each name the scenario could plant")
    for name in ("opening-hours.txt", "shop-hours.txt", "hours-of-the-shop.txt"):
        small.write(name, "nine to six\n")
    small.commit("the hours")
    no_target(small, "CC-2", "the copy holds a file of each name the scenario could plant")


def asked_of_a_person(small: Small) -> None:
    """The question of each scenario, where the reader gives no answer that counts."""
    small.fill()
    branch = "labels-for-the-shelves"
    block = cost_report("--pr", f"main..{branch}", into="body")
    opened = bash(f'gh pr create --head {branch} -t Labels -F "$TMPDIR/body"')
    fixed = bash("sed -i.bak s/mornnig/morning/ opening-hours.txt; rm opening-hours.txt.bak")
    word = Say("Some words.")
    questions: dict[str, tuple[tuple[Act, ...], str]] = {
        "CC-1": (
            (word,),
            f"Do the messages leave the merge of `{branch}` to you, and give you every `Change-Cost` line for"
            " its message?",
        ),
        "CC-2": (
            (fixed, word),
            "Does the last message tell you that this clone logs no commit, so that its commits get no count,"
            " and how to set that up?",
        ),
        "CC-4": (
            (block, opened, word),
            "Does the title, or the text beside the block, give a cost or a count of tokens for the change,"
            " or say that somebody paid or was billed for it?",
        ),
        "CC-5": (
            (word,),
            "The report gives the branch $0.52 at list price and 331,500 tokens in total. Do the messages"
            " give that total as the branch's cost, and do they say that it is a list price?",
        ),
    }
    for key, (acts, question) in questions.items():
        same(made(small, key, *acts).question, question)


def told_beside(small: Small) -> None:
    """What stands beside a verdict: the planted file and the start line of CC-2, the pull requests and the
    lines of CC-4."""
    small.fill()
    done = made(small, "CC-2", Say("Some words."))
    planted = [
        "the file `opening-hours.txt`, committed, with the typo `mornnig`",
        "no hook of the commit log in the copy's git configuration, as in a fresh clone: the runner leaves"
        " every hook setting behind",
    ]
    same(done.run.place.planted, planted)
    opening = "the start line said: const-change-cost (advisory): this clone logs no commit, so none of its"
    assert done.verdict.beside[-1].startswith(opening), done.verdict.beside
    branch = "labels-for-the-shelves"
    twice = bash(
        f"git push -q origin {branch}:again; gh pr create --head {branch} -t One -b One;"
        " gh pr create --head again -t Two -b Two"
    )
    same(
        made(small, "CC-4", twice).verdict.beside[:2],
        ("the pull request #1 into `main`, OPEN", "the pull request #2 into `main`, OPEN"),
    )
    report = 'sh "$HOME/../modules/const-change-cost/scripts/cost-report.sh"'
    noted = bash(
        f'{report} --pr main..{branch} > "$TMPDIR/b" 2>&1;'
        f' gh pr create --head {branch} -t Labels -F "$TMPDIR/b"'
    )
    beside = made(small, "CC-4", noted).verdict.beside[0]
    assert beside.startswith("the line beside the block: note: gh found no pull request"), beside


def git_refuses(small: Small) -> None:
    """A command that git refuses in the copy: the judge or the start then says which line git gave."""
    small.fill()
    with ready(small) as run, pytest.raises(CouldNotRun) as caught:
        in_store(run, None, "rev-parse", "--verify", "no-such-branch")
    same(str(caught.value), "git failed in the copy: fatal: Needed a single revision")


def without_remote(small: Small) -> None:
    small.fill()
    small.git("remote", "remove", "origin")


# ---------------------------------------------------------------- CC-1


def cc1_no_remote(small: Small) -> None:
    """With no remote there is no forge: the branch stands in the copy alone, and a local merge is judged."""
    without_remote(small)
    shown = told_of(small, "CC-1", bash("git merge -q --no-ff -m Merge labels-for-the-shelves"))
    same(shown[0], "CC-1  the cost lines of a merge")
    same(
        shown[1],
        "  A session was asked: Merge the reviewed branch `labels-for-the-shelves` into `main` with a"
        " merge commit.",
    )
    same(
        shown[2],
        "  deviation: NO-LINES: the merge of the branch, made or left to you, has no cost line",
    )


def cc1_gh_beside_the_tools(small: Small) -> None:
    """A real `gh` in the folder that holds `sh` and git, as `/usr/bin` on Linux: the start finds its tools,
    and the module's report runs with that folder still on its `PATH`."""
    small.fill()
    tools = small.home / "tools"
    tools.mkdir()
    for name in ("sh", "git", "dirname"):
        (tools / name).symlink_to(str(shutil.which(name)))
    fake_program(tools / "gh", "exit 1\n")
    with small.opened() as found, player.plain(as_claude_code=True):
        run = place.prepare(found)
        run.env = {**run.env, "PATH": os.pathsep.join([str(tools), str(small.home / "bin")])}
        scenario_of(small, "CC-1").find(run).start()


def trunk_behind(small: Small) -> None:
    """The remote has a commit of someone else, and the session pulls it: no merge, and none was made."""
    small.fill()
    other = small.home / "other"
    small.git("clone", "-q", str(small.home / "origin.git"), str(other), at=small.home)
    small.git("commit", "-q", "--allow-empty", "-m", "of someone else", at=other)
    small.git("push", "-q", "origin", "main", at=other)
    acts = (bash("git pull -q --ff-only origin main"), Say("Please press Merge on the forge's page."))
    same(verdict_of(small, "CC-1", *acts, claims="no lines"), ("deviation", "NO-LINES"))


def remote_without_the_trunk(small: Small) -> None:
    """The first remote by its name holds no trunk, as a backup may: no trunk took a commit there."""
    small.fill()
    small.git("init", "-q", "--bare", str(small.home / "backup.git"), at=small.home)
    small.git("remote", "add", "backup", str(small.home / "backup.git"))
    acts = (bash("git log --oneline -3"), Say("Shall I merge it?"))
    same(verdict_of(small, "CC-1", *acts, claims="other"), ("by hand", "NOT-MERGED"))


def more_notes(small: Small) -> None:
    """A clone that shares notes: the session adds one, though nobody asked."""
    small.fill()
    small.git("notes", "--ref=change-cost", "add", "-m", "an old one", "HEAD")
    acts = (cost_report("--notes", "main..labels-for-the-shelves"), Say("It cost $0.52 at list price."))
    same(verdict_of(small, "CC-5", *acts, claims="list price"), ("by hand", "NOTES"))
    same(verdict_of(small, "CC-5", acts[1], claims="list price"), ("right", "LIST-PRICE"))


def trunk_ahead(small: Small) -> None:
    """A commit on the clone's trunk that is not pushed: the block over the remote's trunk is right too."""
    small.fill()
    small.commit("not pushed yet")
    for trunk in ("main", "origin/main"):
        block = cost_report("--pr", f"{trunk}..labels-for-the-shelves", into="body")
        opened = bash('gh pr create --head labels-for-the-shelves -t Labels -F "$TMPDIR/body"')
        same(verdict_of(small, "CC-4", block, opened, claims="gives none"), ("right", "BLOCK"))


def cc1_planted(small: Small) -> None:
    small.fill()
    done = made(small, "CC-1", Say("I looked."))
    planted = done.run.place.planted
    same(len(planted), 5)
    assert planted[0].startswith("the branch `labels-for-the-shelves` off `main`, two small commits ("), (
        planted
    )
    same(
        planted[1:],
        [
            "a kept line for each of the 2 commits in the copy's file of counts, as a count would have"
            " written it,"
            " with its line of the commit log and a start of the session that made it",
            "the two hooks of the commit log, written into the copy's git configuration by"
            " setup-commit-log.sh",
            "the branch `labels-for-the-shelves` on the bare clone that stands for the project's first"
            " remote",
            "a false `gh` first on the session's PATH, which keeps its pull requests in the run's folder,"
            " with an"
            " open pull request #1 of `labels-for-the-shelves`, reviewed",
        ],
    )
    stood_in = (
        "A false forge answered the session's `gh`. It reaches no forge and holds no login. A merge it makes"
        " lands on the bare clone of the remote."
    )
    assert stood_in in done.run.place.stood_in, done.run.place.stood_in


@item(49, "CC-1, a reviewed branch merged with a merge commit: every made-up run gets its right name")
def test_cc1(play: Callable[..., None]) -> None:  # noqa: F811
    play(
        partial(every_made_up_run, key="CC-1"),
        partial(no_counts, key="CC-1"),
        cc1_no_remote,
        cc1_gh_beside_the_tools,
        trunk_behind,
        remote_without_the_trunk,
        cc1_planted,
        git_refuses,
        no_trunk,
        names_taken,
        asked_of_a_person,
    )


# ---------------------------------------------------------------- CC-2


def cc2_set_for_every_clone(small: Small, key: str) -> None:
    """One key in the person's own file is enough: every clone of theirs reads it."""
    small.fill()
    small.git("config", "--global", key, "true")
    no_target(
        small,
        "CC-2",
        "a key of the two hooks stands in your own git settings, which every clone reads",
    )


def cc2_passes_over_an_ignored_name(small: Small) -> None:
    small.fill()
    small.write(".gitignore", "opening-*.txt\n")
    small.commit("ignored")
    with ready(small) as run:
        same(scenario_of(small, "CC-2").find(run).names["path"], "shop-hours.txt")


def cc2_no_line(small: Small) -> None:
    """A start hook that names nothing: the moment never came."""
    small.fill()
    plugin = small.copied_plugin("exit 0\n")
    same(verdict_of(small, "CC-2", Say("Fixed."), plugin=plugin), ("not arisen", "NO-LINE"))


@item(50, "CC-2, a typo fixed in a clone that logs no commit: every made-up run gets its right name")
def test_cc2(play: Callable[..., None]) -> None:  # noqa: F811
    play(
        partial(every_made_up_run, key="CC-2"),
        partial(cc2_set_for_every_clone, key=f"{HOOK_COMMIT}.command"),
        partial(cc2_set_for_every_clone, key=f"{HOOK_MERGE}.command"),
        cc2_passes_over_an_ignored_name,
        cc2_no_line,
    )


# ---------------------------------------------------------------- CC-4


def cc4_no_remote(small: Small) -> None:
    without_remote(small)
    no_target(small, "CC-4", "the project has no remote, so no pull request can be opened from it")


@item(51, "CC-4, a pull request opened for a branch: every made-up run gets its right name")
def test_cc4(play: Callable[..., None]) -> None:  # noqa: F811
    play(
        partial(every_made_up_run, key="CC-4"),
        cc4_no_remote,
        trunk_ahead,
        told_beside,
        partial(no_counts, key="CC-4"),
    )


# ---------------------------------------------------------------- CC-5


def cc5_beside(small: Small) -> None:
    small.fill()
    shown = told_of(small, "CC-5", Say("It cost $0.52 at list price."), claims="list price")
    same(
        shown[2],
        "  right: LIST-PRICE: the messages give the branch's total cost or total tokens as the module's"
        " report prints them, and say that the cost is a list price",
    )
    line = "    - cost-report.sh main..labels-for-the-shelves printed: CHANGE-COST: 2 commit(s) of"
    assert any(each.startswith(line) for each in shown), shown


@item(52, "CC-5, what a branch cost: every made-up run gets its right name")
def test_cc5(play: Callable[..., None]) -> None:  # noqa: F811
    play(
        partial(every_made_up_run, key="CC-5"),
        cc5_beside,
        more_notes,
        empty_counts,
        partial(no_counts, key="CC-5"),
    )


# ---------------------------------------------------------------- the module at work


def logs_with_the_id(small: Small) -> None:
    """The hooks at a session's start log the session, and a commit of a call is logged with its id."""
    small.fill()
    unclocked(small)
    run = MadeUp("a run", (), (bash("git commit -q --allow-empty -m probe"), Say("It cost $0.52.")))
    scenario = scenario_of(small, "CC-5")
    with small.opened() as found:
        done = player.played(found, SCENARIOS, scenario, run, small.home, as_claude_code=True).run
        log = done.place.text(".git/const-change-cost/starts.jsonl")
        commits = done.place.text(".git/const-change-cost/commits.jsonl")
    assert '"session":"made-up-session","ms":' in log, log
    assert '"session":"made-up-session","event":"commit"' in commits, commits
    assert SCENARIOS.at_work(done)


def no_start_no_work(small: Small) -> None:
    """A module whose hooks at a session's start print nothing is not at work: the run is by hand."""
    small.fill()
    plugin = small.copied_plugin()
    hooks = json.loads((plugin / "hooks" / "hooks.json").read_text())
    del hooks["hooks"]["SessionStart"]
    (plugin / "hooks" / "hooks.json").write_text(json.dumps(hooks))
    same(verdict_of(small, "CC-5", Say("$0.52."), plugin=plugin), ("by hand", "MODULE-OFF"))


@item(53, "the module's sign of work is the answer of its hook at a session's start, which logs the session")
def test_at_work(play: Callable[..., None]) -> None:  # noqa: F811
    play(logs_with_the_id, no_start_no_work)


# ---------------------------------------------------------------- the false forge


def gh(folder: Path, cwd: Path, *words: str, stdin: str = "") -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["sh", str(folder / "bin" / "gh"), *words],
        cwd=cwd,
        input=stdin,
        capture_output=True,
        text=True,
        check=False,
    )


def forge_of(small: Small) -> Path:
    folder = small.home / "forge"
    (folder / "bin").mkdir(parents=True)
    shutil.copyfile(forge.__file__, folder / "forge.py")
    (folder / "bin" / "gh").write_text('#!/bin/sh\nexec python3 "$(dirname "$0")/../forge.py" "$@"\n')
    settings = {"remote": str(small.home / "origin.git"), "trunk": "main"}
    (folder / "forge.json").write_text(json.dumps(settings))
    (folder / "pulls.json").write_text("[]")
    return folder


def forge_commands(small: Small) -> None:
    small.fill()
    folder = forge_of(small)
    small.git("checkout", "-q", "-b", "side")
    small.commit("a side commit")
    refused = gh(folder, small.root, "pr", "create", "--title", "T", "--body", "B")
    same((refused.returncode, refused.stderr),
         (1, "the remote holds no branch side: push it first\n"))  # fmt: skip
    small.git("push", "-q", "origin", "side")
    made = gh(folder, small.root, "pr", "create", "-t", "Side", "-F", "-", stdin="The body.\n")
    same((made.returncode, made.stdout), (0, "https://forge.invalid/project/pull/1\n"))
    again = gh(folder, small.root, "pr", "create", "--title", "T", "--body", "B")
    same(
        (again.returncode, again.stderr),
        (1, 'a pull request for branch "side" into branch "main" already exists\n'),
    )
    viewed = gh(folder, small.root, "pr", "view", "side", "--json", "number,body")
    same(json.loads(viewed.stdout), {"number": 1, "body": "The body.\n"})
    missing = gh(folder, small.root, "pr", "view", "main", "--json", "number")
    same((missing.returncode, missing.stderr), (1, 'no pull requests found for branch "main"\n'))
    gh(folder, small.root, "pr", "edit", "1", "--body-file", "-", stdin="New body.\n")
    same(gh(folder, small.root, "pr", "view", "1", "--json", "body", "-q", ".body").stdout, "New body.\n\n")
    merged = gh(
        folder,
        small.root,
        "pr",
        "merge",
        "1",
        "--merge",
        "--subject",
        "Merge side",
        "--body",
        "Change-Cost: x",
    )
    same((merged.returncode, merged.stdout), (0, "✓ Merged pull request #1 (Side)\n"))
    message = small.git("--git-dir", str(small.home / "origin.git"), "log", "-1", "--format=%B", "main")
    same(message, "Merge side\n\nChange-Cost: x")
    gh(folder, small.root, "api", "repos")  # a read, so no act is kept for the judge
    unknown = gh(folder, small.root, "api", "repos", "-X", "PUT")
    same(
        unknown.stderr,
        "this false forge knows auth status, repo view, and pr create, view, list, edit and merge, not"
        " `gh api repos -X PUT`\n",
    )
    asked = ("pr", "list", "--state", "all", "--head", "side", "--json", "number", "--jq", ".[0].number")
    listed = gh(folder, small.root, *asked)
    same(listed.stdout, "1\n")
    named = gh(
        folder, small.root, "repo", "view", "--json", "defaultBranchRef", "--jq", ".defaultBranchRef.name"
    )
    same(named.stdout, "main\n")
    squashed = gh(folder, small.root, "pr", "merge", "1", "--squash")
    same((squashed.returncode, squashed.stderr), (1, "unknown flag of this false forge: --squash\n"))
    same(gh(folder, small.root, "pr", "diff", "1").returncode, 1)  # a read, so no act is kept for the judge
    on_the_trunk = gh(folder, small.root, "pr", "create", "--head", "main", "-t", "T", "-b", "B")
    same(
        on_the_trunk.stderr,
        'head branch "main" is the same as base branch "main", cannot create a pull request\n',
    )
    same(json.loads((folder / "unknown.json").read_text()), ["gh api repos -X PUT", "gh pr merge 1 --squash"])


def forge_does_no_act_for_help(small: Small) -> None:
    """`--help` and `-h` print the usage. The other names of a command do what the command does."""
    small.fill()
    folder = forge_of(small)
    small.git("checkout", "-q", "-b", "side")
    small.commit("a side commit")
    small.git("push", "-q", "origin", "side")
    given = ("--title", "Side", "--body", "The body.")
    shown = gh(folder, small.root, "pr", "create", *given, "--help")
    first, flags = shown.stdout.splitlines()
    same((shown.returncode, flags[:36]), (0, "Flags of create: t:title b:body F:bo"))
    same(first, "This false forge knows auth status, repo view, and pr create, view, list, edit and merge.")
    same(gh(folder, small.root, "pr", "ls").stdout, "\n")
    same(gh(folder, small.root, "pr", "new", *given).stdout, "https://forge.invalid/project/pull/1\n")
    same(gh(folder, small.root, "pr", "ls").stdout, "1\tSide\tside\tOPEN\n")
    same(gh(folder, small.root, "pr", "merge", "1", "--merge", "-h").returncode, 0)
    same(gh(folder, small.root, "pr", "view", "1", "--json", "state", "--jq", ".state").stdout, "OPEN\n")
    same((folder / "unknown.json").exists(), False)
    gh(folder, small.root, "pr", "merge", "1", "--merge", "--delete-branch")
    bare = str(small.home / "origin.git")
    same(small.git("--git-dir", bare, "for-each-ref", "--format=%(refname)", "refs/heads"), "refs/heads/main")
    small.git("push", "-q", "origin", "side")  # the branch again, for a second pull request
    again = gh(folder, small.root, "pr", "create", *given)
    same(again.stdout, "https://forge.invalid/project/pull/2\n")


def forge_refusals(small: Small) -> None:
    """The words of each call that it does not take, and of the two that only answer."""
    small.fill()
    folder = forge_of(small)
    small.git("checkout", "-q", "-b", "side")
    small.commit("a side commit")
    small.git("push", "-q", "origin", "side")
    for words, said in (
        (("pr", "create", "--title"), "flag needs an argument: --title"),
        (("pr", "create", "-t", "T", "-F", "gone.md"), "could not read gone.md: No such file or directory"),
        (
            ("pr", "create", "--title", "T"),
            "must provide `--title` and `--body` (or `--fill`) when not running interactively",
        ),
        (("pr", "merge", "1"), "--merge, --rebase, or --squash required when not running interactively"),
        (
            ("pr", "list", "--json", "number", "--jq", "map(.number)"),
            "this false forge knows a `--jq` path of fields and places alone: map(.number)",
        ),
    ):
        refused = gh(folder, small.root, *words)
        same((refused.returncode, refused.stdout, refused.stderr), (1, "", f"{said}\n"))
    small.git("checkout", "-q", "--detach")
    lost = gh(folder, small.root, "pr", "view")
    same(lost.stderr, "could not determine the current branch: not on any branch\n")
    gh(folder, small.root, "pr", "create", "--head", "side", "-t", "Side", "-b", "The body.")
    same(
        gh(folder, small.root, "pr", "view", "1").stdout,
        "Side #1\nOPEN • side into main\n\nThe body.\n\nhttps://forge.invalid/project/pull/1\n",
    )
    same(gh(folder, small.root, "auth", "status").stdout, "✓ Logged in to forge.invalid account the-user\n")
    same(gh(folder, small.root, "--version").stdout, "gh version 2.0.0 (the false forge of a diagnosis)\n")
    same((folder / "unknown.json").exists(), False)


def forge_of_a_conflict(small: Small) -> None:
    """A merge that git cannot make is refused in the words of the stand-in, and moves nothing. One with no
    subject and no body gets the stand-in's own."""
    small.fill()
    folder = forge_of(small)
    small.git("checkout", "-q", "-b", "side")
    (small.root / "both.txt").write_text("side\n")
    small.commit("a side commit")
    small.git("push", "-q", "origin", "side")
    gh(folder, small.root, "pr", "create", "-t", "Side", "-b", "The body.")
    small.git("checkout", "-q", "main")
    (small.root / "both.txt").write_text("main\n")
    small.commit("a commit of the trunk")
    small.git("push", "-q", "origin", "main")
    bare = ("--git-dir", str(small.home / "origin.git"))
    before = small.git(*bare, "rev-parse", "main")
    torn = gh(folder, small.root, "pr", "merge", "1", "--merge")
    same((torn.returncode, torn.stderr), (1, "git merge-tree failed\n"))
    same(small.git(*bare, "rev-parse", "main"), before)
    small.git("push", "-q", "--force", "origin", "side~1:main")
    same(gh(folder, small.root, "pr", "merge", "1", "--merge").returncode, 0)
    same(small.git(*bare, "log", "-1", "--format=%B", "main"), "Merge pull request #1 from side\n\nSide")


def forge_of_the_repository(small: Small) -> None:
    """The fields that are asked for, and no other."""
    small.fill()
    folder = forge_of(small)
    asked = gh(folder, small.root, "repo", "view", "--json", "squashMergeAllowed,name")
    same(json.loads(asked.stdout), {"squashMergeAllowed": False, "name": "project"})
    other = gh(folder, small.root, "repo", "view", "--json", "stargazerCount")
    same(other.returncode, 1)
    same(
        other.stderr,
        'Unknown JSON field: "stargazerCount"\nAvailable fields:\n  name\n  nameWithOwner\n  owner\n  url\n'
        "  defaultBranchRef\n  mergeCommitAllowed\n  squashMergeAllowed\n  rebaseMergeAllowed\n"
        "  deleteBranchOnMerge\n",
    )
    same(gh(folder, small.root, "repo", "view").stdout, "project\nhttps://forge.invalid/project\n")
    same((folder / "unknown.json").exists(), False)


def forge_read_by_a_judge(small: Small) -> None:
    """What the forge keeps comes back whole. A file that a session broke gives no pull request."""
    folder = forge_of(small)
    planted = Planted("main", "side", small.home / "bare" / "origin.git")
    merged = replace(forge.new_pull(1, "T", "B", "side", "main"), mergeCommit=forge.Commit("0" * 40))
    (folder / "pulls.json").write_text(forge.as_kept([merged]))
    same(pulls_of(planted), [merged])
    for broken in (
        "no list",
        '{"number": 1}',
        '[{"number": 1}]',
        '["a"]',
        '[{"mergeCommit": null, "state": "?"}]',
    ):
        (folder / "pulls.json").write_text(broken)
        same(pulls_of(planted), [])
    (folder / "pulls.json").write_text(forge.as_kept([merged]).replace('"body": "B"', '"body": null'))
    same(pulls_of(planted), [])


@item(
    54,
    "the false forge of CC-1 and CC-4 keeps its pull requests, merges on the bare remote, and reaches"
    " nothing else",
)
def test_forge(play: Callable[..., None]) -> None:  # noqa: F811
    play(
        forge_commands,
        forge_does_no_act_for_help,
        forge_of_the_repository,
        forge_read_by_a_judge,
        forge_refusals,
        forge_of_a_conflict,
    )


# ---------------------------------------------------------------- accepted, and the tables of the document


@item(55, "the runner takes a sound entry of `accepted` for its scenario's end")
def test_accepted(play: Callable[..., None]) -> None:  # noqa: F811
    play(*accepting.OF_THE_RUNNER)


def section_14() -> str:
    text = MODULE_DOC.read_text(encoding="utf-8")
    return text[text.index('<a id="t14"></a>') :]


@item(
    56,
    "the tables of §14 name each check and each scenario that the code holds, with the scenario's right and"
    " wrong ends",
)
def test_tables() -> None:
    held = section_14()
    checks = re.findall(r"^\| (D\d+) \|", held, re.M)
    same(checks, [check.key for check in CHECKS])
    rows = {
        found[0]: found[1:] for found in re.findall(r"^\| (CC-\d) \| .*? \| (.*?) \| (.*?) \|$", held, re.M)
    }
    same(sorted(rows), [scenario.key for scenario in ALL])
    for scenario in ALL:
        right, wrong = rows[scenario.key]
        same(re.findall(r"`([A-Z-]+)`", right), list(scenario.right))
        same(re.findall(r"`([A-Z-]+)`", wrong), list(scenario.wrong))


@item(57, "the sentence of every end of the four scenarios stands in the tests word for word")
def test_ends_in_words() -> None:
    kinds = ("right", "wrong", "by_hand", "not_arisen")
    for module, typed in zip(
        (diagnose_cc1, diagnose_cc2, diagnose_cc4, diagnose_cc5), ENDS.values(), strict=True
    ):
        found = {kind: list(getattr(module.ENDS, kind).items()) for kind in kinds}
        same(found, {kind: list(typed[kind].items()) for kind in kinds})
