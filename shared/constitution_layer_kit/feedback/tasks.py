"""The tool ``tasks``: the newest finished units of work on the main branch, for the session's eyes.

It reads git only, and changes nothing: no fetch, no checkout, no write to the index, the refs or the
configuration. Every git call reads. The feedback entry sets ``GIT_OPTIONAL_LOCKS=0`` and
``GIT_NO_LAZY_FETCH=1`` for the length of the tool, so that no call, the first one that finds the
repository's top included, refreshes the index's cached file data or, with git 2.45 or later, downloads an
object a partial clone lacks; an older git ignores the second setting. The tool's own calls after that one
also pass ``--no-pager`` and ``--no-optional-locks``, and no call has a terminal to start a pager on.
Flags: ``--since <YYYY-MM-DD>``, the first day of the period, and ``--limit <n>``, a whole number from 1 to
100 of one to three digits, 10 when not given; each takes its value after a space or after ``=``, and each
may be given once. ``--help`` or ``-h`` prints its usage (K44).

The main branch is, in this order: what ``refs/remotes/origin/HEAD`` points at; else a local branch
``main``; else ``master``; else the current ``HEAD``. A task is one commit of that branch's first-parent
line, newest first, whose committer date falls within the period. A merge is one task: its commits are those
it brought in, the merge itself left out, and its files those that differ between its first parent and
itself. Any other commit is a task of one commit and the files it changed.

Its first line says the list is for the session's eyes and that no subject and no commit id may go into the
feedback file (K40). In a shallow clone a note follows it, since the oldest commit there is read as a root
and the numbers of the oldest tasks may be too high (K70). Per task it prints a T-number from T1 for the
newest, the first 12 characters of the commit's id, the date, the number of commits and of files, and the
subject (K41); a period with no task is K42. It could not run outside a git repository (K43), on an argument
it does not take or a flag given twice (K45), a ``--since`` that is no calendar date (K46), a ``--limit`` out
of range (K47), a git call that failed, which it names, with the cause where the clone was made with a
filter (K48), or with no git that starts (K49). It blocks nothing: an advisory tool, which never exits 2.

Exit:   0 listed, or no task in the period; 1 could not run.
Output: the first line, the note, and one line per task, or the usage, on stdout; a could-not-run text on
stderr.
"""

from __future__ import annotations

import re
import subprocess
import sys
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import date
from pathlib import Path

from .. import repository
from ..errors import ConfigurationFailure
from ..model import EXIT_BROKEN, EXIT_GREEN
from . import texts

HELP = ("--help", "-h")
SINCE = "--since"
LIMIT = "--limit"
DEFAULT_LIMIT = 10
MOST = 100
ID_SHOWN = 12  # the characters of a commit's id each line shows, for `git diff --name-only` to take
# Every call reads: no pager, and no optional lock, so that no call refreshes the index's cached file data.
READ_ONLY = ("--no-pager", "--no-optional-locks")
# The refs the main branch is looked for in, after the one `refs/remotes/origin/HEAD` points at.
FALLBACKS = ("refs/heads/main", "refs/heads/master", "HEAD")
_DATE = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}")
_WHOLE = re.compile(r"[0-9]{1,3}")  # no more digits than the most takes, so that no long number is parsed
_FIELDS = 4  # id, parents, committer date, subject: one commit of the log
# The configuration keys that mark a partial clone, as git writes them in lower case.
PROMISOR = r"^(extensions\.partialclone|remote\..+\.promisor)$"
# A whole object id, of SHA-1 or SHA-256, in a call or in git's answer: shown by its first 12 characters.
_OBJECT_ID = re.compile(r"(?<![0-9a-f])([0-9a-f]{12})(?:[0-9a-f]{28}|[0-9a-f]{52})(?![0-9a-f])")


@dataclass(frozen=True)
class Asked:
    """What the flags asked: the first day of the period, empty for the whole history, and the most tasks."""

    since: str
    limit: int


@dataclass(frozen=True)
class Commit:
    """One commit of the main branch's first-parent line, as the log gives it."""

    id: str
    parents: tuple[str, ...]
    date: str
    subject: str


@dataclass(frozen=True)
class Task:
    """One finished unit of work: its commit, the number of commits it holds, and of files it changed."""

    commit: Commit
    commits: int
    files: int


@dataclass(frozen=True)
class Found:
    """The tasks of the period, newest first, and whether the clone's history is cut short."""

    tasks: list[Task]
    shallow: bool


class GitFailed(Exception):
    """A git call that answered with an error: the call's arguments, and git's first line, for K48."""

    def __init__(self, call: Sequence[str], detail: str) -> None:
        super().__init__(detail)
        self.call = list(call)
        self.detail = detail


def _is_date(value: str) -> bool:
    if not _DATE.fullmatch(value):
        return False
    try:
        date.fromisoformat(value)
    except ValueError:
        return False
    return True


def _is_limit(value: str) -> bool:
    return bool(_WHOLE.fullmatch(value)) and 1 <= int(value) <= MOST


def parse(argv: Sequence[str]) -> Asked | str:
    """The flags read, or the could-not-run text of the first one refused: no flag of the tool, a flag given
    a second time, or a value the flag does not take."""
    since, limit = "", DEFAULT_LIMIT
    seen: set[str] = set()
    index = 0
    while index < len(argv):
        argument = argv[index]
        flag, equals, inline = argument.partition("=")
        if flag not in (SINCE, LIMIT) or flag in seen:
            return texts.k45_tasks_refused(argument)
        seen.add(flag)
        if equals:
            value, index = inline, index + 1
        elif index + 1 < len(argv):
            value, index = argv[index + 1], index + 2
        else:
            value, index = "", index + 1
        if flag == SINCE:
            if not _is_date(value):
                return texts.k46_bad_since(value)
            since = value
        else:
            if not _is_limit(value):
                return texts.k47_bad_limit(value)
            limit = int(value)
    return Asked(since, limit)


def _read(top: Path, args: Sequence[str]) -> tuple[int, str]:
    """One git call that reads, its exit code and its output."""
    done = repository.git([*READ_ONLY, *args], cwd=top)
    return done.returncode, done.stdout.decode("utf-8", "replace")


def _must(top: Path, args: Sequence[str]) -> str:
    """One git call that reads and must answer: its output, or GitFailed with the call and git's first
    line."""
    call = [*READ_ONLY, *args]
    done = repository.git(call, cwd=top)
    if done.returncode != 0:
        raise GitFailed(call, repository.first_line(done.stderr))
    return done.stdout.decode("utf-8", "replace")


def short_ids(text: str) -> str:
    """`text` with every whole object id cut to its first 12 characters."""
    return _OBJECT_ID.sub(r"\1", text)


def shown_call(call: Sequence[str]) -> str:
    """A failed call as a person can run it, ``git`` first: git's subcommand and options, and object ids cut
    to 12 characters; the tool passes git no path."""
    return short_ids("git " + repository.by_hand(list(call)))


def main_branch(top: Path) -> str | None:
    """The commit id of the main branch's tip, or None where there is no commit at all."""
    code, pointed = _read(top, ["symbolic-ref", "-q", "refs/remotes/origin/HEAD"])
    names = ([pointed.strip()] if code == 0 and pointed.strip() else []) + list(FALLBACKS)
    for name in names:
        code, found = _read(top, ["rev-parse", "-q", "--verify", f"{name}^{{commit}}"])
        if code == 0:
            return found.strip()
    return None


def is_shallow(top: Path) -> bool:
    """Whether the clone's history is cut short: git says so; a git too old to know the question says
    something else, read as no."""
    code, answer = _read(top, ["rev-parse", "--is-shallow-repository"])
    return code == 0 and answer.strip() == "true"


def is_partial(top: Path) -> bool:
    """Whether the clone was made with a filter, so that it may lack objects: its configuration names a
    promisor remote, as ``remote.<name>.promisor`` or as the older ``extensions.partialClone``."""
    code, answer = _read(top, ["config", "--get-regexp", PROMISOR])
    if code != 0:
        return False
    values = (line.partition(" ")[2].strip() for line in answer.splitlines())
    return any(value not in ("", "false") for value in values)


def first_parent_line(top: Path, tip: str, asked: Asked) -> list[Commit]:
    """The commits of the first-parent line from `tip`, newest first, within the period, at most the limit."""
    args = ["log", "--first-parent", "--no-show-signature", "--no-color", "-z"]
    args.append("--format=%H%x00%P%x00%cs%x00%s")
    if not asked.since:
        args.append(f"--max-count={asked.limit}")
    fields = _must(top, [*args, tip, "--"]).split("\0")
    commits = []
    for start in range(0, len(fields) - _FIELDS + 1, _FIELDS):
        id_, parents, day, subject = fields[start : start + _FIELDS]
        if day >= asked.since:
            commits.append(Commit(id_.strip(), tuple(parents.split()), day, subject))
    return commits[: asked.limit]


def _names(output: str) -> int:
    return sum(1 for name in output.split("\0") if name)


def task(top: Path, commit: Commit) -> Task:
    """A commit counted: a merge by the commits it brought in and the files that differ from its first
    parent; any other commit as one commit with the files it changed."""
    if len(commit.parents) > 1:
        first = commit.parents[0]
        brought = int(_must(top, ["rev-list", "--count", f"{first}..{commit.id}", "--"]).strip()) - 1
        changed = _must(
            top, ["diff", "--name-only", "--no-renames", "--no-ext-diff", "-z", first, commit.id, "--"]
        )
        return Task(commit, brought, _names(changed))
    shown = ["show", "--root", "--name-only", "--no-renames", "--no-show-signature", "-z", "--format="]
    return Task(commit, 1, _names(_must(top, [*shown, commit.id, "--"])))


def tasks(top: Path, asked: Asked) -> Found:
    """The tasks of the main branch within the period, newest first, and whether the history is cut short."""
    tip = main_branch(top)
    if tip is None:
        return Found([], False)
    listed = [task(top, commit) for commit in first_parent_line(top, tip, asked)]
    return Found(listed, bool(listed) and is_shallow(top))


def report(found: Found) -> None:
    print(texts.k40_tasks_first_line())
    if found.shallow:
        print(texts.k70_shallow())
    for number, done in enumerate(found.tasks, start=1):
        commit = done.commit
        print(
            texts.k41_task(
                number, commit.id[:ID_SHOWN], commit.date, done.commits, done.files, commit.subject
            )
        )


def git_starts() -> bool:
    """Whether a git can be started: ``git --version`` runs. A git that is absent, whose interpreter is
    missing, or that is no program the system can start, cannot."""
    try:
        subprocess.run(["git", "--version"], stdin=subprocess.DEVNULL, capture_output=True, check=False)
    except OSError:
        return False
    return True


def _read_tasks(asked: Asked) -> Found | str:
    """The tasks found, or the could-not-run text."""
    try:
        top = repository.repo_root(repository.working_folder())
    except ConfigurationFailure as failure:
        return failure.broken.render()
    if top is None:
        return texts.k43_no_repository()
    try:
        return tasks(top, asked)
    except ConfigurationFailure as failure:
        return failure.broken.render()
    except GitFailed as failure:
        return texts.k48_git_failed(shown_call(failure.call), short_ids(failure.detail), is_partial(top))


def main(argv: Sequence[str]) -> int:
    if any(argument in HELP for argument in argv):
        print(texts.k44_tasks_usage())
        return EXIT_GREEN
    asked = parse(argv)
    if isinstance(asked, str):
        print(asked, file=sys.stderr)
        return EXIT_BROKEN
    if not git_starts():
        print(texts.k49_no_git(), file=sys.stderr)
        return EXIT_BROKEN
    found = _read_tasks(asked)
    if isinstance(found, str):
        print(found, file=sys.stderr)
        return EXIT_BROKEN
    if not found.tasks:
        print(texts.k42_no_task(asked.since))
        return EXIT_GREEN
    report(found)
    return EXIT_GREEN
