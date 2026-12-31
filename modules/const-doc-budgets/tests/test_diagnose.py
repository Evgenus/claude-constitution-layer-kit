"""Fixtures of the checks of the module's setup, D1 to D14, and of the entry that runs them.

Each item plays several cases, each on a small project of its own; a failure names its case. For each check a
case shows the fault and another, in a sound project, shows it quiet; where a check can stop or find nothing
to look at, a case shows each way. Every text is typed by hand.

The small project and the ways to look at it are the shared `testing.small_project`. The cases of the dial
`accepted` are those of `testing.accepting`."""

from __future__ import annotations

import datetime
import json
import shutil
import sys
from collections.abc import Callable
from functools import partial
from pathlib import Path

import pytest
from budgets_gate import diagnose_checks, diagnose_scenarios, start
from constitution_layer_kit.diagnose import report
from constitution_layer_kit.diagnose.model import Kind, Seen
from constitution_layer_kit.testing import accepting, small_project
from constitution_layer_kit.testing.acceptance import item
from constitution_layer_kit.testing.harness import SHARED, Result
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

DIAGNOSED = Diagnosed(start.DIAGNOSE, diagnose_checks.CHECKS, diagnose_scenarios.SCENARIOS, RUNS, PROJECT)
PLUGIN = DIAGNOSED.plugin
CHECKS = {check.key: check for check in diagnose_checks.CHECKS}
NOTE = "# A\n\nA few lines of text.\nAnd one more.\n"  # 40 characters
DOC = "docs/notes/a.md"
FIRST_DAY = "2026-11-01"
WORKFLOW = ".github/workflows/ci.yml"
SETTINGS = ".claude/settings.json"
LOCAL_SETTINGS = ".claude/settings.local.json"
CLOSING = "BROKEN: the checks could not run — none was made"
ENTRY = "the entry 'notes' of `const-doc-budgets.ceilings` in `constitution.yaml`"
REFUSED = "the module refuses its settings; D1 gives its line"
NO_CEILING = "`ceilings` is empty, so no document is measured; D1 says so"


def ceiling(
    name: str = "notes",
    paths: tuple[str, ...] = ("docs/notes/**",),
    most: int = 1000,
    level: str = "warning",
    start: str = FIRST_DAY,
    end: str = FIRST_DAY,
) -> dict[str, object]:
    """One entry of `ceilings`, the first state's by default."""
    return {
        "name": name,
        "paths": list(paths),
        "max": most,
        "level": level,
        "window": {"from": start, "to": end},
    }


NOTES = ceiling()


def text_of(length: int) -> str:
    """A document of exactly this many characters, the first state's text first."""
    return NOTE + "x" * (length - len(NOTE) - 1) + "\n"


class Small(small_project.Small):
    """The module's own small project. Its first state: one document under one ceiling at warning, committed
    on the first day of its window."""

    diagnosed = DIAGNOSED

    def first(self) -> None:
        self.write(DOC, NOTE)
        self.dials(ceilings=[NOTES])
        self.commit("the first commit", date=FIRST_DAY)

    def commit(self, *paragraphs: str, date: str | None = None) -> str:
        """`date`, written YYYY-MM-DD, is the commit's day of author and committer, at noon: the history
        report counts a day as the committer's."""
        with pytest.MonkeyPatch.context() as patch:
            if date is not None:
                patch.setenv("GIT_AUTHOR_DATE", f"{date}T12:00:00")
                patch.setenv("GIT_COMMITTER_DATE", f"{date}T12:00:00")
            return super().commit(*paragraphs)


@pytest.fixture
def play(tmp_path: Path) -> Callable[..., None]:
    return small_project.play(Small, tmp_path)


# ---------------------------------------------------------------- D1 to D3: what the module itself says

GREEN_ONE = (
    "GREEN: const-doc-budgets: 1 document(s) measured under 1 ceiling(s) and 0 departure(s), 1 Markdown"
    " file(s)"
    " scanned"
)


def relay(lines: tuple[str, ...], means: str, fix: str | None = None) -> Seen:
    return Seen(Kind.RELAY, "check-budgets.sh --scan", lines, means, fix)


def d1_green(small: Small) -> None:
    saw(
        small.look("D1"),
        relay(
            (
                "note: ceiling 'notes' — 1,000 characters, warning, window 2026-11-01 to 2026-11-01: 1"
                " document(s), the longest docs/notes/a.md at 40, 960 to spare",
                GREEN_ONE,
            ),
            "The scan passes. No document is over its ceiling, save those that a departure lifts.",
        ),
    )


def d1_red_at_error(small: Small) -> None:
    small.dials(ceilings=[ceiling(level="error", end="2026-12-01")])
    small.write(DOC, text_of(1001))
    small.commit("one character too many")
    fix = (
        "shorten it by 1 characters or more, or split it into documents that each stay at or under 1,000; the"
        " ceiling for this repository is the entry 'notes' of const-doc-budgets.ceilings in"
        " constitution.yaml;"
        " for a document that must stand as written, declare the departure with its reason: add to"
        " const-doc-budgets.departures an entry {paths: [<the file, or a pattern of the documents that"
        " stand>], allow: [notes], reason: <why they stand, in one line>}"
    )
    saw(
        small.look("D1"),
        relay(
            (
                "note: ceiling 'notes' — 1,000 characters, error, window 2026-11-01 to 2026-12-01: 1"
                " document(s), the longest docs/notes/a.md at 1,001, over by 1",
                "RED: docs/notes/a.md: 1,001 characters, over the ceiling 'notes' of 1,000 by 1",
                "  why: a document longer than its kind was observed to need makes every reader, and every"
                " session that loads it, pay for text the kind did not need",
                f"  fix: {fix}",
                "RED: 1 finding(s) — 1 document(s) measured under 1 ceiling(s) and 0 departure(s), 1 Markdown"
                " file(s) scanned",
                "const-doc-budgets: load the skill const-doc-budgets:set-ceilings before you fix this — it"
                " teaches the rule and the fix",
            ),
            "A document is over a ceiling that blocks. The scan is red, so CI that runs it stops a change.",
            fix,
        ),
    )


def d1_two_reds_no_one_fix(small: Small) -> None:
    """Two findings: the lines hold both fixes, and no one fix is offered."""
    small.dials(ceilings=[ceiling(level="error", end="2026-12-01")])
    small.write(DOC, text_of(1001))
    small.write("docs/notes/b.md", text_of(1002))
    small.commit("two too long")
    looked = small.look("D1")
    same((looked.stopped, looked.idle, [thing.kind for thing in looked.seen]), (None, None, [Kind.RELAY]))
    same(sum(line.startswith("  fix: shorten it by ") for line in looked.seen[0].evidence), 2)
    same(looked.seen[0].fix, None)


def d1_dials_refused(small: Small) -> None:
    small.dials(ceilings="all")
    saw(
        small.look("D1"),
        relay(
            (
                "BROKEN: constitution.yaml: const-doc-budgets.ceilings must be a list of entries — fix:"
                ' write one entry per "- " item with the fields name, paths, max, level and window; leave'
                " the key out, or write [], for no ceiling",
                "BROKEN: the check could not run — 0 documents examined",
            ),
            "The scan stops here and measures no document until this is mended. After a write, the hook can"
            " stop in the same way.",
        ),
    )


def d1_no_ceiling(small: Small) -> None:
    small.dials(ceilings=[])
    saw(
        small.look("D1"),
        relay(
            (
                "GREEN: const-doc-budgets: 0 document(s) measured under 0 ceiling(s) and 0 departure(s), 1"
                " Markdown file(s) scanned",
            ),
            "The module measures nothing in this project.",
        ),
    )


def d1_holds_nothing(small: Small) -> None:
    """A ceiling whose patterns reach no document: the scan is green and measures nothing."""
    small.dials(ceilings=[ceiling(paths=("doc/notes/**",))])
    saw(
        small.look("D1"),
        relay(
            (
                "note: ceiling 'notes' — 1,000 characters, warning, window 2026-11-01 to"
                " 2026-11-01: no document",
                "GREEN: const-doc-budgets: 0 document(s) measured under 1 ceiling(s) and 0 departure(s), 1"
                " Markdown file(s) scanned",
            ),
            "The module measures nothing in this project.",
        ),
    )


def d1_no_dials(small: Small) -> None:
    (small.root / "constitution.yaml").unlink()
    saw(
        small.look("D1"),
        relay(
            (
                f"GREEN: const-doc-budgets: 0 documents examined — no constitution.yaml in {small.root}:"
                " nothing"
                " is claimed",
            ),
            "The module measures nothing in this project.",
        ),
    )


def d1_note_at_warning(small: Small) -> None:
    small.write(DOC, text_of(1040))
    small.commit("too long, at warning")
    saw(
        small.look("D1"),
        relay(
            (
                "note: ceiling 'notes' — 1,000 characters, warning, window 2026-11-01 to 2026-11-01: 1"
                " document(s), the longest docs/notes/a.md at 1,040, over by 40",
                "note: docs/notes/a.md: 1,040 characters, over the ceiling 'notes' of 1,000 by 40 — reported,"
                " not red, while the ceiling's level is warning; shorten it or split it before the ceiling"
                " blocks",
                GREEN_ONE,
            ),
            "The scan passes. A document is over a ceiling at warning, which is a note and not red.",
        ),
    )


@item(31, "D1 relays the scan's own lines word for word, and says what they mean here")
def test_d1(play: Callable[..., None]) -> None:
    play(
        d1_green,
        d1_red_at_error,
        d1_two_reds_no_one_fix,
        d1_dials_refused,
        d1_no_ceiling,
        d1_holds_nothing,
        d1_no_dials,
        d1_note_at_warning,
    )


START = "the hook at session start, session-start.sh"


def d2_nothing_printed(small: Small) -> None:
    quiet(small.look("D2"), "nothing is printed while a ceiling is set")


def d2_no_ceiling(small: Small) -> None:
    small.dials(ceilings=[])
    looked = small.look("D2")
    saw(
        looked,
        Seen(
            Kind.RELAY,
            START,
            (
                "const-doc-budgets: no document is measured — const-doc-budgets.ceilings is empty or absent"
                " in"
                " constitution.yaml",
            ),
            "Each session of this project is told this at its start.",
        ),
    )
    same(looked.amount, "the line it prints")


def d2_hook_that_breaks(small: Small) -> None:
    plugin = small.copied_plugin("echo 'BROKEN: no more' >&2\nexit 1\n", name="session-start.sh")
    saw(
        small.look("D2", plugin),
        Seen(
            Kind.FINDING,
            START,
            ("BROKEN: no more",),
            "The hook fails at the start of every session, and no session is told the gate's state.",
        ),
    )


@item(32, "D2 relays what a session is told at its start, and nothing while a ceiling is set")
def test_d2(play: Callable[..., None]) -> None:
    play(d2_nothing_printed, d2_no_ceiling, d2_hook_that_breaks)


def d3_over_at_warning(small: Small) -> None:
    small.write(DOC, text_of(1040))
    small.commit("too long, at warning")
    saw(
        small.look("D3"),
        Seen(
            Kind.FACT,
            ENTRY,
            ("`docs/notes/a.md` at 1,040 characters, over 1,000 by 40",),
            "The ceiling is at warning, so these documents pass today with a note after each write. The day"
            " it"
            " moves to error, each of them is red.",
        ),
    )


def d3_more_than_five(small: Small) -> None:
    for name in "bcdefg":
        small.write(f"docs/notes/{name}.md", text_of(1001))
    small.commit("six too long")
    saw(
        small.look("D3"),
        Seen(
            Kind.FACT,
            ENTRY,
            (
                "`docs/notes/b.md` at 1,001 characters, over 1,000 by 1",
                "`docs/notes/c.md` at 1,001 characters, over 1,000 by 1",
                "`docs/notes/d.md` at 1,001 characters, over 1,000 by 1",
                "`docs/notes/e.md` at 1,001 characters, over 1,000 by 1",
                "`docs/notes/f.md` at 1,001 characters, over 1,000 by 1",
                "and 1 more",
            ),
            "The ceiling is at warning, so these documents pass today with a note after each write. The day"
            " it"
            " moves to error, each of them is red.",
        ),
    )


def d3_quiet(small: Small) -> None:
    quiet(small.look("D3"))


def d3_none_at_warning(small: Small) -> None:
    small.dials(ceilings=[ceiling(level="error", end="2026-12-01")])
    idle(small.look("D3"), "no ceiling is at warning")


def d3_cannot_look(small: Small) -> None:
    small.dials(ceilings=[])
    idle(small.look("D3"), NO_CEILING)
    small.dials(ceilings="all")
    stopped(small.look("D3"), REFUSED)


@item(33, "D3 tells the documents over a ceiling at warning, which are red the day it blocks")
def test_d3(play: Callable[..., None]) -> None:
    play(d3_over_at_warning, d3_more_than_five, d3_quiet, d3_none_at_warning, d3_cannot_look)


# ---------------------------------------------------------------- D4 to D8: the ceilings and their data


def d4_ready(small: Small, day: str, days: int) -> None:
    small.write(DOC, text_of(1500))
    small.commit("a later day", date=day)
    looked = small.look("D4")
    saw(
        looked,
        Seen(
            Kind.FACT,
            ENTRY,
            (
                f"it is at warning, and the history report since 2026-11-01 holds data from 2026-11-01 to"
                f" {day},"
                f" {days} days",
                "the report's rule of thumb over those days: 2,000; set now: 1,000",
            ),
            "The ceiling has the 30 days of data it needs to block, and still only notes a document over it.",
            "In the entry 'notes' of `const-doc-budgets.ceilings` in `constitution.yaml`, set `max: 2000`,"
            f" `level: error` and `window` from 2026-11-01 to {day}, in a change of its own that names the"
            " number and the reason.",
        ),
    )
    same(looked.amount, "1 ceiling at warning")


def d4_young(small: Small) -> None:
    small.commit("a later day", date="2026-11-30")
    quiet(small.look("D4"), "1 ceiling at warning")


def d4_days_before_the_first_document(small: Small) -> None:
    late_group(small, "warning")
    quiet(small.look("D4"), "1 ceiling at warning")


def d4_none_at_warning(small: Small) -> None:
    small.dials(ceilings=[ceiling(level="error", end="2026-12-01")])
    small.commit("at error", date="2026-12-01")
    idle(small.look("D4"), "no ceiling is at warning")


def d4_no_ceiling(small: Small) -> None:
    small.dials(ceilings=[])
    idle(small.look("D4"), NO_CEILING)


@item(34, "D4 tells a ceiling at warning whose history holds the 30 days it needs to block")
def test_d4(play: Callable[..., None]) -> None:
    play(
        partial(d4_ready, day="2026-12-05", days=34),
        partial(d4_ready, day="2026-12-01", days=30),
        d4_young,
        d4_days_before_the_first_document,
        d4_none_at_warning,
        d4_no_ceiling,
    )


def d5_under_none(small: Small) -> None:
    small.write("README.md", NOTE)
    small.write("docs/other/b.md", NOTE)
    small.write("docs/other/c.md", NOTE)
    small.write("docs/notes/d.txt", NOTE)  # no Markdown file
    small.commit("three documents no ceiling holds")
    saw(
        small.look("D5"),
        Seen(
            Kind.FACT,
            "`const-doc-budgets.ceilings` in `constitution.yaml`",
            ("3 of 4 Markdown files stand under no ceiling: `docs/other/` 2 of 2, the top folder 1 of 1",),
            "Their length is never measured, after a write or in the scan.",
        ),
    )


def d5_many_folders(small: Small) -> None:
    for number in range(10):
        small.write(f"f{number}/x.md", NOTE)
    small.write("f0/y.md", NOTE)
    small.dials(ceilings=[NOTES | {"paths": ["docs/notes/**", "f0/y.md"]}])
    small.commit("ten folders")
    named = ", ".join(f"`f{number}/` 1 of {2 if number == 0 else 1}" for number in range(8))
    saw(
        small.look("D5"),
        Seen(
            Kind.FACT,
            "`const-doc-budgets.ceilings` in `constitution.yaml`",
            (f"10 of 12 Markdown files stand under no ceiling: {named}, and 2 more folders",),
            "Their length is never measured, after a write or in the scan.",
        ),
    )


def d5_untracked_counts_ignored_does_not(small: Small) -> None:
    small.write(".gitignore", "build/\n")
    small.commit("ignore build")
    small.write("build/out.md", NOTE)
    small.write("new.md", NOTE)
    saw(
        small.look("D5"),
        Seen(
            Kind.FACT,
            "`const-doc-budgets.ceilings` in `constitution.yaml`",
            ("1 of 2 Markdown files stand under no ceiling: the top folder 1 of 1",),
            "Their length is never measured, after a write or in the scan.",
        ),
    )


def d5_quiet(small: Small) -> None:
    quiet(small.look("D5"))


def d5_no_ceiling(small: Small) -> None:
    small.dials(ceilings=[])
    idle(small.look("D5"), NO_CEILING)


@item(35, "D5 counts the documents no ceiling holds, by folder")
def test_d5(play: Callable[..., None]) -> None:
    play(d5_under_none, d5_many_folders, d5_untracked_counts_ignored_does_not, d5_quiet, d5_no_ceiling)


def reaches_nothing(pattern: str, fix: str | None = None) -> Seen:
    return Seen(
        Kind.FINDING,
        f"`{pattern}` in {ENTRY}",
        ("no Markdown file that git lists matches it",),
        "The ceiling holds no document by this pattern.",
        fix,
    )


def d6_dead_pattern(small: Small) -> None:
    small.dials(ceilings=[ceiling(paths=("docs/notes/**", "docs/gone/**"))])
    looked = small.look("D6")
    saw(looked, reaches_nothing("docs/gone/**"))
    same(looked.amount, "2 patterns")


def d6_leading_dot(small: Small) -> None:
    small.dials(ceilings=[ceiling(paths=("./docs/notes/**",))])
    fix = (
        "In the entry 'notes' of `const-doc-budgets.ceilings` in `constitution.yaml`, write the pattern as"
        " `docs/notes/**`."
    )
    saw(small.look("D6"), reaches_nothing("./docs/notes/**", fix))


def d6_other_letter_case(small: Small) -> None:
    small.dials(ceilings=[ceiling(paths=("Docs/Notes/*.md",))])
    fix = (
        "Git lists `docs/notes/a.md`. In the entry 'notes' of `const-doc-budgets.ceilings` in"
        " `constitution.yaml`,"
        " write the pattern in the letter case of the files."
    )
    saw(small.look("D6"), reaches_nothing("Docs/Notes/*.md", fix))


def d6_leading_dot_and_letter_case(small: Small) -> None:
    """One fix holds both changes: either alone would leave the finding."""
    small.dials(ceilings=[ceiling(paths=("./docs/Notes/**",))])
    fix = (
        "Git lists `docs/notes/a.md`. In the entry 'notes' of `const-doc-budgets.ceilings` in"
        " `constitution.yaml`, write the pattern with no leading `./` and in the letter case of the files."
    )
    saw(small.look("D6"), reaches_nothing("./docs/Notes/**", fix))


def d6_quiet(small: Small) -> None:
    quiet(small.look("D6"), "1 pattern")


def d6_negated_pattern_skipped(small: Small) -> None:
    small.dials(ceilings=[ceiling(paths=("docs/notes/**", "!docs/gone/**"))])
    quiet(small.look("D6"), "1 pattern")


def d6_no_ceiling(small: Small) -> None:
    small.dials(ceilings=[])
    idle(small.look("D6"), NO_CEILING)


@item(36, "D6 names a pattern of a ceiling that reaches no document, with a form seen to work")
def test_d6(play: Callable[..., None]) -> None:
    play(
        d6_dead_pattern,
        d6_leading_dot,
        d6_other_letter_case,
        d6_leading_dot_and_letter_case,
        d6_quiet,
        d6_negated_pattern_skipped,
        d6_no_ceiling,
    )


OTHER_NUMBER = "The number is not the one the report gives over the ceiling's own window."


def d7_other_number(small: Small) -> None:
    small.dials(ceilings=[ceiling(most=2000)])
    small.commit("a higher number", date=FIRST_DAY)
    looked = small.look("D7")
    saw(
        looked,
        Seen(
            Kind.FACT,
            ENTRY,
            (
                "the history report, for what stood 2026-11-01 to 2026-11-01: the"
                " longest `docs/notes/a.md` at 40; plus"
                " 10 % rounded up to 1,000: 1,000; set now: 2,000",
            ),
            OTHER_NUMBER,
        ),
    )
    same(looked.amount, "1 ceiling")


def d7_document_longer_than_the_number(small: Small) -> None:
    small.write(DOC, text_of(1500))
    small.commit("longer on the same day", date=FIRST_DAY)
    saw(
        small.look("D7"),
        Seen(
            Kind.FACT,
            ENTRY,
            (
                "the history report, for what stood 2026-11-01 to 2026-11-01: the"
                " longest `docs/notes/a.md` at 1,500;"
                " plus 10 % rounded up to 1,000: 2,000; set now: 1,000",
            ),
            OTHER_NUMBER + " A document of the window is longer than the number.",
        ),
    )


def d7_growth_after_the_window(small: Small) -> None:
    """The report's days are cut at `window.to`: a document grown after it does not count."""
    small.write(DOC, text_of(5000))
    small.commit("longer after the window", date="2026-11-10")
    quiet(small.look("D7"), "1 ceiling")


def d7_departure_names_the_ceiling(small: Small) -> None:
    small.write(DOC, text_of(1500))
    lifted = {"paths": [DOC], "allow": ["notes"], "reason": "it stands"}
    small.dials(ceilings=[NOTES], departures=[lifted])
    small.commit("a page that stands", date=FIRST_DAY)
    saw(
        small.look("D7"),
        Seen(
            Kind.FACT,
            ENTRY,
            (
                "the history report, for what stood 2026-11-01 to 2026-11-01: the"
                " longest `docs/notes/a.md` at 1,500;"
                " plus 10 % rounded up to 1,000: 2,000; set now: 1,000",
            ),
            OTHER_NUMBER + " A departure names this ceiling, and the report counts the documents it lifts, so"
            " a lower number may be meant.",
        ),
    )


def d7_quiet(small: Small) -> None:
    quiet(small.look("D7"), "1 ceiling")


def d7_no_ceiling(small: Small) -> None:
    small.dials(ceilings=[])
    idle(small.look("D7"), NO_CEILING)


def d7_report_that_cannot_run(small: Small) -> None:
    cut = small.home / "cut"
    small.commit("one more", date="2026-11-02")
    small.git("clone", "-q", "--depth", "1", f"file://{small.root}", str(cut), at=small.home)
    small.root = cut
    stopped(
        small.look("D7"),
        f"the history report could not run: BROKEN: {cut} is a shallow clone, so its history holds only the"
        " last commits — fix: a report on days it cannot see would say they held nothing: run git fetch"
        " --unshallow, or in CI check out with the whole history (fetch-depth: 0), then run the report again",
    )


@item(37, "D7 tells a number that is not the rule of thumb over the ceiling's own window")
def test_d7(play: Callable[..., None]) -> None:
    play(
        d7_other_number,
        d7_document_longer_than_the_number,
        d7_growth_after_the_window,
        d7_departure_names_the_ceiling,
        d7_quiet,
        d7_no_ceiling,
        d7_report_that_cannot_run,
    )


AT_ERROR = ceiling(level="error", end="2026-12-05")


BY_TODAYS_PATHS = (
    " The history is read by the paths the ceiling names now, so a document that moved there counts from the"
    " day of its move."
)


def newer_window(first: str, last: str, days: int) -> str:
    return (
        f"In {ENTRY}, set `window` from {first} to {last}, set `max: 1000`, the report's rule of thumb over"
        " those days, and keep `level: error`, in a change of its own that names the number and the reason."
        f" The history report since 2026-11-01 holds {days} days of data there."
    )


def short_data(window: str, data: str, days: int) -> Seen:
    return Seen(
        Kind.FINDING,
        ENTRY,
        (
            f"it is at error on the window {window}, and the history holds documents of it from {data},"
            f" {days} days",
        ),
        "The gate takes the window as it is written. The history holds fewer than 30 days of data in it, so"
        " the"
        " ceiling blocks on fewer days than the rule asks." + BY_TODAYS_PATHS,
        "In the entry 'notes' of `const-doc-budgets.ceilings` in `constitution.yaml`, set `level: warning`"
        " until"
        " 30 days of data stand behind it.",
    )


def d8_no_data_in_the_window(small: Small) -> None:
    """A window that ends before the first commit holds no day of data at all: it blocks on none."""
    small.dials(ceilings=[ceiling(level="error", start="2026-09-01", end="2026-10-05")])
    small.commit("at error", date=FIRST_DAY)
    looked = small.look("D8")
    same((looked.stopped, looked.idle), (None, None))
    saw(
        looked,
        Seen(
            Kind.FINDING,
            ENTRY,
            (
                "it is at error on the window 2026-09-01 to 2026-10-05, and the history report finds no"
                " document of it there",
            ),
            "The gate takes the window as it is written. No data of this history stand behind the ceiling. It"
            " may never have had any, or the history was squashed or imported after the ceiling was set."
            + BY_TODAYS_PATHS,
        ),
    )


def late_group(small: Small, level: str) -> None:
    """The project has commits on each side of a window of 34 days, and the group its first document on the
    last five days of it."""
    small.dials(ceilings=[ceiling(paths=("docs/late/**",), level=level, end="2026-12-05")])
    small.commit("the setting", date=FIRST_DAY)
    small.write("docs/late/a.md", NOTE)
    small.commit("the group's first document", date="2026-11-30")
    small.commit("a later day", date="2026-12-05")


def d8_days_before_the_first_document(small: Small) -> None:
    late_group(small, "error")
    saw(small.look("D8"), short_data("2026-11-01 to 2026-12-05", "2026-11-30 to 2026-12-05", 5))


def d8_no_commit_at_the_end_of_the_window(small: Small) -> None:
    """The document stood unchanged from the last commit of the window to its last day."""
    small.dials(ceilings=[ceiling(level="error", end="2026-12-05")])
    small.commit("at error", date=FIRST_DAY)
    small.commit("the last commit of the window", date="2026-11-10")
    small.commit("after the window", date="2026-12-20")
    quiet(small.look("D8"), "1 ceiling at error")


def d8_window_that_is_not_over(small: Small) -> None:
    """A window that ends in days to come holds the days up to today."""
    today = datetime.date.today()
    first, end = today - datetime.timedelta(days=10), today + datetime.timedelta(days=30)
    small.dials(ceilings=[ceiling(paths=("docs/new/**",), level="error", start=str(first), end=str(end))])
    small.write("docs/new/a.md", NOTE)
    small.commit("the first document", date=str(first))
    saw(small.look("D8"), short_data(f"{first} to {end}", f"{first} to {today}", 10))


def d8_document_gone(small: Small) -> None:
    """Once the only document is gone, no day after it is a day of data."""
    small.dials(ceilings=[ceiling(level="error", end="2026-12-05")])
    small.commit("at error", date=FIRST_DAY)
    small.git("rm", "-q", DOC)
    small.commit("the document goes", date="2026-11-10")
    saw(small.look("D8"), short_data("2026-11-01 to 2026-12-05", "2026-11-01 to 2026-11-01", 0))


def d8_document_changed_and_gone_on_one_day(small: Small) -> None:
    """The day is one of data, by its earlier commit, and nothing stood after it."""
    small.dials(ceilings=[ceiling(level="error", end="2026-12-05")])
    small.commit("at error", date=FIRST_DAY)
    small.write(DOC, NOTE + "More.\n")
    small.commit("the document grows", date="2026-11-10")
    small.git("rm", "-q", DOC)
    small.commit("and goes on the same day", date="2026-11-10")
    saw(small.look("D8"), short_data("2026-11-01 to 2026-12-05", "2026-11-01 to 2026-11-10", 9))


def d8_twenty_nine_days(small: Small) -> None:
    """The window declares 30 days, and the first document of the group came one day later."""
    paths = ("docs/late/**",)
    small.dials(ceilings=[ceiling(paths=paths, level="error", start="2026-10-31", end="2026-11-30")])
    small.write("docs/late/a.md", NOTE)
    small.commit("the first document", date=FIRST_DAY)
    small.commit("the last day", date="2026-11-30")
    saw(small.look("D8"), short_data("2026-10-31 to 2026-11-30", "2026-11-01 to 2026-11-30", 29))


def moved_page(small: Small, day: str, last: str) -> None:
    """A page stood under no ceiling, and moved under one on `day`; `last` is the last commit."""
    paths = ("docs/late/**",)
    small.dials(ceilings=[ceiling(paths=paths, most=3000, level="error", end="2026-12-05")])
    small.write("docs/old/p.md", NOTE)
    small.commit("the page at its old place", date=FIRST_DAY)
    (small.root / "docs" / "late").mkdir()
    small.git("mv", "docs/old/p.md", "docs/late/p.md")
    small.commit("the page moves", date=day)
    small.commit("the last commit", date=last)


def take_the_window(small: Small, first: str, last: str) -> None:
    """The fix to the letter: the new window and its number, with the level kept. D8 is then quiet, and so is
    D7, which holds the number against the window."""
    paths = ("docs/late/**",)
    small.dials(ceilings=[ceiling(paths=paths, level="error", start=first, end=last)])
    small.commit("a newer window", date=last)
    quiet(small.look("D8"), "1 ceiling at error")
    quiet(small.look("D7"), "1 ceiling")


def d8_page_moved_sixty_days_ago(small: Small) -> None:
    moved_page(small, "2026-11-30", "2027-01-29")
    seen = small.look("D8").seen[0]
    same(seen.fix, newer_window("2026-11-30", "2027-01-29", 60))
    same(seen.means.endswith(BY_TODAYS_PATHS), True)
    take_the_window(small, "2026-11-30", "2027-01-29")


def d8_page_moved_after_the_window(small: Small) -> None:
    moved_page(small, "2026-12-10", "2027-02-08")
    same(small.look("D8").seen[0].fix, newer_window("2026-12-10", "2027-02-08", 60))
    take_the_window(small, "2026-12-10", "2027-02-08")


def d8_newer_window_of_thirty_days(small: Small) -> None:
    moved_page(small, "2026-12-10", "2027-01-09")
    same(small.look("D8").seen[0].fix, newer_window("2026-12-10", "2027-01-09", 30))


def d8_exactly_thirty_days(small: Small) -> None:
    small.dials(ceilings=[ceiling(level="error", end="2026-12-01")])
    small.commit("at error", date=FIRST_DAY)
    small.commit("a later day", date="2026-12-01")
    quiet(small.look("D8"), "1 ceiling at error")


def d8_quiet(small: Small) -> None:
    small.dials(ceilings=[AT_ERROR])
    small.commit("at error", date=FIRST_DAY)
    small.commit("a later day", date="2026-12-05")
    quiet(small.look("D8"), "1 ceiling at error")


def d8_none_at_error(small: Small) -> None:
    idle(small.look("D8"), "no ceiling is at error")


@item(38, "D8 names a ceiling at error whose window holds fewer than 30 days of data")
def test_d8(play: Callable[..., None]) -> None:
    play(
        d8_no_data_in_the_window,
        d8_days_before_the_first_document,
        d8_no_commit_at_the_end_of_the_window,
        d8_window_that_is_not_over,
        d8_document_gone,
        d8_document_changed_and_gone_on_one_day,
        d8_twenty_nine_days,
        d8_page_moved_sixty_days_ago,
        d8_page_moved_after_the_window,
        d8_newer_window_of_thirty_days,
        d8_exactly_thirty_days,
        d8_quiet,
        d8_none_at_error,
    )


# ---------------------------------------------------------------- D9 to D11: the hook after a write and CI

HOOK = "the hook after a write, check-budgets.sh"


def d9_hook_reports(small: Small, level: str, severity: str | None) -> None:
    """The document in the copy is as it was after the check."""
    severe = {} if severity is None else {"severity": severity}
    small.dials(ceilings=[ceiling(level=level, end="2026-12-01")], **severe)
    small.commit("the setting")
    with small.opened() as found:
        looked = report.look(found, CHECKS["D9"])
        same((found.copy / DOC).read_text(encoding="utf-8"), NOTE)
    quiet(looked)
    same((small.root / DOC).read_text(encoding="utf-8"), NOTE)


def d9_hook_is_silent(small: Small, script: str, lines: tuple[str, ...]) -> None:
    with small.opened(small.copied_plugin(script, name="check-budgets.sh")) as found:
        looked = report.look(found, CHECKS["D9"])
        same((found.copy / DOC).read_text(encoding="utf-8"), NOTE)
    saw(
        looked,
        Seen(
            Kind.FINDING,
            HOOK,
            (
                "a write that left `docs/notes/a.md` one character over the ceiling 'notes', at warning,"
                " ended"
                " with exit 0",
                *lines,
            ),
            "A session that makes a document too long is not told so after the write.",
        ),
    )


def d9_page_with_other_letters(small: Small, **setting: str) -> None:
    """The hook writes a name such as this one with escapes in its JSON."""
    small.git("mv", DOC, "docs/notes/\u00fc.md")
    level = setting.pop("level")
    small.dials(ceilings=[ceiling(level=level, end="2026-12-01")], **setting)
    small.commit("a name with another letter")
    quiet(small.look("D9"))


def d9_plain_text_reaches_nobody(small: Small) -> None:
    """At exit 0 a session hears what stands in the JSON alone."""
    small.dials(ceilings=[ceiling(level="error", end="2026-12-01")], severity="warn")
    small.commit("a hook that warns")
    line = f"RED: {DOC}: 1,001 characters, over the ceiling 'notes' of 1,000 by 1"
    looked = small.look("D9", small.copied_plugin(f'echo "{line}"\n', name="check-budgets.sh"))
    same([(seen.kind, seen.evidence[1:]) for seen in looked.seen], [(Kind.FINDING, (line,))])


def d9_a_link_beside_a_page(small: Small) -> None:
    (small.root / "docs/notes/0.md").symlink_to("a.md")
    small.commit("a link that stands first")
    quiet(small.look("D9"))


def d9_hook_breaks(small: Small) -> None:
    saw(
        small.look("D9", small.copied_plugin("echo 'BROKEN: no more'\nexit 1\n", name="check-budgets.sh")),
        Seen(
            Kind.FINDING,
            HOOK,
            ("BROKEN: no more",),
            "The hook stops with this line after every write. No session hears that a document is too long.",
        ),
    )


def d9_hooks_off(small: Small) -> None:
    small.write_json(SETTINGS, {"disableAllHooks": True})
    small.commit("hooks off")
    stopped(small.look("D9"), "`disableAllHooks` stands in .claude/settings.json, so no hook runs here")
    small.write_json(LOCAL_SETTINGS, {"disableAllHooks": False})
    quiet(small.look("D9"))


def d9_switched_off(small: Small) -> None:
    (small.home / "claude").mkdir()
    users = {"enabledPlugins": {"const-doc-budgets@m": True}}
    (small.home / "claude/settings.json").write_text(json.dumps(users))
    small.write_json(SETTINGS, {"enabledPlugins": {"const-doc-budgets@m": False}})
    small.commit("switched off")
    reason = (
        "`enabledPlugins` of .claude/settings.json switches this module off, so its hook does not run here"
    )
    stopped(small.look("D9"), reason)
    small.write_json(LOCAL_SETTINGS, {"enabledPlugins": {"const-doc-budgets@other": True}})
    quiet(small.look("D9"))


NO_DOCUMENT = "no tracked document is held by a ceiling and not lifted by a departure"


def d9_no_document_lifted(small: Small) -> None:
    lifted = {"paths": [DOC], "allow": ["notes"], "reason": "it stands"}
    small.dials(ceilings=[NOTES], departures=[lifted])
    small.commit("lifted")
    idle(small.look("D9"), NO_DOCUMENT)


def d9_no_document_untracked(small: Small) -> None:
    small.dials(ceilings=[ceiling(paths=("docs/new/**",))])
    small.commit("a ceiling of new documents")
    small.write("docs/new/b.md", NOTE)
    idle(small.look("D9"), NO_DOCUMENT)


def d9_document_by_a_link(small: Small) -> None:
    """The write would go through the link: the check does not make it."""
    small.write("docs/a.txt", NOTE)
    (small.root / DOC).unlink()
    (small.root / DOC).symlink_to("../a.txt")
    small.commit("a link")
    stopped(small.look("D9"), "`docs/notes/a.md` is no plain file in the copy")
    same((small.root / "docs/a.txt").read_text(encoding="utf-8"), NOTE)


def d9_no_ceiling(small: Small) -> None:
    small.dials(ceilings=[])
    idle(small.look("D9"), NO_CEILING)


@item(39, "D9 makes a document too long in a copy, and tells a hook after the write that does not say so")
def test_d9(play: Callable[..., None]) -> None:
    play(
        partial(d9_hook_reports, level="warning", severity=None),
        partial(d9_hook_reports, level="error", severity=None),
        partial(d9_hook_reports, level="error", severity="block"),
        partial(d9_hook_reports, level="error", severity="warn"),
        partial(d9_hook_is_silent, script="exit 0\n", lines=()),
        partial(d9_hook_is_silent, script="echo 'GREEN: all fine'\n", lines=("GREEN: all fine",)),
        partial(d9_page_with_other_letters, level="warning"),
        partial(d9_page_with_other_letters, level="error"),
        partial(d9_page_with_other_letters, level="error", severity="warn"),
        d9_plain_text_reaches_nobody,
        d9_a_link_beside_a_page,
        d9_hook_breaks,
        d9_hooks_off,
        d9_switched_off,
        d9_no_document_lifted,
        d9_no_document_untracked,
        d9_document_by_a_link,
        d9_no_ceiling,
    )


def d10_warns(small: Small) -> None:
    small.dials(ceilings=[NOTES], severity="warn")
    saw(
        small.look("D10"),
        Seen(
            Kind.FACT,
            "`severity: warn`",
            ("`constitution.yaml`, under `const-doc-budgets`",),
            "After a write that leaves a document over a ceiling at error, the session is told, and the"
            " write is"
            " not blocked. The scan stays red.",
        ),
    )


def d10_quiet(small: Small, severity: str | None) -> None:
    if severity is not None:
        small.dials(ceilings=[NOTES], severity=severity)
    quiet(small.look("D10"))


def d10_refused(small: Small) -> None:
    small.dials(ceilings="all", severity="warn")
    stopped(small.look("D10"), REFUSED)


@item(40, "D10 tells that the hook after a write does not block")
def test_d10(play: Callable[..., None]) -> None:
    play(d10_warns, partial(d10_quiet, severity=None), partial(d10_quiet, severity="block"), d10_refused)


NO_CALL = (
    "This check looks no deeper, into a make target, a script of `package.json`, a path in a variable or a"
    " script of a script. The hook sees a write through the file tools alone. A document that a shell"
    " command, a merge or an editor makes too long can land, unless CI runs the scan."
)


def d11_no_ci(small: Small) -> None:
    saw(
        small.look("D11"),
        Seen(
            Kind.FACT,
            "the project's CI",
            ("git ls-files shows no CI file of a service this check knows",),
            "The hook sees a write through the file tools alone. A document that a shell command, a merge or"
            " an"
            " editor makes too long is found only when someone runs the scan.",
        ),
    )


def d11_no_call(small: Small) -> None:
    small.write(WORKFLOW, "steps:\n  - run: make test\n  # - run: sh check-budgets.sh --scan\n")
    small.write(".gitlab-ci.yml", "test:\n  script: make test\n")
    small.commit("CI")
    saw(
        small.look("D11"),
        Seen(
            Kind.FACT,
            "`.github/workflows/ci.yml`, `.gitlab-ci.yml`",
            (
                "neither these files nor the files they name call `check-budgets.sh` with `--scan`,"
                " save for the history report, which judges nothing",
            ),
            NO_CALL,
        ),
    )


def d11_report_alone(small: Small) -> None:
    small.write(WORKFLOW, "steps:\n  - run: sh plugin/scripts/check-budgets.sh --scan --since 2026-11-01\n")
    small.commit("CI")
    saw(
        small.look("D11"),
        Seen(
            Kind.FACT,
            "`.github/workflows/ci.yml`",
            (
                "neither these files nor the files they name call `check-budgets.sh` with `--scan`,"
                " save for the history report, which judges nothing",
            ),
            NO_CALL,
        ),
    )


def d11_calls_the_scan(small: Small) -> None:
    small.write(WORKFLOW, "steps:\n  - run: sh plugin/scripts/check-budgets.sh --scan\n")
    small.commit("CI")
    quiet(small.look("D11"))


def d11_calls_it_by_a_script(small: Small) -> None:
    small.write(WORKFLOW, "steps:\n  - run: sh tools/lint.sh\n")
    small.write("tools/lint.sh", "sh plugin/scripts/check-budgets.sh \\\n  --scan\n")
    small.commit("CI")
    quiet(small.look("D11"))


def d11_scan_only_read(small: Small) -> None:
    """A shell that only reads the script starts no scan."""
    small.write(WORKFLOW, "steps:\n  - run: sh -n plugin/scripts/check-budgets.sh --scan\n")
    small.commit("CI")
    saw(
        small.look("D11"),
        Seen(
            Kind.FACT,
            "`.github/workflows/ci.yml`",
            (
                "neither these files nor the files they name call `check-budgets.sh` with `--scan`,"
                " save for the history report, which judges nothing",
            ),
            NO_CALL,
        ),
    )


def d11_calls_the_python_file(small: Small) -> None:
    small.write(WORKFLOW, "steps:\n  - run: python3 plugin/scripts/check-budgets.py --scan\n")
    small.commit("CI")
    quiet(small.look("D11"))


def d11_untracked_ci(small: Small) -> None:
    small.write(WORKFLOW, "steps:\n  - run: sh plugin/scripts/check-budgets.sh --scan\n")
    same(small.look("D11").seen[0].what, "the project's CI")


@item(41, "D11 tells whether CI runs the scan")
def test_d11(play: Callable[..., None]) -> None:
    play(
        d11_no_ci,
        d11_no_call,
        d11_report_alone,
        d11_calls_the_scan,
        d11_calls_it_by_a_script,
        d11_scan_only_read,
        d11_calls_the_python_file,
        d11_untracked_ci,
    )


# ---------------------------------------------------------------- D12 to D14: departures, negations, accepted

LIFTS_A = {"paths": [DOC], "allow": ["notes"], "reason": "it stands"}


def d12_lifts_a_document_under(small: Small) -> None:
    small.dials(ceilings=[NOTES], departures=[LIFTS_A])
    looked = small.look("D12")
    saw(
        looked,
        Seen(
            Kind.FACT,
            "entry 1 of `const-doc-budgets.departures` in `constitution.yaml`, `docs/notes/a.md`",
            ("`docs/notes/a.md` at 40 characters, at or under the ceiling 'notes' of 1,000",),
            "The entry lifts the ceiling for these documents, which are at or under it today. However long"
            " they grow,"
            " the check never says so.",
        ),
    )
    same(looked.amount, "1 entry")


def d12_lifts_a_document_at_its_ceiling(small: Small) -> None:
    small.write(DOC, text_of(1000))
    small.dials(ceilings=[NOTES], departures=[LIFTS_A])
    looked = small.look("D12")
    same(
        [thing.evidence for thing in looked.seen],
        [(f"`{DOC}` at 1,000 characters, at or under the ceiling 'notes' of 1,000",)],
    )


def d12_lifts_only_one_over(small: Small) -> None:
    small.write(DOC, text_of(1040))
    small.dials(ceilings=[NOTES], departures=[LIFTS_A, {**LIFTS_A, "reason": "again"}])
    quiet(small.look("D12"), "2 entries")


def d12_lifts_another_ceiling(small: Small) -> None:
    """An entry lifts only the ceilings it names."""
    other = ceiling(name="other", paths=("docs/other/**",))
    small.dials(ceilings=[NOTES, other], departures=[{**LIFTS_A, "allow": ["other"]}])
    quiet(small.look("D12"), "1 entry")


def d12_no_departure(small: Small) -> None:
    idle(small.look("D12"), "`departures` holds no entry")


def d12_refused(small: Small) -> None:
    small.dials(ceilings=[NOTES], departures=[{**LIFTS_A, "allow": ["none"]}])
    stopped(small.look("D12"), REFUSED)


@item(42, "D12 tells a departure that lifts a document at or under its ceiling")
def test_d12(play: Callable[..., None]) -> None:
    play(
        d12_lifts_a_document_under,
        d12_lifts_a_document_at_its_ceiling,
        d12_lifts_only_one_over,
        d12_lifts_another_ceiling,
        d12_no_departure,
        d12_refused,
    )


def d13_negation_hides(small: Small) -> None:
    small.write("docs/notes/b.md", NOTE)
    small.dials(ceilings=[ceiling(paths=("docs/notes/**", "!docs/notes/b.md"))])
    small.commit("b out")
    saw(
        small.look("D13"),
        Seen(
            Kind.FACT,
            "the negated patterns of the entry 'notes' of `const-doc-budgets.ceilings` in"
            " `constitution.yaml`",
            ("they take out `docs/notes/b.md`, and no other ceiling holds them",),
            "These documents are measured by no ceiling, and the module's settings record no reason. A"
            " document that must stand"
            " over"
            " its ceiling takes an entry of `departures`, with its reason.",
        ),
    )


def d13_another_ceiling_holds_it(small: Small) -> None:
    small.write("docs/notes/b.md", NOTE)
    notes = ceiling(paths=("docs/notes/**", "!docs/notes/b.md"))
    small.dials(ceilings=[notes, ceiling(name="b", paths=("docs/notes/b.md",))])
    small.commit("b under its own")
    quiet(small.look("D13"))


def d13_negation_takes_no_document(small: Small) -> None:
    small.dials(ceilings=[ceiling(paths=("docs/notes/**", "!docs/gone/**"))])
    quiet(small.look("D13"))


def d13_no_negation(small: Small) -> None:
    idle(small.look("D13"), "no ceiling has a negated pattern")


def d13_no_ceiling(small: Small) -> None:
    small.dials(ceilings=[])
    idle(small.look("D13"), NO_CEILING)


@item(43, "D13 tells a negated pattern that leaves a document under no ceiling")
def test_d13(play: Callable[..., None]) -> None:
    play(
        d13_negation_hides,
        d13_another_ceiling_holds_it,
        d13_negation_takes_no_document,
        d13_no_negation,
        d13_no_ceiling,
    )


def d14_reads_past_other_settings(small: Small) -> None:
    """Another dial that the module refuses hides no entry."""
    small.dials(ceilings="all", accepted=["x"])
    same([thing.kind for thing in small.look("D14").seen], [Kind.FINDING])


@item(44, "D14 names each entry of `accepted` that accepts nothing, and stays quiet on a sound one")
def test_d14(play: Callable[..., None]) -> None:
    play(*accepting.of_the_check("D14"), d14_reads_past_other_settings)


# ---------------------------------------------------------------- the entry

USAGE = (
    "--checks [<project>] | --copy <folder> [<project>] | --scenarios [--model <name>] [<project>]"
    " | --run <key> --credential <file> [--model <name>] [--no-reader] [<project>]"
    " | --report [--page] --keep-in <folder> [<project>] | --forget --keep-in <folder> [<project>], each with"
    " [--scratch <folder>], and --checks, --scenarios and --run with [--keep | --keep-in <folder>]"
)


def broken(done: Result, line: str) -> None:
    same((done.code, done.stdout, done.stderr), (1, "", f"{line}\n{CLOSING}\n"))


def entry_checks(small: Small) -> None:
    done = small.entry("--checks", "--scratch", str(small.scratch))
    same((done.code, done.stderr), (0, ""))
    lines = done.stdout.splitlines()
    same([line.split("  ")[0] for line in lines if line[:1] == "D" and line[1:2].isdigit()], list(CHECKS))
    closing = "10 of 14 checks ran, 0 could not, 4 had nothing to look at. finding: 0, fact: 1, relay: 1"
    same(lines[-1], closing)


def entry_misused(small: Small) -> None:
    unrequired = "no form is named, such as --checks"
    broken(small.entry(), f"BROKEN: misinvocation: {unrequired} — fix: {USAGE}")
    unknown = "unrecognized arguments: --scan"
    broken(small.entry("--checks", ".", "--scan"), f"BROKEN: misinvocation: {unknown} — fix: {USAGE}")


def entry_without_python_or_a_library(small: Small) -> None:
    python_with(small.home, f"PYTHONPATH='{SHARED}' exec '{sys.executable}' -S")  # no site-packages, no yaml
    broken(
        small.entry("--checks"),
        "BROKEN: const-doc-budgets needs PyYAML — fix: run: python3 -m pip install -r"
        f" '{PLUGIN}/requirements.txt' — until then the checks of this module's setup are not made",
    )
    bare = small.home / "bare"
    bare.mkdir()
    (bare / "dirname").symlink_to(shutil.which("dirname") or "/usr/bin/dirname")
    small.patch.setenv("PATH", str(bare))
    broken(
        small.entry("--checks"),
        "BROKEN: const-doc-budgets needs python3 — fix: install Python 3.12 or newer"
        " (https://www.python.org/downloads/)",
    )


def entry_without_the_shared_package(small: Small) -> None:
    python_with(
        small.home, f"exec '{sys.executable}' -S"
    )  # no site-packages, and the tree's package left out
    script = PLUGIN / "scripts" / "diagnose.sh"
    harness = DIAGNOSED.harness
    done = harness.run_gate(
        "", ("--checks",), command=[harness.sh, str(script)], cwd=small.root, shared=False
    )
    broken(
        done,
        "BROKEN: const-doc-budgets needs the Python package constitution-layer-kit 2.16.0 or a later 2.x"
        f" release, and python3 cannot import it — fix: install it for python3 as {PLUGIN}/INSTALL.md says",
    )


@item(45, "the entry: a run of the checks ends with its three counts; a run that cannot be made, exit 1")
def test_entry(play: Callable[..., None]) -> None:
    play(entry_checks, entry_misused, entry_without_python_or_a_library, entry_without_the_shared_package)
