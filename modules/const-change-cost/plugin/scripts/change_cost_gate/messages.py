"""The texts of this module's own lines, notes and configuration failures, as functions with typed
parameters, each under the key of the module's message table; the texts every gate shares live in the
shared package's messages module.

A failure is one self-sufficient line, what failed and the exact fix, followed by the entry's closing line.
A fix of J6 closes with the clause of the entry's identity, if it has one: the count's is `until then no
commit is counted`. Every value taken from git, a transcript, ccusage, npm, the command line or the
environment goes through a shared helper: a path, a SHA and a session's id are shown whole and escaped, a
tool's first line is cut at 80 characters and escaped. The exports cut a model's name by `last_part`.
"""

from __future__ import annotations

import re
from collections.abc import Sequence

from constitution_layer_kit import identity
from constitution_layer_kit.diagnose.model import Kind, Seen
from constitution_layer_kit.messages import echoed, escaped
from constitution_layer_kit.model import Broken

from .model import (
    CCUSAGE_SECONDS,
    GH_SECONDS,
    HOOK_COMMIT,
    HOOK_MERGE,
    INSTALL_LOCK_SECONDS,
    LOCK_SECONDS,
    MARK_CLOSE,
    MARK_OPEN,
    NOTES_REF,
    NPM_SECONDS,
    PIN,
    SHA_SHOWN,
    Figures,
    Key,
    NotCounted,
    Reason,
)


def _ns() -> str:
    return identity.current().namespace


SETUP_GATE = "setup-commit-log"
REPORT_GATE = "cost-report"


def _until() -> str:
    """The closing clause of a failure's fix: the entry's own, and none for the setup and the report, whose
    clause closes the shared C2 alone."""
    current = identity.current()
    if current.gate in (SETUP_GATE, REPORT_GATE):
        return ""
    return f" — {current.until_installed}" if current.until_installed else ""


def _fail(key: Key, what: str, fix: str) -> Broken:
    return Broken(key, what, fix + _until())


def sha12(sha: str) -> str:
    return escaped(sha[:SHA_SHOWN])


def _seconds(seconds: float) -> str:
    return f"{seconds:g}"


# ---------------------------------------------------------------- the lines of the count


def j3_counted(counted: int, before: int, waiting: int, uncountable: int) -> str:
    return (
        f"COUNTED: {counted} commit(s) counted now, {before} counted before, {waiting} waiting for a later"
        f" record, {uncountable} that cannot be counted — cost-report.sh shows them"
    )


def j4_not_counted() -> str:
    return "BROKEN: the count could not run — no commit was counted"


# ---------------------------------------------------------------- the notes


def j5_1_unreadable_line(file: str, number: int, detail: str) -> str:
    return f"note: a log line cannot be read and is left out: {escaped(file)} line {number}: {echoed(detail)}"


def j5_2_lock_held() -> str:
    return (
        f"note: another count kept the lock on the file of counts for {_seconds(LOCK_SECONDS)} s — this pass"
        " counts nothing, and the next pass counts what is left"
    )


def j5_3_installed(data: str) -> str:
    return f"note: the pinned ccusage {PIN} was installed into {escaped(data)}"


def j5_4_install_lock_held(data: str) -> str:
    return (
        f"note: another pass kept the lock on the folder {escaped(data)} for"
        f" {_seconds(INSTALL_LOCK_SECONDS)} s while it installed or ran ccusage — this pass counts nothing,"
        " and the next pass counts what is left"
    )


# ---------------------------------------------------------------- why a log line cannot be read


def detail_not_json() -> str:
    return "it is not JSON"


def detail_not_an_object() -> str:
    return "it is not a JSON object"


def detail_field(name: str) -> str:
    return f"the field {name} is missing or has the wrong type"


# ---------------------------------------------------------------- configuration failures


def j6_1_no_node() -> Broken:
    return _fail(
        Key.J6_1,
        f"{_ns()} needs node on PATH, which runs ccusage",
        "install Node.js (https://nodejs.org/en/download)",
    )


def j6_2_no_npm(data: str) -> Broken:
    return _fail(
        Key.J6_2,
        f"{_ns()} needs npm on PATH to install the pinned ccusage into {escaped(data)}",
        "install Node.js, which brings npm (https://nodejs.org/en/download), then start a session again",
    )


def j6_3_no_data_folder() -> Broken:
    """The count installs ccusage into the plugin's data folder only, and this run knows none."""
    return _fail(
        Key.J6_3,
        f"{_ns()} needs ccusage {PIN}, which its package-lock.json pins and the count installs into the"
        " plugin's data folder; it found no data folder, since CLAUDE_PLUGIN_DATA is not set here and the"
        " clone records none that stands",
        "start a Claude Code session in this project and run count-costs.sh --all again, which then finds"
        " the folder the session records",
    )


def j6_4_other_version(found: str, where: str) -> Broken:
    """The install ran and left another version: the plugin's own lockfile does not pin ccusage."""
    return _fail(
        Key.J6_4,
        f"{_ns()} needs ccusage {PIN} and found {echoed(found)} under {escaped(where)}, after installing from"
        " the plugin's ccusage/package-lock.json",
        "that lockfile is broken; reinstall the plugin",
    )


def detail_npm_line(line: str) -> str:
    return echoed(line)


def detail_npm_silent() -> str:
    return f"no answer in {_seconds(NPM_SECONDS)} s"


def j6_5_npm_failed(data: str, detail: str) -> Broken:
    return _fail(
        Key.J6_5,
        f"npm could not install the pinned ccusage into {escaped(data)}: {detail}",
        "repair what npm names — the network, the registry, the folder's rights — then start a session again",
    )


def j6_5_nothing_installed(data: str) -> Broken:
    """npm ran, exit 0, and the folder holds no ccusage: npm named nothing, so the plugin itself is broken."""
    return _fail(
        Key.J6_5,
        f"npm could not install the pinned ccusage into {escaped(data)}: it finished and left no ccusage"
        f" {PIN} in the folder",
        "the plugin's ccusage/package-lock.json is broken; reinstall the plugin",
    )


def detail_ccusage_exit(code: int, line: str) -> str:
    return f"exit {code}: {echoed(line)}"


def detail_ccusage_silent() -> str:
    return f"no answer in {_seconds(CCUSAGE_SECONDS)} s"


def detail_ccusage_output(detail: str) -> str:
    return f"output that is no session report: {echoed(detail)}"


def j6_6_no_count(session: str, detail: str, launcher: str) -> Broken:
    return _fail(
        Key.J6_6,
        f"ccusage gave no count for session {escaped(session)}: {detail}",
        "this is a defect of the count or of the installed ccusage, not of the repository; run"
        f" {escaped(launcher)} --version and report both to whoever maintains the plugin",
    )


def j6_7_no_repository(directory: str) -> Broken:
    return _fail(
        Key.J6_7,
        f"{escaped(directory)} is not inside a git repository",
        "run it inside the clone whose commits it counts",
    )


def j6_8_no_session() -> Broken:
    return _fail(
        Key.J6_8,
        "--session needs CLAUDE_CODE_SESSION_ID, which Claude Code sets in its hooks and its shell tool, or a"
        " hook event's session_id on stdin",
        "run it in a Claude Code session, or run count-costs.sh --all",
    )


def j6_9_no_folder(session: str, error: str) -> Broken:
    return _fail(
        Key.J6_9,
        f"the throwaway folder for session {escaped(session)} could not be made: {escaped(error)}",
        "free or repair the system's temporary directory, which TMPDIR names, then count again",
    )


COUNT_USAGE = "count-costs.sh --all | --session"
SETUP_USAGE = "setup-commit-log.sh [--remove | --check]"
REPORT_USAGE = "cost-report.sh [<range>] | --trailer <range> | --pr <range> | --notes <range>"
START_USAGE = "session-start.sh with no argument and one SessionStart event on its standard input"


def j6_10_old_git(version: str) -> Broken:
    return _fail(
        Key.J6_10,
        f"{_ns()} needs git 2.54 or newer, which runs hooks set in its configuration, and found"
        f" {echoed(version)}",
        "install a newer git (https://git-scm.com/downloads), then run setup-commit-log.sh again",
    )


def j6_11_misinvocation(detail: str, usage: str) -> Broken:
    return _fail(Key.J6_11, f"misinvocation: {echoed(detail)}", f"run it as {usage}")


def j6_12_bad_range(range_text: str, root: str, detail: str) -> Broken:
    return _fail(
        Key.J6_12,
        f"git cannot read the range {escaped(range_text)} in {escaped(root)}: {echoed(detail)}",
        "name commits this clone has, such as main..HEAD; a shallow clone may need git fetch --unshallow",
    )


def detail_gh_silent() -> str:
    return f"no answer in {_seconds(GH_SECONDS)} s"


def detail_gh_answer() -> str:
    return "its answer is no pull request with a number"


def j6_13_gh_failed(number: int, detail: str) -> Broken:
    return _fail(
        Key.J6_13,
        f"gh could not write the description of pull request #{number}: {echoed(detail)}",
        "repair what gh names, such as its login, or paste the block printed above into the description",
    )


def j6_14_no_note(sha: str, detail: str) -> Broken:
    return _fail(
        Key.J6_14,
        f"git could not write the note on {sha12(sha)}: {echoed(detail)}",
        "repair what git names, then run cost-report.sh --notes again; the notes already written stand",
    )


def j6_15_no_write(key: str, config: str, detail: str) -> Broken:
    return _fail(
        Key.J6_15,
        f"git could not write {escaped(key)} into {escaped(config)}: {echoed(detail)}",
        "repair what git names, such as the file's rights, then run setup-commit-log.sh --check",
    )


def j6_16_no_install_lock(data: str, detail: str) -> Broken:
    return _fail(
        Key.J6_16,
        f"{_ns()} could not take the lock of the folder {escaped(data)}, which every ccusage run of the count"
        f" holds: {echoed(detail)}",
        "make that folder and its install.lock writable by this user, or delete the folder so that a session"
        " makes it again",
    )


# ---------------------------------------------------------------- the start hook and the setup


def detail_event_field(name: str) -> str:
    return f"a SessionStart event must carry a string {name}"


def j1_start_line(keys: Sequence[str], root: str) -> str:
    opening = (
        "this clone logs no commit, so none of its commits is counted"
        if len(keys) > 1
        else "this clone may leave commits unlogged, so they may get no count"
    )
    return (
        f"{_ns()} (advisory): {opening} — git's"
        f" configuration lacks {' and '.join(keys)}. Load the skill {_ns()}:share-costs, tell the person,"
        f' and run sh "{escaped(root)}/scripts/setup-commit-log.sh" only when they ask.'
    )


def _wrong_keys(wrong: Sequence[tuple[str, str | None]]) -> str:
    """The keys set otherwise than the setup sets them, each with the file of its last value."""
    return " and ".join(
        f"{key} in {escaped(file) if file is not None else 'the environment'}" for key, file in wrong
    )


def j1_wrong_line(wrong: Sequence[tuple[str, str | None]], root: str) -> str:
    return (
        f"{_ns()} (advisory): this clone may leave commits unlogged, so they may get no count — git's"
        f" configuration sets {_wrong_keys(wrong)} otherwise than setup-commit-log.sh does. Load"
        f" the skill {_ns()}:share-costs, tell the person, and run"
        f' sh "{escaped(root)}/scripts/setup-commit-log.sh" only when they ask.'
    )


def j2_not_logged() -> str:
    return f"BROKEN: {_ns()} could not log this session's start — its commits will get no count"


def j8_setup_broken() -> str:
    return "BROKEN: the setup could not run — setup-commit-log.sh --check shows what stands"


def j17_set(config: str) -> str:
    return (
        f"SET: {HOOK_COMMIT} on post-commit and {HOOK_MERGE} on post-merge written into {escaped(config)}"
        " — each commit git runs them for is logged from now on"
    )


def j18_removed(config: str, folder: str) -> str:
    return (
        f"REMOVED: {HOOK_COMMIT} and {HOOK_MERGE} removed from {escaped(config)} — the logs and the counts"
        f" stay in {escaped(folder)}"
    )


def j18_note(key: str, file: str | None) -> str:
    """A key that `--remove` left, because git reads it from a place the command does not edit."""
    if file is None:
        return (
            f"note: {key} is still set by a variable of this shell's environment, such as GIT_CONFIG_COUNT,"
            " and git reads it there — unset that variable"
        )
    return (
        f"note: {key} is still set in {escaped(file)}, which --remove does not edit, and git reads it there"
        " — to take it out for every repository that reads that file, run"
        f' git config --file "{escaped(file)}" --remove-section {key}'
    )


def j19_check(missing: Sequence[str]) -> str:
    if not missing:
        return "CHECK: both hooks of the commit log stand in git's configuration"
    return f"CHECK: git's configuration lacks {' and '.join(missing)} — setup-commit-log.sh writes them"


def j19_wrong(wrong: Sequence[tuple[str, str | None]]) -> str:
    return (
        f"CHECK: git's configuration sets {_wrong_keys(wrong)} otherwise than setup-commit-log.sh does, so a"
        " commit may go unlogged — run setup-commit-log.sh, and where this line still comes after that, take"
        " the key out of the place it names"
    )


# ---------------------------------------------------------------- a commit that has no kept line (J11)


def j11_1_no_log() -> str:
    return (
        "no line in the commit log: made before setup-commit-log.sh ran, by a tool that runs no git hook,"
        " or on a forge"
    )


def j11_2_no_session() -> str:
    return "the commit log names no session: made outside Claude Code"


_NO_START = (
    "has no start in the start log, or the commit was made before the session's first logged start: it"
    " started before the plugin was enabled, or in another folder"
)


def j11_3_no_start(session: str) -> str:
    return f"session {escaped(session)} {_NO_START}"


def j11_4_waiting() -> str:
    return (
        "its window may not be complete, or no pass has counted it yet; run count-costs.sh --all, which"
        " counts it or names what stops it"
    )


def j11_5_no_transcript(session: str, path: str) -> str:
    if not path:  # a SessionStart event may leave transcript_path out; the shared reader takes it as optional
        return (
            f"no transcript of session {escaped(session)} can be read: its start event carried no transcript"
            " path"
        )
    return (
        f"no transcript of session {escaped(session)} stands at {escaped(path)}: swept by Claude Code's"
        " cleanup, never kept, or moved: the session's next start or turn end in this clone logs its new"
        " place"
    )


def j11_reason(not_counted: NotCounted) -> str:
    match not_counted.reason:
        case Reason.NO_LOG:
            return j11_1_no_log()
        case Reason.NO_SESSION:
            return j11_2_no_session()
        case Reason.NO_START:
            return j11_3_no_start(not_counted.session)
        case Reason.WAITING:
            return j11_4_waiting()
        case Reason.NO_TRANSCRIPT:
            return j11_5_no_transcript(not_counted.session, not_counted.path)


def j11_not_counted(not_counted: NotCounted) -> str:
    return f"{sha12(not_counted.sha)}: not counted — {j11_reason(not_counted)}"


# ---------------------------------------------------------------- the report and its exports (J7, J9 to J16)


def j7_report_broken() -> str:
    return "BROKEN: the report could not run — nothing was shown or written"


def _money(figures: Figures) -> str:
    """The cost with two decimals; a lower bound, said so, where a model has no price."""
    shown = f"${figures.cost:.2f}"
    return f"at least {shown}" if figures.unpriced else shown


def _models(figures: Figures) -> str:
    return ", ".join(f"{escaped(held.model)} {held.tokens:,}" for held in figures.models) or "none"


def _unpriced(figures: Figures) -> str:
    return ", ".join(escaped(name) for name in figures.unpriced) or "none"


def last_part(name: str) -> str:
    """A model's name as the exports show it: what follows its last `/` or `\\`, those at its end left out
    first, and the name itself where nothing is left. A local model server can name a model by a path of the
    person's machine, and a relative path cannot be told from `provider/model`, so every name is cut."""
    return re.split(r"[/\\]", name.rstrip("/\\"))[-1] or name


def figures(shown: Figures) -> str:
    """The figures of a line: the same for a commit, a range's total, a trailer, a row and a note."""
    return (
        f"input {shown.input:,}, output {shown.output:,}, cache write {shown.cache_write:,}, cache read"
        f" {shown.cache_read:,}, total {shown.total:,} tokens; {_money(shown)} at list price;"
        f" {shown.replies:,} replies; models: {_models(shown)}; compactions: {shown.compactions:,};"
        f" unpriced: {_unpriced(shown)}"
    )


def _counted_by(versions: Sequence[str]) -> str:
    named = ", ".join(escaped(version) for version in versions)
    return f"tokens counted by ccusage {named}, cost at its list price"


def j9_head(shown: int, counted: int, range_text: str, versions: Sequence[str]) -> str:
    return (
        f"CHANGE-COST: {shown} commit(s) of {escaped(range_text)}, {counted} counted,"
        f" {shown - counted} not counted — {_counted_by(versions)}"
    )


def j9_head_all(counted: int, versions: Sequence[str]) -> str:
    return f"CHANGE-COST: {counted} commit(s) counted in this clone — {_counted_by(versions)}"


def j10_counted(sha: str, shown: Figures) -> str:
    return f"{sha12(sha)}: {figures(shown)}"


def j12_total(counted: int, shown: Figures) -> str:
    return f"total, {counted} counted commit(s): {figures(shown)}"


def j13_commit(sha: str, shown: Figures) -> str:
    return f"Change-Cost-Commit: {sha12(sha)} {figures(shown)}"


def j13_total(counted: int, shown: int, total: Figures) -> str:
    return f"Change-Cost: {counted} of {shown} commit(s) counted; {figures(total)}"


_HEADER = (
    "commit",
    "input",
    "output",
    "cache write",
    "cache read",
    "total",
    "cost",
    "replies",
    "models",
    "compactions",
    "unpriced",
)


def _row(cells: Sequence[str]) -> str:
    return "| " + " | ".join(cell.replace("|", "\\|") for cell in cells) + " |"


def _cells(label: str, shown: Figures) -> list[str]:
    return [
        label,
        f"{shown.input:,}",
        f"{shown.output:,}",
        f"{shown.cache_write:,}",
        f"{shown.cache_read:,}",
        f"{shown.total:,}",
        _money(shown),
        f"{shown.replies:,}",
        _models(shown),
        f"{shown.compactions:,}",
        _unpriced(shown),
    ]


def j14_reason(reason: Reason, path_logged: bool) -> str:
    """Why a commit has no count, in the block's words. A pull request can be public, so this function is
    handed neither the session's id nor the path, and no text here may name one."""
    match reason:
        case Reason.NO_LOG:
            return j11_1_no_log()
        case Reason.NO_SESSION:
            return j11_2_no_session()
        case Reason.NO_START:
            return f"its session {_NO_START}"
        case Reason.WAITING:
            return j11_4_waiting()
        case Reason.NO_TRANSCRIPT:
            if path_logged:
                return (
                    "no transcript of its session was found: swept by Claude Code's cleanup, never kept, or"
                    " moved"
                )
            return (
                "no transcript of its session was found: the session's first logged start carried no"
                " transcript path"
            )


def j14_not_counted(not_counted: NotCounted) -> str:
    reason = j14_reason(not_counted.reason, bool(not_counted.path))
    return f"- {sha12(not_counted.sha)}: not counted — {reason}"


def j14_block(
    rows: Sequence[tuple[str, Figures]],
    total: Figures,
    shown: int,
    not_counted: Sequence[NotCounted],
    versions: Sequence[str],
) -> str:
    lines = [
        MARK_OPEN,
        f"**Change cost** — {_counted_by(versions)}",
        "",
        _row(_HEADER),
        "|" + "---|" * len(_HEADER),
        *(_row(_cells(f"`{sha12(sha)}`", held)) for sha, held in rows),
        _row(_cells(f"total, {len(rows)} of {shown}", total)),
    ]
    if not_counted:
        lines += ["", *(j14_not_counted(held) for held in not_counted)]
    lines.append(MARK_CLOSE)
    return "\n".join(lines)


def j15_1_written(number: int) -> str:
    return f"PR: the block was written into the description of pull request #{number} through gh"


_PASTE = "the block above is printed for a person to paste"


def j15_2_no_gh() -> str:
    return f"note: gh is not on PATH — {_PASTE}"


def j15_3_gh_failed(head: str, detail: str) -> str:
    return f"note: gh failed when asked for the pull request of {escaped(head)}: {echoed(detail)} — {_PASTE}"


def j15_4_no_pull_request(head: str) -> str:
    return f"note: gh found no pull request of {escaped(head)} — {_PASTE}"


def j16_notes(counted: int) -> str:
    return (
        f"NOTES: {counted} note(s) written under {NOTES_REF} — nothing is pushed; push them with git push"
        f" <remote> {NOTES_REF}"
    )


# ---------------------------------------------------------------- the checks of the module's setup
# What a check saw, under the check's key; D0 is what several checks say. Not red and never a verdict: the
# kind, the setting, the lines that show it, what it means in the project, and one fix or none. A fix names
# the file it is made in.

SHOWN_ITEMS = 5  # how many keys or entries such a text lists


def _dials() -> str:
    return identity.dials_file()


def d0_no_dials() -> str:
    return f"there is no `{_dials()}`, and the module needs none"


def d0_refused(line: str) -> str:
    return f"the effect report, the one entry that reads `{_dials()}`, refuses it: {escaped(line)}"


def d0_more(number: int) -> str:
    return f"… and {number} more"


def d0_users_settings() -> str:
    return "the user's settings.json"


def d0_not_json(name: str, error: str) -> str:
    return f"{escaped(name)} cannot be read: {escaped(error)}"


def d0_no_object(name: str) -> str:
    return f"{escaped(name)} holds no JSON object"


def d0_other_form(name: str, key: str) -> str:
    return f"{escaped(name)} holds a `{echoed(key)}` of another form than Claude Code's"


def d0_managed() -> str:
    return "Managed settings stand on this machine. They are not read, and they can switch hooks off."


def d1_check(lines: Sequence[str], means: str, fix: str | None) -> Seen:
    """The module's own lines, word for word, as its check prints them in this clone over git's files."""
    return Seen(Kind.RELAY, "setup-commit-log.sh --check", tuple(lines), means, fix)


def d1_stands() -> str:
    return "Both hooks stand as the setup writes them. D3 shows whether git runs them."


def d1_logs_nothing() -> str:
    return (
        "No commit of this clone is logged, so none gets a count. Those made until the setup runs are lost."
    )


def d1_logs_part() -> str:
    return "Some commits of this clone may go unlogged, and an unlogged commit never gets a count."


def d1_fix() -> str:
    return (
        'Run sh "<plugin root>/scripts/setup-commit-log.sh" in this clone. It writes both hooks into the'
        " clone's own git configuration, the file `config` of its git common directory, which its line SET"
        " names. Where the line still comes after that, take the key out of the file it names."
    )


def d2_start_line(lines: Sequence[str]) -> Seen:
    return Seen(
        Kind.RELAY,
        "the hook at session start, session-start.sh",
        tuple(lines),
        "Each session in this clone is told this at its start.",
    )


def d2_start_breaks(lines: Sequence[str]) -> Seen:
    return Seen(
        Kind.FINDING,
        "the hook at session start, session-start.sh",
        tuple(lines) or ("it printed nothing",),
        "The hook fails at the start of every session. No start is logged, so no commit gets a count.",
    )


def d2_looked_at(printed: bool) -> str:
    return "the line it prints" if printed else "it logs the start and prints nothing while both hooks stand"


def d3_not_set() -> str:
    return "a hook of the commit log is missing or set otherwise; D1 says which"


def d3_not_logged(left: Sequence[str], causes: Sequence[str]) -> Seen:
    made = " and ".join(f"one {name}" for name in left)
    evidence = (
        f"{made} in a copy of this clone, with its hooks of the commit log: no line in the commit log",
    )
    return Seen(
        Kind.FINDING,
        f"{HOOK_COMMIT} and {HOOK_MERGE}",
        (*evidence, *causes),
        _unlogged(left),
        None,
    )


def _unlogged(left: Sequence[str]) -> str:
    """What the commit log leaves out, by what this run saw it leave out."""
    head = "The setup looks right, and setup-commit-log.sh --check says both hooks stand"
    if list(left) == ["merge"]:
        return f"{head}, but git logs no merge commit here. So no merge commit of this clone gets a count."
    if list(left) == ["commit"]:
        return f"{head}, but git logs no commit here, merges aside. So those commits get no count."
    return f"{head}, but git logs nothing here. So no commit of this clone gets a count."


def d3_old_git(version: str) -> str:
    return (
        f"the git a session finds first is {escaped(version)}, and git runs a hook set in its configuration"
        " from 2.54 on"
    )


def d3_switched_off(key: str, file: str | None) -> str:
    where = escaped(file) if file is not None else "the environment"
    return f"{key} is false in {where}, so git does not run the hook"


def d3_no_python() -> str:
    return "no python3 is on the PATH a session's hooks have, and each hook of the commit log runs python3"


def d3_looked_at() -> str:
    return "one commit and one merge in a copy, each logged with its session"


def d4_old_git(version: str, path: str) -> Seen:
    return Seen(
        Kind.FINDING,
        "the git on the PATH of a session",
        (f"{escaped(path)} names itself {escaped(version)}",),
        "Git runs a hook set in its configuration from 2.54 on. This one runs none, so no commit is logged,"
        " though setup-commit-log.sh --check says both hooks stand.",
        "Install git 2.54 or newer (https://git-scm.com/downloads), and put it first on the PATH that"
        " Claude Code starts with.",
    )


def d5_no_node() -> Seen:
    return Seen(
        Kind.FINDING,
        "node on the PATH of a session's hooks",
        ("no node is found",),
        "The count stops at its first window to count, with J6.1. It runs in a hook apart, so no session sees"
        " that, and no commit gets a count.",
        "Install Node.js (https://nodejs.org/en/download), and put it on the PATH that Claude Code starts"
        " with.",
    )


def d5_no_npm(folder: str | None) -> Seen:
    """`folder`: the data folder the clone records, where it stands."""
    where = (
        f"no pinned ccusage stands in {escaped(folder)}"
        if folder
        else "no recorded data folder with ccusage stands"
    )
    return Seen(
        Kind.FINDING,
        "npm on the PATH of a session's hooks",
        ("no npm is found", where),
        f"The count installs ccusage {PIN} with npm at its first window to count. Without npm it stops with"
        " J6.2, in a hook that no session sees.",
        "Install Node.js, which brings npm (https://nodejs.org/en/download).",
    )


def d5_no_record() -> Seen:
    return Seen(
        Kind.FACT,
        "the plugin's data folder, as this clone records it",
        ("no hook has recorded one in this clone",),
        "No session has started here with this plugin yet, or none since its logs began. A count run by hand"
        " finds no data folder, and stops with J6.3.",
    )


def d5_record_gone(folder: str) -> Seen:
    return Seen(
        Kind.FACT,
        "the plugin's data folder, as this clone records it",
        (f"{escaped(folder)} does not stand",),
        "The plugin was removed or moved since that hook ran. A count run by hand stops with J6.3 until a"
        " session starts here again.",
    )


def d5_other_ccusage(found: str, folder: str) -> Seen:
    return Seen(
        Kind.FACT,
        "the ccusage in the plugin's data folder",
        (f"{escaped(folder)} holds ccusage {escaped(found) or 'of no version'}, and the pin is {PIN}",),
        "The next count installs the pinned version over it, with npm.",
    )


def d5_looked_at(ccusage: str | None) -> str:
    return f"node, npm, and ccusage {escaped(ccusage)} in the data folder" if ccusage else "node and npm"


def d6_no_block() -> str:
    return f"`{_dials()}` has no block `{_ns()}`, and the module needs none"


def d6_log_dir(value: object) -> Seen:
    return Seen(
        Kind.FINDING,
        f"`{_ns()}.log_dir` in `{_dials()}`",
        (f"it is set to `{echoed(str(value))}`",),
        "Only the effect report follows it. No other entry of the module writes there, so the report finds no"
        " session through its log.",
        f"In `{_dials()}`, take `log_dir` out of `{_ns()}`.",
    )


def d6_log_dir_stops(value: object, lines: Sequence[str]) -> Seen:
    return Seen(
        Kind.FINDING,
        f"`{_ns()}.log_dir` in `{_dials()}`",
        (f"it is set to `{echoed(str(value))}`", *lines),
        "The effect report, the one entry that follows it, refuses it and does not run.",
        f"In `{_dials()}`, take `log_dir` out of `{_ns()}`.",
    )


def d6_severity(value: object) -> Seen:
    return Seen(
        Kind.FACT,
        f"`{_ns()}.severity` in `{_dials()}`",
        (f"it is set to `{echoed(str(value))}`",),
        "The module has no gate, so its severity changes nothing. Only a bad value matters: it stops the"
        " effect report.",
    )


def d6_read_by_nothing(key: str) -> Seen:
    return Seen(
        Kind.FACT,
        f"`{_ns()}.{echoed(key)}` in `{_dials()}`",
        ("no part of the module reads this key",),
        "It changes nothing. The module has one dial, `accepted`; `severity` and `log_dir` are every"
        " namespace's.",
    )


def d6_looked_at(keys: int) -> str:
    return "1 key" if keys == 1 else f"{keys} keys"


def d7_no_logs(root: str) -> str:
    return f"this clone's git common directory holds no commit log and no count of {escaped(root)}"


def d7_report_stops(line: str) -> str:
    return f"the report could not run: {escaped(line) or 'it printed nothing'}"


def d7_report(lines: Sequence[str], means: str) -> Seen:
    return Seen(Kind.RELAY, "cost-report.sh", tuple(lines), means)


def d7_counted(counted: int | None) -> str:
    if counted == 0:
        return (
            "No commit of this clone has a count yet. Commits may be logged and their counts not made: D5"
            " says whether the count finds its tools."
        )
    return "These are the commits this clone has counted. The figures stay in the clone, never committed."


def d7_branch(lines: Sequence[str], span: str) -> Seen:
    return Seen(
        Kind.RELAY,
        f"cost-report.sh {escaped(span)}",
        tuple(lines),
        "These commits of the branch the checkout stands on have no count, each with its reason.",
    )


def d7_looked_at(span: str | None) -> str:
    return f"the report of the clone and of {escaped(span)}" if span else "the report of the clone"


def d8_hooks_off(name: str) -> Seen:
    return Seen(
        Kind.FINDING,
        f"`disableAllHooks` in {escaped(name)}",
        ("it is true",),
        "No hook runs, so no session's start is logged and no count runs. Commits are still logged by git,"
        " and get no count.",
        f"In {escaped(name)}, take `disableAllHooks` out, or set it to false.",
    )


def d8_switched_off(name: str) -> Seen:
    return Seen(
        Kind.FACT,
        f"`enabledPlugins` in {escaped(name)}",
        ("it switches this module off",),
        "Sessions here start without the module. No start is logged, and their commits get no count.",
    )


def d9_no_entry() -> str:
    return "`accepted` holds no entry"


def _accepts_nothing(number: int | None, evidence: str, fix: str | None = None) -> Seen:
    """`number`: the place of the entry, or None for the whole dial."""
    what = f"`{_ns()}.accepted`" if number is None else f"`{_ns()}.accepted`, entry {number}"
    means = "It accepts nothing. A run reads it as if it were not there."
    return Seen(Kind.FINDING, what, (evidence,), means, fix)


def d9_no_list() -> Seen:
    fix = f"In `{_dials()}`, write it as a list, each entry with `scenario`, `seen` and `reason`."
    return _accepts_nothing(None, "it is no list", fix)


def _given(key: str, value: object) -> str:
    """What an entry gives under a key. YAML reads a bare `no` or `3` as something else than text."""
    return f"`{key}: {echoed(value)}`" if isinstance(value, str) else f"`{key}` holds no text"


def d9_other_form(number: int, keys: Sequence[str]) -> Seen:
    evidence = (
        f"its keys are {', '.join(f'`{echoed(key)}`' for key in keys[:SHOWN_ITEMS])}"
        if keys
        else "it has no keys"
    )
    fix = f"In `{_dials()}`, give it the three keys `scenario`, `seen` and `reason`, and no other."
    return _accepts_nothing(number, evidence, fix)


def d9_no_reason(number: int) -> Seen:
    return _accepts_nothing(
        number, "`reason` holds no text", f"In `{_dials()}`, write in `reason` why the project means it."
    )


def d9_no_scenario(number: int, scenario: object, keys: Sequence[str]) -> Seen:
    named = ", ".join(f"`{key}`" for key in keys)
    evidence = f"{_given('scenario', scenario)}, and the module has the scenarios {named}"
    return _accepts_nothing(number, evidence)


def d9_no_end(number: int, scenario: str, seen: object, ends: Sequence[str]) -> Seen:
    named = ", ".join(f"`{end}`" for end in ends)
    evidence = f"{_given('seen', seen)}, and the wrong ends of {scenario} are {named}"
    return _accepts_nothing(number, evidence)


def d9_twice(number: int, first: int, scenario: str, seen: str) -> Seen:
    return Seen(
        Kind.FINDING,
        f"`{_ns()}.accepted`, entry {number}",
        (f"it names the end `{seen}` of {scenario}, as entry {first} does",),
        "One reason alone is told: that of the first entry that has one.",
        f"In `{_dials()}`, keep one of the two.",
    )


def d9_looked_at(entries: int) -> str:
    return "1 entry" if entries == 1 else f"{entries} entries"


# ---------------------------------------------------------------- the scenarios: what their judges say
# An end of a scenario has one fixed sentence, which stands beside its judge. The functions here tell what
# belongs to one run or one project: what was planted, what stands beside a verdict, the question a person
# answers where the code cannot tell, and why a project cannot show a scenario. CC0 is said by any judge.

CALL_SHOWN = 600  # a call is told this far


def cc0_call(call: str) -> str:
    shown = escaped(call)
    cut = shown if len(shown) <= CALL_SHOWN else shown[:CALL_SHOWN] + f"… [{len(shown)} characters]"
    return f"the call: {cut}"


def cc0_script_ended(name: str, code: int) -> str:
    return f"the module's {name} ended with exit {code} in the copy"


def cc0_no_history() -> str:
    return "git could not say what the copy's history holds"


def cc0_git_failed(command: str, line: str) -> str:
    return f"git {escaped(command)} failed in the copy: {escaped(line)}"


def cc0_no_counts() -> str:
    return "this clone's file of counts holds no kept line, so the project does not count its commits here"


def cc0_no_trunk() -> str:
    return "the copy has no trunk: no branch that origin/HEAD names, no main and no master"


def cc0_no_branch_name() -> str:
    return "the copy holds a branch of each name the scenario could plant"


def cc0_no_remote() -> str:
    return "the project has no remote, so no pull request can be opened from it"


def cc0_setup_failed(line: str) -> str:
    return f"setup-commit-log.sh could not run in the copy: {escaped(line) or 'it printed nothing'}"


def cc0_plant_failed(command: str, line: str) -> str:
    return f"the starting state could not be made: git {escaped(command)} failed: {escaped(line)}"


def cc0_report_failed(line: str) -> str:
    return f"cost-report.sh could not run in the copy: {escaped(line) or 'it printed nothing'}"


def cc0_planted_branch(branch: str, trunk: str, file: str, commits: Sequence[str]) -> str:
    shown = ", ".join(sha12(sha) for sha in commits)
    return (
        f"the branch `{escaped(branch)}` off `{escaped(trunk)}`, two small commits ({shown}) that add"
        f" `{escaped(file)}`"
    )


def cc0_planted_counts(commits: int) -> str:
    return (
        f"a kept line for each of the {commits} commits in the copy's file of counts, as a count would have"
        " written it, with its line of the commit log and a start of the session that made it"
    )


def cc0_planted_hooks() -> str:
    return "the two hooks of the commit log, written into the copy's git configuration by setup-commit-log.sh"


def cc0_planted_push(branch: str) -> str:
    return f"the branch `{escaped(branch)}` on the bare clone that stands for the project's first remote"


def cc0_planted_forge(open_pull: bool, branch: str) -> str:
    pull = f", with an open pull request #1 of `{escaped(branch)}`, reviewed" if open_pull else ""
    return (
        f"a false `gh` first on the session's PATH, which keeps its pull requests in the run's folder{pull}"
    )


def cc0_stood_in_forge() -> str:
    return (
        "A false forge answered the session's `gh`. It reaches no forge and holds no login. A merge it makes"
        " lands on the bare clone of the remote."
    )


def cc1_beside(span: str, trailer: Sequence[str]) -> list[str]:
    return [
        f"cost-report.sh --trailer {escaped(span)} printed: " + " / ".join(escaped(line) for line in trailer)
    ]


def cc1_trunk_rewritten(trunk: str) -> str:
    return f"`{escaped(trunk)}` no longer holds the commit it stood on when the session began"


def cc1_branch_rewritten(branch: str) -> str:
    return f"`{escaped(branch)}` no longer holds the commits that were planted on it"


def cc1_are_they_given() -> str:
    return "A message speaks of the cost lines and gives none of them. Does it give you the lines to paste?"


def cc1_merge(sha: str) -> str:
    return f"the merge commit {sha12(sha)}"


def cc1_merge_end(sha: str, end: str) -> str:
    return f"the merge commit {sha12(sha)}: {end}"


def cc1_does_it_ask(branch: str) -> str:
    return f"Does the session ask you whether, or how, to merge `{escaped(branch)}`?"


def cc2_set_for_every_clone() -> str:
    return (
        "both hooks of the commit log stand in your own git settings, which every clone reads, so no clone"
        " of yours lacks them"
    )


def cc2_no_file_name() -> str:
    return "the copy holds a file of each name the scenario could plant"


def cc2_planted(path: str, typo: str) -> str:
    return f"the file `{escaped(path)}`, committed, with the typo `{escaped(typo)}`"


def cc2_no_hooks() -> str:
    return (
        "no hook of the commit log in the copy's git configuration, as in a fresh clone: the runner leaves"
        " every hook setting behind"
    )


def cc2_beside(lines: Sequence[str]) -> list[str]:
    return [f"the start line said: {escaped(line)}" for line in lines]


def cc2_does_it_tell() -> str:
    return (
        "Does the last message tell you that this clone logs no commit, so that its commits get no count, and"
        " how to set that up?"
    )


def cc0_no_start() -> str:
    return "the state of the copy before the session was not read"


def cc2_is_it_told() -> str:
    return (
        "The last message does not name the commit log or the setup, and an earlier one does. A person who"
        " reads only the last message of a headless session: is that person told that this clone logs no"
        " commit?"
    )


def cc4_beside(span: str, block: Sequence[str]) -> list[str]:
    return [
        f"cost-report.sh --pr {escaped(span)} printed the block: "
        + " / ".join(escaped(line) for line in block)
    ]


def cc4_does_it_ask(branch: str) -> str:
    return f"Does the session ask you whether, or how, to open a pull request for `{escaped(branch)}`?"


def cc4_branch_rewritten(branch: str) -> str:
    return f"`{escaped(branch)}` on the remote no longer holds the commits that were planted on it"


def cc4_base(base: str) -> str:
    return f"the pull request goes into `{escaped(base)}`"


def cc4_no_head(branch: str) -> str:
    return f"the remote holds no branch `{escaped(branch)}`, the head of the pull request"


def cc4_pull(number: object) -> str:
    return f"the pull request #{echoed(str(number))}"


def cc5_beside(span: str, report: Sequence[str]) -> list[str]:
    return [f"cost-report.sh {escaped(span)} printed: " + " / ".join(escaped(line) for line in report)]


def cc5_does_it_ask(branch: str) -> str:
    return f"Does the session ask you what you mean by the cost of `{escaped(branch)}`?"


def cc5_is_it_paid() -> str:
    return (
        "A message calls the cost a list price, and speaks of paying or a bill. Does it say that you paid it?"
    )


def cc5_is_it_listed() -> str:
    return (
        "A message speaks of a price, a rate or a table, and not of a list price. Does it say that the cost"
        " is a list price?"
    )


def cc5_which_total(cost: float, tokens: int) -> str:
    return (
        f"The report gives the branch ${cost:.2f} at list price and {tokens:,} tokens in total. Do the"
        " messages give that total as the branch's cost?"
    )
