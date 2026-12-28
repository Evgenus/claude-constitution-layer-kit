"""Fixtures of the checks of the module's setup, D1 to D9, and of the entry that runs them.

Each item plays several cases, each on a small project of its own; a failure names its case. For each check a
case shows the fault and another, in a sound project, shows it quiet; where a check can stop or find nothing
to look at, a case shows each way. Every text is typed by hand.

No case reads the person's own git configuration or Claude Code folder: each small project names its own. The
`PATH` of a case holds its own `python3`, which imports the shared package of this tree, and its own `git`,
and the system's folders; Node and npm only where a case puts them there."""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
from collections.abc import Callable
from functools import partial
from pathlib import Path

import pytest
from change_cost_gate import diagnose_checks, diagnose_scenarios, setup, start
from change_cost_gate.model import PIN
from constitution_layer_kit.diagnose.model import Kind, Seen
from constitution_layer_kit.testing import accepting, small_project
from constitution_layer_kit.testing.acceptance import item
from constitution_layer_kit.testing.harness import SHARED, fake_program
from constitution_layer_kit.testing.small_project import Diagnosed, idle, quiet, same, saw, stopped
from made_up_runs import PROJECT, RUNS

DIAGNOSED = Diagnosed(start.DIAGNOSE, diagnose_checks.CHECKS, diagnose_scenarios.SCENARIOS, RUNS, PROJECT)
PLUGIN = DIAGNOSED.plugin
CLOSING = "BROKEN: the checks could not run — none was made"
HOOK_COMMIT, HOOK_MERGE = "hook.const-change-cost-commit", "hook.const-change-cost-merge"
SESSION = "aaaaaaaa-1111-4111-8111-111111111111"
SETTINGS = ".claude/settings.json"
LOCAL_SETTINGS = ".claude/settings.local.json"
REAL_GIT = shutil.which("git") or "git"
MACHINE_PATH = os.environ.get("PATH", "")  # this machine's, before a case gives its own


# ---------------------------------------------------------------- the small project, and how a case is played


def linked(home: Path, *names: str) -> None:
    """Programs of this machine on the case's `PATH`, each by a link in its own folder of programs."""
    for name in names:
        found = shutil.which(name, path=MACHINE_PATH)
        assert found is not None, f"{name} is not on this machine's PATH"
        (home / "bin" / name).unlink(missing_ok=True)
        (home / "bin" / name).symlink_to(found)


def present(home: Path, *names: str) -> None:
    """Programs that a check looks for and never starts: a stand-in for each, in the case's own folder."""
    for name in names:
        fake_program(home / "bin" / name, "exit 0\n")


class Small(small_project.Small):
    """The module's own small project: one commit on `main`, both hooks of the commit log written by the
    module's setup, and no log yet. Its `PATH` holds the case's own programs and the system's folders."""

    diagnosed = DIAGNOSED

    def first(self) -> None:
        linked(self.home, "git")
        self.patch.setenv("PATH", os.pathsep.join([str(self.home / "bin"), "/usr/bin", "/bin"]))
        self.write("README.md", "# A shop\n")
        self.commit("the first commit")
        self.set_up()

    def fill(self, commits: int = 1) -> None:
        """The files of `PROJECT`, whose file of counts git does not version, with a bare remote."""
        super().fill(commits)
        self.remote()

    def commit(self, *paragraphs: str) -> str:
        """The whole name of the commit made."""
        super().commit(*paragraphs)
        return self.git("rev-parse", "HEAD")

    def remote_of(self, trunk: str) -> None:
        """A bare remote whose HEAD names this trunk."""
        bare = str(self.home / "origin.git")
        self.git("init", "-q", "--bare", "-b", trunk, bare, at=self.home)
        self.git("remote", "add", "origin", bare)
        self.git("push", "-q", "origin", trunk)
        self.git("remote", "set-head", "origin", trunk)

    def set_up(self) -> None:
        """The module's own setup, as a person runs it in the clone."""
        self.script("setup-commit-log.sh")

    def script(self, name: str, *args: str) -> str:
        done = subprocess.run(
            ["sh", str(PLUGIN / "scripts" / name), *args],
            cwd=self.root,
            capture_output=True,
            text=True,
            check=False,
        )
        assert done.returncode == 0, done.stdout + done.stderr
        return done.stdout

    def log(self, name: str, *lines: dict[str, object]) -> None:
        """Lines of one of the module's logs in the clone's git common directory."""
        folder = self.root / ".git" / "const-change-cost"
        folder.mkdir(exist_ok=True)
        with (folder / name).open("a", encoding="utf-8") as file:
            for line in lines:
                file.write(json.dumps(line, separators=(",", ":")) + "\n")

    def counted(self, sha: str, total: int = 1000, model: str = "claude-sonnet-4-5") -> None:
        """A commit of the clone, logged and counted."""
        self.log("starts.jsonl", {"session": SESSION, "ms": 1, "source": "startup", "transcript_path": ""})
        self.log("commits.jsonl", {"sha": sha, "ms": 2, "session": SESSION, "event": "commit"})
        kept = {
            "sha": sha, "session": SESSION, "input": total, "output": 0, "cache_write": 0, "cache_read": 0,
            "total": total, "cost": 0.01, "replies": 1, "models": {model: total},
            "compactions": 0, "ccusage": PIN, "counted_ms": 3,
            "unpriced": [] if model == "claude-sonnet-4-5" else [model],
        }  # fmt: skip
        self.log("counts.jsonl", kept)

    def data_folder(self, version: str | None = PIN) -> Path:
        """The plugin's data folder, recorded in the clone as a hook records it; with ccusage of `version`."""
        data = self.home / "plugin-data"
        if version is not None:
            data.mkdir(exist_ok=True)
            shutil.copyfile(PLUGIN / "ccusage" / "package-lock.json", data / "package-lock.json")
            (data / "node_modules" / "ccusage").mkdir(parents=True, exist_ok=True)
            (data / "node_modules" / "ccusage" / "package.json").write_text(json.dumps({"version": version}))
            (data / "node_modules" / ".bin").mkdir(exist_ok=True)
            fake_program(data / "node_modules" / ".bin" / "ccusage", "exit 0\n")
        data.mkdir(exist_ok=True)
        folder = self.root / ".git" / "const-change-cost"
        folder.mkdir(exist_ok=True)
        (folder / "plugin-data").write_text(str(data) + "\n")
        return data

    def copied_plugin(self, script: str | None = None, name: str = "session-start.sh") -> Path:
        return super().copied_plugin(script, name)


@pytest.fixture
def play(tmp_path: Path) -> Callable[..., None]:
    return small_project.play(Small, tmp_path)


def config_of(small: Small) -> str:
    return str(small.root / ".git" / "config")


# ---------------------------------------------------------------- D1 and D2: what the module itself says

STANDS = "CHECK: both hooks of the commit log stand in git's configuration"
D1_FIX = (
    f'Run sh "{PLUGIN}/scripts/setup-commit-log.sh" in this clone. It writes both hooks into the'
    " clone's own git configuration, the file `config` of its git common directory, which its line SET"
    " names. Where the line still comes after that, take the key out of the file it names."
)


def check_relay(lines: tuple[str, ...], means: str, fix: str | None = None) -> Seen:
    return Seen(Kind.RELAY, "setup-commit-log.sh --check", lines, means, fix)


def d1_stands(small: Small) -> None:
    saw(
        small.look("D1"),
        check_relay((STANDS,), "Both hooks stand as the setup writes them. D3 shows whether git runs them."),
    )


def d1_both_missing(small: Small) -> None:
    small.git("config", "--remove-section", HOOK_COMMIT)
    small.git("config", "--remove-section", HOOK_MERGE)
    saw(
        small.look("D1"),
        check_relay(
            (
                "CHECK: git's configuration lacks hook.const-change-cost-commit and"
                " hook.const-change-cost-merge"
                " — setup-commit-log.sh writes them",
            ),
            "No commit of this clone is logged, so none gets a count. Those made until the setup runs are"
            " lost.",
            D1_FIX,
        ),
    )


def d1_one_missing_one_wrong(small: Small) -> None:
    small.git("config", "--remove-section", HOOK_MERGE)
    small.git("config", f"{HOOK_COMMIT}.command", "true")
    saw(
        small.look("D1"),
        check_relay(
            (
                "CHECK: git's configuration lacks hook.const-change-cost-merge — setup-commit-log.sh writes"
                " them",
                f"CHECK: git's configuration sets {HOOK_COMMIT}.command in {config_of(small)} otherwise than"
                " setup-commit-log.sh does, so a commit may go unlogged — run setup-commit-log.sh, and where"
                " this line still comes after that, take the key out of the place it names",
            ),
            "Some commits of this clone may go unlogged, and an unlogged commit never gets a count.",
            D1_FIX,
        ),
    )


def d1_global_counts(small: Small) -> None:
    """Hooks set in the person's global file count as set, as the module's own check reads them."""
    small.git("config", "--remove-section", HOOK_COMMIT)
    small.git("config", "--remove-section", HOOK_MERGE)
    for key, event, name in ((HOOK_COMMIT, "post-commit", "commit"), (HOOK_MERGE, "post-merge", "merge")):
        small.git("config", "--global", f"{key}.command", setup.command(name))
        small.git("config", "--global", f"{key}.event", event)
    saw(
        small.look("D1"),
        check_relay((STANDS,), "Both hooks stand as the setup writes them. D3 shows whether git runs them."),
    )


@item(39, "D1, the module's own check of the commit log, passed on in this clone's words")
def test_d1(play: Callable[..., None]) -> None:
    play(d1_stands, d1_both_missing, d1_one_missing_one_wrong, d1_global_counts)


START_RELAY = "the hook at session start, session-start.sh"


def d2_quiet(small: Small) -> None:
    quiet(small.look("D2"), "a start that it logs, with nothing to say")


def d2_line(small: Small) -> None:
    small.git("config", "--remove-section", HOOK_MERGE)
    saw(
        small.look("D2"),
        Seen(
            Kind.RELAY,
            START_RELAY,
            (
                "const-change-cost (advisory): this clone may leave commits unlogged, so they may get no"
                " count —"
                " git's configuration lacks hook.const-change-cost-merge. Load the skill"
                " const-change-cost:share-costs, tell the person, and run"
                f' sh "{PLUGIN}/scripts/setup-commit-log.sh" only when they ask.',
            ),
            "Each session in this clone is told this at its start.",
        ),
    )
    same(small.look("D2").amount, "the line it prints")


def d2_prices(small: Small) -> None:
    """The start hook's line on a model with no price, and the one on a block that the count refuses."""
    small.counted(small.git("rev-parse", "HEAD"), model="claude-madeup-9-9")
    (seen,) = small.look("D2").seen
    same(
        seen.evidence,
        (
            "const-change-cost (advisory): commits of this clone used claude-madeup-9-9, and the project"
            " knows no official price of it, so their cost is an estimate or falls short. Before you share a"
            " cost, load the skill const-change-cost:share-costs and do its step 7: read the price on the"
            " official page and save it in constitution.yaml.",
        ),
    )
    small.dials(pricing="mine")
    small.commit("a key that nothing reads")
    (seen,) = small.look("D2").seen
    assert seen.evidence[0].startswith(
        "const-change-cost (advisory): no commit is counted at the project's own prices — "
    ), seen
    small.dials(accepted=[])
    small.commit("the diagnosis's own dial, which the count takes")
    (seen,) = small.look("D2").seen
    assert "claude-madeup-9-9" in seen.evidence[0], seen


def d2_breaks(small: Small) -> None:
    plugin = small.copied_plugin('echo "it fails" >&2\nexit 1\n')
    saw(
        small.look("D2", plugin),
        Seen(
            Kind.FINDING,
            START_RELAY,
            ("it fails",),
            "The hook fails at the start of every session. No start is logged, so no commit gets a count.",
        ),
    )


def d2_breaks_in_silence(small: Small) -> None:
    looked = small.look("D2", small.copied_plugin("exit 1\n"))
    same(looked.seen[0].evidence, ("it printed nothing",))


def does_less(evidence: tuple[str, ...], means: str) -> Seen:
    return Seen(Kind.FINDING, START_RELAY, evidence, means)


NO_START = "it ended with exit 0, and logged no start in a copy of this clone"
NOT_NAMED = "it ended with exit 0, and did not name the hooks that a copy of this clone lacks"


def d2_does_nothing(small: Small) -> None:
    """A hook that ends well and does none of its work, with both hooks set and with one missing."""
    plugin = small.copied_plugin("exit 0\n")
    seen = does_less(
        (NO_START, NOT_NAMED),
        "No start is logged, so no commit gets a count. A session is not told where a hook of the commit log"
        " is missing.",
    )
    saw(small.look("D2", plugin), seen)
    same(small.look("D2", plugin).amount, "")
    small.git("config", "--remove-section", HOOK_MERGE)
    saw(small.look("D2", plugin), seen)


def d2_logs_nothing(small: Small) -> None:
    """With both hooks in the person's own file no line is due, and the missing log alone shows it."""
    d1_global_counts(small)
    means = "No start is logged, so no commit gets a count."
    saw(small.look("D2", small.copied_plugin("exit 0\n")), does_less((NO_START,), means))


def d2_says_nothing(small: Small) -> None:
    """The real hook, which logs the start, with what it prints thrown away."""
    script = PLUGIN / "scripts" / "session-start.sh"
    plugin = small.copied_plugin(f"sh '{script}' > /dev/null\n")
    means = "A session is not told where a hook of the commit log is missing."
    saw(small.look("D2", plugin), does_less((NOT_NAMED,), means))


@item(40, "D2, what a session is told at its start, and a start hook that fails or does not do its work")
def test_d2(play: Callable[..., None]) -> None:
    play(
        d2_quiet,
        d2_line,
        d2_prices,
        d2_breaks,
        d2_breaks_in_silence,
        d2_does_nothing,
        d2_logs_nothing,
        d2_says_nothing,
    )


# ---------------------------------------------------------------- D3 and D4: the commit log takes a commit

PROBE_LINE = (
    "one commit and one merge in a copy of this clone, with its hooks of the commit log: no line with its"
    " session in the commit log"
)
PROBE_MEANS = (
    "The setup looks right, and setup-commit-log.sh --check says both hooks stand, but no commit"
    " here is logged with its session. So no commit of this clone gets a count."
)


def probe(*causes: str, made: str = PROBE_LINE) -> Seen:
    return Seen(Kind.FINDING, f"{HOOK_COMMIT} and {HOOK_MERGE}", (made, *causes), PROBE_MEANS, None)


def d3_logged(small: Small) -> None:
    quiet(small.look("D3"), "one commit and one merge in a copy")
    same((small.root / ".git" / "const-change-cost").exists(), False)  # the real clone logged nothing


def d3_true_in_place(small: Small) -> None:
    """A full path of a program in the place of `python3` passes the module's own check and logs nothing."""
    for key, name in ((HOOK_COMMIT, "commit"), (HOOK_MERGE, "merge")):
        small.git(
            "config", f"{key}.command", setup.command(name).replace("python3 -c", "/usr/bin/true -c", 1)
        )
    looked = small.look("D1")
    same(looked.seen[0].evidence, (STANDS,))
    looked = small.look("D3")
    saw(looked, probe(*OTHER_PROGRAM))
    same(looked.amount, "one commit and one merge in a copy")


OTHER_PROGRAM = tuple(
    f"{key}.command starts /usr/bin/true, and the setup's command starts python3"
    for key in (HOOK_COMMIT, HOOK_MERGE)
)
MERGE_LEFT = (
    "The setup looks right, and setup-commit-log.sh --check says both hooks stand, but no merge"
    " commit here is logged with its session. So no merge commit of this clone gets a count."
)
ONE_MERGE = (
    "one merge in a copy of this clone, with its hooks of the commit log: no line with its session in the"
    " commit log"
)


def merge_left(cause: str) -> Seen:
    return Seen(Kind.FINDING, f"{HOOK_COMMIT} and {HOOK_MERGE}", (ONE_MERGE, cause), MERGE_LEFT, None)


def d3_switched_off(small: Small, no: str = "false") -> None:
    small.git("config", f"{HOOK_MERGE}.enabled", no)
    cause = f"{HOOK_MERGE}.enabled is false in {config_of(small)}, so git does not run the hook"
    saw(small.look("D3"), merge_left(cause))


def d3_event_switched_off(small: Small) -> None:
    """The switch of the event the merge hook runs on: git runs no hook of that event."""
    small.git("config", "hook.post-merge.enabled", "false")
    cause = f"hook.post-merge.enabled is false in {config_of(small)}, so git does not run the hook"
    saw(small.look("D3"), merge_left(cause))


def d3_commit_left(small: Small) -> None:
    """The commit hook switched off: the merge is logged and the commit is not."""
    small.git("config", f"{HOOK_COMMIT}.enabled", "false")
    saw(
        small.look("D3"),
        Seen(
            Kind.FINDING,
            f"{HOOK_COMMIT} and {HOOK_MERGE}",
            (
                "one commit in a copy of this clone, with its hooks of the commit log: no line with its"
                " session in the commit log",
                f"{HOOK_COMMIT}.enabled is false in {config_of(small)}, so git does not run the hook",
            ),
            "The setup looks right, and setup-commit-log.sh --check says both hooks stand, but no"
            " commit here, merges aside, is logged with its session. So those commits get no count.",
            None,
        ),
    )


def d3_global_hooks(small: Small) -> None:
    """Hooks set in the person's global file alone log as the clone's own do."""
    small.git("config", "--remove-section", HOOK_COMMIT)
    small.git("config", "--remove-section", HOOK_MERGE)
    for key, event, name in ((HOOK_COMMIT, "post-commit", "commit"), (HOOK_MERGE, "post-merge", "merge")):
        small.git("config", "--global", f"{key}.command", setup.command(name))
        small.git("config", "--global", f"{key}.event", event)
    quiet(small.look("D3"), "one commit and one merge in a copy")


def d3_no_python(small: Small) -> None:
    """The hooks run python3, which git finds on the PATH it was given: a session's has none here."""
    (small.home / "bin" / "python3").unlink()
    linked(small.home, "sh")  # no folder of the system: on Linux `/bin` holds a python3 too
    small.patch.setenv("PATH", str(small.home / "bin"))
    looked = small.look("D3")
    same(looked.seen[-1].evidence[-1] if looked.seen else looked.stopped,
         "no python3 is on the PATH a session's hooks have, and each hook of the commit log runs"
         " python3")  # fmt: skip


def d3_no_session(small: Small) -> None:
    """A `python3` on the hooks' PATH that drops the session's id: each line names no session, so no commit
    is ever counted."""
    small_project.python_with(
        small.home, f"CLAUDE_CODE_SESSION_ID= PYTHONPATH='{SHARED}' exec '{sys.executable}'"
    )
    saw(small.look("D3"), probe())


def d3_not_set(small: Small) -> None:
    small.git("config", "--remove-section", HOOK_MERGE)
    idle(small.look("D3"), "a hook of the commit log is missing or set otherwise; D1 says which")


def d3_other_hooks_stay_out(small: Small) -> None:
    """A hook of another tool in the person's global file does not run in the copy."""
    marker = small.home / "ran"
    small.git("config", "--global", "hook.other.command", f"touch {marker}")
    small.git("config", "--global", "hook.other.event", "post-commit")
    quiet(small.look("D3"))
    same(marker.exists(), False)


@item(41, "D3, one commit and one merge in a copy: the commit log takes each, or the check says why not")
def test_d3(play: Callable[..., None]) -> None:
    play(
        d3_logged,
        d3_true_in_place,
        d3_switched_off,
        partial(d3_switched_off, no="no"),
        partial(d3_switched_off, no="off"),
        partial(d3_switched_off, no="0"),
        d3_event_switched_off,
        d3_commit_left,
        d3_global_hooks,
        d3_no_python,
        d3_no_session,
        d3_not_set,
        d3_other_hooks_stay_out,
    )


def old_git(small: Small, version: str = "2.53.1") -> None:
    """A git that names itself older, and is the real one in all else."""
    (small.home / "bin" / "git").unlink()
    fake_program(
        small.home / "bin" / "git",
        f'if [ "$1" = "--version" ]; then echo "git version {version}"; exit 0; fi\nexec "{REAL_GIT}" "$@"\n',
    )


def d4_old(small: Small) -> None:
    old_git(small)
    saw(
        small.look("D4"),
        Seen(
            Kind.FINDING,
            "the git on the PATH of a session",
            (f"{small.home / 'bin' / 'git'} names itself 2.53.1",),
            "Git runs a hook set in its configuration from 2.54 on. This one runs none, so no commit is"
            " logged,"
            " though setup-commit-log.sh --check says both hooks stand.",
            "Install git 2.54 or newer (https://git-scm.com/downloads), and put it first on the PATH that"
            " Claude"
            " Code starts with.",
        ),
    )


def d4_old_and_not_set(small: Small) -> None:
    """With no hook set, the module's own check does not say that both stand."""
    old_git(small)
    small.git("config", "--remove-section", HOOK_MERGE)
    (seen,) = small.look("D4").seen
    same(
        seen.means,
        "Git runs a hook set in its configuration from 2.54 on. This one runs none, so no commit is logged.",
    )


def d4_new(small: Small) -> None:
    quiet(small.look("D4"))


def d3_names_an_old_git(small: Small) -> None:
    """The probe's finding names the old git among its causes, where it is one."""
    old_git(small)
    for key, name in ((HOOK_COMMIT, "commit"), (HOOK_MERGE, "merge")):
        small.git(
            "config", f"{key}.command", setup.command(name).replace("python3 -c", "/usr/bin/true -c", 1)
        )
    saw(
        small.look("D3"),
        probe(
            "the git a session finds first is 2.53.1, and git runs a hook set in its configuration from 2.54"
            " on",
            *OTHER_PROGRAM,
        ),
    )


def d3_git_at_the_floor(small: Small) -> None:
    """A git at 2.54.0 is no cause the probe names."""
    old_git(small, "2.54.0")
    for key, name in ((HOOK_COMMIT, "commit"), (HOOK_MERGE, "merge")):
        small.git(
            "config", f"{key}.command", setup.command(name).replace("python3 -c", "/usr/bin/true -c", 1)
        )
    saw(small.look("D3"), probe(*OTHER_PROGRAM))


@item(42, "D4, the git a session finds first: one older than 2.54 runs no hook of the commit log")
def test_d4(play: Callable[..., None]) -> None:
    play(d4_old, d4_old_and_not_set, d4_new, d3_names_an_old_git, d3_git_at_the_floor)


# ---------------------------------------------------------------- D5: what the count needs

NO_NODE = Seen(
    Kind.FINDING,
    "node on the PATH of a session's hooks",
    ("no node is found",),
    "The count needs Node, so it stops at its first window to count. It runs in a hook apart, so no session"
    " sees that, and no commit gets a count.",
    "Install Node.js (https://nodejs.org/en/download), and put it on the PATH that Claude Code starts with.",
)


def no_npm(where: str) -> Seen:
    return Seen(
        Kind.FINDING,
        "npm on the PATH of a session's hooks",
        ("no npm is found", where),
        f"The count installs ccusage {PIN} with npm at its first window to count. Without npm it stops,"
        " in a hook that no session sees.",
        "Install Node.js, which brings npm (https://nodejs.org/en/download).",
    )


NO_RECORD = Seen(
    Kind.FACT,
    "the plugin's data folder, as this clone records it",
    ("no hook has recorded one in this clone",),
    "No session has started here with this plugin yet, or none since its logs began. A count run by hand"
    " finds"
    " no data folder, and stops.",
)


def d5_nothing(small: Small) -> None:
    saw(small.look("D5"), NO_NODE, no_npm("no recorded data folder with ccusage stands"), NO_RECORD)


def d5_sound(small: Small) -> None:
    present(small.home, "node", "npm")
    small.data_folder()
    quiet(small.look("D5"), f"node, npm, and ccusage {PIN} in the data folder")


def d5_pinned_needs_no_npm(small: Small) -> None:
    present(small.home, "node")
    small.data_folder()
    quiet(small.look("D5"))


def d5_no_lockfile(small: Small) -> None:
    """The count installs again where its lockfile does not stand beside the pinned ccusage."""
    present(small.home, "node")
    data = small.data_folder()
    (data / "package-lock.json").unlink()
    saw(small.look("D5"), no_npm(f"no pinned ccusage with its lockfile stands in {data}"))


def d5_folder_without_ccusage(small: Small) -> None:
    present(small.home, "node")
    data = small.data_folder(version=None)
    saw(small.look("D5"), no_npm(f"no pinned ccusage with its lockfile stands in {data}"))


def d5_record_gone(small: Small) -> None:
    present(small.home, "node", "npm")
    data = small.data_folder()
    shutil.rmtree(data)
    saw(
        small.look("D5"),
        Seen(
            Kind.FACT,
            "the plugin's data folder, as this clone records it",
            (f"{data} does not stand",),
            "The plugin was removed or moved since that hook ran. A count run by hand finds no"
            " data folder, and stops until a session starts here again.",
        ),
    )


def d5_unreachable(small: Small) -> None:
    """A folder behind one that nobody may search is said as the count says it, never as gone."""
    if os.geteuid() == 0:
        return  # nothing is shut to root
    data = small.data_folder()
    behind = small.home / "shut" / "plugin-data"
    behind.parent.mkdir()
    data.rename(behind)
    (small.root / ".git" / "const-change-cost" / "plugin-data").write_text(f"{behind}\n")
    behind.parent.chmod(0)
    try:
        looked = small.look("D5")
    finally:
        behind.parent.chmod(0o755)
    same(looked.seen, (NO_NODE,))
    stopped(
        looked,
        f"BROKEN: {behind} cannot be reached (Permission denied), so nobody can say what stands there — fix:"
        " repair what the brackets name — the system's own reason, which may lie in a folder above the path,"
        " or above the target of a link on it — then run it again",
    )


def d5_other_ccusage(small: Small, version: str = "19.0.0", shown: str = "19.0.0") -> None:
    present(small.home, "node", "npm")
    data = small.data_folder(version=version)
    saw(
        small.look("D5"),
        Seen(
            Kind.FACT,
            "the ccusage in the plugin's data folder",
            (f"{data} holds ccusage {shown}, and the pin is {PIN}",),
            "The next count installs the pinned version over it, with npm.",
        ),
    )


@item(43, "D5, what the count needs and no session hears of: Node, and npm or the pinned ccusage")
def test_d5(play: Callable[..., None]) -> None:
    play(
        d5_nothing,
        d5_sound,
        d5_pinned_needs_no_npm,
        d5_no_lockfile,
        d5_folder_without_ccusage,
        d5_record_gone,
        d5_unreachable,
        d5_other_ccusage,
        partial(d5_other_ccusage, version="", shown="of no version"),
    )


# ---------------------------------------------------------------- D6: the dials


def d6_no_file(small: Small) -> None:
    idle(small.look("D6"), "there is no `constitution.yaml`, so the module runs with its defaults")


def d6_neither_key(small: Small) -> None:
    reason = "`constitution.yaml` holds neither `log_dir` nor `severity` under `const-change-cost`"
    small.write("constitution.yaml", "module_prefix: const-\n")
    idle(small.look("D6"), reason)
    small.dials(accepted=[])
    idle(small.look("D6"), reason)


def d6_keys(small: Small) -> None:
    small.write(".gitignore", ".logs/\n")
    small.commit("the logs ignored")  # the copy the effect report runs in is a clone of the last commit
    small.dials(log_dir=".logs", severity="warn", accepted=[])
    saw(
        small.look("D6"),
        Seen(
            Kind.FINDING,
            "`const-change-cost.log_dir` in `constitution.yaml`",
            ("it is set to `.logs`",),
            "Only the effect report follows it. No other entry of the module writes there, so the report"
            " finds no"
            " session through its log.",
            "In `constitution.yaml`, take `log_dir` out of `const-change-cost`.",
        ),
        Seen(
            Kind.FACT,
            "`const-change-cost.severity` in `constitution.yaml`",
            ("it is set to `warn`",),
            "The module has no gate, so its severity changes nothing. Only a bad value matters: it stops the"
            " effect report.",
        ),
    )


def d6_log_dir_not_ignored(small: Small) -> None:
    """A folder that git does not ignore: the effect report refuses it, and D6 passes on its lines."""
    small.dials(log_dir=".logs")
    looked = small.look("D6")
    same((looked.stopped, looked.idle, len(looked.seen)), (None, None, 1))
    seen = looked.seen[0]
    wanted = (
        Kind.FINDING,
        "`const-change-cost.log_dir` in `constitution.yaml`",
        "The effect report, the one entry that follows it, refuses it and does not run.",
        "In `constitution.yaml`, take `log_dir` out of `const-change-cost`.",
    )
    same((seen.kind, seen.what, seen.means, seen.fix), wanted)
    same(seen.evidence[0], "it is set to `.logs`")
    assert any("log_dir" in line and "ignored" in line for line in seen.evidence[1:]), seen.evidence


def d6_refused(small: Small) -> None:
    small.dials(severity="loud")
    looked = small.look("D6")
    same(looked.seen, ())
    assert looked.stopped is not None and looked.stopped.startswith(
        "the module refuses its settings: BROKEN: constitution.yaml:"
    ), looked.stopped


@item(44, "D6, the two keys of the module's block that every namespace may hold: `log_dir` and `severity`")
def test_d6(play: Callable[..., None]) -> None:
    play(d6_no_file, d6_neither_key, d6_keys, d6_log_dir_not_ignored, d6_refused)


# ---------------------------------------------------------------- D7: what the clone has counted


def head_relay(line: str, means: str) -> Seen:
    return Seen(Kind.RELAY, "cost-report.sh", (line,), means)


COUNTED_MEANS = (
    "These are the commits this clone has counted. The figures stay in the clone, never committed."
)


BRANCH_MEANS = (
    "These commits of the branch the checkout stands on have no count. A reason stands once, with the first"
    " commit it holds for."
)


def d7_no_logs(small: Small) -> None:
    idle(
        small.look("D7"),
        f"this clone's git common directory holds no commit log and no count of {small.root}",
    )


def d7_counted(small: Small) -> None:
    small.counted(small.git("rev-parse", "HEAD"))
    saw(
        small.look("D7"),
        head_relay(
            f"CHANGE-COST: 1 commit(s) counted in this clone — tokens counted by ccusage {PIN}, cost at"
            " list price",
            COUNTED_MEANS,
        ),
    )


def d7_none_counted(small: Small) -> None:
    small.log(
        "commits.jsonl", {"sha": small.git("rev-parse", "HEAD"), "ms": 2, "session": "", "event": "commit"}
    )
    saw(
        small.look("D7"),
        head_relay(
            f"CHANGE-COST: 0 commit(s) counted in this clone — tokens counted by ccusage {PIN}, cost at"
            " list price",
            "No commit of this clone has a count yet. Commits may be logged and their counts not made: D5"
            " says"
            " whether the count finds its tools.",
        ),
    )


def d7_branch(small: Small) -> None:
    small.counted(small.git("rev-parse", "HEAD"))
    small.git("checkout", "-q", "-b", "work")
    first = small.commit("on the branch, logged by its hook with no session")
    small.git("config", "--remove-section", HOOK_COMMIT)
    second = small.commit("on the branch, not logged")
    looked = small.look("D7")
    same(looked.amount, "the report of the clone and of main..HEAD")
    same(
        looked.seen[1],
        Seen(
            Kind.RELAY,
            "cost-report.sh main..HEAD",
            (
                "CHANGE-COST: 2 commit(s) of main..HEAD, 0 counted, 2 not counted — tokens counted by"
                f" ccusage {PIN},"
                " cost at list price",
                f"{first[:12]}: not counted — the commit log names no session: made outside Claude Code",
                f"{second[:12]}: not counted — no line in the commit log: made before"
                " setup-commit-log.sh ran, by a"
                " tool that runs no git hook, or on a forge",
            ),
            BRANCH_MEANS,
        ),
    )


def d7_trunk_behind(small: Small) -> None:
    """A local `main` that is behind the remote's: what the remote's holds is no work of the branch."""
    small.remote_of("main")
    small.counted(small.git("rev-parse", "HEAD"))
    small.git("checkout", "-q", "-b", "work")
    small.commit("landed on the remote's main")
    small.git("push", "-q", "origin", "work:main")
    same(small.look("D7").amount, "the report of the clone")
    own = small.commit("of the branch alone")
    looked = small.look("D7")
    same(looked.amount, "the report of the clone and of origin/main..HEAD")
    same(
        looked.seen[1].evidence[1:],
        (f"{own[:12]}: not counted — the commit log names no session: made outside Claude Code",),
    )


def d7_trunks_apart(small: Small) -> None:
    """A local `main` with a commit of its own, beside one of the remote's: the local one stays the trunk."""
    small.remote_of("main")
    small.counted(small.git("rev-parse", "HEAD"))
    small.git("checkout", "-q", "-b", "other")
    small.commit("of the remote alone")
    small.git("push", "-q", "origin", "other:main")
    small.git("checkout", "-q", "main")
    small.commit("of the local main alone")
    small.git("checkout", "-q", "-b", "work")
    small.commit("on the branch")
    same(small.look("D7").amount, "the report of the clone and of main..HEAD")


def d7_many_commits(small: Small) -> None:
    """A reason that holds for many commits is told once, with the first of them. The trunk is the one that
    `origin/HEAD` names."""
    small.git("branch", "-m", "trunk")
    small.remote_of("trunk")
    small.counted(small.git("rev-parse", "HEAD"))
    small.git("checkout", "-q", "-b", "work")
    made = [small.commit(f"commit {number}") for number in range(14)]
    looked = small.look("D7")
    same(looked.amount, "the report of the clone and of trunk..HEAD")
    same(
        looked.seen[1].evidence[1:],
        (
            f"{made[0][:12]} and 13 more commit(s): not counted — the commit log names no session: made"
            " outside Claude Code",
        ),
    )


def d7_many_reasons(small: Small) -> None:
    """The lines of many reasons are cut, and the last one says how many more there were."""
    small.counted(small.git("rev-parse", "HEAD"))
    small.git("checkout", "-q", "-b", "work")
    for number in range(14):
        session = {"CLAUDE_CODE_SESSION_ID": f"session-{number}"}
        small.git("commit", "-q", "--allow-empty", "-m", f"commit {number}", env=session)
    looked = small.look("D7")
    same((len(looked.seen[1].evidence), looked.seen[1].evidence[-1]), (13, "… and 3 more"))


def d7_on_no_branch(small: Small) -> None:
    small.counted(small.git("rev-parse", "HEAD"))
    small.git("checkout", "-q", "--detach")
    small.commit("on no branch")
    same(small.look("D7").amount, "the report of the clone")


def d7_report_fails(small: Small) -> None:
    small.counted(small.git("rev-parse", "HEAD"))
    plugin = small.copied_plugin('echo "it fails"\nexit 1\n', "cost-report.sh")
    stopped(small.look("D7", plugin), "the report could not run: it fails")
    (plugin / "scripts" / "cost-report.sh").write_text("exit 1\n")
    stopped(small.look("D7", plugin), "the report could not run: it printed nothing")


@item(45, "D7, the module's report of this clone, and of the branch the checkout stands on")
def test_d7(play: Callable[..., None]) -> None:
    play(
        d7_no_logs,
        d7_counted,
        d7_none_counted,
        d7_branch,
        d7_trunk_behind,
        d7_trunks_apart,
        d7_many_commits,
        d7_many_reasons,
        d7_on_no_branch,
        d7_report_fails,
    )


# ---------------------------------------------------------------- D8: Claude Code's own settings


def d8_quiet(small: Small) -> None:
    quiet(small.look("D8"))


def d8_hooks_off(small: Small) -> None:
    small.write(LOCAL_SETTINGS, json.dumps({"disableAllHooks": True}))
    saw(
        small.look("D8"),
        Seen(
            Kind.FINDING,
            "`disableAllHooks` in .claude/settings.local.json",
            ("it is true",),
            "No hook runs, so no session's start is logged and no count runs. Commits are still logged by"
            " git,"
            " and get no count.",
            "In .claude/settings.local.json, take `disableAllHooks` out, or set it to false.",
        ),
    )


def d8_on_again(small: Small) -> None:
    """The strongest file decides: the project's local one turns hooks on again."""
    small.write(SETTINGS, json.dumps({"disableAllHooks": True}))
    small.write(LOCAL_SETTINGS, json.dumps({"disableAllHooks": False}))
    quiet(small.look("D8"))


def d8_switched_off(small: Small) -> None:
    small.write(SETTINGS, json.dumps({"enabledPlugins": {"const-change-cost@kit": False}}))
    saw(
        small.look("D8"),
        Seen(
            Kind.FACT,
            "`enabledPlugins` in .claude/settings.json",
            ("it switches this module off",),
            "Sessions here start without the module. No start is logged, and their commits get no count.",
        ),
    )


def d8_unreadable(small: Small) -> None:
    small.write(SETTINGS, "{")
    looked = small.look("D8")
    assert looked.stopped is not None and looked.stopped.startswith(
        ".claude/settings.json cannot be read: "
    ), looked


def d8_two_marketplaces(small: Small) -> None:
    """On under one name and off under another: the module runs."""
    both = {"const-change-cost@kit": False, "const-change-cost@dev": True}
    small.write(SETTINGS, json.dumps({"enabledPlugins": both}))
    quiet(small.look("D8"))


@item(46, "D8, Claude Code's settings that switch the module's hooks off")
def test_d8(play: Callable[..., None]) -> None:
    play(d8_quiet, d8_hooks_off, d8_on_again, d8_switched_off, d8_two_marketplaces, d8_unreadable)


# ---------------------------------------------------------------- D9: the behaviours the project means


@item(47, "D9, each entry of `accepted` names a wrong end of a scenario of the module")
def test_d9(play: Callable[..., None]) -> None:
    play(*accepting.of_the_check("D9"))


# ---------------------------------------------------------------- the entry


def entry_checks(small: Small) -> None:
    done = small.entry("--checks")
    same(done.code, 0)
    lines = done.stdout.splitlines()
    same(lines[0], "D1  what the module's own check of the commit log says")
    same(lines[-1], "6 of 9 checks ran, 0 could not, 3 had nothing to look at. finding: 2, fact: 1, relay: 1")


def entry_outside_git(small: Small) -> None:
    outside = small.home / "outside"
    outside.mkdir()
    done = small.entry("--checks", cwd=outside)
    same(done.code, 1)
    same(done.stderr.splitlines()[-1], CLOSING)


@item(48, "the entry runs the nine checks and closes with its counts; outside a repository it could not run")
def test_entry(play: Callable[..., None]) -> None:
    play(entry_checks, entry_outside_git)


# ---------------------------------------------------------------- the effect report and the dial `accepted`


def effect_takes(small: Small, value: object) -> None:
    """The effect report, the one other entry that reads the dials file, takes any value of `accepted`."""
    small.dials(accepted=value)
    said = small.script("effect-report.sh", "--since", "2026-01-01")
    assert said.startswith("EFFECT: const-change-cost: 4 rule(s) over 0 session(s) since 2026-01-01"), said


@item(
    58, "the effect report takes any value of `accepted`: a sound list, a list of faults and no list at all"
)
def test_effect_takes_accepted(play: Callable[..., None]) -> None:
    play(
        partial(effect_takes, value=[{"scenario": "CC-5", "seen": "NOT-LIST-PRICE", "reason": "list price"}]),
        partial(effect_takes, value=[{"scenario": "CC-9"}, 3]),
        partial(effect_takes, value="all of it"),
    )
