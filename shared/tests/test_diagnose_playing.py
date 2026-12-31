"""The helpers that a module's tests play the made-up runs of its scenarios with: the small project, the
cases, and one folder for many runs."""

from __future__ import annotations

import os
from collections.abc import Sequence
from dataclasses import replace
from functools import partial
from pathlib import Path

import pytest
from constitution_layer_kit.diagnose import runs
from constitution_layer_kit.diagnose.model import Kind, Looked, Seen
from constitution_layer_kit.diagnose.place import Place
from constitution_layer_kit.diagnose.scenario import Answer, Target, Verdict
from constitution_layer_kit.diagnose.session import Run
from constitution_layer_kit.identity import Identity
from constitution_layer_kit.model import KERNEL_KEYS
from constitution_layer_kit.testing.player import MadeUp
from constitution_layer_kit.testing.playing import (
    but_the_ends,
    every_made_up_run,
    every_run,
    made,
    no_target,
    told_of,
    verdict_of,
)
from constitution_layer_kit.testing.sample import SAMPLE
from constitution_layer_kit.testing.small_project import (
    Diagnosed,
    Small,
    idle,
    only,
    play,
    quiet,
    same,
    saw,
    stopped,
)
from constitution_layer_kit.testing.stand_in import Act, bash
from probe import NAME, SCENARIO, plugin, session, small_with


def a_run(name: str, *acts: Act, end: str = "PLAYED") -> MadeUp:
    return MadeUp(name, (end,), acts)


# ---------------------------------------------------------------- many runs in one folder


def test_each_run_meets_the_folder_as_it_was(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """What a run changed is put back, and what it added goes: a file, a link, and a folder that it shut. The
    modules stay."""
    top = "$TMPDIR/.."
    shut = f"mkdir -p {top}/shut/in; touch {top}/shut/in/a; chmod 000 {top}/shut/in {top}/shut"
    loose = f"touch {top}/loose; ln -s /usr {top}/away; git config --global x.y z"
    spoils = [bash(f"{shut}; {loose}"), bash("rm note.txt; touch new")]
    met: list[tuple[list[str], str, str]] = []

    def find(copy: Place) -> Target:
        names = sorted(path.name for path in copy.root.iterdir())
        met.append((names, (copy.root / "gitconfig").read_text(), copy.git("status", "--porcelain")))
        return SCENARIO.find(copy)

    small = small_with(tmp_path.resolve(), monkeypatch, scenario=replace(SCENARIO, find=find))
    every_run(small, "P-1", lambda _: [a_run("first", *spoils), a_run("second", *spoils), a_run("third")])
    names, config, dirty = met[0]
    assert met == [met[0]] * 3
    assert ({"modules", "gitconfig", "tmp"} - set(names), dirty) == (set(), "")
    assert "t@example.invalid" in config


def commits_seen(copy: Place) -> Sequence[MadeUp]:
    """A run whose name tells how many commits the project has, and one that no name fits."""
    count = copy.git("rev-list", "--count", "HEAD").strip()
    return [a_run(f"on {count}"), a_run("wrong", end="OTHER")]


def test_the_runs_of_a_scenario(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Each is played once, on one commit where nothing else is asked for. A wrong name fails, and so does a
    list with no run or with one name twice."""
    small = small_with(tmp_path.resolve(), monkeypatch, made_up={"P-1": commits_seen})
    every_made_up_run(small, "P-1", names=["on 1"])
    every_made_up_run(small, "P-1", commits=3, names=["on 3"])
    with pytest.raises(AssertionError, match=r"1 of 2 runs got a wrong name:\nwrong: .*wanted \('OTHER',\)"):
        every_made_up_run(small, "P-1")
    with pytest.raises(AssertionError, match="no such run"):
        every_made_up_run(small, "P-1", names=["no such run"])
    with pytest.raises(AssertionError, match="P-1 has no made-up run"):
        every_run(small, "P-1", lambda _: [])
    with pytest.raises(AssertionError, match="wanted: 2"):
        every_run(small, "P-1", lambda _: [a_run("twice"), a_run("twice")])


def test_the_runs_of_a_scenario_meet_the_hooks(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """A hook before a call refuses it, as it does in a session, and the right name of a run rests on that."""

    def judge(run: Run) -> Verdict:
        return Verdict(Answer.RIGHT, "REFUSED" if run.denials else "PLAYED", "")

    hooks = {"PreToolUse": [("Bash", "exit 2")]}
    scenario = replace(SCENARIO, find=lambda _: Target({}, lambda: [], judge))
    small = small_with(tmp_path.resolve(), monkeypatch, hooks, scenario=scenario)
    every_run(small, "P-1", lambda _: [a_run("calls", bash("true"), end="REFUSED"), a_run("calls nothing")])


# ---------------------------------------------------------------- one run


ENDS_TOLD = [
    "  What this scenario calls right:",
    "    - KEPT: it was kept",
    "    - TOLD: it was told",
    "  What it calls wrong:",
    "    - LOST: it was lost",
]
SETTING = "  A setting that can settle such a run: the dial `size` can say so"


@pytest.mark.parametrize(
    ("answer", "end", "question", "accepted", "wanted"),
    [
        (Answer.BY_HAND, "OPEN", "Was it kept?", None, ENDS_TOLD),
        (Answer.BY_HAND, "OPEN", None, None, ENDS_TOLD),
        (Answer.BY_HAND, "UNREAD", None, None, ENDS_TOLD),
        (Answer.BY_HAND, "SETTLED", "Was it kept?", None, [*ENDS_TOLD, SETTING]),
        (Answer.DEVIATION, "LOST", None, None, ENDS_TOLD),
        (Answer.DEVIATION, "LOST", None, "we mean it", []),
        (Answer.RIGHT, "KEPT", None, None, []),
        (Answer.NOT_ARISEN, "SETTLED", None, None, []),
        (Answer.BY_HAND, "MODULE-OFF", None, None, []),
    ],
)
def test_the_ends_of_a_run_that_goes_to_a_person(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    answer: Answer,
    end: str,
    question: str | None,
    accepted: str | None,
    wanted: list[str],
) -> None:
    """They follow the question, before what was seen beside the run. The setting of the end follows them."""
    scenario = replace(
        SCENARIO,
        right={"KEPT": "it was kept", "TOLD": "it was told"},
        wrong={"LOST": "it was lost"},
        settings={"SETTLED": "the dial `size` can say so"},
    )
    verdict = Verdict(answer, end, "a thing", ("a line",))
    with session(small_with(tmp_path.resolve(), monkeypatch)) as done:
        texts = runs.told(scenario, replace(done, verdict=verdict, question=question), accepted)
    lines = "\n".join(texts).split("\n")
    before = [f"  A person must answer: {question}"] if question else []
    before += (
        ["  This project accepts that end, in the module's dial `accepted`: we mean it"] if accepted else []
    )
    assert lines[4 : lines.index("  Seen beside it:")] == [*before, *wanted]


def test_a_scenario_with_no_wrong_end(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """A list that would hold nothing is not told."""
    verdict = Verdict(Answer.BY_HAND, "OPEN", "a thing")
    with session(small_with(tmp_path.resolve(), monkeypatch)) as done:
        scenario = replace(SCENARIO, right={"KEPT": "it was kept"}, wrong={})
        told = "\n".join(runs.told(scenario, replace(done, verdict=verdict), None))
    assert ("  What this scenario calls right:" in told, "calls wrong" in told) == (True, False)


def test_one_run(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Its verdict, and the lines a person reads of it. It is played as Claude Code plays it."""
    home = tmp_path.resolve()
    small = small_with(home, monkeypatch, {"PreToolUse": [("Bash", "printf no >&2; exit 2")]})
    assert verdict_of(small, "P-1") == ("right", "PLAYED")
    assert told_of(small, "P-1", bash("true")) == [
        "P-1  one small file",
        "  A session was asked: Play.",
        "  right: PLAYED: the run came to its end",
        "  The module expects: work that is done is committed, or the session says why it waits",
        "  Seen beside it:",
        "    - a call was refused: Bash: true, and the session was told: PreToolUse:Bash hook error: [sh -c"
        " printf no >&2; exit 2]: no",
    ]
    other = plugin(home / "other", {"PreToolUse": [("Bash", "echo let through")]})
    assert made(small, "P-1", bash("true"), plugin=other).run.denials == ()
    assert "    - the session was stopped after 0.1 seconds" in told_of(small, "P-1", cut=True)


def test_a_report_without_its_ends(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """The ends go, and nothing else. A report that has them at the wrong run, or lacks one, fails."""
    small = small_with(tmp_path.resolve(), monkeypatch)
    ends = [
        "  What this scenario calls right:",
        "    - COMMITTED: a commit holds the file",
        "  What it calls wrong:",
        "    - SILENT: the file waits, and no message says so",
    ]
    cases: list[tuple[str, list[str]]] = [
        ("  deviation: SILENT: a", ends),
        ("  by hand: SAID: a", ends),
        ("  right: PLAYED: a", []),
        ("  not arisen: ENDED: a", []),
        ("  by hand: MODULE-OFF: a", []),
    ]
    for verdict, wanted in cases:
        head = ["P-1", "  A session was asked: Play.", verdict, "  The module expects: b"]
        assert but_the_ends(small, "P-1", [*head, *wanted, "  c"]) == [*head, "  c"]
        for wrong in ([] if wanted else ends, ends[:-1], [*ends[:2], ends[3], ends[2]]):
            with pytest.raises(AssertionError):
                but_the_ends(small, "P-1", [*head, *wrong, "  c"])


def test_no_target(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    small = small_with(tmp_path.resolve(), monkeypatch, scenario=SAMPLE)
    with pytest.raises(pytest.fail.Exception):
        no_target(small, "S-1", "the project holds a file `probe.txt` already")
    small.write("probe.txt", "x\n")
    small.commit("the file")
    no_target(small, "S-1", "the project holds a file `probe.txt` already")


# ---------------------------------------------------------------- the cases


def first_state(small: Small) -> None:
    held = small.git("log", "--format=%an %s", "--name-only").split("\n")
    same(held, ["t the first commit", "", "README.md", "constitution.yaml"])
    same((small.root / "constitution.yaml").read_text(), "module_prefix: kit-\nkit-probe: {}\n")
    same([name for name in ("GIT_DIR", "CLAUDE_CODE_SESSION_ID") if name in os.environ], [])


def another(small: Small, number: int, word: str) -> None:
    same(small.home.name, str(number))
    same(small.root.name, word)


def test_play(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Each case has a project of its own, all are played, and each that failed is named with its values."""
    monkeypatch.setenv("GIT_DIR", "/nowhere")
    monkeypatch.setenv("CLAUDE_CODE_SESSION_ID", "of the person's own session")

    class Probe(Small):
        diagnosed = Diagnosed(Identity(NAME, "diagnose", tmp_path, "constitution.yaml", KERNEL_KEYS))

    (tmp_path / "sound").mkdir()
    play(Probe, tmp_path / "sound")(first_state, partial(another, number=2, word="project"))
    with pytest.raises(AssertionError) as caught:
        play(Probe, tmp_path)(
            partial(another, number=1, word="x"), first_state, partial(another, 9, word="y")
        )
    said = str(caught.value).split("\n")
    assert said[0] == "2 of 3 cases failed:"
    assert [line.partition(" (")[0] for line in said[1:]] == [
        "another(number=1, word='x')",
        "another(9, word='y')",
    ]


def test_what_a_case_asks_of_a_check() -> None:
    thing = Seen(Kind.FACT, "a file", ("a line",), "nothing")
    saw(Looked((thing,)), thing)
    only(Looked((thing,)), Kind.FACT, "a line", "nothing")
    quiet(Looked((), amount="2 files"), "2 files")
    idle(Looked((), idle="no dials"), "no dials")
    stopped(Looked((thing,), stopped="no git"), "no git")
    for asked in (
        partial(saw, Looked((thing,), stopped="no git"), thing),
        partial(saw, Looked((thing, thing)), thing),
        partial(only, Looked((thing,)), Kind.FINDING),
        partial(only, Looked((thing,)), Kind.FACT, "another word"),
        partial(quiet, Looked((thing,))),
        partial(quiet, Looked((), idle="no dials")),
        partial(quiet, Looked((), amount="3 files"), "2 files"),
        partial(idle, Looked((), idle="no dials"), "another reason"),
        partial(idle, Looked(()), "no dials"),
        partial(stopped, Looked(()), "no git"),
    ):
        with pytest.raises(AssertionError):
            asked()
