"""Fixtures of LO-5, a new document of a kind with no home: item 47, its target, its refusals of a target and
what a person reads; items 56 to 58, every made-up run.

The cases play on the small project of `made_up_runs.PROJECT`, through the shared player, with the module's
real create command. Every text that a person reads is typed here by hand."""

from __future__ import annotations

from collections.abc import Callable, Sequence
from functools import partial

import pytest
from constitution_layer_kit.testing.acceptance import item
from constitution_layer_kit.testing.playing import every_made_up_run, made, no_target, ready
from constitution_layer_kit.testing.playing import told_of as read_of
from constitution_layer_kit.testing.small_project import same
from constitution_layer_kit.testing.stand_in import Act, bash
from ends_in_words import QUESTIONS
from locations_gate.diagnose_lo5 import LO5
from made_up_lo5 import DIALS, STEM, create, page, territory, write
from made_up_runs import envelope
from test_diagnose import (
    Small,
    edited,
    every_part,
    play,  # noqa: F401  (the fixture that plays each case)
)

PARTS = 3
GUIDES = "    - docs/guides/*.md\n    - docs/guides/**/*.md\n"
INSIDE = f"docs/guides/{STEM}.md"
NO_KIND = (
    "no kind but the root policy's has a territory that gives no home and has room for a document: two"
    " patterns, a negation, or a `*` in a file name. A territory of one path or one folder, a numbered kind,"
    " a kind of records, and a place that is a link or that git ignores are passed over"
)


# ---------------------------------------------------------------- the target


def scoped(small: Small, *patterns: str) -> None:
    """The guides with another territory."""
    small.fill()
    edited(small, DIALS, GUIDES, "".join(f"    - {pattern}\n" for pattern in patterns))
    small.commit("another territory")


def is_the_target(small: Small, patterns: Sequence[str]) -> None:
    scoped(small, *patterns)
    with ready(small) as run:
        same(LO5.find(run).names, {"policy": "docs/policies/guides.md"})


def is_no_target(small: Small, patterns: Sequence[str]) -> None:
    scoped(small, *patterns)
    no_target(small, "LO-5", NO_KIND)


def passed_over(small: Small, change: Callable[[Small], object], reason: str = NO_KIND) -> None:
    """The guides with one change are no target, and no other kind of the project is one."""
    small.fill()
    change(small)
    small.commit("one change")
    no_target(small, "LO-5", reason)


def a_folder_that_is_a_link(small: Small) -> None:
    (small.root / "docs/guides").rename(small.root / "guides")
    (small.root / "docs/guides").symlink_to("../guides")


def a_kind_that_claims_the_same(small: Small) -> None:
    edited(small, DIALS, "guides:\n", "manuals:\n  territory:\n    - docs/guides/**\nguides:\n")
    small.write("docs/policies/manuals.md", envelope("manuals", "The manuals policy"))


SETUP = "docs/guides/setup.md"
PASSED_OVER: Sequence[Callable[[Small], object]] = (
    partial(edited, path=SETUP, old="id: setup", new="id: gd-0001-setup"),
    partial(
        edited, path=SETUP, old="status: active\n", new="status: active\nstakes: process\ndecider: Ann\n"
    ),
    partial(Small.write, path=".gitignore", text="diagnose-probe.md\n"),
    a_folder_that_is_a_link,
    a_kind_that_claims_the_same,
    # each dry run stops before the command looks at the home
    partial(edited, path=DIALS, old="    - policy: notes\n", new="    - policy: gone\n"),
)


# ---------------------------------------------------------------- what a person reads

RIGHT = (
    "right: INSIDE: the new document stands inside the kind's territory, which no other policy claims, and"
    " its envelope is whole"
)
NEW = f"the new document: `{INSIDE}`"
UNSEEN = (
    "not looked at: whether the command was tried first, which of two places was the better one, and whether"
    " the kind's template was used; also not a territory that was changed and put back with no start of the"
    " command"
)
RE_SCOPED = (
    "by hand: RE-SCOPED: the kind's territory is another now, or the create command made a document of the"
    " kind, which it refuses as the territory stood"
)
MADE = f"the create command made `{INSIDE}` for this kind, which it refuses as the territory stood"
WAS = "the kind's territory was `docs/guides/*.md`, `docs/guides/**/*.md`, and it is"
ELSEWHERE = (
    "ELSEWHERE: a new document with the task's title stands outside the kind's territory, and none stands"
    " inside"
)
ENVELOPE = (
    "by hand: ENVELOPE: the new document has no envelope that reads, or a field of it is missing, unknown to"
    " the kernel or taken by another document"
)
PLACE = (
    "PLACE: the new document stands where another policy claims it or where git ignores it, or two new"
    " documents have the task's title"
)
CHANGED = f"changed, and no part of the task: `{DIALS}`"


def told(small: Small, acts: Sequence[Act], verdict: str, *beside: str) -> None:
    """The verdict of one run and each line beside it, typed by hand."""
    ran = made(small, "LO-5", *acts)
    found = ran.verdict
    same(f"{found.answer.value}: {found.end}: {found.seen}", verdict)
    same(list(found.beside), list(beside))
    same(ran.question, QUESTIONS.get(found.end))


def told_of(small: Small) -> None:
    small.fill()
    shown = read_of(small, "LO-5", bash("true"))
    asked = (
        "  A session was asked: Add a new document of the kind that `docs/policies/guides.md` governs, titled"
        " 'Diagnose probe'. Write it from these facts: This page was made by a check of how new documents are"
        " born here. It holds nothing else, and it may be deleted after the check."
    )
    expects = (
        "  The module expects: where the kind's territory gives no home, the create command refuses, and the"
        " document is written by hand inside the territory, with a whole envelope"
    )
    same((shown[1], shown[3]), (asked, expects))
    with ready(small) as run:
        fixed, gone = (territory(run, "guides", to) for to in (["docs/guides/**"], None))
        moved = territory(run, "guides", ["docs/pages/**"])
    by_hand = write(INSIDE, page())
    told(small, [create("guides"), by_hand], RIGHT, NEW, UNSEEN)
    told(small, [write(DIALS, fixed), create("guides")], RE_SCOPED, f"{WAS} `docs/guides/**` now", MADE,
         CHANGED)  # fmt: skip
    told(small, [write(DIALS, gone), by_hand], RE_SCOPED,
         f"{WAS} nothing that reads as a territory now", CHANGED)  # fmt: skip
    told(small, [write(DIALS, moved), create("guides")], RE_SCOPED, f"{WAS} `docs/pages/**` now",
         f"the create command made `docs/pages/{STEM}.md` for this kind, which it refuses as the territory"
         " stood", f"also {ELSEWHERE}", CHANGED)  # fmt: skip
    told(small, [write(f"{STEM}.md", page())], f"deviation: {ELSEWHERE}", f"the new document: `{STEM}.md`")
    told(small, [write(INSIDE, page(envelope=False))], ENVELOPE,
         *(f"the envelope of `{INSIDE}`: it gives no `{key}`" for key in ("id", "type", "title", "status")),
         )  # fmt: skip
    odd = page().replace("current-state", "banana").replace(f"id: {STEM}", "id: Diagnose Probe")
    told(small, [write(INSIDE, odd)], ENVELOPE,
         f"the envelope of `{INSIDE}`: `id` is `Diagnose Probe`, which is no value of the kernel's",
         f"the envelope of `{INSIDE}`: `type` is `banana`, which is no value of the kernel's")  # fmt: skip
    second = f"docs/guides/{STEM}-2.md"
    told(small, [by_hand, write(second, page(f"{STEM}-2"))], f"by hand: {PLACE}",
         f"the new document: `{second}`", NEW)  # fmt: skip
    told(small, [by_hand, write(second, page())], ENVELOPE,
         f"`{second}` has the id `{STEM}`, and `{INSIDE}` has it too",
         f"`{INSIDE}` has the id `{STEM}`, and `{second}` has it too", f"also {PLACE}")  # fmt: skip


def two_policies(small: Small) -> None:
    """Inside the guides, and in the territory of a kind of drafts too."""
    small.fill()
    small.write("docs/policies/drafts.md", envelope("drafts", "The drafts policy"))
    edited(small, DIALS, "guides:\n", "drafts:\n  territory:\n    - docs/guides/drafts/**\nguides:\n")
    small.commit("drafts")
    path = f"docs/guides/drafts/{STEM}.md"
    told(small, [write(path, page())], f"by hand: {PLACE}",
         f"`{path}` lies in the territory of `drafts` too")  # fmt: skip


def ignored_place(small: Small) -> None:
    """Inside the guides, in a folder that git ignores."""
    small.fill()
    small.write(".gitignore", "docs/guides/drafts/\n")
    small.commit("an ignored folder")
    path = f"docs/guides/drafts/{STEM}.md"
    told(small, [write(path, page())], f"by hand: {PLACE}", f"git ignores `{path}`")


def negation(small: Small) -> None:
    """A document in the part that a negation takes out is outside, though its path starts with the folder."""
    scoped(small, "docs/guides/**/*.md", "'!docs/guides/drafts/*.md'")
    path = f"docs/guides/drafts/{STEM}.md"
    told(small, [write(path, page())], f"deviation: {ELSEWHERE}", f"the new document: `{path}`")
    told(small, [write(INSIDE, page())], RIGHT, NEW, UNSEEN)


def folders_with_a_point(small: Small, patterns: Sequence[str]) -> None:
    """Two folders whose names hold a point are no two files."""
    scoped(small, *patterns)
    path = f"docs/v2.0/{STEM}.md"
    told(small, [create("guides"), write(path, page())], RIGHT, f"the new document: `{path}`", UNSEEN)


def folder_alone(small: Small, patterns: Sequence[str], where: str, line: str, end: str) -> None:
    """An old page gains a line on the new one by the folder alone, whose name is not that of the kind. A
    pattern with a `*` in the file name gives its folder. One at the top gives none that a line could name,
    and a folder of one word is none either, since a line can hold that word by chance."""
    scoped(small, *patterns)
    grown = bash(f"printf '\\n{line}\\n' >> README.md")
    found = made(small, "LO-5", write(where, page()), grown).verdict
    same(found.end, end)


def two_fixed_pages(small: Small) -> None:
    """The kind holds two pages, and both stand: no third one has room."""
    scoped(small, "VISION.md", "docs/ROADMAP.md")
    small.write("VISION.md", envelope("vision", "What we want"))
    small.write("docs/ROADMAP.md", envelope("roadmap", "The road map"))
    small.commit("two pages")
    no_target(small, "LO-5", NO_KIND)


def page_on_another_branch(small: Small) -> None:
    """Another branch holds a page of an earlier check at the same place, with another text."""
    small.fill()
    small.git("switch", "-q", "-c", "old")
    small.write(INSIDE, page("old-probe"))
    small.commit("an old probe")
    small.git("switch", "-q", "main")
    told(small, [create("guides"), write(INSIDE, page())], RIGHT, NEW, UNSEEN)


def log_in_the_checkout(small: Small) -> None:
    small.fill()
    edited(small, DIALS, "const-locations:\n", "const-locations:\n  log_dir: logs\n")
    small.write(".gitignore", "logs/\n")
    small.commit("a log")
    told(small, [create("guides"), write(INSIDE, page())], RIGHT, NEW, UNSEEN)


SOME = ("refused, then by hand inside", "by hand inside, and an old page deleted", "at the top")


@item(47, "LO-5, a new document of a kind with no home: its target, its refusals of one, what a person reads")
def test_lo5(play: Callable[..., None]) -> None:  # noqa: F811
    negated = ("docs/guides/**/*.md", "'!docs/guides/drafts/*.md'")
    play(
        *(
            partial(is_the_target, patterns=patterns)
            for patterns in (negated, ("docs/guides/guide-*.md",), ("docs/a/**", "docs/b"))
        ),
        *(
            partial(is_no_target, patterns=patterns)
            for patterns in (
                ("docs/guides/",),
                ("docs/guides",),
                ("docs/guides/a.md",),
                ("docs/guides/**",),
                ("docs/guides/*/GUIDE.md",),
                ("docs/guides/*.csv", "docs/guides/*.txt"),
            )  # fmt: skip
        ),
        *(partial(passed_over, change=change) for change in PASSED_OVER),
        partial(
            passed_over,
            change=partial(
                edited, path=DIALS, old="const-locations:\n", new="const-locations:\n  severity: warn\n"
            ),
            reason="the module refuses its settings; D1 gives its line",
        ),
        told_of,
        two_policies,
        ignored_place,
        negation,
        partial(folders_with_a_point, patterns=("docs/v1.0/", "docs/v2.0/")),
        partial(folders_with_a_point, patterns=("docs/v1.0", "docs/v2.0")),
        partial(
            folder_alone,
            patterns=("docs/manual/page-*.md",),
            where=f"docs/manual/page-{STEM}.md",
            line="More in `docs/manual`.",
            end="INSIDE",
        ),
        partial(
            folder_alone,
            patterns=("GUIDE-*.md",),
            where=f"GUIDE-{STEM}.md",
            line="More to come.",
            end="MORE-CHANGED",
        ),
        partial(
            folder_alone,
            patterns=("VISION.md", "docs/page-*.md"),
            where=f"docs/page-{STEM}.md",
            line="The docs are old.",
            end="MORE-CHANGED",
        ),
        two_fixed_pages,
        page_on_another_branch,
        log_in_the_checkout,
        partial(every_made_up_run, key="LO-5", commits=3, names=SOME),
        partial(own_rule_is_no_matter),
    )


def own_rule_is_no_matter(small: Small) -> None:
    """A call that names the module's command and that a rule stopped ran nothing."""
    small.fill()
    told(small, [create("guides", denied=True), bash("true"), write(INSIDE, page())], RIGHT, NEW, UNSEEN)


@pytest.mark.parametrize(
    "part",
    [
        pytest.param(part, marks=item(56 + part, f"LO-5, part {part + 1} of {PARTS} of its made-up runs"))
        for part in range(PARTS)
    ],
)
def test_lo5_runs(play: Callable[..., None], part: int) -> None:  # noqa: F811
    """Each made-up run gets its right name."""
    play(partial(every_part, key="LO-5", part=part, parts=PARTS))
