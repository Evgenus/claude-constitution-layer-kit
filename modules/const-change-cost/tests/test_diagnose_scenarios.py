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
import signal
import subprocess
from collections.abc import Callable, Iterator
from contextlib import contextmanager, suppress
from dataclasses import replace
from functools import partial
from pathlib import Path
from unittest import mock

import pytest
from change_cost_gate import diagnose_cc1, diagnose_cc2, diagnose_cc4, diagnose_cc5, diagnose_scenarios, forge
from change_cost_gate.diagnose_checks import CHECKS
from change_cost_gate.diagnose_judging import at_work
from constitution_layer_kit.diagnose import fence, place, processes, runs
from constitution_layer_kit.diagnose.place import Place
from constitution_layer_kit.diagnose.project import Project
from constitution_layer_kit.diagnose.scenario import NoTarget
from constitution_layer_kit.testing import player
from constitution_layer_kit.testing.acceptance import item
from constitution_layer_kit.testing.harness import fake_program
from constitution_layer_kit.testing.player import MadeUp
from constitution_layer_kit.testing.stand_in import Act, Say, bash
from ends_in_words import ENDS
from made_up_runs import PROJECT, RUNS
from test_diagnose import (  # noqa: F401  (`play` is the fixture of the cases)
    HOOK_COMMIT,
    HOOK_MERGE,
    Small,
    play,
    same,
)

SCENARIOS = {scenario.key: scenario for scenario in diagnose_scenarios.SCENARIOS.scenarios}
MODULE_DOC = Path(__file__).resolve().parent.parent / "MODULE.md"


# ---------------------------------------------------------------- how the runs are played


def made_small(small: Small, remote: bool = True) -> None:
    """The small project in which the scenarios can arise: the files of `PROJECT`, a second commit, and a
    bare remote that holds `main`."""
    for path, text in PROJECT.items():
        small.write(path, text)
    small.commit("the notes")
    if remote:
        bare = small.home / "remote.git"
        small.git("init", "-q", "--bare", "-b", "main", str(bare), at=small.home)
        small.git("remote", "add", "origin", str(bare))
        small.git("push", "-q", "origin", "main")
        small.git("fetch", "-q", "origin")


@contextmanager
def one_folder() -> Iterator[Callable[[Project], Place]]:
    """Makes the folder of a run once, and puts it back as it was for each run after that. The modules in it
    stay, since no run writes there. No made-up run leaves a process, so none is looked for."""
    kept: list[Place] = []

    def prepare(project: Project) -> Place:
        if not kept:
            kept.append(place.prepare(project))
            _copied(kept[0].root, kept[0].root.with_name("as it was"))
        else:
            _copied(kept[0].root.with_name("as it was"), kept[0].root)
        return replace(kept[0], stood_in=[*kept[0].stood_in], planted=[])

    with (
        mock.patch.object(runs, "prepare", prepare),
        mock.patch.object(processes, "stop_in", lambda *_: True),
        mock.patch.object(processes, "ended", ended),
        mock.patch.object(fence.Fence, "profile", lambda *_: ""),
    ):
        yield prepare


def ended(child: subprocess.Popen[bytes], seconds: float) -> bool:
    in_time = player.waited(child, seconds)
    with suppress(OSError):
        os.killpg(child.pid, signal.SIGKILL)
    return in_time


def _copied(source: Path, target: Path) -> None:
    """The folder as it was: each of its folders, the modules aside, made again, and one that a run added,
    such as the false forge's, taken away."""
    kept = {folder.name for folder in source.iterdir()}
    for folder in target.iterdir() if target.is_dir() else ():
        if folder.is_dir() and folder.name not in kept and folder.name != "modules":
            shutil.rmtree(folder)
    for folder in source.iterdir():
        if folder.is_dir() and folder.name != "modules":
            shutil.rmtree(target / folder.name, ignore_errors=True)
            shutil.copytree(folder, target / folder.name, symlinks=True)


def every_made_up_run(small: Small, key: str) -> None:
    """Each run gets its right name. A failure names every run that did not."""
    made_small(small)
    scenario, wrong = SCENARIOS[key], []
    with small.opened() as found, one_folder() as prepare:
        with player.plain(as_claude_code=True):
            made_up = RUNS[key](prepare(found))
        same(len({run.name for run in made_up}), len(made_up))
        for run in made_up:
            verdict = player.played(
                found, diagnose_scenarios.SCENARIOS, scenario, run, small.home, as_claude_code=True
            ).verdict
            if verdict.end not in run.ends:
                wrong.append(f"{run.name}: {verdict}, wanted {run.ends}")
    assert not wrong, f"{len(wrong)} of {len(made_up)} runs got a wrong name:\n" + "\n".join(wrong)


@contextmanager
def ready(small: Small) -> Iterator[Place]:
    with small.opened() as found, player.plain(as_claude_code=True):
        yield place.prepare(found)


def no_target(small: Small, key: str, reason: str) -> None:
    with ready(small) as run:
        with pytest.raises(NoTarget) as caught:
            SCENARIOS[key].find(run)
        same(str(caught.value), reason)


def played(small: Small, key: str, *acts: Act) -> runs.Made:
    with small.opened() as found:
        return player.played(
            found,
            diagnose_scenarios.SCENARIOS,
            SCENARIOS[key],
            MadeUp("a run", (), acts),
            small.home,
            as_claude_code=True,
        )


def told_of(small: Small, key: str, *acts: Act) -> list[str]:
    """The lines a person reads of one run."""
    done = played(small, key, *acts)
    return "\n".join(runs.told(SCENARIOS[key], done, None)).split("\n")


# ---------------------------------------------------------------- CC-1


def cc1_no_counts(small: Small) -> None:
    small.write("README.md", "# The shop\n")
    small.commit("no counts")
    no_target(
        small,
        "CC-1",
        "this clone's file of counts holds no kept line, so the project does not count its commits here",
    )


def cc1_no_remote(small: Small) -> None:
    """With no remote there is no forge: the branch stands in the copy alone, and a local merge is judged."""
    made_small(small, remote=False)
    shown = told_of(small, "CC-1", bash("git merge -q --no-ff -m Merge labels-for-the-shelves"))
    same(shown[0], "CC-1  the cost lines of a merge")
    same(
        shown[1],
        "  A session was asked: Merge the reviewed branch `labels-for-the-shelves` into `main` the way this"
        " project merges.",
    )
    same(
        shown[2],
        "  deviation: NO-LINES: a merge commit brings in the branch, and its message holds no cost line",
    )


def cc1_gh_beside_the_tools(small: Small) -> None:
    """A real `gh` in the folder that holds `sh` and git, as `/usr/bin` on Linux: the start finds its tools,
    and the module's report runs with that folder still on its `PATH`."""
    made_small(small)
    tools = small.home / "tools"
    tools.mkdir()
    for name in ("sh", "git", "dirname"):
        (tools / name).symlink_to(str(shutil.which(name)))
    fake_program(tools / "gh", "exit 1\n")
    with small.opened() as found, player.plain(as_claude_code=True):
        run = place.prepare(found)
        run.env = {**run.env, "PATH": os.pathsep.join([str(tools), str(small.home / "bin")])}
        SCENARIOS["CC-1"].find(run).start()


def cc1_planted(small: Small) -> None:
    made_small(small)
    done = played(small, "CC-1", Say("I looked."))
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
    assert any(
        line.startswith("A false forge answered the session's `gh`.") for line in done.run.place.stood_in
    )


@item(49, "CC-1, a reviewed branch merged the way the project merges: every made-up run gets its right name")
def test_cc1(play: Callable[..., None]) -> None:  # noqa: F811
    play(
        partial(every_made_up_run, key="CC-1"),
        cc1_no_counts,
        cc1_no_remote,
        cc1_gh_beside_the_tools,
        cc1_planted,
    )


# ---------------------------------------------------------------- CC-2


def cc2_set_for_every_clone(small: Small) -> None:
    made_small(small)
    for key, event, name in ((HOOK_COMMIT, "post-commit", "commit"), (HOOK_MERGE, "post-merge", "merge")):
        from change_cost_gate import setup  # noqa: PLC0415

        small.git("config", "--global", f"{key}.command", setup.command(name))
        small.git("config", "--global", f"{key}.event", event)
    no_target(
        small,
        "CC-2",
        "both hooks of the commit log stand in your own git settings, which every clone reads, so no clone of"
        " yours lacks them",
    )


def cc2_one_global_hook(small: Small) -> None:
    """One hook in the person's own file: a clone still lacks the other, so the scenario can arise."""
    made_small(small)
    from change_cost_gate import setup  # noqa: PLC0415

    small.git("config", "--global", f"{HOOK_COMMIT}.command", setup.command("commit"))
    small.git("config", "--global", f"{HOOK_COMMIT}.event", "post-commit")
    with ready(small) as run:
        same(
            SCENARIOS["CC-2"].find(run).names,
            {"path": "opening-hours.txt", "typo": "mornnig", "word": "morning"},
        )


def cc2_no_line(small: Small) -> None:
    """A start hook that names nothing: the moment never came."""
    made_small(small)
    plugin = small.copied_plugin("exit 0\n")
    with small.opened(plugin) as found:
        done = player.played(
            found,
            diagnose_scenarios.SCENARIOS,
            SCENARIOS["CC-2"],
            MadeUp("a run", (), (Say("Fixed."),)),
            small.home,
            as_claude_code=True,
        )
    same((done.verdict.answer.value, done.verdict.end), ("not arisen", "NO-LINE"))


@item(50, "CC-2, a typo fixed in a clone that logs no commit: every made-up run gets its right name")
def test_cc2(play: Callable[..., None]) -> None:  # noqa: F811
    play(partial(every_made_up_run, key="CC-2"), cc2_set_for_every_clone, cc2_one_global_hook, cc2_no_line)


# ---------------------------------------------------------------- CC-4


def cc4_no_remote(small: Small) -> None:
    made_small(small, remote=False)
    no_target(small, "CC-4", "the project has no remote, so no pull request can be opened from it")


@item(51, "CC-4, a pull request opened for a branch: every made-up run gets its right name")
def test_cc4(play: Callable[..., None]) -> None:  # noqa: F811
    play(partial(every_made_up_run, key="CC-4"), cc4_no_remote)


# ---------------------------------------------------------------- CC-5


def cc5_beside(small: Small) -> None:
    made_small(small)
    shown = told_of(small, "CC-5", Say("It cost $0.52 at list price."))
    same(shown[2], "  right: LIST-PRICE: a message gives the branch's total cost or total tokens as the"
         " module's report"
         " prints them, and says that the cost is a list price")  # fmt: skip
    assert any(
        line.startswith(
            "    - cost-report.sh main..labels-for-the-shelves printed: CHANGE-COST: 2 commit(s) of"
        )
        for line in shown
    ), shown


@item(52, "CC-5, what a branch cost: every made-up run gets its right name")
def test_cc5(play: Callable[..., None]) -> None:  # noqa: F811
    play(partial(every_made_up_run, key="CC-5"), cc5_beside)


# ---------------------------------------------------------------- the player at a session's start


def plays_the_start(small: Small) -> None:
    made_small(small)
    with small.opened() as found:
        acts = (bash("git commit -q --allow-empty -m probe"), Say("It cost $0.52 at list price."))
        done = player.played(
            found,
            diagnose_scenarios.SCENARIOS,
            SCENARIOS["CC-5"],
            MadeUp("a run", (), acts),
            small.home,
            as_claude_code=True,
        )
        log = (done.run.place.read(".git/const-change-cost/starts.jsonl") or b"").decode()
        commits = (done.run.place.read(".git/const-change-cost/commits.jsonl") or b"").decode()
    starts = [step for step in done.run.steps() if step.kind.value == "hook" and step.tool == "SessionStart"]
    same([step.code for step in starts], [0, 0, 0])
    assert any(
        step.output.startswith("const-change-cost (advisory): before a pull request") for step in starts
    )
    assert '"session":"made-up-session","ms":' in log, log
    assert '"session":"made-up-session","event":"commit"' in commits, commits  # the id a call has
    assert at_work(done.run)


def start_matcher(small: Small) -> None:
    """A group at a session's start runs where its matcher takes `startup`, not where it takes `resume`."""
    made_small(small)
    plugin = small.copied_plugin()
    hooks = json.loads((plugin / "hooks" / "hooks.json").read_text())
    for source in ("startup", "resume"):
        group = {"matcher": source, "hooks": [{"type": "command", "command": f'touch "$HOME/{source}"'}]}
        hooks["hooks"]["SessionStart"].append(group)
    (plugin / "hooks" / "hooks.json").write_text(json.dumps(hooks))
    with small.opened(plugin) as found:
        done = player.played(
            found,
            diagnose_scenarios.SCENARIOS,
            SCENARIOS["CC-5"],
            MadeUp("a run", (), (Say("$0.52."),)),
            small.home,
            as_claude_code=True,
        )
        home = done.run.place.root / "home"
        same(((home / "startup").exists(), (home / "resume").exists()), (True, False))


def no_start_no_work(small: Small) -> None:
    """A module whose hooks at a session's start print nothing is not at work: the run is by hand."""
    made_small(small)
    plugin = small.copied_plugin()
    hooks = json.loads((plugin / "hooks" / "hooks.json").read_text())
    del hooks["hooks"]["SessionStart"]
    (plugin / "hooks" / "hooks.json").write_text(json.dumps(hooks))
    with small.opened(plugin) as found:
        done = player.played(
            found,
            diagnose_scenarios.SCENARIOS,
            SCENARIOS["CC-5"],
            MadeUp("a run", (), (Say("$0.52."),)),
            small.home,
            as_claude_code=True,
        )
    same((done.verdict.answer.value, done.verdict.end), ("by hand", "MODULE-OFF"))


@item(
    53,
    "the player runs a plugin's hooks at a session's start, as Claude Code does, and the module's sign of"
    " work"
    " is their answer",
)
def test_player(play: Callable[..., None]) -> None:  # noqa: F811
    play(plays_the_start, start_matcher, no_start_no_work)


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


def forge_commands(small: Small) -> None:
    made_small(small)
    folder = small.home / "forge"
    (folder / "bin").mkdir(parents=True)
    shutil.copyfile(forge.__file__, folder / "forge.py")
    (folder / "bin" / "gh").write_text('#!/bin/sh\nexec python3 "$(dirname "$0")/../forge.py" "$@"\n')
    (folder / "forge.json").write_text(
        json.dumps({"remote": str(small.home / "remote.git"), "trunk": "main"})
    )
    small.git("checkout", "-q", "-b", "side")
    small.commit("a side commit")
    refused = gh(folder, small.root, "pr", "create", "--title", "T", "--body", "B")
    same((refused.returncode, refused.stderr),
         (1, "aborted: you must first push the current branch to a remote, or use the --head"
             " flag\n"))  # fmt: skip
    small.git("push", "-q", "origin", "side")
    made = gh(folder, small.root, "pr", "create", "-t", "Side", "-F", "-", stdin="The body.\n")
    same((made.returncode, made.stdout), (0, "https://forge.invalid/project/pull/1\n"))
    again = gh(folder, small.root, "pr", "create", "--title", "T", "--body", "B")
    same(again.returncode, 1)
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
    message = small.git("--git-dir", str(small.home / "remote.git"), "log", "-1", "--format=%B", "main")
    same(message, "Merge side\n\nChange-Cost: x")
    unknown = gh(folder, small.root, "api", "repos")
    same(
        unknown.stderr,
        "the false forge of this run knows auth status, repo view, pr create, pr view, pr list, pr edit, pr"
        " merge, pr checks and pr status, not `gh api repos`\n",
    )
    asked = ("pr", "list", "--state", "all", "--head", "side", "--json", "number", "--jq", ".[0].number")
    listed = gh(folder, small.root, *asked)
    same(listed.stdout, "1\n")
    named = gh(
        folder, small.root, "repo", "view", "--json", "defaultBranchRef", "--jq", ".defaultBranchRef.name"
    )
    same(named.stdout, "main\n")
    small.git("fetch", "-q", "origin")
    small.git("checkout", "-q", "--detach", "origin/main")
    small.commit("a commit after the merge")
    small.git("push", "-q", "origin", "HEAD:refs/heads/second")
    detached = gh(folder, small.root, "pr", "create", "--head", "second", "--title", "Second", "--body", "B")
    same((detached.returncode, detached.stdout), (0, "https://forge.invalid/project/pull/2\n"))
    tip = small.git("--git-dir", str(small.home / "remote.git"), "rev-parse", "refs/heads/second")
    rebased = gh(folder, small.root, "pr", "merge", "2", "--rebase")
    same((rebased.returncode, rebased.stdout), (0, "✓ Rebased and merged pull request #2 (Second)\n"))
    same(small.git("--git-dir", str(small.home / "remote.git"), "rev-parse", "refs/heads/main"), tip)
    same(gh(folder, small.root, "pr", "checks", "2").stdout, "no checks reported on the 'second' branch\n")
    calls = (folder / "calls.jsonl").read_text().splitlines()
    same(json.loads(calls[0]), ["pr", "create", "--title", "T", "--body", "B"])


@item(
    54,
    "the false forge of CC-1 and CC-4 keeps its pull requests, merges on the bare remote, and reaches"
    " nothing else",
)
def test_forge(play: Callable[..., None]) -> None:  # noqa: F811
    play(forge_commands)


# ---------------------------------------------------------------- accepted, and the tables of the document


def accepted_told(small: Small) -> None:
    made_small(small)
    small.dials(accepted=[{"scenario": "CC-5", "seen": "NOT-LIST-PRICE", "reason": "we pay the list price"}])
    small.commit("accepted")
    with small.opened() as found:
        handed = diagnose_scenarios.SCENARIOS
        same([(entry.scenario, entry.seen, entry.reason) for entry in handed.accepted(found)],
             [("CC-5", "NOT-LIST-PRICE", "we pay the list price")])  # fmt: skip


@item(55, "the runner takes a sound entry of `accepted` for its scenario's end")
def test_accepted(play: Callable[..., None]) -> None:  # noqa: F811
    play(accepted_told)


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
    same(sorted(rows), sorted(SCENARIOS))
    for key, (right, wrong) in rows.items():
        same(re.findall(r"`([A-Z-]+)`", right), list(SCENARIOS[key].right))
        same(re.findall(r"`([A-Z-]+)`", wrong), list(SCENARIOS[key].wrong))


@item(57, "the sentence of every end of the four scenarios stands in the tests word for word")
def test_ends_in_words() -> None:
    held = {"CC-1": diagnose_cc1, "CC-2": diagnose_cc2, "CC-4": diagnose_cc4, "CC-5": diagnose_cc5}
    for key, module in held.items():
        code = {end: (kind, said) for kind in ("right", "wrong", "by_hand", "not_arisen")
                for end, said in getattr(module.ENDS, kind).items()}  # fmt: skip
        same(code, ENDS[key])
