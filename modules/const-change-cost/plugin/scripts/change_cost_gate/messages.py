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


def j4_no_project_prices() -> str:
    """The closing line of a pass that counted without the project's prices, after its own line."""
    return "BROKEN: the count ran without the project's own prices — its line COUNTED says what was counted"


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


def j5_5_counted_again(again: int) -> str:
    return (
        f"note: {again} commit(s) counted before were counted again: a model that had no official price has a"
        " better one now"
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


def detail_no_mapping(model: str) -> str:
    return f"{echoed(model)} holds no keys" if model else "it holds no models"


def detail_unknown_key(model: str, key: str, known: Sequence[str]) -> str:
    return f"{echoed(model)} holds the key {echoed(key)}, and a price takes {', '.join(known)}"


def detail_absent(model: str, keys: Sequence[str]) -> str:
    return f"{echoed(model)} lacks {', '.join(keys)}"


def detail_no_number(model: str, key: str) -> str:
    return f"{key} of {echoed(model)} is no number"


def detail_negative(model: str, key: str) -> str:
    return f"{key} of {echoed(model)} is below zero"


def detail_too_large(model: str, key: str, value: float) -> str:
    return (
        f"{key} of {echoed(model)} is {echoed(str(value))}, too large for one token: the price page gives"
        " dollars per million tokens"
    )


def detail_no_times(model: str, key: str) -> str:
    return f"{key} of {echoed(model)} says how many times the plain price a fast reply costs, 1 to 100"


def j6_17_bad_price(detail: str) -> Broken:
    """The project's prices. The fix takes no clause: the count goes on without them."""
    return Broken(
        Key.J6_17,
        f"{_ns()}.pricing_overrides in {identity.dials_file()} cannot be read: {detail}",
        "write each model with its prices in dollars per single token, the number of the price page"
        f" (https://platform.claude.com/docs/en/about-claude/pricing) divided by 1,000,000; the skill"
        f" {_ns()}:share-costs shows the form",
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


def j20_no_price(models: Sequence[str]) -> str:
    named = ", ".join(echoed(name) for name in models)
    return (
        f"{_ns()} (advisory): commits of this clone used {named}, and the project knows no official price of"
        " it, so their cost is an estimate or falls short. Before you share a cost, load the skill"
        f" {_ns()}:share-costs and do its step 7: read the price on the official page and save it in"
        f" {identity.dials_file()}."
    )


def j21_unread_prices(broken: Broken) -> str:
    """The failure as the count says it, for the session: no session sees the count's own output."""
    return (
        f"{_ns()} (advisory): no commit is counted at the project's own prices — {broken.headline}. Tell the"
        f" person before a cost is shared. The fix: {broken.fix}."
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
    """The cost with two decimals; said as an estimate where a model is counted at another model's price, and
    as a lower bound where a model has no price."""
    shown = f"${figures.cost:.2f}"
    if figures.estimated:
        shown = f"about {shown}"
    return f"at least {shown}" if figures.unpriced else shown


def _models(figures: Figures) -> str:
    return ", ".join(f"{escaped(held.model)} {held.tokens:,}" for held in figures.models) or "none"


def _unpriced(figures: Figures) -> str:
    named = [escaped(name) for name in figures.unpriced]
    named += [
        f"{escaped(held.model)} at the price of {escaped(held.priced_as)}" for held in figures.estimated
    ]
    return ", ".join(named) or "none"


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
