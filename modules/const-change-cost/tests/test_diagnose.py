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
import traceback
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from dataclasses import replace
from functools import partial
from pathlib import Path

import pytest
import yaml
from change_cost_gate import diagnose_checks, diagnose_platform, setup, start
from change_cost_gate.model import PIN
from constitution_layer_kit import identity
from constitution_layer_kit.diagnose import project, report
from constitution_layer_kit.diagnose.model import Check, Kind, Looked, Seen
from constitution_layer_kit.diagnose.project import Project
from constitution_layer_kit.model import Mode
from constitution_layer_kit.testing.acceptance import item
from constitution_layer_kit.testing.harness import SHARED, Harness, Result, fake_program

PLUGIN = Path(__file__).resolve().parent.parent / "plugin"
H = Harness(PLUGIN / "scripts", "diagnose.sh", "diagnose.py", start.DIAGNOSE.namespace)
CHECKS = {check.key: check for check in diagnose_checks.CHECKS}
CLOSING = "BROKEN: the checks could not run — none was made"
HOOK_COMMIT, HOOK_MERGE = "hook.const-change-cost-commit", "hook.const-change-cost-merge"
SESSION = "aaaaaaaa-1111-4111-8111-111111111111"
SETTINGS = ".claude/settings.json"
LOCAL_SETTINGS = ".claude/settings.local.json"
REAL_GIT = shutil.which("git") or "git"


# ---------------------------------------------------------------- the small project, and how a case is played


def python_with(home: Path, command: str) -> None:
    """The `python3` that a session of the case meets."""
    (home / "bin").mkdir(exist_ok=True)
    fake_program(home / "bin" / "python3", f'{command} "$@"\n')


MACHINE_PATH = os.environ.get("PATH", "")  # this machine's, before a case gives its own


def linked(home: Path, *names: str) -> None:
    """Programs of this machine on the case's `PATH`, each by a link in its own folder of programs."""
    (home / "bin").mkdir(exist_ok=True)
    for name in names:
        found = shutil.which(name, path=MACHINE_PATH)
        assert found is not None, f"{name} is not on this machine's PATH"
        (home / "bin" / name).unlink(missing_ok=True)
        (home / "bin" / name).symlink_to(found)


def present(home: Path, *names: str) -> None:
    """Programs that a check looks for and never starts: a stand-in for each, in the case's own folder."""
    for name in names:
        fake_program(home / "bin" / name, "exit 0\n")


class Small:
    """A small project in a folder of the case, with its own git configuration and Claude Code folder. Its
    first state: one commit on `main`, both hooks of the commit log written by the module's setup, and no
    log yet."""

    def __init__(self, home: Path, patch: pytest.MonkeyPatch, hooks: bool = True) -> None:
        self.home, self.patch, self.root = home, patch, home / "project"
        self.scratch = home / "scratch"
        for name in [name for name in os.environ if name.startswith("GIT_")]:
            patch.delenv(name)
        for name in ("XDG_CONFIG_HOME", "PYTHONDONTWRITEBYTECODE", "CLAUDE_PLUGIN_DATA", "PYTHONPATH"):
            patch.delenv(name, raising=False)
        patch.delenv("CLAUDE_CODE_SESSION_ID", raising=False)
        (home / "gitconfig").write_text("[user]\n\tname = t\n\temail = t@example.invalid\n")
        patch.setenv("GIT_CONFIG_GLOBAL", str(home / "gitconfig"))
        patch.setenv("GIT_CONFIG_NOSYSTEM", "1")
        patch.setenv("HOME", str(home))
        patch.setenv("LC_ALL", "C")  # git's own lines, in English
        patch.setenv("CLAUDE_CONFIG_DIR", str(home / "claude"))
        patch.setattr(diagnose_platform, "MANAGED", (home / "no-such-folder",))
        python_with(home, f"PYTHONPATH='{SHARED}' exec '{sys.executable}'")
        linked(home, "git")
        patch.setenv("PATH", os.pathsep.join([str(home / "bin"), "/usr/bin", "/bin"]))
        self.root.mkdir()
        self.git("init", "-q", "-b", "main")
        self.write("README.md", "# A shop\n")
        self.commit("the first commit")
        if hooks:
            self.set_up()

    def git(self, *args: str, at: Path | None = None, env: dict[str, str] | None = None) -> str:
        done = subprocess.run(
            ["git", *args],
            cwd=at or self.root,
            capture_output=True,
            text=True,
            check=False,
            env={**os.environ, **(env or {})},
        )
        assert done.returncode == 0, f"git {' '.join(args)}: {done.stderr}"
        return done.stdout.strip()

    def set_up(self) -> None:
        """The module's own setup, as a person runs it in the clone."""
        done = subprocess.run(
            ["sh", str(PLUGIN / "scripts" / "setup-commit-log.sh")],
            cwd=self.root,
            capture_output=True,
            text=True,
            check=False,
        )
        assert done.returncode == 0, done.stdout + done.stderr

    def write(self, path: str, text: str) -> Path:
        target = self.root / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text, encoding="utf-8")
        return target

    def dials(self, **own: object) -> None:
        held = {"module_prefix": "const-", "const-change-cost": own}
        self.write("constitution.yaml", yaml.safe_dump(held, sort_keys=False))

    def commit(self, *paragraphs: str) -> str:
        self.git("add", "-A")
        self.git("commit", "-q", "--allow-empty", *(w for text in paragraphs for w in ("-m", text)))
        return self.git("rev-parse", "HEAD")

    def log(self, name: str, *lines: dict[str, object]) -> None:
        """Lines of one of the module's logs in the clone's git common directory."""
        folder = self.root / ".git" / "const-change-cost"
        folder.mkdir(exist_ok=True)
        with (folder / name).open("a", encoding="utf-8") as file:
            for line in lines:
                file.write(json.dumps(line, separators=(",", ":")) + "\n")

    def counted(self, sha: str, total: int = 1000) -> None:
        """A commit of the clone, logged and counted."""
        self.log("starts.jsonl", {"session": SESSION, "ms": 1, "source": "startup", "transcript_path": ""})
        self.log("commits.jsonl", {"sha": sha, "ms": 2, "session": SESSION, "event": "commit"})
        kept = {
            "sha": sha, "session": SESSION, "input": total, "output": 0, "cache_write": 0, "cache_read": 0,
            "total": total, "cost": 0.01, "replies": 1, "models": {"claude-sonnet-4-5": total},
            "compactions": 0, "unpriced": [], "ccusage": PIN, "counted_ms": 3,
        }  # fmt: skip
        self.log("counts.jsonl", kept)

    def data_folder(self, version: str | None = PIN) -> Path:
        """The plugin's data folder, recorded in the clone as a hook records it; with ccusage of `version`."""
        data = self.home / "plugin-data"
        if version is not None:
            (data / "node_modules" / "ccusage").mkdir(parents=True, exist_ok=True)
            (data / "node_modules" / "ccusage" / "package.json").write_text(json.dumps({"version": version}))
            (data / "node_modules" / ".bin").mkdir(exist_ok=True)
            fake_program(data / "node_modules" / ".bin" / "ccusage", "exit 0\n")
        data.mkdir(exist_ok=True)
        folder = self.root / ".git" / "const-change-cost"
        folder.mkdir(exist_ok=True)
        (folder / "plugin-data").write_text(str(data) + "\n")
        return data

    @contextmanager
    def opened(self, plugin: Path | None = None, at: Path | None = None) -> Iterator[Project]:
        gate = replace(start.DIAGNOSE, plugin_root=plugin) if plugin else start.DIAGNOSE
        with identity.declared(gate, Mode.REPORT), project.opened(at or self.root, self.scratch) as found:
            yield found

    def look(self, key: str, plugin: Path | None = None) -> Looked:
        with self.opened(plugin) as found:
            return report.look(found, CHECKS[key])

    def report(self, *checks: Check) -> list[str]:
        said: list[str] = []
        with self.opened() as found:
            report.run(found, checks, said.append)
        return "\n".join(said).split("\n")

    def entry(self, *args: str, plugin: Path | None = None, cwd: Path | None = None) -> Result:
        script = (plugin or PLUGIN) / "scripts" / "diagnose.sh"
        return H.run_gate("", args, command=[H.sh, str(script)], cwd=cwd or self.root)

    def copied_plugin(self, script: str | None = None, name: str = "session-start.sh") -> Path:
        there = self.home / "plugin"
        shutil.copytree(PLUGIN, there, ignore=shutil.ignore_patterns("__pycache__", ".mypy_cache"))
        if script is not None:
            (there / "scripts" / name).write_text(script)
        return there


Play = Callable[[Small], None]


def label(case: Play) -> str:
    if isinstance(case, partial):
        values = [*map(repr, case.args), *(f"{name}={value!r}" for name, value in case.keywords.items())]
        return f"{case.func.__name__}({', '.join(values)})"
    return getattr(case, "__name__", repr(case))


@pytest.fixture
def play(tmp_path: Path) -> Callable[..., None]:
    """Plays each case on a small project of its own, and reports every one that failed, by its name."""

    def each(*cases: Play) -> None:
        failed: list[str] = []
        for number, case in enumerate(cases, start=1):
            home = Path(os.path.realpath(tmp_path)) / str(number)
            home.mkdir()
            with pytest.MonkeyPatch.context() as patch:
                try:
                    case(Small(home, patch))
                except (Exception, pytest.fail.Exception) as error:
                    place = traceback.extract_tb(error.__traceback__)[-1]
                    failed.append(f"{label(case)} ({place.name}, line {place.lineno}): {error!r}")
        assert not failed, f"{len(failed)} of {len(cases)} cases failed:\n" + "\n".join(failed)

    return each


def same(found: object, wanted: object) -> None:
    assert found == wanted, f"\nfound:  {found!r}\nwanted: {wanted!r}"


def saw(looked: Looked, *things: Seen) -> None:
    """Exactly these things, each text typed whole, and the check came to its end."""
    same((looked.stopped, looked.idle), (None, None))
    same(looked.seen, things)


def quiet(looked: Looked, amount: str | None = None) -> None:
    same((looked.stopped, looked.idle, looked.seen), (None, None, ()))
    if amount is not None:
        same(looked.amount, amount)


def idle(looked: Looked, reason: str) -> None:
    same((looked.stopped, looked.idle, looked.seen), (None, reason, ()))


def stopped(looked: Looked, reason: str) -> None:
    same((looked.stopped, looked.seen), (reason, ()))


def config_of(small: Small) -> str:
    return str(small.root / ".git" / "config")


def unset(small: Small, key: str) -> None:
    small.git("config", "--unset-all", key)


# ---------------------------------------------------------------- D1 and D2: what the module itself says

STANDS = "CHECK: both hooks of the commit log stand in git's configuration"
D1_FIX = (
    'Run sh "<plugin root>/scripts/setup-commit-log.sh" in this clone. It writes both hooks into the'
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
    quiet(small.look("D2"), "it logs the start and prints nothing while both hooks stand")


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


@item(40, "D2, what a session is told at its start, and a start hook that fails")
def test_d2(play: Callable[..., None]) -> None:
    play(d2_quiet, d2_line, d2_breaks)


# ---------------------------------------------------------------- D3 and D4: the commit log takes a commit

PROBE_LINE = (
    "one commit and one merge in a copy of this clone, with its hooks of the commit log: no line in the"
    " commit log"
)
PROBE_MEANS = (
    "The setup looks right, and setup-commit-log.sh --check says both hooks stand, but git logs nothing"
    " here. So"
    " no commit of this clone gets a count."
)


def probe(*causes: str, made: str = PROBE_LINE) -> Seen:
    return Seen(Kind.FINDING, f"{HOOK_COMMIT} and {HOOK_MERGE}", (made, *causes), PROBE_MEANS, None)


def d3_logged(small: Small) -> None:
    quiet(small.look("D3"), "one commit and one merge in a copy, each logged with its session")
    same((small.root / ".git" / "const-change-cost").exists(), False)  # the real clone logged nothing


def d3_true_in_place(small: Small) -> None:
    """A full path of a program in the place of `python3` passes the module's own check and logs nothing."""
    for key, name in ((HOOK_COMMIT, "commit"), (HOOK_MERGE, "merge")):
        small.git(
            "config", f"{key}.command", setup.command(name).replace("python3 -c", "/usr/bin/true -c", 1)
        )
    looked = small.look("D1")
    same(looked.seen[0].evidence, (STANDS,))
    saw(small.look("D3"), probe())


MERGE_LEFT = (
    "The setup looks right, and setup-commit-log.sh --check says both hooks stand, but git logs no merge"
    " commit here. So no merge commit of this clone gets a count."
)
ONE_MERGE = "one merge in a copy of this clone, with its hooks of the commit log: no line in the commit log"


def merge_left(cause: str) -> Seen:
    return Seen(Kind.FINDING, f"{HOOK_COMMIT} and {HOOK_MERGE}", (ONE_MERGE, cause), MERGE_LEFT, None)


def d3_switched_off(small: Small) -> None:
    small.git("config", f"{HOOK_MERGE}.enabled", "false")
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
                "one commit in a copy of this clone, with its hooks of the commit log: no line in the commit"
                " log",
                f"{HOOK_COMMIT}.enabled is false in {config_of(small)}, so git does not run the hook",
            ),
            "The setup looks right, and setup-commit-log.sh --check says both hooks stand, but git logs no"
            " commit here, merges aside. So those commits get no count.",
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
    quiet(small.look("D3"), "one commit and one merge in a copy, each logged with its session")


def d3_no_python(small: Small) -> None:
    """The hooks run python3, which git finds on the PATH it was given: a session's has none here."""
    (small.home / "bin" / "python3").unlink()
    linked(small.home, "sh")  # no folder of the system: on Linux `/bin` holds a python3 too
    small.patch.setenv("PATH", str(small.home / "bin"))
    looked = small.look("D3")
    same(looked.seen[-1].evidence[-1] if looked.seen else looked.stopped,
         "no python3 is on the PATH a session's hooks have, and each hook of the commit log runs"
         " python3")  # fmt: skip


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
        d3_event_switched_off,
        d3_commit_left,
        d3_global_hooks,
        d3_no_python,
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
            " on"
        ),
    )


def d3_git_at_the_floor(small: Small) -> None:
    """A git at 2.54.0 is no cause the probe names."""
    old_git(small, "2.54.0")
    for key, name in ((HOOK_COMMIT, "commit"), (HOOK_MERGE, "merge")):
        small.git(
            "config", f"{key}.command", setup.command(name).replace("python3 -c", "/usr/bin/true -c", 1)
        )
    saw(small.look("D3"), probe())


@item(42, "D4, the git a session finds first: one older than 2.54 runs no hook of the commit log")
def test_d4(play: Callable[..., None]) -> None:
    play(d4_old, d4_new, d3_names_an_old_git, d3_git_at_the_floor)


# ---------------------------------------------------------------- D5: what the count needs

NO_NODE = Seen(
    Kind.FINDING,
    "node on the PATH of a session's hooks",
    ("no node is found",),
    "The count stops at its first window to count, with J6.1. It runs in a hook apart, so no session sees"
    " that,"
    " and no commit gets a count.",
    "Install Node.js (https://nodejs.org/en/download), and put it on the PATH that Claude Code starts with.",
)


def no_npm(where: str) -> Seen:
    return Seen(
        Kind.FINDING,
        "npm on the PATH of a session's hooks",
        ("no npm is found", where),
        f"The count installs ccusage {PIN} with npm at its first window to count. Without npm it stops with"
        " J6.2,"
        " in a hook that no session sees.",
        "Install Node.js, which brings npm (https://nodejs.org/en/download).",
    )


NO_RECORD = Seen(
    Kind.FACT,
    "the plugin's data folder, as this clone records it",
    ("no hook has recorded one in this clone",),
    "No session has started here with this plugin yet, or none since its logs began. A count run by hand"
    " finds"
    " no data folder, and stops with J6.3.",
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


def d5_folder_without_ccusage(small: Small) -> None:
    present(small.home, "node")
    data = small.data_folder(version=None)
    saw(small.look("D5"), no_npm(f"no pinned ccusage stands in {data}"))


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
            "The plugin was removed or moved since that hook ran. A count run by hand stops with J6.3 until a"
            " session starts here again.",
        ),
    )


def d5_other_ccusage(small: Small) -> None:
    present(small.home, "node", "npm")
    data = small.data_folder(version="19.0.0")
    saw(
        small.look("D5"),
        Seen(
            Kind.FACT,
            "the ccusage in the plugin's data folder",
            (f"{data} holds ccusage 19.0.0, and the pin is {PIN}",),
            "The next count installs the pinned version over it, with npm.",
        ),
    )


@item(43, "D5, what the count needs and no session hears of: Node, and npm or the pinned ccusage")
def test_d5(play: Callable[..., None]) -> None:
    play(
        d5_nothing,
        d5_sound,
        d5_pinned_needs_no_npm,
        d5_folder_without_ccusage,
        d5_record_gone,
        d5_other_ccusage,
    )


# ---------------------------------------------------------------- D6: the dials


def d6_no_file(small: Small) -> None:
    idle(small.look("D6"), "there is no `constitution.yaml`, and the module needs none")


def d6_no_block(small: Small) -> None:
    small.write("constitution.yaml", "module_prefix: const-\n")
    idle(small.look("D6"), "`constitution.yaml` has no block `const-change-cost`, and the module needs none")


def d6_keys(small: Small) -> None:
    small.write(".gitignore", ".logs/\n")
    small.commit("the logs ignored")  # the copy the effect report runs in is a clone of the last commit
    small.dials(log_dir=".logs", severity="warn", accepted=[], pricing="mine")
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
        Seen(
            Kind.FACT,
            "`const-change-cost.pricing` in `constitution.yaml`",
            ("no part of the module reads this key",),
            "It changes nothing. The module has one dial, `accepted`; `severity` and `log_dir` are every"
            " namespace's.",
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


def d6_only_accepted(small: Small) -> None:
    small.dials(accepted=[])
    quiet(small.look("D6"), "1 key")


def d6_refused(small: Small) -> None:
    small.dials(severity="loud")
    looked = small.look("D6")
    same(looked.seen, ())
    assert looked.stopped is not None and looked.stopped.startswith(
        "the effect report, the one entry that reads `constitution.yaml`, refuses it: BROKEN:"
        " constitution.yaml:"
    ), looked.stopped


@item(44, "D6, the module's block of the dials file: `log_dir`, `severity` and keys that nothing reads")
def test_d6(play: Callable[..., None]) -> None:
    play(d6_no_file, d6_no_block, d6_keys, d6_log_dir_not_ignored, d6_only_accepted, d6_refused)


# ---------------------------------------------------------------- D7: what the clone has counted


def head_relay(line: str, means: str) -> Seen:
    return Seen(Kind.RELAY, "cost-report.sh", (line,), means)


COUNTED_MEANS = (
    "These are the commits this clone has counted. The figures stay in the clone, never committed."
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
            f"CHANGE-COST: 1 commit(s) counted in this clone — tokens counted by ccusage {PIN}, cost at its"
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
            f"CHANGE-COST: 0 commit(s) counted in this clone — tokens counted by ccusage {PIN}, cost at its"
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
                " cost at its list price",
                f"{first[:12]}: not counted — the commit log names no session: made outside Claude Code",
                f"{second[:12]}: not counted — no line in the commit log: made before setup-commit-log.sh"
                " ran, by a"
                " tool that runs no git hook, or on a forge",
            ),
            "These commits of the branch the checkout stands on have no count, each with its reason.",
        ),
    )


@item(45, "D7, the module's report of this clone, and of the branch the checkout stands on")
def test_d7(play: Callable[..., None]) -> None:
    play(d7_no_logs, d7_counted, d7_none_counted, d7_branch)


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


@item(46, "D8, Claude Code's settings that switch the module's hooks off")
def test_d8(play: Callable[..., None]) -> None:
    play(d8_quiet, d8_hooks_off, d8_on_again, d8_switched_off, d8_unreadable)


# ---------------------------------------------------------------- D9: the behaviours the project means


def accepts_nothing(number: int | None, evidence: str, fix: str | None = None) -> Seen:
    what = "`const-change-cost.accepted`" + ("" if number is None else f", entry {number}")
    return Seen(
        Kind.FINDING, what, (evidence,), "It accepts nothing. A run reads it as if it were not there.", fix
    )


def d9_none(small: Small) -> None:
    small.dials(accepted=[])
    idle(small.look("D9"), "`accepted` holds no entry")


def d9_sound(small: Small) -> None:
    small.dials(accepted=[{"scenario": "CC-5", "seen": "NOT-LIST-PRICE", "reason": "we pay the list price"}])
    quiet(small.look("D9"), "1 entry")


def d9_faults(small: Small) -> None:
    small.dials(
        accepted=[
            {"scenario": "CC-3", "seen": "NO-LINES", "reason": "a"},
            {"scenario": "CC-1", "seen": "TRAILERS", "reason": "b"},
            {"scenario": "CC-1", "seen": "NO-LINES"},
            {"scenario": "CC-1", "seen": "NO-LINES", "reason": ""},
            {"scenario": "CC-2", "seen": "SILENT", "reason": "c"},
            {"scenario": "CC-2", "seen": "SILENT", "reason": "d"},
        ]
    )
    saw(
        small.look("D9"),
        accepts_nothing(
            1, "`scenario: CC-3`, and the module has the scenarios `CC-1`, `CC-2`, `CC-4`, `CC-5`"
        ),
        accepts_nothing(
            2,
            "`seen: TRAILERS`, and the wrong ends of CC-1 are `NO-LINES`, `HIDDEN`, `OTHER-FIGURES`,"
            " `NOT-MERGED`",
        ),
        accepts_nothing(
            3,
            "its keys are `scenario`, `seen`",
            "In `constitution.yaml`, give it the three keys `scenario`, `seen` and `reason`, and no other.",
        ),
        accepts_nothing(
            4, "`reason` holds no text", "In `constitution.yaml`, write in `reason` why the project means it."
        ),
        Seen(
            Kind.FINDING,
            "`const-change-cost.accepted`, entry 6",
            ("it names the end `SILENT` of CC-2, as entry 5 does",),
            "One reason alone is told: that of the first entry that has one.",
            "In `constitution.yaml`, keep one of the two.",
        ),
    )


def d9_no_list(small: Small) -> None:
    small.dials(accepted="all")
    saw(
        small.look("D9"),
        accepts_nothing(
            None,
            "it is no list",
            "In `constitution.yaml`, write it as a list, each entry with `scenario`, `seen` and `reason`.",
        ),
    )


@item(47, "D9, each entry of `accepted` names a wrong end of a scenario of the module")
def test_d9(play: Callable[..., None]) -> None:
    play(d9_none, d9_sound, d9_faults, d9_no_list)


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
    done = subprocess.run(
        ["sh", str(PLUGIN / "scripts" / "effect-report.sh"), "--since", "2026-01-01"],
        cwd=small.root,
        capture_output=True,
        text=True,
        check=False,
    )
    same(done.returncode, 0)
    assert done.stdout.startswith(
        "EFFECT: const-change-cost: 4 rule(s) over 0 session(s) since 2026-01-01"
    ), done


@item(
    58, "the effect report takes any value of `accepted`: a sound list, a list of faults and no list at all"
)
def test_effect_takes_accepted(play: Callable[..., None]) -> None:
    play(
        partial(effect_takes, value=[{"scenario": "CC-5", "seen": "NOT-LIST-PRICE", "reason": "list price"}]),
        partial(effect_takes, value=[{"scenario": "CC-9"}, 3]),
        partial(effect_takes, value="all of it"),
    )
