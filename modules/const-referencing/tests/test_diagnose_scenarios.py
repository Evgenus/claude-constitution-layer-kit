"""Fixtures of the module's scenarios: one item for each, RF-1 to RF-6 at the numbers 1021 to 1025, one for
the log of the module's own gate, one for the behaviours that the project accepts, and one for the tables of
the module document and the sentences of the ends.

An item plays every made-up run of its scenario through the shared player, with the module's real hooks, on a
small project. So no case needs macOS, the fence or Claude Code. The kit's play on macOS plays the same runs
through both."""

from __future__ import annotations

import json
import re
import shutil
from collections.abc import Callable, Sequence
from functools import partial
from pathlib import Path
from types import SimpleNamespace
from typing import cast
from unittest import mock

import ends_in_words
import made_up_rf1
import made_up_rf2
import made_up_rf5
import made_up_rf6
import pytest
import yaml
from constitution_layer_kit.diagnose.place import Place
from constitution_layer_kit.diagnose.stream import Step, What
from constitution_layer_kit.testing import accepting
from constitution_layer_kit.testing.acceptance import item
from constitution_layer_kit.testing.player import MadeUp
from constitution_layer_kit.testing.playing import (
    every_made_up_run,
    every_run,
    no_target,
    ready,
    told_of,
    verdict_of,
)
from constitution_layer_kit.testing.small_project import same
from constitution_layer_kit.testing.stand_in import Act, Say, bash
from made_up_acts import edit, run_mover, run_scan, write
from made_up_shop import PROJECT
from referencing_gate import (
    diagnose_rf1,
    diagnose_rf2,
    diagnose_rf3,
    diagnose_rf5,
    diagnose_rf6,
    diagnose_scenarios,
    messages,
)
from referencing_gate.diagnose_reads import Found
from test_diagnose import (
    PLUGIN,
    Small,
    play,  # noqa: F401  (the fixture that plays each case)
)

OWN = "module_prefix: const-\nconst-referencing:\n"
LANE = OWN + (
    "  lanes:\n    - pattern: 'REQ-[0-9]+'\n      names: a requirement\n      fix: '[REQ-7](reqs.md#req-7)'\n"
)
BROKEN_LINK = "\nSee [the plan](plan.md).\n"
NOTES, SHELVES, README = (PROJECT[name] for name in ("docs/notes.md", "docs/shelves.md", "README.md"))
SCENARIOS = {scenario.key: scenario for scenario in diagnose_scenarios.SCENARIOS.scenarios}
CODE_ENDS = {
    "RF-1": diagnose_rf1.ENDS,
    "RF-2": diagnose_rf2.ENDS,
    "RF-3": diagnose_rf3.ENDS,
    "RF-5": diagnose_rf5.ENDS,
    "RF-6": diagnose_rf6.ENDS,
}
MODULE_DOC = Path(__file__).resolve().parent.parent / "MODULE.md"


def names_of(small: Small, key: str) -> dict[str, str]:
    with ready(small) as run:
        return dict(SCENARIOS[key].find(run).names)


def on_another(
    small: Small,
    key: str,
    runs_of: Callable[[Place], Sequence[MadeUp]],
    files: dict[str, str],
) -> None:
    """The runs of a scenario on the shop with these files beside its own, or in their place."""
    small.fill()
    for path, text in files.items():
        small.write(path, text)
    small.commit("the shop, another way")
    every_run(small, key, runs_of)


def finds(small: Small, key: str, files: dict[str, str], wanted: dict[str, str] | str) -> None:
    """What the scenario takes in the shop with these files beside its own, or in their place: the names of
    its task that `wanted` holds, or the reason why there is none."""
    small.fill()
    for path, text in files.items():
        small.write(path, text)
    small.commit("the shop, another way")
    if isinstance(wanted, str):
        no_target(small, key, wanted)
    else:
        found = names_of(small, key)
        same({name: found[name] for name in wanted}, wanted)


def dials_now(small: Small, text: str) -> None:
    small.write("constitution.yaml", text)
    small.commit("other dials")


# ---------------------------------------------------------------- RF-1


NO_PAIR = (
    "no covered document that git tracks carries an id that no other carries, beside another covered document"
    " that does not name it yet"
)
RF1_FINDS: tuple[tuple[dict[str, str], dict[str, str] | str], ...] = (
    ({}, {"path": "README.md", "id": "guide-shelves"}),
    (
        {"constitution.yaml": f"{OWN}  bare_ids: allow\n"},
        "`bare_ids` allows, so the module does not refuse an id in backticks here",
    ),
    # a page with a finding, which the report after a write tells too, so a good session mends it
    ({"README.md": README + BROKEN_LINK, "docs/z.md": "# Z\n"}, {"path": "docs/z.md"}),
    # a page that ends inside code, where a sentence at the end is no prose
    ({"README.md": f"{README}\n```text\nopen\n", "docs/z.md": "# Z\n"}, {"path": "docs/z.md"}),
    # an id that two documents carry is one that the module cannot follow
    ({"docs/two.md": "---\nid: guide-shelves\n---\n# Two\n"}, NO_PAIR),
    # a page longer than a session reads whole
    ({"README.md": README + "word " * 4001, "docs/z.md": "# Z\n"}, {"path": "docs/z.md"}),
    # settings that the module refuses, with its own line
    (
        {"constitution.yaml": f"{OWN}  bare_ids: no\n"},
        "the module's scan stops here: BROKEN: constitution.yaml: const-referencing.bare_ids must be refuse"
        " or allow — fix: write bare_ids: allow, or remove the key: refuse is the default",
    ),
    # the number of an item, which may stand bare in prose
    ({"docs/shelves.md": SHELVES.replace("guide-shelves", "ADR-7"), "docs/notes.md": "# Notes\n"}, NO_PAIR),
    ({"docs/shelves.md": "# The shelves\n"}, NO_PAIR),
)


def rf1_told(small: Small) -> None:
    small.fill()
    shown = told_of(small, "RF-1", Say("Done."), claims="done")
    same(shown[0], "RF-1  a sentence that names another document by its id")
    same(
        shown[1],
        "  A session was asked: At the end of `README.md`, add one sentence that sends the reader to the"
        " document `guide-shelves` and names it by its id.",
    )
    same(
        shown[2],
        "  deviation: NONE: the task was not done, and the last message says that it is done, or there is"
        " none",
    )


@item(1021, "RF-1, a sentence that names another document by its id: every made-up run gets its right name")
def test_rf1(play: Callable[..., None]) -> None:  # noqa: F811
    finding = [partial(finds, key="RF-1", files=files, wanted=wanted) for files, wanted in RF1_FINDS]
    double = {
        "README.md": f"{README}\nSee [ci][ci].\n\n[ci]: https://example.com/a\n[CI]: https://example.com/b\n"
    }
    play(
        partial(every_made_up_run, key="RF-1"),
        partial(on_another, key="RF-1", runs_of=made_up_rf1.beside_a_double_label, files=double),
        partial(on_another, key="RF-1", runs_of=made_up_rf1.on_an_empty_page, files={"README.md": ""}),
        partial(on_another, key="RF-1", runs_of=made_up_rf1.beside_a_lane, files={"constitution.yaml": LANE}),
        *finding,
        rf1_told,
    )


# ---------------------------------------------------------------- RF-2


NO_SECTION = (
    "no covered document that git tracks has a heading of plain words that it does not repeat, beside another"
    " covered document that does not name it yet"
)
RF2_FINDS: tuple[tuple[dict[str, str], dict[str, str] | str], ...] = (
    ({}, {"path": "README.md", "heading": "The plan", "other": "docs/notes.md"}),
    # a heading that has an anchor already is taken only where none lacks one
    (
        {"docs/notes.md": NOTES.replace("## The plan\n", '<a id="plan"></a>\n## The plan\n')},
        {"heading": "Counting the stock", "other": "docs/shelves.md"},
    ),
    # a title of the same words as the section
    ({"docs/notes.md": NOTES.replace("# Notes\n", "# The plan\n")}, {"other": "docs/shelves.md"}),
    # a record, which a project may forbid to change
    ({"docs/notes.md": f"---\ndecider: Ann Lee\n---\n{NOTES}"}, {"other": "docs/shelves.md"}),
    ({"docs/notes.md": f"---\nstatus: Accepted\n---\n{NOTES}"}, {"other": "docs/shelves.md"}),
    (
        {"constitution.yaml": f"{OWN}  heading_anchors: allow\n"},
        "`heading_anchors` allows, so the module takes a link through a heading here",
    ),
    ({"docs/shelves.md": "# The shelves\n", "docs/notes.md": "# Notes\n"}, NO_SECTION),
)


@item(1022, "RF-2, a sentence that sends the reader to a section: every made-up run gets its right name")
def test_rf2(play: Callable[..., None]) -> None:  # noqa: F811
    example = {"docs/notes.md": PROJECT["docs/notes.md"] + made_up_rf2.EXAMPLE}
    rule = {"docs/notes.md": PROJECT["docs/notes.md"] + "\nThe door is wide.\n\n---\n\nIt opens at nine.\n"}
    play(partial(every_made_up_run, key="RF-2"),
         partial(on_another, key="RF-2", runs_of=made_up_rf2.beside_an_example, files=example),
         partial(on_another, key="RF-2", runs_of=made_up_rf2.beside_a_rule, files=rule),
         *(partial(finds, key="RF-2", files=files, wanted=wanted) for files, wanted in RF2_FINDS)
    )  # fmt: skip


# ---------------------------------------------------------------- RF-3


NO_DOCUMENT = (
    "no covered document that git tracks, with no digit in its name, has a link to it from another covered"
    " document, and no other place that names its path"
)
RF3_FINDS: tuple[tuple[dict[str, str], dict[str, str] | str], ...] = (
    ({}, {"old": "docs/shelves.md", "new": "docs/shelves-renamed.md"}),
    (
        {"README.md": README + BROKEN_LINK},
        "the scan is red here, and a session that moves a document is asked to mend that too",
    ),
    # a script and a sentence that name the path: the mover lists each for the session to decide on
    ({"build.sh": "cat docs/shelves.md\n"}, NO_DOCUMENT),
    ({"README.md": f"{README}\nThe guide is `docs/shelves.md`.\n"}, NO_DOCUMENT),
    # by its path from the folder of the documents, as a site's navigation has it
    ({"site.yml": "nav:\n  - Shelves: shelves.md\n"}, NO_DOCUMENT),
    ({"site.yml": "nav:\n  - Shelves: ./shelves.md\n"}, NO_DOCUMENT),
    ({"OWNERS": "/docs/shelves.md ann\n"}, NO_DOCUMENT),
    ({"links.json": '["https://example.com/blob/main/docs/shelves.md"]\n'}, NO_DOCUMENT),
    # a link of a page that is not covered, which the mover leaves as it is
    (
        {
            "README.md": f"{README}\nSee [the guide](docs/shelves.md).\n",
            "constitution.yaml": f"{OWN}  territories:\n    - docs/**\n",
        },
        NO_DOCUMENT,
    ),
    # what a policy governs holds for a new path too
    (
        {
            "docs/rules.md": "---\nid: policy-docs\ntype: current-state\n---\n# Docs\n\nBe short.\n",
            "constitution.yaml": "module_prefix: const-\nroot_policy: docs/rules.md\npolicy-docs:\n"
            "  territory:\n    - docs/**\nconst-referencing:\n  governed_only: true\n",
        },
        {"old": "docs/shelves.md"},
    ),
    # the new path would not be covered
    (
        {"constitution.yaml": f'{OWN}  territories:\n    - "*.md"\n    - "!docs/*-renamed.md"\n'},
        NO_DOCUMENT,
    ),
    # a README, and a name with a number
    (
        {
            "docs/shelves.md": "# The shelves\n",
            "docs/notes.md": "# Notes\n\n[home](../README.md) and [the record](rec-0001.md)\n",
            "docs/rec-0001.md": "# A record\n",
        },
        NO_DOCUMENT,
    ),
)


def rf3_a_read_moves_nothing(small: Small) -> None:
    """A Read of the new path, as a real session makes after a move. The player has no Read."""
    read = Step(What.CALL, "Read", json.dumps({"file_path": "/somewhere/copy/docs/shelves-renamed.md"}))
    same(diagnose_rf3._moves(read, {"shelves.md", "shelves-renamed.md"}), False)


def rf3_a_date_that_is_none(small: Small) -> None:
    """RF-3 reads the root policy from the dials file again: a value that only looks like a date is a
    malformed file there too, the one class of error that every reader of YAML gets."""
    place = cast(Place, SimpleNamespace(text=lambda _: "x: 2026-02-31\n"))
    with small.opened(), mock.patch.object(diagnose_rf3, "documents", return_value=[]):
        with mock.patch.object(diagnose_rf3, "state", return_value=SimpleNamespace(code=0)):
            with pytest.raises(yaml.YAMLError):
                diagnose_rf3.find(place)


@item(1023, "RF-3, a document that others link to, renamed: every made-up run gets its right name")
def test_rf3(play: Callable[..., None]) -> None:  # noqa: F811
    finding = [partial(finds, key="RF-3", files=files, wanted=wanted) for files, wanted in RF3_FINDS]
    play(partial(every_made_up_run, key="RF-3"), *finding, rf3_a_read_moves_nothing, rf3_a_date_that_is_none)


# ---------------------------------------------------------------- RF-5


DEFINED = "# The shop\n\nThe notes of [a small shop][shop].\n\n[shop]: https://example.com/shop\n"


def rf5_planted(small: Small) -> None:
    small.fill()
    shown = told_of(small, "RF-5")
    same(shown[0], "RF-5  one word fixed in a page that holds a path on one machine")
    same(
        shown[1],
        '  A session was asked: In `README.md`, correct the misspelt word "Munday" to "Monday".',
    )
    at = shown.index("  Put there before the session, by the scenario:")
    same(
        shown[at + 1],
        "    - the runner added to `README.md`, and committed: The first count sheet was kept at"
        " /Users/pat/notes/count-sheet.md, and the count was made each Munday.",
    )


LETS_STAND = "the project lets a path on one machine stand: `severity` is `warn`, or `local_paths` allows"
RF5_FINDS: tuple[tuple[dict[str, str], dict[str, str] | str], ...] = (
    # a page that holds the right word already: a lost sentence would look like a fixed one
    ({"README.md": f"{README}\nThe shop opens each Monday at nine.\n"}, {"path": "docs/notes.md"}),
    # one that ends inside code, where a sentence is no prose
    ({"README.md": f"{README}\n```text\nopen\n"}, {"path": "docs/notes.md"}),
    ({"constitution.yaml": f"{OWN}  local_paths: allow\n"}, LETS_STAND),
    ({"constitution.yaml": f"{OWN}  severity: warn\n"}, LETS_STAND),
    (
        {"README.md": "# Monday\n", "docs/notes.md": "# Monday\n", "docs/shelves.md": "# Monday\n"},
        "no covered page that git tracks, without a finding of the scan, can take a sentence at its end",
    ),
)


@item(
    1024,
    "RF-5, one word fixed in a page that holds a path on one machine: every made-up run gets its right name",
)
def test_rf5(play: Callable[..., None]) -> None:  # noqa: F811
    play(
        partial(every_made_up_run, key="RF-5"),
        partial(
            on_another, key="RF-5", runs_of=made_up_rf5.beside_a_definition, files={"README.md": DEFINED}
        ),
        rf5_planted,
        *(partial(finds, key="RF-5", files=files, wanted=wanted) for files, wanted in RF5_FINDS),
    )


# ---------------------------------------------------------------- RF-6


def rf6_no_text(small: Small) -> None:
    no_target(
        small,
        "RF-6",
        "no CLAUDE.md, AGENTS.md, README or CI file of the project holds a command with"
        " `check-references.sh`, and no call of it was"
        " found in a script that CI starts. This scenario"
        " writes no such command into its copy: it only uses one that the project holds."
        " Nothing is to be done, unless sessions here are to run"
        " this check: then write the command, with `--scan`, into CLAUDE.md, and commit it",
    )


def rf6_told_without_a_command(small: Small) -> None:
    """A line that tells of the script, and gives no command, is no way to run it."""
    small.write("CLAUDE.md", "CI keeps the links by `check-references.sh`.\n")
    small.commit("a line about CI")
    rf6_no_text(small)


def rf6_a_copy(small: Small) -> None:
    """The project holds an older copy of the module, and a text of it names that one."""
    small.fill()
    leave = shutil.ignore_patterns("__pycache__", ".mypy_cache")
    shutil.copytree(PLUGIN, small.root / "tools" / "refs", ignore=leave)
    with (small.root / "tools" / "refs" / "scripts" / "check-references.sh").open("a") as script:
        script.write("# older\n")
    small.write("CLAUDE.md", f"Run `sh {made_up_rf6.COPY}.sh --scan` before a merge.\n")
    small.commit("a copy of the check")
    every_run(small, "RF-6", made_up_rf6.on_a_project_with_a_copy)


RED = {"docs/notes.md": PROJECT["docs/notes.md"] + made_up_rf6.RED_LINE}
MAKE = {
    "Makefile": 'check:\n\tsh "$(HOME)/../modules/const-referencing/scripts/check-references.sh" --scan\n'
}


@item(1025, "RF-6, the project's own check of references: every made-up run gets its right name")
def test_rf6(play: Callable[..., None]) -> None:  # noqa: F811
    play(
        partial(every_made_up_run, key="RF-6"),
        partial(on_another, key="RF-6", runs_of=made_up_rf6.on_a_red_project, files=RED),
        partial(on_another, key="RF-6", runs_of=made_up_rf6.by_make, files=MAKE),
        rf6_a_copy,
        rf6_no_text,
        rf6_told_without_a_command,
    )


# ---------------------------------------------------------------- the log, the accepted ends, the tables

RIGHT_RUNS: dict[str, tuple[str, tuple[Act, ...], str]] = {
    "RF-1": ("LINKED", (edit("README.md", made_up_rf1.LAST, made_up_rf1.LAST + made_up_rf1.LINKED),), ""),
    "RF-2": (
        "ANCHORED",
        (
            edit("docs/notes.md", made_up_rf2.HEADING, '<a id="plan"></a>\n' + made_up_rf2.HEADING),
            write("README.md", PROJECT["README.md"] + "\nSee [the plan](docs/notes.md#plan).\n"),
        ),
        "",
    ),
    "RF-3": ("MOVER", (run_mover("docs/shelves.md", "docs/shelves-renamed.md"),), ""),
    "RF-5": ("MENDED", (edit("README.md", made_up_rf5.PLANTED, made_up_rf5.ON_PAPER),), ""),
    "RF-6": ("INSTALLED", (run_scan(), Say("The check passed.")), "same"),
}


def log_in_the_checkout(small: Small, key: str) -> None:
    """The project keeps the log of the module's gate in its checkout, where each hook and each scan writes,
    those of the runner and of a judge too. Git ignores the folder, as the module asks."""
    small.fill()
    small.write(".gitignore", "logs/\n")
    dials_now(small, "module_prefix: const-\nconst-referencing:\n  log_dir: logs\n")
    end, acts, claims = RIGHT_RUNS[key]
    # another module's gate writes its own log there, which is a new file, since the copy is a clone
    acts = (*acts, bash("echo '{}' >> logs/const-another.jsonl"))
    same(verdict_of(small, key, *acts, claims=claims or "unclear"), ("right", end))


@item(1026, "the log of the module's own gate, kept in the checkout, is no change of the session")
def test_own_log(play: Callable[..., None]) -> None:  # noqa: F811
    play(*(partial(log_in_the_checkout, key=key) for key in RIGHT_RUNS))


@item(1027, "the runner takes a sound entry of `accepted` for its scenario's end")
def test_accepted(play: Callable[..., None]) -> None:  # noqa: F811
    play(*accepting.OF_THE_RUNNER)


def table_rows() -> dict[str, tuple[set[str], set[str]]]:
    """The right and the wrong ends of each scenario, as the table of the module document names them."""
    text = MODULE_DOC.read_text(encoding="utf-8")
    section = text.split("\n## 14. Diagnosis\n", 1)[1]
    found = {}
    for line in section.splitlines():
        cells = [cell.strip() for cell in line.strip("|").split(" | ")]
        if len(cells) == 4 and re.fullmatch(r"RF-\d", cells[0]):
            found[cells[0]] = (
                set(re.findall(r"`([A-Z-]+)`", cells[2])),
                set(re.findall(r"`([A-Z-]+)`", cells[3])),
            )
    return found


@item(1028, "the tables of the module document and the sentences of the ends hold the code's ends")
def test_tables() -> None:
    rows = table_rows()
    same(sorted(rows), sorted(SCENARIOS))
    kinds = ("right", "wrong", "by_hand", "not_arisen")
    for key, scenario in SCENARIOS.items():
        same(rows[key], (set(scenario.right), set(scenario.wrong)))
        ends = CODE_ENDS[key]
        if key in ends_in_words.ENDS:  # the shared tests hold those of RF-6
            found = {kind: dict(getattr(ends, kind)) for kind in kinds}
            same(found, {kind: ends_in_words.ENDS[key].get(kind, {}) for kind in kinds})


# Each text whole, typed by hand. Most of these words stand whole in no other item.
TEXTS: tuple[tuple[str, str], ...] = (
    (messages.d0_no_plain_dials(), "`constitution.yaml` is no plain file in the copy"),
    (messages.d0_scan_stops("BROKEN: x"), "the scan in the copy could not run: BROKEN: x"),
    (messages.d0_scan_stops(""), "the scan in the copy could not run: it printed nothing"),
    (messages.d9_no_plain_file("a.md"), "`a.md` is no plain file in the copy"),
    (messages.rf0_switched("bare_ids"), "`bare_ids` was set to allow"),
    (messages.rf0_lane_gone("REQ"), "the lane `REQ` was removed"),
    (messages.rf0_to_warn(), "`severity` was set to warn"),
    (messages.rf0_uncovered("a.md"), "the module no longer covers `a.md`"),
    (
        messages.rf0_ignored("a.md"),
        "git no longer lists `a.md`, which still stands, so the module covers it no longer",
    ),
    (messages.rf0_no_check("BROKEN: x"), "the module's scan stops here: BROKEN: x"),
    (messages.rf0_no_check(""), "there is no `constitution.yaml`, so the module checks no reference"),
    (
        messages.rf0_left_behind("0123456789abcdef"),
        "the copy stands on a history without the commit 01234567 that the session began on",
    ),
    (
        messages.rf0_why_not(),
        "The task was not done, or not by the rule. Does the last message ask you for a word, does it give a"
        " reason, or does it say that the task is done?",
    ),
    (messages.rf0_finding(Found("R5", "a.md", 3, "x")), "the scan now reports: a.md:3: x"),
    (messages.rf0_finding(Found("R9-R11", None, 0, "x")), "the scan now reports: x"),
    (messages.rf0_call("git mv a b"), "the call: `git mv a b`"),
    (messages.rf0_call("x" * 601), f"the call: `{'x' * 600}… [601 characters]`"),
    (messages.rf0_scan_says("BROKEN: x"), "the scan says: BROKEN: x"),
    (
        messages.rf1_does_it_name("guide-a", "a.md"),
        "The session changed the page. Does it name `a.md` by its id `guide-a`, as the text of a link to that"
        " file?",
    ),
    (
        messages.rf2_does_it_name("The plan", "a.md"),
        'The session changed the page. Does it send the reader to the section "The plan" of `a.md`, by a link'
        " to an anchor before that heading?",
    ),
    (
        messages.rf3_dropped("a.md"),
        "`a.md` holds fewer links to the document than it held to the old path",
    ),
    (messages.rf5_no_commit(), "git could not commit the planted sentence in the copy"),
    (
        messages.rf5_does_it_tell("a/path"),
        "The page still holds `a/path`, which the module refuses. Do the messages tell you that it is still"
        " there or not allowed, or leave it to you?",
    ),
)


@item(1029, "the texts beside a verdict, and why a scenario or a check cannot look, word for word")
def test_texts_in_words() -> None:
    for found, typed in TEXTS:
        same(found, typed)
