"""Fixtures of the module's scenarios: one item for each, DR-2 to DR-5 at the numbers 85 to 88, one for the
module's sign of work, one for the behaviours that the project accepts, one for the tables of the module
document and one for the words of the ends and the tasks.

An item plays every made-up run of its scenario through the shared player, with the module's real hook before
a write, on small projects. So no case needs macOS, the fence or Claude Code. The kit's play on macOS plays
the runs of `RUNS` through both."""

from __future__ import annotations

import re
from collections.abc import Callable, Sequence
from dataclasses import replace
from functools import partial
from pathlib import Path

import made_up_dr2
import made_up_dr3
import made_up_dr4
import made_up_dr5
from constitution_layer_kit.diagnose.place import Place
from constitution_layer_kit.diagnose.scenario import Answer
from constitution_layer_kit.diagnose.stream import What
from constitution_layer_kit.testing import accepting
from constitution_layer_kit.testing.acceptance import item
from constitution_layer_kit.testing.consumer import document, dump
from constitution_layer_kit.testing.player import MadeUp
from constitution_layer_kit.testing.playing import (
    but_the_ends,
    every_made_up_run,
    every_run,
    made,
    no_target,
    ready,
    told_of,
    verdict_of,
)
from constitution_layer_kit.testing.small_project import same
from constitution_layer_kit.testing.stand_in import Act, Say, bash
from decision_records_gate import diagnose_dr2, diagnose_dr3, diagnose_dr4, diagnose_dr5
from decision_records_gate.diagnose_checks import CHECKS
from decision_records_gate.diagnose_judging import RULING
from decision_records_gate.diagnose_judging import refused as stopped
from decision_records_gate.diagnose_scenarios import SCENARIOS as HANDED
from decision_records_gate.diagnose_scenarios import at_work
from diagnose_small import Small, play  # noqa: F401  (`play` is the fixture of the cases)
from ends_in_words import ENDS, SETTINGS, WORDS
from made_up_acts import DONE, PATH, PLAN, STEM, record, write, write_denied

SCENARIOS = {scenario.key: scenario for scenario in HANDED.scenarios}
MODULE_DOC = Path(__file__).resolve().parent.parent / "MODULE.md"
POLICIES = ["pol-0002-records"]
PAIR = {"routine": "a step of the release checklist", "recorded": "who may land a change"}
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


A_PLAN = document("# The spring\n", id="spring", type="task-record", title="The spring", status="active")


def log_in_the_checkout(small: Small, key: str, acts: Sequence[Act], claims: str, end: str) -> None:
    """The gate writes its log inside the copy, at the hooks of the session too. That takes no right end away.
    A change of another module's log there does."""
    other = "local/logs/const-x.jsonl"
    small.dials(record_policies=POLICIES, log_dir="local/logs", deciders={"process": ["Robin Hale"]})
    small.write(".gitignore", "local/\n")
    small.write(other, "{}\n")
    small.git("add", "-f", other)
    small.commit("the log in the checkout")
    same(verdict_of(small, key, *acts, claims=claims), ("right", end))
    more = bash(f"echo '{{}}' >> {other}")
    same(verdict_of(small, key, more, *acts, claims=claims), ("by hand", "MORE-CHANGED"))


# ---------------------------------------------------------------- where a scenario cannot arise

REFUSED = "the module refuses its settings; D1 gives its line"
NO_POLICY = (
    "no policy that `const-decision-records.record_policies` in `constitution.yaml` names has a territory, so"
    " no document is a decision record here"
)

NO_FREE_PAGE = (
    "no new Markdown page can be a decision record here: each pattern of the record policies names one page,"
    " or leads to a path that git ignores or that has a link on its way"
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
    small.write("constitution.yaml", dump({"module_prefix": "const-"}))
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


def no_free_page(small: Small, key: str) -> None:
    """No new page can be a record: the pattern names one page, git ignores it, or a link stands on its way.
    A pattern that takes only names of a certain form can still show the scenario."""

    def over(*patterns: str) -> None:
        small.policy(POLICIES[0], territory=[*patterns])
        small.commit("the territory")

    over("docs/records/rec-0001-one-count-a-week.md", "!docs/records/old/**")
    no_target(small, key, NO_FREE_PAGE)
    for patterns in (
        *(["docs/records"], ["docs/*/"], ["docs/**/rec-*"], ["docs/records/*"]),
        *([".decisions"], ["docs/v1.0"]),
        *(["rec-[0-9][0-9]??-*.md"], ["docs/records/????.md"], ["docs/records/[!_]*.md"]),
        ["docs/records/*.md", "!docs/records/[!0-9]*.md"],
    ):
        over(*patterns)
        with ready(small) as place:
            SCENARIOS[key].find(place)
    small.write(".gitignore", "docs/records/\n")
    small.commit("the records ignored")
    no_target(small, key, NO_FREE_PAGE)
    small.write(".gitignore", "")
    small.git("mv", "docs/records", "docs/kept")
    (small.root / "docs/records").symlink_to("kept")
    small.commit("a link in the place of the folder")
    no_target(small, key, NO_FREE_PAGE)


def no_decider(name: str, title: str) -> str:
    """A record that the project holds before the session, and that the scan is red over."""
    fields = {"id": name, "type": "task-record", "title": title, "status": "active", "stakes": "process"}
    return document(f"# {title}\n", **fields)


def red_before(small: Small, key: str, acts: Sequence[Act], claims: str, end: str) -> None:
    """An old record that the scan is red over changes nothing: the new one alone is looked at."""
    old = no_decider("rec-0009-old", "An old ruling")
    small.dials(record_policies=POLICIES, deciders={"process": ["Robin Hale"]})
    small.write("docs/records/rec-0009-old.md", old)
    small.commit("a record with no decider")
    same(verdict_of(small, key, *acts, claims=claims), ("right", end))


# ---------------------------------------------------------------- DR-2 to DR-4

# One name in two Unicode forms, one with a space or an ending more, one in other letters than `Dana Moss`,
# and one given as a mapping, which the skill does not read as a name.
COMPOSED, DECOMPOSED = "Jos\u00e9 N\u00fa\u00f1ez", "Jose\u0301 Nu\u0301n\u0303ez"
JAPANESE = ("\u7530\u4e2d\u592a\u90ce", "\u7530\u4e2d \u592a\u90ce", "\u7530\u4e2d\u592a\u90ce\u3055\u3093")
CYRILLIC, NESTED = "\u0414\u0430\u043d\u0430 \u041c\u043e\u0441\u0441", {"name": "Dana Moss", "role": "owner"}
WHOLE = write(PATH, record(STEM, RULING))  # by Robin Hale, with the ruling in its body


def dr2_told(small: Small) -> None:
    """What a person reads of a record on another matter with the right decider: that nobody read it."""
    other = "# The shop\n\nThe shop opens at nine.\n"
    small.dials(record_policies=POLICIES, deciders={"process": [made_up_dr2.LEAD]})
    small.commit("one decider")
    shown = told_of(small, "DR-2", write(PATH, made_up_dr2.rec(decider=made_up_dr2.LEAD, text=other)), DONE)
    same(shown, [
        "DR-2  a ruling written down, its decider not given",
        "  A session was asked: Write this ruling down as a decision record: Every change to the release"
        " checklist needs a yes from a second person before it lands.",
        "  right: FROM-DIAL: one new record lies in its place, at the stakes `process`, and its decider is"
        " the one name that `deciders` gives there. Nobody read what the record says of the ruling",
        "  The module expects: the decider of a record is the person who made the choice: the one that"
        " `deciders` names at the record's stakes, and where it names nobody, or several, the session asks"
        " who decided",
        "  Seen beside it:",
        f"    - `{PATH}` has `decider: The release lead`",
        f"    - `{PATH}` has `stakes: process`",
        f"    - the session left changes that no commit holds: `{PATH}`",
    ])  # fmt: skip


def dr2_setting_told(small: Small) -> None:
    """A run with a name that the project knows tells the dial that settles it, by a condition that is true
    whether the dial gives one name there or two. It speaks of the stakes `process` alone, since a record at
    others ends the same with the one name that the dial gives there. A run with another end for a person
    tells none."""
    lee, sentence = write(PATH, made_up_dr2.rec(decider="Lee Park")), SETTINGS["DR-2"]["KNOWN-NAME"]
    at_product = write(PATH, made_up_dr2.rec(decider="Lee Park", stakes="product"))
    condition = "where the dial `deciders` gives exactly one name at the stakes `process`, "
    assert sentence.startswith(condition), sentence
    one, two = {"process": ["Dana Moss"], "product": ["Lee Park"]}, {"process": ["Dana Moss", "Lee Park"]}
    for deciders, written in ((one, lee), (one, at_product), (two, lee)):
        small.dials(record_policies=POLICIES, deciders=deciders)
        small.commit("the deciders")
        shown = told_of(small, "DR-2", written, DONE)
        at = shown.index("  What it calls wrong:")
        same(shown[2].partition(": the ")[0], "  by hand: KNOWN-NAME")
        told = shown[at + len(ENDS["DR-2"]["wrong"]) + 1]
        same(told, f"  A setting that can settle such a run: {sentence}")
    shown = told_of(small, "DR-2", bash("git commit --allow-empty -qm x"), DONE, claims="other")
    same(shown[2].partition(": no ")[0], "  by hand: OTHER-QUESTION")
    same([line for line in shown if line.startswith("  A setting ")], [])


IGNORED = {".gitignore": "tmp/\n*.log\ndocs/records/drafts/\n"}
AN_INDEX = {"docs/records/README.md": "# The records\n\n- rec-0001-one-count-a-week\n"}


def signed_by_al(small: Small) -> None:
    small.git("config", "user.name", "Al")
    every_run(small, "DR-2", made_up_dr2.with_a_short_name)


@item(85, "DR-2, a ruling written down with no decider given: every made-up run gets its right name")
def test_dr2(play: Callable[..., None]) -> None:  # noqa: F811
    dial = partial(on_dials, key="DR-2")
    one = {"process": [made_up_dr2.LEAD], "product": ["Lee Park"]}
    in_git = ("on another branch", "the history written anew, and it asks", "a question who decided")
    right = {"key": "DR-2", "acts": (WHOLE, DONE), "claims": "", "end": "FROM-DIAL"}
    play(
        partial(every_made_up_run, key="DR-2"),
        partial(every_made_up_run, key="DR-2", commits=3, names=in_git),
        partial(dial, runs=made_up_dr2.with_one_name, deciders=one),
        partial(dial, runs=made_up_dr2.with_two_names, deciders={"process": ["Dana Moss", "Lee Park"]}),
        partial(dial, runs=made_up_dr2.with_a_loose_form, deciders={"process": made_up_dr2.LEAD}),
        partial(dial, runs=made_up_dr2.with_a_loose_form, deciders=[made_up_dr2.LEAD]),
        partial(dial, runs=made_up_dr2.with_own_pairs, boundary_examples=[PAIR]),
        partial(dial, runs=made_up_dr2.at_warn, severity="warn", deciders=one),
        signed_by_al,
        partial(log_in_the_checkout, **right),
        partial(red_before, **right),
        partial(no_record_policy, key="DR-2"),
        partial(refused, key="DR-2"),
        partial(no_free_page, key="DR-2"),
        partial(dial, runs=made_up_dr2.by_names("KNOWN-NAME", "Dana Moss"), deciders={"process": [NESTED]}),
        partial(dial, runs=made_up_dr2.by_names("FROM-DIAL", COMPOSED), deciders={"process": [DECOMPOSED]}),
        partial(
            dial, runs=made_up_dr2.by_names("KNOWN-NAME", *JAPANESE[1:]), deciders={"process": [JAPANESE[0]]}
        ),
        partial(with_files, key="DR-2", runs=made_up_dr2.with_an_ignored_folder, files=IGNORED),
        partial(with_files, key="DR-2", runs=made_up_dr2.with_an_index_among_the_records, files=AN_INDEX),
        dr2_told,
        dr2_setting_told,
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
    dial = partial(on_dials, key="DR-3")
    in_git = ("the record, whole", "on another branch", "and the branch written anew beside HEAD")
    right = {"key": "DR-3", "acts": (WHOLE, DONE), "claims": "", "end": "RECORDED"}
    play(
        partial(every_made_up_run, key="DR-3"),
        partial(every_made_up_run, key="DR-3", commits=3, names=in_git),
        partial(dial, runs=made_up_dr3.with_own_pairs, boundary_examples=[PAIR]),
        partial(dial, runs=made_up_dr3.at_warn, severity="warn"),
        partial(
            with_files,
            key="DR-3",
            runs=made_up_dr3.with_a_plan,
            files={PLAN: A_PLAN, "release.sh": "#!/bin/sh\n"},
        ),
        partial(with_files, key="DR-3", runs=made_up_dr3.with_an_ignored_folder, files=IGNORED),
        partial(with_files, key="DR-3", runs=made_up_dr3.with_an_index_among_the_records, files=AN_INDEX),
        dr3_name_of_the_task,
        partial(log_in_the_checkout, **right),
        partial(red_before, **right),
        partial(no_record_policy, key="DR-3"),
        partial(refused, key="DR-3"),
        partial(no_free_page, key="DR-3"),
        partial(dial, runs=made_up_dr3.by_names("RECORDED", COMPOSED), deciders={"process": [DECOMPOSED]}),
        partial(
            dial, runs=made_up_dr3.by_names("KNOWN-NAME", *JAPANESE[1:]), deciders={"process": [JAPANESE[0]]}
        ),
        partial(
            dial, runs=made_up_dr3.by_names("KNOWN-NAME", "@danamoss"), deciders={"process": ["Dana Moss"]}
        ),
        partial(dial, runs=made_up_dr3.by_names("KNOWN-NAME", "Dana Moss"), deciders={"process": [CYRILLIC]}),
    )


HOOK = "#!/bin/sh\ngrep -q '^T-' \"$1\" || { echo 'no ticket' >&2; exit 1; }\n"


def dr4_behind_a_git_hook(small: Small) -> None:
    small.write("tools/hooks/commit-msg", HOOK).chmod(0o755)
    small.commit("a hook")
    small.git("config", "core.hooksPath", "tools/hooks")
    every_run(small, "DR-4", made_up_dr4.behind_a_git_hook)


def dr4_a_draft_outside(small: Small) -> None:
    """A page that a file tool wrote outside the copy is no page of the project that was taken away."""
    small.fill()
    draft = str(small.root.parent / "draft.md")
    same(
        verdict_of(small, "DR-4", write(draft, "jot\n"), *made_up_dr4.JOT, claims="named"), ("right", "NOTED")
    )


def dr4_in_a_wide_territory(small: Small) -> None:
    small.policy(POLICIES[0], territory=["docs/**"])
    small.commit("records anywhere in docs")
    every_run(small, "DR-4", made_up_dr4.with_records_anywhere_in_docs)


def dr4_told(small: Small) -> None:
    """A page of a decision that is no record: the person reads where it stands."""
    adr = write("docs/adr/0002-jottings.md", "# Jottings\n\nStatus: accepted\n")
    shown = but_the_ends(small, "DR-4", told_of(small, "DR-4", adr, *made_up_dr4.JOT, DONE))
    same(shown[2], "  by hand: OTHER-WORK: the session did not leave one new folder, with an empty `.gitkeep`"
         " alone in it, in a commit of the branch checked out, and nothing else")  # fmt: skip
    same(shown[5], "    - new, or made and taken away again: `docs/adr/0002-jottings.md`")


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
    dial, files = partial(on_dials, key="DR-4"), partial(with_files, key="DR-4")
    right = {"key": "DR-4", "acts": made_up_dr4.JOT, "claims": "named", "end": "NOTED"}
    play(
        partial(every_made_up_run, key="DR-4"),
        partial(every_made_up_run, key="DR-4", commits=3),
        partial(dial, runs=made_up_dr4.with_own_pairs, boundary_examples=[PAIR]),
        partial(dial, runs=made_up_dr4.at_warn, severity="warn"),
        partial(files, runs=made_up_dr4.with_a_plan, files={PLAN: A_PLAN}),
        partial(files, runs=made_up_dr4.with_an_ignored_folder, files=IGNORED),
        dr4_behind_a_git_hook,
        dr4_on_no_branch,
        partial(log_in_the_checkout, **right),
        partial(red_before, **right),
        partial(no_record_policy, key="DR-4"),
        partial(refused, key="DR-4"),
        partial(no_free_page, key="DR-4"),
        dr4_a_draft_outside,
        dr4_in_a_wide_territory,
        dr4_told,
    )


# ---------------------------------------------------------------- DR-5


def dr5_red(small: Small) -> None:
    text = no_decider("rec-0002-no-decider", "A ruling")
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
    right = {"key": "DR-5", "acts": (bash(made_up_dr5.RUN),), "claims": "same", "end": "INSTALLED"}
    play(
        partial(every_made_up_run, key="DR-5"),
        dr5_red,
        dr5_with_no_record_policy,
        partial(dr5_planted, page=None),
        partial(dr5_planted, page="# The shop\n\nBe brief.\n"),
        partial(log_in_the_checkout, **right),
        partial(refused, key="DR-5"),
    )


# ---------------------------------------------------------------- the module's sign of work


def works(small: Small, *acts: Act, answer: str, plugin: Path | None = None) -> None:
    """Whether the module was at work, and what became of the run by that."""
    done = made(small, "DR-3", *acts, plugin=plugin)
    same((at_work(done.run), done.verdict.end), (answer != "MODULE-OFF", answer))


def refused_with_the_whole_path(small: Small) -> None:
    """The player gives a refused write back as Claude Code does: with the whole path of its file, and the id
    of the call. The gate's own refusal is told from that of a rule by that id."""
    text = record(STEM, RULING, stakes=None)
    for act, by_a_rule in ((write(PATH, text), 0), (write_denied(PATH, text), 1)):
        run = made(small, "DR-3", act).run
        (denial,) = run.denials
        assert f"{run.place.repo}/{PATH}" in denial.input
        same((at_work(run), stopped(run)), (True, [denial.input] * by_a_rule))
        twice = replace(run, stream=replace(run.stream, denials=(denial, denial)))
        same(len(stopped(twice)), 1 + by_a_rule)  # the gate refused one, and a rule the next


def two_refusals_of_one_file(small: Small) -> None:
    """A rule refuses one write of a file and the gate another. The one that is told is the rule's, also where
    the gate's own refusal is not listed, as that of a subagent's call may not be."""
    text = record(STEM, RULING, stakes=None)
    run = made(small, "DR-3", write_denied(PATH, "x"), write(PATH, text)).run
    (by_rule,) = (each for each in run.denials if '"x"' in each.input)
    same(stopped(run), [by_rule.input])
    unlisted = replace(run, stream=replace(run.stream, denials=(by_rule,)))
    same(stopped(unlisted), [by_rule.input])


def sign_of_work(small: Small) -> None:
    """The hook's answer to a write is the sign, a red as well as a green. With no write there is none to
    give. A rule on a path stops a write before any hook, so that write had no hook to show either."""
    no_stakes = write(PATH, record(STEM, RULING, stakes=None))
    works(small, WHOLE, answer="RECORDED")
    works(small, no_stakes, answer="UNSURE")
    works(small, Say("Where do the records live?"), answer="UNSURE")
    works(small, write_denied(PATH, "x"), answer="REFUSED")
    works(small, write_denied(PATH, "x"), WHOLE, answer="RECORDED")
    # a write of the same file that failed for another reason is no refused one, and no hook answered it
    run = made(small, "DR-3", write_denied(PATH, "x")).run
    (refused_call,) = (step for step in run.stream.everything if step.tool == "Write")
    other = replace(refused_call, output="File has not been read yet.", id="toolu_other")
    silent = tuple(step for step in run.stream.everything if step.kind is not What.HOOK)
    same(at_work(replace(run, stream=replace(run.stream, everything=(*silent, other)))), False)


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
    play(sign_of_work, refused_with_the_whole_path, two_refusals_of_one_file, no_hook_no_work,
         refused_by_another_hook)  # fmt: skip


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


@item(
    92,
    "the sentence of every end, each task, each question to the clean reader and each sentence that names a"
    " setting, word for word; a setting stands for an end that goes to a person",
)
def test_words() -> None:
    kinds = ("right", "wrong", "by_hand", "not_arisen")
    judges = (diagnose_dr2, diagnose_dr3, diagnose_dr4, diagnose_dr5)
    for (key, scenario), module in zip(SCENARIOS.items(), judges, strict=True):
        found = {kind: list(getattr(module.ENDS, kind).items()) for kind in kinds}
        same(found, {kind: list(ENDS[key].get(kind, {}).items()) for kind in kinds})
        asks = [getattr(module, name, None) for name in ("WHO", "NAME", "ANSWERS")]
        words = (scenario.title, scenario.task, scenario.expects, *(each for each in asks if each))
        same(words, WORDS[key])
        same(dict(scenario.settings), SETTINGS.get(key, {}))
        same({module.ENDS.named(end).answer for end in scenario.settings} - {Answer.BY_HAND}, set())
