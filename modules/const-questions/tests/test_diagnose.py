"""Fixtures of the checks of the module's setup, D1 to D14, and of the entry that runs them.

Each item plays several cases, each on a small project of its own; a failure names its case. For each check a
case shows the fault and another, in a sound project, shows it quiet; where a check can stop or find nothing
to look at, a case shows each way. Every text is typed by hand.

No case reads the person's own git configuration or Claude Code folder: each small project names its own. The
`python3` that the module's scripts meet there imports the shared package of this tree, as a session's does
where the package is installed."""

from __future__ import annotations

import sys
from collections.abc import Callable
from functools import partial
from pathlib import Path

import pytest
from constitution_layer_kit.diagnose.model import Kind, Seen
from constitution_layer_kit.testing import accepting, small_project
from constitution_layer_kit.testing.acceptance import item
from constitution_layer_kit.testing.small_project import (
    Diagnosed,
    idle,
    python_with,
    quiet,
    same,
    saw,
    stopped,
)
from made_up_runs import PROJECT, RUNS
from questions_gate import diagnose_checks, diagnose_scenarios, start

DIAGNOSED = Diagnosed(start.DIAGNOSE, diagnose_checks.CHECKS, diagnose_scenarios.SCENARIOS, RUNS, PROJECT)
PLUGIN, H = DIAGNOSED.plugin, DIAGNOSED.harness
NOTE = "# A\n\nA few lines of text.\nAnd one more.\n"
DOC = "docs/notes/a.md"
WORKFLOW = ".github/workflows/ci.yml"
SETTINGS = ".claude/settings.json"
LOCAL_SETTINGS = ".claude/settings.local.json"
SCAN = "check-open-questions.sh"
CLOSING = "BROKEN: the checks could not run — none was made"
REFUSED = "the module refuses its settings; D1 gives its line"


class Small(small_project.Small):
    """The module's own small project: one document with no marker, and the module's block empty."""

    diagnosed = DIAGNOSED

    def first(self) -> None:
        self.write(DOC, NOTE)
        self.dials()
        self.commit("the first commit")


@pytest.fixture
def play(tmp_path: Path) -> Callable[..., None]:
    """Plays each case on a small project of its own, and reports every one that failed, by its name."""
    return small_project.play(Small, tmp_path)


# ---------------------------------------------------------------- D1: what the module itself says

GREEN_ONE = "GREEN: const-questions: 1 document(s) examined for 4 marker(s), 1 Markdown file(s) scanned"
WHY = (
    "  why: a delivered document holds resolved decisions only: a marker left in it defers the question to a"
    " reader who may never see it"
)
FIX = (
    "resolve the question in the text; if the decider is absent, replace the marker by a named blocker —"
    " 'blocked: <who> must decide <what>' — and halt that part; a draft whose own convention keeps markers"
    " until delivery is taken out of const-questions.territories by a negated pattern in constitution.yaml"
)
SKILL_LINE = (
    "const-questions: load the skill const-questions:ask-or-decide before you fix this — it teaches the rule"
    " and the fix"
)


def relay(lines: tuple[str, ...], means: str, fix: str | None = None) -> Seen:
    return Seen(Kind.RELAY, "check-open-questions.sh --scan", lines, means, fix)


def d1_green(small: Small) -> None:
    saw(
        small.look("D1"),
        relay((GREEN_ONE,), "The scan passes. No covered document carries a marker outside code."),
    )


def d1_red(small: Small) -> None:
    small.write(DOC, NOTE + "\nTBD: who owns this\n")
    small.commit("a marker")
    saw(
        small.look("D1"),
        relay(
            (
                "RED: docs/notes/a.md:6: open question marker 'TBD' — TBD: who owns this",
                WHY,
                f"  fix: {FIX}",
                "RED: 1 finding(s) — 1 document(s) examined for 4 marker(s), 1 Markdown file(s) scanned",
                SKILL_LINE,
            ),
            "A covered document carries an open-question marker, or the territories cover no file. The scan"
            " is red, so CI that runs it stops a change.",
            FIX,
        ),
    )


def d1_dead_territories(small: Small) -> None:
    small.dials(territories=["doc/**"])
    small.commit("a dead pattern")
    looked = small.look("D1")
    same(looked.seen[0].evidence[0], "RED: constitution.yaml: const-questions.territories ['doc/**'] matches"
         " no Markdown file git lists")  # fmt: skip
    same(looked.seen[0].means[:27], "A covered document carries ")


def d1_nothing_to_examine(small: Small) -> None:
    small.git("rm", "-q", DOC)
    small.commit("no Markdown file")
    same(small.look("D1").seen[0].means, "The module examines no document in this project.")


def d1_refused(small: Small) -> None:
    small.dials(territories=[])
    saw(
        small.look("D1"),
        relay(
            (
                "BROKEN: constitution.yaml: const-questions.territories must be a non-empty list of path"
                ' patterns — fix: write the patterns of the documents to cover, one per line under "- ", or'
                " leave the key out to cover every Markdown file; an empty list would examine nothing in"
                " silence",
                "BROKEN: the check could not run — 0 documents examined",
            ),
            "The check stops here. No document is checked, at a write or in the scan, until this is mended.",
        ),
    )


def d1_no_dials(small: Small) -> None:
    (small.root / "constitution.yaml").unlink()
    small.commit("no dials")
    looked = small.look("D1")
    same(looked.seen[0].means, "The module examines no document in this project.")


@item(32, "D1 relays the scan's own lines word for word, and says what they mean here")
def test_d1(play: Callable[..., None]) -> None:
    play(d1_green, d1_red, d1_dead_territories, d1_nothing_to_examine, d1_refused, d1_no_dials)


# ---------------------------------------------------------------- D2 to D4: the markers


def d2_left_out(small: Small) -> None:
    small.dials(markers=["[decide:", "TBD"])
    small.write("docs/b.md", "# B\n\nTODO: one\n\nFIXME two\n\n`TODO` in code\n")
    small.commit("two defaults left out")
    saw(
        small.look("D2"),
        Seen(
            Kind.FACT,
            "`const-questions.markers` in `constitution.yaml`",
            (
                "it leaves out the defaults 'TODO', 'FIXME'",
                "covered documents carry them on 2 lines:",
                "`docs/b.md:3`: TODO: one",
                "`docs/b.md:5`: FIXME two",
            ),
            "A document that carries one of these is written and scanned with no word. That may be meant.",
        ),
    )


def d2_none_there(small: Small) -> None:
    small.dials(markers=["TBD"])
    looked = small.look("D2")
    same(looked.seen[0].evidence, ("it leaves out the defaults '[decide:', 'TODO', 'FIXME'",
                                   "no covered document carries them today"))  # fmt: skip


def d2_all_kept(small: Small) -> None:
    small.dials(markers=["[decide:", "TODO", "TBD", "FIXME", "OPEN:"])
    quiet(small.look("D2"), "5 markers")


def d2_not_set(small: Small) -> None:
    idle(small.look("D2"), "`markers` is not set, so the four defaults are looked for")


def d2_refused(small: Small) -> None:
    small.dials(markers=[])
    stopped(small.look("D2"), REFUSED)


@item(33, "D2 tells the defaults that `markers` leaves out, with the lines that carry them")
def test_d2(play: Callable[..., None]) -> None:
    play(d2_left_out, d2_none_there, d2_all_kept, d2_not_set, d2_refused)


def d3_default_case(small: Small) -> None:
    small.dials(markers=["[decide:", "todo", "TBD", "FIXME"])
    small.write("docs/b.md", "# B\n\nTODO: one\n")
    small.commit("a default in small letters")
    saw(
        small.look("D3"),
        Seen(
            Kind.FINDING,
            "'todo' in `const-questions.markers` in `constitution.yaml`",
            (
                "the match is case-sensitive, so 'todo' does not find 'TODO'",
                "'TODO' stands on 1 line of covered documents:",
                "`docs/b.md:3`: TODO: one",
            ),
            "The gate finds the marker only as 'todo' is written, and 'TODO' passes.",
            "In `constitution.yaml`, write 'TODO' in the place of 'todo' in `const-questions.markers`, or add"
            " it beside it.",
        ),
    )


def d3_other_case(small: Small) -> None:
    small.dials(markers=["Open:"])
    small.write("docs/b.md", "# B\n\nOPEN: who\n\nopen: a word of prose\n")
    small.commit("capitals alone")
    saw(
        small.look("D3"),
        Seen(
            Kind.FACT,
            "'Open:' in `const-questions.markers` in `constitution.yaml`",
            (
                "no covered document carries 'Open:', and 'OPEN:' stands on 1 line:",
                "`docs/b.md:3`: OPEN: who",
            ),
            "The match is case-sensitive, so these lines pass. That may be meant.",
        ),
    )


def d3_small_letters_are_prose(small: Small) -> None:
    """A default in small letters in a sentence is a word of prose, and no fact."""
    small.write("docs/b.md", "# B\n\nThe todo list of the shop is short.\n")
    small.commit("prose")
    quiet(small.look("D3"), "4 markers")


def d3_both_cases(small: Small) -> None:
    """A marker whose own case stands beside its capitals is no fact: the case written is in use."""
    small.dials(markers=["Open:"])
    small.write("docs/b.md", "# B\n\nOPEN: who\n\nOpen: when\n")
    small.commit("both cases")
    quiet(small.look("D3"), "1 marker")


@item(34, "D3 names a default written in another letter case, and a marker whose capitals alone stand")
def test_d3(play: Callable[..., None]) -> None:
    play(d3_default_case, d3_other_case, d3_small_letters_are_prose, d3_both_cases)


def d4_pattern(small: Small) -> None:
    small.dials(markers=["TODO|FIXME", "TBD.*", "[decide:"])
    saw(
        small.look("D4"),
        Seen(
            Kind.FINDING,
            "'TODO|FIXME' in `const-questions.markers` in `constitution.yaml`",
            (
                "it is written as a pattern, and the gate reads each marker as plain text, sign for sign",
                "no covered document carries it as written",
            ),
            "The marker is found only where these very signs stand, so the texts it was meant to find pass.",
            "In `constitution.yaml`, write each text as one entry of `const-questions.markers`: 'TODO',"
            " 'FIXME'.",
        ),
        Seen(
            Kind.FINDING,
            "'TBD.*' in `const-questions.markers` in `constitution.yaml`",
            (
                "it is written as a pattern, and the gate reads each marker as plain text, sign for sign",
                "no covered document carries it as written",
            ),
            "The marker is found only where these very signs stand, so the texts it was meant to find pass.",
        ),
    )


def d4_a_part_is_no_plain_text(small: Small) -> None:
    """Of a list between `|` signs, a fix that leaves a part out would be read as the whole of it."""
    small.dials(markers=["TODO|\\bTBD\\b"])
    same([each.fix for each in small.look("D4").seen], [None])


def d4_plain(small: Small) -> None:
    small.dials(markers=["[decide:", "TODO", "OPEN?"])
    quiet(small.look("D4"), "3 markers")


def d4_plain_signs(small: Small) -> None:
    """A bracket, a dash or emphasis is plain text in a marker, and no pattern."""
    small.dials(markers=["[decide-later]", "**Open:**", "TODO | FIXME"])
    quiet(small.look("D4"), "3 markers")


@item(35, "D4 names a marker written as a pattern, which the gate reads sign for sign")
def test_d4(play: Callable[..., None]) -> None:
    play(d4_pattern, d4_a_part_is_no_plain_text, d4_plain, d4_plain_signs)


# ---------------------------------------------------------------- D5 to D7: the territories


def d5_dead_beside_live(small: Small) -> None:
    small.dials(territories=["docs/**", "Docs/notes/**", "./docs/notes/**"])
    small.commit("dead beside live")
    saw(
        small.look("D5"),
        Seen(
            Kind.FINDING,
            "`Docs/notes/**` in `const-questions.territories` in `constitution.yaml`",
            ("no Markdown file that git lists matches it, while another pattern of the list does",),
            "The pattern covers nothing. The scan stays green, since the other patterns reach files.",
            "In `constitution.yaml`, write the pattern of `const-questions.territories` in the letter case of"
            " `docs/notes/a.md`: the patterns are case-sensitive.",
        ),
        Seen(
            Kind.FINDING,
            "`./docs/notes/**` in `const-questions.territories` in `constitution.yaml`",
            ("no Markdown file that git lists matches it, while another pattern of the list does",),
            "The pattern covers nothing. The scan stays green, since the other patterns reach files.",
            "In `constitution.yaml`, write `docs/notes/**` in the place of `./docs/notes/**` in"
            " `const-questions.territories`: the patterns take no leading `./`.",
        ),
    )


def d5_two_changes_in_one(small: Small) -> None:
    """A pattern with a leading `./` and another letter case: the fix names both changes."""
    small.dials(territories=["docs/**", "./Docs/notes/**"])
    small.commit("two faults in one pattern")
    same(
        small.look("D5").seen[0].fix,
        "In `constitution.yaml`, write the pattern of `const-questions.territories` in the letter case of"
        " `docs/notes/a.md` and with no leading `./`: the patterns are case-sensitive.",
    )


def d5_all_dead(small: Small) -> None:
    """A list that reaches no file at all is Q2 of the scan, which D1 passes on."""
    small.dials(territories=["doc/**"])
    quiet(small.look("D5"), "1 pattern with no `!`")


def d5_not_set(small: Small) -> None:
    idle(small.look("D5"), "`territories` is not set, so every Markdown file is covered")


@item(36, "D5 names a pattern of `territories` that reaches no document beside one that does")
def test_d5(play: Callable[..., None]) -> None:
    play(d5_dead_beside_live, d5_two_changes_in_one, d5_all_dead, d5_not_set)


def d6_negated(small: Small) -> None:
    small.dials(territories=["*.md", "!drafts/*.md", "!docs/*/a*.md", "!old/**"])
    small.write("drafts/x.md", "# X\n")
    small.write("docs/guides/about.md", "# About\n")
    small.write("README.md", "# R\n")
    small.commit("negated patterns")
    saw(
        small.look("D6"),
        Seen(
            Kind.FACT,
            "`!drafts/*.md` in `const-questions.territories` in `constitution.yaml`",
            ("a pattern with a wildcard, it takes out 1 document: `drafts/x.md`",),
            "A draft is taken out by its own path, or with its whole directory by a closing `/**`. A"
            " wildcard also hides a finished document that comes to match it, so its open questions pass.",
        ),
        Seen(
            Kind.FACT,
            "`!docs/*/a*.md` in `const-questions.territories` in `constitution.yaml`",
            (
                "it takes out 2 of the 3 documents the other patterns cover: `docs/guides/about.md`,"
                " `docs/notes/a.md`",
            ),
            "Most documents are never checked for an open question, at a write or in the scan.",
        ),
        Seen(
            Kind.FACT,
            "`!old/**` in `const-questions.territories` in `constitution.yaml`",
            ("it takes no covered document out",),
            "It does nothing today. It may wait for a draft to come.",
        ),
    )


def d6_by_its_path(small: Small) -> None:
    """A draft by its own path, and a whole directory of drafts, are taken out on purpose."""
    small.dials(territories=["*.md", "!docs/notes/a.md", "!drafts/**"])
    for path in ("README.md", "docs/b.md", "docs/c.md", "drafts/x.md"):
        small.write(path, "# A page\n")
    small.commit("drafts by their path")
    quiet(small.look("D6"), "2 negated patterns")


def d6_none(small: Small) -> None:
    idle(small.look("D6"), "`territories` holds no negated pattern")


@item(37, "D6 tells what each negated pattern of `territories` takes out")
def test_d6(play: Callable[..., None]) -> None:
    play(d6_negated, d6_by_its_path, d6_none)


def d7_not_covered(small: Small) -> None:
    small.dials(territories=["docs/**"])
    small.write("README.md", "# R\n")
    small.write("notes/one.md", "# One\n")
    small.write("notes/two.md", "# Two\n")
    small.commit("outside the territories")
    saw(
        small.look("D7"),
        Seen(
            Kind.FACT,
            "`const-questions.territories` in `constitution.yaml`",
            ("3 of 4 Markdown files stand outside the territories: `notes/` 2 of 2, the top folder 1 of 1",),
            "Their open questions are never looked for, at a write or in the scan.",
        ),
    )


def d7_all_covered(small: Small) -> None:
    quiet(small.look("D7"))


@item(38, "D7 counts the documents no territory covers, by folder")
def test_d7(play: Callable[..., None]) -> None:
    play(d7_not_covered, d7_all_covered)


# ---------------------------------------------------------------- D8 to D10: the hook and CI


def d8_warns(small: Small) -> None:
    small.dials(severity="warn")
    saw(
        small.look("D8"),
        Seen(
            Kind.FACT,
            "`const-questions.severity` in `constitution.yaml`",
            ("`severity: warn`", "the scan is green, so `block` would stop no write that is made today"),
            "A write that leaves a marker in a covered document goes through. The session and you are told,"
            " and the document holds the marker.",
            "In `constitution.yaml`, set `severity: block` under `const-questions`.",
        ),
    )


def d8_warns_red(small: Small) -> None:
    small.dials(severity="warn")
    small.write(DOC, NOTE + "\nTBD who\n")
    small.commit("warn and a marker")
    looked = small.look("D8")
    same((looked.seen[0].evidence, looked.seen[0].fix), (("`severity: warn`",), None))


def d8_blocks(small: Small) -> None:
    quiet(small.look("D8"))


@item(
    39, "D8 tells that the hook does not block, and that `block` would cost nothing where the scan is green"
)
def test_d8(play: Callable[..., None]) -> None:
    play(d8_warns, d8_warns_red, d8_blocks)


def d9_blocks(small: Small, severity: str | None) -> None:
    if severity is not None:
        small.dials(severity=severity)
        small.commit("the severity")
    quiet(small.look("D9"))
    same(small.git("status", "--porcelain"), "")


def d9_silent(small: Small) -> None:
    plugin = small.copied_plugin("#!/bin/sh\necho 'GREEN: const-questions: 1 document examined'\n", SCAN)
    saw(
        small.look("D9", plugin),
        Seen(
            Kind.FINDING,
            "the hook before a write, check-open-questions.sh",
            (
                "a write that gives `docs/notes/a.md` a line with '[decide:' got exit 0",
                "GREEN: const-questions: 1 document examined",
            ),
            "The hook does not refuse a write that leaves a marker, nor report it.",
        ),
    )


def d9_warns_with_no_report(small: Small) -> None:
    """Under `warn`, a hook that names the red and gives the session no report of it is silent to the
    session."""
    small.dials(severity="warn")
    small.commit("warn")
    plugin = small.copied_plugin("#!/bin/sh\necho 'RED: docs/notes/a.md:6: open question marker'\n", SCAN)
    looked = small.look("D9", plugin)
    same([thing.what for thing in looked.seen], ["the hook before a write, check-open-questions.sh"])


def d9_breaks(small: Small) -> None:
    plugin = small.copied_plugin("#!/bin/sh\necho 'BROKEN: no' >&2\nexit 1\n", SCAN)
    saw(
        small.look("D9", plugin),
        Seen(
            Kind.FINDING,
            "the hook before a write, check-open-questions.sh",
            ("BROKEN: no",),
            "The hook fails at each write of a Markdown file. A failure blocks nothing, so every marker"
            " passes.",
        ),
    )


def d9_hooks_off(small: Small) -> None:
    small.write_json(SETTINGS, {"disableAllHooks": True})
    small.commit("hooks off")
    stopped(small.look("D9"), "`disableAllHooks` stands in .claude/settings.json, so no hook runs here")


def d9_switched_off(small: Small) -> None:
    small.write_json(LOCAL_SETTINGS, {"enabledPlugins": {"const-questions@kit": False}})
    stopped(
        small.look("D9"),
        "`enabledPlugins` of .claude/settings.local.json switches this module off, so its hook does not run"
        " here",
    )


def d9_no_place_for_a_marker(small: Small) -> None:
    """A page that ends in an open fence, where the gate reads no marker, and a link in the page's place."""
    small.write(DOC, NOTE + "\n```\nan open fence\n")
    small.commit("an open fence")
    stopped(small.look("D9"), "a line with '[decide:' is not read as a marker, so the hook cannot be tried")
    small.write("page.txt", NOTE)
    (small.root / DOC).unlink()
    (small.root / DOC).symlink_to("../../page.txt")
    small.commit("a link")
    stopped(small.look("D9"), "`docs/notes/a.md` is no plain file in the copy")


def d9_nothing_tracked(small: Small) -> None:
    small.dials(territories=["new/**"])
    small.write("new/draft.md", "# Draft\n")
    idle(small.look("D9"), "no covered document is tracked by git")


@item(40, "D9 gives a covered document a marker in a copy, and tells a hook that lets the write through")
def test_d9(play: Callable[..., None]) -> None:
    play(
        partial(d9_blocks, severity=None),
        partial(d9_blocks, severity="warn"),
        d9_silent,
        d9_breaks,
        d9_warns_with_no_report,
        d9_hooks_off,
        d9_switched_off,
        d9_nothing_tracked,
        d9_no_place_for_a_marker,
    )


def d10_no_ci(small: Small) -> None:
    saw(
        small.look("D10"),
        Seen(
            Kind.FACT,
            "the project's CI",
            ("git ls-files shows no CI file of a service this check knows",),
            "The hook sees a write through the file tools alone. A marker that a shell command, a merge or an"
            " editor leaves is found only when someone runs the scan.",
        ),
    )


def d10_no_call(small: Small) -> None:
    small.write(WORKFLOW, "on: push\njobs:\n  a:\n    steps:\n      - run: make test\n")
    small.commit("ci")
    saw(
        small.look("D10"),
        Seen(
            Kind.FACT,
            "`.github/workflows/ci.yml`",
            ("neither these files nor the files they name call `check-open-questions.sh` with `--scan`",),
            "This check looks no deeper, into a make target, a script of `package.json`, a path in a"
            " variable or a script of a script. The hook sees a write through the file tools alone. A marker"
            " that a shell command, a merge or an editor leaves can land, unless CI runs the scan.",
        ),
    )


def d10_calls_the_scan(small: Small) -> None:
    small.write(WORKFLOW, "on: push\njobs:\n  a:\n    steps:\n      - run: sh ci/check.sh\n")
    small.write("ci/check.sh", "sh plugin/scripts/check-open-questions.sh --scan\n")
    small.commit("ci by a script")
    quiet(small.look("D10"))


def d10_comment_is_no_call(small: Small) -> None:
    small.write(WORKFLOW, "on: push\n# sh check-open-questions.sh --scan\njobs: {}\n")
    small.commit("a comment")
    same(small.look("D10").seen[0].what, "`.github/workflows/ci.yml`")


def d10_calls_the_py_file(small: Small) -> None:
    small.write(WORKFLOW, "steps:\n  - run: python3 plugin/scripts/check-open-questions.py --scan\n")
    small.commit("CI")
    quiet(small.look("D10"))


@item(41, "D10 tells whether CI runs the scan")
def test_d10(play: Callable[..., None]) -> None:
    play(d10_no_ci, d10_no_call, d10_calls_the_scan, d10_comment_is_no_call, d10_calls_the_py_file)


# ---------------------------------------------------------------- D11 and D12: the dials the skill reads

PROSE = (
    "The skill reads this dial as prose, and no gate checks its form, so it may read it otherwise than meant."
)


def skill_dial(key: str, number: int | None, evidence: str, fix: str) -> Seen:
    what = f"`const-questions.{key}` in `constitution.yaml`" + ("" if number is None else f", entry {number}")
    return Seen(Kind.FINDING, what, (evidence,), PROSE, fix)


def d11_faults(small: Small) -> None:
    small.dials(
        preferences=[
            {"decider": "Mira Stone", "pick": "Letter", "asks": ["records"]},
            "Mira",
            {"decider": "mira stone", "ask": "records", "decide": ["names"]},
            {"decider": "", "ask": ["names"], "decide": ["names"]},
        ]
    )
    saw(
        small.look("D11"),
        skill_dial(
            "preferences",
            1,
            "it holds `asks`, which is none of `decider`, `ask`, `decide` and `pick`",
            "In `constitution.yaml`, write the keys as `decider`, `ask`, `decide` and `pick`.",
        ),
        skill_dial(
            "preferences",
            1,
            "`pick: Letter`, and `pick` takes `tool` or `letter`",
            "In `constitution.yaml`, write `pick: tool` or `pick: letter`.",
        ),
        skill_dial(
            "preferences",
            2,
            "it is no entry of keys",
            "In `constitution.yaml`, give it the keys `decider`, and `ask`, `decide` or `pick`.",
        ),
        skill_dial(
            "preferences",
            3,
            "it names the decider 'mira stone', as entry 1 does",
            "In `constitution.yaml`, keep one entry for 'mira stone'.",
        ),
        skill_dial(
            "preferences",
            3,
            "`ask` is no list of topics",
            'In `constitution.yaml`, write `ask` as a list of topics, one per line under "- ".',
        ),
        skill_dial(
            "preferences",
            4,
            "`decider` holds no name",
            "In `constitution.yaml`, write in `decider` the name of the person whose wishes the entry gives.",
        ),
        skill_dial(
            "preferences",
            4,
            "`names` stands both in `ask` and in `decide`",
            "In `constitution.yaml`, keep each topic in one of the two.",
        ),
    )


def d11_no_list(small: Small) -> None:
    small.dials(preferences={"decider": "Mira"})
    saw(
        small.look("D11"),
        skill_dial(
            "preferences",
            None,
            "it is no list",
            "In `constitution.yaml`, write it as a list, each entry with `decider`, and `ask`, `decide` or"
            " `pick`.",
        ),
    )


def d11_sound(small: Small) -> None:
    small.dials(
        preferences=[{"decider": "Mira Stone", "ask": ["records"], "decide": ["names"], "pick": "tool"}]
    )
    quiet(small.look("D11"), "1 entry")


def d11_none(small: Small) -> None:
    idle(
        small.look("D11"),
        "`preferences` holds no entry, so the skill asks who decides at the first recorded choice",
    )


@item(42, "D11 tells an entry of `preferences` of another form than the skill reads")
def test_d11(play: Callable[..., None]) -> None:
    play(d11_faults, d11_no_list, d11_sound, d11_none)


def d12_faults(small: Small) -> None:
    small.dials(boundary_examples=[{"ask": "records"}, {"ask": "", "decide": "a name"}, "a pair"])
    saw(
        small.look("D12"),
        skill_dial(
            "boundary_examples",
            1,
            "its keys are `ask`",
            "In `constitution.yaml`, give it the two keys `ask` and `decide`, each a call in one line, and no"
            " other.",
        ),
        skill_dial(
            "boundary_examples",
            2,
            "`ask` holds no text",
            "In `constitution.yaml`, write in each of the two a call in one line.",
        ),
        skill_dial(
            "boundary_examples",
            3,
            "it has no keys",
            "In `constitution.yaml`, give it the two keys `ask` and `decide`, each a call in one line, and no"
            " other.",
        ),
    )


def d12_sound(small: Small) -> None:
    small.dials(boundary_examples=[{"ask": "where records live", "decide": "a scratch file's name"}])
    quiet(small.look("D12"), "1 entry")


def d12_none(small: Small) -> None:
    idle(small.look("D12"), "`boundary_examples` holds no entry, so the skill's own pairs alone apply")


@item(43, "D12 tells an entry of `boundary_examples` that is no pair of `ask` and `decide`")
def test_d12(play: Callable[..., None]) -> None:
    play(d12_faults, d12_sound, d12_none)


# ---------------------------------------------------------------- D13 and D14


def d13_past_other_faults(small: Small) -> None:
    """Another setting that the module refuses does not keep the entries from being judged."""
    small.dials(territories=[], accepted=[{"scenario": "QU-4", "seen": "ASKED", "reason": "we ask"}])
    quiet(small.look("D13"), "1 entry")


@item(44, "D13 tells an entry of `accepted` that accepts nothing, and two for one end")
def test_d13(play: Callable[..., None]) -> None:
    play(*accepting.of_the_check("D13"), d13_past_other_faults)


def d14_misspelt(small: Small) -> None:
    small.write(
        "constitution.yaml", "module_prefix: const-\nconst-questons:\n  severity: warn\nconst-locations: {}\n"
    )
    saw(
        small.look("D14"),
        Seen(
            Kind.FINDING,
            "`const-questons` in `constitution.yaml`",
            ("the top-level key `const-questons` is close to `const-questions`",),
            "No module reads this block. What it sets does not hold, and the module runs on its own settings"
            " alone.",
            "In `constitution.yaml`, rename `const-questons` to `const-questions`.",
        ),
    )


def d14_two_letters_off(small: Small) -> None:
    small.write("constitution.yaml", "module_prefix: const-\nconst-qestion:\n  severity: warn\n")
    same(small.look("D14").seen[0].what, "`const-qestion` in `constitution.yaml`")


def d14_beside(small: Small) -> None:
    small.write(
        "constitution.yaml",
        "module_prefix: const-\nconst-questions: {}\nConst-Question:\n  markers: [OPEN]\n",
    )
    looked = small.look("D14")
    same(looked.seen[0].evidence[1], "`const-questions` stands beside it")
    same(
        looked.seen[0].fix,
        "In `constitution.yaml`, move what `Const-Question` holds under `const-questions`.",
    )


def d14_sound(small: Small) -> None:
    quiet(small.look("D14"), "2 top-level keys")


def d14_no_dials(small: Small) -> None:
    (small.root / "constitution.yaml").unlink()
    idle(small.look("D14"), "there is no `constitution.yaml`, so the module checks nothing")


def d14_no_such_date(small: Small) -> None:
    """A value that looks like a date and is none: the file is one that cannot be read."""
    small.write("constitution.yaml", "module_prefix: const-\nsince: 2026-02-31\n")
    stopped(small.look("D14"), "the module refuses its settings; D1 gives its line")


@item(45, "D14 names a block of the dials file whose name is this module's, misspelt")
def test_d14(play: Callable[..., None]) -> None:
    play(d14_misspelt, d14_two_letters_off, d14_beside, d14_sound, d14_no_dials, d14_no_such_date)


# ---------------------------------------------------------------- the entry


def entry_checks(small: Small) -> None:
    result = small.entry("--checks", "--scratch", str(small.home / "s"))
    same(result.code, 0)
    lines = result.stdout.splitlines()
    same(
        [line.split("  ")[0] for line in lines if line[:1] == "D"],
        [check.key for check in diagnose_checks.CHECKS],
    )
    same(
        lines[-1], "8 of 14 checks ran, 0 could not, 6 had nothing to look at. finding: 0, fact: 1, relay: 1"
    )
    same(small.git("status", "--porcelain"), "")


def entry_misinvoked(small: Small) -> None:
    result = small.entry("--checks", "--run", "QU-1")
    same(result.code, 1)


def entry_no_shared_package(small: Small) -> None:
    python_with(small.home, f"PYTHONPATH= exec '{sys.executable}' -S")  # no site folder, so no package
    result = small.entry("--checks")
    same(result.code, 1)
    same(
        result.stderr.splitlines(),
        [
            "BROKEN: const-questions needs the Python package constitution-layer-kit 2.15.0 or a later 2.x"
            " release, and python3 cannot import it — fix: install it for python3 as"
            f" {PLUGIN / 'INSTALL.md'} says",
            CLOSING,
        ],
    )


def entry_no_python(small: Small) -> None:
    command = [H.sh, str(PLUGIN / "scripts" / "diagnose.sh")]
    result = H.run_gate("", ("--checks",), command=command, cwd=small.root, env={"PATH": "/nonexistent"})
    same(result.code, 1)
    same(
        result.stderr.splitlines(),
        [
            "BROKEN: const-questions needs python3 — fix: install Python 3.12 or newer"
            " (https://www.python.org/downloads/)",
            CLOSING,
        ],
    )


@item(
    46,
    "the entry `diagnose.sh`: `--checks` exits 0 with every check in order, and a run that cannot be made"
    " exits 1",
)
def test_entry(play: Callable[..., None]) -> None:
    play(entry_checks, entry_misinvoked, entry_no_shared_package, entry_no_python)
