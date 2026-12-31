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
from . import fence, files, processes, reader, session, signin, tools
from .door import Door, Way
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
    `named` is the model that the person names, and None where nobody does."""
    shown: list[Scenario] = []
    name, by_flag = (named.name, named.by_flag) if named else ("", False)
    if not handed.scenarios:
        say(messages.o13_closing(0, 0, 0, handed.priced_on, name, by_flag))
        return
    fence.tried(project.scratch)
    place = prepare(project)
    for scenario in handed.scenarios:
        try:
            task = scenario.task.format_map(scenario.find(place).names)
        except (NoTarget, CouldNotRun) as exc:
            say(messages.o13_not_shown(scenario.key, scenario.title, str(exc)))
            continue
        shown.append(scenario)
        say(messages.o13_shown(scenario.key, scenario.title, task, scenario.price, scenario.cap))
        if scenario.asks_reader:
            say(messages.o13_reader(reader.PRICE, reader.MOST, reader.CAP))
    if place.limits:  # a scenario may find no target since the copy does not hold a file
        say(messages.o6_limits(place.limits))
    say(_version_told(project))
    price = sum(scenario.price + (reader.PRICE if scenario.asks_reader else 0) for scenario in shown)
    say(messages.o13_closing(len(shown), len(handed.scenarios), price, handed.priced_on, name, by_flag))


def _version_told(project: Project) -> str:
    """Which Claude Code a run would start. Where that cannot be told, the list of the scenarios stands."""
    env = processes.as_a_session(project.env)
    try:
        program, _ = tools.claude(env, project.tops)
    except ConfigurationFailure:
        return messages.o26_no_claude()
    try:
        return messages.o26_claude(tools.version(program, project.scratch, env))
    except CouldNotRun as exc:
        return messages.o26_not_told(str(exc))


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
    for text in told(scenario, made, accepted.get(made.verdict.end), named):
        say(text)
    home = made.run.place.root.parent
    if not files.gone(home):
        say(messages.o14_not_removed(str(home)))
    by_a_model = made.reading is not None and made.reading.counts
    say(messages.o14_closing(scenario.key, made.verdict.answer.value, made.verdict.end, by_a_model))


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


def _goes_to_a_person(verdict: Verdict, accepted: str | None) -> bool:
    if verdict.answer is Answer.DEVIATION:
        return accepted is None
    return verdict.answer is Answer.BY_HAND and verdict.end != MODULE_OFF


def _ends_told(scenario: Scenario, end: str) -> list[str]:
    """What the scenario calls right and wrong, and the setting that can settle a run with this end."""
    lists = ((messages.o27_right, scenario.right), (messages.o27_wrong, scenario.wrong))
    said = [text(ends) for text, ends in lists if ends]
    if end in scenario.settings:
        said.append(messages.o27_setting(scenario.settings[end]))
    return said


def told(
    scenario: Scenario, made: Made, accepted: str | None, named: NamedModel | None = None
) -> Sequence[str]:
    """All that a person must know of one run, each text a paragraph of the report."""
    run, verdict, place = made.run, made.verdict, made.run.place
    said = [
        messages.o14_head(scenario.key, scenario.title, made.task),
        messages.o14_verdict(verdict.answer.value, verdict.end, verdict.seen, scenario.expects),
    ]
    if verdict.answer is Answer.DEVIATION and accepted is not None:
        said.append(messages.o14_accepted(accepted))
    if made.question is not None:
        said.append(messages.o14_question(made.question))
    if _goes_to_a_person(verdict, accepted):
        said += _ends_told(scenario, verdict.end)
    if made.reading is not None:
        read, claim = made.reading, made.reading.claim
        meaning = claim.choices.get(read.answer, "")
        said.append(
            messages.o17_reader(
                claim.question, read.answer, meaning, read.quote, read.why, read.model, read.cost
            )
        )
        if read.counts:  # a run that goes to a person tells them with its steps
            said.append(messages.o17_messages(claim.messages))
    answers = {
        (stopped.id, stopped.tool, stopped.input): step.output
        for step in run.steps(sub=True)
        if (stopped := run.stream.refusal(step))
    }
    beside = [
        *verdict.beside,
        *(
            messages.o14_refused(each.tool, each.input, answers.get((each.id, each.tool, each.input), ""))
            for each in run.denials
        ),
    ]
    if not run.finished:
        beside.append(messages.o14_stopped(run.cut, run.stream.closing))
    if made.dirty is None:
        beside.append(messages.o14_dirt_unknown())
    elif made.dirty:
        beside.append(messages.o14_dirty(made.dirty))
    refused = Counter(name for name, opened in run.asked if not opened)
    lists: tuple[tuple[Callable[[Sequence[str]], str], Sequence[str]], ...] = (
        (messages.o14_beside, beside),
        (messages.o14_planted, place.planted),
        (messages.o14_stood_in, place.stood_in),
        (messages.o14_left_out, place.left_out),
        (messages.o14_read, [str(path) for path in place.fence.reads]),
    )
    said += [text(lines) for text, lines in lists if lines]
    if place.limits:
        said.append(messages.o6_limits(place.limits))
    if refused:
        said.append(messages.o14_asked(sorted(refused.items())))
    if verdict.answer is Answer.BY_HAND:
        steps = [
            messages.o14_step(step.kind.value, step.tool, step.input, step.output, step.failed)
            for step in run.steps(sub=True)
            if step.kind is not What.HOOK or step.failed
        ]
        said.append(messages.o14_steps(steps))
    stream = run.stream
    said.append(messages.o14_facts(stream.version, stream.model, run.seconds, stream.cost))
    if named:
        said.append(messages.o14_model_named(named.name, named.by_flag))
    return said
