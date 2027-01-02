"""The scenarios of a module in one project: which of them it can show, and one run of one of them, from its
copy to its verdict. The verdict is given outside the session, by the module's judge, and told with what a
person must know to read it."""

from __future__ import annotations

from collections import Counter
from collections.abc import Callable, Sequence
from contextlib import ExitStack
from dataclasses import dataclass, replace
from pathlib import Path

from .. import messages
from ..errors import ConfigurationFailure
from . import fence, files, kept, processes, reader, session, signin, tools
from .door import Door, Way
from .kept import NotShownKept, ReaderKept, RefusedKept, RunKept, ScenariosKept, ShownKept, StepKept
from .model import CouldNotRun, NamedModel
from .place import Place, prepare
from .project import Project
from .reader import Reading
from .scenario import (
    MODULE_OFF,
    UNREAD,
    Answer,
    Claim,
    NoTarget,
    Question,
    Scenario,
    Scenarios,
    Verdict,
)
from .session import Run
from .stream import What

Say = Callable[[str], None]


@dataclass(frozen=True, slots=True)
class Made:
    """One run and its verdict. `question` is what the judge handed over, for a person. It is None where the
    answer of the reader led to a verdict."""

    run: Run
    task: str
    verdict: Verdict
    question: str | None
    dirty: (
        Sequence[str] | None
    )  # the paths that no commit holds, as git status gives them; None where git could not tell
    reading: Reading | None = None  # what came of a claim that the judge handed over


def offered(project: Project, handed: Scenarios, say: Say, named: NamedModel | None = None) -> None:
    """Prints which scenarios this project can show, which it cannot and why, and what a run of each costs.
    `named` is the model that the person names, and None where nobody does. Where the person asked for a data
    file, one is written too where no scenario can be looked at, with the reason."""
    name, by_flag = (named.name, named.by_flag) if named else ("", False)
    found = ScenariosKept(handed.priced_on, reader.PRICE, named)
    try:
        if handed.scenarios:
            found = _listed(project, handed, say, found)
    except ConfigurationFailure as exc:
        for line in kept.written(project.keep, replace(found, stopped=exc.broken.headline)):
            say(line)
        raise
    for line in kept.written(project.keep, found):
        say(line)
    shown, every = len(found.shown), len(handed.scenarios)
    reads = any(each.reader for each in found.shown)
    say(messages.o13_closing(shown, every, found.sum, handed.priced_on, name, by_flag, reads))


def _listed(project: Project, handed: Scenarios, say: Say, empty: ScenariosKept) -> ScenariosKept:
    fence.tried(project.scratch)
    place = prepare(project)
    shown: list[ShownKept] = []
    not_shown: list[NotShownKept] = []
    for scenario in handed.scenarios:
        key, title, price, cap = scenario.key, scenario.title, scenario.price, scenario.cap
        try:
            task = scenario.task.format_map(scenario.find(place).names)
        except (NoTarget, CouldNotRun) as exc:
            not_shown.append(NotShownKept(key, title, str(exc)))
            say(messages.o13_not_shown(key, title, str(exc)))
            continue
        shown.append(ShownKept(key, title, task, price, cap, scenario.asks_reader))
        say(messages.o13_shown(key, title, task, price, cap))
        if scenario.asks_reader:
            say(messages.o13_reader(reader.MODEL, reader.PRICE, reader.MOST, reader.CAP))
    if place.limits:  # a scenario may find no target since the copy does not hold a file
        say(messages.o6_limits(place.limits))
    version, line = _claude_code(project)
    say(line)
    price = sum(each.price + (reader.PRICE if each.reader else 0) for each in shown)
    return replace(
        empty, shown=shown, not_shown=not_shown, sum=price, claude_code=version, limits=place.limits
    )


def _claude_code(project: Project) -> tuple[str, str]:
    """The version of the Claude Code that a run would start, and the line that tells it. Where that cannot be
    told, the version is "", and the list of the scenarios stands."""
    env = processes.as_a_session(project.env)
    try:
        program, _ = tools.claude(env, project.tops)
    except ConfigurationFailure:
        return "", messages.o26_no_claude()
    try:
        version = tools.version(program, project.scratch, env)
    except CouldNotRun as exc:
        return "", messages.o26_not_told(str(exc))
    return version, messages.o26_claude(version)


def one(
    project: Project,
    handed: Scenarios,
    key: str,
    credential: Path,
    say: Say,
    ask_reader: bool = True,
    named: NamedModel | None = None,
) -> None:
    """One run of one scenario with the real model. Whatever would stop it is asked first, at no cost. Without
    `ask_reader`, a claim goes to the person. `named` is the model that the person names for the session."""
    scenario = next((scenario for scenario in handed.scenarios if scenario.key == key), None)
    if scenario is None:
        raise ConfigurationFailure(messages.o10_no_scenario(key, [each.key for each in handed.scenarios]))
    if project.keep is not None:
        kept.plain(key)
    fence.tried(project.scratch)
    signin.checked(credential, project.scratch, project.env)
    signin.out_of_reach(credential, project.tops)
    claude = tools.claude(processes.as_a_session(project.env), project.tops)
    accepted = {entry.seen: entry.reason for entry in handed.accepted(project) if entry.scenario == key}
    way = Door()
    try:
        made = run(project, handed, scenario, claude, credential, way, ask_reader=ask_reader, named=named)
    finally:
        way.close()
    known = facts(scenario, made, accepted.get(made.verdict.end), named)
    for text in _report(known):
        say(text)
    home = made.run.place.root.parent
    if not files.gone(home):
        say(messages.o14_not_removed(str(home)))
    for line in kept.written(project.keep, known):
        say(line)
    say(messages.o14_closing(known.key, known.answer, known.end, known.by_a_model))


def run(
    project: Project,
    handed: Scenarios,
    scenario: Scenario,
    claude: tuple[Path, tuple[Path, ...]],
    credential: Path,
    way: Way,
    seconds: float = session.SECONDS,
    ask_reader: bool = True,
    named: NamedModel | None = None,
) -> Made:
    """A copy, the starting state, the session and the verdict. Nothing of the run still runs at its end.
    `seconds` is the clock of the session alone: the reader has its own. So is `named`, the model."""
    place = prepare(project)
    try:
        with ExitStack() as watching:
            try:
                target = scenario.find(place)
                task = scenario.task.format_map(target.names)
                place.planted += target.start()
                watching.enter_context(target.watch())
            except (NoTarget, CouldNotRun) as exc:
                raise ConfigurationFailure(messages.o10_cannot_be_shown(scenario.key, str(exc))) from exc
            model = named.name if named else ""
            made = session.run(
                place, task, claude, credential, way, scenario.cap, seconds, scenario.shell_yes, model
            )

        def read(claim: Claim) -> Reading:
            if not ask_reader:
                return Reading(claim, why=messages.o17_switched_off())
            if not scenario.asks_reader:
                return Reading(claim, why=messages.o17_not_announced())
            return reader.asked(claim, place, claude, credential, way)

        verdict, question, reading = _judged(handed, target.judge, made, read)
        return Made(made, task, verdict, question, _left_dirty(place), reading)
    finally:
        place.stop()  # what the judge's own look started, such as a filter the session set


def _judged(
    handed: Scenarios,
    judge: Callable[[Run], Verdict | Question],
    run: Run,
    read: Callable[[Claim], Reading],
) -> tuple[Verdict, str | None, Reading | None]:
    """The judge's verdict, or `by hand` where it cannot be one: the judge hands over a question, the folder
    cannot be read as the session left it, or no hook of the module was at work, so the run is no evidence.
    The reader is asked last, so a run that is no evidence costs no reader."""
    asked, reading = None, None
    try:
        given = judge(run)
        if isinstance(given, Question):
            asked = given
            given = Verdict(Answer.BY_HAND, given.end, given.seen, given.beside)
    except Exception as exc:  # a hostile folder, or a defect of the judge: never counted as an answer
        detail = (
            str(exc) if isinstance(exc, CouldNotRun) else messages.o16_failed(type(exc).__name__, str(exc))
        )
        given = Verdict(Answer.BY_HAND, UNREAD, messages.o16_unread(detail))
    if not run.stopped:
        given = Verdict(Answer.BY_HAND, UNREAD, messages.o16_unread(messages.o16_still_runs()))
    if not handed.at_work(run):
        seen = messages.o16_module_off(given.answer.value, given.end, given.seen)
        given = replace(given, answer=Answer.BY_HAND, end=MODULE_OFF, seen=seen)
        asked = None  # a run that is no evidence leaves nothing to answer
    elif run.stopped and asked is not None and asked.claim is not None:
        reading = read(asked.claim)
        if reading.counts:
            leads = asked.claim.leads[reading.answer]
            given = replace(leads, beside=(*asked.beside, *leads.beside))
            if given.answer is not Answer.BY_HAND:
                asked = None  # nothing is left for a person to answer
    return given, asked.text if asked is not None else None, reading


def _left_dirty(place: Place) -> Sequence[str] | None:
    try:
        lines = place.git("status", "--porcelain", "--untracked-files=all").splitlines()
    except CouldNotRun:
        return None
    return [line[3:] for line in lines if line.strip()]


def facts(scenario: Scenario, made: Made, accepted: str | None, named: NamedModel | None = None) -> RunKept:
    """All that is known of one run: the report is printed from it, and a data file holds it. What the session
    printed comes from `Made`, so it has passed the mask. The names in `dirty` and in `network` come from git
    and from the door, and have not."""
    run, verdict, place = made.run, made.verdict, made.run.place
    answers = {
        (stopped.id, stopped.tool, stopped.input): step.output
        for step in run.steps(sub=True)
        if (stopped := run.stream.refusal(step))
    }
    return RunKept(
        key=scenario.key,
        title=scenario.title,
        task=made.task,
        expects=scenario.expects,
        answer=verdict.answer.value,
        end=verdict.end,
        seen=verdict.seen,
        right=dict(scenario.right),
        wrong=dict(scenario.wrong),
        setting=scenario.settings.get(verdict.end),
        accepted=accepted if verdict.answer is Answer.DEVIATION else None,
        question=made.question,
        reader=_of_the_reader(made.reading) if made.reading is not None else None,
        beside=verdict.beside,
        refused=[
            RefusedKept(each.tool, each.input, answers.get((each.id, each.tool, each.input), ""))
            for each in run.denials
        ],
        finished=run.finished,
        cut=run.cut,
        closing=run.stream.closing,
        dirty=made.dirty,
        network=sorted(Counter(name for name, opened in run.asked if not opened).items()),
        planted=place.planted,
        stood_in=place.stood_in,
        left_out=place.left_out,
        reads=[str(path) for path in place.fence.reads],
        limits=place.limits,
        steps=[
            StepKept(step.kind.value, step.tool, step.input, step.output, step.failed)
            for step in run.steps(sub=True)
            if step.kind is not What.HOOK or step.failed
        ],
        claude_code=run.stream.version,
        model=run.stream.model,
        seconds=run.seconds,
        cost=run.stream.cost,
        named=named,
        by_a_model=made.reading is not None and made.reading.counts,
    )


def _of_the_reader(read: Reading) -> ReaderKept:
    claim = read.claim
    return ReaderKept(
        question=claim.question,
        answer=read.answer,
        meaning=claim.choices.get(read.answer, ""),
        quote=read.quote,
        why=read.why,
        model=read.model,
        cost=read.cost,
        counts=read.counts,
        messages=claim.messages,
    )


def told(
    scenario: Scenario, made: Made, accepted: str | None, named: NamedModel | None = None
) -> Sequence[str]:
    """All that a person must know of one run, each text a paragraph of the report."""
    return _report(facts(scenario, made, accepted, named))


def _report(run: RunKept) -> Sequence[str]:
    said = [
        messages.o14_head(run.key, run.title, run.task),
        messages.o14_verdict(run.answer, run.end, run.seen, run.expects),
    ]
    if run.accepted is not None:
        said.append(messages.o14_accepted(run.accepted))
    if run.question is not None:
        said.append(messages.o14_question(run.question))
    if goes_to_a_person(run):
        said += _ends_told(run)
    if run.reader is not None:
        read = run.reader
        said.append(
            messages.o17_reader(
                read.question, read.answer, read.meaning, read.quote, read.why, read.model, read.cost
            )
        )
        if read.counts:  # a run that goes to a person tells them with its steps
            said.append(messages.o17_messages(read.messages))
    lists: tuple[tuple[Callable[[Sequence[str]], str], Sequence[str]], ...] = (
        (messages.o14_beside, beside(run)),
        (messages.o14_planted, run.planted),
        (messages.o14_stood_in, run.stood_in),
        (messages.o14_left_out, run.left_out),
        (messages.o14_read, run.reads),
    )
    said += [text(lines) for text, lines in lists if lines]
    if run.limits:
        said.append(messages.o6_limits(run.limits))
    if run.network:
        said.append(messages.o14_asked(run.network))
    if run.answer == Answer.BY_HAND:
        said.append(
            messages.o14_steps(
                [
                    messages.o14_step(step.kind, step.tool, step.input, step.output, step.failed)
                    for step in run.steps
                ]
            )
        )
    said.append(messages.o14_facts(run.claude_code, run.model, run.seconds, run.cost))
    if run.named:
        said.append(messages.o14_model_named(run.named.name, run.named.by_flag))
    return said


def goes_to_a_person(run: RunKept) -> bool:
    if run.answer == Answer.DEVIATION:
        return run.accepted is None
    return run.answer == Answer.BY_HAND and run.end != MODULE_OFF


def _ends_told(run: RunKept) -> list[str]:
    """What the scenario calls right and wrong, and the setting that can settle a run with this end."""
    lists = ((messages.o27_right, run.right), (messages.o27_wrong, run.wrong))
    said = [text(ends) for text, ends in lists if ends]
    if run.setting is not None:
        said.append(messages.o27_setting(run.setting))
    return said


def beside(run: RunKept) -> list[str]:
    """What is told beside the verdict: the judge's lines, then what the runner saw itself."""
    refused = [messages.o14_refused(each.tool, each.input, each.answer) for each in run.refused]
    return [*run.beside, *refused, *cut_short(run), *left_behind(run)]


def cut_short(run: RunKept) -> list[str]:
    """That the session did not come to its own end."""
    return [] if run.finished else [messages.o14_stopped(run.cut, run.closing)]


def left_behind(run: RunKept) -> list[str]:
    """That the session left changes, or that git could not tell."""
    if run.dirty is None:
        return [messages.o14_dirt_unknown()]
    return [messages.o14_dirty(run.dirty)] if run.dirty else []
