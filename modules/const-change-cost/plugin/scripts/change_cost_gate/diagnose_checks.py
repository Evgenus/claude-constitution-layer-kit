"""The checks of the module's setup, D1 to D9: settings that the module takes and that do not do what they
say, and facts of the project that the module's rules meet. They call no model and know no other module.
What the module's own check, start hook and report say is passed on first; a check of its own looks only at
what they leave unsaid: a commit log that looks right and logs nothing, a tool a count needs, and keys that
nothing reads."""

from __future__ import annotations

import datetime
import json
import uuid
from collections.abc import Iterator
from pathlib import Path

from constitution_layer_kit.diagnose import copying, processes
from constitution_layer_kit.diagnose.model import Check, CouldNotRun, Counted, NothingToLookAt, Seen
from constitution_layer_kit.diagnose.project import Project, plain_text

from . import diagnose_accepted, messages
from .diagnose_platform import settings as platform_settings
from .diagnose_reads import (
    EFFECT,
    REPORT,
    SESSION_START,
    as_written,
    copy_with_logs,
    data_folder,
    first_lines,
    judged,
    lines_of,
    pinned,
    program,
    switched_off,
    switches,
    trunk,
    version,
)
from .diagnose_scenarios import SCENARIOS
from .model import ACCEPTED, COMMITS, COUNTS, FOLDER, GIT_MINIMUM

KNOWN = ("severity", "log_dir", ACCEPTED)  # what a block of a namespace may hold that something reads
SHOWN = 12  # how many lines of the report D7 passes on
PROBE_NAME, PROBE_EMAIL = "diagnose", "diagnose@example.invalid"


# ---------------------------------------------------------------- what the module itself says


def d1(project: Project) -> Iterator[Seen]:
    """The lines `setup-commit-log.sh --check` prints in this clone, made by its own judge and texts."""
    missing, wrong = judged(project)
    lines = []
    if wrong:
        if missing:
            lines.append(messages.j19_check(missing))
        lines.append(messages.j19_wrong(wrong))
    else:
        lines.append(messages.j19_check(missing))
    if missing and len(missing) == 2:
        means = messages.d1_logs_nothing()
    elif missing or wrong:
        means = messages.d1_logs_part()
    else:
        means = messages.d1_stands()
    yield messages.d1_check(lines, means, messages.d1_fix() if missing or wrong else None)


def d2(project: Project) -> Counted:
    """The start hook, run in a copy as a session's would run it; the line it prints in this clone."""
    event = {"hook_event_name": "SessionStart", "source": "startup", "transcript_path": "", "cwd": ""}
    event |= {"session_id": "diagnose", "cwd": str(project.copy)}
    ran = project.script(SESSION_START, stdin=json.dumps(event))
    if ran.code != 0:
        yield messages.d2_start_breaks(ran.lines)
        return messages.d2_looked_at(False)
    missing, wrong = judged(project)
    root = str(project.gate.plugin_root)
    said = [
        *([messages.j1_start_line(missing, root)] if missing else []),
        *([messages.j1_wrong_line(wrong, root)] if wrong else []),
    ]
    if said:
        yield messages.d2_start_line(said)
    return messages.d2_looked_at(bool(said))


# ---------------------------------------------------------------- whether the commit log takes a commit


def d3(project: Project) -> Counted:
    """One empty commit and one merge in a copy of its own, with the hooks of the commit log as this clone
    reads them and no other hook: whether each is logged with the session that made it."""
    missing, wrong = judged(project)
    if missing or wrong:
        raise NothingToLookAt(messages.d3_not_set())
    copy = copying.make_copy(project)
    settings = copy.parent / "hooks.gitconfig"
    settings.touch()
    for held in switches(project):
        if held.scope in ("system", "global", "local", "worktree"):
            processes.git(
                copy.parent, project.env, "config", "--file", str(settings), "--add", held.key, held.value
            )
    session = f"diagnose-{uuid.uuid4()}"
    env = {
        **processes.as_a_session(project.env),
        "GIT_CONFIG_GLOBAL": str(settings),
        "GIT_CONFIG_NOSYSTEM": "1",
        "CLAUDE_CODE_SESSION_ID": session,
    }
    who = ("-c", f"user.name={PROBE_NAME}", "-c", f"user.email={PROBE_EMAIL}", "-c", "commit.gpgSign=false")

    def git(*args: str) -> str:
        return processes.git(copy, env, *who, *args).strip()

    base = git("rev-parse", "--verify", "--quiet", "HEAD") if _has_head(copy, env) else ""
    git("commit", "-q", "--allow-empty", "--no-verify", "-m", "diagnose: one empty commit")
    commit = git("rev-parse", "HEAD")
    tree = git("rev-parse", "HEAD^{tree}")
    side = git("commit-tree", tree, *(("-p", base) if base else ()), "-m", "diagnose: the side of one merge")
    git(
        "merge",
        "-q",
        "--no-ff",
        "--no-edit",
        "--no-verify",
        "--allow-unrelated-histories",
        "-m",
        "diagnose: one merge",
        side,
    )
    merge = git("rev-parse", "HEAD")
    logged = _logged(copy / ".git" / FOLDER / COMMITS)
    left = [
        name
        for name, sha, event in (("commit", commit, "commit"), ("merge", merge, "merge"))
        if (sha, session, event) not in logged
    ]
    if left:
        yield messages.d3_not_logged(left, _causes(project))
    return messages.d3_looked_at()


def _has_head(copy: Path, env: dict[str, str]) -> bool:
    try:
        processes.git(copy, env, "rev-parse", "--verify", "--quiet", "HEAD")
    except CouldNotRun:
        return False
    return True


def _logged(path: Path) -> set[tuple[str, str, str]]:
    """The commit log of the probe's copy, as (SHA, session, event) of each line it can read."""
    found = set()
    for line in (plain_text(path) or "").splitlines():
        try:
            held = json.loads(line)
        except ValueError:
            continue
        if isinstance(held, dict):
            found.add((str(held.get("sha")), str(held.get("session")), str(held.get("event"))))
    return found


def _causes(project: Project) -> list[str]:
    """What this run can name of why a hook logged nothing: an older git, a hook switched off, a `python3`
    that git does not find, or a full path of a program in its place."""
    shown, found = version(project)
    causes = [messages.d3_old_git(shown)] if found is None or found < GIT_MINIMUM else []
    causes += [messages.d3_switched_off(held.key, held.file) for held in switched_off(project)]
    if program(project, "python3") is None:
        causes.append(messages.d3_no_python())
    return causes


def d4(project: Project) -> Iterator[Seen]:
    """The git a session finds first: one older than 2.54 runs no hook set in git's configuration, while
    `setup-commit-log.sh --check` still says that both hooks stand."""
    shown, found = version(project)
    if found is None or found < GIT_MINIMUM:
        yield messages.d4_old_git(shown, program(project, "git") or "git")


def d5(project: Project) -> Counted:
    """What the count needs and a session never hears of, since the count runs in a hook apart: Node on the
    `PATH` of a hook, and npm or the pinned ccusage in the data folder that the clone records."""
    data = data_folder(project)
    node, npm = program(project, "node"), program(project, "npm")
    if node is None:
        yield messages.d5_no_node()
    if not pinned(data) and npm is None:
        yield messages.d5_no_npm(data.folder if data.stands else None)
    if not data.folder:
        yield messages.d5_no_record()
    elif not data.stands:
        yield messages.d5_record_gone(data.folder)
    elif data.ccusage is not None and not pinned(data):
        yield messages.d5_other_ccusage(data.ccusage, data.folder)
    return messages.d5_looked_at(data.ccusage if data.stands else None)


# ---------------------------------------------------------------- the dials


def d6(project: Project) -> Counted:
    """The module's block of the dials file. The module has one dial, `accepted`; `severity` and `log_dir`
    are every namespace's. Any other key is read by nothing."""
    own = as_written(project)
    if not own:
        raise NothingToLookAt(messages.d6_no_block())
    if "log_dir" in own:
        ran = project.script(EFFECT, "--since", datetime.date.today().isoformat())
        stops = ran.code == 1 and any("log_dir" in line for line in ran.lines)
        yield (
            messages.d6_log_dir_stops(own["log_dir"], ran.lines)
            if stops
            else messages.d6_log_dir(own["log_dir"])
        )
    if "severity" in own:
        yield messages.d6_severity(own["severity"])
    for key in own:
        if key not in KNOWN:
            yield messages.d6_read_by_nothing(str(key))
    return messages.d6_looked_at(len(own))


# ---------------------------------------------------------------- what the clone has counted


def d7(project: Project) -> Counted:
    """The head line of the module's report over the whole clone, and over the branch the checkout stands on
    where that is no trunk: each commit there that has no count, with its reason."""
    if not any(lines_of(project, name) for name in (COMMITS, COUNTS)):
        raise NothingToLookAt(messages.d7_no_logs(str(project.root)))
    copy_with_logs(project)
    ran = project.script(REPORT)
    if ran.code != 0:
        raise CouldNotRun(messages.d7_report_stops(ran.lines[0] if ran.lines else ""))
    head = [line for line in ran.lines if line.startswith(("CHANGE-COST:", "note: "))]
    yield messages.d7_report(head, messages.d7_counted(_counted(head)))
    base = trunk(project)
    branch = project.ask("symbolic-ref", "--quiet", "HEAD").removeprefix("refs/heads/")
    if base is None or not branch or branch == base:
        return messages.d7_looked_at(None)
    if not project.ask("rev-list", "--max-count=1", f"{base}..HEAD"):
        return messages.d7_looked_at(None)
    span = f"{base}..HEAD"
    ran = project.script(REPORT, span)
    if ran.code != 0:
        raise CouldNotRun(messages.d7_report_stops(ran.lines[0] if ran.lines else ""))
    shown = [line for line in ran.lines if not line.startswith("total, ")]
    left = [line for line in shown if ": not counted — " in line]
    if left:
        yield messages.d7_branch(first_lines([shown[0], *left], SHOWN), span)
    return messages.d7_looked_at(span)


def _counted(head: list[str]) -> int | None:
    for line in head:
        if line.startswith("CHANGE-COST: "):
            first = line.removeprefix("CHANGE-COST: ").split(" ", 1)[0]
            return int(first) if first.isdigit() else None
    return None


# ---------------------------------------------------------------- Claude Code's own settings


def d8(project: Project) -> Iterator[Seen]:
    """Claude Code's settings that decide whether the module's hooks run: `disableAllHooks`, and the module
    switched off in `enabledPlugins`. The strongest file that says it decides."""
    held = platform_settings(project)
    said = [one for one in held if one.hooks_off is not None]
    if said and said[-1].hooks_off:
        yield messages.d8_hooks_off(said[-1].name)
    own: dict[str, tuple[bool, str]] = {}
    for one in held:
        for plugin, on in one.plugins.items():
            if plugin.partition("@")[0] == project.gate.namespace:
                own[plugin] = on, one.name
    if own and not any(on for on, _ in own.values()):
        yield messages.d8_switched_off([name for _, name in own.values()][-1])


# ---------------------------------------------------------------- the behaviours the project means


def d9(project: Project) -> Counted:
    value = diagnose_accepted.held(as_written(project))
    if value is None:
        raise NothingToLookAt(messages.d9_no_entry())
    for found in diagnose_accepted.read(value, SCENARIOS.scenarios):
        if isinstance(found, Seen):
            yield found
    return messages.d9_looked_at(len(value) if isinstance(value, list) else 1)


CHECKS = (
    Check("D1", "what the module's own check of the commit log says", d1),
    Check("D2", "what a session is told at its start", d2),
    Check("D3", "the commit log takes a commit and a merge", d3),
    Check("D4", "the git a session finds runs the hooks of the commit log", d4),
    Check("D5", "the count finds Node, and npm or the pinned ccusage", d5),
    Check("D6", "each key of the module's block is read", d6),
    Check("D7", "what the module's report says of this clone", d7),
    Check("D8", "Claude Code runs the module's hooks", d8),
    Check("D9", "each entry of `accepted` names a wrong end of a scenario", d9),
)
