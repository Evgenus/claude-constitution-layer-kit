"""Which script of given names the shell calls of a session started, with which words, in which folder, and
which lines of the output are the script's.

Each call is read as the shell runs it (`shell`), and the folder is followed from one call to the next. What
the code cannot tell is None. It never takes a call for a known start by a guess, so the judge that reads the
list can send such a run to a person.

A call can be `read=False`. It gives the script's name to a program that is not known here, or it prints a
line of the script with no start of it. `make`, or a script of the project that runs the check, is such a
call. The script may have run there, so nobody may say that it did not."""

from __future__ import annotations

import re
from collections.abc import Callable, Sequence
from dataclasses import dataclass, replace

from .session import Run
from .shell import IN_THE_BACKGROUND, Call, Shell, State
from .stream import Step, What, parsed

NOT_THERE = re.compile(r"no such file|not found|(?:can't|cannot) open|permission denied", re.I)
RESET = "cwd was reset"  # Claude Code says so where it went back to the project
READERS = frozenset({"Read", "TaskOutput", "BashOutput"})  # the tools that show what a call kept
Kept = tuple[int, set[str]]  # a start whose output went elsewhere, by its place in the list, and where to


@dataclass(frozen=True, slots=True)
class Started:
    """One start of a script in a shell call. What the code cannot tell is None."""

    path: str | None  # the script as the system takes it: a `..` after a link stands as written
    words: tuple[str | None, ...]  # those after the script
    written: tuple[str, ...]  # the same as the call writes them
    folder: str | None  # where the call stood when it started the script
    call: str
    output: str
    at: int  # the place of the call among all the steps of the run
    read: bool = True  # False for a call that was not followed, as the module's text above says
    missing: bool = False  # the call found no such script, so nothing ran
    lines: tuple[str, ...] = ()  # the lines of a result that show for this start
    trusted: bool = False  # nothing else in the call can have printed or changed them
    shown: bool = True  # its output was not sent elsewhere, to a file as an example

    def given(self, flag: str) -> tuple[str | None, ...]:
        """The value of each `flag` of the script, in their order, an empty text for a bare one. The last is
        the one that counts."""
        found = list[str | None]()
        for at, word in enumerate(self.words):
            after = self.words[at + 1] if at + 1 < len(self.words) else ""
            if word == flag:
                found.append("" if after is not None and after.startswith("-") else after)
            elif word is not None and word.startswith(f"{flag}="):
                found.append(word.partition("=")[2])
        return tuple(found)


def started(run: Run, names: Sequence[str], prints: Callable[[str], bool] = lambda _: False) -> list[Started]:
    """The starts of the scripts of these names, in their order, subagents' among them. `prints` says whether
    a line is a result of the script. A call that a rule or a hook stopped ran nothing."""
    follower, found = _Follower(Shell(run.place, names, prints), run), list[Started]()
    stopped = {denial.input for denial in run.denials if denial.tool == "Bash"}
    kept, seen, unknown = list[Kept](), list[Started](), False
    for at, step in enumerate(run.steps(sub=True)):
        lines = follower.shell.lines(step.output) if step.kind is What.CALL else ()
        # the same call can be stopped once and made later, and then it can end with a red
        if step.kind is not What.CALL or (step.failed and step.input in stopped and not lines):
            continue
        if step.tool != "Bash":
            reads = [each for each in kept if any(file in step.input for file in each[1])]
            if step.tool in READERS and lines and not _shown_later(found, reads, lines) and unknown:
                said = (step.input, step.output, at)
                seen.append(Started(None, (), (), None, *said, read=False, lines=lines))
            continue
        call = follower.follow(step)
        unknown = unknown or call.starts_unknown
        here = _starts(call, at)
        reads = [each for each in kept if any(map(call.shows, each[1])) or _may_show(call, each)]
        if here or not _shown_later(found, reads, call.lines):
            found += here or _unread(call, at)
        if len(here) == 1 and not here[0].lines and here[0].path and call.is_sure:
            kept.append((len(found) - 1, call.wrote))
    return found or seen  # a result that a file holds tells of a start, where no call shows one


def unknown_programs(run: Run) -> list[str]:
    """The shell calls that start a program or a script whose work is not known here. One of them may have run
    anything."""
    follower = _Follower(Shell(run.place, (), lambda _: False), run)
    calls = [step for step in run.steps(sub=True) if step.kind is What.CALL and step.tool == "Bash"]
    return [step.input for step in calls if follower.follow(step).starts_unknown]


class _Follower:
    """Follows the folder of the session's shell. Claude Code keeps it for the next call where it lies in the
    project, and says so where it went back to the project. With no such word it is not known. Neither is it
    behind a call that failed, or whose shell ended by itself: Claude Code asks for the folder only behind one
    that came to its end. It does not ask a call in the background. Seen on version 2.1.282."""

    def __init__(self, shell: Shell, run: Run) -> None:
        self.shell, self.repo = shell, str(shell.place.repo)
        self.folder: str | None = self.repo
        self.first_of_a_subagent = None if _has_worktrees(run) else self.repo

    def follow(self, step: Step) -> Call:
        env = self.shell.place.env
        folder = self.first_of_a_subagent if step.sub else self.folder
        call = Call(self.shell, step, State(folder, dict(env), set(env)))
        if not step.sub:
            self.folder = self._after(call)
        return call

    def _after(self, call: Call) -> str | None:
        there = call.state.folder
        if RESET in call.step.output:
            return self.repo
        if IN_THE_BACKGROUND.search(call.step.output):
            return self.folder
        if there is None or there == self.folder:
            return there
        lies_in = there == self.repo or there.startswith(f"{self.repo}/")
        return there if lies_in and not (call.step.failed or call.left) else None


def _has_worktrees(run: Run) -> bool:
    """Whether a subagent can have worked in a worktree of its own: the call that started one says so, or the
    file of an agent does. Else each of its calls begins in the project."""
    for step in run.steps(sub=True):
        if step.kind is What.CALL and (parsed(step.input.encode("utf-8", "replace")) or {}).get("isolation"):
            return True
    folders = [".claude/agents", *(str(module / "agents") for module in run.place.modules)]
    form = r"""^['"]?isolation['"]?[[:space:]]*:"""
    return run.place.behind("grep", "-rqsE", form, *folders).returncode == 0


def _starts(call: Call, at: int) -> list[Started]:
    """The starts of one call, each with its own lines where the code can tell them apart."""
    if not call.whole or (call.names_unread and call.lines):
        return []
    # each start ran for certain and printed one line, so no line is left for anything else
    each_its_own = call.is_sure and len(call.lines) == len(call.found)
    each_its_own = each_its_own and not (call.redirected or call.behind)
    made, said = list[Started](), (call.step.input, call.step.output, at)
    for place, start in enumerate(call.found):
        alone = call.others_quiet and len(call.found) == 1 and (start.sure or call.others_silent)
        alone = alone and (not call.redirected or (call.shows_own and start.sure))
        # a line on a script that is not there speaks for one start, and does not say which
        never_ran = (call.no_folder and not start.sure) or _not_there(call) >= len(call.found)
        made.append(
            Started(
                *(start.path, start.words, start.written, start.folder, *said),
                missing=not call.lines and (never_ran or _is_gone(call, start.path)),
                lines=call.lines[place : place + 1] if each_its_own else call.lines,
                trusted=call.pipes_keep_lines and (each_its_own or alone),
                shown=not call.redirected,
            )
        )
    return made


def _unread(call: Call, at: int) -> list[Started]:
    if not call.lines and (_not_there(call) or not call.names_unread):
        return []
    return [Started(None, (), (), None, call.step.input, call.step.output, at, read=False, lines=call.lines)]


def _not_there(call: Call) -> int:
    """How many lines of the output say of the script that it is not there, or that it may not be started."""
    named = filter(call.shell.named_in, call.step.output.splitlines())
    return sum(NOT_THERE.search(line) is not None for line in named)


def _is_gone(call: Call, path: str | None) -> bool:
    if path is None or not call.step.failed:
        return False
    return call.shell.place.behind("test", "-e", path).returncode != 0


def _may_show(call: Call, kept: Kept) -> bool:
    """Whether it shows a file by a name that the text does not hold, and Claude Code keeps the output of that
    start in a file of its own. The session is told its name, and can also look for it."""
    named = any(name in call.step.input for name in (".output", *kept[1]))
    return named and call.shows_unknown and any("/" not in file for file in kept[1])


def _shown_later(found: list[Started], kept: Sequence[Kept], lines: tuple[str, ...]) -> bool:
    """Gives the last of these starts the lines that a later call reads from the file its output went to."""
    if not lines or not kept:
        return False
    at = kept[-1][0]
    found[at] = replace(found[at], lines=lines, trusted=True)
    return True
