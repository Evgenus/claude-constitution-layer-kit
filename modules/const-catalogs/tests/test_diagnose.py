"""Fixtures of the checks of the module's setup, D1 to D15, and of the entry that runs them.

Each item plays several cases, each on a small project of its own; a failure names its case. For each check a
case shows the fault and another, in a sound project, shows it quiet; where a check can stop or find nothing
to look at, a case shows each way. Every text is typed by hand.

No case reads the person's own git configuration or Claude Code folder: each small project names its own. The
`python3` that the module's scripts meet there imports the shared package of this tree, as a session's does
where the package is installed."""

from __future__ import annotations

import json
import shutil
import sys
from collections.abc import Callable
from functools import partial
from pathlib import Path

import pytest
import yaml
from catalogs_gate import diagnose_checks, diagnose_scenarios, start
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
    told,
)
from made_up_attack_c import CASES_C_CHECKS
from made_up_runs import PROJECT, RUNS

DIAGNOSED = Diagnosed(start.DIAGNOSE, diagnose_checks.CHECKS, diagnose_scenarios.SCENARIOS, RUNS, PROJECT)
PLUGIN, H = DIAGNOSED.plugin, DIAGNOSED.harness
CHECKS = [check.key for check in diagnose_checks.CHECKS]
ADR = {"prefix": "adr", "territory": ["docs/adr/**"], "width": 4}
FIRST = "docs/adr/adr-0001-first.md"
SECOND = "docs/adr/adr-0002-second.md"
WORKFLOW = ".github/workflows/ci.yml"
SETTINGS = ".claude/settings.json"
LOCAL_SETTINGS = ".claude/settings.local.json"
CLOSING = "BROKEN: the checks could not run — none was made"
ENTRY = "the entry 'adr' of `const-catalogs.catalogs` in `constitution.yaml`"
REFUSED = "the module refuses its settings; D1 gives its line"
NO_CATALOG = "`catalogs` lists no catalog, so no document is examined; D1 and D2 say so"
NO_DIALS = "there is no `constitution.yaml`, so the module examines nothing"


def document(stem: str) -> str:
    """A document with its envelope, the id being its file name."""
    return f"---\nid: {stem}\n---\n\n# {stem}\n"


# ---------------------------------------------------------------- the small project, and how a case is played


class Small(small_project.Small):
    """The module's own small project. Its first state: one catalog 'adr' of width 4 over docs/adr/, and two
    items, numbers 1 and 2, committed."""

    diagnosed = DIAGNOSED

    def first(self) -> None:
        self.write(FIRST, document("adr-0001-first"))
        self.write(SECOND, document("adr-0002-second"))
        self.dials(catalogs=[ADR])
        self.commit("the first commit")

    def copied_plugin(self, script: str | None = None, name: str = "check-catalog-item.sh") -> Path:
        return super().copied_plugin(script, name)


@pytest.fixture
def play(tmp_path: Path) -> Callable[..., None]:
    return small_project.play(Small, tmp_path)


def pasted(fix: str | None, after: str, before: str) -> object:
    """What a fix asks to be written in the dials, read as YAML: the text between these two marks."""
    assert fix is not None
    return yaml.safe_load(fix.split(after, 1)[1].split(before, 1)[0])


# ---------------------------------------------------------------- D1 and D2: what the module itself says

SCAN = "check-catalog-item.sh --scan, on the last commit"
GREEN_ADR = (
    "GREEN: const-catalogs: 2 catalogued item(s) examined, 2 Markdown file(s) scanned, 1 catalog(s): adr up"
    " to adr-0002"
)
LOAD_THE_SKILL = (
    "const-catalogs: load the skill const-catalogs:catalog-item before you fix this — it teaches the rule and"
    " the fix"
)
WRONG_NAME_RED = (
    "RED: docs/adr/adr-3-bad.md: file name 'adr-3-bad' is not adr-<4 digits>-<kebab-slug>, the form of"
    " catalog 'adr', whose territory holds this file"
)
WRONG_NAME_WHY = (
    "  why: an item of a numbered kind is cited by its number, and a citation resolves only when the number"
    " stands in the file's name, in one form for the whole catalog"
)
WRONG_NAME_FIX = (
    "rename the file to adr-0003-<slug>.md with the mover of a module that moves documents, where one is"
    " installed, else with git mv: it keeps its number, which others may already cite, written in lowercase"
    " with exactly 4 digit(s), zero-padded; the slug is lowercase words and digits joined by '-'; then set id"
    " to that name without .md, and rewrite the links to the old name"
)
TWICE_RED = (
    "RED: catalog 'adr': 2 items carry number adr-0002: docs/adr/adr-0002-second.md,"
    " docs/adr/adr-0002-third.md"
)
TWICE_WHY = "  why: a number cites one item; two items under one number make every reference to it ambiguous"
TWICE_FIX = (
    "the item already on the main branch keeps its number; every other one takes a number of its own, one"
    " more than the highest the catalog has held: rename its file, set its id to the new name, and rewrite"
    " the references to it made on its own branch; of two items both on the main branch, the one that landed"
    " second renumbers the same way, and every reference to it in the tree is rewritten"
)
RED_MEANS = (
    "A document of a catalog has a wrong name or id, or two share a number. The scan is red, so CI that runs"
    " it stops a change."
)
EXAMINES_NOTHING = "The module examines no document in this project."
DECLARE_ONE = (
    "const-catalogs: {catalogs: [{prefix: <lowercase letters and digits>, territory: [<patterns of the"
    " paths where the numbered documents live>], width: 4}]}"
)


def relay(lines: tuple[str, ...], means: str, fix: str | None = None) -> Seen:
    return Seen(Kind.RELAY, SCAN, lines, means, fix)


def add_wrong_name(small: Small) -> None:
    small.write("docs/adr/adr-3-bad.md", document("adr-3-bad"))


def add_second_of_number_two(small: Small) -> None:
    small.write("docs/adr/adr-0002-third.md", document("adr-0002-third"))


def d1_green(small: Small) -> None:
    saw(
        small.look("D1"),
        relay((GREEN_ADR,), "The scan passes. Every item has its catalog's form and its own number."),
    )


def d1_red_for_a_name(small: Small) -> None:
    """One finding, so its one fix is offered."""
    add_wrong_name(small)
    small.commit("a wrong name")
    saw(
        small.look("D1"),
        relay(
            (
                WRONG_NAME_RED,
                WRONG_NAME_WHY,
                f"  fix: {WRONG_NAME_FIX}",
                "RED: 1 finding(s) — 3 catalogued item(s) examined, 3 Markdown file(s) scanned, 1 catalog(s):"
                " adr up to adr-0003",
                LOAD_THE_SKILL,
            ),
            RED_MEANS,
            WRONG_NAME_FIX,
        ),
    )


def d1_red_for_a_number_taken_twice(small: Small) -> None:
    add_second_of_number_two(small)
    small.commit("two items under one number")
    saw(
        small.look("D1"),
        relay(
            (
                TWICE_RED,
                TWICE_WHY,
                f"  fix: {TWICE_FIX}",
                "RED: 1 finding(s) — 3 catalogued item(s) examined, 3 Markdown file(s) scanned, 1 catalog(s):"
                " adr up to adr-0002",
                LOAD_THE_SKILL,
            ),
            RED_MEANS,
            TWICE_FIX,
        ),
    )


def d1_two_reds_no_one_fix(small: Small) -> None:
    """Two findings: the lines hold both fixes, and no one fix is offered."""
    add_wrong_name(small)
    add_second_of_number_two(small)
    small.commit("two faults")
    saw(
        small.look("D1"),
        relay(
            (
                WRONG_NAME_RED,
                WRONG_NAME_WHY,
                f"  fix: {WRONG_NAME_FIX}",
                TWICE_RED,
                TWICE_WHY,
                f"  fix: {TWICE_FIX}",
                "RED: 2 finding(s) — 4 catalogued item(s) examined, 4 Markdown file(s) scanned, 1 catalog(s):"
                " adr up to adr-0003",
                LOAD_THE_SKILL,
            ),
            RED_MEANS,
        ),
    )


def d1_dials_refused(small: Small) -> None:
    small.dials(catalogs="all")
    saw(
        small.look("D1"),
        relay(
            (
                "BROKEN: constitution.yaml: const-catalogs.catalogs must be a list of catalogs — fix:"
                " write it as " + DECLARE_ONE + ", or remove the key",
                "BROKEN: the check could not run — 0 documents examined",
            ),
            "The check stops here. No document is examined, at a write or in the scan, until this is mended.",
        ),
    )


def d1_no_catalog(small: Small) -> None:
    small.dials(catalogs=[])
    saw(
        small.look("D1"),
        relay(
            (
                "GREEN: const-catalogs: 0 documents examined — const-catalogs.catalogs lists no catalog, so"
                " no document is known to be numbered — to declare one, write "
                + DECLARE_ONE
                + " in constitution.yaml",
            ),
            EXAMINES_NOTHING,
        ),
    )


def d1_territory_reaches_nothing(small: Small) -> None:
    small.dials(catalogs=[{**ADR, "territory": ["docs/gone/**"]}])
    saw(
        small.look("D1"),
        relay(
            (
                "GREEN: const-catalogs: 0 catalogued item(s) examined, 2 Markdown file(s) scanned, 1"
                " catalog(s): adr none yet, adr-0002 in history",
            ),
            EXAMINES_NOTHING,
        ),
    )


def d1_no_dials(small: Small) -> None:
    (small.root / "constitution.yaml").unlink()
    saw(
        small.look("D1"),
        relay(
            (
                f"GREEN: const-catalogs: 0 documents examined — no constitution.yaml in {small.root}: nothing"
                " is claimed",
            ),
            EXAMINES_NOTHING,
        ),
    )


CASES_D1 = (
    d1_green,
    d1_red_for_a_name,
    d1_red_for_a_number_taken_twice,
    d1_two_reds_no_one_fix,
    d1_dials_refused,
    d1_no_catalog,
    d1_territory_reaches_nothing,
    d1_no_dials,
)


START = "the hook at session start, session-start.sh"


def d2_nothing_printed(small: Small) -> None:
    quiet(small.look("D2"), "nothing is printed while a catalog is listed")


def d2_no_catalog(small: Small) -> None:
    small.dials(catalogs=[])
    looked = small.look("D2")
    saw(
        looked,
        Seen(
            Kind.RELAY,
            START,
            (
                "const-catalogs: no document is examined — const-catalogs.catalogs is empty or absent in"
                " constitution.yaml",
            ),
            "Each session of this project is told this at its start.",
        ),
    )
    same(looked.amount, "the line it prints")


def d2_hook_that_breaks(small: Small) -> None:
    plugin = small.copied_plugin("echo 'BROKEN: no more' >&2\nexit 1\n", name="session-start.sh")
    looked = small.look("D2", plugin)
    saw(
        looked,
        Seen(
            Kind.FINDING,
            START,
            ("BROKEN: no more",),
            "The hook fails at the start of every session, and no session is told the gate's state.",
        ),
    )
    same(looked.amount, "the hook, which failed")


CASES_D2 = (
    d2_nothing_printed,
    d2_no_catalog,
    d2_hook_that_breaks,
)


# ---------------------------------------------------------------- D3 to D6: the territories


def dead_pattern(pattern: str, means: str) -> Seen:
    return Seen(
        Kind.FINDING,
        f"the pattern `{pattern}` of the catalog 'adr' in `const-catalogs.catalogs`",
        (f"no Markdown file that git lists lies where `{pattern}` reaches",),
        means,
    )


def d3_the_only_pattern(small: Small) -> None:
    small.dials(catalogs=[{**ADR, "territory": ["docs/gone/**"]}])
    looked = small.look("D3")
    saw(
        looked,
        dead_pattern(
            "docs/gone/**",
            "The catalog takes in no document, so the gate judges no name or number of it, and the scan's"
            " count line calls it none yet.",
        ),
    )
    same(looked.amount, "1 pattern(s) of the territories")


def d3_beside_a_live_one(small: Small) -> None:
    """A negated pattern is no pattern that takes files in: it is not counted."""
    small.dials(catalogs=[{**ADR, "territory": ["docs/adr/**", "docs/gone/**", "!docs/adr/x.md"]}])
    looked = small.look("D3")
    saw(
        looked,
        dead_pattern(
            "docs/gone/**", "This pattern takes in no document. The catalog's other patterns still do."
        ),
    )
    same(looked.amount, "2 pattern(s) of the territories")


def d3_two_dead_ones(small: Small) -> None:
    """No pattern of the catalog reaches a document, so neither is told that another one does."""
    small.dials(catalogs=[{**ADR, "territory": ["docs/gone/**", "docs/lost/**"]}])
    means = (
        "The catalog takes in no document, so the gate judges no name or number of it, and the scan's count"
        " line calls it none yet."
    )
    saw(small.look("D3"), dead_pattern("docs/gone/**", means), dead_pattern("docs/lost/**", means))


def d3_every_pattern_negated(small: Small) -> None:
    small.dials(catalogs=[{**ADR, "territory": ["!docs/adr/**"]}])
    looked = small.look("D3")
    saw(
        looked,
        Seen(
            Kind.FINDING,
            "the territory of the catalog 'adr' in `const-catalogs.catalogs`",
            ("each of its patterns starts with '!', so none takes a file in",),
            "The catalog takes in no document, so the gate judges no name or number of it.",
        ),
    )
    same(looked.amount, "0 pattern(s) of the territories")


def d3_quiet(small: Small) -> None:
    quiet(small.look("D3"), "1 pattern(s) of the territories")


def d3_cannot_look(small: Small) -> None:
    small.dials(catalogs=[])
    idle(small.look("D3"), NO_CATALOG)
    small.dials(catalogs="all")
    stopped(small.look("D3"), REFUSED)


CASES_D3 = (
    d3_the_only_pattern,
    d3_beside_a_live_one,
    d3_two_dead_ones,
    d3_every_pattern_negated,
    d3_quiet,
    d3_cannot_look,
)


NEGATION_MEANS_NOTHING = (
    "It takes nothing out that the other patterns leave in. Where no other '!' pattern takes the same files"
    " out, the cause is the gate's matching. That lets a file out only directly under the top folder of a"
    " territory written `<dir>/**` or `<dir>/*`, and anywhere in a territory of file patterns."
)


def negation(pattern: str) -> str:
    return f"the pattern `{pattern}` of the catalog 'adr' in `const-catalogs.catalogs`"


def d4_takes_nothing(small: Small) -> None:
    small.dials(catalogs=[{**ADR, "territory": ["docs/adr/**", "!docs/other/**"]}])
    saw(
        small.look("D4"),
        Seen(
            Kind.FACT,
            negation("!docs/other/**"),
            ("the catalog takes in the same documents with `!docs/other/**` and without it",),
            NEGATION_MEANS_NOTHING,
        ),
    )


def d4_takes_everything(small: Small) -> None:
    small.dials(catalogs=[{**ADR, "territory": ["docs/adr/**", "!docs/adr/**"]}])
    saw(
        small.look("D4"),
        Seen(
            Kind.FINDING,
            negation("!docs/adr/**"),
            ("the other patterns take in 2 document(s), and with it the catalog takes in none",),
            "The catalog takes in no document, so the gate judges no name or number of it.",
        ),
    )


def d4_each_takes_the_last(small: Small) -> None:
    """Each of the two takes out the one document that the other leaves in."""
    apart = ["docs/adr/**", f"!{FIRST}", f"!{SECOND}"]
    small.dials(catalogs=[{**ADR, "territory": apart}])
    line = "the other patterns take in 1 document(s), and with it the catalog takes in none"
    same([seen.evidence for seen in small.look("D4").seen], [(line,), (line,)])


def d4_two_take_everything(small: Small) -> None:
    """Without either of the two the other still takes all out, so neither is said to take nothing out."""
    small.dials(catalogs=[{**ADR, "territory": ["docs/adr/**", "!docs/adr/**", "!docs/adr/*"]}])
    saw(
        small.look("D4"),
        Seen(
            Kind.FINDING,
            "the territory of the catalog 'adr' in `const-catalogs.catalogs`",
            ("the patterns without '!' take in 2 document(s), and those with '!' take out each of them",),
            "The catalog takes in no document, so the gate judges no name or number of it.",
        ),
    )


def d4_quiet(small: Small) -> None:
    small.dials(catalogs=[{**ADR, "territory": ["docs/adr/**", f"!{SECOND}"]}])
    quiet(small.look("D4"))


def d4_quiet_where_nothing_is_taken_in(small: Small) -> None:
    """A territory that reaches nothing is D3's to say."""
    small.dials(catalogs=[{**ADR, "territory": ["docs/gone/**", "!docs/gone/x.md"]}])
    quiet(small.look("D4"))


def d4_no_catalog(small: Small) -> None:
    small.dials(catalogs=[])
    idle(small.look("D4"), NO_CATALOG)
    small.dials(catalogs="all")
    stopped(small.look("D4"), REFUSED)


CASES_D4 = (
    d4_takes_nothing,
    d4_each_takes_the_last,
    d4_two_take_everything,
    d4_takes_everything,
    d4_quiet,
    d4_quiet_where_nothing_is_taken_in,
    d4_no_catalog,
)


OTHER_FORM_MEANS = (
    "The scan and the gate call each of the others a wrong name, and their fix renames the file. Where the"
    " files are right and the entry is not, the fix is the entry."
)


def d5_other_width(small: Small) -> None:
    small.dials(catalogs=[{**ADR, "width": 3}])
    looked = small.look("D5")
    saw(
        looked,
        Seen(
            Kind.FACT,
            "the entry 'adr' of `const-catalogs.catalogs` in `constitution.yaml`",
            (
                "2 of the 2 document(s) of its territory are named adr-<4 digits>-<slug>",
                "0 are named adr-<3 digits>-<kebab-slug>, the form that the entry gives",
            ),
            OTHER_FORM_MEANS,
            "in the entry 'adr' of `const-catalogs.catalogs` in `constitution.yaml`, write `width: 4`",
        ),
    )
    same(looked.amount, "1 catalog(s)")


def d5_other_prefix(small: Small) -> None:
    small.dials(catalogs=[{**ADR, "prefix": "rfc"}])
    saw(
        small.look("D5"),
        Seen(
            Kind.FACT,
            "the entry 'rfc' of `const-catalogs.catalogs` in `constitution.yaml`",
            (
                "2 of the 2 document(s) of its territory are named adr-<4 digits>-<slug>",
                "0 are named rfc-<4 digits>-<kebab-slug>, the form that the entry gives",
            ),
            OTHER_FORM_MEANS,
            "in the entry 'rfc' of `const-catalogs.catalogs` in `constitution.yaml`, write `prefix: \"adr\"`",
        ),
    )


def d5_other_prefix_and_width(small: Small) -> None:
    small.dials(catalogs=[{**ADR, "prefix": "rfc", "width": 2}])
    saw(
        small.look("D5"),
        Seen(
            Kind.FACT,
            "the entry 'rfc' of `const-catalogs.catalogs` in `constitution.yaml`",
            (
                "2 of the 2 document(s) of its territory are named adr-<4 digits>-<slug>",
                "0 are named rfc-<2 digits>-<kebab-slug>, the form that the entry gives",
            ),
            OTHER_FORM_MEANS,
            "in the entry 'rfc' of `const-catalogs.catalogs` in `constitution.yaml`, write `prefix: \"adr\"`"
            " and `width: 4`",
        ),
    )


def d5_no_fix(small: Small, entries: list[dict[str, object]], stems: list[str], form: str) -> None:
    """The gate would refuse the whole file with such an entry: a width over 9, or a prefix listed twice."""
    small.git("rm", "-q", FIRST, SECOND)
    for stem in stems:
        small.write(f"docs/adr/{stem}.md", document(stem))
    small.commit("files of another form")
    small.dials(catalogs=entries)
    looked = small.look("D5")
    same([seen.fix for seen in looked.seen], [None])
    same(
        looked.seen[0].evidence[0],
        f"{len(stems)} of the {len(stems)} document(s) of its territory are named {form}",
    )


def d5_quiet(small: Small) -> None:
    quiet(small.look("D5"), "1 catalog(s)")


def d5_quiet_where_the_entrys_form_is_the_common_one(small: Small) -> None:
    small.write("docs/adr/rfc-0001-x.md", document("rfc-0001-x"))
    small.commit("one file of another prefix")
    quiet(small.look("D5"), "1 catalog(s)")


def d5_quiet_at_exactly_half(small: Small) -> None:
    """Two files of the entry's form and two of another width: half is not most."""
    small.write("docs/adr/adr-003-third.md", document("adr-003-third"))
    small.write("docs/adr/adr-004-fourth.md", document("adr-004-fourth"))
    small.commit("two files of width 3")
    quiet(small.look("D5"), "1 catalog(s)")


def d5_quiet_for_names_in_capitals(small: Small) -> None:
    """The gate reads a name as written: `ADR-001-a` is of no catalog's form, so it is no other form."""
    for number in (1, 2, 3):
        small.write(f"docs/adr/ADR-00{number}-a.md", document(f"ADR-00{number}-a"))
    small.commit("three names in capitals")
    quiet(small.look("D5"), "1 catalog(s)")


def d5_no_catalog(small: Small) -> None:
    small.dials(catalogs=[])
    idle(small.look("D5"), NO_CATALOG)


CASES_D5 = (
    d5_other_width,
    d5_other_prefix,
    d5_other_prefix_and_width,
    partial(d5_no_fix, entries=[ADR], stems=["adr-000000000001-a"], form="adr-<12 digits>-<slug>"),
    partial(
        d5_no_fix,
        entries=[ADR, {"prefix": "rfc", "territory": ["docs/rfc/**"], "width": 4}],
        stems=["rfc-0001-a", "rfc-0002-b"],
        form="rfc-<4 digits>-<slug>",
    ),
    d5_quiet,
    d5_quiet_where_the_entrys_form_is_the_common_one,
    d5_quiet_at_exactly_half,
    d5_quiet_for_names_in_capitals,
    d5_no_catalog,
)


OUTSIDE_MEANS = (
    "This catalog judges none of these files. A new item under a number that one of them carries is let"
    " through, unless this catalog holds that number too."
)


def outside(count: int, *paths: str, fix: str | None = None) -> Seen:
    return Seen(
        Kind.FACT,
        ENTRY,
        (f"{count} file(s) named adr-<4 digits>-<kebab-slug> lie outside its territory:", *paths),
        OUTSIDE_MEANS,
        fix,
    )


def d6_in_one_folder(small: Small) -> None:
    small.write("docs/rfc/adr-0003-x.md", document("adr-0003-x"))
    small.commit("outside the territory")
    saw(
        small.look("D6"),
        outside(
            1,
            "docs/rfc/adr-0003-x.md",
            fix="add `\"docs/rfc/adr-*.md\"` to the territory of the entry 'adr' of `const-catalogs.catalogs`"
            " in `constitution.yaml`",
        ),
    )


def d6_in_another_catalog(small: Small) -> None:
    """The other catalog judges the file by its own form, so this one still tells of it."""
    small.dials(catalogs=[ADR, {**ADR, "prefix": "rfc", "territory": ["docs/rfc/**"]}])
    small.write("docs/rfc/adr-0003-x.md", document("adr-0003-x"))
    small.commit("in the other territory")
    same([seen.evidence[1:] for seen in small.look("D6").seen], [("docs/rfc/adr-0003-x.md",)])


def d6_in_the_top_folder(small: Small) -> None:
    small.write("adr-0003-x.md", document("adr-0003-x"))
    small.commit("outside the territory")
    saw(
        small.look("D6"),
        outside(1, "adr-0003-x.md"),
    )


def d6_fix_pasted_into_the_dials(small: Small) -> None:
    small.write("docs/rfc/adr-0003-x.md", document("adr-0003-x"))
    small.commit("outside the territory")
    looked = small.look("D6")
    pattern = pasted(looked.seen[0].fix, "add `", "` to the territory")
    same(pattern, "docs/rfc/adr-*.md")
    small.dials(catalogs=[{**ADR, "territory": ["docs/adr/**", pattern]}])
    quiet(small.look("D6"))


def d6_fix_leaves_a_readme_out(small: Small) -> None:
    """The folder holds a README. With the fix pasted the scan is as green as before."""
    small.write("docs/rfc/adr-0003-x.md", document("adr-0003-x"))
    small.write("docs/rfc/README.md", "# The records\n")
    small.commit("outside the territory, beside a README")
    pattern = pasted(small.look("D6").seen[0].fix, "add `", "` to the territory")
    small.dials(catalogs=[{**ADR, "territory": ["docs/adr/**", pattern]}])
    green = "The scan passes. Every item has its catalog's form and its own number."
    same(small.look("D1").seen[0].means, green)


def d6_folder_with_a_sign_of_the_dialect(small: Small) -> None:
    """A name with brackets is read as a class of letters, so no pattern is offered."""
    small.write("docs/[old]/adr-0003-x.md", document("adr-0003-x"))
    small.commit("outside the territory")
    saw(small.look("D6"), outside(1, "docs/[old]/adr-0003-x.md"))


def d6_in_two_folders(small: Small) -> None:
    small.write("docs/rfc/adr-0003-x.md", document("adr-0003-x"))
    small.write("notes/adr-0004-y.md", document("adr-0004-y"))
    small.commit("outside the territory")
    saw(small.look("D6"), outside(2, "docs/rfc/adr-0003-x.md", "notes/adr-0004-y.md"))


def d6_more_than_eight(small: Small) -> None:
    for number in [3, 4, 5, 6, 7, 8, 9, 10, 11, 12]:  # ten names, a list: a range here reads as a version
        small.write(f"docs/rfc/adr-{number:04d}-x.md", document("x"))
    small.commit("ten outside the territory")
    saw(
        small.look("D6"),
        outside(
            10,
            "docs/rfc/adr-0003-x.md",
            "docs/rfc/adr-0004-x.md",
            "docs/rfc/adr-0005-x.md",
            "docs/rfc/adr-0006-x.md",
            "docs/rfc/adr-0007-x.md",
            "docs/rfc/adr-0008-x.md",
            "docs/rfc/adr-0009-x.md",
            "docs/rfc/adr-0010-x.md",
            "and 2 more",
            fix="add `\"docs/rfc/adr-*.md\"` to the territory of the entry 'adr' of `const-catalogs.catalogs`"
            " in `constitution.yaml`",
        ),
    )


def d6_quiet(small: Small) -> None:
    small.write("docs/rfc/rfc-0003-x.md", document("rfc-0003-x"))  # another prefix: D7's
    small.commit("another prefix")
    quiet(small.look("D6"))


def d6_no_catalog(small: Small) -> None:
    small.dials(catalogs=[])
    idle(small.look("D6"), NO_CATALOG)


CASES_D6 = (
    d6_in_one_folder,
    d6_in_another_catalog,
    d6_in_the_top_folder,
    d6_fix_pasted_into_the_dials,
    d6_fix_leaves_a_readme_out,
    d6_folder_with_a_sign_of_the_dialect,
    d6_in_two_folders,
    d6_more_than_eight,
    d6_quiet,
    d6_no_catalog,
)


# ---------------------------------------------------------------- D7 to D10: names and files the gate meets

UNLISTED_MEANS = (
    "Nothing checks their names or numbers. Two of them can take one number, and a deleted one's number can"
    " be given again."
)


def numbered(small: Small, folder: str, count: int, width: int = 4) -> None:
    for number in range(1, count + 1):
        stem = f"rfc-{number:0{width}d}-a"
        small.write(f"{folder}/{stem}.md" if folder else f"{stem}.md", document(stem))
    small.commit("rfc files")


def d7_folder_left_out(small: Small) -> None:
    numbered(small, "docs/rfc", 3)
    looked = small.look("D7")
    saw(
        looked,
        Seen(
            Kind.FACT,
            "docs/rfc",
            ("3 Markdown file(s) there are named rfc-<4 digits>-<slug>, and no catalog lists them",),
            UNLISTED_MEANS,
            'add {prefix: "rfc", territory: ["docs/rfc/rfc-*.md"], width: 4} to `const-catalogs.catalogs` in'
            " `constitution.yaml`",
        ),
    )
    same(looked.amount, "5 Markdown file(s)")


def d7_top_folder_left_out(small: Small) -> None:
    numbered(small, "", 3, width=3)
    saw(
        small.look("D7"),
        Seen(
            Kind.FACT,
            "the top folder",
            ("3 Markdown file(s) there are named rfc-<3 digits>-<slug>, and no catalog lists them",),
            UNLISTED_MEANS,
        ),
    )


def d7_fix_pasted_into_the_dials(small: Small) -> None:
    numbered(small, "docs/rfc", 3)
    looked = small.look("D7")
    entry = pasted(looked.seen[0].fix, "add ", " to `const-catalogs.catalogs`")
    same(entry, {"prefix": "rfc", "territory": ["docs/rfc/rfc-*.md"], "width": 4})
    small.dials(catalogs=[ADR, entry])
    quiet(small.look("D7"), "5 Markdown file(s)")


def d7_no_catalog_listed(small: Small) -> None:
    """With no catalog listed, every numbered folder is left out."""
    small.dials(catalogs=[])
    numbered(small, "docs/rfc", 3)
    saw(
        small.look("D7"),
        Seen(
            Kind.FACT,
            "docs/rfc",
            ("3 Markdown file(s) there are named rfc-<4 digits>-<slug>, and no catalog lists them",),
            UNLISTED_MEANS,
            'add {prefix: "rfc", territory: ["docs/rfc/rfc-*.md"], width: 4} to `const-catalogs.catalogs` in'
            " `constitution.yaml`",
        ),
    )


def d7_width_the_module_cannot_take(small: Small) -> None:
    numbered(small, "docs/rfc", 3, width=12)
    saw(
        small.look("D7"),
        Seen(
            Kind.FACT,
            "docs/rfc",
            ("3 Markdown file(s) there are named rfc-<12 digits>-<slug>, and no catalog lists them",),
            UNLISTED_MEANS,
        ),
    )


def d7_dated_notes(small: Small) -> None:
    """A note named by its day carries no number, with a word after the day and without one."""
    for stem in ("standup-2026-01-05-kickoff", "standup-2026-01-12-plan", "standup-2026-01-19"):
        small.write(f"notes/{stem}.md", document(stem))
    small.commit("dated notes")
    quiet(small.look("D7"), "5 Markdown file(s)")


def d7_two_files_only(small: Small) -> None:
    numbered(small, "docs/rfc", 2)
    quiet(small.look("D7"), "4 Markdown file(s)")


def d7_quiet(small: Small) -> None:
    quiet(small.look("D7"), "2 Markdown file(s)")


def d7_cannot_look(small: Small) -> None:
    small.dials(catalogs="all")
    stopped(small.look("D7"), REFUSED)
    (small.root / "constitution.yaml").unlink()
    idle(small.look("D7"), NO_DIALS)


CASES_D7 = (
    d7_folder_left_out,
    d7_top_folder_left_out,
    d7_fix_pasted_into_the_dials,
    d7_no_catalog_listed,
    d7_width_the_module_cannot_take,
    d7_dated_notes,
    d7_two_files_only,
    d7_quiet,
    d7_cannot_look,
)


NOT_AN_ITEM_MEANS = (
    "The gate refuses a write of it for its name. A file of this name is most often not meant as an item."
)


def not_an_item(path: str, fix: str | None) -> Seen:
    return Seen(
        Kind.FACT,
        path,
        ("it lies in the territory of the catalog 'adr', and its name is not adr-<4 digits>-<kebab-slug>",),
        NOT_AN_ITEM_MEANS,
        fix,
    )


def d8_readme_with_a_fix(small: Small) -> None:
    small.write("docs/adr/README.md", "# Readme\n")
    small.commit("a readme")
    saw(
        small.look("D8"),
        not_an_item(
            "docs/adr/README.md",
            "add `\"!docs/adr/README.md\"` to the territory of the entry 'adr' of `const-catalogs.catalogs`"
            " in `constitution.yaml`",
        ),
    )


def d8_fix_pasted_into_the_dials(small: Small) -> None:
    small.write("docs/adr/README.md", "# Readme\n")
    small.commit("a readme")
    looked = small.look("D8")
    pattern = pasted(looked.seen[0].fix, "add `", "` to the territory")
    same(pattern, "!docs/adr/README.md")
    small.dials(catalogs=[{**ADR, "territory": ["docs/adr/**", pattern]}])
    quiet(small.look("D8"))


def d8_fix_holds_a_long_path_whole(small: Small) -> None:
    folder = "docs/the-decisions-of-the-payments-platform-and-of-each-of-its-many-services-since-the-start"
    small.dials(catalogs=[{**ADR, "territory": [f"{folder}/**"]}])
    small.write(f"{folder}/README.md", "# Readme\n")
    small.commit("a readme")
    same(pasted(small.look("D8").seen[0].fix, "add `", "` to the territory"), f"!{folder}/README.md")


def d8_readme_deeper_down(small: Small) -> None:
    """A negation takes a file out only directly under the top folder of `docs/adr/**`: no fix."""
    small.write("docs/adr/old/README.md", "# Readme\n")
    small.commit("a readme")
    saw(small.look("D8"), not_an_item("docs/adr/old/README.md", None))


def d8_territory_of_a_folder(small: Small) -> None:
    """A negation takes nothing out of a territory written `docs/adr/`: no fix."""
    small.dials(catalogs=[{**ADR, "territory": ["docs/adr/"]}])
    small.write("docs/adr/README.md", "# Readme\n")
    small.commit("a readme")
    saw(small.look("D8"), not_an_item("docs/adr/README.md", None))


def d8_quiet(small: Small) -> None:
    quiet(small.look("D8"))


def d8_quiet_where_the_readme_is_out(small: Small) -> None:
    small.dials(catalogs=[{**ADR, "territory": ["docs/adr/**", "!docs/adr/README.md"]}])
    small.write("docs/adr/README.md", "# Readme\n")
    small.commit("a readme")
    quiet(small.look("D8"))


def d8_no_catalog(small: Small) -> None:
    small.dials(catalogs=[])
    idle(small.look("D8"), NO_CATALOG)


CASES_D8 = (
    d8_readme_with_a_fix,
    d8_fix_pasted_into_the_dials,
    d8_fix_holds_a_long_path_whole,
    d8_readme_deeper_down,
    d8_territory_of_a_folder,
    d8_quiet,
    d8_quiet_where_the_readme_is_out,
    d8_no_catalog,
)


def d9_dated_name(small: Small) -> None:
    small.write("docs/adr/adr-2026-09-22-x.md", document("adr-2026-09-22-x"))
    small.commit("a dated name")
    saw(
        small.look("D9"),
        Seen(
            Kind.FACT,
            ENTRY,
            (
                "1 item(s) of width 4 are named by a date, each numbered by its year:",
                "docs/adr/adr-2026-09-22-x.md",
            ),
            "The scan's next number is one more than the highest year, for as long as history holds such a"
            " name. No verdict follows: a lower free number passes.",
        ),
    )


def d9_quiet_under_width_three(small: Small) -> None:
    small.dials(catalogs=[{**ADR, "width": 3}])
    small.write("docs/adr/adr-2026-09-22-x.md", document("adr-2026-09-22-x"))
    small.commit("a dated name")
    quiet(small.look("D9"))


def d9_quiet(small: Small) -> None:
    quiet(small.look("D9"))


def d9_no_catalog(small: Small) -> None:
    small.dials(catalogs=[])
    idle(small.look("D9"), NO_CATALOG)


CASES_D9 = (
    d9_dated_name,
    d9_quiet_under_width_three,
    d9_quiet,
    d9_no_catalog,
)


def d10_ignored_file(small: Small) -> None:
    small.write(".gitignore", "docs/adr/draft-*.md\n")
    small.commit("ignore drafts")
    small.write("docs/adr/draft-a.md", "# Draft\n")
    saw(
        small.look("D10"),
        Seen(
            Kind.FACT,
            ENTRY,
            ("git ignores 1 Markdown file(s) in its territory:", "docs/adr/draft-a.md"),
            "They hold no number for the scan or for the gate, so a new item can take a number one of them"
            " carries. The gate still judges the name and id of such a file when it is written.",
        ),
    )


def d10_quiet(small: Small) -> None:
    quiet(small.look("D10"))


def d10_quiet_for_a_file_outside_the_territory(small: Small) -> None:
    small.write(".gitignore", "notes/\n")
    small.commit("ignore notes")
    small.write("notes/a.md", "# A\n")
    quiet(small.look("D10"))


def d10_no_catalog(small: Small) -> None:
    small.dials(catalogs=[])
    idle(small.look("D10"), NO_CATALOG)


CASES_D10 = (
    d10_ignored_file,
    d10_quiet,
    d10_quiet_for_a_file_outside_the_territory,
    d10_no_catalog,
)


# ---------------------------------------------------------------- D11 to D13: the hook before a write, CI

HOOK = "the hook before a write, check-catalog-item.sh"
PROBE = "docs/adr/adr-0001-diagnose-probe.md"
NO_PROBE = (
    "no catalog has a committed item whose name carries a number, beside which its catalog would judge a new"
    " file"
)


def silent_hook(*lines: str) -> Seen:
    return Seen(
        Kind.FINDING,
        HOOK,
        (
            f"a new file {PROBE} in a copy, under the number that {FIRST} carries",
            *lines,
        ),
        "The hook lets a new item take a number another item carries, with no refusal.",
    )


def d11_quiet(small: Small, severity: str | None) -> None:
    """The real hook refuses the new file at block, and says so in its JSON at warn."""
    if severity is not None:
        small.dials(catalogs=[ADR], severity=severity)
        small.commit("the setting")
    quiet(small.look("D11"))


def d11_hook_is_silent(small: Small, script: str, line: str) -> None:
    saw(small.look("D11", small.copied_plugin(script)), silent_hook(line))


def d11_hook_is_silent_at_warn(small: Small) -> None:
    small.dials(catalogs=[ADR], severity="warn")
    small.commit("the setting")
    saw(small.look("D11", small.copied_plugin("exit 0\n")), silent_hook("exit 0: it printed nothing"))


def d11_hook_breaks(small: Small) -> None:
    saw(
        small.look("D11", small.copied_plugin("echo 'BROKEN: no more'\nexit 1\n")),
        Seen(
            Kind.FINDING,
            HOOK,
            ("BROKEN: no more",),
            "The hook fails on a write of a numbered document, so it refuses nothing.",
        ),
    )


def d11_no_item(small: Small) -> None:
    small.git("rm", "-q", FIRST, SECOND)
    small.commit("no item left")
    idle(small.look("D11"), NO_PROBE)


def d11_probe_name_taken_by_one_item(small: Small) -> None:
    """The probe of the first item is a file already: the next item is tried."""
    small.write(PROBE, document("adr-0001-diagnose-probe"))
    small.commit("a file of the probe's name")
    saw(
        small.look("D11", small.copied_plugin("exit 0\n")),
        Seen(
            Kind.FINDING,
            HOOK,
            (
                f"a new file docs/adr/adr-0002-diagnose-probe.md in a copy, under the number that {SECOND}"
                " carries",
                "exit 0: it printed nothing",
            ),
            "The hook lets a new item take a number another item carries, with no refusal.",
        ),
    )


def d11_probe_name_taken_by_every_item(small: Small) -> None:
    small.write(PROBE, document("adr-0001-diagnose-probe"))
    small.write("docs/adr/adr-0002-diagnose-probe.md", document("adr-0002-diagnose-probe"))
    small.commit("files of the probes' names")
    idle(small.look("D11"), NO_PROBE)


def d11_no_item_beside_which_a_new_file_is_judged(small: Small) -> None:
    """Territory of two file patterns: a new file of another name lies outside it."""
    small.dials(catalogs=[{**ADR, "territory": [FIRST, SECOND]}])
    small.commit("a territory of two files")
    idle(small.look("D11"), NO_PROBE)


def d11_item_staged_and_not_committed(small: Small) -> None:
    """The copy is the last commit: an item that only `git add` knows is not in it."""
    small.git("rm", "-q", FIRST, SECOND)
    small.commit("no item left")
    small.write("docs/adr/adr-0003-third.md", document("adr-0003-third"))
    small.git("add", "docs/adr/adr-0003-third.md")
    idle(small.look("D11"), NO_PROBE)


def d11_warns_in_words_without_the_json(small: Small) -> None:
    """At warn the hook must tell the session through `additionalContext`: the RED line alone is not that."""
    small.dials(catalogs=[ADR], severity="warn")
    small.commit("the setting")
    red = f"RED: {PROBE}: number 0001 is already carried by {FIRST}"
    saw(small.look("D11", small.copied_plugin(f"echo '{red}'\nexit 0\n")), silent_hook(f"exit 0: {red}"))


def d11_two_items_under_the_number(small: Small) -> None:
    """The gate names the first of the two by its path, and the check asks beside the shorter one."""
    small.write("docs/adr/adr-0001-a-longer-name.md", document("adr-0001-a-longer-name"))
    small.commit("a second item under number 1")
    quiet(small.look("D11"))


def d11_letters_beyond_ascii_at_warn(small: Small) -> None:
    """The hook's JSON writes such a letter as a code."""
    small.git("rm", "-q", FIRST, SECOND)
    small.write("docs/решения/adr-0001-first.md", document("adr-0001-first"))
    small.dials(catalogs=[{**ADR, "territory": ["docs/решения/**"]}], severity="warn")
    small.commit("a folder in another script")
    quiet(small.look("D11"))


def d11_hooks_off(small: Small) -> None:
    small.write_json(SETTINGS, {"disableAllHooks": True})
    small.commit("hooks off")
    stopped(small.look("D11"), "`disableAllHooks` stands in .claude/settings.json, so no hook runs here")
    small.write_json(LOCAL_SETTINGS, {"disableAllHooks": False})
    quiet(small.look("D11"))


def d11_switched_off(small: Small) -> None:
    (small.home / "claude").mkdir()
    users = {"enabledPlugins": {"const-catalogs@m": True}}
    (small.home / "claude/settings.json").write_text(json.dumps(users))
    small.write_json(SETTINGS, {"enabledPlugins": {"const-catalogs@m": False}})
    small.commit("switched off")
    reason = (
        "`enabledPlugins` of .claude/settings.json switches this module off, so its hook does not run here"
    )
    stopped(small.look("D11"), reason)
    small.write_json(LOCAL_SETTINGS, {"enabledPlugins": {"const-catalogs@other": True}})
    quiet(small.look("D11"))


def d11_settings_of_another_form(small: Small) -> None:
    small.write(SETTINGS, "[]")
    stopped(small.look("D11"), ".claude/settings.json holds no JSON object")
    small.write_json(SETTINGS, {"enabledPlugins": ["const-catalogs@m"]})
    stopped(
        small.look("D11"), ".claude/settings.json holds a `enabledPlugins` of another form than Claude Code's"
    )


def d11_cannot_look(small: Small) -> None:
    small.dials(catalogs=[])
    idle(small.look("D11"), NO_CATALOG)
    small.dials(catalogs="all")
    stopped(small.look("D11"), REFUSED)


CASES_D11 = (
    partial(d11_quiet, severity=None),
    partial(d11_quiet, severity="block"),
    partial(d11_quiet, severity="warn"),
    partial(d11_hook_is_silent, script="exit 0\n", line="exit 0: it printed nothing"),
    partial(d11_hook_is_silent, script="echo 'GREEN: all fine'\n", line="exit 0: GREEN: all fine"),
    d11_hook_is_silent_at_warn,
    d11_hook_breaks,
    d11_no_item,
    d11_probe_name_taken_by_one_item,
    d11_probe_name_taken_by_every_item,
    d11_no_item_beside_which_a_new_file_is_judged,
    d11_item_staged_and_not_committed,
    d11_warns_in_words_without_the_json,
    d11_two_items_under_the_number,
    d11_letters_beyond_ascii_at_warn,
    d11_hooks_off,
    d11_switched_off,
    d11_settings_of_another_form,
    d11_cannot_look,
)


def d12_warns(small: Small) -> None:
    small.dials(catalogs=[ADR], severity="warn")
    saw(
        small.look("D12"),
        Seen(
            Kind.FACT,
            "`const-catalogs.severity` in `constitution.yaml`",
            ("severity: warn",),
            "A wrong name or a taken number is told to the session, and the write is made. The scan is still"
            " red.",
            "write `severity: block` under `const-catalogs` in `constitution.yaml`",
        ),
    )


def d12_quiet(small: Small, severity: str | None) -> None:
    if severity is not None:
        small.dials(catalogs=[ADR], severity=severity)
    quiet(small.look("D12"))


def d12_cannot_look(small: Small) -> None:
    small.dials(catalogs="all", severity="warn")
    stopped(small.look("D12"), REFUSED)
    (small.root / "constitution.yaml").unlink()
    idle(small.look("D12"), NO_DIALS)


CASES_D12 = (
    d12_warns,
    partial(d12_quiet, severity=None),
    partial(d12_quiet, severity="block"),
    d12_cannot_look,
)


def d13_no_ci(small: Small) -> None:
    looked = small.look("D13")
    saw(
        looked,
        Seen(
            Kind.FACT,
            "the project's CI",
            ("git ls-files shows no CI file of a service this check knows",),
            "Nothing runs the scan on a change. Two items under one number on two branches meet only in the"
            " merge, and only the scan sees them there.",
        ),
    )
    same(
        told(looked),
        "  fact: the project's CI\n"
        "    seen:   git ls-files shows no CI file of a service this check knows\n"
        "    means:  Nothing runs the scan on a change. Two items under one number on two branches meet only"
        " in the merge, and only the scan sees them there.",
    )


def d13_no_call(small: Small) -> None:
    small.write(WORKFLOW, "steps:\n  - run: make test\n  # - run: sh check-catalog-item.sh --scan\n")
    small.commit("a workflow without the scan")
    saw(
        small.look("D13"),
        Seen(
            Kind.FACT,
            "`.github/workflows/ci.yml`",
            ("neither these files nor the files they name call `check-catalog-item.sh` with `--scan`",),
            "This check looks no deeper, into a make target, a script of `package.json`, a path in a variable"
            " or a script of a script. Where nothing else calls the scan, two items under one number on two"
            " branches meet unseen in the merge.",
        ),
    )


def d13_calls_the_scan(small: Small) -> None:
    small.write(WORKFLOW, "steps:\n  - run: sh plugins/x/scripts/check-catalog-item.sh --scan\n")
    small.commit("a workflow with the scan")
    quiet(small.look("D13"))


def d13_calls_the_python_file(small: Small) -> None:
    small.write(WORKFLOW, "steps:\n  - run: python3 plugins/x/scripts/check-catalog-item.py --scan\n")
    small.commit("a workflow with the scan's Python file")
    quiet(small.look("D13"))


def d13_calls_it_by_a_script(small: Small) -> None:
    small.write(WORKFLOW, "steps:\n  - run: sh scripts/ci.sh\n")
    small.write("scripts/ci.sh", "sh x/check-catalog-item.sh --scan\n")
    small.commit("a workflow that runs a script that runs the scan")
    quiet(small.look("D13"))


CASES_D13 = (
    d13_no_ci,
    d13_no_call,
    d13_calls_the_scan,
    d13_calls_the_python_file,
    d13_calls_it_by_a_script,
)


# ---------------------------------------------------------------- D14 and D15: the width, the dial accepted


USED_UP = Seen(
    Kind.FACT,
    "the entry 'adr' of `const-catalogs.catalogs` in `constitution.yaml`",
    ("its highest number is adr-9, and width 1 writes up to 9",),
    "No number is left. A wider width renames every item and every link to one.",
)
NINETY = Seen(
    Kind.FACT,
    "the entry 'adr' of `const-catalogs.catalogs` in `constitution.yaml`",
    ("its highest number is adr-90, and width 2 writes up to 99",),
    "9 number(s) are left. A wider width renames every item and every link to one.",
)


def with_highest(small: Small, width: int, highest: int) -> None:
    """The catalog's only item is numbered `highest`."""
    small.dials(catalogs=[{**ADR, "width": width}])
    small.git("rm", "-q", FIRST, SECOND)
    stem = f"adr-{highest:0{width}d}-x"
    small.write(f"docs/adr/{stem}.md", document(stem))
    small.commit("one item")


def d14_width_used_up(small: Small) -> None:
    with_highest(small, 1, 9)
    looked = small.look("D14")
    saw(looked, USED_UP)
    same(looked.amount, "1 catalog(s), by the scan on the last commit")


def d14_ninety_of_ninety_nine(small: Small) -> None:
    with_highest(small, 2, 90)
    saw(small.look("D14"), NINETY)


def d14_room_left(small: Small, width: int, highest: int) -> None:
    with_highest(small, width, highest)
    quiet(small.look("D14"), "1 catalog(s), by the scan on the last commit")


def d14_highest_held_in_history(small: Small) -> None:
    """The item numbered 9 is gone from the tree, and the scan's count line still names it."""
    with_highest(small, 1, 9)
    small.git("rm", "-q", "docs/adr/adr-9-x.md")
    small.write("docs/adr/adr-1-y.md", document("adr-1-y"))
    small.commit("the item numbered 9 deleted")
    saw(small.look("D14"), USED_UP)


def d14_item_that_waits_for_a_commit(small: Small) -> None:
    """The scan runs on the last commit, so the item numbered 9 is not counted yet."""
    with_highest(small, 1, 8)
    small.write("docs/adr/adr-9-y.md", document("adr-9-y"))
    quiet(small.look("D14"), "1 catalog(s), by the scan on the last commit")


def d14_cannot_look(small: Small) -> None:
    small.dials(catalogs=[])
    idle(small.look("D14"), NO_CATALOG)
    small.dials(catalogs="all")
    stopped(small.look("D14"), REFUSED)


CASES_D14 = (
    d14_width_used_up,
    d14_ninety_of_ninety_nine,
    partial(d14_room_left, width=4, highest=2),
    partial(d14_room_left, width=2, highest=89),
    partial(d14_room_left, width=1, highest=8),
    d14_highest_held_in_history,
    d14_item_that_waits_for_a_commit,
    d14_cannot_look,
)


def d15_reads_past_other_settings(small: Small) -> None:
    """Another dial that the module refuses hides no entry."""
    small.dials(catalogs="all", accepted=["x"])
    same([thing.kind for thing in small.look("D15").seen], [Kind.FINDING])


CASES_D15 = (*accepting.of_the_check("D15"), d15_reads_past_other_settings)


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
    same([line.split("  ")[0] for line in lines if line[:1] == "D" and line[1:2].isdigit()], CHECKS)
    closing = "14 of 15 checks ran, 0 could not, 1 had nothing to look at. finding: 0, fact: 1, relay: 1"
    same(lines[-1], closing)


def entry_names_a_project(small: Small) -> None:
    """The project named in the call, not the folder the call stands in."""
    small.write(WORKFLOW, "steps:\n  - run: sh x/check-catalog-item.sh --scan\n")
    small.commit("a workflow with the scan")
    done = small.entry("--checks", str(small.root), "--scratch", str(small.scratch), cwd=small.home)
    same((done.code, done.stderr), (0, ""))
    closing = "14 of 15 checks ran, 0 could not, 1 had nothing to look at. finding: 0, fact: 0, relay: 1"
    same(done.stdout.splitlines()[-1], closing)


def entry_without_a_project(small: Small) -> None:
    nowhere = small.home / "nope"
    broken(
        small.entry("--checks", str(nowhere), "--scratch", str(small.scratch)),
        f"BROKEN: const-catalogs: the project at {nowhere} cannot be read: No such file or directory — fix:"
        " name a folder of a git repository that git can read there, or run it from inside one",
    )


def entry_misused(small: Small) -> None:
    unrequired = "no form is named, such as --checks"
    broken(small.entry(), f"BROKEN: misinvocation: {unrequired} — fix: {USAGE}")
    unknown = "unrecognized arguments: --scan"
    broken(small.entry("--checks", ".", "--scan"), f"BROKEN: misinvocation: {unknown} — fix: {USAGE}")


def entry_without_python_or_a_library(small: Small) -> None:
    python_with(small.home, f"PYTHONPATH='{SHARED}' exec '{sys.executable}' -S")  # no site-packages, no yaml
    broken(
        small.entry("--checks"),
        "BROKEN: const-catalogs needs PyYAML — fix: run: python3 -m pip install -r"
        f" '{PLUGIN}/requirements.txt' — until then the checks of this module's setup are not made",
    )
    bare = small.home / "bare"
    bare.mkdir()
    (bare / "dirname").symlink_to(shutil.which("dirname") or "/usr/bin/dirname")
    small.patch.setenv("PATH", str(bare))
    broken(
        small.entry("--checks"),
        "BROKEN: const-catalogs needs python3 — fix: install Python 3.12 or newer"
        " (https://www.python.org/downloads/)",
    )


def entry_without_the_shared_package(small: Small) -> None:
    python_with(
        small.home, f"exec '{sys.executable}' -S"
    )  # no site-packages, and the tree's package left out
    script = PLUGIN / "scripts" / "diagnose.sh"
    done = H.run_gate("", ("--checks",), command=[H.sh, str(script)], cwd=small.root, shared=False)
    broken(
        done,
        "BROKEN: const-catalogs needs the Python package constitution-layer-kit 2.16.0 or a later 2.x"
        f" release, and python3 cannot import it — fix: install it for python3 as {PLUGIN}/INSTALL.md says",
    )


CASES_ENTRY = (
    entry_checks,
    entry_names_a_project,
    entry_without_a_project,
    entry_misused,
    entry_without_python_or_a_library,
    entry_without_the_shared_package,
)


# ---------------------------------------------------------------- the items: the module's numbers below the
# shared ones are 88 to 100, so each item holds the cases of several checks


@item(
    88, "D1 and D2 relay the scan's own lines and the session-start line word for word, with what they mean"
)
def test_relayed(play: Callable[..., None]) -> None:
    play(*CASES_D1, *CASES_D2)


@item(
    89,
    "D3 and D4 tell a pattern of a territory that reaches nothing, and a negated one that takes out none or"
    " all",
)
def test_patterns(play: Callable[..., None]) -> None:
    play(*CASES_D3, *CASES_D4)


@item(
    90,
    "D5 to D7 tell another form most files carry, names of the form outside the territory, and a numbered"
    " folder no catalog lists",
)
def test_forms_and_folders(play: Callable[..., None]) -> None:
    play(*CASES_D5, *CASES_D6, *CASES_D7, *CASES_C_CHECKS)


@item(91, "D8 to D10 tell a README in a territory, items named by a date, and ignored files there")
def test_files_of_a_territory(play: Callable[..., None]) -> None:
    play(*CASES_D8, *CASES_D9, *CASES_D10)


@item(92, "D11 and D12 try a taken number on the hook before a write in a copy, and tell that it only warns")
def test_the_hook(play: Callable[..., None]) -> None:
    play(*CASES_D11, *CASES_D12)


@item(
    93,
    "D13 to D15 tell whether CI runs the scan, a width nearly used up, and an entry of `accepted` that"
    " accepts nothing",
)
def test_ci_width_accepted(play: Callable[..., None]) -> None:
    play(*CASES_D13, *CASES_D14, *CASES_D15)


@item(94, "the entry: a run of the checks ends with its three counts; a run that cannot be made, exit 1")
def test_entry(play: Callable[..., None]) -> None:
    play(*CASES_ENTRY)
