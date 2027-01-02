"""The result of a diagnosis, built from the data files of one folder, whichever modules wrote them: the
sentences that open it, the text that `--report` prints, the page, and the removal of all of it.

Nothing here starts a session, a model or an entry of a module, and nothing is judged. Each number is counted
from the files, and from `answers.txt`, into which the session writes what the person said of a run. What
cannot be read is named and left out. The parts that need a judgment are left to the session: in the page as
comments, and in print each as one line."""

from __future__ import annotations

import os
import re
from collections import Counter
from collections.abc import Callable, Iterable, Mapping, Sequence
from contextlib import suppress
from dataclasses import dataclass
from enum import StrEnum
from itertools import count
from pathlib import Path
from typing import TypeVar

from .. import messages
from ..errors import ConfigurationFailure
from . import files, kept, runs
from .kept import CheckKept, ChecksKept, DataFile, Form, RefusedKept, RunKept, ScenariosKept
from .model import Kind
from .project import Project
from .scenario import MODULE_OFF, Answer

Say = Callable[[str], None]
Held = TypeVar("Held")

ANSWERS = "answers.txt"
LONGEST = 5  # how many of the longest runs are listed
REFUSED_SHOWN = 5  # how many refused calls of one run have a line in that part
CALL_MAX = 200  # characters there of a refused call, and of what the session was told
_PAGE = re.compile(r"report(?:\.(?:[2-9]|[1-9][0-9]+))?\.md")


_WORDS, _RESULTS = messages.o31_words(), messages.o37_result()


class Word(StrEnum):
    """What the person said of a run."""

    RIGHT = _WORDS[0]
    WRONG = _WORDS[1]
    MEANT = _WORDS[2]
    NO_EVIDENCE = _WORDS[3]


class Result(StrEnum):
    """What one run comes to, by its verdict and the person's answer."""

    RIGHT = _RESULTS[0]
    BY_PERSON = _RESULTS[1]
    AGAINST = _RESULTS[2]
    WRONG_BY_PERSON = _RESULTS[3]
    ACCEPTED = _RESULTS[4]
    NO_EVIDENCE = _RESULTS[5]


@dataclass(frozen=True, slots=True)
class Played:
    """One run, with the person's answer to it where there is one."""

    file: DataFile
    run: RunKept
    word: Word | None = None
    said: str = ""  # the person's own words

    @property
    def module(self) -> str:
        return str(self.file.held["module"])

    @property
    def name(self) -> str:
        return messages.o30_run(self.run.key, self.file.count)

    @property
    def answer(self) -> str:
        return messages.o37_answer(self.word.value if self.word else "", self.said)

    @property
    def waits(self) -> bool:
        return self.word is None and runs.goes_to_a_person(self.run)

    @property
    def result(self) -> Result:
        """A run that never came to the moment, or had no hook at work, stays no evidence whatever is said of
        it. So does any run of which the person said `no evidence`. Next, `meant` and an entry of `accepted`
        make a run accepted. A deviation that is left breaks a rule, also where the person said `right`. In
        any other run the person's `right` or `wrong` is the person's own, and breaks no rule."""
        run = self.run
        if run.answer == Answer.NOT_ARISEN or run.end == MODULE_OFF or self.word is Word.NO_EVIDENCE:
            return Result.NO_EVIDENCE
        if self.word is Word.MEANT or run.accepted is not None:
            return Result.ACCEPTED
        if run.answer == Answer.DEVIATION:
            return Result.AGAINST
        if self.word is Word.WRONG:
            return Result.WRONG_BY_PERSON
        if run.answer == Answer.RIGHT:
            return Result.RIGHT
        return Result.BY_PERSON if self.word is Word.RIGHT else Result.NO_EVIDENCE


@dataclass(frozen=True, slots=True)
class Gathered:
    """All that a folder holds of the diagnosis of one project. Of the checks and of the scenario lists, the
    newest of each module."""

    files: Sequence[DataFile]  # every one that was read, in the order they were written
    modules: Sequence[str]  # each that a data file names, by its own name where it was not read
    checks: Mapping[str, ChecksKept]
    broken: Sequence[str]  # the modules whose newest file of checks was not read: no older one stands in
    lists: Mapping[str, ScenariosKept]
    broken_lists: Sequence[str]  # the same of the scenario lists
    runs: Sequence[Played]
    unread: Sequence[str]  # a line for each file and each answer that could not be read
    lost_run: bool  # a file of a run is among them

    @property
    def unchecked(self) -> list[str]:
        """The modules with no checks that were read."""
        return [module for module in self.modules if module not in self.checks]

    def each(self, field: str) -> list[str]:
        """What the files hold in a field that every one has, each value once."""
        return sorted({str(file.held[field]) for file in self.files})

    def stopped(self) -> list[tuple[str, CheckKept, str]]:
        """The checks that could not run, or not to their end, each with its module and the reason."""
        return [(module, each, each.stopped) for module, each in self._checks() if each.stopped is not None]

    def idle(self) -> list[tuple[str, CheckKept, str]]:
        """Those that had nothing at all to look at, as the closing line of the checks counts them."""
        return [
            (module, each, each.idle)
            for module, each in self._checks()
            if each.idle is not None and not each.seen
        ]

    def _checks(self) -> list[tuple[str, CheckKept]]:
        return [(module, each) for module, held in self.checks.items() for each in held.checks]

    def of(self, *results: Result) -> list[Played]:
        return [played for played in self.runs if played.result in results]

    def not_shown(self) -> int:
        return sum(len(held.not_shown) for held in self.lists.values())

    def limits(self) -> dict[str, list[str]]:
        """What the forms could not see in the project: each limit once, with the modules that tell it."""
        listed: list[tuple[str, kept.Kept]] = [*self.checks.items(), *self.lists.items()]
        listed += [(played.module, played.run) for played in self.runs]
        told: dict[str, set[str]] = {}
        for module, held in listed:
            for limit in held.limits:
                told.setdefault(limit, set()).add(module)
        return {limit: sorted(modules) for limit, modules in told.items()}


# ---------------------------------------------------------------- what the folder holds


def gathered(folder: Path, project: str) -> Gathered:
    """`project` is the top folder of the checkout, as a data file writes it."""
    found, unread = kept.read(folder)
    why = {each.name: each.why for each in unread}  # of each file that is left out
    strange: set[str] = set()  # those of another project, which stand in no other file's way
    whole: list[tuple[DataFile, kept.Kept]] = []
    for file in found:
        of = file.held["project"]
        if isinstance(of, str) and of != project:
            why[file.name] = messages.o32_other_project(of)
            strange.add(file.name)
            continue
        held = kept.typed(file)
        if isinstance(held, RunKept) and held.answer not in list(Answer):
            held = messages.o28_unfit("answer")
        if isinstance(held, str):
            why[file.name] = held
        else:
            whole.append((file, held))
    named = {name: told for name in why if (told := kept.named(name))}
    lost: dict[Form, list[kept.Named]] = {form: [] for form in Form}
    for name, told in named.items():
        if name not in strange:
            lost[told.form].append(told)
    looked = [(file, held) for file, held in whole if isinstance(held, ChecksKept)]
    checks, broken = _newest(looked, lost[Form.CHECKS])
    listed = [(file, held) for file, held in whole if isinstance(held, ScenariosKept)]
    lists, broken_lists = _newest(listed, lost[Form.SCENARIOS])
    played = [Played(file, held) for file, held in whole if isinstance(held, RunKept)]
    answered, wrong = _answered(folder, played)
    return Gathered(
        files=[file for file, _ in whole],
        modules=sorted({_place(file)[0] for file, _ in whole} | {told.module for told in named.values()}),
        checks=checks,
        broken=broken,
        lists=lists,
        broken_lists=broken_lists,
        runs=answered,
        unread=[*(messages.o32_file(name, reason) for name, reason in why.items()), *wrong],
        lost_run=any(told.form is Form.RUN for told in named.values()),
    )


def _newest(  # noqa: UP047 (the pinned mypy, 1.8.0, does not read the newer form)
    read: Iterable[tuple[DataFile, Held]], lost: Iterable[kept.Named]
) -> tuple[dict[str, Held], list[str]]:
    """The newest file of one form for each module, and the modules whose newest one was not read. No older
    file stands in for such a one. `lost`: the files of that form that were not read."""
    every: list[tuple[str, int, Held | None]] = [(*_place(file), held) for file, held in read]
    every += [(told.module, told.count, None) for told in lost]
    newest = {module: held for module, _, held in sorted(every, key=_in_order)}
    counts = {module: held for module, held in newest.items() if held is not None}
    return counts, [module for module in newest if module not in counts]


def _place(file: DataFile) -> tuple[str, int]:
    return str(file.held["module"]), file.count


def _in_order(one: tuple[str, int, object]) -> tuple[str, int]:
    """By the module, then by the number, so of each module the newest comes last and counts."""
    return one[:2]


def _answered(folder: Path, played: Sequence[Played]) -> tuple[list[Played], list[str]]:
    """The runs with the person's answers, and a line for each line of `answers.txt` that could not be read.
    The last answer to a run counts."""
    if ANSWERS not in files.names(folder, "."):
        return list(played), []
    held = files.read(folder, ANSWERS)
    if held is None:
        return list(played), [messages.o32_file(ANSWERS, messages.o28_no_file(files.BIG))]
    known = {each.file.name for each in played}
    given: dict[str, tuple[Word, str]] = {}
    unread: list[str] = []
    for number, line in enumerate(held.decode("utf-8-sig", "replace").split("\n"), start=1):
        text = line.strip()
        if not text or text.startswith("#"):
            continue
        parts = [part.strip() for part in text.split(":", 2)]
        why = _unfit(parts, known)
        if why:
            unread.append(messages.o32_line(number, text, why))
        else:
            given[parts[0]] = Word(parts[1]), parts[2]
    return [Played(each.file, each.run, *given.get(each.file.name, ())) for each in played], unread


def _unfit(parts: Sequence[str], known: set[str]) -> str:
    """Why an answer line cannot be taken, or ""."""
    if len(parts) < 3:
        return messages.o32_no_colons()
    if parts[0] not in known:
        return messages.o32_no_run()
    return "" if parts[1] in list(Word) else messages.o32_no_word()


# ---------------------------------------------------------------- the result


def sentences(found: Gathered) -> list[str]:
    """The result, the worst first. No sentence claims more than the files hold."""
    findings = sum(held.counts.finding for held in found.checks.values())
    against, silent = len(found.of(Result.AGAINST)), len(found.of(Result.NO_EVIDENCE))
    wrong = len(found.of(Result.WRONG_BY_PERSON))
    accepted, every = len(found.of(Result.ACCEPTED)), len(found.runs)
    said = []
    if findings:
        said.append(messages.o29_settings(findings))
    if found.unchecked:
        said.append(messages.o29_checks_not_read(len(found.unchecked)))
    elif not findings and not against and not wrong:
        said.append(messages.o29_nothing_broken() if every else messages.o29_checks_clean())
    if against:
        said.append(messages.o29_against(against, every))
    if wrong:
        said.append(messages.o29_called_wrong(wrong, every))
    if not every and not found.lost_run:
        said.append(messages.o29_no_session())
    if accepted:
        said.append(messages.o29_accepted(accepted))
    counts = [held.counts for held in found.checks.values()]
    stopped, idle = sum(each.stopped for each in counts), sum(each.idle for each in counts)
    rest = messages.o29_not_looked_at(stopped, idle, silent, found.not_shown())
    return [*said, rest] if rest else said


def lost_time(found: Gathered) -> list[tuple[str, list[str]]]:
    """Each run in which a session lost time or was stopped, with what shows it. What the judge saw beside its
    verdict is no such thing."""
    listed = []
    for played in found.runs:
        run = played.run
        seen = [
            *_refused(run.refused),
            *runs.cut_short(run),
            *([messages.o30_names(run.network)] if run.network else []),
            *runs.left_behind(run),
        ]
        if seen:
            listed.append((_with_seconds(played), seen))
    return listed


def _refused(calls: Sequence[RefusedKept]) -> list[str]:
    """A line for each refused call, as the report of a run tells it, but shorter."""
    said = [
        messages.o14_refused(
            *(each.tool, each.input, each.answer),
            longest=CALL_MAX,
            lengths=(kept.cut_from(each.input), kept.cut_from(each.answer)),
        )
        for each in calls[:REFUSED_SHOWN]
    ]
    more = len(calls) - len(said)
    return [*said, messages.o40_more(more)] if more else said


def _with_seconds(played: Played) -> str:
    return messages.o30_lost(played.name, played.module, played.run.end, played.run.seconds)


def report(project: Project, named: Path, with_page: bool, say: Say) -> None:
    """Prints the result of the diagnosis whose data files stand in the folder, and writes the page there
    where it is asked for."""
    folder = files.outside(named, project.shut, messages.o10_keep_inside)
    found = gathered(folder, str(project.root))
    if not found.files:
        for line in found.unread:
            say(line)
        raise ConfigurationFailure(messages.o10_no_data(str(folder)))
    say(printed(found))
    waiting = [played.file.name for played in found.runs if played.waits]
    if waiting:
        say(messages.o31_waiting(waiting, str(folder / ANSWERS)))
    say(_written(folder, page(found)) if with_page else messages.o41_no_page(str(folder)))
    forms = Counter(file.form for file in found.files)
    answers = sum(played.word is not None for played in found.runs)
    counts = (forms[Form.CHECKS], forms[Form.SCENARIOS], forms[Form.RUN], answers, len(found.unread))
    say(messages.o33_closing(*counts))


def _written(folder: Path, text: str) -> str:
    """Writes the page under the first name that is free, and gives the line that tells of it. A write that
    fails takes nothing from what was printed."""
    for number in count(1):
        file = folder / ("report.md" if number == 1 else f"report.{number}.md")
        try:
            opened = os.open(file, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        except FileExistsError:
            continue
        except OSError as exc:
            return messages.o34_no_page(str(folder), kept.reason(exc))
        try:
            with os.fdopen(opened, "wb") as page_file:
                page_file.write(text.encode())
        except OSError as exc:
            with suppress(OSError):
                file.unlink()
            return messages.o34_no_page(str(folder), kept.reason(exc))
        break
    return messages.o34_page(str(file))


# ---------------------------------------------------------------- the page


def page(found: Gathered) -> str:
    """The whole page, with a comment in the place of each part that the session writes."""
    slots = messages.o36_advice(), messages.o36_not_advised(), messages.o36_changed()
    return _parts(found, f"\n{messages.o36_mark()}", slots, whole=True) + "\n"


def printed(found: Gathered) -> str:
    """The short form for the screen, which a session can read whole: no comment, and one line in the place of
    each long list that the page holds."""
    return _parts(found, "", (messages.o36_told(),) * 3, whole=False)


def _parts(found: Gathered, mark: str, slots: tuple[str, str, str], whole: bool) -> str:
    """The parts stand in one order, and one with nothing to tell says so. `slots` stand in the place of the
    parts that the session writes. Without `whole`, what is long stands as one line."""
    result, advice, tried, person, silent, changed, statistics, not_told = messages.o36_headings()
    how, checks, scenarios, lost, cost = messages.o36_statistics()
    day = found.each("at")[-1].partition("T")[0]
    to_change, tried_in_a_copy, was_changed = slots
    parts: Sequence[str] = (
        *(messages.o36_title(found.modules, day) + mark, result, " ".join(sentences(found))),
        *(advice, to_change, tried, tried_in_a_copy),
        *(person, _to_a_person(found), silent, _no_evidence(found), changed, was_changed),
        *(statistics, how, _how(found), checks, *_checks(found, whole)),
        *(scenarios, *_scenarios(found, whole)),
        *(lost, *_lost(found), cost, _cost(found), not_told, *_not_told(found, whole)),
    )
    return "\n\n".join(parts)


def _table(head: Sequence[str], rows: Iterable[Sequence[object]]) -> str:
    lines = [head, ["---"] * len(head), *([messages.in_cell(str(cell)) for cell in row] for row in rows)]
    return "\n".join(f"| {' | '.join(line)} |" for line in lines)


def _to_a_person(found: Gathered) -> str:
    rows = [
        (
            *(played.name, f"`{played.module}`", f"`{played.run.end}`: {played.run.seen}"),
            *(played.run.setting or messages.o37_no_setting(), played.answer),
        )
        for played in found.runs
        if runs.goes_to_a_person(played.run)
    ]
    return _table(messages.o37_person(), rows) if rows else messages.o38_nobody()


def _no_evidence(found: Gathered) -> str:
    lines = []
    for number, played in enumerate(found.of(Result.NO_EVIDENCE), start=1):
        answer = "" if played.waits else played.answer if played.word is Word.NO_EVIDENCE else None
        run = played.run
        told = messages.o38_no_evidence(played.name, played.module, run.end, run.seen, answer)
        lines.append(f"{number}. {told}")
    return "\n".join(lines) or messages.o38_all_evidence()


def _how(found: Gathered) -> str:
    projects = sorted({(str(file.held["project"]), str(file.held["commit"])) for file in found.files})
    played = [each.run for each in found.runs]
    versions = {run.claude_code for run in played} or {held.claude_code for held in found.lists.values()}
    readers = {run.reader.model for run in played if run.reader is not None}
    times = found.each("at")
    return "\n".join(
        [
            *(messages.o38_project(*project) for project in projects),
            messages.o38_run_with(
                found.modules,
                found.each("package"),
                sorted(versions - {""}),
                sorted({run.model for run in played} - {""}),
                sorted(readers - {""}),
            ),
            messages.o38_time(times[0], times[-1]),
        ]
    )


def _checks(found: Gathered, whole: bool) -> list[str]:
    if not found.checks:
        return [messages.o29_checks_not_read(len(found.unchecked))]
    rows = []
    for held in found.checks.values():
        n = held.counts
        ran = n.checks - n.stopped - n.idle
        rows.append([n.checks, ran, n.stopped, n.idle, n.finding, n.fact, n.relay])
    table = [[f"`{module}`", *row] for module, row in zip(found.checks, rows, strict=True)]
    if len(table) > 1:
        table.append([messages.o37_all(), *map(sum, zip(*rows, strict=True))])
    said = [_table(messages.o37_checks(), table)]
    for kind, heading in ((Kind.FINDING, messages.o38_findings), (Kind.FACT, messages.o38_facts)):
        seen = [
            messages.o38_seen(each.key, module, each.title, it.what, it.evidence, it.means, it.fix)
            for module, held in found.checks.items()
            for each in held.checks
            for it in each.seen
            if it.kind is kind
        ]
        if seen and kind is Kind.FACT and not whole:
            said.append(messages.o41_facts(len(seen)))
            continue
        said += [heading(bool(seen)), *(["\n".join(seen)] if seen else [])]
    return said


def _scenarios(found: Gathered, whole: bool) -> list[str]:
    said = []
    if found.runs:
        by_result = Counter(played.result for played in found.runs)
        rows: list[tuple[str, int]] = [(result.value, by_result[result]) for result in Result]
        said.append(_table(messages.o37_results(), [*rows, (messages.o37_all(), len(found.runs))]))
    elif not found.lost_run:
        said.append(messages.o29_no_session())
    looked_at = [(module, held) for module, held in found.lists.items() if held.stopped is None]
    reasons = [
        messages.o38_of_module(each.key, module, each.title, each.reason)
        for module, held in looked_at
        for each in held.not_shown
    ]
    if reasons and not whole:
        said.append(messages.o41_not_shown(len(reasons)))
    elif looked_at:
        said += [messages.o38_not_shown(bool(reasons)), *(["\n".join(reasons)] if reasons else [])]
    elif not found.lists and not found.broken_lists:
        said.append(messages.o38_no_list())
    said += _no_list_to_read(found)
    if found.runs:
        said.append(_table(messages.o37_runs(), map(_row, found.runs)) if whole else messages.o41_runs())
    return said


def _no_list_to_read(found: Gathered) -> list[str]:
    """A line for each module whose newest list names no scenario, or was not read."""
    stopped = [
        messages.o39_no_scenario(module, held.stopped)
        for module, held in found.lists.items()
        if held.stopped is not None
    ]
    return [*stopped, *map(messages.o39_list_unread, found.broken_lists)]


def _row(played: Played) -> Sequence[object]:
    run = played.run
    read = messages.o37_model_read(run.by_a_model, run.reader is not None and bool(run.reader.model))
    asked = played.word is not None or played.waits
    return (
        *(played.name, f"`{played.module}`", run.title, f"`{run.end}`", read, f"{run.seconds:.0f}"),
        *(messages.o37_price(run.cost), played.answer if asked else messages.o37_not_asked()),
        played.result,
    )


def _lost(found: Gathered) -> list[str]:
    """The runs in which a session lost time, then the longest ones, where there are more runs than those."""
    listed = [messages.o38_lost(*each) for each in lost_time(found)]
    said = ["\n".join(listed) or messages.o38_no_lost_time()]
    if len(found.runs) > LONGEST:
        by_seconds = sorted(found.runs, key=lambda played: played.run.seconds, reverse=True)
        longest = [messages.o38_lost(_with_seconds(played), ()) for played in by_seconds[:LONGEST]]
        said += [messages.o40_longest(), "\n".join(longest)]
    return said


def _cost(found: Gathered) -> str:
    played = [each.run for each in found.runs]
    sessions = [run.cost for run in played]
    answers = [run.reader.cost for run in played if run.reader is not None and run.reader.model]
    (known, unknown), (read, unread) = _summed(sessions), _summed(answers)
    told = {
        (module, each.key): each.price + (held.reader_price if each.reader else 0)
        for module, held in found.lists.items()
        for each in held.shown
    }
    listed = [told[each.module, each.run.key] for each in found.runs if (each.module, each.run.key) in told]
    lines = [messages.o38_cost(known, unknown, read, unread)]
    if played:
        lines.append(messages.o38_told_before(sum(listed), len(listed), len(played) - len(listed)))
    return "\n".join(lines)


def _summed(costs: Sequence[float | None]) -> tuple[tuple[int, float], int]:
    """How many prices are known, with their sum, and how many are not. One not known is never a zero."""
    known = [cost for cost in costs if cost is not None]
    return (len(known), sum(known)), len(costs) - len(known)


def _not_told(found: Gathered, whole: bool) -> list[str]:
    said: list[str] = []
    ends: dict[tuple[str, str], list[str]] = {}
    for played in found.runs:
        if played.run.answer == Answer.BY_HAND:
            named = messages.o39_of(played.name, played.module)
            ends.setdefault((played.run.end, played.run.seen), []).append(named)
    if ends:
        lines = [messages.o39_end(*end, named) for end, named in sorted(ends.items())]
        said += [messages.o39_not_judged(), "\n".join(lines)]
    if found.stopped():
        said += [messages.o39_stopped(), _did_not_look(found.stopped())]
    if found.idle():
        said += (
            [messages.o39_idle(), _did_not_look(found.idle())]
            if whole
            else [messages.o41_idle(), _by_module(found.idle())]
        )
    if found.not_shown():
        told = messages.o39_not_shown if whole else messages.o41_not_shown
        said.append(told(found.not_shown()))
    said += _no_list_to_read(found)
    said += [
        messages.o39_checks_unread(module) if module in found.broken else messages.o39_no_checks(module)
        for module in found.unchecked
    ]
    if found.unread:
        lines = [f"- {messages.in_markdown(line)}" for line in found.unread]
        said += [messages.o39_unread(), "\n".join(lines)]
    limits = [messages.o39_limit(limit, modules) for limit, modules in found.limits().items()]
    if limits:
        said += [messages.o39_limits(), "\n".join(limits)]
    return [*(said or [messages.o39_nothing()]), messages.o39_feedback()]


def _did_not_look(checks: Sequence[tuple[str, CheckKept, str]]) -> str:
    return "\n".join(
        messages.o38_of_module(each.key, module, each.title, reason) for module, each, reason in checks
    )


def _by_module(checks: Sequence[tuple[str, CheckKept, str]]) -> str:
    """One line for each module, with the keys of its checks."""
    keys: dict[str, list[str]] = {}
    for module, each, _ in checks:
        keys.setdefault(module, []).append(each.key)
    return "\n".join(messages.o41_idle_of(module, held) for module, held in keys.items())


# ---------------------------------------------------------------- the removal


def forget(project: Project, named: Path, say: Say) -> None:
    """Removes what a diagnosis made in the folder, and the folder where it is then empty. What only goes with
    a data file or a page is left where the folder holds none."""
    folder = files.outside(named, project.shut, messages.o10_keep_inside)
    if not folder.is_dir():
        raise ConfigurationFailure(messages.o10_no_data(str(folder)))
    names = files.names(folder, ".")
    unread = {each.name: each.why for each in kept.read(folder)[1]}
    why = {name: _not_ours(folder, name, names, unread) for name in names}
    made = {name for name in names if not why[name] and name != ANSWERS and not name.endswith(".part")}
    removed: set[str] = set()
    for name in sorted(names, key=ANSWERS.__eq__):  # the answers last: they go where one of `made` went
        if why[name]:
            continue
        if not (made & removed if name == ANSWERS else made):
            why[name] = messages.o35_not_alone()
            continue
        try:
            (folder / name).unlink()
        except OSError as exc:
            why[name] = kept.reason(exc)
        else:
            removed.add(name)
    say(messages.o35_removed(str(folder), sorted(removed)))
    left = [(name, reason) for name, reason in why.items() if reason]
    if left:
        say(messages.o35_left(left))
    say(_folder_too(folder, bool(left), bool(removed)))


def _folder_too(folder: Path, holds: bool, was_ours: bool) -> str:
    """Removes the folder where it is empty and held a file of a diagnosis, and gives the line that tells."""
    if holds:
        return messages.o35_folder_stays(str(folder))
    if not was_ours:
        return messages.o35_folder_stays(str(folder), messages.o35_nothing_there())
    try:
        folder.rmdir()
    except OSError as exc:
        return messages.o35_folder_stays(str(folder), kept.reason(exc))
    return messages.o35_folder_gone(str(folder))


def _not_ours(folder: Path, name: str, beside: Sequence[str], unread: Mapping[str, str]) -> str:
    """Why a file is left, or "" for one that a diagnosis made. A person's own file can have such a name too,
    so what stands in it is looked at. `unread` holds the data files that cannot be taken."""
    is_page, told = _PAGE.fullmatch(name) is not None, kept.named(name)
    if not is_page and name != ANSWERS and told is None:
        return messages.o35_strange()
    found = files.thing(folder, name)
    if found is None or found.kind is not files.Kind.FILE:
        return messages.o35_no_plain_file()
    if is_page:
        lines = (files.read(folder, name) or b"").splitlines()
        return "" if lines[1:2] == [messages.o36_mark().encode()] else messages.o35_no_page()
    if told is not None and told.is_part:
        return "" if name.removesuffix(".part") + ".json" in beside else messages.o35_lone_part()
    return unread.get(name, "") if found.size else ""  # an empty one held a number for a run that was killed
