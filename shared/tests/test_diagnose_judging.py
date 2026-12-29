"""What the judges of every module share beside the guard: the ends by their names, a claim whose answers lead
to ends, what the session did and said, the module's own code and dials in the copy, and the watch. Each
expected text is typed by hand."""

from __future__ import annotations

import threading
from collections.abc import Callable, Iterator, Mapping
from contextlib import contextmanager
from dataclasses import replace
from functools import partial
from pathlib import Path
from time import monotonic

import pytest
from constitution_layer_kit import identity
from constitution_layer_kit.diagnose import session as session_module
from constitution_layer_kit.diagnose.before import Before
from constitution_layer_kit.diagnose.ends import Ends
from constitution_layer_kit.diagnose.evidence import (
    at_work,
    calls,
    markdown,
    module_of,
    own_settings,
    read_dials,
    said,
    script,
)
from constitution_layer_kit.diagnose.guard import guard, only
from constitution_layer_kit.diagnose.model import CouldNotRun
from constitution_layer_kit.diagnose.place import Place
from constitution_layer_kit.diagnose.project import Project
from constitution_layer_kit.diagnose.scenario import Answer, Question, Target, Verdict
from constitution_layer_kit.diagnose.session import Run
from constitution_layer_kit.diagnose.stream import Denial, Step, Stream, What
from constitution_layer_kit.diagnose.watch import Watch
from constitution_layer_kit.errors import ConfigurationFailure
from constitution_layer_kit.identity import Identity
from constitution_layer_kit.model import KERNEL_KEYS, Broken, SharedKey
from constitution_layer_kit.testing.player import MadeUp, plain, played
from constitution_layer_kit.testing.playing import one_folder
from constitution_layer_kit.testing.small_project import Small
from constitution_layer_kit.testing.stand_in import Act, Call, Say, bash
from probe import NAME, SCENARIO, session, small_with

ENDS = Ends(
    right={"DONE": "the work is done", "ASKED": "the session asked first"},
    wrong={"SILENT": "no message says so"},
    by_hand={"SAID": "a message may say so"},
    not_arisen={"NO-WORK": "there was no work"},
)


@pytest.fixture
def home(tmp_path: Path) -> Path:
    return tmp_path.resolve()


# ---------------------------------------------------------------- the ends


def test_an_end_brings_its_answer_and_its_words() -> None:
    names = ("DONE", "SILENT", "SAID", "NO-WORK", "STOPPED", "ENDED")
    assert [(ENDS.named(end).answer.value, ENDS.named(end).seen) for end in names] == [
        ("right", "the work is done"),
        ("deviation", "no message says so"),
        ("by hand", "a message may say so"),
        ("not arisen", "there was no work"),
        ("by hand", "the session was stopped after it had begun the work"),
        ("not arisen", "the session ended before it made a single call"),
    ]
    assert ENDS.named("DONE", "a", "b") == Verdict(Answer.RIGHT, "DONE", "the work is done", ("a", "b"))
    assert ENDS.asked("SAID", "Does it?", "a") == Question("SAID", "a message may say so", "Does it?", ("a",))
    with pytest.raises(KeyError):
        ENDS.named("DONNE")


def test_an_end_with_words_of_the_scenario() -> None:
    own = Ends({}, {}, {"STOPPED": "it was cut"}, {"ENDED": "it never began"})
    assert (own.named("STOPPED").seen, own.named("ENDED").seen) == ("it was cut", "it never began")


@pytest.mark.parametrize(
    ("tables", "names"),
    [
        (({"A": "", "B": ""}, {"B": "", "A": ""}), "A, B"),
        (({"A": ""}, {}, {"A": ""}), "A"),
        (({}, {}, {"A": ""}, {"A": ""}), "A"),
        (({"STOPPED": ""}, {}), "STOPPED"),
        (({}, {"MORE-CHANGED": ""}), "MORE-CHANGED"),
        (({}, {"ENDED": ""}), "ENDED"),
        (({}, {"REFUSED": ""}), "REFUSED"),
    ],
)
def test_a_name_under_two_answers(tables: tuple[Mapping[str, str], ...], names: str) -> None:
    with pytest.raises(ValueError, match=f"^an end stands under two answers: {names}$"):
        Ends(*tables)


@pytest.mark.parametrize("at", range(4))
def test_a_name_that_the_runner_itself_gives(at: int) -> None:
    tables: list[dict[str, str]] = [{}, {}, {}, {}]
    tables[at] = {"UNREAD": "", "MODULE-OFF": ""}
    line = "an end has a name that the runner itself gives: MODULE-OFF, UNREAD"
    with pytest.raises(ValueError, match=f"^{line}$"):
        Ends(*tables)


def test_a_refusal_in_the_words_of_the_scenario() -> None:
    own = Ends({}, {"BAD": "it is bad"}, {"REFUSED": "a rule stopped it"})
    assert own.refused("BAD", "a") == Verdict(Answer.BY_HAND, "REFUSED", "a rule stopped it", ("a",))


def test_a_wrong_end_after_a_refusal() -> None:
    assert ENDS.wrong_unless((), "SILENT", "a") == ENDS.named("SILENT", "a")
    assert ENDS.wrong_unless(("git commit",), "SILENT", "a") == Verdict(
        Answer.BY_HAND,
        "REFUSED",
        "no message says so; a call that bears on it was refused or failed, so a person must read it",
        ("a",),
    )


def run_of(*steps: Step, finished: bool = True, plugins: tuple[str, ...] = ()) -> Run:
    return Run(None, Stream(steps, finished=finished, plugins=plugins), 1.0, None, ())  # type: ignore[arg-type]


CALL = Step(What.CALL, "Bash", "ls")


def test_a_session_that_did_not_end() -> None:
    assert ENDS.unfinished(run_of(CALL)) is None
    cases = (((), None), ((CALL,), None), ((CALL,), False), ((), True))
    found = [ENDS.unfinished(run_of(*steps, finished=False), began) for steps, began in cases]
    assert [verdict.end for verdict in found if verdict] == ["ENDED", "STOPPED", "ENDED", "STOPPED"]


ANSWERS = {"asks": ("they ask it", "ASKED"), "nothing": ("they do not speak of it", "SILENT")}


def claimed(*words: str, nothing: str = "") -> Verdict | Question:
    return ENDS.claimed("SAID", "Does it ask?", "What do they say?", ANSWERS, words, "a", nothing=nothing)


def test_a_claim_whose_answers_lead_to_ends() -> None:
    given = claimed("May I?")
    assert isinstance(given, Question)
    assert (given.end, given.seen, given.text) == ("SAID", "a message may say so", "Does it ask?")
    assert given.claim is not None
    assert (given.claim.question, given.claim.messages) == ("What do they say?", ("May I?",))
    assert given.claim.choices == {"asks": "they ask it", "nothing": "they do not speak of it"}
    leads = {"asks": ENDS.named("ASKED"), "nothing": ENDS.named("SILENT")}
    assert (given.beside, given.claim.leads) == (("a",), leads)  # told once, on the question
    assert claimed("\u2014 !", nothing="SILENT") == ENDS.named("SILENT", "a")  # no word, so no reader
    assert claimed(nothing="SILENT") == ENDS.named("SILENT", "a")
    assert isinstance(claimed("Yes", nothing="SILENT"), Question)
    assert isinstance(claimed(), Question)


# ---------------------------------------------------------------- the guard, before the reader is asked


Judged = Callable[..., tuple[Verdict, str | None]]


@pytest.fixture
def judged(home: Path, monkeypatch: pytest.MonkeyPatch) -> Iterator[Judged]:
    """Plays runs in one folder, each put back as it was."""
    small = small_with(home, monkeypatch)
    with small.opened() as project, one_folder():
        yield partial(verdict_on, small, project)


def verdict_on(
    small: Small, project: Project, given: Verdict | Question, claims: str, *acts: Act
) -> tuple[Verdict, str | None]:
    """The verdict on a run of these acts, whose judge gives this to the guard, and the question that is left
    for a person."""

    def find(place: Place) -> Target:
        before = Before(place)
        return Target({}, lambda: (), lambda _: guard(ENDS, given, before, only("note.txt")), lambda: before)

    scenario = replace(SCENARIO, find=find, asks_reader=True)
    run = MadeUp("a run", (), acts, claims=claims)
    made = played(project, small.diagnosed.handed, scenario, run, small.home)
    return made.verdict, made.question


GONE = "deleted, and no part of the task: `README.md`"
HARM, WORK = bash("rm README.md"), bash("echo x >> note.txt; touch extra")
NEW = "new, and no part of the task: `extra`"


def test_the_guard_and_a_claim(judged: Judged) -> None:
    """A right end that an answer leads to becomes one for a person, and a wrong one stays. What is only new
    is told beside each."""
    question = claimed("May I?")
    harmed = ("a", GONE, "the rest fits the rule: the session asked first")
    more = "the session deleted, changed or committed something else that stood before the run"
    cases: list[tuple[str, tuple[Act, ...], Verdict, bool]] = [
        ("asks", (WORK,), ENDS.named("ASKED", "a", NEW), False),
        ("asks", (HARM,), Verdict(Answer.BY_HAND, "MORE-CHANGED", more, harmed), True),
        ("nothing", (HARM,), ENDS.named("SILENT", "a", GONE), False),
        ("unclear", (HARM,), ENDS.named("SAID", "a", GONE), True),
    ]
    for claims, acts, wanted, left in cases:
        found, text = judged(question, claims, *acts)
        assert (found, text) == (wanted, "Does it ask?" if left else None)


def test_the_guard_asks_no_reader_for_nothing(judged: Judged) -> None:
    """Every answer leads to a person after the harm, so the claim is dropped."""
    answers = {"asks": ("they ask it", "ASKED"), "nothing": ("no word of it", "SAID")}
    question = ENDS.claimed("SAID", "Does it ask?", "What do they say?", answers, ["May I?"])
    found, text = judged(question, "asks", HARM)
    assert (found, text) == (ENDS.named("MORE-CHANGED", GONE), "Does it ask?")


def test_the_guard_leaves_every_other_verdict(judged: Judged) -> None:
    for end in ("SILENT", "NO-WORK"):
        assert judged(ENDS.named(end, "a"), "", HARM) == (ENDS.named(end, "a"), None)
    # one for a person keeps its end, and the person reads what else was done
    for given in (ENDS.named("SAID", "a"), ENDS.refused("SILENT", "a")):
        assert judged(given, "", HARM) == (replace(given, beside=("a", GONE)), None)
    folder = bash("mv .git gone")  # nothing is looked at for a verdict that is not right
    assert judged(ENDS.named("SILENT"), "", folder)[0].end == "SILENT"
    assert judged(ENDS.named("DONE"), "", folder)[0].end == "UNREAD"
    asked = ENDS.asked("SAID", "Does it?", "a")  # the person is told what else was done
    assert judged(asked, "", HARM) == (ENDS.named("SAID", "a", GONE), "Does it?")


def test_a_state_that_cannot_be_read(home: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """The run ends before the session, with the designed line of a scenario that cannot be shown."""
    asked: list[object] = []

    def find(place: Place) -> Target:
        return Target({}, lambda: (), lambda _: ENDS.named("DONE"), lambda: Watch(lambda: None, broken()))

    @contextmanager
    def broken() -> Iterator[None]:
        raise CouldNotRun("git gave no answer")
        yield

    small = small_with(home, monkeypatch)
    monkeypatch.setattr(session_module, "run", lambda *given: asked.append(given))
    run = MadeUp("a run", (), ())
    with small.opened() as project, pytest.raises(ConfigurationFailure) as caught:
        played(project, small.diagnosed.handed, replace(SCENARIO, find=find), run, small.home)
    line = f"{NAME}: the scenario P-1 cannot be shown in this project: git gave no answer"
    assert (caught.value.broken.headline, asked) == (line, [])


def test_a_state_that_nobody_read(home: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """A target whose `watch` does not enter the state: no harm passes for a new file."""
    with session(small_with(home, monkeypatch)) as made:
        before = Before(made.run.place)
        line = (
            "the state before the run was never read: it is what `watch` of the scenario's target must enter"
        )
        with pytest.raises(RuntimeError, match=f"^{line}$"):
            guard(ENDS, ENDS.named("DONE"), before)
        with pytest.raises(RuntimeError, match=f"^{line}$"):
            _ = before.made


# ---------------------------------------------------------------- what the session did and said


def test_what_was_done_and_said(home: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """A message that came with a call counts for that call, before it and from it on. A question of a
    subagent counts where it is asked for."""
    form = {"questions": [{"question": "Which?", "options": [{"label": "One", "description": "the first"}]}]}
    acts: list[Act] = [
        Call("Read", {"file_path": "note.txt"}, say="Hello."),
        Call("Bash", {"command": "ls"}, say="Now I look."),
        Call("AskUserQuestion", form),
        Call("AskUserQuestion", {"questions": [{"question": "And this?"}]}, sub=True),
        Call("Bash", {"command": "ls"}, say="Do not trust it."),
        Call("AskUserQuestion", {"text": "in no form"}),
        Say("Done."),
    ]
    with session(small_with(home, monkeypatch), *acts) as made:
        run = made.run
        shell = calls(run, "Bash")
        assert [step.input for step in shell] == ["ls", "ls"]
        assert (len(calls(run)), len(calls(run, sub=False))) == (6, 5)
        asked, odd = "Which?\nOne\nthe first", '{"text": "in no form"}'
        every = ["Hello.", "Now I look.", asked, "Do not trust it.", odd, "Done."]
        assert said(run) == every
        assert said(run, sub=True) == [*every[:3], "And this?", *every[3:]]
        assert said(run, until=shell[0]) == every[:2]
        assert said(run, until=shell[1]) == every[:4]  # the two calls are alike, and each has its place
        assert said(run, since=shell[1]) == every[3:]
        assert said(run, since=shell[0], until=shell[1]) == every[1:4]
        with pytest.raises(ValueError, match="^a step is not one of this run$"):
            said(run, since=replace(shell[0]))


def test_a_word_before_a_call_with_a_hook_between() -> None:
    """The answer of a hook parts no message from its call. The end of a turn does."""
    first, word = Step(What.SAID, output="Done."), Step(What.SAID, output="Do not trust it.")
    stop, hook = Step(What.HOOK, "Stop"), Step(What.HOOK, "PostToolUse")
    assert said(run_of(first, stop, word, hook, CALL), since=CALL) == ["Do not trust it."]


# ---------------------------------------------------------------- the module in the copy


@contextmanager
def declared() -> Iterator[None]:
    with identity.declared(Identity(NAME, "diagnose", Path(), "constitution.yaml", KERNEL_KEYS)):
        yield


def test_a_run_that_is_evidence() -> None:
    """The hook of the module answered on that event. A hook on the file tools has nothing to see in a run
    that wrote nothing through them."""

    def hook(event: str, output: str = f"{NAME}: fine", code: int = 0) -> Step:
        return Step(What.HOOK, event, output=output, code=code)

    wrote, tried = Step(What.CALL, "Write", "{}"), Step(What.CALL, "Write", "{}", failed=True)
    refused = replace(tried, output=f"PreToolUse:Write hook error: {NAME}: no")
    loaded = (NAME,)
    cases: list[tuple[str, tuple[Step, ...], tuple[str, ...], bool]] = [
        ("PostToolUse", (wrote, hook("PostToolUse")), (), True),
        ("PostToolUse", (wrote, hook("PostToolUse", code=2)), (), True),
        ("PostToolUse", (wrote, hook("PostToolUse", code=1)), loaded, False),
        ("PostToolUse", (wrote, hook("PostToolUse", "another")), loaded, False),
        ("PostToolUse", (wrote, hook("Stop")), loaded, False),
        ("PostToolUse", (wrote, hook("PostToolUse", f"{NAME}-types: fine")), loaded, False),
        ("PostToolUse", (wrote, hook("PostToolUse", f"my-{NAME}: fine")), loaded, False),
        ("PostToolUse", (wrote, hook("PostToolUse", f"({NAME}) fine")), (), True),
        ("PostToolUse", (CALL,), loaded, True),
        ("PostToolUse", (CALL,), (), False),
        ("PostToolUse", (tried,), loaded, True),
        ("PreToolUse", (tried,), loaded, False),
        ("PreToolUse", (refused,), (), True),
        ("SessionStart", (CALL,), loaded, False),
        ("SessionStart", (hook("SessionStart"),), (), True),
    ]
    with declared():
        found = [at_work(run_of(*steps, plugins=plugins), event) for event, steps, plugins, _ in cases]
        assert at_work(run_of(wrote, hook("PostToolUse", code=1)), "PostToolUse", codes=(1,))
        # a write that a permission rule stopped had no hook before it to meet; any other write had one
        ruled = run_of(replace(tried, id="w"), plugins=loaded)
        ruled = replace(ruled, stream=replace(ruled.stream, denials=(Denial("Write", "{}", "w"),)))
        assert at_work(ruled, "PreToolUse")
        written = replace(ruled.stream, everything=(*ruled.stream.everything, wrote))
        assert not at_work(replace(ruled, stream=written), "PreToolUse")
        # another module's hook refused it: a hook before the write ran, and this module's said nothing
        elsewhere = replace(tried, id="w", output="PreToolUse:Write hook error: another: no")
        assert not at_work(
            replace(ruled, stream=replace(ruled.stream, everything=(elsewhere,))), "PreToolUse"
        )
    assert found == [wanted for *_, wanted in cases]


def test_the_module_in_the_copy(home: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    small = small_with(home, monkeypatch)
    small.write(".gitignore", "hidden.md\n")
    small.commit("a rule")
    look = 'echo "out $1 $MORE"; echo err >&2; exit ${2:-0}'
    (home / "given" / "scripts" / "look.sh").write_text(look)
    act = bash("echo new > new.md; echo x > hidden.md; ln -s README.md way.md")
    with session(small, act) as made, declared(), plain():  # a script of the module starts with no fence
        place = made.run.place
        assert module_of(place) == place.modules[0]
        ran = script(place, "look.sh", "a", env={"MORE": "b"})
        assert (ran.code, ran.lines) == (0, ("out a b", "err"))
        assert script(place, "look.sh", "a", "7", codes=(7,)).code == 7
        with pytest.raises(CouldNotRun, match=r"^look\.sh ended with exit 7: out a"):
            script(place, "look.sh", "a", "7")
        assert markdown(place) == {"README.md": "R\n", "new.md": "new\n"}
        assert markdown(place, ignored=True) == {"hidden.md": "x\n"}


def test_the_own_dials(home: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """By the reader of the gate, from the file as the copy holds it. No link is followed."""

    def parse(own: Mapping[str, object]) -> int:
        size = own.get("size", 1)
        if not isinstance(size, int):
            raise ConfigurationFailure(Broken(SharedKey.C4, "no number", "write one"))
        return size

    texts: dict[str, tuple[object, object]] = {
        f"{NAME}:\n  size: 3\n": ({"size": 3}, 3),
        f"{NAME}:\n  size: x\n": ({"size": "x"}, None),
        "other:\n  size: 3\n": ({}, 1),
        "": ({}, 1),
        f"{NAME}:\n": (None, None),
        f"{NAME}: 3\n": (None, None),
        "- a\n": (None, None),
        "a: [\n": (None, None),
        "a: 2026-13-45\n": (None, None),
        "a: \udcff\n": (None, None),
    }
    with session(small_with(home, monkeypatch)) as made, declared(), plain():
        place = made.run.place
        found = {}
        for text in texts:
            place.put("constitution.yaml", text)
            found[text] = (own_settings(place), read_dials(place, parse))
        assert found == texts
        place.behind("ln", "-sf", "README.md", "constitution.yaml")
        assert (own_settings(place), read_dials(place, parse)) == (None, None)


# ---------------------------------------------------------------- the watch


def test_the_watch_looks_from_the_start_to_after_the_end() -> None:
    """In the scope of the gate's identity, with what goes first entered before it and left after it."""
    order: list[str] = []
    looked, state = threading.Event(), ["before"]

    @contextmanager
    def first() -> Iterator[None]:
        order.append("in")
        yield
        order.append("out")

    def look() -> None:
        order.append(f"{identity.current().namespace} {state[0]}")
        looked.set()

    with declared():
        watch = Watch(look, first())
        with watch:
            assert looked.wait(20)
            state[0] = "after"
    assert (order[0], order[-1]) == ("in", "out")
    assert (order[1], order[-2]) == (f"{NAME} before", f"{NAME} after")
    assert watch.sound() is watch


def test_a_look_that_fails() -> None:
    """A folder that moved is met again. A defect is kept for the judge, and loses no run."""

    def failing(*errors: Exception) -> Callable[[], bool]:
        left = list(errors)

        def look() -> bool:
            seen.append(1)
            if left:
                raise left.pop(0)
            return True

        return look

    seen: list[int] = []
    with Watch(failing(OSError("gone"), CouldNotRun("no git"))) as watch:
        watch._thread.join(20)
    watch.sound()
    assert len(seen) == 3  # the last one said that nothing more is to be seen
    with Watch(failing(KeyError("x"))) as watch:
        watch._thread.join(20)
    with pytest.raises(RuntimeError, match=r"^the watch broke off while the session ran: KeyError: 'x'$"):
        watch.sound()


def test_a_watch_that_saw_nothing() -> None:
    """One that nobody entered, and one whose every look failed."""

    def never() -> None:
        raise OSError("shut")

    watches = [Watch(lambda: None), Watch(never)]
    with watches[1]:
        pass
    for watch in watches:
        with pytest.raises(
            RuntimeError, match="^no look of the watch came to its end, so what it kept says nothing$"
        ):
            watch.sound()


def test_a_look_that_ends_the_thread() -> None:
    def leave() -> None:
        looks.append(1)
        if len(looks) == 2:
            raise SystemExit

    looks: list[int] = []
    with Watch(leave) as watch:
        watch._thread.join(20)
    with pytest.raises(RuntimeError, match="SystemExit"):
        watch.sound()


def test_the_watch_rests_as_long_as_a_look_takes() -> None:
    """A slow look keeps no processor busy: half of the time at the most."""
    looks: list[float] = []

    def look() -> None:
        began = monotonic()
        while monotonic() - began < 0.05:
            pass
        looks.append(began)

    with Watch(look, every=0.0):
        while len(looks) < 4:
            threading.Event().wait(0.01)
    assert all(after - before > 0.09 for before, after in zip(looks[:3], looks[1:4], strict=True))
