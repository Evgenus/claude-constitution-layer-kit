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

from constitution_layer_kit.diagnose import accepted, claude, copying, processes
from constitution_layer_kit.diagnose.dials import as_written
from constitution_layer_kit.diagnose.model import Check, CouldNotRun, Counted, NothingToLookAt, Seen
from constitution_layer_kit.diagnose.project import Project, plain_text
from constitution_layer_kit.dials import GATE_KEYS

from . import logs, messages, setup
from .diagnose_reads import (
    EFFECT,
    REPORT,
    SESSION_START,
    copy_with_logs,
    data_folder,
    first_lines,
    judged,
    lines_of,
    program,
    switched_off,
    switches,
    trunk,
    version,
)
from .diagnose_scenarios import SCENARIOS
from .git import is_older
from .model import COMMITS, COUNTS, FOLDER, PIN, STARTS

WITHOUT = "the module runs with its defaults"  # what it does in a project with no dials file
SHOWN = 12  # how many lines of the report D7 passes on
PROBE_NAME, PROBE_EMAIL = "diagnose", "diagnose@example.invalid"


# ---------------------------------------------------------------- what the module itself says


def d1(project: Project) -> Iterator[Seen]:
    """The lines `setup-commit-log.sh --check` prints in this clone, made by its own judge and texts."""
    missing, wrong = judged(project)
    lines = setup.check_lines(missing, wrong)
    if missing and len(missing) == 2:
        means = messages.d1_logs_nothing()
    elif missing or wrong:
        means = messages.d1_logs_part()
    else:
        means = messages.d1_stands()
    yield messages.d1_check(
        lines, means, messages.d1_fix(str(project.gate.plugin_root)) if missing or wrong else None
    )


def d2(project: Project) -> Counted:
    """The start hook, run in a copy with the clone's logs as a session's would run it: whether it logs the
    start, and whether it prints the line that the setup's judge asks for there. Then what it says in this
    clone: that line, and the one on a missing price or on prices that cannot be read."""
    event = {"hook_event_name": "SessionStart", "source": "startup", "transcript_path": ""}
    event |= {"session_id": PROBE_NAME, "cwd": str(copy_with_logs(project))}
    ran = project.script(SESSION_START, stdin=json.dumps(event))
    if ran.code != 0:
        yield messages.d2_start_breaks(ran.lines)
        return ""
    root = str(project.gate.plugin_root)
    log = plain_text(project.copy / ".git" / FOLDER / STARTS) or ""
    due = setup.start_lines(*setup.judge_hooks(project.copy), root)
    if set(due) - set(ran.lines) or f'"session":"{PROBE_NAME}"' not in log:
        yield messages.d2_does_less(f'"session":"{PROBE_NAME}"' in log, not set(due) - set(ran.lines))
        return ""
    said = setup.start_lines(*judged(project), root) + [line for line in ran.lines if line not in due]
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

    base = "" if processes.no_commit(copy, env) else git("rev-parse", "HEAD")
    git("commit", "-q", "--allow-empty", "--no-verify", "-m", "diagnose: one empty commit")
    commit = git("rev-parse", "HEAD")
    tree = git("rev-parse", "HEAD^{tree}")
    side = git("commit-tree", tree, *(("-p", base) if base else ()), "-m", "diagnose: the side of one merge")
    ways = ("--no-ff", "--no-edit", "--no-verify", "--allow-unrelated-histories")
    git("merge", "-q", *ways, "-m", "diagnose: one merge", side)
    merge = git("rev-parse", "HEAD")
    logged = {(line.sha, line.session, line.event) for line in logs.read_commits(copy / ".git" / FOLDER)[0]}
    left = [
        name
        for name, sha, event in (("commit", commit, "commit"), ("merge", merge, "merge"))
        if (sha, session, event) not in logged
    ]
    if left:
        yield messages.d3_not_logged(left, _causes(project))
    return messages.d3_looked_at()


def _causes(project: Project) -> list[str]:
    """What this run can name of why a hook logged nothing: an older git, a hook switched off, another program
    in the place of `python3`, or a `python3` that git does not find."""
    shown, found = version(project)
    causes = [messages.d3_old_git(shown)] if is_older(found) else []
    causes += [messages.d3_switched_off(held.key, held.file) for held in switched_off(project)]
    commands = {one.key: one.value.split()[0] for one in switches(project) if one.key.endswith(".command")}
    causes += [messages.d3_other_program(key, first) for key, first in commands.items() if first != "python3"]
    if program(project, "python3") is None:
        causes.append(messages.d3_no_python())
    return causes


def d4(project: Project) -> Iterator[Seen]:
    """The git a session finds first: one older than 2.54 runs no hook set in git's configuration, while
    `setup-commit-log.sh --check` still says that both hooks stand."""
    shown, found = version(project)
    if is_older(found):
        yield messages.d4_old_git(shown, program(project, "git") or "git", judged(project) == ([], []))


def d5(project: Project) -> Counted:
    """What the count needs and a session never hears of, since the count runs in a hook apart: Node on the
    `PATH` of a hook, and npm or the pinned ccusage in the data folder that the clone records."""
    node, npm = program(project, "node"), program(project, "npm")
    if node is None:
        yield messages.d5_no_node()
    data = data_folder(project)
    if data.wants_an_install and npm is None:
        yield messages.d5_no_npm(data.folder if data.stands else None)
    if not data.folder:
        yield messages.d5_no_record()
    elif not data.stands:
        yield messages.d5_record_gone(data.folder)
    elif data.ccusage is not None and data.ccusage != PIN:
        yield messages.d5_other_ccusage(data.ccusage, data.folder)
    return messages.d5_looked_at(data.ccusage if data.stands else None)


# ---------------------------------------------------------------- the dials


def d6(project: Project) -> Counted:
    """The two keys of the module's block that every namespace may hold: `log_dir` and `severity`. A key that
    nothing reads, and prices of another form, are refused by the count: D2 passes on what a session is told
    of that."""
    own = {key: value for key, value in as_written(project, without=WITHOUT).items() if key in GATE_KEYS}
    if not own:
        raise NothingToLookAt(messages.d6_neither_key())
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
    return messages.d6_looked_at(len(own))


# ---------------------------------------------------------------- what the clone has counted


def d7(project: Project) -> Counted:
    """The head line of the module's report over the whole clone, and over the branch the checkout stands on
    where that is no trunk: why its commits have no count, each reason once. A local trunk that is behind
    the remote's one does not say where the branch starts: the remote's one says it there."""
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
    base = _up_to_date(project, base)
    if not project.ask("rev-list", "--max-count=1", f"{base}..HEAD"):
        return messages.d7_looked_at(None)
    span = f"{base}..HEAD"
    ran = project.script(REPORT, span)
    if ran.code != 0:
        raise CouldNotRun(messages.d7_report_stops(ran.lines[0] if ran.lines else ""))
    shown = [line for line in ran.lines if not line.startswith("total, ")]
    left = [line for line in shown if ": not counted — " in line]
    if left:
        yield messages.d7_branch(first_lines([shown[0], *_told_once(left)], SHOWN), span)
    return messages.d7_looked_at(span)


def _up_to_date(project: Project, trunk: str) -> str:
    """The remote's `origin/<trunk>` where the local trunk is behind it: it holds commits that the local one
    lacks, and lacks none of its own. Else the local trunk, also where the two went apart."""
    tracked = f"origin/{trunk}"
    if not project.ask("rev-parse", "--verify", "--quiet", f"refs/remotes/{tracked}"):
        return trunk
    spans = (f"{trunk}..{tracked}", f"{tracked}..{trunk}")
    theirs, own = (project.ask("rev-list", "--max-count=1", span) for span in spans)
    return tracked if theirs and not own else trunk


def _told_once(lines: list[str]) -> list[str]:
    """The report's lines of commits with no count, those of one reason as one line."""
    reasons: dict[str, list[str]] = {}
    for line in lines:
        sha, _, reason = line.partition(": not counted — ")
        reasons.setdefault(reason, []).append(sha)
    return [messages.d7_not_counted(shas[0], len(shas) - 1, reason) for reason, shas in reasons.items()]


def _counted(head: list[str]) -> int | None:
    for line in head:
        if line.startswith("CHANGE-COST: "):
            first = line.removeprefix("CHANGE-COST: ").split(" ", 1)[0]
            return int(first) if first.isdigit() else None
    return None


# ---------------------------------------------------------------- Claude Code's own settings


def d8(project: Project) -> Iterator[Seen]:
    """Claude Code's settings that decide whether the module's hooks run: `disableAllHooks`, and the module
    switched off in `enabledPlugins`."""
    held = claude.Reader().settings(project)
    if (off := claude.hooks_off(held)) is not None:
        yield messages.d8_hooks_off(off)
    if (switch := claude.switched_off(held, project.gate.namespace)) is not None:
        yield messages.d8_switched_off(switch[1])


CHECKS = (
    Check("D1", "what the module's own check of the commit log says", d1),
    Check("D2", "what a session is told at its start", d2),
    Check("D3", "the commit log takes a commit and a merge", d3),
    Check("D4", "the git a session finds runs the hooks of the commit log", d4),
    Check("D5", "the count finds Node, and npm or the pinned ccusage", d5),
    Check("D6", "`log_dir` and `severity` do what they say", d6),
    Check("D7", "what the module's report says of this clone", d7),
    Check("D8", "Claude Code runs the module's hooks", d8),
    accepted.check("D9", SCENARIOS.scenarios, without=WITHOUT),
)
