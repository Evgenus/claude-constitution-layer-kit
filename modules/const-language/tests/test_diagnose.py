"""Fixtures of the checks of the module's setup, D1 to D14, and of the entry that runs them.

Each item plays several cases, each on a small project of its own; a failure names its case. For each check a
case shows the fault and another, in a sound project, shows it quiet; where a check can stop or find nothing
to look at, a case shows each way. Every text is typed by hand.

No case reads the person's own git configuration or Claude Code folder: each small project names its own. The
`python3` that the module's scripts meet there imports the shared package of this tree, as a session's does
where the package is installed. Vale 3.23.0 or newer on PATH counts the grades the cases type."""

from __future__ import annotations

import os
import re
import shutil
import sys
from collections.abc import Callable
from functools import partial
from pathlib import Path

import pytest
from constitution_layer_kit.diagnose.model import Kind, Seen
from constitution_layer_kit.testing import accepting, small_project
from constitution_layer_kit.testing.acceptance import item
from constitution_layer_kit.testing.harness import Result
from constitution_layer_kit.testing.small_project import (
    Diagnosed,
    idle,
    python_with,
    quiet,
    same,
    saw,
    stopped,
)
from language_gate import diagnose_checks, diagnose_scenarios, start
from made_up_runs import PROJECT, RUNS

DIAGNOSED = Diagnosed(start.DIAGNOSE, diagnose_checks.CHECKS, diagnose_scenarios.SCENARIOS, RUNS, PROJECT)
PLUGIN, H = DIAGNOSED.plugin, DIAGNOSED.harness
CHECKS = {check.key: check for check in diagnose_checks.CHECKS}
NOTE = "# A\n\nThe shop opens at eight. We count the stock each week.\n"
DOC = "docs/notes/a.md"
WORKFLOW = ".github/workflows/ci.yml"
SETTINGS = ".claude/settings.json"
LOCAL_SETTINGS = ".claude/settings.local.json"
CLOSING = "BROKEN: the checks could not run — none was made"
REFUSED = "the module refuses its settings; D1 gives its line"
LONG = " ".join(["word"] * 30) + "."  # a sentence of 30 words, over the default limit of 25
DENSE = (
    "Organizational documentation requires comprehensive explanation. Interdisciplinary collaboration"
    " demands considerable coordination."
)


# ---------------------------------------------------------------- the small project, and how a case is played


class Small(small_project.Small):
    """The module's own small project: one plain document, and the module's namespace empty."""

    diagnosed = DIAGNOSED

    def first(self) -> None:
        self.write(DOC, NOTE)
        self.dials()
        self.commit("the first commit")

    def copied_plugin(self, script: str | None = None, name: str = "check-language.sh") -> Path:
        shutil.rmtree(self.home / "plugin", ignore_errors=True)
        return super().copied_plugin(script, name)


@pytest.fixture
def play(tmp_path: Path) -> Callable[..., None]:
    return small_project.play(Small, tmp_path)


# ---------------------------------------------------------------- D1 and D2: what the module itself says


def tail(examined: int = 1, departures: int = 0, scanned: int = 1, grade: str = "10", words: int = 25) -> str:
    return (
        f"{examined} document(s) examined under a grade ceiling of {grade} and {words} words per sentence and"
        f" {departures} departure(s), {scanned} Markdown file(s) scanned"
    )


def relay(lines: tuple[str, ...], means: str, fix: str | None = None) -> Seen:
    return Seen(Kind.RELAY, "check-language.sh --scan", lines, means, fix)


def d1_green(small: Small) -> None:
    saw(
        small.look("D1"),
        relay(
            (f"GREEN: const-language: {tail()}",),
            "The scan passes. No covered document breaks a rule, save where a departure allows it.",
        ),
    )


def d1_red(small: Small) -> None:
    small.write(DOC, NOTE + "\n" + LONG + "\n")
    small.commit("a long sentence")
    fix = (
        "split it at a clause into sentences of at most 25 words; the limit for this repository is"
        " const-language.sentence_words in constitution.yaml; for a document that must stand as written,"
        " declare the departure with its reason: add to const-language.departures in constitution.yaml an"
        " entry {paths: [<the file, or a pattern of the documents that stand>], allow: [sentence], reason:"
        " <why they stand, in one line>}"
    )
    saw(
        small.look("D1"),
        relay(
            (
                "RED: docs/notes/a.md:5: a sentence of 30 words, over the limit of 25 — word word word word"
                " word word word word word word word word word word word word … [150 characters]",
                "  why: a sentence longer than the limit carries more than one idea, and a non-native reader"
                " loses the first before reaching the last",
                f"  fix: {fix}",
                f"RED: 1 finding(s) — {tail()}",
                "const-language: load the skill const-language:plain-language before you fix this — it"
                " teaches"
                " the rule and the fix",
            ),
            "The scan has a finding. It is red, so CI that runs it stops a change.",
            fix,
        ),
    )


def d1_dials_refused(small: Small) -> None:
    small.dials(levels="all")
    saw(
        small.look("D1"),
        relay(
            (
                "BROKEN: constitution.yaml: const-language.levels must be a mapping of rule to level — fix:"
                " write it as levels: {grade: error, sentence: error, forbidden: error, simpler: error,"
                " passive: warning}, any subset; the levels are error, warning, off",
                "BROKEN: the check could not run — 0 documents examined",
            ),
            "The check stops here. No document is read, after a write or in the scan, until this is mended.",
        ),
    )


def d1_note(small: Small) -> None:
    small.write(DOC, NOTE + "\nThe page was written.\n")
    small.commit("a passive")
    saw(
        small.look("D1"),
        relay(
            (
                "note: docs/notes/a.md:5: passive voice — 'was written' — reported, not red, while"
                " const-language.levels.passive is warning",
                f"GREEN: const-language: {tail()}",
            ),
            "The scan passes. It reports notes of a rule at warning, or of a departure, which are not red.",
        ),
    )


def d1_no_dials(small: Small) -> None:
    (small.root / "constitution.yaml").unlink()
    saw(
        small.look("D1"),
        relay(
            (
                f"GREEN: const-language: 0 documents examined — no constitution.yaml in {small.root}: nothing"
                " is claimed",
            ),
            "The module reads no document in this project.",
        ),
    )


def d1_red_with_no_rule(small: Small) -> None:
    """Two findings of the scan are of no rule: a Vale comment, and territories that reach nothing."""
    means = "The scan has a finding. It is red, so CI that runs it stops a change."
    small.write(DOC, NOTE + "\n<!-- vale off -->\n")
    small.commit("a comment")
    same(small.look("D1").seen[0].means, means)
    small.dials(territories=["nowhere/**"])
    small.commit("nothing is reached")
    same(small.look("D1").seen[0].means, means)


def d1_no_markdown(small: Small) -> None:
    (small.root / DOC).unlink()
    small.write("notes.txt", "x\n")
    small.commit("no Markdown file")
    same(small.look("D1").seen[0].means, "The module reads no document in this project.")


@item(38, "D1 relays the scan's own lines word for word, and says what they mean here")
def test_d1(play: Callable[..., None]) -> None:
    play(d1_green, d1_red, d1_dials_refused, d1_note, d1_no_dials, d1_red_with_no_rule, d1_no_markdown)


POINTER = "the hook at session start, print-skill-pointer.sh"
POINTER_LINE = (
    "const-language (advisory): before writing or editing prose in a document the language check covers, and"
    " when the check reports a finding, load the skill const-language:plain-language."
)


def d2_pointer(small: Small) -> None:
    looked = small.look("D2")
    saw(
        looked,
        Seen(
            Kind.RELAY,
            POINTER,
            (POINTER_LINE,),
            "Each session of this project, and each subagent, is told this at its start.",
        ),
    )
    same(looked.amount, "the line it prints")


def d2_pointer_breaks(small: Small) -> None:
    plugin = small.copied_plugin("echo 'BROKEN: no more' >&2\nexit 1\n", name="print-skill-pointer.sh")
    saw(
        small.look("D2", plugin),
        Seen(
            Kind.FINDING,
            POINTER,
            ("BROKEN: no more",),
            "No session is told at its start to load the skill before it writes prose.",
        ),
    )
    plugin = small.copied_plugin("exit 0\n", name="print-skill-pointer.sh")
    same(small.look("D2", plugin).seen[0].evidence, ("it printed nothing",))


def d2_no_hook_runs(small: Small) -> None:
    """With hooks off, no session is told the line, so the check says that and not the line."""
    small.write_json(SETTINGS, {"disableAllHooks": True})
    small.commit("hooks off")
    stopped(small.look("D2"), "`disableAllHooks` stands in .claude/settings.json, so no hook runs here")


@item(39, "D2 relays the line a session is told at its start, or a pointer that fails")
def test_d2(play: Callable[..., None]) -> None:
    play(d2_pointer, d2_pointer_breaks, d2_no_hook_runs)


# ---------------------------------------------------------------- D3 and D4: the levels and the numbers

LEVELS = "`const-language.levels` in `constitution.yaml`"


def d3_no_error(small: Small) -> None:
    small.dials(levels={rule: "warning" for rule in ("grade", "sentence", "forbidden", "simpler")})
    saw(
        small.look("D3"),
        Seen(
            Kind.FACT,
            LEVELS,
            (
                "`grade: warning`, `sentence: warning`, `forbidden: warning`, `simpler: warning`, `passive:"
                " warning`",
            ),
            "No rule is at error. A session is told each hit as a note, and neither the hook nor the scan is"
            " red for one, so CI that runs the scan stops none. A Vale comment is red still, and so are"
            " territories that reach no file.",
        ),
    )


def d3_off(small: Small) -> None:
    small.dials(levels={"passive": False, "simpler": "off"})
    saw(
        small.look("D3"),
        Seen(
            Kind.FACT,
            LEVELS,
            ("off: `simpler`, `passive`",),
            "The gate does not write these rules for Vale, so no document is checked against them.",
        ),
    )


def d3_quiet(small: Small) -> None:
    quiet(small.look("D3"))
    small.dials(levels={"passive": "error"})
    quiet(small.look("D3"))


def d3_refused(small: Small) -> None:
    small.dials(levels="all")
    stopped(small.look("D3"), REFUSED)


@item(40, "D3 tells that no rule is at error, and each rule that is off")
def test_d3(play: Callable[..., None]) -> None:
    play(d3_no_error, d3_off, d3_quiet, d3_refused)


def d4_grade_raised(small: Small) -> None:
    small.dials(grade_ceiling=14)
    looked = small.look("D4")
    saw(
        looked,
        Seen(
            Kind.FACT,
            "`const-language.grade_ceiling` in `constitution.yaml`",
            (
                "it is 14, above the default of 10",
                "the highest grade of a covered document that the rule holds: -0.57, `docs/notes/a.md`",
            ),
            "The default would hold each of these documents today. Under the number set, a document can grow"
            " denser up to grade 14, and nothing says so.",
            "In `constitution.yaml`, under `const-language`, remove the line `grade_ceiling`, so that the"
            " default of 10 holds.",
        ),
    )
    same(looked.amount, "1 covered document")


def d4_sentence_raised(small: Small) -> None:
    small.dials(sentence_words=40)
    saw(
        small.look("D4"),
        Seen(
            Kind.FACT,
            "`const-language.sentence_words` in `constitution.yaml`",
            (
                "it is 40, above the default of 25",
                "the longest sentence of a covered document that the rule holds: 6 words, `docs/notes/a.md`",
            ),
            "The default would hold each of these sentences today. Under the number set, a sentence can"
            " grow up to 40 words, and nothing says so.",
            "In `constitution.yaml`, under `const-language`, remove the line `sentence_words`, so that the"
            " default of 25 holds.",
        ),
    )


def d4_needed(small: Small) -> None:
    """A document needs the raised numbers: the one over the default is not lifted by a departure."""
    small.write(DOC, NOTE + "\n" + LONG + "\n")
    small.write("docs/notes/b.md", "# B\n\n" + DENSE + "\n")
    small.dials(grade_ceiling=60, sentence_words=40)
    small.commit("dense")
    quiet(small.look("D4"), "2 covered documents")


def d4_needed_only_where_lifted(small: Small) -> None:
    """A document over the default that a departure lifts does not count: the rule does not hold it."""
    small.write("docs/old/b.md", "# B\n\n" + LONG + "\n")
    lifted = {"paths": ["docs/old/**"], "allow": ["sentence"], "reason": "old"}
    small.dials(sentence_words=40, departures=[lifted])
    small.commit("an old page")
    same(
        [thing.what for thing in small.look("D4").seen],
        ["`const-language.sentence_words` in `constitution.yaml`"],
    )


def d4_nothing_raised(small: Small) -> None:
    reason = "neither `grade_ceiling` nor `sentence_words` is set above its default of 10 and 25"
    idle(small.look("D4"), reason)
    small.dials(grade_ceiling=8, sentence_words=20)
    idle(small.look("D4"), reason)
    small.dials(grade_ceiling=14, levels={"grade": "off"})
    idle(small.look("D4"), reason)


def d4_no_number(small: Small) -> None:
    """No covered document has a word of prose."""
    small.write(DOC, "```text\nopen 8-6\n```\n")
    small.dials(grade_ceiling=14, sentence_words=40)
    small.commit("code alone")
    same(
        [thing.evidence[1] for thing in small.look("D4").seen],
        [
            "no covered document that the rule holds has a grade",
            "no covered document that the rule holds has a sentence",
        ],
    )


def d4_path_that_is_escaped(small: Small) -> None:
    """The scan escapes a path in its lines, and the check finds its document again."""
    small.write("docs/notes/b\\c.md", "# B\n\n" + DENSE + "\n")
    small.dials(grade_ceiling=60)
    small.commit("a page with a backslash in its name")
    quiet(small.look("D4"), "2 covered documents")


def d4_no_vale(small: Small) -> None:
    small.dials(grade_ceiling=14)
    small.commit("a raise")
    bare = [f for f in os.environ["PATH"].split(os.pathsep) if not (Path(f) / "vale").exists()]
    small.patch.setenv("PATH", os.pathsep.join(bare))
    reason = str(small.look("D4").stopped)
    assert reason.startswith("vale could not run here: BROKEN: "), reason


@item(41, "D4 tells a number raised over its default that no covered document needs")
def test_d4(play: Callable[..., None]) -> None:
    play(
        d4_grade_raised,
        d4_sentence_raised,
        d4_needed,
        d4_needed_only_where_lifted,
        d4_nothing_raised,
        d4_no_number,
        d4_path_that_is_escaped,
        d4_no_vale,
    )


# ---------------------------------------------------------------- D5 and D6: the departures

ENTRY = "entry 1 of `const-language.departures` in `constitution.yaml`"


def d5_not_needed(small: Small) -> None:
    lifted = {"paths": [DOC], "allow": ["sentence", "passive"], "reason": "it stands"}
    small.dials(departures=[lifted])
    looked = small.look("D5")
    saw(
        looked,
        Seen(
            Kind.FACT,
            f"{ENTRY}, `docs/notes/a.md`",
            ("it allows `sentence`, `passive` in 1 covered document, and none of them fails it",),
            "The entry lifts these rules there, though no document needs it today. Whatever those documents"
            " become, the check never says so.",
        ),
    )
    same(looked.amount, "1 entry")


def d5_needed(small: Small) -> None:
    small.write(DOC, NOTE + "\n" + LONG + "\n")
    lifted = {"paths": [DOC], "allow": ["sentence"], "reason": "it stands"}
    small.dials(departures=[lifted, {**lifted, "paths": ["docs/none/**"]}])
    small.commit("a long sentence that stands")
    quiet(small.look("D5"), "2 entries")


def d5_off(small: Small) -> None:
    lifted = {"paths": [DOC], "allow": ["passive"], "reason": "it stands"}
    small.dials(departures=[lifted], levels={"passive": "off"})
    same(
        small.look("D5").seen[0].evidence,
        ("it allows `passive` (off) in 1 covered document, and none of them fails it",),
    )


def d5_needed_at_warning(small: Small) -> None:
    """A finding at warning is a note with a tail of its own, and the page fails the rule all the same."""
    small.write(DOC, NOTE + "\nWe utilize the list. Needless to say, close the door.\n")
    small.dials(
        departures=[{"paths": [DOC], "allow": ["simpler", "forbidden"], "reason": "it stands"}],
        levels={"simpler": "warning", "forbidden": "warning"},
    )
    small.commit("two phrases that stand")
    quiet(small.look("D5"), "1 entry")


def d5_no_departure(small: Small) -> None:
    idle(small.look("D5"), "`departures` holds no entry")


@item(42, "D5 tells a departure that allows rules no document it matches fails")
def test_d5(play: Callable[..., None]) -> None:
    play(d5_not_needed, d5_needed, d5_needed_at_warning, d5_off, d5_no_departure)


def d6_wider(small: Small) -> None:
    small.write("docs/notes/b.md", "# B\n\n" + LONG + "\n")
    lifted = {"paths": ["docs/notes/**"], "allow": ["sentence"], "reason": "notes stand"}
    small.dials(departures=[lifted])
    small.commit("one long note")
    looked = small.look("D6")
    saw(
        looked,
        Seen(
            Kind.FACT,
            f"{ENTRY}, `docs/notes/**`",
            ("it allows `sentence` in 2 covered documents, and 1 of them fails it",),
            "The others, and each document that comes under the pattern later, are let pass too. An entry by"
            " path, with a `/` before it, names the documents that must stand, and no more.",
        ),
    )
    same(looked.amount, "1 entry by pattern")


def d6_quiet(small: Small) -> None:
    small.write(DOC, NOTE + "\n" + LONG + "\n")
    small.write("docs/notes/b.md", "# B\n\n" + LONG + "\n")
    lifted = {"paths": ["docs/notes/**"], "allow": ["sentence"], "reason": "notes stand"}
    small.dials(departures=[lifted])
    small.commit("two long notes")
    quiet(small.look("D6"), "1 entry by pattern")


def d6_none_fails(small: Small) -> None:
    """A departure by pattern whose documents all pass: D5 tells it, and D6 has nothing to add."""
    lifted = {"paths": ["docs/notes/**"], "allow": ["sentence"], "reason": "notes stand"}
    small.dials(departures=[lifted])
    quiet(small.look("D6"), "1 entry by pattern")


def d6_bare_name(small: Small) -> None:
    """A bare name matches in every folder, so it is a pattern."""
    small.write("a.md", "# A\n\n" + LONG + "\n")
    small.dials(departures=[{"paths": ["a.md"], "allow": ["sentence"], "reason": "it stands"}])
    small.commit("two pages of one name")
    same(
        small.look("D6").seen[0].evidence,
        ("it allows `sentence` in 2 covered documents, and 1 of them fails it",),
    )


def d6_none_by_pattern(small: Small, path: str) -> None:
    lifted = {"paths": [path], "allow": ["sentence"], "reason": "it stands"}
    small.dials(departures=[lifted])
    idle(small.look("D6"), "no entry of `departures` names its documents by a pattern")


@item(43, "D6 tells a departure by pattern that lifts a rule in documents that do not need it")
def test_d6(play: Callable[..., None]) -> None:
    play(
        d6_wider,
        d6_quiet,
        d6_none_fails,
        d6_bare_name,
        partial(d6_none_by_pattern, path=f"/{DOC}"),
        partial(d6_none_by_pattern, path=DOC),
    )


# ---------------------------------------------------------------- D7 to D10: the territories

TERRITORIES = "`const-language.territories` in `constitution.yaml`"


def d7_dead_pattern(small: Small, pattern: str, fix: str | None) -> None:
    small.dials(territories=["docs/**", pattern])
    looked = small.look("D7")
    saw(
        looked,
        Seen(
            Kind.FINDING,
            f"`{pattern}` in {TERRITORIES}",
            ("no Markdown file that git lists matches it",),
            "The check reads no document by this pattern, and the scan says nothing of it, since the list"
            " as a"
            " whole reaches other files.",
            fix,
        ),
    )
    same(looked.amount, "2 patterns")


def d7_ignored(small: Small) -> None:
    """A pattern that reaches only files that git ignores: the hook reads them, and D10 tells of them."""
    small.write(".gitignore", "local/\n")
    small.write("local/b.md", NOTE)
    small.dials(territories=["docs/**", "local/**"])
    small.commit("a local folder")
    quiet(small.look("D7"), "2 patterns")


def d7_untracked(small: Small) -> None:
    """A pattern that reaches only a document git does not track yet reaches a document: the scan reads it."""
    small.write("drafts/b.md", NOTE)
    small.dials(territories=["docs/**", "drafts/**"])
    quiet(small.look("D7"), "2 patterns")


def d7_quiet(small: Small) -> None:
    small.dials(territories=["docs/**", "!docs/old/**"])
    quiet(small.look("D7"), "1 pattern")


def d7_idle(small: Small) -> None:
    idle(small.look("D7"), "`territories` is not set, so every Markdown file is covered")
    small.dials(territories=["nowhere/**"])
    idle(small.look("D7"), "`territories` reaches no Markdown file that git lists; D1 gives the scan's line")


@item(44, "D7 names a pattern of the territories that reaches no document, beside one that does")
def test_d7(play: Callable[..., None]) -> None:
    play(
        partial(d7_dead_pattern, pattern="nowhere/**", fix=None),
        d7_fix_as_it_is_typed,
        partial(
            d7_dead_pattern,
            pattern="./README.md",
            fix=None,
        ),
        partial(
            d7_dead_pattern,
            pattern="DOCS/notes/**",
            fix="Git lists `docs/notes/a.md`. In `const-language.territories` in `constitution.yaml`, write"
            " the pattern in the letter case of the files.",
        ),
        partial(
            d7_dead_pattern,
            pattern="./DOCS/notes/**",
            fix="Git lists `docs/notes/a.md`. In `const-language.territories` in `constitution.yaml`, write"
            " the pattern in the letter case of the files, and with no `./` before it.",
        ),
        partial(
            d7_dead_pattern,
            pattern="./docs/notes/**",
            fix="In `const-language.territories` in `constitution.yaml`, write the pattern as"
            ' `"docs/notes/**"`, with the quotes.',
        ),
        d7_ignored,
        d7_untracked,
        d7_quiet,
        d7_idle,
    )


def d8_takes_nothing(small: Small) -> None:
    small.dials(territories=["*.md", "!docs/old/**"])
    saw(
        small.look("D8"),
        Seen(
            Kind.FINDING,
            f"`!docs/old/**` in {TERRITORIES}",
            ("the territories cover the same documents with it and without it",),
            "The territories cover the same documents with it and without it, so it changes nothing as the"
            " list stands.",
        ),
    )


def d8_takes_all(small: Small) -> None:
    small.dials(territories=["*.md", "!docs/**"])
    saw(
        small.look("D8"),
        Seen(
            Kind.FINDING,
            f"`!docs/**` in {TERRITORIES}",
            ("without it the territories cover 1 document; with it, none",),
            "The pattern takes every document out, so the check reads nothing.",
        ),
    )


def d8_quiet(small: Small) -> None:
    small.write("docs/old/b.md", NOTE)
    small.dials(territories=["*.md", "!docs/old/**"])
    small.commit("an old page")
    quiet(small.look("D8"))
    small.dials()
    idle(small.look("D8"), "`territories` holds no negated pattern")


def d8_for_the_hook_alone(small: Small) -> None:
    """The edit that D10 offers changes nothing for the scan, and keeps the hook off the ignored files."""
    small.write(".gitignore", "local/\n")
    small.write("local/b.md", NOTE)
    small.dials(territories=["*.md", "!local/**"])
    small.commit("ignore local, and leave it out")
    quiet(small.look("D8"))


@item(45, "D8 names a negated pattern of the territories that takes no document out, or every one")
def test_d8(play: Callable[..., None]) -> None:
    play(d8_takes_nothing, d8_takes_all, d8_quiet, d8_for_the_hook_alone)


def d9_left_out(small: Small) -> None:
    small.write("README.md", NOTE)
    small.write("docs/guides/b.md", NOTE)
    small.dials(territories=["docs/notes/**"])
    small.commit("more pages")
    saw(
        small.look("D9"),
        Seen(
            Kind.FACT,
            TERRITORIES,
            ("not covered: 2 of 3 Markdown files, the top folder 1 of 1, `docs/guides/` 1 of 1",),
            "Their prose is never read, after a write or in the scan.",
        ),
    )


def d9_many_folders(small: Small) -> None:
    for number in range(10):
        small.write(f"g{number}/b.md", NOTE)
    small.dials(territories=["docs/**"])
    small.commit("ten more folders")
    said = small.look("D9").seen[0].evidence[0]
    assert said.startswith("not covered: 10 of 11 Markdown files, `g0/` 1 of 1, "), said
    assert said.endswith(", `g7/` 1 of 1, and 2 more folders"), said


def d9_quiet(small: Small) -> None:
    small.dials(territories=["docs/**"])
    quiet(small.look("D9"))
    small.dials()
    idle(small.look("D9"), "`territories` is not set, so every Markdown file is covered")


@item(46, "D9 counts the Markdown files the territories leave out, by folder")
def test_d9(play: Callable[..., None]) -> None:
    play(d9_left_out, d9_many_folders, d9_quiet)


IGNORED_MEANS = (
    "After a write through the file tools, the hook reads such a file by the patterns alone, and reports what"
    " it finds. The scan never lists it, so CI never reads it."
)


def d10_ignored(small: Small, written: bool) -> None:
    small.write(".gitignore", "local/\n")
    small.write("local/notes.md", NOTE)
    small.write("local/more/plan.md", NOTE)
    if written:
        small.dials(territories=["*.md"])
    small.commit("ignore local")
    fix = (
        "Where these files are not to be read: in `constitution.yaml`, under `const-language`, add"
        ' `"!local/**"` at the end of `territories`, with the quotes.'
        if written
        else "Where these files are not to be read: in `constitution.yaml`, under `const-language`, set"
        ' `territories` to the two patterns `"*.md"` and `"!local/**"` in this order, one per line after'
        ' "- ", with the quotes.'
    )
    looked = small.look("D10")
    saw(
        looked,
        Seen(
            Kind.FACT,
            TERRITORIES,
            ("git ignores 2 Markdown files that the patterns cover: `local/more/plan.md`, `local/notes.md`",),
            IGNORED_MEANS,
            fix,
        ),
    )
    same(looked.amount, "2 ignored Markdown files")


def typed(small: Small, *patterns: str) -> None:
    """The settings with these texts typed as patterns of `territories`, as a person copies them."""
    lines = "".join(f"    - {pattern}\n" for pattern in patterns)
    small.write("constitution.yaml", f"module_prefix: const-\nconst-language:\n  territories:\n{lines}")


def d10_fix_as_it_is_typed(small: Small, standing: tuple[str, ...]) -> None:
    """The fix, copied from the message into the dials file, ends the finding, and breaks no other check."""
    small.write(".gitignore", "local/\n")
    small.write("local/notes.md", NOTE)
    if standing:
        typed(small, *standing)
    small.commit("ignore local")
    fix = small.look("D10").seen[0].fix or ""
    typed(small, *standing, *re.findall(r'`("[^`]+")`', fix))
    quiet(small.look("D10"), "1 ignored Markdown file")
    quiet(small.look("D8"))


def d7_fix_as_it_is_typed(small: Small) -> None:
    typed(small, "docs/**", '"./*.md"')
    [seen] = small.look("D7").seen
    same(seen.fix, "In `const-language.territories` in `constitution.yaml`, write the pattern as"
         ' `"*.md"`, with the quotes.')  # fmt: skip
    typed(small, "docs/**", '"*.md"')
    quiet(small.look("D7"), "2 patterns")


def d10_deeper_folder(small: Small) -> None:
    """Git ignores a folder inside one that holds tracked documents: the fix names the ignored folder, so
    that it takes no tracked document out."""
    small.write(".gitignore", "docs/drafts/\n")
    small.write("docs/drafts/plan.md", NOTE)
    small.commit("ignore drafts")
    same(
        small.look("D10").seen[0].fix,
        "Where these files are not to be read: in `constitution.yaml`, under `const-language`, set"
        ' `territories` to the two patterns `"*.md"` and `"!docs/drafts/**"` in this order, one per line'
        ' after "- ", with the quotes.',
    )


def d10_no_safe_negation(small: Small) -> None:
    """An ignored file beside a tracked one in the same folder: no negated pattern of a folder spares the
    tracked one, so no fix is given."""
    small.write(".gitignore", "docs/notes/local.md\n")
    small.write("docs/notes/local.md", NOTE)
    small.commit("ignore one note")
    same(small.look("D10").seen[0].fix, None)


def d10_folder_by_its_name(small: Small) -> None:
    """A pattern that names a folder takes its files in, and no later pattern takes them out again."""
    small.write(".gitignore", "docs/local/\n")
    small.write("docs/local/b.md", NOTE)
    small.dials(territories=["docs/"])
    small.commit("a folder by its name")
    same(small.look("D10").seen[0].fix, None)


def d10_two_folders(small: Small) -> None:
    small.write(".gitignore", "local/\nbuild/\n")
    small.write("local/notes.md", NOTE)
    small.write("build/out.md", NOTE)
    small.commit("two ignored folders")
    same(small.look("D10").seen[0].fix, None)


def d10_quiet(small: Small) -> None:
    small.write(".gitignore", "local/\n")
    small.write("local/notes.md", NOTE)
    small.dials(territories=["*.md", "!local/**"])
    small.commit("ignore local, and leave it out")
    quiet(small.look("D10"), "1 ignored Markdown file")


@item(
    47, "D10 tells the ignored Markdown files the territories cover, which the hook reads and the scan never"
)
def test_d10(play: Callable[..., None]) -> None:
    play(
        partial(d10_ignored, written=False),
        partial(d10_ignored, written=True),
        partial(d10_fix_as_it_is_typed, standing=()),
        partial(d10_fix_as_it_is_typed, standing=('"*.md"',)),
        d10_deeper_folder,
        d10_no_safe_negation,
        d10_folder_by_its_name,
        d10_two_folders,
        d10_quiet,
    )


# ---------------------------------------------------------------- D11 and D12: the hook after a write


def d11_hook_reports(small: Small, severity: str | None, levels: dict[str, str] | None) -> None:
    own: dict[str, object] = {}
    if severity is not None:
        own["severity"] = severity
    if levels is not None:
        own["levels"] = levels
    small.dials(**own)
    small.commit("the settings")
    quiet(small.look("D11"))
    same(small.git("status", "--porcelain"), "")


def d11_path_that_is_escaped(small: Small, path: str, severity: str) -> None:
    """The hook escapes a path in its line, and in the JSON of a note or a warning once more."""
    (small.root / DOC).unlink()
    small.write(path, NOTE)
    small.dials(severity=severity)
    small.commit("an odd name")
    quiet(small.look("D11"))


def d11_no_document(small: Small) -> None:
    small.git("rm", "-q", "--cached", DOC)
    small.git("commit", "-q", "-m", "no page is tracked")
    idle(small.look("D11"), "git tracks no covered document, so there is none to plant a line in")


def d11_another_page_serves(small: Small) -> None:
    """The first page by its name is in no commit yet, so the copy does not hold it."""
    small.write("a.md", NOTE)
    small.git("add", "a.md")
    quiet(small.look("D11"))


def d11_hook_is_silent(small: Small, script: str, lines: tuple[str, ...]) -> None:
    plugin = small.copied_plugin(script)
    words = "word " * 16 + "… [150 characters]"  # the planted line, cut at 80 as every echo is
    saw(
        small.look("D11", plugin),
        Seen(
            Kind.FINDING,
            "the hook after a write, check-language.sh",
            (
                f"a write that left `{words}` alone in `docs/notes/a.md`, against the rule `sentence` at"
                " error, ended with exit 0",
                *lines,
            ),
            "A session that writes such a line is not told so after the write.",
        ),
    )


def d11_hook_breaks(small: Small) -> None:
    plugin = small.copied_plugin("echo 'BROKEN: no vale' >&2\nexit 1\n")
    saw(
        small.look("D11", plugin),
        Seen(
            Kind.FINDING,
            "the hook after a write, check-language.sh",
            ("BROKEN: no vale",),
            "The hook stops with this line after every write. No session hears what the check finds.",
        ),
    )


def d11_hooks_off(small: Small) -> None:
    small.write_json(SETTINGS, {"disableAllHooks": True})
    small.commit("hooks off")
    stopped(small.look("D11"), "`disableAllHooks` stands in .claude/settings.json, so no hook runs here")
    small.write_json(LOCAL_SETTINGS, {"disableAllHooks": False})
    quiet(small.look("D11"))


def d11_switched_off(small: Small) -> None:
    small.write_json(SETTINGS, {"enabledPlugins": {"const-language@m": False}})
    small.commit("switched off")
    reason = (
        "`enabledPlugins` of .claude/settings.json switches this module off, so its hook does not run here"
    )
    stopped(small.look("D11"), reason)


def d11_nothing_to_plant(small: Small) -> None:
    lifted = {"paths": ["docs/**"], "allow": ["sentence", "forbidden", "simpler", "passive"], "reason": "all"}
    small.dials(departures=[lifted])
    idle(
        small.look("D11"),
        "no covered tracked document is free of a departure for a rule that a planted line can break: the"
        " sentence, forbidden, simpler and passive rules are off or allowed everywhere",
    )


def d11_page_that_ends_in_code(small: Small, text: str) -> None:
    """The page's own text would hold whatever stands after it in a fence, or in a comment that never ends."""
    small.write(DOC, text)
    small.commit("an open end")
    quiet(small.look("D11"))


def d11_document_by_a_link(small: Small) -> None:
    small.write("docs/a.txt", NOTE)
    (small.root / DOC).unlink()
    (small.root / DOC).symlink_to("../a.txt")
    small.commit("a link")
    stopped(small.look("D11"), "`docs/notes/a.md` is no plain file in the copy")
    same((small.root / "docs/a.txt").read_text(encoding="utf-8"), NOTE)


@item(48, "D11 plants a line against a rule in a copy, and tells a hook after the write that does not say so")
def test_d11(play: Callable[..., None]) -> None:
    play(
        partial(d11_hook_reports, severity=None, levels=None),
        partial(d11_hook_reports, severity="warn", levels=None),
        partial(d11_hook_reports, severity=None, levels={"sentence": "off", "forbidden": "warning"}),
        partial(
            d11_hook_reports,
            severity="warn",
            levels={"grade": "off", "sentence": "off", "forbidden": "off", "simpler": "off"},
        ),
        partial(d11_hook_is_silent, script="exit 0\n", lines=()),
        partial(d11_hook_is_silent, script="echo 'GREEN: all fine'\n", lines=("GREEN: all fine",)),
        partial(
            d11_hook_is_silent,
            script="echo 'RED: docs/notes/a.md:5: a sentence'\nexit 0\n",
            lines=("RED: docs/notes/a.md:5: a sentence",),
        ),
        *(
            partial(d11_path_that_is_escaped, path=path, severity=severity)
            for path in ("docs/магазин.md", 'docs/a "b".md', "docs/a\\b.md")
            for severity in ("warn", "block")
        ),
        d11_no_document,
        d11_another_page_serves,
        d11_hook_breaks,
        d11_hooks_off,
        d11_switched_off,
        d11_nothing_to_plant,
        d11_document_by_a_link,
        partial(d11_page_that_ends_in_code, text="# A\n\n```text\nopen 8-6\n"),
        partial(d11_page_that_ends_in_code, text="# A\n\nOpen.\n\n<!-- to do\n"),
    )


def d12_warns(small: Small, green: bool) -> None:
    if not green:
        small.write(DOC, NOTE + "\n" + LONG + "\n")
    small.dials(severity="warn")
    small.commit("warn")
    means = (
        "After a write that breaks a rule at error, the session is told, and the hook does not block. A"
        " document that breaks such a rule is still red in the scan."
    )
    saw(
        small.look("D12"),
        Seen(
            Kind.FACT,
            "`severity: warn`",
            ("`constitution.yaml`, under `const-language`",),
            means + (" The scan is green today, so `block` would stop nothing now." if green else ""),
            "In `constitution.yaml`, under `const-language`, remove the line `severity`, so that the default"
            " `block` holds."
            if green
            else None,
        ),
    )


def d12_quiet(small: Small) -> None:
    quiet(small.look("D12"))
    small.dials(severity="block")
    quiet(small.look("D12"))
    small.dials(severity="warn", levels="all")
    stopped(small.look("D12"), REFUSED)


@item(
    49,
    "D12 tells that the hook after a write does not block, and that block would cost nothing on a green scan",
)
def test_d12(play: Callable[..., None]) -> None:
    play(partial(d12_warns, green=True), partial(d12_warns, green=False), d12_quiet)


# ---------------------------------------------------------------- D13 and D14: CI, and accepted

NO_CALL = (
    "This check looks no deeper, into a make target, a script of `package.json`, a path in a variable or a"
    " script of a script. "
    "The hook sees a write through the file tools alone. A document that a shell command, a merge or an"
    " editor changes can land unread, unless CI runs the scan."
)


def d13_no_ci(small: Small) -> None:
    saw(
        small.look("D13"),
        Seen(
            Kind.FACT,
            "the project's CI",
            ("git ls-files shows no CI file of a service this check knows",),
            "The hook sees a write through the file tools alone. A document that a shell command, a merge or"
            " an editor changes is read only when someone runs the scan.",
        ),
    )


def d13_no_call(small: Small) -> None:
    small.write(WORKFLOW, "steps:\n  - run: make test\n  # - run: sh check-language.sh --scan\n")
    small.commit("CI")
    saw(
        small.look("D13"),
        Seen(
            Kind.FACT,
            "`.github/workflows/ci.yml`",
            ("neither these files nor the files they name call `check-language.sh` with `--scan`",),
            NO_CALL,
        ),
    )


def d13_calls_the_scan(small: Small) -> None:
    small.write(WORKFLOW, "steps:\n  - run: sh plugin/scripts/check-language.sh --scan\n")
    small.commit("CI")
    quiet(small.look("D13"))


def d13_calls_it_by_a_script(small: Small) -> None:
    small.write(WORKFLOW, "steps:\n  - run: sh tools/lint.sh\n")
    small.write("tools/lint.sh", "sh plugin/scripts/check-language.sh \\\n  --scan\n")
    small.commit("CI")
    quiet(small.look("D13"))


def d13_calls_the_py_file(small: Small) -> None:
    small.write(WORKFLOW, "steps:\n  - run: python3 plugin/scripts/check-language.py --scan\n")
    small.commit("CI")
    quiet(small.look("D13"))


@item(50, "D13 tells whether CI runs the scan")
def test_d13(play: Callable[..., None]) -> None:
    play(d13_no_ci, d13_no_call, d13_calls_the_scan, d13_calls_it_by_a_script, d13_calls_the_py_file)


def d14_reads_past_other_settings(small: Small) -> None:
    """Another dial that the module refuses hides no entry. A file that cannot be read does."""
    small.dials(levels="all", accepted=["x"])
    same([thing.kind for thing in small.look("D14").seen], [Kind.FINDING])
    small.write("constitution.yaml", "- a\n")
    stopped(small.look("D14"), REFUSED)
    (small.root / "constitution.yaml").unlink()
    idle(small.look("D14"), "there is no `constitution.yaml`, so the module reads no document")


@item(51, "D14 names each entry of `accepted` that accepts nothing, and stays quiet on a sound one")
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
    closing = "7 of 14 checks ran, 0 could not, 7 had nothing to look at. finding: 0, fact: 1, relay: 2"
    same(lines[-1], closing)


def entry_misused(small: Small) -> None:
    unrequired = "no form is named, such as --checks"
    broken(small.entry(), f"BROKEN: misinvocation: {unrequired} — fix: {USAGE}")


def entry_without_the_shared_package(small: Small) -> None:
    python_with(
        small.home, f"exec '{sys.executable}' -S"
    )  # no site-packages, and the tree's package left out
    script = PLUGIN / "scripts" / "diagnose.sh"
    done = H.run_gate("", ("--checks",), command=[H.sh, str(script)], cwd=small.root, shared=False)
    broken(
        done,
        "BROKEN: const-language needs the Python package constitution-layer-kit 2.16.0 or a later 2.x"
        f" release, and python3 cannot import it — fix: install it for python3 as {PLUGIN}/INSTALL.md says",
    )


def entry_without_python(small: Small) -> None:
    bare = small.home / "bare"
    bare.mkdir()
    (bare / "dirname").symlink_to(shutil.which("dirname") or "/usr/bin/dirname")
    small.patch.setenv("PATH", str(bare))
    broken(
        small.entry("--checks"),
        "BROKEN: const-language needs python3 — fix: install Python 3.12 or newer"
        " (https://www.python.org/downloads/)",
    )


@item(52, "the entry: a run of the checks ends with its three counts; a run that cannot be made, exit 1")
def test_entry(play: Callable[..., None]) -> None:
    play(entry_checks, entry_misused, entry_without_the_shared_package, entry_without_python)
