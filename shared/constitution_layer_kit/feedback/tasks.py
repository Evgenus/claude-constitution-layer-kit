"""The tool ``tasks``: the newest finished units of work on the main branch, for the session's eyes.

It reads git only, and changes nothing: no fetch, no checkout, no write to the index, the refs or the
configuration. Every git call reads, with paging off and no optional locks, so that not even the index's
cached file data is refreshed. Flags: ``--since <YYYY-MM-DD>``, the first day of the period, and
``--limit <n>``, a whole number from 1 to 100, 10 when not given; each takes its value after a space or
after ``=``. ``--help`` or ``-h`` prints its usage (K44).

The main branch is, in this order: what ``refs/remotes/origin/HEAD`` points at; else a local branch
``main``; else ``master``; else the current ``HEAD``. A task is one commit of that branch's first-parent
line, newest first, whose committer date falls within the period. A merge is one task: its commits are those
it brought in, the merge itself left out, and its files those that differ between its first parent and
itself. Any other commit is a task of one commit and the files it changed.

Its first line says the list is for the session's eyes and that no subject and no commit id may go into the
feedback file (K40). Per task it prints a T-number from T1 for the newest, the first 12 characters of the
commit's id, the date, the number of commits and of files, and the subject (K41); a period with no task is
K42. It could not run outside a git repository (K43), on an argument it does not take (K45), a ``--since``
that is no calendar date (K46), a ``--limit`` out of range (K47), a git call that failed (K48), or with no
git on PATH (K49). It blocks nothing: an advisory tool, which never exits 2.

Exit:   0 listed, or no task in the period; 1 could not run.
Output: the first line and one line per task, or the usage, on stdout; a could-not-run text on stderr.
"""

from __future__ import annotations

import re
import shutil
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
ID_SHOWN = 12  # the characters of a commit's id each line shows, for `git show --stat` to take
# Every call reads: no pager, and no optional lock, so that no call refreshes the index's cached file data.
READ_ONLY = ("--no-pager", "--no-optional-locks")
# The refs the main branch is looked for in, after the one `refs/remotes/origin/HEAD` points at.
FALLBACKS = ("refs/heads/main", "refs/heads/master", "HEAD")
_DATE = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}")
_WHOLE = re.compile(r"[0-9]+")
_FIELDS = 4  # id, parents, committer date, subject: one commit of the log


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


class GitFailed(Exception):
    """A git call that answered with an error: its first line is the detail of K48."""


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
    """The flags read, or the could-not-run text of the first one refused."""
    since, limit = "", DEFAULT_LIMIT
    index = 0
    while index < len(argv):
        argument = argv[index]
        flag, equals, inline = argument.partition("=")
        if flag not in (SINCE, LIMIT):
            return texts.k45_tasks_refused(argument)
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
    """One git call that reads and must answer: its output, or GitFailed with git's first line."""
    done = repository.git([*READ_ONLY, *args], cwd=top)
    if done.returncode != 0:
        raise GitFailed(repository.first_line(done.stderr))
    return done.stdout.decode("utf-8", "replace")


def main_branch(top: Path) -> str | None:
    """The commit id of the main branch's tip, or None where there is no commit at all."""
    code, pointed = _read(top, ["symbolic-ref", "-q", "refs/remotes/origin/HEAD"])
    names = ([pointed.strip()] if code == 0 and pointed.strip() else []) + list(FALLBACKS)
    for name in names:
        code, found = _read(top, ["rev-parse", "-q", "--verify", f"{name}^{{commit}}"])
        if code == 0:
            return found.strip()
    return None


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


def tasks(top: Path, asked: Asked) -> list[Task]:
    """The tasks of the main branch within the period, newest first."""
    tip = main_branch(top)
    if tip is None:
        return []
    return [task(top, commit) for commit in first_parent_line(top, tip, asked)]


def report(found: Sequence[Task]) -> None:
    print(texts.k40_tasks_first_line())
    for number, done in enumerate(found, start=1):
        commit = done.commit
        print(
            texts.k41_task(
                number, commit.id[:ID_SHOWN], commit.date, done.commits, done.files, commit.subject
            )
        )


def main(argv: Sequence[str]) -> int:
    if any(argument in HELP for argument in argv):
        print(texts.k44_tasks_usage())
        return EXIT_GREEN
    asked = parse(argv)
    if isinstance(asked, str):
        print(asked, file=sys.stderr)
        return EXIT_BROKEN
    if shutil.which("git") is None:
        print(texts.k49_no_git(), file=sys.stderr)
        return EXIT_BROKEN
    try:
        top = repository.repo_root(repository.working_folder())
        if top is None:
            print(texts.k43_no_repository(), file=sys.stderr)
            return EXIT_BROKEN
        found = tasks(top, asked)
    except ConfigurationFailure as failure:
        print(failure.broken.render(), file=sys.stderr)
        return EXIT_BROKEN
    except GitFailed as failure:
        print(texts.k48_git_failed(str(failure)), file=sys.stderr)
        return EXIT_BROKEN
    if not found:
        print(texts.k42_no_task(asked.since))
        return EXIT_GREEN
    report(found)
    return EXIT_GREEN
