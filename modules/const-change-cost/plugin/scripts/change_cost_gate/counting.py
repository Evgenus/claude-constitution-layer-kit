"""The count: every complete window of a commit not yet in the file of counts gets one kept line.

It runs under the lock on the file of counts, so two counts at once keep each commit once. Per session it
finds the earliest start its start log holds, orders the session's commits by time, and surveys the session's
transcript, at each path the start log holds, and everything under the folder named after it. A pass over one
session first logs the path its hook event names, where no start line holds it. A window is complete once any
of those files holds a record dated after the commit; a commit whose window is not complete waits for a later
pass. A complete window is copied into a throwaway folder, counted by ccusage, and the folder removed. The
kept line is appended whole after the count, so a count that is killed first leaves none. A kept line is made
again only where a model of it had no official price: when a better price is known, and once when another
ccusage is pinned. The new line stands in the first one's place where its tokens are the same and no model
has a worse price. Where they are not, the transcripts have changed: the
first line's figures stand, marked settled, and no pass tries it again. A commit whose
session has no logged start, or that was made before the session's first logged start, is never counted: no
start is made up from other sessions' transcripts. The count prints no J11 line for it, only the tally of
commits that cannot be counted in its closing line; the report names the commit, J11.3."""

from __future__ import annotations

import os
import shutil
import tempfile
import time
from collections import Counter
from collections.abc import Callable, Sequence
from contextlib import ExitStack, suppress
from dataclasses import dataclass, field, replace
from pathlib import Path

from constitution_layer_kit import identity
from constitution_layer_kit.errors import ConfigurationFailure
from constitution_layer_kit.model import EXIT_BROKEN, EXIT_GREEN
from constitution_layer_kit.output import Output
from constitution_layer_kit.repository import repo_root

from . import counter as counters
from . import git as gitpart
from . import logs, messages, model, prices, windows
from .model import (
    CommitLine,
    Counted,
    Kept,
    ModelTokens,
    NotCounted,
    Reason,
    Report,
    StartLine,
)

NO_PRICES = prices.Prices()
# Finds the pinned ccusage, installing it into the data folder when needed; asked at the first window.
Locate = Callable[[], counters.Ccusage | None]


@dataclass(slots=True)
class Tally:
    """What one pass did, for the closing line, and the commits that have no kept line."""

    counted: int = 0
    before: int = 0
    again: int = 0  # kept lines made again at a better price
    not_counted: list[NotCounted] = field(default_factory=list)

    @property
    def waiting(self) -> int:
        return sum(1 for held in self.not_counted if held.reason is Reason.WAITING)

    @property
    def uncountable(self) -> int:
        return len(self.not_counted) - self.waiting


@dataclass(frozen=True, slots=True)
class Scope:
    """Which sessions a pass counts: one, or every session in the logs. For the one, `transcript` is where
    its hook event says the transcript stands; empty where no event says so."""

    session: str | None
    transcript: str = ""


def commits_of(commits: Sequence[CommitLine]) -> dict[str, list[CommitLine]]:
    """The logged commits by session, in the order of their time; a SHA logged twice is the first line's."""
    seen: set[str] = set()
    by_session: dict[str, list[CommitLine]] = {}
    for line in commits:
        if line.sha in seen:
            continue
        seen.add(line.sha)
        by_session.setdefault(line.session, []).append(line)
    for held in by_session.values():
        held.sort(key=lambda line: line.ms)
    return by_session


def to_kept(commit: CommitLine, counted: Counted, compactions: int, version: str, counted_ms: int) -> Kept:
    report: Report = counted.report
    tokens: Counter[str] = Counter()
    for entry in report.entries:
        tokens[entry.model] += entry.input + entry.output + entry.cache_write + entry.cache_read
    ordered = sorted(tokens.items(), key=lambda held: (-held[1], held[0]))
    return Kept(
        sha=commit.sha,
        session=commit.session,
        input=sum(entry.input for entry in report.entries),
        output=sum(entry.output for entry in report.entries),
        cache_write=sum(entry.cache_write for entry in report.entries),
        cache_read=sum(entry.cache_read for entry in report.entries),
        total=report.total_tokens,
        cost=report.total_cost,
        replies=len(report.entries),
        models=tuple(ModelTokens(name, held) for name, held in ordered),
        compactions=compactions,
        unpriced=counted.unpriced,
        ccusage=version,
        counted_ms=counted_ms,
        estimated=counted.estimated,
    )


def same_tokens(first: Kept, second: Kept) -> bool:
    """Whether two counts of one commit read the same replies: everything but the prices is equal."""
    return all(
        getattr(first, name) == getattr(second, name)
        for name in ("input", "output", "cache_write", "cache_read", "total", "replies", "models")
    )


def keep(folder: Path, line: Kept, kept: dict[str, Kept], tally: Tally) -> None:
    """Appends a count: a first one always, a second one where it is better, or the first again, marked
    settled, where the second read other tokens. One that is as good and made by another ccusage is kept too,
    so that this version is not asked again."""
    first = kept.get(line.sha)
    if first is None:
        tally.counted += 1
    elif not same_tokens(first, line):
        line = replace(first, settled=True)
    elif better := prices.improves(first, line):
        tally.again += 1
    elif better is False or first.ccusage == line.ccusage:
        return
    logs.append_kept(folder, line)
    kept[line.sha] = line


def _countable(
    session: str, pending: list[CommitLine], starts: list[StartLine], tally: Tally
) -> list[CommitLine]:
    """The commits with no kept line that a session's logs let count; each other one is named in the tally."""
    if not session:
        tally.not_counted += [NotCounted(commit.sha, Reason.NO_SESSION) for commit in pending]
        return []
    if not starts:
        tally.not_counted += [NotCounted(commit.sha, Reason.NO_START, session) for commit in pending]
        return []
    first_start = min(starts, key=lambda line: line.ms)
    # a commit made before the session's first logged start has a window that holds no record of the session:
    # a count of it would be 0 tokens made up, so it is named and never counted
    early = {commit.sha for commit in pending if commit.ms < first_start.ms}
    tally.not_counted += [
        NotCounted(commit.sha, Reason.NO_START, session) for commit in pending if commit.sha in early
    ]
    return [commit for commit in pending if commit.sha not in early]


def count_session(
    session: str,
    commits: list[CommitLine],
    starts: list[StartLine],
    kept: dict[str, Kept],
    locate: Locate | None,
    folder: Path,
    tally: Tally,
    known: prices.Prices = NO_PRICES,
) -> None:
    """Counts what can be counted of one session's commits; with no `locate`, nothing is counted and a
    commit that could be waits. ccusage is asked for only when a window is ready to count. A kept line that
    can get a better price is counted again where its transcript still stands; it stays as it is where not."""
    new = [commit for commit in commits if commit.sha not in kept]
    tally.before += len(commits) - len(new)
    # a session whose start line cannot be read any more has no windows to cut again: its kept lines stay
    again = [
        commit
        for commit in commits
        if starts and commit.sha in kept and prices.can_improve(kept[commit.sha], known, model.PIN)
    ]
    if new:
        new = _countable(session, new, starts, tally)
    pending = [*new, *again]
    if not pending:
        return
    _count_windows(session, commits, starts, pending, kept, locate, folder, tally, known)


def _count_windows(
    session: str,
    commits: list[CommitLine],
    starts: list[StartLine],
    pending: list[CommitLine],
    kept: dict[str, Kept],
    locate: Locate | None,
    folder: Path,
    tally: Tally,
    known: prices.Prices,
) -> None:
    """Counts the windows of `pending` that are complete. What stops a commit is named in the tally only where
    the commit has no kept line."""
    new = [commit for commit in pending if commit.sha not in kept]
    first_start = min(starts, key=lambda line: line.ms)
    files: list[windows.Transcript] = []
    for path in dict.fromkeys(line.transcript_path for line in starts if line.transcript_path):
        files += windows.transcripts_of(Path(path))
    if not files:
        tally.not_counted += [
            NotCounted(commit.sha, Reason.NO_TRANSCRIPT, session, logs.place_of(starts)) for commit in new
        ]
        return
    found = windows.survey(files, session, first_start.ms)
    times = [commit.ms for commit in commits]
    countable = {commit.sha for commit in pending}
    uncounted = {commit.sha for commit in new}
    ready = {
        index: commit
        for index, commit in enumerate(commits)
        if commit.sha in countable and found.newest_ms is not None and found.newest_ms > commit.ms
    }
    tally.not_counted += [
        NotCounted(commit.sha, Reason.WAITING, session)
        for index, commit in enumerate(commits)
        if commit.sha in uncounted and (index not in ready or locate is None)
    ]
    if locate is None or not ready:
        return
    counter = locate()
    if counter is None:  # another pass holds the data folder: these windows wait for a later pass
        tally.not_counted += [
            NotCounted(commit.sha, Reason.WAITING, session)
            for commit in ready.values()
            if commit.sha in uncounted
        ]
        return
    compactions = windows.compactions_in(found, times)
    try:
        root = Path(tempfile.mkdtemp(prefix=f"{identity.current().namespace}-"))
    except OSError as exc:
        raise ConfigurationFailure(messages.j6_9_no_folder(session, str(exc))) from exc
    try:
        folders = windows.cut(files, session, first_start.ms, found, times, set(ready), root)
        for index, commit in ready.items():
            window = folders.get(index)
            counted = (
                counters.count(counter, window, session, known)
                if window is not None
                else Counted(Report((), 0, 0.0), ())
            )
            line = to_kept(
                commit, counted, compactions.get(index, 0), counter.version, int(time.time() * 1000)
            )
            keep(folder, line, kept, tally)
    finally:
        shutil.rmtree(root, ignore_errors=True)


def count_all(
    output: Output, scope: Scope, folder: Path, locate: Locate | None, known: prices.Prices
) -> Tally:
    starts, start_notes = logs.read_starts(folder)
    commits, commit_notes = logs.read_commits(folder)
    counts, count_notes = logs.read_counts(folder)
    for note in (*start_notes, *commit_notes, *count_notes):
        output.out(note)
    kept = logs.latest(counts)
    tally = Tally()
    starts_of: dict[str, list[StartLine]] = {}
    for line in starts:
        starts_of.setdefault(line.session, []).append(line)
    for session, held in commits_of(commits).items():
        if scope.session is None or session == scope.session:
            count_session(session, held, starts_of.get(session, []), kept, locate, folder, tally, known)
    return tally


def run(output: Output, scope: Scope, directory: Path) -> int:
    """One pass over the clone's logs, the closing line saying what it did. Exit 0; exit 1 where the project's
    prices could not be read: the pass counts without them, since a window lost with its transcript is lost
    for good, and says the failure at the end."""
    folder = logs.folder_of(gitpart.common_directory(directory))
    named = os.environ.get("CLAUDE_PLUGIN_DATA")
    if named:  # in a hook: keep the folder for a run by hand, whose shell has no such variable
        logs.record_plugin_data(folder, named)
    data = Path(named) if named else logs.recorded_plugin_data(folder)
    if scope.session is not None:  # before the wait for the lock, which a hook may not outlive
        # A line that cannot be written must not cost the count. Nothing is printed here: the start hook
        # writes the same log, and where it cannot, it says so on stderr at each start.
        with suppress(OSError, ValueError):
            logs.append_place(folder, scope.session, scope.transcript)
    known, failure = prices.load(repo_root(directory) or directory)
    with logs.locked(folder, model.LOCK_SECONDS) as held:
        if held:
            found: list[counters.Ccusage | None] = []
            with ExitStack() as installs:  # the install lock, held after the counts lock to the pass's end

                def locate() -> counters.Ccusage | None:
                    """The first window to count asks; a later one has the answer."""
                    if not found:
                        root = identity.current().plugin_root
                        found.append(counters.locate(root, data, output, installs))
                    return found[0]

                tally = count_all(output, scope, folder, locate, known)
        else:
            output.out(messages.j5_2_lock_held())
            tally = count_all(output, scope, folder, None, known)
    if tally.again:
        output.out(messages.j5_5_counted_again(tally.again))
    output.out(messages.j3_counted(tally.counted, tally.before, tally.waiting, tally.uncountable))
    if failure is not None:
        output.err(failure.broken.render())
        output.err(messages.j4_no_project_prices())
        return EXIT_BROKEN
    return EXIT_GREEN
