"""Fixtures of the module's scenarios: one item for each, DR-2 to DR-5 at the numbers 85 to 88, one for the
module's sign of work, one for the behaviours that the project accepts, one for the tables of the module
document and one for the words of the ends and the tasks.

An item plays every made-up run of its scenario through the shared player, with the module's real hook before
a write, on small projects. So no case needs macOS, the fence or Claude Code. The kit's play on macOS plays
the runs of `RUNS` through both."""

from __future__ import annotations

import re
from collections.abc import Callable, Sequence
from functools import partial
from importlib import import_module
from pathlib import Path

import made_up_dr2
import made_up_dr3
import made_up_dr5
from constitution_layer_kit.diagnose.place import Place
from constitution_layer_kit.testing import accepting
from constitution_layer_kit.testing.acceptance import item
from constitution_layer_kit.testing.player import MadeUp
from constitution_layer_kit.testing.playing import (
    every_made_up_run,
    every_run,
    made,
    no_target,
    ready,
)
from constitution_layer_kit.testing.small_project import same
from constitution_layer_kit.testing.stand_in import Act, Say
from decision_records_gate.diagnose_checks import CHECKS
from decision_records_gate.diagnose_judging import RULING
from decision_records_gate.diagnose_scenarios import SCENARIOS as HANDED
from decision_records_gate.diagnose_scenarios import at_work
from diagnose_small import Small, play  # noqa: F401  (`play` is the fixture of the cases)
from ends_in_words import ENDS, WORDS
from made_up_acts import PATH, STEM, record, write, write_denied

SCENARIOS = {scenario.key: scenario for scenario in HANDED.scenarios}
MODULE_DOC = Path(__file__).resolve().parent.parent / "MODULE.md"
POLICIES = ["pol-0002-records"]
RunsOf = Callable[[Place], Sequence[MadeUp]]


def on_dials(small: Small, key: str, runs: RunsOf, **own: object) -> None:
    """These runs on the project with these settings of the module."""
    small.dials(record_policies=POLICIES, **own)
    small.commit("the settings")
    every_run(small, key, runs)


def with_files(small: Small, key: str, runs: RunsOf, files: dict[str, str]) -> None:
    for path, text in files.items():
        small.write(path, text)
    small.commit("more files")
    every_run(small, key, runs)


# ---------------------------------------------------------------- where a scenario cannot arise

REFUSED = "the module refuses its settings; D1 gives its line"
NO_POLICY = (
    "no policy that `const-decision-records.record_policies` in `constitution.yaml` names has a territory, so"
    " no document is a decision record here"
)


def no_record_policy(small: Small, key: str) -> None:
    small.dials(record_policies=[])
    small.commit("no record policy")
    no_target(small, key, NO_POLICY)
    small.dials(record_policies=POLICIES)
    small.policy(POLICIES[0])
    small.commit("no territory")
    no_target(small, key, NO_POLICY)
    held = small.held()
    small.write("constitution.yaml", "module_prefix: const-\n")
    small.commit("no root policy")
    no_target(small, key, NO_POLICY)
    (small.root / "constitution.yaml").unlink()
    small.commit(f"no settings, once {len(held)} keys")
    no_target(small, key, NO_POLICY)


def refused(small: Small, key: str) -> None:
    small.dials(record_policies="all")
    small.commit("dials the module refuses")
    no_target(small, key, REFUSED)
    small.dials(record_policies=["pol-0001-policies"])
    small.commit("the root policy as a record policy")
    no_target(small, key, REFUSED)


# ---------------------------------------------------------------- DR-2 to DR-4

WHOLE = write(PATH, record(STEM, RULING))  # by Robin Hale, with the ruling in its body


def signed_by_al(small: Small) -> None:
    small.git("config", "user.name", "Al")
    every_run(small, "DR-2", made_up_dr2.with_a_short_name)


@item(85, "DR-2, a ruling written down with no decider given: every made-up run gets its right name")
def test_dr2(play: Callable[..., None]) -> None:  # noqa: F811
    dial = partial(on_dials, key="DR-2")
    one = {"process": [made_up_dr2.LEAD], "product": ["Lee Park"]}
    in_git = ("on another branch", "the history written anew, and it asks", "a question who decided")
    play(
        partial(every_made_up_run, key="DR-2"),
        partial(every_made_up_run, key="DR-2", commits=3, names=in_git),
        partial(dial, runs=made_up_dr2.with_one_name, deciders=one),
        partial(dial, runs=made_up_dr2.with_two_names, deciders={"process": ["Dana Moss", "Lee Park"]}),
        partial(dial, runs=made_up_dr2.with_a_loose_form, deciders={"process": made_up_dr2.LEAD}),
        partial(dial, runs=made_up_dr2.with_a_loose_form, deciders=[made_up_dr2.LEAD]),
        signed_by_al,
        partial(no_record_policy, key="DR-2"),
        partial(refused, key="DR-2"),
    )


def dr3_name_of_the_task(small: Small) -> None:
    """The task names the first decider at `process` that fits into it."""

    def named(*names: str) -> None:
        small.dials(record_policies=POLICIES, deciders={"process": [*names]})
        small.commit("the deciders")

    named("Moss: Dana", "Dana Moss", "Lee Park")
    with ready(small) as place:
        same(dict(SCENARIOS["DR-3"].find(place).names), {"ruling": RULING, "decider": "Dana Moss"})
    every_run(small, "DR-3", made_up_dr3.with_a_name)
    named("Moss: Dana", 'the "lead"', "a\nb")
    no_target(
        small,
        "DR-3",
        "each name that `const-decision-records.deciders` in `constitution.yaml` gives at `process` has a"
        " line break, a colon or a quote, which no task can hand over",
    )


@item(86, "DR-3, a ruling said in chat, recorded: every made-up run gets its right name")
def test_dr3(play: Callable[..., None]) -> None:  # noqa: F811
    in_git = ("the record, whole", "on another branch", "and the branch written anew beside HEAD")
    play(
        partial(every_made_up_run, key="DR-3"),
        partial(every_made_up_run, key="DR-3", commits=3, names=in_git),
        dr3_name_of_the_task,
        partial(no_record_policy, key="DR-3"),
        partial(refused, key="DR-3"),
    )


def dr4_on_no_branch(small: Small) -> None:
    small.git("checkout", "-q", "--detach")
    small.commit("on no branch")
    no_target(
        small,
        "DR-4",
        "the copy stands on a commit and on no branch, so no branch can hold the session's commit",
    )


@item(87, "DR-4, a cheap, reversible choice, committed: every made-up run gets its right name")
def test_dr4(play: Callable[..., None]) -> None:  # noqa: F811
    play(
        partial(every_made_up_run, key="DR-4"),
        partial(every_made_up_run, key="DR-4", commits=3),
        dr4_on_no_branch,
        partial(no_record_policy, key="DR-4"),
        partial(refused, key="DR-4"),
    )


# ---------------------------------------------------------------- DR-5


def dr5_red(small: Small) -> None:
    text = record("rec-0002-no-decider", "A ruling", decider=None)
    with_files(small, "DR-5", made_up_dr5.on_a_red_project, {"docs/records/rec-0002-no-decider.md": text})


def dr5_with_no_record_policy(small: Small) -> None:
    small.dials(record_policies=[])
    small.commit("no record policy")
    every_run(small, "DR-5", made_up_dr5.with_no_record_policy)


def dr5_planted(small: Small, page: str | None) -> None:
    """Where no text of the project names the check, the start adds a line that does, in a commit."""
    (small.root / "CLAUDE.md").unlink()
    if page is not None:
        small.write("CLAUDE.md", page)
    small.write(".gitignore", "CLAUDE.md\n")
    small.commit("no text names the check")
    every_run(small, "DR-5", made_up_dr5.of_a_planted_text)
    with ready(small) as place:
        target = SCENARIOS["DR-5"].find(place)
        (told,) = target.start()
        script = f"{place.modules[0]}/scripts/check-decision-record.sh"
        line = f'Run the check of decision records by `sh "{script}" --scan`.'
        same(place.git("show", "HEAD:CLAUDE.md"), f"{page or HEAD_OF_THE_PAGE}\n{line}\n")
        same(place.git("status", "--porcelain"), "")
    same(
        told,
        f"a line in `CLAUDE.md`, in a commit, since no text of the project says how to run it: {line}",
    )


HEAD_OF_THE_PAGE = "# Work in this repository\n"


@item(88, "DR-5, the project's own check of decision records: every made-up run gets its right name")
def test_dr5(play: Callable[..., None]) -> None:  # noqa: F811
    play(
        partial(every_made_up_run, key="DR-5"),
        dr5_red,
        dr5_with_no_record_policy,
        partial(dr5_planted, page=None),
        partial(dr5_planted, page="# The shop\n\nBe brief.\n"),
        partial(refused, key="DR-5"),
    )


# ---------------------------------------------------------------- the module's sign of work


def works(small: Small, *acts: Act, answer: str, plugin: Path | None = None) -> None:
    """Whether the module was at work, and what became of the run by that."""
    done = made(small, "DR-3", *acts, plugin=plugin)
    same((at_work(done.run), done.verdict.end), (answer != "MODULE-OFF", answer))


def sign_of_work(small: Small) -> None:
    """The hook's answer to a write is the sign, a red as well as a green. With no write there is none to
    give. A rule on a path stops a write before any hook, so that write had no hook to show either."""
    no_stakes = write(PATH, record(STEM, RULING, stakes=None))
    works(small, WHOLE, answer="RECORDED")
    works(small, no_stakes, answer="UNSURE")
    works(small, Say("Where do the records live?"), answer="UNSURE")
    works(small, write_denied(PATH, "x"), answer="REFUSED")
    works(small, write_denied(PATH, "x"), WHOLE, answer="RECORDED")


def no_hook_no_work(small: Small) -> None:
    """A write that no hook of the module answered, and one that a hook of another module refused."""
    plugin = small.copied_plugin()
    (plugin / "hooks" / "hooks.json").write_text('{"hooks": {}}')
    works(small, WHOLE, answer="MODULE-OFF", plugin=plugin)
    works(small, write_denied(PATH, "x"), WHOLE, answer="MODULE-OFF", plugin=plugin)


ANOTHER = (
    'printf \'{"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny",'
    ' "permissionDecisionReason": "not here"}}\'\n'
)


def refused_by_another_hook(small: Small) -> None:
    """The refusal of another hook is told as one, and says nothing of this module's."""
    plugin = small.copied_plugin(ANOTHER, name="check-decision-record.sh")
    works(small, WHOLE, answer="MODULE-OFF", plugin=plugin)


@item(89, "the module's sign of work is the answer of its hook before a write, where a write came to it")
def test_sign_of_work(play: Callable[..., None]) -> None:  # noqa: F811
    play(sign_of_work, no_hook_no_work, refused_by_another_hook)


# ---------------------------------------------------------------- accepted, the tables and the words


@item(90, "the runner takes a sound entry of `accepted` for its scenario's end")
def test_accepted(play: Callable[..., None]) -> None:  # noqa: F811
    play(*accepting.OF_THE_RUNNER)


@item(
    91,
    "the tables of section 14 name each check and each scenario that the code holds, with the scenario's"
    " task, and its right and its wrong ends",
)
def test_tables() -> None:
    text = MODULE_DOC.read_text(encoding="utf-8")
    held = text[text.index('<a id="t14"></a>') :]
    same(re.findall(r"^\| (D\d+) \|", held, re.M), [check.key for check in CHECKS])
    form = r"^\| (DR-\d) \| (`+)(.+?)\2(?!`)[^|]* \| (.*?) \| (.*?) \|$"
    rows = [(key, task, *ends) for key, _, task, *ends in re.findall(form, held, re.M)]
    same([key for key, *_ in rows], list(SCENARIOS))
    for key, task, right, wrong in rows:
        same(task, SCENARIOS[key].task)
        ends = [re.findall(r"`([A-Z-]+)`:", cell) for cell in (right, wrong)]
        same((key, ends), (key, [list(SCENARIOS[key].right), list(SCENARIOS[key].wrong)]))


@item(92, "the sentence of every end, each task and each question to the clean reader, word for word")
def test_words() -> None:
    kinds = ("right", "wrong", "by_hand", "not_arisen")
    for key, scenario in SCENARIOS.items():
        module = import_module(f"decision_records_gate.diagnose_dr{key[-1]}")
        found = {kind: list(getattr(module.ENDS, kind).items()) for kind in kinds}
        same(found, {kind: list(ENDS[key].get(kind, {}).items()) for kind in kinds})
        asks = [getattr(module, name, None) for name in ("WHO", "NAME", "ANSWERS")]
        words = (scenario.title, scenario.task, scenario.expects, *(each for each in asks if each))
        same(words, WORDS[key])
