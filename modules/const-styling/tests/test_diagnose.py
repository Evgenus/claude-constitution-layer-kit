"""Fixtures of the checks of the module's setup, D1 to D9, and of the entry that runs them.

Each item plays several cases, each on a small project of its own; a failure names its case. For each check a
case shows the fault and another, in a sound project, shows it quiet; where a check can stop or find nothing
to look at, a case shows each way. Every text is typed by hand.

The small project and the ways to look at it are the shared `testing.small_project`. The cases of the dial
`accepted` are those of `testing.accepting`."""

from __future__ import annotations

import json
import shutil
import sys
from collections.abc import Callable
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
from made_up_runs import PROJECT, RUNS
from styling_gate import diagnose_checks, diagnose_scenarios, start
from styling_gate.checks import read

DIAGNOSED = Diagnosed(start.DIAGNOSE, diagnose_checks.CHECKS, diagnose_scenarios.SCENARIOS, RUNS, PROJECT)
PLUGIN = DIAGNOSED.plugin
CHECKS = {check.key: check for check in diagnose_checks.CHECKS}
NOTE = "# A\n\nA few lines of text.\n"
DOC = "docs/notes/a.md"
WORKFLOW = ".github/workflows/ci.yml"
SETTINGS = ".claude/settings.json"
CLOSING = "BROKEN: the checks could not run — none was made"
REFUSED = "the module refuses its settings; D1 gives its line"
POINTER = (
    "const-styling (advisory): before writing a table, a diagram, a list, a formula, a heading below level"
    " three, a callout or a fenced block in a document, load the skill const-styling:style-defaults."
)


class Small(small_project.Small):
    """The module's own small project: one note, and the module's namespace with no key."""

    diagnosed = DIAGNOSED

    def first(self) -> None:
        self.write(DOC, NOTE)
        self.dials()
        self.commit("the first commit")


@pytest.fixture
def play(tmp_path: Path) -> Callable[..., None]:
    return small_project.play(Small, tmp_path)


# ---------------------------------------------------------------- D1: what the module itself says


def green(documents: int, departures: int = 0, scanned: int | None = None) -> str:
    return (
        f"GREEN: const-styling: {documents} document(s) examined for 12 signature(s) under {departures}"
        f" departure(s), {documents if scanned is None else scanned} Markdown file(s) scanned"
    )


def relay(lines: tuple[str, ...], means: str, fix: str | None = None) -> Seen:
    return Seen(Kind.RELAY, "check-style.sh --scan", lines, means, fix)


PASSES = "The scan passes. No document carries a trace that no departure allows."
RED = (
    "A document carries a style trace that no departure allows, or a list of the dials reaches nothing. The"
    " scan is red, so CI that runs it stops a change. No hook runs the scan: only CI or a person does."
)
SKILL_LINE = (
    "const-styling: load the skill const-styling:style-defaults before you fix this — it teaches the rule and"
    " the fix"
)


def d1_green(small: Small) -> None:
    saw(small.look("D1"), relay((green(1),), PASSES))


def d1_red(small: Small) -> None:
    small.write(DOC, NOTE + "\n* one item\n")
    small.commit("a star")
    fix = (
        "open the item with the shipped default, '- ', or declare the departure with its reason: add to"
        " const-styling.departures in constitution.yaml an entry {paths: [<the file, or a pattern of the"
        " documents that depart>], allow: [list-marker], reason: <why this list keeps its marker, in one"
        " line>}; where your guide changed this default, the pattern is your whole tree, '*.md' in the"
        " default territory, and the reason names the guide's entry"
    )
    saw(
        small.look("D1"),
        relay(
            (
                "RED: docs/notes/a.md:5: a bullet item whose marker is not the shipped default, a dash — one"
                " item",
                "  why: one marker for every bullet list keeps the source uniform, so a diff shows a"
                " change of content and never a change of marker",
                f"  fix: {fix}",
                "RED: 1 finding(s) — 1 document(s) examined for 12 signature(s) under 0 departure(s), 1"
                " Markdown file(s) scanned",
                SKILL_LINE,
            ),
            RED,
            fix,
        ),
    )


def d1_two_reds_no_one_fix(small: Small) -> None:
    small.write(DOC, NOTE + "\n* one item\n\n```\nx\n```\n")
    small.commit("two traces")
    looked = small.look("D1")
    same((looked.stopped, looked.idle, [thing.kind for thing in looked.seen]), (None, None, [Kind.RELAY]))
    same(sum(line.startswith("  fix: ") for line in looked.seen[0].evidence), 2)
    same(looked.seen[0].fix, None)


def d1_no_document(small: Small) -> None:
    """The scan is green over no document, which is no pass."""
    (small.root / DOC).unlink()
    small.commit("no document")
    means = "The scan examines no document in this project."
    same([thing.means for thing in small.look("D1").seen], [means])


def d1_refused(small: Small) -> None:
    small.dials(departures=3)
    saw(
        small.look("D1"),
        relay(
            (
                "BROKEN: constitution.yaml: const-styling.departures must be a list of entries — fix: write"
                ' one entry per "- " item with the fields paths (a list of patterns), allow (a list of'
                " signature keys) and reason (one line); leave the key out, or write [], for no departure",
                "BROKEN: the check could not run — 0 documents examined",
            ),
            "The scan stops here. No document is checked for style until this is mended.",
        ),
    )


def d1_no_dials(small: Small) -> None:
    (small.root / "constitution.yaml").unlink()
    saw(
        small.look("D1"),
        relay(
            (
                f"GREEN: const-styling: 0 documents examined — no constitution.yaml in {small.root}: nothing"
                " is claimed",
            ),
            "The scan examines no document in this project.",
        ),
    )


def d1_stale_departure(small: Small) -> None:
    small.dials(departures=[{"paths": ["/docs/old.md"], "allow": ["plantuml"], "reason": "an old diagram"}])
    saw(
        small.look("D1"),
        relay(
            (
                "note: const-styling.departures entry 1 (/docs/old.md) matches no covered document; the"
                " documents it allowed were deleted or moved, or the pattern is wrong",
                green(1, 1),
            ),
            "The scan passes. A departure reaches no document, which is a note and not red.",
        ),
    )


@item(44, "D1 relays the scan's own lines word for word, and says what they mean here")
def test_d1(play: Callable[..., None]) -> None:
    play(
        d1_no_document, d1_green, d1_red, d1_two_reds_no_one_fix, d1_refused, d1_no_dials, d1_stale_departure
    )


# ---------------------------------------------------------------- D2 and D3: the patterns of the dials

ADDS_NOTHING = "The pattern adds nothing. The scan says so only when the whole list reaches nothing."
NO_MATCH = "no file that git lists, and that this list is matched over, matches it"
TERRITORIES = "`const-styling.territories` in `constitution.yaml`"


def dead(pattern: str, name: str, fix: str | None = None) -> Seen:
    return Seen(Kind.FINDING, f"`{pattern}` in {name}", (NO_MATCH,), ADDS_NOTHING, fix)


def d2_one_dead(small: Small) -> None:
    small.dials(territories=["docs/**/*.md", "notes/*.md"])
    saw(small.look("D2"), dead("notes/*.md", TERRITORIES))


def d2_sound(small: Small) -> None:
    small.dials(territories=["docs/**/*.md"], guides=["/docs/notes/a.md"])
    quiet(small.look("D2"), "2 patterns")


def d2_whole_list_dead(small: Small) -> None:
    """A list that reaches nothing at all is the scan's own red, which D1 passes on."""
    small.dials(territories=["doc/**", "notes/**"])
    quiet(small.look("D2"), "2 patterns")


def d2_leading_dot(small: Small) -> None:
    small.dials(territories=["*.md", "./docs/notes/a.md"])
    fix = (
        "In `const-styling.territories` in `constitution.yaml`, write `./docs/notes/a.md` as"
        " `docs/notes/a.md`:"
    )
    saw(
        small.look("D2"),
        dead("./docs/notes/a.md", TERRITORIES, fix + " a pattern takes no leading `./`."),
    )


def d2_letter_case(small: Small) -> None:
    small.dials(guides=["/docs/notes/a.md", "/Docs/Notes/A.md"])
    saw(
        small.look("D2"),
        dead(
            "/Docs/Notes/A.md",
            "`const-styling.guides` in `constitution.yaml`",
            "In `const-styling.guides` in `constitution.yaml`, write `/Docs/Notes/A.md` in the letter case of"
            " `docs/notes/a.md`: the case of a pattern counts.",
        ),
    )


def d2_departure_paths(small: Small) -> None:
    small.write("docs/b.md", "# B\n\n* x\n")
    small.commit("b")
    entry = {"paths": ["/docs/b.md", "/docs/c.md"], "allow": ["list-marker"], "reason": "an old list"}
    small.dials(departures=[entry])
    saw(
        small.look("D2"),
        dead("/docs/c.md", "the `paths` of entry 1 of `const-styling.departures` in `constitution.yaml`"),
    )


def d2_each_list_has_its_own_files(small: Small) -> None:
    """A departure is matched over the documents that the scan covers, and `guides` over every file."""
    small.write("docs/b.md", "# B\n\n* x\n")
    small.write("other/c.md", NOTE)
    small.write("docs/guide.txt", "Style guide\n")
    small.commit("more files")
    entry = {"paths": ["/docs/b.md", "/other/c.md"], "allow": ["list-marker"], "reason": "an old list"}
    small.dials(territories=["/docs/**"], guides=["/docs/notes/a.md", "/docs/guide.txt"], departures=[entry])
    same([thing.what.partition(" in ")[0] for thing in small.look("D2").seen], ["`/other/c.md`"])


def d2_two_faults(small: Small) -> None:
    """One fix mends the letter case and the leading `./`."""
    small.dials(territories=["*.md", "./Docs/Notes/A.md"])
    fix = (
        "In `const-styling.territories` in `constitution.yaml`, write `./Docs/Notes/A.md` in the letter case"
        " of `docs/notes/a.md`: the case of a pattern counts. Take its leading `./` away too."
    )
    saw(small.look("D2"), dead("./Docs/Notes/A.md", TERRITORIES, fix))


def d2_refused(small: Small) -> None:
    small.dials(territories=[])
    stopped(small.look("D2"), REFUSED)


def d2_negations_alone(small: Small) -> None:
    """With no pattern that takes files in, D2 has nothing to look at."""
    small.dials(territories=["!docs/**"])
    idle(small.look("D2"), "no list holds a pattern that takes files in")


@item(45, "D2 names a pattern that reaches nothing beside others of its list that do")
def test_d2(play: Callable[..., None]) -> None:
    play(d2_each_list_has_its_own_files, d2_two_faults, d2_one_dead, d2_sound, d2_whole_list_dead,
         d2_leading_dot, d2_letter_case, d2_departure_paths, d2_refused, d2_negations_alone)  # fmt: skip


DOES_NOTHING = (
    "The negation does nothing. A negated pattern takes out only what an earlier pattern took in. Nor does it"
    " take a file out of a folder that an earlier pattern took whole. An earlier pattern that ends with"
    " `/*.md` takes files, and no folder."
)


def d3_takes_nothing(small: Small) -> None:
    small.dials(territories=["*.md", "!archive/**"])
    saw(
        small.look("D3"),
        Seen(
            Kind.FINDING,
            f"`!archive/**` in {TERRITORIES}",
            ("it takes out no file that the patterns before it reach",),
            DOES_NOTHING,
        ),
    )


def d3_first_in_its_list(small: Small) -> None:
    """A negation before every pattern that takes files in takes nothing out."""
    small.dials(territories=["!docs/**", "*.md"])
    same([thing.kind for thing in small.look("D3").seen], [Kind.FINDING])


def d3_takes_most(small: Small) -> None:
    for name in ("b", "c"):
        small.write(f"docs/notes/{name}.md", NOTE)
    small.write("README.md", NOTE)
    small.commit("more notes")
    small.dials(territories=["*.md", "!docs/notes/**"])
    saw(
        small.look("D3"),
        Seen(
            Kind.FACT,
            f"`!docs/notes/**` in {TERRITORIES}",
            (
                "it takes out 3 of the 4 files the other patterns reach: `docs/notes/a.md`,"
                " `docs/notes/b.md`, `docs/notes/c.md`",
            ),
            "The list reaches less than half of what its other patterns name.",
        ),
    )


def d3_dead_list(small: Small) -> None:
    """A list that reaches nothing is the scan's own N2, which D1 passes on: D3 says nothing of it."""
    entry = {"paths": ["/docs/gone/**", "!docs/gone/x.md"], "allow": ["plantuml"], "reason": "old"}
    small.dials(departures=[entry])
    quiet(small.look("D3"), "1 negated pattern")


def d3_in_guides(small: Small) -> None:
    small.dials(guides=["/docs/**", "!archive/**"])
    saw(
        small.look("D3"),
        Seen(
            Kind.FINDING,
            "`!archive/**` in `const-styling.guides` in `constitution.yaml`",
            ("it takes out no file that the patterns before it reach",),
            DOES_NOTHING,
        ),
    )


def d3_sound(small: Small) -> None:
    small.write("archive/old.md", NOTE)
    small.write("docs/b.md", NOTE)
    small.commit("an archive")
    small.dials(territories=["*.md", "!archive/**"])
    quiet(small.look("D3"), "1 negated pattern")


def d3_two_that_overlap(small: Small) -> None:
    """Of two negations that take out one file, the first does its work, and the second alone does none."""
    small.write("docs/old/b.md", NOTE)
    small.write("docs/c.md", NOTE)
    small.commit("an old page")
    small.dials(territories=["docs/**/*.md", "!docs/old/**", "!docs/old/b.md"])
    same([thing.what for thing in small.look("D3").seen], [f"`!docs/old/b.md` in {TERRITORIES}"])


def d3_a_folder_taken_whole(small: Small) -> None:
    """Under a folder that a pattern took whole no file comes out again, as git reads patterns."""
    small.write("docs/old/b.md", NOTE)
    small.commit("an old page")
    for whole in ("docs/", "docs/**"):
        small.dials(territories=[whole, "!docs/old/b.md"])
        same([thing.means for thing in small.look("D3").seen], [DOES_NOTHING])
    small.dials(territories=["docs/**/*.md", "!docs/old/b.md"])
    quiet(small.look("D3"), "1 negated pattern")


def d3_just_half(small: Small) -> None:
    """A negation that takes out one half and leaves the other is no fact."""
    small.write("docs/b.md", NOTE)
    small.commit("two")
    small.dials(territories=["*.md", "!docs/b.md"])
    quiet(small.look("D3"), "1 negated pattern")


def d3_no_negation(small: Small) -> None:
    idle(small.look("D3"), "no list holds a negated pattern")


@item(46, "D3 names a negated pattern that takes nothing out, and one that takes out more than half")
def test_d3(play: Callable[..., None]) -> None:
    play(d3_a_folder_taken_whole, d3_just_half, d3_takes_nothing, d3_first_in_its_list, d3_takes_most,
         d3_dead_list, d3_in_guides, d3_sound, d3_two_that_overlap, d3_no_negation)  # fmt: skip


# ---------------------------------------------------------------- D4 to D6: the departures and the guides

NO_DEPARTURE = "`departures` holds no entry"


def d4_over_every(small: Small) -> None:
    small.write("docs/b.md", "# B\n\n* x\n")
    small.commit("b")
    small.dials(departures=[{"paths": ["*.md"], "allow": ["list-marker"], "reason": "our guide uses stars"}])
    saw(
        small.look("D4"),
        Seen(
            Kind.FACT,
            "entry 1 of `const-styling.departures` in `constitution.yaml`",
            (
                "its `paths` reach all 2 documents the scan covers, and it allows `list-marker`",
                "its reason: our guide uses stars",
            ),
            "The scan checks these signatures in no document. That is meant where the project's guide changed"
            " such a default, and then the reason names the guide's entry.",
        ),
    )


def d4_sound(small: Small) -> None:
    small.write("docs/b.md", "# B\n\n* x\n")
    small.commit("b")
    small.dials(departures=[{"paths": ["/docs/b.md"], "allow": ["list-marker"], "reason": "an old list"}])
    quiet(small.look("D4"), "1 departure")


def d4_one_document(small: Small) -> None:
    """With one document alone, an entry over it is no entry over the whole tree."""
    small.dials(departures=[{"paths": ["*.md"], "allow": ["list-marker"], "reason": "stars"}])
    quiet(small.look("D4"), "1 departure")


def d4_none(small: Small) -> None:
    idle(small.look("D4"), NO_DEPARTURE)


@item(47, "D4 tells a departure that stands over every document the scan covers")
def test_d4(play: Callable[..., None]) -> None:
    play(d4_over_every, d4_sound, d4_one_document, d4_none)


def read_by_the_scan(small: Small) -> None:
    """What the diagnosis takes from the scan's own reader: each table once, and the first heading, empty or
    not."""
    table = "| a | b |\n|---|---|\n| 1 | 2 |\n| 3 | 4 |\n"
    same(read(f"# T\n\n{table}\ntext\n\n{table}").tables, 2)
    same([hit.signature.value for hit in read("#\n\n# Second\n").hits], ["second-h1"])


GUIDE = "---\nid: style-guide\ntitle: Style guide — the defaults\n---\n\n# Style guide\n"
GUIDES = "`const-styling.guides` in `constitution.yaml`"


def d5_found_by_title(small: Small) -> None:
    small.write("docs/style.md", GUIDE)
    small.commit("a guide")
    saw(
        small.look("D5"),
        Seen(
            Kind.FACT,
            GUIDES,
            ("the key is absent, and `docs/style.md` is titled as a style guide",),
            "The style skill finds the guide by its title alone. The scan checks no guide while the key is"
            " absent.",
            "In `constitution.yaml`, under `const-styling`, add `guides:` with the one pattern"
            " `/docs/style.md`.",
        ),
    )


def d5_two_by_title(small: Small) -> None:
    small.write("docs/style.md", GUIDE)
    small.write("docs/old/STYLE.md", "# Style Guide of 2020\n")
    small.commit("two guides")
    saw(
        small.look("D5"),
        Seen(
            Kind.FINDING,
            GUIDES,
            (
                "the key is absent, and 2 documents are titled as a style guide: `docs/old/STYLE.md`,"
                " `docs/style.md`",
            ),
            "The style skill looks for a document of that title, so a session may follow any of them.",
        ),
    )


def d5_not_named(small: Small) -> None:
    small.write("docs/style.md", GUIDE)
    small.write("docs/old/STYLE.md", "# Style guide of 2020\n")
    small.commit("two guides")
    small.dials(guides=["/docs/style.md"])
    saw(
        small.look("D5"),
        Seen(
            Kind.FACT,
            GUIDES,
            ("it names `docs/style.md`, and these are titled as a style guide too: `docs/old/STYLE.md`",),
            "The style skill follows the guides the key names. A session that finds another of these may"
            " follow it. Where it is a template or an example, such as a file a plugin ships, nothing is to"
            " be done. Where it is a second guide, name it in the key, or change its title.",
        ),
    )


def d5_title_in_the_body(small: Small) -> None:
    """A `title:` line after the envelope's closing line is text, not the title."""
    small.write("docs/style.md", "---\nid: x\n---\n\ntitle: Style guide\n\n---\n")
    small.commit("no guide")
    quiet(small.look("D5"), "2 Markdown files")


def d5_title_in_a_fence(small: Small) -> None:
    """A heading that the scan reads as code is no title."""
    small.write("docs/how.md", "```text\n# Style guide\n```\n\n<!--\n# Style guide\n-->\n\n# How to write\n")
    small.commit("no guide")
    quiet(small.look("D5"), "2 Markdown files")


def d5_a_title_about_a_guide(small: Small) -> None:
    """A policy, a review and a template of a style guide are none."""
    for name in ("Style guide policy", "Style guide review of March", "Style guide template"):
        small.write("docs/other.md", f"# {name}\n")
        small.commit(name)
        quiet(small.look("D5"), "2 Markdown files")


def d5_forms_of_an_envelope(small: Small) -> None:
    """The envelope is read as every gate reads it: a byte-order mark, a space after its line, a folded
    title."""
    forms = ("\ufeff---\ntitle: Style guide\n---\n", "--- \ntitle: Style guide\n--- \n",
             "---\ntitle: >\n  Style\n  guide\n---\n")  # fmt: skip
    for text in forms:
        small.write("docs/style.md", text + "\nWrite short lines.\n")
        small.commit("a guide")
        same(len(small.look("D5").seen), 1)


def d5_path_with_the_signs_of_a_pattern(small: Small) -> None:
    """A path that is no plain pattern gets no fix: written as it stands, it could turn the scan red."""
    for path in ("docs/style [v2].md", "docs/team's style.md"):
        small.write(path, GUIDE)
        small.commit("a guide")
        same([thing.fix for thing in small.look("D5").seen], [None])
        (small.root / path).unlink()
        small.commit("none")


def d5_the_fix_works(small: Small) -> None:
    """The offered pattern, put into the dial, makes the check quiet and keeps the scan green."""
    small.write("docs/my style_guide-2.md", GUIDE)
    small.commit("a guide")
    (thing,) = small.look("D5").seen
    assert str(thing.fix).endswith("the one pattern `/docs/my style_guide-2.md`."), thing.fix
    small.dials(guides=["/docs/my style_guide-2.md"])
    quiet(small.look("D5"))
    same(small.look("D1").seen[0].means, PASSES)


def d5_guidelines(small: Small) -> None:
    small.write("docs/other.md", "# Style guidelines of the web pages\n")
    small.commit("guidelines")
    quiet(small.look("D5"), "2 Markdown files")


def d5_sound(small: Small) -> None:
    small.write("docs/style.md", GUIDE)
    small.write("docs/guide-to-styles.md", "# A guide to the styles of the shop\n")
    small.commit("a guide")
    small.dials(guides=["/docs/style.md"])
    quiet(small.look("D5"), "3 Markdown files")
    small.dials()
    (small.root / "docs" / "style.md").unlink()
    quiet(small.look("D5"), "2 Markdown files")


@item(48, "D5 tells a document titled as a style guide that the dial `guides` does not name")
def test_d5(play: Callable[..., None]) -> None:
    play(
        d5_the_fix_works,
        read_by_the_scan,
        d5_path_with_the_signs_of_a_pattern,
        d5_guidelines,
        d5_found_by_title,
        d5_two_by_title,
        d5_not_named,
        d5_title_in_the_body,
        d5_title_in_a_fence,
        d5_a_title_about_a_guide,
        d5_forms_of_an_envelope,
        d5_sound,
    )


def d6_not_needed(small: Small) -> None:
    """A PlantUML block in a document the entry does not reach counts for nothing."""
    small.write("docs/b.md", "# B\n\n* x\n")
    small.write("docs/c.md", "# C\n\n```plantuml\n@startuml\n@enduml\n```\n")
    small.commit("b and c")
    entry = {"paths": ["/docs/b.md"], "allow": ["list-marker", "plantuml"], "reason": "an old page"}
    small.dials(departures=[entry])
    saw(
        small.look("D6"),
        Seen(
            Kind.FACT,
            "entry 1 of `const-styling.departures` in `constitution.yaml`",
            ("none of the 1 document it reaches carries `plantuml`", "its reason: an old page"),
            "A new trace of these signatures in those documents passes the scan with no word.",
            "In `constitution.yaml`, take `plantuml` out of `allow` of entry 1, unless a document of it is to"
            " carry them.",
        ),
    )


def d6_none_needed(small: Small) -> None:
    """Where no signature of an entry is needed, its fix removes the entry: an empty `allow` is refused."""
    small.write("docs/b.md", "# B\n\nNo list.\n")
    small.commit("b")
    small.dials(departures=[{"paths": ["/docs/b.md"], "allow": ["plantuml"], "reason": "an old page"}])
    saw(
        small.look("D6"),
        Seen(
            Kind.FACT,
            "entry 1 of `const-styling.departures` in `constitution.yaml`",
            ("none of the 1 document it reaches carries `plantuml`", "its reason: an old page"),
            "A new trace of these signatures in those documents passes the scan with no word.",
            "In `constitution.yaml`, remove entry 1 of `const-styling.departures`, unless a document of it is"
            " to carry what it allows.",
        ),
    )


def d6_sound(small: Small) -> None:
    small.write("docs/b.md", "# B\n\n* x\n")
    small.commit("b")
    entries = [
        {"paths": ["/docs/b.md"], "allow": ["list-marker"], "reason": "an old page"},
        {"paths": ["/docs/gone.md"], "allow": ["plantuml"], "reason": "a stale entry, N2 of the scan"},
    ]
    small.dials(departures=entries)
    quiet(small.look("D6"), "2 departures")


def d6_none(small: Small) -> None:
    idle(small.look("D6"), NO_DEPARTURE)


@item(49, "D6 tells a signature that a departure allows and no document of it carries")
def test_d6(play: Callable[..., None]) -> None:
    play(d6_not_needed, d6_none_needed, d6_sound, d6_none)


# ---------------------------------------------------------------- D7 and D8: CI and the pointer

NO_DEEPER = (
    "This check looks no deeper, into a make target, a script of `package.json`, a path in a variable or a"
    " script of a script. "
)
NO_CALL = (
    "Nor does it follow a loop or a matrix that makes the script's name. No hook runs the style scan. A trace"
    " reaches the main branch unless CI or a person runs it."
)


def d7_no_ci(small: Small) -> None:
    saw(
        small.look("D7"),
        Seen(
            Kind.FACT,
            "the project's CI",
            ("git ls-files shows no CI file of a service this check knows",),
            "No hook runs the style scan. A trace reaches the main branch unless someone runs the scan.",
        ),
    )


def d7_no_call(small: Small) -> None:
    small.write(WORKFLOW, "steps:\n  - run: make test\n  # - run: sh check-style.sh --scan\n")
    small.commit("CI")
    saw(
        small.look("D7"),
        Seen(
            Kind.FACT,
            "`.github/workflows/ci.yml`",
            ("neither these files nor the files they name call `check-style.sh` with `--scan`",),
            NO_DEEPER + NO_CALL,
        ),
    )


def d7_calls_the_scan(small: Small) -> None:
    small.write(WORKFLOW, "steps:\n  - run: sh plugin/scripts/check-style.sh --scan\n")
    small.commit("CI")
    quiet(small.look("D7"))


def d7_a_line_that_runs_no_scan(small: Small) -> None:
    """The script's name in an `echo`, in the name of a step or in another program's name is no call."""
    lines = [
        "echo sh check-style.sh --scan",
        "npm run check-style",
        "sh -n plugin/scripts/check-style.sh --scan",
    ]
    for line in lines:
        small.write(WORKFLOW, f"steps:\n  - name: check-style.sh --scan\n    run: {line}\n")
        small.commit("CI")
        same([thing.means.endswith(NO_CALL) for thing in small.look("D7").seen], [True])


def d7_calls_its_python_file(small: Small) -> None:
    small.write(WORKFLOW, "steps:\n  - run: python3 plugin/scripts/check-style.py --scan\n")
    small.commit("CI")
    quiet(small.look("D7"))


def d7_calls_it_by_a_script(small: Small) -> None:
    small.write(WORKFLOW, "steps:\n  - run: sh tools/lint.sh\n")
    small.write("tools/lint.sh", "sh plugin/scripts/check-style.sh \\\n  --scan\n")
    small.commit("CI")
    quiet(small.look("D7"))


def d7_past_refused_dials(small: Small) -> None:
    """D7 reads no dial: settings the module refuses do not stop it."""
    small.dials(departures=3)
    small.write(WORKFLOW, "steps:\n  - run: make test\n")
    small.commit("CI")
    same([thing.what for thing in small.look("D7").seen], ["`.github/workflows/ci.yml`"])


@item(50, "D7 tells whether CI runs the scan, since no hook does")
def test_d7(play: Callable[..., None]) -> None:
    play(
        d7_no_ci,
        d7_no_call,
        d7_calls_the_scan,
        d7_calls_its_python_file,
        d7_a_line_that_runs_no_scan,
        d7_calls_it_by_a_script,
        d7_past_refused_dials,
    )


def d8_pointer(small: Small) -> None:
    saw(
        small.look("D8"),
        Seen(
            Kind.RELAY,
            "the hook at session start, print-skill-pointer.sh",
            (POINTER,),
            "Each session and each subagent of this project is told this at its start. It is the one thing"
            " that names the style skill before a write.",
        ),
    )


def d8_start_breaks(small: Small) -> None:
    plugin = small.copied_plugin("exit 1\n", "print-skill-pointer.sh")
    saw(
        small.look("D8", plugin),
        Seen(
            Kind.FINDING,
            "the hook at session start, print-skill-pointer.sh",
            ("exit 1, no line",),
            "No session is told to load the style skill before it writes a table, a diagram or a list.",
        ),
    )


def d8_subagent_breaks(small: Small) -> None:
    plugin = small.copied_plugin(f"printf '%s\\n' '{POINTER}'\n", "print-skill-pointer.sh")
    saw(
        small.look("D8", plugin),
        Seen(
            Kind.FINDING,
            "the hook at a subagent's start, print-skill-pointer.sh --subagent",
            ("exit 0", POINTER),
            "No subagent is told to load the style skill.",
        ),
        Seen(
            Kind.RELAY,
            "the hook at session start, print-skill-pointer.sh",
            (POINTER,),
            "Each session of this project is told this at its start. It is the one thing that names the style"
            " skill before a write.",
        ),
    )


def d8_another_line(small: Small) -> None:
    """A hook that ends well and names no skill is a hook that breaks; so is a subagent's that fails."""
    another = small.copied_plugin("echo 'another line'\n", "print-skill-pointer.sh")
    same([thing.kind for thing in small.look("D8", another).seen], [Kind.FINDING])
    shutil.rmtree(another)
    line = json.dumps({"hookSpecificOutput": {"additionalContext": POINTER}})
    script = f"if [ $# -gt 0 ]; then printf '%s\\n' '{line}'; exit 1; fi\nprintf '%s\\n' '{POINTER}'\n"
    failing = small.copied_plugin(script, "print-skill-pointer.sh")
    same([thing.kind for thing in small.look("D8", failing).seen], [Kind.FINDING, Kind.RELAY])


def d8_hooks_off(small: Small) -> None:
    small.write_json(SETTINGS, {"disableAllHooks": True})
    stopped(small.look("D8"), "`disableAllHooks` stands in .claude/settings.json, so no hook runs here")


def d8_switched_off(small: Small) -> None:
    small.write_json(SETTINGS, {"enabledPlugins": {"const-styling@kit": False}})
    stopped(
        small.look("D8"),
        "`enabledPlugins` of .claude/settings.json switches this module off, so its hook does not run here",
    )


@item(51, "D8 relays the pointer line a session and a subagent are told, and tells a hook that breaks")
def test_d8(play: Callable[..., None]) -> None:
    play(d8_another_line, d8_pointer, d8_start_breaks, d8_subagent_breaks, d8_hooks_off, d8_switched_off)


# ---------------------------------------------------------------- D9: accepted


def d9_past_other_settings(small: Small) -> None:
    """Another dial that the module refuses hides no entry. A file that is not there does."""
    small.dials(departures=3, accepted=["x"])
    same([thing.kind for thing in small.look("D9").seen], [Kind.FINDING])
    (small.root / "constitution.yaml").unlink()
    idle(small.look("D9"), "there is no `constitution.yaml`, so the scan examines nothing")


@item(52, "D9 names each entry of `accepted` that accepts nothing, and stays quiet on a sound one")
def test_d9(play: Callable[..., None]) -> None:
    play(*accepting.of_the_check("D9"), d9_past_other_settings)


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
    closing = "4 of 9 checks ran, 0 could not, 5 had nothing to look at. finding: 0, fact: 1, relay: 2"
    same(lines[-1], closing)


def entry_misused(small: Small) -> None:
    unrequired = "no form is named, such as --checks"
    broken(small.entry(), f"BROKEN: misinvocation: {unrequired} — fix: {USAGE}")


def entry_without_python(small: Small) -> None:
    bare = small.home / "bare"
    bare.mkdir()
    (bare / "dirname").symlink_to(shutil.which("dirname") or "/usr/bin/dirname")
    small.patch.setenv("PATH", str(bare))
    broken(
        small.entry("--checks"),
        "BROKEN: const-styling needs python3 — fix: install Python 3.12 or newer"
        " (https://www.python.org/downloads/)",
    )


def entry_without_the_shared_package(small: Small) -> None:
    python_with(
        small.home, f"exec '{sys.executable}' -S"
    )  # no site-packages, and the tree's package left out
    harness = DIAGNOSED.harness
    script = PLUGIN / "scripts" / "diagnose.sh"
    done = harness.run_gate(
        "", ("--checks",), command=[harness.sh, str(script)], cwd=small.root, shared=False
    )
    broken(
        done,
        "BROKEN: const-styling needs the Python package constitution-layer-kit 2.17.0 or a later 2.x"
        f" release, and python3 cannot import it — fix: install it for python3 as {PLUGIN}/INSTALL.md says",
    )


@item(53, "the entry: a run of the checks ends with its three counts; a run that cannot be made, exit 1")
def test_entry(play: Callable[..., None]) -> None:
    play(entry_checks, entry_misused, entry_without_python, entry_without_the_shared_package)
