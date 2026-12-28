"""Fixtures of const-referencing: `python3 -m pytest tests` from the module's folder.

Needs git, Python 3.12+, pytest, and the libraries in the plugin's requirements file. Every item
has a stable number: this module's own items from 1, the items every gate shares from 101.

The fixture consumer is the shared one. Its three policies matter here only as documents
that carry ids: this gate resolves no policy, and covers every Markdown file by default, so
the shared items about the root policy are not its own and are skipped; their numbers
stay free.
"""

from __future__ import annotations

import contextlib
import json
import os
import posixpath
import random
import re
import shlex
import shutil
import signal
import subprocess
import sys
import time
import urllib.parse
from collections.abc import Callable, Sequence
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pytest
import yaml
from constitution_layer_kit import messages as shared
from constitution_layer_kit.model import Broken, Finding
from constitution_layer_kit.testing.acceptance import broken_first_line, check_case, expect, item
from constitution_layer_kit.testing.consumer import Consumer, document
from constitution_layer_kit.testing.harness import (
    Case,
    Edit,
    Harness,
    Result,
    Write,
    event_json,
    fake_program,
    interrupt_at,
    red_lines,
)
from constitution_layer_kit.testing.items import (
    NO_ENVELOPE,
    EntryFile,
    PatternDial,
    Subject,
    fake_claude,
    git_patch,
    git_timeouts,
    no_clock,
    tr_call,
    tr_hook,
    tr_line,
)
from referencing_gate import anchors, links, lint, lychee, masking, mentions, messages, start
from referencing_gate import dials as gate_dials
from referencing_gate.closing import Closing, _indexed
from referencing_gate.closing import where as where_it_stands
from referencing_gate.model import LinkKind

SCRIPTS = Path(__file__).resolve().parent.parent / "plugin" / "scripts"

IDENTITY = start.GATE  # declared for the whole session by conftest; the expected messages read it
# — and each is also typed by hand at least once in these fixtures (rule 14 of the gate-script rules)
H = Harness(SCRIPTS, "check-references.sh", "check-references.py", start.GATE.namespace)

NAMESPACE = start.GATE.namespace
DOC = "docs/notes/a.md"
OWNER_ID = "notes-policy"  # a document of the shared consumer, carrying this id
OWNER = "docs/policies/notes-policy.md"
TO_OWNER = "../policies/notes-policy.md"
# Values over 80 characters, the echo rule's cases: a path the reader opens or types stays whole, with a
# break and a backslash shown escaped; a word that only points is cut at 80 with the cut said.
HOOK_RAW = (
    "docs/notes/w\nx\\y" + "z" * 80 + ".md"
)  # the hook reads no file: a line break may stand in the path
HOOK_SHOWN = "docs/notes/w\\nx\\\\y" + "z" * 80 + ".md"
BS_RAW = "docs/notes/w\\x" + "z" * 80 + ".md"  # a backslash only: lychee is handed its paths one to a line
BS_SHOWN = "docs/notes/w\\\\x" + "z" * 80 + ".md"
WEIRD_DIR = "w\nx\\y" + "d" * 80  # a folder name, for a root and a directory the run stands in
WEIRD_DIR_SHOWN = "w\\nx\\\\y" + "d" * 80
BS_DIR = "w\\x" + "d" * 80  # a folder with a backslash only: git quotes its path in one line
BS_DIR_SHOWN = "w\\\\x" + "d" * 80
LANE = {
    "pattern": r"\bREQ-[0-9]+\b",
    "names": "a requirement",
    "fix": "[REQ-7](<path to>/docs/reqs.md#req-7)",
    "home": ["docs/reqs.md"],
}


def own(**dials: object) -> dict[str, object]:
    """A patch of this module's namespace that keeps it working."""
    return {NAMESPACE: dict(dials)}


def claim(territory: Sequence[str]) -> dict[str, object]:
    return own(territories=list(territory))


LANES = own(lanes=[LANE])


def dials_text(patch: dict[str, object] | None = None) -> str:
    return yaml.safe_dump({**Consumer(Path()).dials, **(patch or {})}, sort_keys=False)


def note(body: str, doc_id: str = "note-a") -> str:
    return document(body, id=doc_id, type="non-authoritative", title="Fixture", status="active")


def wrote(body: str, target: str = DOC) -> Write:
    return Write(target, note(body))


def gate_on(
    action: Write | Edit,
    dials_patch: dict[str, object] | None = None,
    env: dict[str, str] | None = None,
    raw_dials: str | None = None,
    files: dict[str, str] | None = None,
    remove: str | None = None,
) -> tuple[Result, Path]:
    consumer = H.fresh_consumer()
    consumer.write("constitution.yaml", raw_dials if raw_dials is not None else dials_text(dials_patch))
    for rel, text in (files or {}).items():
        consumer.write(rel, text)
    if remove is not None:
        (consumer.root / remove).unlink()
    return H.run_gate(event_json(consumer.root, action), env=env), consumer.root


def scan_of(files: dict[str, str], dials_patch: dict[str, object] | None = None) -> Result:
    consumer = H.fresh_consumer()
    consumer.write("constitution.yaml", dials_text(dials_patch))
    for rel, text in files.items():
        consumer.write(rel, text)
    return H.run_gate("", args=["--scan", str(consumer.root)])


def broken(result: Result, failure: Broken | str) -> None:
    """The failure as the module builds it, or, given a string, as the item typed it by hand."""
    broken_typed(result, failure if isinstance(failure, str) else failure.render())


def broken_typed(result: Result, line: str) -> None:
    """The failure's line, typed by hand where the item types it, first; then the count line."""
    broken_first_line(result, line)
    first = f"exit 1, first stderr line: {line}"
    assert shared.c11_broken_count() in result.stderr, f"no count line after: {first}"


def passes(body: str, patch: dict[str, object] | None = LANES, target: str = DOC) -> None:
    expect(gate_on(wrote(body, target), dials_patch=patch)[0], 0, messages.g1_covered(), "stdout")


def blocks(body: str, finding: Finding, patch: dict[str, object] | None = LANES) -> None:
    expect(gate_on(wrote(body), dials_patch=patch)[0], 2, finding.render(), "stderr")


# ------------------------------------------------------------------ the findings, as the gate builds them

LINE = 9  # the line after the heading in `note`: six lines of envelope, a blank one, the heading


def r1(match: str = "REQ-7", line: int = LINE) -> Finding:
    return messages.r1_bare_form(DOC, line, match, str(LANE["names"]), str(LANE["fix"]))


R2 = messages.r2_bare_id(DOC, LINE, OWNER_ID, OWNER, TO_OWNER)
R3 = messages.r3_id_link_astray(DOC, LINE, OWNER_ID, "../policies/root-policy.md", OWNER, TO_OWNER)
R4_PATH = messages.r4_one_machine(DOC, LINE, "/Users/someone/notes.md")
R4_FILE = messages.r4_one_machine(DOC, LINE, "file:///srv/notes.md")

SETUP = (Write("constitution.yaml", dials_text(LANES)),)
LINKED = f"See [{OWNER_ID}]({TO_OWNER}) and [REQ-7](../policies/root-policy.md).\n"
VALID = wrote("# Fixture\n" + LINKED)


def body(line: str) -> str:
    return "# Fixture\n" + line + "\n"


# ------------------------------------------------------------------ red → green cases

GREEN_WHAT = "a covered document"  # what every green half's line says its document is, typed by hand

CASES = [
    Case(
        1,
        "R1: a lane's bare form is blocked; the same handle as a link's text passes",
        wrote(body("See REQ-7.")),
        VALID,
        r1(),
        GREEN_WHAT,
        SETUP,
    ),
    Case(
        2,
        "R2: a covered document's id in backticks is blocked; the id as a link passes",
        wrote(body(f"See `{OWNER_ID}`.")),
        VALID,
        R2,
        GREEN_WHAT,
        SETUP,
    ),
    Case(
        3,
        "R3: a link showing one document's id and opening another is blocked",
        wrote(body(f"See [{OWNER_ID}](../policies/root-policy.md).")),
        VALID,
        R3,
        GREEN_WHAT,
        SETUP,
    ),
    Case(
        4,
        "R4: a path under a home directory is blocked",
        wrote(body("Notes: /Users/someone/notes.md")),
        VALID,
        R4_PATH,
        GREEN_WHAT,
        SETUP,
    ),
    Case(
        5,
        "R4: a file: link is blocked",
        wrote(body("Notes: [n](file:///srv/notes.md)")),
        VALID,
        R4_FILE,
        GREEN_WHAT,
        SETUP,
    ),
]


@pytest.mark.parametrize(
    "case", [pytest.param(case, id=f"T{case.number}", marks=item(case.number, case.title)) for case in CASES]
)
def test_case(case: Case) -> None:
    check_case(H, case)


# ------------------------------------------------------------------ assertions


# What the masking leaves readable, for a document each, typed by hand: the words that stay in `blocks`, the
# text with the block-level regions blanked and the code spans still readable. Each document is the smallest
# that tells a reading of one rule from the reading next to it.
READABLE_AFTER_MASKING = {
    # a fence under a list item closes at a depth a tab counts four columns for, and at nothing deeper
    "a tab four columns wide in a list fence": (
        "- a\n    ```\n    x REQ-7\n    \t```\n    y\n    ```\nz\n",
        ["-", "a", "z"],
    ),
    "a list fence is not closed by a line eight columns deep": (
        "- a\n    ```\n    x\n        ```\n    y\n    ```\nz\n",
        ["-", "a", "z"],
    ),
    "a fence opened at three columns takes no deeper closer": ("   ```\nx\n    ```\ny\n   ```\nz\n", ["z"]),
    "a closer at three columns closes": ("```\nx\n   ```\nz\n", ["z"]),
    "a closer with an info string closes nothing": ("```\nREQ-7\n```X\nREQ-8\n```\nz\n", ["z"]),
    "a longer closer closes": ("```\nx\n````\ny\n", ["y"]),
    "a closer with trailing spaces closes": ("```\nx\n```   \ny\n", ["y"]),
    "a closer with a trailing tab closes": ("```\nx\n```\t\ny\n", ["y"]),
    "a carriage return before a line feed ends the line": ("```\r\nx\r\n```\r\ny\r\n", ["y"]),
    "a closer with a run of the other kind after it closes nothing": (
        "```\nx\n``` ~~~\nREQ-7\n```\nz\n",
        ["z"],
    ),
    "a closer with a second run after it closes nothing": ("```\nx\n``` ```\nREQ-7\n```\nz\n", ["z"]),
    # the words after a fence of backticks hold no backtick; those after a fence of tildes may
    "a line with a backtick after its backtick run opens no fence": ("```a`\nREQ-7\n", ["```a`", "REQ-7"]),
    "no such fence under a list item either": ("- a\n    ```a`\n    REQ-7\n", ["-", "a", "```a`", "REQ-7"]),
    "a tilde fence may hold a backtick after its run": ("~~~ a`\nREQ-7\n~~~\nz\n", ["z"]),
    "a fence never closed masks from its opener on": ("REQ-7 first\n```\nREQ-8\n", ["REQ-7", "first"]),
    "a YAML block never closed masks to the end": ("---\nid: x\nREQ-7\n", []),
    "the YAML block ends at its closing line, a fence in it shut with it": (
        "---\nid: x\nnote: |\n  ```\n---\nREQ-7 after\n",
        ["REQ-7", "after"],
    ),
    # an indented line is code after a blank line or after code; after a paragraph or a fence it is text
    "an indented block after the YAML block's blank line": ("---\nid: x\n---\n\n    REQ-7\nz\n", ["z"]),
    "an indented first line of a document": ("    REQ-7\nz\n", ["z"]),
    "an indented line right after the YAML block": ("---\nid: x\n---\n    REQ-7\n", ["REQ-7"]),
    "an indented line right after a fence": ("```\nx\n```\n    REQ-7\n", ["REQ-7"]),
    "an indented line right after a paragraph line": ("para\n    REQ-7\nz\n", ["para", "REQ-7", "z"]),
    "the second line of an indented block": ("para\n\n    a\n    REQ-7\nz\n", ["para", "z"]),
    # comments
    "a comment at the first character, then another": ("<!-- c -->\nREQ-7 <!-- x -->\nz\n", ["REQ-7", "z"]),
    "an empty comment": ("a <!----> REQ-7 <!-- b --> c\n", ["a", "REQ-7", "c"]),
    "a comment's last characters": ("<!-- see X1 -->\nz\n", ["z"]),
    "a form glued to a comment's closer": ("<!-- c -->REQ-7\n", ["REQ-7"]),
    "a second comment": ("<!-- a --> x <!-- REQ-7 -->\n", ["x"]),
    "an opener overlapping the closer": ("<!-- a <!--> REQ-7 <!-- b --> z\n", ["REQ-7", "z"]),
    "two comments with nothing between": ("<!-- a --><!-- REQ-7 -->\nz\n", ["z"]),
    # a code span stays readable in `blocks`: a lone tick pairs with none in another paragraph
    "a lone tick and another in a later paragraph": (
        "a ` b\n\nc ` d REQ-7\n",
        ["a", "`", "b", "c", "`", "d", "REQ-7"],
    ),
}


def check_masking_units() -> None:
    wrong = {
        name: masking.mask(document).blocks.split()
        for name, (document, readable) in READABLE_AFTER_MASKING.items()
        if masking.mask(document).blocks.split() != readable
    }
    assert not wrong, f"the words left readable differ: {wrong}"
    # a masked line break stays: the offsets of the document stay the offsets of its mask
    assert masking.mask("```\nx\n```\ny\n").blocks == "   \n \n   \ny\n"
    # a code span from the first character; the ticks of a span are counted without the letter X
    assert masking.mask("`note-a` is\n").spans == (masking.Span(0, 8),)
    assert masking.mask("a ` b\n\nc ` d\n").spans == ()  # a lone tick pairs with none of another paragraph
    xs = masking.mask("`Xnote`\n")
    assert masking.content("`Xnote`\n", xs.spans[0]) == "Xnote"
    # a line is counted from the first character
    assert masking.line_of("\nREQ", 1) == 2


@item(10, "masked: a fence, an open fence, an indented block, a comment, a code span, a link's text")
def test_masked_regions() -> None:
    """Every region the checks of form do not read, each holding a bare form and an id. A path
    on one machine is another matter: item 46."""
    forms = f"REQ-7 `{OWNER_ID}`"
    bodies = {
        "a fence": f"# F\n\n```text\n{forms}\n```\n",
        "a tilde fence left open": f"# F\n\n~~~\n{forms}\n",
        "an indented block": f"# F\n\npara\n\n    {forms}\n",
        "a comment": f"# F\n\n<!-- {forms} -->\n",
        "a code span": "# F\n\nThe form ``REQ-7`` is shown, not used.\n",
        "a link's text": "# F\n\n[REQ-7](../reqs.md#req-7)\n",
        "an href's text": f'# F\n\n<a href="{TO_OWNER}">{forms}</a>\n',
        "an href's text over lines": f'# F\n\n<a href="{TO_OWNER}">\n{forms}\n</a>\n',
    }
    for text in bodies.values():
        passes(text)
    check_masking_units()


@item(46, "R4 reads code and comments too; only the YAML block that opens the file is not read")
def test_a_path_on_one_machine_is_read_in_code_too() -> None:
    """A bare form inside code is an illustration; a local path inside code still leaks a machine
    and resolves nowhere else. Only the YAML block that opens the file is not read."""
    path = "/Users/someone/x.md"
    reds = {
        "a code span": (f"# F\n\nIt lies in `{path}`.\n", 10),
        "a fence": (f"# F\n\n```sh\ncat {path}\n```\n", 11),
        "an indented block": (f"# F\n\npara\n\n    cat {path}\n", 12),
        "a comment": (f"# F\n\n<!-- {path} -->\n", 10),
    }
    for text, line in reds.values():
        blocks(text, messages.r4_one_machine(DOC, line, path))
    in_envelope = document(
        "# F\n", id="note-a", type="non-authoritative", title=f"About {path}", status="active"
    )
    expect(gate_on(Write(DOC, in_envelope))[0], 0, messages.g1_covered(), "stdout")
    # A document with no YAML block has no region the checks skip: its first block, a fence, is read like the
    # rest. This case lives here, not in item 11, since what it holds is the path rule; it has no envelope, so
    # it is written whole and not through `note`. The fence opens on line 1, the path stands on line 2.
    bare = f"```sh\ncat {path}\n```\n"
    wanted = [f"RED: {DOC}:2: '{path}' is a path on one machine"]
    no_block, _ = gate_on(Write(DOC, bare), dials_patch=LANES)
    got = [line for line in red_lines(no_block.stderr) if line.startswith(f"RED: {DOC}:")]
    assert got == wanted and no_block.code == 2, (
        f"no YAML block: wanted exit 2 with {wanted}; got exit {no_block.code}: {got}"
    )


@item(11, "masked: the YAML block that opens the file")
def test_envelope_is_masked() -> None:
    """The YAML block is where the shared helper says it stands: its first line is `---` with trailing
    whitespace aside, its closer the next such line, a line ends at a line feed, a carriage return or
    both and nowhere else, and a block no line closes runs to the end of the file. Every text holds
    `REQ-7` in the block, which no check may read, and, but for the unclosed block, once in the text
    after it, which the check must find, on the line typed here. Every line is typed by hand."""
    block = "id: note-a\ntype: non-authoritative\ntitle: About REQ-7\nstatus: active\n"  # lines 2 to 5
    tail = "\n# F\nSee REQ-7.\n"  # the blank line is 7, the reference stands on line 9 after a closer on 6
    found = f"RED: {DOC}:9: 'REQ-7' cites a requirement by a bare handle"
    unmasked = [  # no opener: nothing is masked, the title stands on line 3 and the text after the `---` on 8
        f"RED: {DOC}:3: 'REQ-7' cites a requirement by a bare handle",
        f"RED: {DOC}:8: 'REQ-7' cites a requirement by a bare handle",
    ]
    texts = {
        "exact": ("---\n" + block + "---\n" + tail, [found]),
        "an opener with a trailing space": ("--- \n" + block + "---\n" + tail, [found]),
        "a closer with a trailing space": ("---\n" + block + "--- \n" + tail, [found]),
        "a closer with a trailing tab": ("---\n" + block + "---\t\n" + tail, [found]),
        "CRLF": (("---\n" + block + "---\n" + tail).replace("\n", "\r\n"), [found]),
        "a byte order mark": ("﻿---\n" + block + "---\n" + tail, [found]),
        # The closer's line ends the block and the next line opens a fence: the fence is masked as a block,
        # the text after it is not. The fence opens on line 7, `See REQ-7.` stands in it, the reference on 10.
        "a fence on the line after the closer": (
            "---\n" + block + "---\n```\nSee REQ-7.\n```\nAfter REQ-7.\n",
            [f"RED: {DOC}:10: 'REQ-7' cites a requirement by a bare handle"],
        ),
        "no closer": ("---\n" + block + tail, []),
        "no block": (block + "---\n" + tail, unmasked),
        # A form feed breaks a line for `str.splitlines()` and for no Markdown reader: it closes nothing.
        "a form feed before the only closer": ("---\n" + block + "\x0c---\n" + tail, []),
        "a form feed before a closer, and a later one": (
            "---\n" + block + "\x0c---\n\n# F\nSee REQ-7.\n---\n\nSee REQ-7.\n",
            [f"RED: {DOC}:12: 'REQ-7' cites a requirement by a bare handle"],
        ),
    }
    for name, (text, wanted) in texts.items():
        result, _ = gate_on(Write(DOC, text), dials_patch=LANES)
        got = [line for line in red_lines(result.stderr) if line.startswith(f"RED: {DOC}:")]  # not the count
        code = 2 if wanted else 0
        if got != wanted or result.code != code:
            pytest.fail(f"{name}: wanted exit {code} with {wanted}; got exit {result.code}: {got}")


@item(12, "an indented paragraph continuing a list item is no code: a bare form there is red")
def test_list_continuation_is_no_code() -> None:
    blocks("# F\n\n- item\n\n    continued: REQ-7\n", r1(line=12))


# A dial's pattern of 93 characters that matches no file, and how a finding shows it: it only points, so it
# is cut at 80 with the cut said, typed by hand.
LONG_PATTERN = "nowhere/" + "p" * 80 + "/*.md"
LONG_SHOWN = "'nowhere/" + "p" * 72 + "… [93 characters]'"

# The last line of every red of the gate, typed by hand.
SKILL_LINE = (
    "const-referencing: load the skill const-referencing:referencing before you fix this — it teaches the"
    " rule and the fix\n"
)


@item(13, "a lane is silent in its home documents; R10: a home that matches no file is red in the scan")
def test_lane_is_silent_at_home() -> None:
    passes(body("REQ-7 is defined here."), target="docs/reqs.md")
    blocks(body("See REQ-7."), r1())
    _dead_homes()


def _dead_homes() -> None:
    """R10, red→green: the scan alone names a home that matches no Markdown file git lists, by the lane's
    position. A home outside the territories is a listed file, so the dial is right."""

    def lane(*home: str, **changes: object) -> dict[str, object]:
        return {**LANE, "home": list(home), **changes}

    def at(position: int, patterns: str) -> str:
        return f"RED: constitution.yaml: const-referencing.lanes[{position}].home {patterns} matches no"

    silent = {"plan.md": "# Plan\n\nText.\n"}
    red = scan_of(silent, own(lanes=[lane("/plans.md")]))
    wanted = (  # typed by hand, whole
        "RED: constitution.yaml: const-referencing.lanes[1].home ['/plans.md'] matches no Markdown file git"
        " lists\n"
        "  why: a lane is silent at home; with a home that matches nothing, a bare form in a covered home"
        " document gets a wrong fix\n"
        "  fix: correct the patterns, whose case counts, before any bare handle of this lane is rewritten as"
        " a link, or remove home where no document keeps the form bare\n"
        "RED: 1 finding(s) — 4 document(s) and 0 link(s) examined, 4 Markdown file(s) scanned, 1 lane(s)\n"
        + SKILL_LINE
    )
    assert red.code == 2 and red.stdout == wanted and red.stderr == "", red
    # no finding: a live home; one the territories leave out; none; an empty one; a live pattern beside a dead
    without = {key: value for key, value in LANE.items() if key != "home"}
    outside = own(territories=["docs/**"], lanes=[lane("/plan.md")])
    expect(scan_of(silent, own(lanes=[lane("/plan.md")])), 0, "4 document(s)", "stdout", "a live home")
    expect(scan_of(silent, outside), 0, "3 document(s)", "stdout", "a home outside the territories")
    expect(scan_of(silent, own(lanes=[without, lane()])), 0, "2 lane(s)", "stdout", "no home, and []")
    beside = own(lanes=[lane("/plans.md", "/plan.md")])
    expect(scan_of(silent, beside), 0, "1 lane(s)", "stdout", "a live pattern beside a dead one")
    # two lanes: the dead one is named, by its position, a long pattern of it cut; a pattern's case counts
    dead_lane = lane("/Plan.md", LONG_PATTERN, pattern=r"\bS[0-9]+\b")
    two = scan_of(silent, own(lanes=[lane("/plan.md"), dead_lane]))
    reds = red_lines(two.stdout)
    assert two.code == 2 and reds[0].startswith(at(2, f"['/Plan.md', {LONG_SHOWN}]")) and len(reds) == 2, (
        two.stdout
    )
    # the home document carries the form: the cause comes first, and with the home right the rest is gone
    alias = {"plan.md": "# Plan\n\nREQ-7 is defined here.\n"}
    cause = scan_of(alias, own(lanes=[lane("/plans.md")]))
    reds = red_lines(cause.stdout)
    bare = "RED: plan.md:3: 'REQ-7' cites a requirement by a bare handle"
    assert cause.code == 2 and reds[0].startswith(at(1, "['/plans.md']")) and reds[1] == bare, cause.stdout
    expect(scan_of(alias, own(lanes=[lane("/plan.md")])), 0, "GREEN: ", "stdout", "the home corrected")
    # no hook names it: before the write the bare handle alone, after it nothing
    dead = own(lanes=[lane("/plans.md")])
    write, _ = gate_on(Write("plan.md", alias["plan.md"]), dials_patch=dead)
    count = "RED: 1 finding(s) — 1 document examined (plan.md)"
    assert write.code == 2 and red_lines(write.stderr) == [bare, count], write.stderr
    expect(after_write("plan.md", alias, dead), 0, "a covered document", "stdout")


@item(14, "with no lane declared no bare form is known")
def test_no_lanes_no_bare_forms() -> None:
    passes(body("See REQ-7."), patch=None)


@item(15, "bare_ids: allow switches R2 off")
def test_bare_ids_allowed() -> None:
    passes(body(f"See `{OWNER_ID}`."), patch=own(bare_ids="allow"))
    blocks(body(f"See `{OWNER_ID}`."), R2, patch=None)


@item(48, "local_paths: allow switches R4 off")
def test_local_paths_allowed() -> None:
    """The switch for a document that must show a container's home directory."""
    fence = body("```dockerfile\nWORKDIR /home/node/app\n```")
    blocks(fence, messages.r4_one_machine(DOC, 10, "/home/node/app"), patch=None)
    passes(fence, patch=own(local_paths="allow"))
    passes(body("Notes: /Users/someone/notes.md"), patch=own(local_paths="allow"))


@item(16, "the document's own id, and a name no covered document carries, pass in backticks")
def test_own_id_and_unknown_ids_pass() -> None:
    passes(body("This is `note-a`; `not-a-document` is no id of a covered document."))
    # a code span that is no id ends nothing: an id in backticks after it is still found
    blocks(body(f"Run `ls` and `{OWNER_ID}`."), R2)


@item(17, "R3 passes: ticks and a fragment, a fragment alone, an address with a scheme, angle brackets")
def test_id_links_that_pass() -> None:
    lines = [
        f"[`{OWNER_ID}`]({TO_OWNER}#rules) with ticks and a fragment",
        "[note-a](#top) a fragment alone opens this document",
        f"[{OWNER_ID}](https://example.invalid/x) an address with a scheme is not judged",
        f"[{OWNER_ID}](<{TO_OWNER}>) in angle brackets",
    ]
    passes("# F\n\n" + "\n".join(lines) + "\n")
    # the path a destination names: query and fragment are cut, a root-relative one starts at the root
    assert lint.target_of(DOC, "../policies/notes-policy.md?x=1#k") == OWNER
    assert lint.target_of(DOC, "/docs/policies/notes-policy.md") == OWNER
    assert lint.target_of(DOC, "/XRAY.md") == "XRAY.md"
    assert lint.target_of(DOC, "#k") == DOC
    assert lint.target_of(DOC, "https://example.com/a") is None
    # the way from a document at the top of the repository goes down, never up
    assert lint.path_between("README.md", OWNER) == OWNER
    assert lint.path_between(DOC, OWNER) == TO_OWNER


@item(18, "R3 judges an id written in ticks inside the link's text")
def test_ticks_in_link_text_are_judged() -> None:
    finding = messages.r3_id_link_astray(DOC, LINE, OWNER_ID, "b.md", OWNER, TO_OWNER)
    blocks(body(f"See [`{OWNER_ID}`](b.md)."), finding)
    # links side by side: an id in the text of the second is no bare id, whether or not a space parts them
    to_owner = f"({TO_OWNER})"
    passes(body(f"[a]{to_owner}[`{OWNER_ID}`]{to_owner}"))
    passes(body(f"[a]{to_owner} and [`{OWNER_ID}`]{to_owner}"))
    # R3 reads every link: a reference definition, an href or a link of other text before it ends nothing
    astray = "../policies/root-policy.md"
    blocks(body(f'<a href="x.md">x</a> [{OWNER_ID}]({astray})'), R3)
    blocks(body(f"[plain](https://example.com/p) [{OWNER_ID}]({astray})"), R3)
    blocks(
        "# Fixture\n[r]: x.md\n\n" + f"[{OWNER_ID}]({astray})\n",
        messages.r3_id_link_astray(DOC, LINE + 2, OWNER_ID, astray, OWNER, TO_OWNER),
    )
    # an `<a href>` is judged by its text, as a Markdown link is: no bare id stands there; an id in it is R3
    for text in (
        f'See <a href="b.md">{OWNER_ID}</a>.',
        f'See <a href="b.md">`{OWNER_ID}`</a>.',
        f'See <a href="b.md"><code>{OWNER_ID}</code></a>.',
        f"See <a href='b.md'>{OWNER_ID}</a>.",
        f'See <A HREF="b.md" class="x">{OWNER_ID}</A>.',
        f'| <a href="b.md">{OWNER_ID}</a> | x |',
        f'<a href="{TO_OWNER}">{OWNER_ID}</a> and <a href="b.md">{OWNER_ID}</a>.',
        f'See <a href="b.md">{OWNER_ID}<!-- </a> --></a>.',
    ):
        blocks(body(text), finding)
    blocks(f'# Fixture\n<a href="b.md">\n{OWNER_ID}\n</a>\n', finding)
    passes(body(f'See <a href="{TO_OWNER}">{OWNER_ID}</a> and <a href="{TO_OWNER}">`{OWNER_ID}`</a>.'))
    # a link that never closes takes no text, and the next link keeps its own
    blocks(body(f'<a href="{TO_OWNER}"> and <a href="b.md">{OWNER_ID}</a>'), finding)
    # a text of 1,000 characters is judged, the tags inside it counted; one character more is not
    tag = "<" + "b" * (998 - len(OWNER_ID)) + ">"
    blocks(body(f'<a href="b.md">{tag}{OWNER_ID}</a>'), finding)
    passes(body(f'<a href="b.md">{tag} {OWNER_ID}</a>'))
    # the letters around a link's text are the text's own: `XnoteX` is no id, though `note` is one
    odd = {"docs/notes/x.md": note("# X\n", "note")}
    letters = gate_on(wrote(body(f"See [XnoteX]({astray}).")), dials_patch=LANES, files=odd)[0]
    expect(letters, 0, messages.g1_covered(), "stdout")


@item(19, "the id of a document that exists is known to the write of another")
def test_pending_document_carries_its_id() -> None:
    """The id of the document being written is known before the file exists."""
    other = messages.r2_bare_id("docs/notes/b.md", LINE, "note-a", DOC, "a.md")
    result, _ = gate_on(
        Write("docs/notes/b.md", note(body("See `note-a`."), "note-b")), files={DOC: note("# F\n")}
    )
    expect(result, 2, other.render(), "stderr")


@item(20, "an Edit is judged on the document it produces")
def test_edit_is_judged_as_written() -> None:
    files = {DOC: VALID.text}
    red, _ = gate_on(
        Edit(DOC, "and [REQ-7](../policies/root-policy.md)", "and REQ-7"), dials_patch=LANES, files=files
    )
    green, _ = gate_on(Edit(DOC, "# Fixture", "# Renamed"), dials_patch=LANES, files=files)
    finding = messages.r1_bare_form(DOC, LINE, "REQ-7", str(LANE["names"]), str(LANE["fix"]))
    expect(red, 2, finding.headline, "stderr")
    expect(green, 0, messages.g1_covered(), "stdout")


@item(21, "several findings come in reading order, with their count")
def test_findings_in_reading_order() -> None:
    result, _ = gate_on(wrote(f"# F\n/Users/someone/x.md then `{OWNER_ID}`\nthen REQ-7\n"), dials_patch=LANES)
    keys = [
        line.split(":")[2].strip()[:12] for line in result.stderr.splitlines() if line.startswith("RED: docs")
    ]
    order = [result.stderr.index(text) for text in ("/Users/someone", f"id '{OWNER_ID}'", "'REQ-7'")]
    ok = result.code == 2 and order == sorted(order) and "3 finding(s)" in result.stderr
    assert ok, f"exit {result.code}, {keys}: {result.stderr}"


@item(29, "R4 names the path, not the full stop after it")
def test_a_path_ends_before_the_sentence_does() -> None:
    blocks(body("Notes are in /Users/someone/notes.md."), R4_PATH)
    # letters at the end of a path are the path's, whatever they are
    blocks(body("See /Users/me/BOX."), messages.r4_one_machine(DOC, LINE, "/Users/me/BOX"))


@item(22, "a document outside const-referencing.territories, or a new one git ignores, is a visible skip")
def test_not_covered() -> None:
    result, _ = gate_on(
        wrote(body("See REQ-7.")),
        dials_patch={NAMESPACE: {"lanes": [LANE], "territories": ["docs/policies/**"]}},
    )
    expect(result, 0, shared.g1_green_skip(messages.g1_skip_not_covered(DOC)), "stdout")
    _ignored_by_git()


IGNORED_DIR = "docs/notes/ignored/"
IGNORED = IGNORED_DIR + "new.md"


def _ignored_by_git() -> None:
    """The dial covers the Markdown files git lists, ignored ones excepted: before a write as after it.
    A new file under an ignored folder is a skip, and the same line either way; a new file git does not
    ignore is covered; a tracked file the ignore rules match is still listed by git, so still covered."""
    ignore = {".gitignore": IGNORED_DIR + "\n"}
    skip = shared.g1_green_skip(messages.g1_skip_not_covered(IGNORED))
    before, _ = gate_on(wrote("# F\n", IGNORED), files=ignore)
    after = after_write(IGNORED, {**ignore, IGNORED: note("# F\n")})
    new, _ = gate_on(wrote("# F\n"), files=ignore)
    tracked = H.fresh_consumer(setup=(Write(IGNORED, note("# F\n", "note-t")),))
    tracked.write(".gitignore", ignore[".gitignore"])  # after the commit: the file stays tracked, now matched
    kept = H.run_gate(event_json(tracked.root, wrote("# F\n", IGNORED)))
    # The calls: a file git lists costs no `check-ignore` in the repository, a new file the territories hold
    # one (the matcher's own calls carry `--no-index`; the fixture sets no log_dir, so none is the log's)
    listed_calls = _repository_check_ignores(event_json(tracked.root, wrote("# F\n", IGNORED)))
    new_root = H.fresh_consumer().root
    new_root.joinpath(".gitignore").write_text(ignore[".gitignore"], encoding="utf-8")
    new_calls = _repository_check_ignores(event_json(new_root, wrote("# F\n", IGNORED)))
    assert listed_calls == 0 and new_calls == 1, (
        f"repository check-ignore calls: {listed_calls} for a listed file, {new_calls} for a new one"
    )
    expect(before, 0, skip, "stdout")
    expect(after, 0, skip, "stdout")
    expect(new, 0, messages.g1_covered(), "stdout")
    expect(kept, 0, messages.g1_covered(), "stdout")


def _repository_check_ignores(event: str) -> int:
    """The `git check-ignore` calls without `--no-index` one hook run makes: a fake git first on PATH logs
    the arguments of each call to a file and hands the call to the real git; it is started once before
    the run (`fake_program`), so its slow first start cuts no git call of the hook."""
    real = shutil.which("git")
    assert real is not None
    directory = H.scratch_dir()
    log = directory / "git.log"
    fake_program(directory / "git", f'echo "$*" >> {shlex.quote(str(log))}\nexec {shlex.quote(real)} "$@"\n')
    H.run_gate(event, env={"PATH": str(directory) + os.pathsep + os.environ.get("PATH", os.defpath)})
    lines = log.read_text(encoding="utf-8").splitlines() if log.exists() else []
    return sum("check-ignore" in line and "--no-index" not in line for line in lines)


@item(23, "the scan reports every document, names documents, links and lanes in its tail")
def test_scan_reports_all() -> None:
    files = {DOC: note(body("See REQ-7.")), "docs/notes/b.md": note(body(f"See `{OWNER_ID}`."), "note-b")}
    homeless = own(lanes=[{key: value for key, value in LANE.items() if key != "home"}])
    red = scan_of(files, homeless)
    second = messages.r2_bare_id("docs/notes/b.md", LINE, OWNER_ID, OWNER, "../policies/notes-policy.md")
    tail = messages.f9_scan_tail(5, 0, 5, 1, 0, 0)
    green = scan_of({DOC: VALID.text}, homeless)
    expect(red, 2, r1().render(), "stdout")
    expect(red, 2, second.render(), "stdout")
    expect(red, 2, shared.f9_count_scan(2, tail), "stdout")
    expect(green, 0, shared.g1_green_scan(messages.f9_scan_tail(4, 2, 4, 1, 0, 0)), "stdout")
    # the tails, typed by hand, whole
    assert green.stdout == (
        "GREEN: const-referencing: 4 document(s) and 2 link(s) examined, 4 Markdown file(s) scanned,"
        " 1 lane(s)\n"
    ), green.stdout
    count = "RED: 2 finding(s) — 5 document(s) and 0 link(s) examined, 5 Markdown file(s) scanned, 1 lane(s)"
    assert count in red.stdout.splitlines(), red.stdout


@item(24, "the scan ignores severity")
def test_scan_ignores_severity() -> None:
    patch = own(lanes=[LANE], severity="warn")
    expect(scan_of({DOC: note(body("See REQ-7."))}, patch), 2, r1().headline, "stdout")


@item(25, "this module's dial failures are exit 1, never 2, never 0")
def test_dial_failures() -> None:
    def lane(**changes: object) -> dict[str, object]:
        return own(lanes=[{**LANE, **changes}])

    dropped = {key: value for key, value in LANE.items() if key != "fix"}
    try:  # the compiler's own words come from `re` itself, so a Python version cannot break the golden
        re.compile("REQ-([")
    except re.error as compiler:
        compiler_words = str(compiler)
    else:
        pytest.fail("the pattern 'REQ-([' compiled; the fixture needs one the compiler refuses")
    lane_fix = (  # the fix every lane failure ends in, typed by hand
        "write the entry as {pattern: <regular expression>, names: <what the form cites>, fix: <the link"
        " form to write>}; home: [<patterns>] is optional"
    )
    wrong: list[tuple[dict[str, object], Broken | str]] = [
        (  # typed by hand
            own(territories="*.md"),
            "BROKEN: constitution.yaml: const-referencing.territories must be a non-empty list of path"
            " patterns — fix: write it as const-referencing: {territories: ['*.md']}, or remove the key:"
            " every Markdown file is then covered",
        ),
        (own(territories=[]), messages.c5_territories()),
        (own(territories=["*.md", 3]), messages.c5_territories()),
        (  # typed by hand
            own(bare_ids="maybe"),
            "BROKEN: constitution.yaml: const-referencing.bare_ids must be refuse or allow — fix: write"
            " bare_ids: allow, or remove the key: refuse is the default",
        ),
        (own(bare_ids=True), messages.c5_switch("bare_ids")),
        (own(local_paths="off"), messages.c5_switch("local_paths")),
        (  # typed by hand
            own(lanes={"pattern": "x"}),
            "BROKEN: constitution.yaml: const-referencing.lanes must be a list of lanes — fix: write it as"
            " const-referencing: {lanes: [{pattern: <regular expression>, names: <what the form cites>,"
            " fix: <the link form to write>}]}, or remove the key",
        ),
        (  # typed by hand
            own(lanes=["REQ"]),
            "BROKEN: constitution.yaml: entry 1 of const-referencing.lanes is not a mapping of pattern,"
            f" names, fix and home — fix: {lane_fix}",
        ),
        (own(lanes=[LANE, {**LANE, "why": "mine"}]), messages.c5_lane(2, messages.lane_unknown_key("why"))),
        (  # typed by hand
            own(lanes=[dropped]),
            "BROKEN: constitution.yaml: entry 1 of const-referencing.lanes needs fix: a non-empty string"
            f" — fix: {lane_fix}",
        ),
        (lane(names="  "), messages.c5_lane(1, messages.lane_needs("names"))),
        (lane(pattern=7), messages.c5_lane(1, messages.lane_needs("pattern"))),
        (  # typed by hand
            lane(home="docs/reqs.md"),
            "BROKEN: constitution.yaml: entry 1 of const-referencing.lanes has a home that is not a list"
            f" of path patterns — fix: {lane_fix}",
        ),
        (
            lane(pattern="REQ-(["),
            messages.c5_lane(1, messages.lane_pattern(compiler_words)),
        ),
    ]
    for patch, failure in wrong:
        broken(gate_on(VALID, dials_patch=patch)[0], failure)
    in_scan = H.run_gate("", args=["--scan", str(gate_on(VALID, dials_patch=own(bare_ids="maybe"))[1])])
    broken_typed(  # a key with a line break is shown escaped: one line, typed by hand
        gate_on(VALID, dials_patch=own(lanes=[{**LANE, "a\nb": 1}]))[0],
        "BROKEN: constitution.yaml: entry 1 of const-referencing.lanes carries the key 'a\\nb'; a lane holds"
        " pattern, names, fix and home, and nothing else — fix: write the entry as {pattern: <regular"
        " expression>, names: <what the form cites>, fix: <the link form to write>}; home: [<patterns>] is"
        " optional",
    )
    # the compiler's own words come from `re` again, for the pattern under test; they echo the pattern's
    # backslash, which the message shows escaped in turn, so the doubling is typed by hand
    odd = r"(?P<a\b>x)"
    try:
        re.compile(odd)
    except re.error as odd_compiler:
        odd_words = str(odd_compiler).replace("\\", "\\\\")
    else:
        pytest.fail("the pattern (?P<a\\b>x) compiled; the fixture needs one the compiler refuses")
    broken_typed(
        gate_on(VALID, dials_patch=lane(pattern=odd))[0],
        "BROKEN: constitution.yaml: entry 1 of const-referencing.lanes has a pattern that is no regular"
        f" expression ({odd_words}) — in YAML write it in single"
        " quotes, where a backslash stands for itself — fix: write the entry as {pattern: <regular"
        " expression>, names: <what the form cites>, fix: <the link form to write>}; home: [<patterns>] is"
        " optional",
    )
    # the compiler's words can pass 80 characters, a group name having no limit; the diagnosis stands in
    # the line whole, never cut, so the words come from `re` again and the line around them is typed
    long_name = "a" * 100
    long = "(?P=" + long_name + ")"
    try:
        re.compile(long)
    except re.error as long_compiler:
        long_words = str(long_compiler)
    else:
        pytest.fail("the pattern (?P=aaa...) compiled; the fixture needs one the compiler refuses")
    if len(long_words) <= 80 or long_name not in long_words:
        pytest.fail(f"the compiler's words are {len(long_words)} characters; the fixture needs more than 80")
    broken_typed(
        gate_on(VALID, dials_patch=lane(pattern=long))[0],
        "BROKEN: constitution.yaml: entry 1 of const-referencing.lanes has a pattern that is no regular"
        f" expression ({long_words}) — in YAML write it in single"
        " quotes, where a backslash stands for itself — fix: write the entry as {pattern: <regular"
        " expression>, names: <what the form cites>, fix: <the link form to write>}; home: [<patterns>] is"
        " optional",
    )
    broken(in_scan, messages.c5_switch("bare_ids"))


@item(6, "a pattern holding a control character — YAML's double-quoted \\b — is exit 1, never a silent pass")
def test_control_character_in_a_pattern() -> None:
    """Red→green of the dials file itself: a pattern in YAML's double quotes, where `\\b` is a
    backspace, is refused before it is compiled — it would match nothing and pass in silence; the
    same pattern in single quotes finds the bare form. The golden line is typed by hand."""
    quoted = dials_text(own(lanes=[{**LANE, "pattern": "<P>"}]))
    red, _ = gate_on(wrote(body("See REQ-7.")), raw_dials=quoted.replace("<P>", '"\\bREQ-[0-9]+\\b"'))
    green, _ = gate_on(wrote(body("See REQ-7.")), raw_dials=quoted.replace("<P>", "'\\bREQ-[0-9]+\\b'"))
    mention, _ = gate_on(VALID, dials_patch=own(mentions=[{"pattern": "\x08note-[a-z]+"}]))
    literal = (
        "BROKEN: constitution.yaml: entry 1 of const-referencing.lanes has a pattern holding the control"
        " character '\\x08' — YAML's double quotes turn a backslash escape into one, so the pattern would"
        " match nothing and pass in silence; write it in single quotes, where a backslash stands for"
        " itself — fix: write the entry as {pattern: <regular expression>, names: <what the form cites>,"
        " fix: <the link form to write>}; home: [<patterns>] is optional"
    )
    broken(red, messages.c5_lane(1, messages.lane_pattern_control("\x08")))
    assert literal in red.stderr, f"the golden line is not in: {red.stderr.strip()}"
    expect(green, 2, r1().render(), "stderr")
    broken(mention, messages.c5_mention(1, messages.lane_pattern_control("\x08")))
    # a space is no control character, the delete character is
    spaced = gate_on(wrote(body("See REQ 7.")), dials_patch=own(lanes=[{**LANE, "pattern": r"REQ [0-9]+"}]))[
        0
    ]
    expect(spaced, 2, "RED: docs/notes/a.md:9: 'REQ 7' cites a requirement by a bare handle\n", "stderr")
    assert gate_on(VALID, dials_patch=own(mentions=[{"pattern": "see note-[a-z]+"}]))[0].code == 0
    delete = gate_on(VALID, dials_patch=own(lanes=[{**LANE, "pattern": "REQ\x7f-[0-9]+"}]))[0]
    assert delete.code == 1 and delete.stderr.startswith(
        "BROKEN: constitution.yaml: entry 1 of const-referencing.lanes has a pattern holding the control"
        " character '\\x7f' — "
    ), delete.stderr


@item(26, "a lane's home pattern git would misread is the shared configuration failure")
def test_lane_home_pattern_git_would_misread() -> None:
    result, _ = gate_on(VALID, dials_patch=own(lanes=[{**LANE, "home": ["#docs"]}]))
    broken_typed(
        result,
        "BROKEN: constitution.yaml: const-referencing.lanes[1].home holds a pattern git would not read as"
        " one: '#docs' — fix: a pattern may not start with '#' (a comment to git) nor contain a line"
        " break; "
        "escape a leading # as \\# bare or in single quotes, "
        "as \\\\# in double quotes, and remove a line break",
    )
    # a mention's files pattern is held the same way, and the line names the mention
    misread = gate_on(VALID, dials_patch=own(mentions=[{**MENTION, "files": ["#tools"]}]))[0]
    broken_typed(
        misread,
        "BROKEN: constitution.yaml: const-referencing.mentions[1].files holds a pattern git would not read as"
        " one: '#tools' — fix: a pattern may not start with '#' (a comment to git) nor contain a line"
        " break; escape a leading # as \\# bare or in single quotes, as \\\\# in double quotes, and remove a"
        " line break",
    )


@item(28, "an envelope nobody can read is no crash and no finding: references are still judged")
def test_unreadable_envelope_is_no_crash() -> None:
    """Brackets nested past the parser's depth: the document carries no id here, and the write is
    judged on its references all the same."""
    text = "---\nid: " + "[" * 600 + "\n---\n"
    green, _ = gate_on(Write(DOC, text + "# F\n"), dials_patch=LANES)
    red, _ = gate_on(Write(DOC, text + "# F\nSee REQ-7.\n"), dials_patch=LANES)
    finding = messages.r1_bare_form(DOC, 5, "REQ-7", str(LANE["names"]), str(LANE["fix"]))
    expect(green, 0, messages.g1_covered(), "stdout")
    expect(red, 2, finding.render(), "stderr")


GOLDEN = {
    "R1": f"RED: {DOC}:9: 'REQ-7' cites a requirement by a bare handle",
    "R1 why": "  why: a bare handle resolves only inside its home document: elsewhere no reader can"
    " follow it, no check can test it, and a move cannot find it",
    "R1 fix": "  fix: write it as a link: [REQ-7](<path to>/docs/reqs.md#req-7)",
    "R2": f"RED: {DOC}:9: document id 'notes-policy' stands in backticks and is no link",
    "R2 fix": "  fix: write [notes-policy](../policies/notes-policy.md) — the path from this document to"
    " docs/policies/notes-policy.md",
    "R3": f"RED: {DOC}:9: the link's text is document id 'notes-policy', and its target"
    " ../policies/root-policy.md is not that document (docs/policies/notes-policy.md)",
    "R3 fix": "  fix: point it at ../policies/notes-policy.md",
    "R4": f"RED: {DOC}:9: '/Users/someone/notes.md' is a path on one machine",
    "R4 fix": "  fix: link a file of this repository by its relative path, or cite the public address",
}


@item(27, "golden lines: the taught texts as literals, not as the functions return them")
def test_golden_lines() -> None:
    """The texts as literals, typed here by hand: the cases above compare with what the message
    functions return, so a slip inside a function would pass them all."""
    runs = {str(case.expect.key): gate_on(case.red, dials_patch=LANES)[0].stderr for case in CASES[:4]}
    missing = [key for key, line in GOLDEN.items() if line not in runs[key.split()[0]]]
    skip = gate_on(wrote("# F\n"), dials_patch=claim(["docs/policies/**"]))[0].stdout
    if f"{DOC} is not covered (const-referencing.territories)" not in skip:
        missing.append("skip")
    odd = own(lanes=[{**LANE, "names": "a\nrequirement", "fix": "[REQ-7]\n(x\\y)"}])
    broken_lines = gate_on(CASES[0].red, dials_patch=odd)[0].stderr
    for hand_typed in (  # the lane's own words with a line break: shown escaped, the finding stays lines
        f"RED: {DOC}:9: 'REQ-7' cites a\\nrequirement by a bare handle",
        "  fix: write it as a link: [REQ-7]\\n(x\\\\y)",
    ):
        if hand_typed not in broken_lines:
            missing.append(hand_typed)
    # the document's path is the reader's to open, and the lane's fix the text the reader copies: both whole,
    # a break and a backslash escaped, over 80 characters; the lane's `names` and the match only point: cut
    wide_lanes = own(
        lanes=[
            {**LANE, "names": "a\nrequirement" + "n" * 90, "fix": "[REQ-7]\n(x\\y" + "z" * 130 + ")"},
            {**LANE, "pattern": r"\bLONG-[0-9]+\b", "names": "a long one"},
        ]
    )
    wide = gate_on(wrote(body("See REQ-7 and LONG-" + "7" * 100 + "."), HOOK_RAW), dials_patch=wide_lanes)[0]
    for hand_typed in (
        f"RED: {HOOK_SHOWN}:9: 'REQ-7' cites a\\nrequirement"
        + "n" * 67
        + "… [103 characters] by a bare handle",
        "  fix: write it as a link: [REQ-7]\\n(x\\\\y" + "z" * 130 + ")",
        f"RED: {HOOK_SHOWN}:9: 'LONG-" + "7" * 75 + "… [105 characters]' cites a long one by a bare handle",
    ):
        if hand_typed not in wide.stderr.splitlines():
            missing.append(hand_typed)
    outside = gate_on(Write(HOOK_RAW, note("# F\n")), dials_patch=claim(["docs/policies/**"]))[0].stdout
    if f"{HOOK_SHOWN} is not covered (const-referencing.territories)" not in outside:
        missing.append("skip of a path over 80 characters")
    assert not missing, f"not found: {missing}"


# ------------------------------------------------------------------ the whole tree, in the scan

TARGET = "docs/notes/t.md"
SOURCE = "docs/notes/s.md"
TARGET_TEXT = note('# Target\n\n<a id="k1"></a>\n## First Section\n\n## Second {#custom}\n', "note-t")


def source(line: str) -> str:
    return note(body(line), "note-s")


def tree_scan(
    line: str, patch: dict[str, object] | None = None, more: dict[str, str] | None = None
) -> Result:
    return scan_of({TARGET: TARGET_TEXT, SOURCE: source(line), **(more or {})}, patch)


def red_green(red: Result, finding: Finding, green: Result) -> None:
    expect(red, 2, finding.render(), "stdout")
    expect(green, 0, "GREEN: ", "stdout")


@item(30, "R5, the specification's first: a broken reference is red, repaired it is green")
def test_broken_reference() -> None:
    finding = messages.r5_no_target(SOURCE, LINE, "gone.md")
    red_green(tree_scan("See [x](gone.md)."), finding, tree_scan("See [x](t.md)."))


@item(31, "R6, the specification's second: a moved anchor is red, put back it is green")
def test_moved_anchor() -> None:
    """The anchor a link cites is taken out of the target: red; put back: green."""
    finding = messages.r6_no_anchor(SOURCE, LINE, "t.md#k1", "k1", TARGET, None)
    moved = {TARGET: TARGET_TEXT.replace('<a id="k1"></a>\n', ""), SOURCE: source("See [x](t.md#k1).")}
    red_green(scan_of(moved), finding, tree_scan("See [x](t.md#k1)."))


@item(32, "R7: a generated name, a {#key}, the own heading; an explicit anchor; allow")
def test_heading_anchors() -> None:
    by_name = messages.r7_heading_anchor(SOURCE, LINE, "t.md#first-section", TARGET)
    by_key = messages.r7_heading_anchor(SOURCE, LINE, "t.md#custom", TARGET)
    own_heading = messages.r7_heading_anchor(SOURCE, LINE, "#fixture", SOURCE)
    allowed = own(heading_anchors="allow")
    red_green(tree_scan("See [x](t.md#first-section)."), by_name, tree_scan("See [x](t.md#k1)."))
    expect(tree_scan("See [x](t.md#custom)."), 2, by_key.render(), "stdout")
    expect(tree_scan("See [x](#fixture)."), 2, own_heading.render(), "stdout")
    # a line of backticks with a backtick after its run is text, so a link under it is judged
    under = messages.r7_heading_anchor(SOURCE, LINE + 2, "t.md#first-section", TARGET)
    expect(tree_scan("```a`\n\nSee [x](t.md#first-section)."), 2, under.render(), "stdout")
    expect(
        tree_scan("See [x](t.md#first-section) and [y](t.md#custom).", allowed),
        0,
        "GREEN: ",
        "stdout",
    )


@item(40, "an anchor shown inside code is no anchor")
def test_anchor_shown_in_code_is_none() -> None:
    """An anchor inside a fence is an example: the link beside it still goes through the heading."""
    shown = note('# Target\n\n## Shown\n\n```html\n<a id="shown"></a>\n```\n', "note-t")
    finding = messages.r7_heading_anchor(SOURCE, LINE, "t.md#shown", TARGET)
    expect(scan_of({TARGET: shown, SOURCE: source("See [x](t.md#shown).")}), 2, finding.render(), "stdout")


@item(33, "R6: an anchor cited in another case is red, whatever heading_anchors says")
def test_anchor_case_counts() -> None:
    finding = messages.r6_no_anchor(SOURCE, LINE, "t.md#K1", "K1", TARGET, "k1")
    allowed = tree_scan("See [x](t.md#K1).", own(heading_anchors="allow"))
    expect(tree_scan("See [x](t.md#K1)."), 2, finding.render(), "stdout")
    expect(allowed, 2, finding.headline, "stdout")
    # a second `#` belongs to the fragment, as the document wrote it: `k1#x` is no anchor, named whole
    two = tree_scan("See [x](t.md#k1#x).")
    assert two.code == 2 and "RED: docs/notes/s.md:9: t.md#k1#x has no anchor 'k1#x'\n" in two.stdout, (
        two.stdout
    )


@item(34, "coverage decides whose links are judged; R9: territories that match no file are red in the scan")
def test_uncovered_targets() -> None:
    """Coverage decides whose links are judged: a link into an uncovered file must resolve, and
    which kind of anchor resolved it there is not this gate's to say. Territories that match nothing are R9,
    red→green."""
    only_source = own(territories=["*.md", "!" + TARGET])
    gone = messages.r5_no_target(SOURCE, LINE, "gone.md")
    expect(
        tree_scan("See [x](t.md#first-section).", only_source),
        0,
        "4 document(s) and 1 link(s) examined, 5 Markdown",
        "stdout",
    )
    expect(tree_scan("See [x](gone.md).", only_source), 2, gone.render(), "stdout")
    _dead_territories()


R9_LINES = (  # typed by hand; {} stands for the patterns
    "RED: constitution.yaml: const-referencing.territories {} matches no Markdown file git lists\n"
    "  why: a scan that examines no document checks no link, and its green would read as a checked tree\n"
    "  fix: correct the patterns, whose case counts, or remove the key, whose default is every Markdown file;"
    " where the first document is still to come, the red ends once git lists it\n"
)


def _dead_territories() -> None:
    """R9: the key set and the whole list matching no Markdown file git lists. Nothing is handed to the
    checker, so the broken link of the document is in no line."""
    nowhere = own(territories=["nowhere/**"])
    nothing = tree_scan("See [x](gone.md).", nowhere)
    red = (
        R9_LINES.format("['nowhere/**']")
        + "RED: 1 finding(s) — 0 document(s) and 0 link(s) examined, 5 Markdown file(s) scanned, 0 lane(s)\n"
        + SKILL_LINE
    )
    assert nothing.code == 2 and nothing.stdout == red and nothing.stderr == "", nothing
    beside = own(territories=["nowhere/**", "docs/notes/**"])  # one live pattern keeps the list silent
    expect(tree_scan("See [x](t.md#k1).", beside), 0, "2 document(s) and 1 link(s)", "stdout", "a live one")
    # a tree with no Markdown: the key absent is green; set, even to its default, it is red until a file comes
    for patch, code in ((None, 0), (own(territories=["*.md"]), 2)):
        consumer = H.fresh_consumer()
        shutil.rmtree(consumer.root / "docs")
        consumer.write("constitution.yaml", yaml.safe_dump({"module_prefix": "const-", **(patch or {})}))
        empty = scan(consumer)
        assert empty.code == code and (R9_LINES.format("['*.md']") in empty.stdout) == (code == 2), empty
        consumer.write("first.md", "# First\n")
        expect(scan(consumer), 0, "1 document(s)", "stdout", "once the first document is there")
    # governed_only leaves none of the matched files: R9 would be false there, and the count line says 0
    loose = {"docs/loose/l.md": note(body("See [x](gone.md)."), "note-l")}
    ungoverned = scan_of(loose, own(territories=["docs/loose/**"], governed_only=True))
    expect(ungoverned, 0, "0 document(s) and 0 link(s) examined, 4 Markdown", "stdout", "governed_only")
    unmatched = scan_of(loose, own(territories=[LONG_PATTERN], governed_only=True))
    expect(unmatched, 2, R9_LINES.format(f"[{LONG_SHOWN}]"), "stdout", "a dead list under governed_only, cut")
    # what a hook answers on a write does not change: the skip, before and after
    broken_link = {SOURCE: source("See [x](gone.md).")}
    skip = "docs/notes/s.md is not covered (const-referencing.territories)"
    expect(gate_on(Write(SOURCE, broken_link[SOURCE]), dials_patch=nowhere)[0], 0, skip, "stdout", "before")
    expect(after_write(SOURCE, broken_link, nowhere), 0, skip, "stdout", "after")


@item(35, "a lychee.toml and a .lycheeignore in the repository change nothing")
def test_owned_invocation() -> None:
    """Files by which a repository steers its own lychee change nothing here."""
    finding = messages.r5_no_target(SOURCE, LINE, "gone.md")
    stray = {"lychee.toml": 'exclude_path = ["docs"]\n', ".lycheeignore": "gone.md\n"}
    steered = tree_scan("See [x](gone.md).", more=stray)
    expect(steered, 2, finding.render(), "stdout")


@item(36, "links inside code are not checked")
def test_links_in_code_are_not_checked() -> None:
    expect(tree_scan("Shown: `[x](gone.md)`.\n\n```md\n[y](gone.md#a)\n```"), 0, "GREEN: ", "stdout")
    # a link-shaped text inside a code span hides the links after it from no one
    shown = "`[a](x.md)` [b](y.md)"
    found = links.find_links(shown, masking.mask(shown))
    assert [(link.text, link.destination) for link in found] == [("b", "y.md")]
    # a link spread over lines is blanked whole, its line breaks kept
    spread = "[a\nb](x.md)\nREQ 7\n"
    blanked = links.without_links(masking.mask(spread), links.find_links(spread, masking.mask(spread)))
    assert blanked == "  \n        \nREQ 7\n"


def path_with(lychee_script: str | None) -> dict[str, str]:
    """A PATH holding python3, git and dirname, and the given script as lychee — or none at all. The fake
    is started once before it is used (`fake_program`), so that its slow first start falls in no clock."""
    directory = H.scratch_dir()
    for tool in ("python3", "git", "dirname"):
        found = os.path.realpath(sys.executable) if tool == "python3" else shutil.which(tool)
        assert found, tool
        os.symlink(found, directory / tool)
    if lychee_script is not None:
        fake_program(directory / "lychee", lychee_script)
    return {"PATH": str(directory)}


def path_with_unstartable_lychee() -> dict[str, str]:
    """An executable lychee whose interpreter line names no program: found on PATH, raises OSError."""
    env = path_with(None)
    (Path(env["PATH"]) / "lychee").write_text("#!/no/such/interpreter\n")
    (Path(env["PATH"]) / "lychee").chmod(0o755)
    return env


def scan_with(env: dict[str, str]) -> Result:
    consumer = H.fresh_consumer()
    consumer.write(SOURCE, source("See [x](gone.md)."))
    return H.run_gate("", args=["--scan", str(consumer.root)], env=env)


@item(37, "absence: no lychee on PATH is a configuration failure with the install address")
def test_link_checker_absent() -> None:
    broken(scan_with(path_with(None)), messages.x1_no_lychee("0.24.2"))


@item(38, "a lychee below the floor, one with no version, one that exits 2 with no report")
def test_link_checker_unusable() -> None:
    usage = (
        'case "$1" in --version) echo "lychee 0.24.2";;'
        ' *) echo "error: unexpected argument" >&2; exit 2;; esac\n'
    )
    broken(
        scan_with(path_with('echo "lychee 0.23.0"\n')),
        messages.x2_lychee_too_old("0.24.2", "lychee 0.23.0"),
    )
    broken(scan_with(path_with("exit 0\n")), messages.x2_lychee_too_old("0.24.2", ""))
    broken_typed(  # typed by hand: a version that cannot be read
        scan_with(path_with("exit 0\n")),
        "BROKEN: const-referencing needs lychee 0.24.2 or newer, its version could not be read — fix: install"
        " a current one (https://lychee.cli.rs/installation/), then run the scan — until then no reference is"
        " checked for resolving",
    )
    broken(scan_with(path_with_unstartable_lychee()), messages.x2_lychee_too_old("0.24.2", ""))
    broken(scan_with(path_with(usage)), messages.x3_no_report("exit 2", "error: unexpected argument"))
    # a version probe that exits non-zero is read for what it said, not a defect
    broken(
        scan_with(path_with('case "$1" in --version) echo "lychee 0.23.0"; exit 1;; esac\n')),
        messages.x2_lychee_too_old("0.24.2", "lychee 0.23.0"),
    )
    # no report and nothing on stderr: the line has no parenthesis
    nothing = scan_with(path_with('case "$1" in --version) echo "lychee 0.24.2";; *) exit 3;; esac\n'))
    assert nothing.code == 1 and nothing.stderr.startswith(
        "BROKEN: lychee gave no report: exit 3 — fix: this is a defect"
    ), nothing.stderr
    # lychee's version output is several lines with a backslash: it only points, cut at 80, escaped
    broken_typed(
        scan_with(path_with("printf 'lychee 0.23.0\\nline\\\\two " + "w" * 90 + "\\n'\n")),
        "BROKEN: const-referencing needs lychee 0.24.2 or newer, found 'lychee 0.23.0\\nline\\\\two "
        + "w" * 57
        + "… [113 characters]' — fix: install a current one (https://lychee.cli.rs/installation/),"
        " then run the scan — until then no reference is checked for resolving",
    )
    # its first line of stderr is the diagnosis the fix asks to be reported: whole, escaped
    broken_typed(
        scan_with(
            path_with(
                'case "$1" in --version) echo "lychee 0.24.2";;'
                " *) printf '%s\\n' 'error: a\\b " + "e" * 90 + "' >&2; exit 2;; esac\n"
            )
        ),
        "BROKEN: lychee gave no report: exit 2 (error: a\\\\b " + "e" * 90 + ") — fix: this is a defect"
        " of the gate's invocation or of the installed lychee, not of the repository; run lychee"
        " --version and report both to whoever maintains the plugin — until then no reference is"
        " checked for resolving",
    )


# ------------------------------------------------------------------ coverage, and names outside Markdown

MENTION = {"pattern": r"\bnote-[a-z]+\b"}
LOOSE = "docs/loose/l.md"  # no policy of the shared consumer governs docs/loose/


@item(41, "governed_only: a document no policy governs is not covered")
def test_governed_only() -> None:
    """Under governed_only a document no policy governs is not covered."""
    files = {LOOSE: note(body("See [x](gone.md)."), "note-l"), SOURCE: source("See [x](gone.md).")}
    only = own(governed_only=True)
    governed = scan_of(files, only)
    loose_write = gate_on(Write(LOOSE, note(body(f"See `{OWNER_ID}`."), "note-l")), only)[0]
    skipped = shared.g1_green_skip(messages.g1_skip_not_covered(LOOSE))
    expect(governed, 2, messages.r5_no_target(SOURCE, LINE, "gone.md").headline, "stdout")
    expect(governed, 2, "1 finding(s)", "stdout")
    expect(scan_of(files), 2, "2 finding(s)", "stdout")
    expect(loose_write, 0, skipped, "stdout")
    expect(gate_on(wrote(body(f"See `{OWNER_ID}`.")), only)[0], 2, R2.render(), "stderr")


@pytest.mark.skipif(
    os.geteuid() == 0,
    reason="NOT EXERCISED: running as root, where a mode bit does not deny a read — 0 files examined",
)
@item(7, "governed_only: a policy nobody can read is C12.10 at the write, never a policy with no id")
def test_governed_only_policy_unreadable() -> None:
    """Under governed_only the gate reads the policies: a file where they live that nobody can read
    is C12.10 at the write, never a policy with no id and a verdict computed without it."""
    policy = "docs/policies/zz-unreadable.md"
    # a document no readable policy governs: the one verdict a policy with no id would leave standing
    loose = Write(LOOSE, note(body("No links."), "note-l"))
    _, root = gate_on(loose, own(governed_only=True), files={policy: NO_ENVELOPE})
    mode = (root / policy).stat().st_mode
    (root / policy).chmod(0o000)
    try:
        result = H.run_gate(event_json(root, loose))
    finally:
        (root / policy).chmod(mode)
    line = (
        f"BROKEN: {policy} is listed by git but cannot be read — fix: read the file to see the system's own"
        " reason, then repair what it names and run it again"
    )
    broken_first_line(result, line)
    first = f"exit 1, first stderr line: {line}"
    assert shared.c11_broken_count() in result.stderr, f"no count line after: {first}"


@item(45, "a negated pattern takes a tree out of the territory: !dir/**, not !dir/")
def test_a_tree_taken_out() -> None:
    """`!dir/**` after `*.md` leaves a tree uncovered; `!dir/` names the directory alone, and
    the files inside it still match — as the install note says."""
    files = {"vendor/deep/v.md": "[x](gone.md)\n", SOURCE: source("See [x](gone.md).")}
    expect(scan_of(files, claim(["*.md", "!vendor/**"])), 2, "1 finding(s)", "stdout")
    expect(scan_of(files, claim(["*.md", "!vendor/"])), 2, "2 finding(s)", "stdout")


@item(42, "governed_only without a root policy is C5 in every mode; the default needs none")
def test_governed_only_without_root() -> None:
    """governed_only with no root policy is a configuration failure in every mode — as the mover
    refuses — never a skip that lets a write through with nothing examined; by default none is needed."""
    rootless = yaml.safe_dump({"module_prefix": "const-", NAMESPACE: {"governed_only": True}})
    failure = (  # typed by hand
        "BROKEN: constitution.yaml: const-referencing.governed_only is set and no root_policy is named, so"
        " nobody can say which documents a policy governs — fix: name the root policy, or remove"
        " governed_only"
    )
    before, root = gate_on(VALID, raw_dials=rootless)
    consumer = H.fresh_consumer()
    consumer.write("constitution.yaml", rootless)
    consumer.write(VALID.target, VALID.text)
    after = H.run_gate(event_json(consumer.root, VALID, event=AFTER))
    scan = H.run_gate("", args=["--scan", str(root)])
    default, _ = gate_on(VALID, raw_dials="module_prefix: const-\n")
    broken(before, failure)
    broken(after, failure)
    broken(scan, failure)
    expect(default, 0, messages.g1_covered(), "stdout")


def mentions_over_odd_files() -> None:
    """A file that is not UTF-8 text is read with its odd bytes replaced, one nobody may read is passed over,
    and a NUL at the byte the sniff stops before marks no binary file. A file behind a folder nobody may
    search is the shared C12.10."""
    consumer = H.fresh_consumer()
    root = consumer.root
    consumer.write("constitution.yaml", dials_text(own(mentions=[MENTION])))
    consumer.write(SOURCE, source("x"))
    consumer.write("tools/ok.sh", "# see note-s\n")
    (root / "tools/latin.sh").write_bytes(b"caf\xe9 note-s\n")
    (root / "tools/edge.dat").write_bytes(b"a" * 8000 + b"\0")  # the NUL is the 8,001st byte: not sniffed
    (root / "tools/inside.dat").write_bytes(b"a" * 7999 + b"\0")
    locked = root / "tools/locked.sh"
    locked.write_text("# note-gone\n", encoding="utf-8")
    locked.chmod(0)
    try:
        result = H.run_gate("", args=["--scan", str(root)])
        listed = mentions.other_files(root)
    finally:
        locked.chmod(0o644)
    assert result.code == 0 and result.stdout == (
        "GREEN: const-referencing: 4 document(s) and 0 link(s) examined, 4 Markdown file(s) scanned,"
        " 0 lane(s), 1 mention pattern(s) over 4 other file(s)\n"
    ), result.stdout + result.stderr
    assert listed == [
        "constitution.yaml",
        "tools/edge.dat",
        "tools/latin.sh",
        "tools/ok.sh",
    ], listed
    # a file behind a folder nobody may search is no file passed over: the same failure on every Python
    # (Path.is_file raises there before 3.14 and returns False from 3.14 on)
    locked.unlink()  # readable again, its name would be a finding of its own
    shut = root / "tools/shut"
    shut.mkdir()
    (shut / "hidden.sh").write_text("# see note-s\n", encoding="utf-8")
    consumer.commit()  # git lists no untracked file in a folder it cannot search, on any Python
    shut.chmod(0)
    try:
        behind = H.run_gate("", args=["--scan", str(root)])
    finally:
        shut.chmod(0o755)
    broken_typed(
        behind,
        "BROKEN: tools/shut/hidden.sh is listed by git but cannot be read (Permission denied) — fix: repair"
        " what the brackets name — the system's own reason, which may lie in a folder above the path, or"
        " above the target of a link on it — then"
        " run it again",
    )
    # a committed link is never read, wherever it leads: one to a file behind such a folder is no failure
    (shut / "hidden.sh").unlink()
    consumer.commit()
    vault = H.scratch_dir() / "vault" / "shut"
    vault.mkdir(parents=True)
    (vault / "names.txt").write_text("note-gone\n", encoding="utf-8")
    (root / "tools/peek.txt").symlink_to(vault / "names.txt")
    consumer.commit()
    vault.chmod(0)
    try:
        linked = H.run_gate("", args=["--scan", str(root)])
    finally:
        vault.chmod(0o755)
    assert linked.code == 0 and "cannot be read" not in linked.stderr, linked.stdout + linked.stderr


def dead_mention_files() -> None:
    """R11, red→green: an entry whose `files` match none of the files the scan reads for mentions, each
    entry judged on its own."""
    files = {SOURCE: source("x"), "tools/check.sh": "# see note-gone\n", "tools/blob.bin": "note-zz\0"}

    def entry(*patterns: str) -> dict[str, object]:
        return {**MENTION, "files": list(patterns)}

    def of(position: int) -> str:
        return f"RED: constitution.yaml: const-referencing.mentions[{position}].files"

    red = scan_of(files, own(mentions=[entry("src/**")]))
    wanted = (  # typed by hand, whole
        "RED: constitution.yaml: const-referencing.mentions[1].files ['src/**'] matches no file the scan"
        " reads for mentions: one git lists that is no Markdown, no link and not binary\n"
        "  why: a mention that reads no file finds no dangling name, and its green would read as checked"
        " files\n"
        "  fix: correct the patterns, whose case counts, or remove files to read every such file; where the"
        " first such file the patterns match is still to come, the red ends once git lists it\n"
        "RED: 1 finding(s) — 4 document(s) and 0 link(s) examined, 4 Markdown file(s) scanned, 0 lane(s),"
        " 1 mention pattern(s) over 0 other file(s)\n" + SKILL_LINE
    )
    assert red.code == 2 and red.stdout == wanted and red.stderr == "", red
    # a live entry beside it hides nothing: one finding, the dead one's position, its long pattern cut; the
    # live one still reads
    two = red_lines(scan_of(files, own(mentions=[entry("tools/**"), entry(LONG_PATTERN)])).stdout)
    gone = "RED: tools/check.sh:1: 'note-gone' names a document no covered document carries as its id"
    assert len(two) == 3 and two[0].startswith(f"{of(2)} [{LONG_SHOWN}] matches") and two[1] == gone, two
    # a link, a binary file and a Markdown file are read for no mention: a pattern that reaches one alone
    consumer = H.fresh_consumer()
    for rel, text in files.items():
        consumer.write(rel, text)
    (consumer.root / "link.sh").symlink_to("tools/check.sh")
    for pattern in ("/link.sh", "*.bin", "*.md"):
        consumer.write("constitution.yaml", dials_text(own(mentions=[entry(pattern)])))
        reds = red_lines(scan(consumer).stdout)
        assert len(reds) == 2 and reds[0].startswith(of(1)), f"{pattern}: {reds}"
    # no finding: files absent, files [], a live pattern beside a dead one
    clean = {**files, "tools/check.sh": "# see note-s\n"}
    for mention in (MENTION, entry(), entry("src/**", "tools/**")):
        expect(scan_of(clean, own(mentions=[mention])), 0, "1 mention pattern(s)", "stdout", str(mention))
    # the files still to come: red before the first of them, green once git lists it
    tools = own(mentions=[entry("tools/**")])
    expect(scan_of({SOURCE: source("x")}, tools), 2, of(1), "stdout", "before")
    expect(
        scan_of({SOURCE: source("x"), "tools/a.sh": "x\n"}, tools), 0, "1 other file(s)", "stdout", "after"
    )


def findings_on_the_dials_come_first() -> None:
    """R9, R10 and R11 stand in this order, before the findings of the documents and the names."""
    dead = {
        "lanes": [{**LANE, "home": ["nowhere.md"]}],
        "mentions": [{**MENTION, "files": ["src/**"]}, MENTION],
    }
    files = {SOURCE: source("See [x](gone.md)."), "tools/check.sh": "# see note-s\n"}
    ns = "RED: constitution.yaml: const-referencing"
    of_the_dials = [f"{ns}.lanes[1].home", f"{ns}.mentions[1].files"]
    reds = red_lines(scan_of(files, own(**dead)).stdout)
    for line, opening in zip(
        reds, [*of_the_dials, "RED: docs/notes/s.md:9: link target gone.md"], strict=False
    ):
        assert line.startswith(opening), reds
    assert len(reds) == 4, reds
    # no document covered, so no id is known: the right name is an R8 too, after the R9 that is its cause
    reds = red_lines(scan_of(files, own(**dead, territories=["nowhere/**"])).stdout)
    named = "RED: tools/check.sh:1: 'note-s' names a document"
    for line, opening in zip(reds, [f"{ns}.territories", *of_the_dials, named], strict=False):
        assert line.startswith(opening), reds
    assert len(reds) == 5, reds


@item(
    43, "R8: a name outside Markdown no covered document carries; off by default. R11: files that match none"
)
def test_mentions_outside_markdown() -> None:
    files = {
        SOURCE: source("x"),
        "tools/check.sh": "# see note-s and note-gone\necho note-s\n",
        "tools/blob.bin": "note-zz\0",
    }
    finding = messages.r8_unknown_mention("tools/check.sh", 1, "note-gone")
    red = scan_of(files, own(mentions=[MENTION]))
    fixed = scan_of({**files, "tools/check.sh": "# see note-s\n"}, own(mentions=[MENTION]))
    # a line ends at "\n" alone: a form feed or U+2028 inside a line moves no line number
    odd = scan_of({**files, "tools/page.sh": "echo one\x0ctwo\n# page  note-lost\n"}, own(mentions=[MENTION]))
    expect(red, 2, finding.render(), "stdout")
    expect(red, 2, "1 finding(s)", "stdout")
    expect(odd, 2, messages.r8_unknown_mention("tools/page.sh", 2, "note-lost").render(), "stdout")
    expect(odd, 2, "2 finding(s)", "stdout")
    assert fixed.code == 0 and fixed.stdout == (
        "GREEN: const-referencing: 4 document(s) and 0 link(s) examined, 4 Markdown file(s) scanned,"
        " 0 lane(s), 1 mention pattern(s) over 2 other file(s)\n"
    ), fixed.stdout
    assert (
        "  fix: correct the name, or drop the mention and state the rule in words" in red.stdout.splitlines()
    )
    mentions_over_odd_files()
    expect(scan_of(files), 0, "GREEN: ", "stdout")
    dead_mention_files()
    findings_on_the_dials_come_first()


@item(44, "the dial failures of governed_only, heading_anchors and mentions are exit 1")
def test_mention_dial_failures() -> None:
    unclosed = messages.lane_pattern("missing ), unterminated subpattern at position 5")
    mention_fix = (  # the fix every mention failure ends in, typed by hand
        "write the entry as {pattern: <regular expression whose whole match is a document's id>};"
        " files: [<patterns>] is optional"
    )
    wrong: list[tuple[dict[str, object], Broken | str]] = [
        (  # typed by hand
            own(governed_only="yes"),
            "BROKEN: constitution.yaml: const-referencing.governed_only must be true or false — fix: write"
            " governed_only: true to cover only documents a policy governs, or remove the key",
        ),
        (own(heading_anchors="sometimes"), messages.c5_switch("heading_anchors")),
        (  # typed by hand
            own(mentions={"pattern": "x"}),
            "BROKEN: constitution.yaml: const-referencing.mentions must be a list of mention patterns —"
            " fix: write it as const-referencing: {mentions: [{pattern: <regular expression whose whole"
            " match is a document's id>}]}, or remove the key",
        ),
        (  # typed by hand
            own(mentions=["note"]),
            "BROKEN: constitution.yaml: entry 1 of const-referencing.mentions is not a mapping of pattern"
            f" and files — fix: {mention_fix}",
        ),
        (
            own(mentions=[{**MENTION, "names": "x"}]),
            messages.c5_mention(1, messages.mention_unknown_key("names")),
        ),
        (own(mentions=[{"files": ["src/**"]}]), messages.c5_mention(1, messages.lane_needs("pattern"))),
        (  # typed by hand
            own(mentions=[{**MENTION, "files": "src"}]),
            "BROKEN: constitution.yaml: entry 1 of const-referencing.mentions has files that is not a list"
            f" of path patterns — fix: {mention_fix}",
        ),
        (own(mentions=[{"pattern": "note-("}]), messages.c5_mention(1, unclosed)),
    ]
    for patch, failure in wrong:
        broken(gate_on(VALID, dials_patch=patch)[0], failure)
    broken_typed(  # a key with a line break is shown escaped: one line, typed by hand
        gate_on(VALID, dials_patch=own(mentions=[{**MENTION, "a\nb": 1}]))[0],
        "BROKEN: constitution.yaml: entry 1 of const-referencing.mentions carries the key 'a\\nb'; a mention"
        " holds pattern and files, and nothing else — fix: write the entry as {pattern: <regular expression"
        " whose whole match is a document's id>}; files: [<patterns>] is optional",
    )


# ------------------------------------------------------------------ after the write

AFTER = "PostToolUse"
BEFORE = "PreToolUse"


def after_write(
    written: str, files: dict[str, str], patch: dict[str, object] | None = None, event: str = AFTER
) -> Result:
    """The files are on disk, `written` among them, and the event says it was just written."""
    consumer = H.fresh_consumer()
    consumer.write("constitution.yaml", dials_text(patch))
    for rel, text in files.items():
        consumer.write(rel, text)
    return H.run_gate(event_json(consumer.root, Write(written, files[written]), event=event))


def after_count(rel: str, links: int, findings: int, cut: int | None = None) -> str:
    return "RED: " + messages.f9_after_write(rel, links, findings, cut)


@item(50, "after the write: the written document's own broken link, exit 2 on stderr; repaired, green")
def test_own_links_after_write() -> None:
    files = {TARGET: TARGET_TEXT, SOURCE: source("See [x](gone.md).")}
    finding = messages.r5_no_target(SOURCE, LINE, "gone.md")
    fixed = {TARGET: TARGET_TEXT, SOURCE: source("See [x](t.md#k1).")}
    expect(after_write(SOURCE, files), 2, finding.render(), "stderr")
    uncut = "RED: 1 link(s) of the whole tree examined, 1 finding(s) involve docs/notes/s.md"
    assert uncut in after_write(SOURCE, files).stderr.splitlines()
    expect(after_write(SOURCE, fixed), 0, messages.g1_covered(), "stdout")
    # the count line is what a later step reads: the path whole, escaped, over 80 characters
    expect(
        after_write(BS_RAW, {TARGET: TARGET_TEXT, BS_RAW: source("See [x](gone.md).")}),
        2,
        f"RED: 1 link(s) of the whole tree examined, 1 finding(s) involve {BS_SHOWN}",
        "stderr",
    )


@item(51, "after the write: a break the write causes in another document is reported")
def test_inbound_break_after_write() -> None:
    """The target is written without the anchor another document cites: the break is in the
    other file, and it is reported in the turn that causes it."""
    files = {TARGET: TARGET_TEXT.replace('<a id="k1"></a>\n', ""), SOURCE: source("See [x](t.md#k1).")}
    finding = messages.r6_no_anchor(SOURCE, LINE, "t.md#k1", "k1", TARGET, None)
    expect(after_write(TARGET, files), 2, finding.render(), "stderr")


@item(52, "after the write: an older break elsewhere is not repeated; the scan reports it")
def test_older_break_elsewhere_is_not_repeated() -> None:
    files = {
        TARGET: TARGET_TEXT,
        SOURCE: source("See [x](gone.md)."),
        "docs/notes/u.md": note("# U\n", "note-u"),
    }
    expect(after_write("docs/notes/u.md", files), 0, messages.g1_covered(), "stdout")
    expect(scan_of(files), 2, messages.r5_no_target(SOURCE, LINE, "gone.md").headline, "stdout")
    # an older break in a document that sorts before the written one does not end the reading: the written
    # document's own break is still reported, and it alone
    both = {**files, "docs/notes/a.md": note(body("See [x](gone-too.md)."), "note-a")}
    got = after_write(
        "docs/notes/z.md", {**both, "docs/notes/z.md": note(body("See [x](gone-z.md)."), "note-z")}
    )
    assert got.code == 2, got.stderr
    assert "RED: docs/notes/z.md:9: link target gone-z.md does not exist\n" in got.stderr, got.stderr
    assert "gone.md" not in got.stderr and "gone-too.md" not in got.stderr, got.stderr
    assert "RED: 3 link(s) of the whole tree examined, 1 finding(s) involve docs/notes/z.md\n" in got.stderr


@item(53, "after the write: a heading-derived anchor is reported")
def test_heading_anchor_after_write() -> None:
    files = {TARGET: TARGET_TEXT, SOURCE: source("See [x](t.md#first-section).")}
    finding = messages.r7_heading_anchor(SOURCE, LINE, "t.md#first-section", TARGET)
    expect(after_write(SOURCE, files), 2, finding.render(), "stderr")


@item(54, "after the write, severity warn: one JSON object naming the event")
def test_warn_after_write() -> None:
    files = {TARGET: TARGET_TEXT, SOURCE: source("See [x](gone.md).")}
    result = after_write(SOURCE, files, own(severity="warn"))
    try:
        loaded = json.loads(result.stdout)
    except ValueError:
        pytest.fail(f"stdout is not one JSON object: {result.stdout!r}")
    specific = loaded.get("hookSpecificOutput", {})
    ok = (
        result.code == 0
        and result.stderr == ""
        and specific.get("hookEventName") == AFTER
        and messages.r5_no_target(SOURCE, LINE, "gone.md").render() in specific.get("additionalContext", "")
        and after_count(SOURCE, 1, 1) in specific.get("additionalContext", "")
    )
    assert ok, str(result)


@item(55, "the lint is the pre-write handler's alone")
def test_lint_is_not_run_after_write() -> None:
    """A bare form is the pre-write handler's to block; after the write only the tree is read."""
    files = {SOURCE: source("See REQ-7.")}
    before = H.run_gate(event_json(H.fresh_consumer(SETUP).root, Write(SOURCE, files[SOURCE])))
    expect(after_write(SOURCE, files, LANES), 0, messages.g1_covered(), "stdout")
    expect(before, 2, "REQ-7", "stderr")


@item(56, "after the write: findings past the cap are counted, not printed")
def test_many_findings_are_cut() -> None:
    """Two caps: twenty findings, and no more characters than leave the count line inside what the
    platform passes on. Short findings meet the first, long ones the second."""
    short = " ".join(f"[x{n}](t.md#nope-{n})" for n in range(25))
    by_count = after_write(SOURCE, {TARGET: TARGET_TEXT, SOURCE: source(short)})
    long_ones = " ".join(f"[x{n}](gone-{n}-{'y' * 150}.md)" for n in range(25))
    by_size = after_write(SOURCE, {SOURCE: source(long_ones)})
    printed = by_size.stderr.count("RED: docs/")
    assert by_count.code == 2 and by_count.stderr.count("RED: docs/") == 20, (
        "short findings: not twenty printed"
    )
    short_line = (
        "RED: 25 link(s) of the whole tree examined, 25 finding(s) involve docs/notes/s.md"
        " — the first 20 shown"
    )
    assert short_line in by_count.stderr.splitlines(), "short findings: the count line"
    assert by_size.code == 2 and 0 < printed < 20, f"long findings: {printed} printed"
    long_line = (
        "RED: 25 link(s) of the whole tree examined, 25 finding(s) involve docs/notes/s.md"
        f" — the first {printed} shown"
    )
    assert long_line in by_size.stderr.splitlines(), "long findings: the count line"
    assert len(by_size.stderr) < 10000, f"long findings: {len(by_size.stderr)} characters"


@item(57, "after the write: a file that is not there is a visible skip")
def test_file_gone_after_write() -> None:
    consumer = H.fresh_consumer()
    result = H.run_gate(event_json(consumer.root, Write(SOURCE, source("x")), event=AFTER))
    expect(result, 0, shared.g1_green_skip(shared.g1_skip_gone(SOURCE)), "stdout")


@item(58, "an event the gate is not wired to is a configuration failure")
def test_unknown_event() -> None:
    files = {SOURCE: source("See [x](gone.md).")}
    broken_typed(  # a name holding a line break stays on one line, the break shown escaped
        after_write(SOURCE, files, event="Notif\nication"),
        "BROKEN: hook input names the event 'Notif\\nication', which this gate is not wired to — fix: wire"
        " the gate to PreToolUse and PostToolUse on Write|Edit, as the plugin's hooks file does; to check a"
        " repository by hand run it with --scan [<dir>]",
    )
    broken(after_write(SOURCE, files, event="Notification"), messages.c12_event("Notification"))


@item(59, "absence after the write: no lychee is exit 1 with the install address")
def test_lychee_absent_after_write() -> None:
    consumer = H.fresh_consumer()
    consumer.write(SOURCE, source("See [x](gone.md)."))
    event = event_json(consumer.root, Write(SOURCE, source("See [x](gone.md).")), event=AFTER)
    broken(H.run_gate(event, env=path_with(None)), messages.x1_no_lychee("0.24.2"))


# ------------------------------------------------------------------ the mover

MOVER = SCRIPTS / "move-document.sh"
OLD, NEW = "docs/notes/one.md", "docs/moved/deep/first.md"
ONE = note(
    '# One\n\n<a id="k1"></a>\n'
    "See [sib](two.md#k2), [self](one.md#k1), [here](#k1) and [up](../../constitution.yaml).\n",
    "note-one",
)
TWO = note(
    '# Two\n\n<a id="k2"></a>\n'
    "Back to [note-one](one.md#k1), [r] and `[shown](one.md)`. Once docs/notes/one.md.\n\n[r]: one.md\n",
    "note-two",
)
ONE_MOVED = (
    "See [sib](../../notes/two.md#k2), [self](first.md#k1), [here](#k1) and [up](../../../constitution.yaml)."
)
TWO_REPAIRED = (
    "Back to [note-one](../moved/deep/first.md#k1), [r] and `[shown](one.md)`. Once docs/notes/one.md."
)


def moving_consumer() -> Consumer:
    consumer = H.fresh_consumer(
        (Write(OLD, ONE), Write("docs/notes/two.md", TWO), Write("tools/x.sh", f"# see {OLD}\n"))
    )
    return consumer


def mover(consumer: Consumer, *arguments: str, cwd: str = "", env: dict[str, str] | None = None) -> Result:
    done = subprocess.run(
        [H.sh, str(MOVER), *arguments],
        cwd=consumer.root / cwd,
        capture_output=True,
        text=True,
        env=H.environment(env),
        check=False,
    )
    return Result(done.returncode, done.stdout, done.stderr)


def scan(consumer: Consumer) -> Result:
    return H.run_gate("", args=["--scan", str(consumer.root)])


def tree_state(consumer: Consumer) -> str:
    done = subprocess.run(
        ["git", "status", "--porcelain"], cwd=consumer.root, capture_output=True, text=True, check=True
    )
    return done.stdout


@item(60, "the move's red→green: git mv alone leaves the scan red, the act leaves it green")
def test_move_red_green() -> None:
    """Red is the tree after git mv alone; green is the tree after the act."""
    by_git = moving_consumer()
    (by_git.root / NEW).parent.mkdir(parents=True)
    by_git.git("mv", OLD, NEW)
    red = scan(by_git)
    acted = moving_consumer()
    patch, log = git_patch(H)  # the mover is an act: none of its git calls carries a clock
    done = mover(acted, "notes/one.md", "moved/deep/first.md", cwd="docs", env=patch)
    first, two = (acted.root / NEW).read_text(), (acted.root / "docs/notes/two.md").read_text()
    expect(red, 2, messages.r5_no_target("docs/notes/two.md", 11, "one.md#k1").headline, "stdout")
    expect(done, 0, messages.v1_moved(OLD, NEW), "stdout")
    expect(done, 0, messages.v2_rewrote("docs/notes/two.md", 2), "stdout")
    expect(done, 0, messages.v2_rewrote(NEW, 3), "stdout")
    expect(done, 0, messages.v4_count(2, 5, 2), "stdout")
    expect(done, 0, "GREEN: const-referencing: ", "stdout")
    assert ONE_MOVED in first, f"the moved document's own links: {first}"
    assert TWO_REPAIRED in two and "[r]: ../moved/deep/first.md" in two, f"inbound links: {two}"
    expect(scan(acted), 0, "GREEN: ", "stdout")
    no_clock(git_timeouts(log))
    # a document at the top of the repository is reached without a `../`, and reaches down the same way
    root_move = moving_consumer()
    root_move.write("README.md", "# R\n\nSee [one](docs/notes/one.md).\n")
    root_move.commit()
    to_root = mover(root_move, OLD, "one.md")
    expect(to_root, 0, "GREEN: ", "stdout")
    assert "See [one](one.md).\n" in (root_move.root / "README.md").read_text()
    moved_text = (root_move.root / "one.md").read_text()
    assert (
        "See [sib](docs/notes/two.md#k2), [self](one.md#k1), [here](#k1) and [up](constitution.yaml)."
        in moved_text
    ), moved_text
    assert "Back to [note-one](../../one.md#k1)" in (root_move.root / "docs/notes/two.md").read_text()
    _moves_that_empty_a_list()


def _moves_that_empty_a_list() -> None:
    """A move that takes the last file out of a list of patterns: the act prints its own lines, the scan that
    closes it is red by R9, R10 or R11, and the file stays moved."""
    only = Write("guide/one.md", "# One\n")
    home = own(lanes=[{**LANE, "home": ["guide/**"]}])
    read = own(mentions=[{**MENTION, "files": ["guide/*.sh"]}])
    for dials, written, new, named in (
        (own(territories=["guide/**"]), only, "other/one.md", "territories ['guide/**']"),
        (home, only, "other/one.md", "lanes[1].home ['guide/**']"),
        (read, Write("guide/x.sh", "true\n"), "other/x.sh", "mentions[1].files ['guide/*.sh']"),
    ):
        consumer = H.fresh_consumer((written, Write("constitution.yaml", dials_text(dials))))
        expect(scan(consumer), 0, "GREEN: ", "stdout", f"before the move: {named}")
        done = mover(consumer, written.target, new)
        reds = red_lines(done.stdout)
        assert done.code == 2 and len(reds) == 2, f"{named}: {done}"
        assert reds[0].startswith(f"RED: constitution.yaml: const-referencing.{named} matches no "), reds
        assert done.stdout.startswith(f"MOVED: {written.target} → {new}\n0 file(s) rewritten, "), done.stdout
        assert (consumer.root / new).exists() and not (consumer.root / written.target).exists(), named


@item(61, "the mover lists what names the old path and changes none of it")
def test_mentions_are_listed_not_changed() -> None:
    acted = moving_consumer()
    done = mover(acted, OLD, NEW)
    script = (acted.root / "tools/x.sh").read_text()
    # a Markdown file outside coverage is a text file git lists: read, by either name, like a script
    outside = moving_consumer()
    outside.write("constitution.yaml", dials_text(own(territories=["docs/**"])))
    outside.write("other/readme.md", f"# Readme\nSee {OLD}.\nOr ../{OLD}.\n")
    outside.write("tools/y.sh", f"cat ../{OLD}\n")
    # a line ends at "\n" alone: a form feed inside an earlier line, or before the name, moves no number
    outside.write("tools/z.sh", f"echo one\x0ctwo\ncat\x0c ../{OLD}\n")
    outside.commit()
    listed = mover(outside, OLD, NEW)
    expect(done, 0, "MENTION: docs/notes/two.md:11: ", "stdout")
    expect(done, 0, f"MENTION: tools/x.sh:1: '# see {OLD}' names the old path outside a link", "stdout")
    assert script == f"# see {OLD}\n", "the script was not rewritten"
    expect(listed, 0, f"MENTION: other/readme.md:2: 'See {OLD}.' names the old path", "stdout")
    expect(listed, 0, f"MENTION: other/readme.md:3: 'Or ../{OLD}.' names the old path", "stdout")
    expect(listed, 0, f"MENTION: tools/y.sh:1: 'cat ../{OLD}' names the old path", "stdout")
    expect(listed, 0, f"MENTION: tools/z.sh:2: 'cat\x0c ../{OLD}' names the old path", "stdout")
    assert (outside.root / "other/readme.md").read_text() == f"# Readme\nSee {OLD}.\nOr ../{OLD}.\n", (
        "the uncovered Markdown file was not rewritten"
    )
    # the destination of a link is no mention, whether or not the mover rewrites it: here it does not
    shielded = moving_consumer()
    shielded.write("constitution.yaml", dials_text(own(territories=["docs/**"])))
    shielded.write("other/o.md", "# O\n\nSee [one](../docs/notes/one.md).\n")
    shielded.commit()
    after = mover(shielded, OLD, NEW)
    assert after.code == 0 and "other/o.md" not in after.stdout, after.stdout
    assert (shielded.root / "other/o.md").read_text() == "# O\n\nSee [one](../docs/notes/one.md).\n"


@item(62, "the fix R5 teaches, pasted as printed, repairs a move made by hand")
def test_repair_after_a_hand_move() -> None:
    """The fix R5 teaches is followed as printed, with the two paths filled in."""
    consumer = moving_consumer()
    (consumer.root / NEW).parent.mkdir(parents=True)
    consumer.git("mv", OLD, NEW)
    taught = scan(consumer).stdout
    command = messages.mover_command("--moved", "<old path>", "<new path>")
    if command not in taught:
        pytest.fail(f"the scan did not teach {command!r}: {taught}")
    typed = command.replace("<old path>", OLD).replace("<new path>", NEW)
    done = subprocess.run(  # noqa: S602 — the point is to run the line as a reader would paste it
        typed, shell=True, cwd=consumer.root, capture_output=True, text=True, env=H.environment(), check=False
    )
    assert done.returncode == 0 and "GREEN: " in done.stdout, (
        f"exit {done.returncode}: {done.stdout}{done.stderr}"
    )
    expect(scan(consumer), 0, "GREEN: ", "stdout")


@item(63, "the fix R3 teaches, pasted as printed, repairs id links from the envelopes")
def test_repair_by_ids() -> None:
    """The fix R3 teaches is followed as printed: no path is given, the envelopes say where."""
    consumer = moving_consumer()
    (consumer.root / NEW).parent.mkdir(parents=True)
    consumer.git("mv", OLD, NEW)
    two = TWO.replace(", [r]", "").replace("[r]: one.md\n", "")
    consumer.write(
        "docs/notes/two.md",
        two + '\n<a href="one.md#k1">\nnote-one\n</a> and <a href="one.md">`note-one`</a>.\n',
    )
    blocked, _ = gate_on(Write(DOC, note(body(f"See [{OWNER_ID}](../policies/root-policy.md)."))))
    command = messages.mover_command("--ids")
    if command not in blocked.stderr:
        pytest.fail(f"R3 did not teach {command!r}: {blocked.stderr}")
    done = subprocess.run(  # noqa: S602 — as above
        command,
        shell=True,
        cwd=consumer.root,
        capture_output=True,
        text=True,
        env=H.environment(),
        check=False,
    )
    two = (consumer.root / "docs/notes/two.md").read_text()
    assert "[note-one](../moved/deep/first.md#k1)" in two, f"the id link: {two}"
    moved = "../moved/deep/first.md"
    href = f'<a href="{moved}#k1">\nnote-one\n</a> and <a href="{moved}">`note-one`</a>.'
    assert href in two, f"the href links: {two}"
    assert messages.v2_rewrote("docs/notes/two.md", 3) in done.stdout, done.stdout + done.stderr


@item(68, "the id repair leaves alone an id two documents carry")
def test_id_repair_leaves_an_ambiguous_id_alone() -> None:
    """Two documents under one id: the envelopes do not say which is meant, so nothing is guessed."""
    consumer = H.fresh_consumer(
        (
            Write("docs/notes/p.md", note("# P\n", "note-twin")),
            Write("docs/notes/q.md", note("# Q\n", "note-twin")),
            Write(SOURCE, source("See [note-twin](t.md).")),
            Write(TARGET, TARGET_TEXT),
        )
    )
    done = mover(consumer, "--ids")
    kept = "See [note-twin](t.md)." in (consumer.root / SOURCE).read_text()
    assert kept and messages.v4_count(0, 0, 0) in done.stdout, done.stdout + done.stderr
    # --ids moves nothing, so its first line is the count, typed by hand, never a MOVED line
    counted = "0 file(s) rewritten, 0 link(s), 0 mention(s) listed; the whole tree is checked next"
    assert done.stdout.splitlines()[:1] == [counted], done.stdout
    # the letters round a link's text are the text's own: `Xnote-oneX` is no id, though `note-one` is one
    letters = moving_consumer()
    unchanged = "See [Xnote-oneX](gone.md) and [Xnote-one](gone.md) and [note-oneX](gone.md).\n"
    letters.write("docs/notes/three.md", note("# T\n\n" + unchanged, "note-three"))
    letters.commit()
    mover(letters, "--ids")
    assert unchanged in (letters.root / "docs/notes/three.md").read_text()


@item(64, "every refusal of the mover is exit 1 and changes nothing")
def test_refusals_change_nothing() -> None:
    consumer = moving_consumer()
    before = tree_state(consumer)
    refused = [
        (mover(consumer, "docs/notes/none.md", NEW), messages.v5_not_listed("docs/notes/none.md")),
        (mover(consumer, OLD, "docs/notes/two.md"), messages.v5_target_exists("docs/notes/two.md")),
        (mover(consumer, OLD, OLD), messages.v5_same(OLD)),
        (mover(consumer, "--moved", OLD, NEW), messages.v5_not_moved(OLD, NEW)),
        (mover(consumer, OLD, "../outside.md"), messages.v5_outside("../outside.md")),
        (mover(consumer, OLD), messages.v5_usage("1 path(s) given")),
        (mover(consumer, "--ids", OLD, NEW), messages.v5_usage("2 path(s) given")),
        (mover(consumer, "--help"), messages.v5_usage("unrecognized arguments: --help")),
    ]
    for result, failure in refused:
        broken_first_line(result, failure.render())
    for result, _ in refused:
        assert messages.v4_nothing_changed() in result.stderr, "no closing line"
    assert tree_state(consumer) == before, "a refusal changed the tree"
    # a path the reader opens is whole, escaped; an argument that only says which one is wrong is cut at 80
    odd = moving_consumer()
    odd.write(HOOK_RAW, note("# W\n", "note-w"))
    odd.commit()
    odd_before = tree_state(odd)
    moved_to = "docs/m\\nx\\\\y" + "m" * 80 + ".md"  # the new path, never made: whole
    typed = [
        (
            mover(odd, "docs/notes/n\nx\\y" + "n" * 80 + ".md", NEW),
            "BROKEN: docs/notes/n\\nx\\\\y"
            + "n" * 80
            + ".md is not a file git lists — fix: name a file of this"
            " repository, by its path from where you stand",
        ),
        (
            mover(odd, OLD, HOOK_RAW),
            f"BROKEN: {HOOK_SHOWN} already exists — fix: choose a path that is free, or move what lies there"
            " first",
        ),
        (
            mover(odd, HOOK_RAW, HOOK_RAW),
            f"BROKEN: {HOOK_SHOWN} would move onto itself — fix: name two different paths",
        ),
        (
            mover(odd, "--moved", HOOK_RAW, "docs/m\nx\\y" + "m" * 80 + ".md"),
            f"BROKEN: --moved says the move was made by hand, yet {HOOK_SHOWN} still exists or {moved_to}"
            " does not — fix: to make the move and repair the links in one act, run it without --moved",
        ),
        (
            mover(odd, OLD, "../q\nr\\s" + "o" * 90),
            "BROKEN: ../q\\nr\\\\s" + "o" * 72 + "… [98 characters] lies outside the repository — fix: name a"
            " path inside it",
        ),
        (
            mover(odd, "--zz\nz\\" + "u" * 90),
            "BROKEN: misinvocation: unrecognized arguments: --zz\\nz\\\\"
            + "u" * 49
            + "… [121 characters] — fix:"
            " run it with <old path> <new path> to move a file and repair the links; --moved <old path> <new"
            " path> after a move made by hand; --ids to point every link whose text is a document's id at"
            " that document",
        ),
    ]
    for result, line in typed:
        broken_first_line(result, line)
    assert tree_state(odd) == odd_before, "a refusal of a long path changed the tree"
    # the refusals that look at git and at the two paths: each asked before anything moves, each typed by hand
    more = moving_consumer()
    more.write("docs/notes/untracked.md", "# U\n")  # on disk, no git file
    more_before = tree_state(more)
    not_listed = (
        "is not a file git lists — fix: name a file of this repository, by its path from where you stand"
    )
    not_moved = (
        "BROKEN: --moved says the move was made by hand, yet {old} still exists or {new} does not — fix: to"
        " make the move and repair the links in one act, run it without --moved"
    )
    unknown = (
        "BROKEN: misinvocation: unrecognized arguments: {given} — fix: run it with <old path> <new path> to"
        " move a file and repair the links; --moved <old path> <new path> after a move made by hand; --ids to"
        " point every link whose text is a document's id at that document"
    )
    typed_more = [
        (
            mover(more, "docs/notes/untracked.md", "docs/notes/u2.md"),
            f"BROKEN: docs/notes/untracked.md {not_listed}",
        ),
        (mover(more, "docs/notes", "docs/other"), f"BROKEN: docs/notes {not_listed}"),
        (
            mover(more, "--moved", "docs/notes/none.md", "docs/notes/nothing.md"),
            not_moved.format(old="docs/notes/none.md", new="docs/notes/nothing.md"),
        ),
        (
            mover(more, "--moved", OLD, "docs/notes/two.md"),
            not_moved.format(old=OLD, new="docs/notes/two.md"),
        ),
        (mover(more, "--id"), unknown.format(given="--id")),
        (mover(more, "--mov", OLD, NEW), unknown.format(given="--mov")),
    ]
    for result, line in typed_more:
        broken_first_line(result, line)
        assert STOPPED_NOTHING in result.stderr.splitlines(), result.stderr
    assert tree_state(more) == more_before, "a refusal changed the tree"
    refused_unreachable()


def refused_unreachable() -> None:
    """A path the mover was given behind a folder nobody may search is a refusal of its own, typed whole,
    on every Python: never read as absent, never a defect line. Path.exists and Path.is_file raise there
    before 3.14 and return False from 3.14 on, where --moved went on as if the old file were gone. As root
    a mode bit denies nothing, and these cases are not exercised."""
    if os.geteuid() == 0:
        return  # NOT EXERCISED: running as root, where a mode bit does not deny a search
    unreachable = (  # typed by hand
        "BROKEN: {path} cannot be reached (Permission denied), so nobody can say whether it is there — fix:"
        " repair what the brackets name — the system's own reason, which may lie in a folder above the path,"
        " or above the target of a link on it — then run the mover again"
    )
    shut = "docs/shut"

    def by_hand(c: Consumer) -> None:  # moved by hand out of the shut folder, and a file there again
        c.git("mv", f"{shut}/one.md", "docs/notes/three.md")
        c.write(f"{shut}/one.md", ONE)

    cases: list[tuple[str, Callable[[Consumer], None], tuple[str, ...], str]] = [
        (
            "--moved, the old path",
            by_hand,
            ("--moved", f"{shut}/one.md", "docs/notes/three.md"),
            f"{shut}/one.md",
        ),
        # a file the move would move, or a folder it would move into, that holds no Markdown: a document there
        # is the shared listing's C12.10 first, a stated failure too
        (
            "a move, the file to move",
            lambda c: None,
            (f"{shut}/keep.txt", "docs/keep.txt"),
            f"{shut}/keep.txt",
        ),
        ("a move, the new path", lambda c: None, (OLD, f"{shut}/two.md"), f"{shut}/two.md"),
    ]
    for name, setup, arguments, path in cases:
        kept = Write(f"{shut}/one.md", ONE) if setup is by_hand else Write(f"{shut}/keep.txt", "kept\n")
        consumer = H.fresh_consumer((Write(OLD, ONE), Write("docs/notes/two.md", TWO), kept))
        setup(consumer)
        before = tree_state(consumer)
        folder = consumer.root / shut
        folder.chmod(0o000)
        try:
            done = mover(consumer, *arguments)
        finally:
            folder.chmod(0o755)
        assert (done.code, done.stdout, done.stderr) == (
            1,
            "",
            unreachable.format(path=path) + "\n" + STOPPED_NOTHING + "\n",
        ), f"{name}: {done}"
        assert tree_state(consumer) == before, f"{name}: a refusal changed the tree"
    # a name too long for the system: no permission is at fault, and the fix points at the reason, naming no
    # cause; as the new file's name in a folder that exists, and as a folder the move would make
    long_name = "x" * 300
    too_long = (  # typed by hand
        "BROKEN: {path} cannot be reached (File name too long), so nobody can say whether it is there — fix:"
        " repair what the brackets name — the system's own reason, which may lie in a folder above the path,"
        " or above the target of a link on it — then run the mover again"
    )
    for new in (f"docs/{long_name}.md", f"docs/{long_name}/b.md"):
        consumer = moving_consumer()
        before = tree_state(consumer)
        done = mover(consumer, OLD, new)
        assert (done.code, done.stdout, done.stderr) == (
            1,
            "",
            too_long.format(path=new) + "\n" + STOPPED_NOTHING + "\n",
        ), f"{new[:20]}…: {done}"
        assert tree_state(consumer) == before, "a refusal changed the tree"


@item(65, "with no dials file the mover refuses before it moves")
def test_mover_without_dials() -> None:
    consumer = moving_consumer()
    (consumer.root / "constitution.yaml").unlink()
    result = mover(consumer, OLD, NEW)
    broken_first_line(result, messages.v5_no_dials(str(consumer.root)).render())
    # the root is a path the reader goes to: whole, escaped, over 80 characters
    parent = H.scratch_dir()
    odd = Consumer(parent / WEIRD_DIR).build()
    odd.write(OLD, ONE)
    odd.commit()
    (odd.root / "constitution.yaml").unlink()
    broken_first_line(
        mover(odd, OLD, NEW),
        f"BROKEN: no constitution.yaml in {parent}/{WEIRD_DIR_SHOWN}: the check that proves a move cannot run"
        " — fix: create constitution.yaml at the repository's top — a file that holds only module_prefix:"
        " const- is enough",
    )
    assert (consumer.root / OLD).exists(), result.stdout + result.stderr


@item(66, "the mover exits with the scan's verdict")
def test_mover_ends_red_when_the_tree_is() -> None:
    consumer = moving_consumer()
    consumer.write("docs/notes/three.md", note(body("See [x](gone.md)."), "note-three"))
    expect(
        mover(consumer, OLD, NEW),
        2,
        messages.r5_no_target("docs/notes/three.md", LINE, "gone.md").headline,
        "stdout",
    )


GOLDEN_MOVER = [
    f"MOVED: {OLD} → {NEW}",
    "REWROTE: docs/notes/two.md: 2 link(s)",
    "MENTION: docs/notes/two.md:11: 'Back to [note-one](../moved/deep/first.md#k1), [r] and"
    " `[shown](one.md)`. Once d… [97 characters]' names the old path outside a link — read it and"
    " decide; nothing was changed",
    "MENTION: tools/x.sh:1: '# see docs/notes/one.md' names the old path outside a link — read it and"
    " decide; nothing was changed",
    "2 file(s) rewritten, 5 link(s), 2 mention(s) listed; the whole tree is checked next",
]


@item(67, "golden lines of the mover, typed by hand")
def test_golden_mover_lines() -> None:
    out = mover(moving_consumer(), OLD, NEW).stdout
    refused = mover(moving_consumer(), OLD, "docs/notes/two.md").stderr
    missing = [line for line in GOLDEN_MOVER if line not in out.splitlines()]
    wanted = (
        "BROKEN: docs/notes/two.md already exists — fix: choose a path that is free, or move what lies"
        " there first\nBROKEN: the move could not run — nothing was changed"
    )
    if wanted not in refused:
        missing.append(wanted)
    # paths over 80 characters with a backslash: every path whole, escaped; the line that only points at
    # a mention is cut at 80 with the cut said
    odd = moving_consumer()
    odd.write(BS_RAW, note(body("See [o](one.md)."), "note-w"))
    odd_script = "tools/w\\x" + "t" * 80 + ".sh"
    odd.write(odd_script, "# see " + OLD + " a\\b " + "t" * 90 + "\n")
    odd.commit()
    odd_out = mover(odd, BS_RAW, "docs/notes/n\\x" + "n" * 80 + ".md").stdout.splitlines()
    moved = mover(odd, OLD, NEW).stdout.splitlines()
    for hand_typed in (
        f"MOVED: {BS_SHOWN} → docs/notes/n\\\\x" + "n" * 80 + ".md",
        "REWROTE: docs/notes/n\\\\x" + "n" * 80 + ".md: 1 link(s)",
    ):
        if hand_typed not in odd_out + moved:
            missing.append(hand_typed)
    mention = (
        "MENTION: tools/w\\\\x"
        + "t" * 80
        + ".sh:1: '# see docs/notes/one.md a\\\\b "
        + "t" * 52
        + "… [118 characters]' names the old path outside a link — read it and decide; nothing was changed"
    )
    if mention not in moved:
        missing.append(mention)
    assert not missing, f"not found: {missing}"


# ------------------------------------------------------------------ the plugin's other parts

PLUGIN = SCRIPTS.parent
# the session-start pointer to the skill, and the context a subagent starts with, typed by hand
POINTER = (
    "const-referencing (advisory): before writing a link between documents, adding a section or a row"
    " that others will cite, or moving, renaming or deleting a document, load the skill"
    " const-referencing:referencing.\n"
)
CHAT_RULE = (
    "const-referencing (advisory): in chat, write every reference to a file, a section or a document as a"
    " markdown link wherever the file exists. A number, letter or key is a handle local to its message,"
    " decision or session: when a cite crosses that boundary, name the message or decision it came from.\n"
)


@item(
    70,
    "hooks.json: five handlers in the exec form, scripts present, explicit timeouts; the waits of a"
    " check after a write fit the hook's budget, and a check before a write waits for no link checker",
)
def test_hooks_file() -> None:
    """Five handlers, each in the exec form with an explicit timeout: both tool events run the
    gate's one entry point, which tells them apart by the event's name; the session start has two,
    the chat rule and the pointer to the skill, and the subagent start one, the pointer with
    `--subagent`. The module's own waits in one hook run fit the hook's budget the gate declares
    (`GATE.hook_seconds`): the check after a write waits for the version probe, then for the run, one
    after the other; the check before a write runs no link checker and waits for none of them. The
    handlers' timeouts hold that budget and `LEFT_FOR_THE_REST`, which the shared item S165 ties; the
    printers run no child process."""
    hooks = json.loads((PLUGIN / "hooks" / "hooks.json").read_text())["hooks"]
    gate = ["${CLAUDE_PLUGIN_ROOT}/scripts/check-references.sh"]
    rule = ["${CLAUDE_PLUGIN_ROOT}/scripts/print-chat-rule.sh"]
    pointer = ["${CLAUDE_PLUGIN_ROOT}/scripts/print-skill-pointer.sh"]
    wanted: dict[str, list[tuple[str | None, list[str]]]] = {
        "PreToolUse": [("Write|Edit", gate)],
        "PostToolUse": [("Write|Edit", gate)],
        "SessionStart": [(None, rule), (None, pointer)],
        "SubagentStart": [(None, [*pointer, "--subagent"])],
    }
    problems = [name for name in wanted if name not in hooks] + [name for name in hooks if name not in wanted]
    for name, expected in wanted.items():
        groups = hooks.get(name, [])
        if len(groups) != len(expected):
            problems.append(f"{name}: {len(groups)} groups, {len(expected)} wanted")
            continue
        for group, (matcher, args) in zip(groups, expected, strict=True):
            handler = group["hooks"][0]
            right = (
                len(group["hooks"]) == 1
                and group.get("matcher") == matcher
                and handler.get("type") == "command"
                and handler.get("command") == "sh"
                and handler.get("args") == args
                and isinstance(handler.get("timeout"), int)
                and all((SCRIPTS / Path(arg).name).is_file() for arg in args if not arg.startswith("--"))
            )
            if not right:
                problems.append(f"{name}: {group}")
    own = lychee.VERSION_SECONDS + lychee.HOOK_SECONDS  # the check after a write; before a write: none
    if own > start.GATE.hook_seconds:
        problems.append(
            f"PostToolUse: version probe {lychee.VERSION_SECONDS} s + run {lychee.HOOK_SECONDS} s = {own} s"
            f" is over the hook's budget of {start.GATE.hook_seconds:g} s"
        )
    assert not problems, str(problems)


@item(
    8,
    "the pointer to the skill is printed as typed here at session start and as a subagent's context,"
    " of the size MODULE.md states, naming a skill that exists",
)
def test_skill_pointer() -> None:
    """The pointer to the skill, run through `sh`: exit 0, the line as typed here and nothing on
    stderr; with `--subagent`, one JSON object whose `hookSpecificOutput` is exactly the event's
    name and the line as `additionalContext`. The line's size is the one MODULE.md states, and
    the qualified skill name in it names a folder under `skills/`."""
    plain = subprocess.run(
        [H.sh, str(SCRIPTS / "print-skill-pointer.sh")],
        input="{}",
        capture_output=True,
        text=True,
        check=False,
    )
    if plain.returncode != 0 or plain.stdout != POINTER or plain.stderr != "":
        pytest.fail(repr(plain))
    sub = subprocess.run(
        [H.sh, str(SCRIPTS / "print-skill-pointer.sh"), "--subagent"],
        input="{}",
        capture_output=True,
        text=True,
        check=False,
    )
    if sub.returncode != 0 or sub.stderr != "" or not sub.stdout.endswith("\n"):
        pytest.fail(repr(sub))
    answer = json.loads(sub.stdout)
    wanted = {
        "hookSpecificOutput": {"hookEventName": "SubagentStart", "additionalContext": POINTER.rstrip("\n")}
    }
    if answer != wanted or sub.stdout.count("\n") != 1:
        pytest.fail(f"the subagent's answer is {answer!r}")
    size = len(POINTER) - 1
    stated = re.search(r"pointer line, ([\d,]+) characters", (PLUGIN.parent / "MODULE.md").read_text())
    if not stated or int(stated.group(1).replace(",", "")) != size:
        pytest.fail(f"MODULE.md states another size than {size}")
    named = re.search(r"load the skill (const-referencing):([a-z-]+)\.", POINTER)
    if not named or not (PLUGIN / "skills" / named.group(2) / "SKILL.md").is_file():
        pytest.fail("the skill the line names is no folder under skills/")


@item(71, "the always-on rule is printed as typed here, and nothing else")
def test_chat_rule() -> None:
    done = subprocess.run(
        [H.sh, str(SCRIPTS / "print-chat-rule.sh")], input="{}", capture_output=True, text=True, check=False
    )
    ok = done.returncode == 0 and done.stdout == CHAT_RULE and done.stderr == ""
    assert ok, repr(done)


@item(
    72,
    "the skill's description fits the listing, matches the size MODULE.md states, and carries its"
    " trigger and its advisory line",
)
def test_skill_description_fits() -> None:
    """The description as the listing loads it — the folded scalar's final line break counted, as
    MODULE.md counts it — under the listing's 1,536 characters, of the size MODULE.md states, and
    carrying when to use the skill and that it is advisory."""
    text = (PLUGIN / "skills" / "referencing" / "SKILL.md").read_text()
    front = yaml.safe_load(text.split("---\n")[1])
    description = str(front["description"])
    size = len(description)
    found = re.search(r"skill listing, ([\d,]+) characters", (PLUGIN.parent / "MODULE.md").read_text())
    stated = int(found.group(1).replace(",", "")) if found else None
    problems = [
        *([] if front["name"] == "referencing" else [f"name {front['name']!r}"]),
        *([] if size <= 1536 else [f"{size} characters, over the listing's 1,536"]),
        *(
            []
            if stated == size
            else ["no 'skill listing, N characters' line in MODULE.md"]
            if stated is None
            else [f"MODULE.md states {stated}, the description holds {size}"]
        ),
        *([] if "Use when " in description else ["no 'Use when ' clause"]),
        *([] if "Advisory:" in description else ["no 'Advisory:' line"]),
    ]
    assert not problems, "; ".join(problems)


SETTINGS_MARK = '<a id="dials"></a>\n## Settings\n'
LIST_MARK = "A change of the module's behaviour is a change of one dial."


def install_settings() -> tuple[set[str], str]:
    """The section "Settings" of the install note: the dial keys that its `yaml` examples show under the
    module's namespace, a commented key included, and the list that follows the sentence opening it."""
    text = (PLUGIN / "INSTALL.md").read_text(encoding="utf-8")
    section = text.split(SETTINGS_MARK, 1)[1].split("\n## ", 1)[0]
    shown: set[str] = set()
    for block in re.findall(r"```yaml\n(.*?)```", section, re.DOTALL):
        inside = None
        for line in block.splitlines():
            stripped = line.lstrip(" ")
            indent = len(line) - len(stripped)
            if stripped.split("#")[0].rstrip() == f"{NAMESPACE}:":
                inside = indent
            elif inside is not None and stripped and indent <= inside:
                inside = None
            elif inside is not None and indent == inside + 2:
                shown.update(re.findall(r"^(?:# )?([a-z_]+):", stripped))
    items: list[str] = []
    for line in section.split(LIST_MARK, 1)[1].splitlines():
        if line.startswith(("- ", "  ")):
            items.append(line)
        elif items and line.strip():
            break  # the sentence that closes the list is no item of it
    return shown, "\n".join(items)


@item(73, "the install note's calibration example is accepted by the gate as it stands")
def test_install_note_example_is_accepted() -> None:
    """The calibration block of the install note, handed to the gate as it stands: it parses, and its
    lane fires on the form it declares. That double quotes make a backslash escape a control
    character is item 6's, run through the gate.

    The same item holds one set of dial keys in four places: the keys the gate reads (`KEYS`), the rows
    of the dials table of the module document, the keys the install note's examples show, a commented
    one included, and the dials the list after the examples names in a code span. A dial the gate reads
    and a page leaves out is red, and so is a key the table or an example keeps that the gate does not
    read. The module's own numbers end at 100, so the comparison stands in this item and takes none of
    its own."""
    note_text = (PLUGIN / "INSTALL.md").read_text()
    block = note_text.split("```yaml\n")[1].split("```")[0]
    dials = yaml.safe_load("\n".join(line[3:] for line in block.splitlines()))
    lane = dials[NAMESPACE]["lanes"][0]
    finding = messages.r1_bare_form(DOC, LINE, "REQ-7", lane["names"], lane["fix"])
    raw = yaml.safe_dump({**Consumer(Path()).dials, **dials}, sort_keys=False)
    result, _ = gate_on(wrote(body("See REQ-7.")), raw_dials=raw)
    expect(result, 2, finding.render(), "stderr")

    known = set(gate_dials.KEYS)
    document = (PLUGIN.parent / "MODULE.md").read_text(encoding="utf-8")
    table = document.split("\n## 7. Dials\n", 1)[1].split("\n## ", 1)[0]
    rows = set(re.findall(r"^\| `([a-z_]+)` \|", table, re.MULTILINE))
    shown, listing = install_settings()
    listed = {key for key in known | rows | shown if f"`{key}`" in listing}

    def differs(found: set[str]) -> str:
        return f"missing {sorted(known - found)}, unknown {sorted(found - known)}"

    assert rows == known, f"the dials table of MODULE.md: {differs(rows)}"
    assert shown == known, f"the examples of the install note: {differs(shown)}"
    assert listed == known, f"the list after the examples of the install note: {differs(listed)}"


# ------------------------------------------------------------------ found by the first validation


def porcelain(consumer: Consumer) -> str:
    return tree_state(consumer)


@item(
    80,
    "the mover asks before it moves what can refuse without moving; a document it cannot read or rewrite is"
    " asked after the move, and the file is moved back",
)
def test_mover_asks_before_it_moves() -> None:
    """Whatever the closing scan would fail on is asked before the file moves: no lychee, and
    governed_only with no root policy, are refusals that find the tree as it was."""
    no_lychee = moving_consumer()
    before = porcelain(no_lychee)
    merged = H.environment(path_with(None))
    done = subprocess.run(
        [H.sh, str(MOVER), OLD, NEW],
        cwd=no_lychee.root,
        capture_output=True,
        text=True,
        env=merged,
        check=False,
    )
    broken_first_line(
        Result(done.returncode, done.stdout, done.stderr), messages.x1_no_lychee("0.24.2").render()
    )
    rootless = H.fresh_consumer((Write(OLD, ONE), Write("docs/notes/two.md", TWO)))
    rootless.write(
        "constitution.yaml", yaml.safe_dump({"module_prefix": "const-", NAMESPACE: {"governed_only": True}})
    )
    rootless.commit()
    state = porcelain(rootless)
    refused = mover(rootless, OLD, NEW)
    assert messages.v4_nothing_changed() in done.stderr and porcelain(no_lychee) == before, (
        "no lychee: the tree changed"
    )
    broken_first_line(  # typed by hand
        refused,
        "BROKEN: const-referencing.governed_only is set and constitution.yaml names no root_policy,"
        " so nobody can say which documents a move must repair — fix: name the root policy, or"
        " remove governed_only",
    )
    assert porcelain(rootless) == state and (rootless.root / OLD).exists(), "no root policy: the tree changed"
    refused_for_a_document()


UNWRITABLE = (  # typed by hand: V5 for a document the act would rewrite and cannot write
    "BROKEN: {path} holds links the mover must rewrite, and it cannot be written (Permission denied) — fix:"
    " make it writable — its permissions, a lock on the file, a file system mounted read-only — then run"
    " the mover again"
)
UNREADABLE = (  # typed by hand: V5 for a document the act must read and cannot
    "BROKEN: {path} is a document the mover must read, and it cannot be read (Permission denied), so nobody"
    " can say which of its links need repair — fix: make it readable — its permissions — then run the mover"
    " again"
)


def markdown_texts(consumer: Consumer) -> dict[str, str]:
    """Every Markdown file's text below the root, a symbolic link left out: one may lead nowhere."""
    md = consumer.root.rglob("*.md")
    return {p.relative_to(consumer.root).as_posix(): p.read_text() for p in md if not p.is_symlink()}


MOVED_BACK = "BROKEN: the move could not run — the file was moved back to {old}, and nothing was changed"


def whole_state(consumer: Consumer) -> tuple[str, str, list[str], dict[str, bytes]]:
    """What "changed nothing" holds: git status, the index's entries, every folder and every file's bytes,
    the repository's own folder left out. A folder's time and a moved file's change time are not held."""
    root = consumer.root
    index = subprocess.run(["git", "ls-files", "-s"], cwd=root, capture_output=True, text=True, check=True)
    folders, files = [], {}
    for path in sorted(root.rglob("*")):
        rel = path.relative_to(root).as_posix()
        if rel == ".git" or rel.startswith(".git/"):
            continue
        if path.is_dir() and not path.is_symlink():
            folders.append(rel)
        elif path.is_symlink():
            files[rel] = os.readlink(path).encode()
        else:
            files[rel] = path.read_bytes()
    return porcelain(consumer), index.stdout, folders, files


def under_mode(
    consumer: Consumer,
    rel: str,
    mode: int,
    *arguments: str,
    env: dict[str, str] | None = None,
    cwd: str = "",
) -> tuple[Result, tuple[str, str, list[str], dict[str, bytes]], dict[str, str]]:
    """The mover run while the file at `rel` has the mode; then the file's mode back, and the tree's whole
    state and every Markdown file's text as the run left them."""
    path = consumer.root / rel
    path.chmod(mode)
    try:
        done = mover(consumer, *arguments, env=env, cwd=cwd)
    finally:  # where the act moved the file anyway, its mode is set back where it went
        for where in (path, consumer.root / arguments[-1]):
            if where.exists():
                where.chmod(0o644)
    return done, whole_state(consumer), markdown_texts(consumer)


def refused_for_a_document() -> None:
    """A document the act must read and cannot, or must rewrite and cannot write, is a refusal before
    anything is written, in each of the three acts. A move is made first and moved back: exit 1, the whole
    stderr the refusal and the closing line that the file was moved back, nothing on stdout, and git's
    status, the index, every folder and every file as they were. --moved and --ids move nothing and close
    with the line that nothing was changed. A document the act would not rewrite may stay read-only. As
    root a mode bit denies nothing, and these cases are not exercised."""
    if os.geteuid() == 0:
        return  # NOT EXERCISED: running as root, where a mode bit does not deny a read or a write
    cases: list[tuple[str, Callable[[Consumer], None], str, int, tuple[str, ...], str]] = [
        (
            "a document linking to the moved one",
            lambda c: None,
            "docs/notes/two.md",
            0o444,
            (OLD, NEW),
            UNWRITABLE,
        ),
        ("the moved document itself", lambda c: None, OLD, 0o444, (OLD, NEW), UNWRITABLE),
        (
            "a covered document nobody can read",
            lambda c: None,
            "docs/notes/two.md",
            0o000,
            (OLD, NEW),
            UNREADABLE,
        ),
        (
            "--moved after a move by hand",
            hand_moved,
            "docs/notes/two.md",
            0o444,
            ("--moved", OLD, NEW),
            UNWRITABLE,
        ),
        (
            "--ids after a move by hand",
            hand_moved_for_ids,
            "docs/notes/two.md",
            0o444,
            ("--ids",),
            UNWRITABLE,
        ),
        (
            "--ids, a covered document nobody can read",
            lambda c: None,
            "docs/notes/two.md",
            0o000,
            ("--ids",),
            UNREADABLE,
        ),
        (  # where the disk ignores case the new name is the file itself; either way the move is undone
            "a case-only rename, a document linking to it read-only",
            lambda c: None,
            "docs/notes/two.md",
            0o444,
            (OLD, "docs/notes/One.md"),
            UNWRITABLE,
        ),
        (  # its own links are repaired wherever it goes, so it is read though no territory holds it there
            "the moved document nobody can read, moved out of coverage",
            notes_only,
            OLD,
            0o000,
            (OLD, "other/first.md"),
            UNREADABLE,
        ),
    ]
    problems: list[str] = []
    for label, prepare, rel, mode, arguments, line in cases:
        consumer = moving_consumer()
        prepare(consumer)
        state = whole_state(consumer)
        done, after, _ = under_mode(consumer, rel, mode, *arguments)
        moved = not arguments[0].startswith("-")
        closing = MOVED_BACK.format(old=arguments[0]) if moved else STOPPED_NOTHING
        wanted = line.format(path=rel) + "\n" + closing + "\n"
        if (done.code, done.stdout, done.stderr) != (1, "", wanted):
            problems.append(f"{label}: exit {done.code}: {done.stdout}{done.stderr}")
        elif after != state:
            problems.append(f"{label}: the tree changed")
    # a read-only document the move does not rewrite is no reason to refuse: the move is made, green
    quiet = moving_consumer()
    quiet.write("docs/notes/three.md", note("# Three\n\nNo links.\n", "note-three"))
    quiet.commit()
    done, _, texts = under_mode(quiet, "docs/notes/three.md", 0o444, OLD, NEW)
    if done.code != 0 or not (quiet.root / NEW).exists():
        problems.append(f"a read-only document the move does not rewrite: {done.stdout}{done.stderr}")
    elif texts["docs/notes/three.md"] != note("# Three\n\nNo links.\n", "note-three"):
        problems.append("a read-only document the move does not rewrite: its text changed")
    problems.extend(green_where_coverage_changes())
    problems.extend(move_back_failures())
    assert not problems, "\n".join(problems)


def green_where_coverage_changes() -> list[str]:
    """The documents asked are those the act reads after the move, not before it. Under governed_only a
    policy moved out of the root policy's territory governs nothing after the move: a document it governed,
    read-only or unreadable, is not read and no refusal. A covered link to the moved file leads nowhere after
    the move: the listing drops it, and the moved file read-only is no refusal through it."""
    problems: list[str] = []
    governed = [
        (
            "docs/notes/two.md",
            0o444,
            note("# Two\n\nGoverned by [p](../policies/notes-policy.md).\n", "note-two"),
        ),
        ("docs/notes/dark.md", 0o000, note("# Dark\n\nNo links.\n", "note-dark")),
    ]
    for rel, mode, text in governed:
        consumer = H.fresh_consumer((Write(rel, text),))
        consumer.write("constitution.yaml", dials_text(own(governed_only=True)))
        consumer.commit()
        policy = ("docs/policies/notes-policy.md", "docs/archive/notes-policy.md")
        done, _, texts = under_mode(consumer, rel, mode, *policy)
        last = done.stdout.splitlines()[-1] if done.stdout else ""
        if done.code != 0 or not last.startswith("GREEN: const-referencing: ") or texts[rel] != text:
            problems.append(
                f"governed_only, {rel} mode {mode:o}: exit {done.code}: {done.stdout}{done.stderr}"
            )
    alias = H.fresh_consumer(
        (
            Write("docs/notes/one.md", note("[far](notes/one.md)\n", "note-one")),
            Write("docs/notes/notes/one.md", note("Nested.\n", "nested")),
            Write("docs/notes/two.md", note("[one](one.md)\n", "note-two")),
        )
    )
    (alias.root / "docs/alias.md").symlink_to("notes/one.md")
    alias.commit()
    done, _, _ = under_mode(alias, "docs/notes/one.md", 0o444, "docs/notes/one.md", "docs/notes/uno.md")
    last = done.stdout.splitlines()[-1] if done.stdout else ""
    if done.code != 0 or not last.startswith("GREEN: const-referencing: "):
        problems.append(f"a link to the moved file: exit {done.code}: {done.stdout}{done.stderr}")
    problems.extend(green_as_the_tree_stands())
    return problems


def green_as_the_tree_stands() -> list[str]:
    """--moved reads the tree as it stands, the move made by hand: a document moved out of coverage is read
    where it went, and a policy moved out of the root territory governs nothing. A moved `.gitignore` changes
    what git lists, and so does a file moved to the path core.excludesFile names: the documents asked are
    those git lists after the move, so a file it hides may stay unreadable."""
    problems: list[str] = []
    out = moving_consumer()
    notes_only(out)
    (out.root / "other").mkdir()
    out.git("mv", OLD, "other/one.md")
    done = mover(out, "--moved", OLD, "other/one.md")
    last = done.stdout.splitlines()[-1] if done.stdout else ""
    if done.code != 0 or not last.startswith("GREEN: const-referencing: "):
        problems.append(f"--moved out of coverage: exit {done.code}: {done.stdout}{done.stderr}")
    governed = H.fresh_consumer(
        (Write("docs/notes/two.md", note("# Two\n\nSee [p](../policies/notes-policy.md).\n", "note-two")),)
    )
    governed.write("constitution.yaml", dials_text(own(governed_only=True)))
    governed.commit()
    (governed.root / "docs/archive").mkdir()
    governed.git("mv", "docs/policies/notes-policy.md", "docs/archive/notes-policy.md")
    policy = ("--moved", "docs/policies/notes-policy.md", "docs/archive/notes-policy.md")
    done, _, _ = under_mode(governed, "docs/notes/two.md", 0o444, *policy)
    last = done.stdout.splitlines()[-1] if done.stdout else ""
    if done.code != 0 or not last.startswith("GREEN: const-referencing: "):
        problems.append(f"--moved, a policy out of the root: exit {done.code}: {done.stdout}{done.stderr}")
    hidden = moving_consumer()
    hidden.write("other/.gitignore", "u.md\n")
    hidden.commit()
    hidden.write("docs/u.md", note("# U\n\nSee [one](notes/one.md).\n", "note-u"))  # untracked
    done, _, _ = under_mode(hidden, "docs/u.md", 0o000, "other/.gitignore", "docs/.gitignore")
    last = done.stdout.splitlines()[-1] if done.stdout else ""
    if done.code != 0 or not last.startswith("GREEN: const-referencing: "):
        problems.append(f"a moved .gitignore that hides a file: exit {done.code}: {done.stdout}{done.stderr}")
    # the same through the file core.excludesFile names: a file moved there hides an untracked one
    excluded = moving_consumer()
    excluded.write("other/list", "u.md\n")
    excluded.commit()
    excluded.git("config", "core.excludesFile", "rules/excl")
    excluded.write("docs/u.md", note("# U\n\nSee [one](notes/one.md).\n", "note-u"))  # untracked
    done, _, _ = under_mode(excluded, "docs/u.md", 0o000, "other/list", "rules/excl")
    last = done.stdout.splitlines()[-1] if done.stdout else ""
    if done.code != 0 or not last.startswith("GREEN: const-referencing: "):
        problems.append(f"a file moved to core.excludesFile: exit {done.code}: {done.stdout}{done.stderr}")
    # git's default ignore file, $HOME/.config/git/ignore, inside the repository: a file moved there hides one
    home = moving_consumer()
    home.write("staged.txt", "u.md\n")
    home.write("empty-global", "")
    home.commit()
    home.write("docs/u.md", note("# U\n\nSee [one](notes/one.md).\n", "note-u"))  # untracked
    quiet = {
        "HOME": str(home.root),
        "GIT_CONFIG_GLOBAL": str(home.root / "empty-global"),
        "XDG_CONFIG_HOME": "",
    }
    done, _, _ = under_mode(home, "docs/u.md", 0o000, "staged.txt", ".config/git/ignore", env=quiet)
    last = done.stdout.splitlines()[-1] if done.stdout else ""
    if done.code != 0 or not last.startswith("GREEN: const-referencing: "):
        problems.append(
            f"a file moved to git's default ignore file: exit {done.code}: {done.stdout}{done.stderr}"
        )
    problems.extend(root_policy_moved())
    return problems


ROOT = "docs/policies/root-policy.md"


def taught_route(
    old: str,
    new: str,
    fix: str,
    after: str = "",
    given: tuple[str, ...] = (),
    here: str = "",
    run: bool = True,
    shown: str = "",
) -> list[str]:
    """Under governed_only the root policy moved from `old` to `new`, paths from the repository's top, a
    read-only document linking to it. The mover runs in the folder `here`, with the arguments `given` as a
    user types them there (`old` and `new` when none). The refusal's whole stderr is `BROKEN: … — fix: ` with
    `fix` typed by hand, then the moved-back line, `old` shown as `shown` where it differs, the whole state
    unchanged. Then, with `run`, the route the
    fix teaches: its commands run as printed by a POSIX shell in `here`, and root_policy set to `new`.
    --moved then ends green, or, with `after`, exits 1 with `after` as its first line."""
    link = "../policies/" + urllib.parse.quote(posixpath.basename(old))  # the root policy where it lies
    consumer = H.fresh_consumer(
        (Write("docs/notes/two.md", note(f"# Two\n\nUnder [root]({link}).\n", "note-two")),)
    )
    consumer.write("constitution.yaml", dials_text(own(governed_only=True)))
    if old != ROOT:
        consumer.git("mv", "--", ROOT, old)
        dials = yaml.safe_load((consumer.root / "constitution.yaml").read_text())
        consumer.write("constitution.yaml", yaml.safe_dump({**dials, "root_policy": old}, sort_keys=False))
    consumer.commit()
    state = whole_state(consumer)
    arguments = given or (old, new)
    done, now, _ = under_mode(consumer, "docs/notes/two.md", 0o444, *arguments, cwd=here)
    headline = (
        f"BROKEN: moving {shown or old} takes away the root policy constitution.yaml names, so the dials"
        " would name a file that is gone — fix: "
    )
    wanted = headline + fix + "\n" + MOVED_BACK.format(old=shown or old) + "\n"
    label = f"{old} to {new}"
    if (done.code, done.stdout, done.stderr) != (1, "", wanted) or now != state:
        return [f"{label}: exit {done.code}: {done.stdout}{done.stderr}"]
    if not run:
        return []
    where = consumer.root / here
    by_hand = fix.split("by hand with ", 1)[1].split(", set root_policy", 1)[0]
    then = fix.split(", then run ", 1)[1].split("; outside", 1)[0]
    moved = subprocess.run(  # noqa: S602 — the point is to run the line as a reader would paste it
        by_hand, shell=True, cwd=where, capture_output=True, text=True, check=False
    )
    if moved.returncode != 0:
        return [f"{label}: the move by hand as printed failed: {moved.stderr}"]
    dials = yaml.safe_load((consumer.root / "constitution.yaml").read_text())
    consumer.write("constitution.yaml", yaml.safe_dump({**dials, "root_policy": new}, sort_keys=False))
    ran = subprocess.run(  # noqa: S602 — as above
        then, shell=True, cwd=where, capture_output=True, text=True, env=H.environment(), check=False
    )
    last = ran.stdout.splitlines()[-1] if ran.stdout else ""
    if after:
        if ran.returncode != 1 or ran.stderr.splitlines()[:1] != [after]:
            return [f"{label}: --moved as printed: exit {ran.returncode}: {ran.stderr}"]
    elif ran.returncode != 0 or not last.startswith("GREEN: const-referencing: "):
        return [f"{label}: --moved as printed: exit {ran.returncode}: {ran.stdout}{ran.stderr}"]
    return []


# the fix line of the refusal, typed by hand; {made} is the folder's mkdir where the move made one
ROUTE = (
    "move it by hand with {made}git mv -- {old} {new}, set root_policy to {top} in constitution.yaml, a path"
    " from the repository's top, then run sh \"{script}\" --moved -- {old} {new}; outside the root policy's"
    " own territory, --moved then meets C9, whose fix follows"
)
# the same where a path the echo rule would change stands in a command: the route in words, no command
WORDS = (
    "move it by hand with git mv{made}, set root_policy to {top} in constitution.yaml, a path from the"
    " repository's top, then run the mover with --moved on the two paths; {names} cannot be given to a shell"
    " as printed, so no command is given for the move; outside the root policy's own territory, --moved then"
    " meets C9, whose fix follows"
)
OUTSIDE = (  # the shared C9, typed by hand
    "BROKEN: root policy '{path}' lies outside its own territory ['docs/policies/**'] — fix: every chain of"
    " governance ends at the root; do not widen a territory yourself: ask a person to decide that"
    " root-policy.territory includes it"
)


def root_policy_moved() -> list[str]:
    """Under governed_only the root policy moved leaves the dials naming a file that is gone. The plan's
    listing fails after the move, the file is moved back, and the refusal teaches the one route that works:
    the move by hand, a folder made first where the new one is missing, root_policy set to the new path from
    the repository's top, then --moved. Every path of a command is given from where the user stands, quoted
    for the shell, after `--`. The route ends green inside the root policy's own territory; outside it,
    --moved meets C9. Where a path holds what the echo rule changes, a backslash or a line break, a command
    would name another path when pasted: the route is said in words, with no command. Before root_policy is
    set, --moved keeps the shared C6."""
    s = MOVER.resolve()
    problems: list[str] = []
    cases: list[tuple[str, str, str, dict[str, object]]] = [
        (
            ROOT,
            "docs/policies/root.md",
            ROUTE.format(
                made="", old=ROOT, new="docs/policies/root.md", top="docs/policies/root.md", script=s
            ),
            {},
        ),
        (
            ROOT,
            "docs/policies/sub/root-policy.md",
            ROUTE.format(
                made="mkdir -p -- docs/policies/sub && ",
                old=ROOT,
                new="docs/policies/sub/root-policy.md",
                top="docs/policies/sub/root-policy.md",
                script=s,
            ),
            {},
        ),
        (
            ROOT,
            "docs/policies/a/b/root.md",
            ROUTE.format(  # two folders, both new
                made="mkdir -p -- docs/policies/a/b && ",
                old=ROOT,
                new="docs/policies/a/b/root.md",
                top="docs/policies/a/b/root.md",
                script=s,
            ),
            {},
        ),
        (
            "docs/policies/root policy.md",
            "docs/policies/root new.md",
            ROUTE.format(
                made="",
                old="'docs/policies/root policy.md'",
                new="'docs/policies/root new.md'",
                top="docs/policies/root new.md",
                script=s,
            ),
            {},
        ),
        (
            ROOT,
            "docs/archive/root-policy.md",
            ROUTE.format(
                made="mkdir -p -- docs/archive && ",
                old=ROOT,
                new="docs/archive/root-policy.md",
                top="docs/archive/root-policy.md",
                script=s,
            ),
            {"after": OUTSIDE.format(path="docs/archive/root-policy.md")},
        ),
        (
            ROOT,
            "-archive/root-policy.md",
            ROUTE.format(  # a new path that starts with a dash
                made="mkdir -p -- -archive && ",
                old=ROOT,
                new="-archive/root-policy.md",
                top="-archive/root-policy.md",
                script=s,
            ),
            {
                "given": ("--", ROOT, "-archive/root-policy.md"),
                "after": OUTSIDE.format(path="-archive/root-policy.md"),
            },
        ),
        (
            "docs/policies/-root.md",
            "docs/policies/new.md",
            ROUTE.format(  # an old path that starts with a dash
                made="", old="-root.md", new="new.md", top="docs/policies/new.md", script=s
            ),
            {"given": ("--", "-root.md", "new.md"), "here": "docs/policies"},
        ),
        (
            ROOT,
            "docs/policies/a/root.md",
            ROUTE.format(  # from a subfolder, with .. paths
                made="mkdir -p -- ../policies/a && ",
                old="../policies/root-policy.md",
                new="../policies/a/root.md",
                top="docs/policies/a/root.md",
                script=s,
            ),
            {"given": ("../policies/root-policy.md", "../policies/a/root.md"), "here": "docs/notes"},
        ),
        (
            "docs/policies/r\\p.md",
            "docs/policies/q.md",
            WORDS.format(  # a backslash: the route in words, no command
                made="", names="docs/policies/r\\\\p.md", top="docs/policies/q.md"
            ),
            {"run": False, "shown": "docs/policies/r\\\\p.md"},
        ),
        (
            ROOT,
            "docs/policies/new/r\nq.md",
            WORDS.format(  # a line break, and a folder to make: the route in words, no command
                made=", its folder made first",
                names="docs/policies/new/r\\nq.md",
                top="docs/policies/new/r\\nq.md",
            ),
            {"run": False},
        ),
    ]
    for old, new, fix, more in cases:
        problems += taught_route(old, new, fix, **more)  # type: ignore[arg-type]
    # --moved after the move by hand, before root_policy is set: the shared C6, whose own fix fits there
    consumer = H.fresh_consumer()
    consumer.write("constitution.yaml", dials_text(own(governed_only=True)))
    consumer.commit()
    consumer.git("mv", "--", ROOT, "docs/policies/root.md")
    early = mover(consumer, "--moved", ROOT, "docs/policies/root.md")
    shared_c6 = (  # typed by hand
        "BROKEN: constitution.yaml names root_policy 'docs/policies/root-policy.md' but no such file exists"
        " — fix: create it, or point root_policy at the policy for policies"
    )
    if early.code != 1 or early.stderr.splitlines()[:1] != [shared_c6]:
        problems.append(f"--moved before root_policy is set: exit {early.code}: {early.stderr}")
    return problems


def fake_git(
    log: Path,
    on_move_back: str = "",
    interrupt: bool = False,
    cut_move: str = "",
    cut_back: str = "",
    on_move: str = "",
) -> dict[str, str]:
    """A git first on PATH that hands every call to the real one and logs each call's arguments to `log`.
    On the second `git mv` of a run, the move back, it first runs `on_move_back`. With `interrupt`, the first
    `git ls-files` after the first `git mv` sends an interrupt to the mover, as a user's Ctrl-C would.
    `cut_move` and `cut_back`, "before" or "after", send it at the first or the second `git mv`, before the
    real git moves the file or after it. On the first `git mv` it first runs `on_move`."""
    real = shutil.which("git")
    assert real, "git"
    folder = H.scratch_dir()
    mark = shlex.quote(str(folder / "moved"))
    stop = "kill -INT $PPID; sleep 2"

    def at(cut: str, when: str) -> str:
        return stop if cut == when else ":"

    listing = (
        f"  ls-files) if [ -f {mark} ] && [ ! -f {mark}.int ]; then touch {mark}.int; {stop}; fi;;\n"
        if interrupt
        else ""
    )
    body = (
        f'printf "%s\\n" "$*" >> {shlex.quote(str(log))}\n'
        'sub=$1; [ "$sub" = --literal-pathspecs ] && sub=$2\n'  # the closing asks git's index literally
        'case "$sub" in\n'
        f"  mv) if [ -f {mark} ]; then {on_move_back or ':'}; {at(cut_back, 'before')};"
        f' {shlex.quote(real)} "$@"; s=$?; {at(cut_back, "after")}; exit $s; fi; touch {mark};'
        f" {on_move or ':'}; {at(cut_move, 'before')};"
        f' {shlex.quote(real)} "$@"; s=$?; {at(cut_move, "after")}; exit $s;;\n'
        f"{listing}"
        "esac\n"
        f'exec {shlex.quote(real)} "$@"\n'
    )
    fake_program(folder / "git", body)
    return {"PATH": f"{folder}{os.pathsep}{os.environ['PATH']}"}


INTERRUPTED = (
    "BROKEN: interrupted before the run was done — fix: run it again, and let it finish"  # typed by hand
)
KILLED = -signal.SIGINT  # the mover dies by the interrupt it was sent, as Python does for one nobody caught


def move_back_failures() -> list[str]:
    """The move back itself: refused by git, the closing line says where the file is, then that the act
    stopped midway; a folder the move made that cannot be removed is said, the file back in its place; an
    interrupt between the move and the first write moves the file back too."""
    problems: list[str] = []
    refused = moving_consumer()
    log = H.scratch_dir() / "git.log"
    env = fake_git(log, on_move_back="echo 'fatal: planted' >&2; exit 128")
    done, _, _ = under_mode(refused, "docs/notes/two.md", 0o444, OLD, NEW, env=env)
    wanted = (  # typed by hand
        UNWRITABLE.format(path="docs/notes/two.md")
        + "\nBROKEN: the move could not be undone — git mv refused to move docs/moved/deep/first.md back to"
        " docs/notes/one.md: fatal: planted; the file is at docs/moved/deep/first.md\n"
        + STOPPED_MIDWAY
        + "\n"
    )
    if (done.code, done.stdout, done.stderr) != (1, "", wanted) or not (refused.root / NEW).exists():
        problems.append(f"a move back git refuses: exit {done.code}: {done.stdout}{done.stderr}")
    left = moving_consumer()
    blocker = left.root / "docs/moved/deep/blocker.txt"
    env = fake_git(H.scratch_dir() / "git.log", on_move_back=f"touch {shlex.quote(str(blocker))}")
    done, _, _ = under_mode(left, "docs/notes/two.md", 0o444, OLD, NEW, env=env)
    wanted = (  # typed by hand
        UNWRITABLE.format(path="docs/notes/two.md")
        + "\n"
        + folders_line("docs/moved/deep (Directory not empty)", "docs/moved (Directory not empty)")
        + "\n"
    )
    if (done.code, done.stdout, done.stderr) != (1, "", wanted) or not (left.root / OLD).exists():
        problems.append(f"a folder left after the move back: exit {done.code}: {done.stdout}{done.stderr}")
    problems.extend(failed_folders())
    problems.extend(interrupts())
    problems.extend(interrupt_anywhere())
    return problems


def failed_folders() -> list[str]:
    """A folder the move must make that the system refuses: the defect line, since the gate does not model
    the system's limits, then the closing line made from what the tree shows. The folders the move made so
    far are removed, as for a refused git mv, so the line says nothing was changed and the tree is as it
    was. A removal that fails leaves the line naming the folders that stand. As root a mode bit denies
    nothing, and the read-only case is not exercised."""
    problems: list[str] = []
    long_name = "x" * 300
    cases: list[tuple[str, str, str, str]] = [  # label, new path, a folder whose rmdir fails, closing
        ("a name too long below a folder the move makes", f"new/{long_name}/b.md", "", STOPPED_NOTHING),
        ("a name too long after two folders made", f"a/b/{long_name}/c.md", "", STOPPED_NOTHING),
        (
            "the folders made, and their removal fails",
            f"a/b/{long_name}/c.md",
            "b",
            folders_line("a/b (Resource busy)", "a (Directory not empty)"),
        ),
    ]
    cases.append(("a link that loops where a folder must be made", "docs/loop/b.md", "", STOPPED_NOTHING))
    if os.geteuid() != 0:
        cases.append(("a folder below a read-only one", "ro/sub/b.md", "", STOPPED_NOTHING))
    for label, new, stuck, closing in cases:
        consumer = moving_consumer()
        if new.startswith("ro/"):
            consumer.write("ro/.keep", "")
            consumer.commit()
        if new.startswith("docs/loop/"):  # read as absent by the system's own rule, found to exist by mkdir
            os.symlink("loop", consumer.root / "docs/loop")
        state = whole_state(consumer)
        env: dict[str, str] = {}
        if stuck:  # a stand-in for a folder that cannot be removed: its rmdir refuses
            shadow = H.scratch_dir()
            (shadow / "sitecustomize.py").write_text(
                "import errno, pathlib\n_rmdir = pathlib.Path.rmdir\n\n\ndef _stuck(self):\n"
                f"    if self.name == {stuck!r}:\n"
                "        raise OSError(errno.EBUSY, 'Resource busy', str(self))\n    _rmdir(self)\n\n\n"
                "pathlib.Path.rmdir = _stuck\n",
                encoding="utf-8",
            )
            env = {"PYTHONPATH": str(shadow)}
        if new.startswith("ro/"):
            (consumer.root / "ro").chmod(0o555)
        try:
            done = mover(consumer, OLD, new, env=env)
        finally:
            if new.startswith("ro/"):
                (consumer.root / "ro").chmod(0o755)
        lines = done.stderr.splitlines()
        first = lines[0] if lines else ""
        said = (
            done.code == 1
            and first.startswith("BROKEN: unexpected failure inside the checker: ")
            and len(lines) > 1
            and lines[1 : 1 + len(closing.splitlines())] == closing.splitlines()
            and STOPPED_MIDWAY not in lines
        )
        unchanged = whole_state(consumer) == state
        if not said or (closing == STOPPED_NOTHING) != unchanged:
            tree = "as it was" if unchanged else "changed"
            problems.append(f"{label}: exit {done.code}, tree {tree}: {done.stderr[:600]}")
    # a failure that leaves git's index and the disk apart: a git that moves the file on the disk and then
    # refuses. The line says the file may stand at either path, and names no interrupt, since none came
    apart = moving_consumer()
    env = fake_git(
        H.scratch_dir() / "git.log", on_move=f"mv -- {OLD} {NEW}; echo 'fatal: planted' >&2; exit 128"
    )
    done = mover(apart, OLD, NEW, env=env)
    wanted = (  # typed by hand
        "BROKEN: git mv refused: fatal: planted — fix: repair what git names, then run the move again\n"
        f"BROKEN: the move stopped short, and the file may stand at {OLD} or at {NEW}: git status shows where"
        " git holds it, and the scan shows which links need repair\n" + STOPPED_MIDWAY + "\n"
    )
    if (done.code, done.stdout, done.stderr) != (1, "", wanted):
        problems.append(
            f"a failure that leaves the index and the disk apart: exit {done.code}: {done.stderr}"
        )
    # a refused git mv into a folder that can be searched and not listed (mode 100): the look asks the exact
    # name where the listing is refused, finds no such file, and says nothing was changed, as is true
    if os.geteuid() != 0:
        locked = moving_consumer()
        (locked.root / "docs/lock").mkdir()
        state = whole_state(locked)
        (locked.root / "docs/lock").chmod(0o100)
        try:
            done = mover(locked, OLD, "docs/lock/one.md")
        finally:
            (locked.root / "docs/lock").chmod(0o755)
        lines = done.stderr.splitlines()
        ok = (
            done.code == 1
            and len(lines) == 2
            and lines[0].startswith("BROKEN: git mv refused: ")
            and lines[1] == STOPPED_NOTHING
        )
        if not ok or whole_state(locked) != state:
            problems.append(
                f"a refused git mv into a folder that cannot be listed: exit {done.code}: {done.stderr}"
            )
    # a failure that is not the system's, a refusal in the plan: the lines of round 4 stand
    refused = moving_consumer()
    done, after, _ = under_mode(refused, "docs/notes/two.md", 0o444, OLD, NEW)
    wanted = UNWRITABLE.format(path="docs/notes/two.md") + "\n" + MOVED_BACK.format(old=OLD) + "\n"
    if (done.code, done.stdout, done.stderr) != (1, "", wanted):
        problems.append(f"a refusal in the plan: exit {done.code}: {done.stderr}")
    return problems


def either_line(new: str = NEW) -> str:  # typed by hand
    return (
        f"BROKEN: an interrupt cut the move short, and the file may stand at {OLD} or at {new}: git status"
        " shows where git holds it, and the scan shows which links need repair\n" + STOPPED_MIDWAY
    )


def at_new_line(new: str = NEW, teach: bool = True, finish: bool = True) -> str:  # typed by hand
    """The line where the file stands at the new path. Where no rewrite can have begun, it teaches the
    finish and the undo, with the folders the move made, deepest first; where one may have begun, neither,
    since --moved would rewrite the moved document's own links once more. With `finish` False, the system
    did not say the old path is gone, as --moved needs, and the line teaches the undo alone."""
    place = f"BROKEN: the act stopped after git moved {OLD} to {new}: the file stands at {new}"
    if not teach:
        return place + "\n" + STOPPED_MIDWAY
    folders = ("docs/moved/deep", "docs/moved") if new == NEW else ()
    rmdir = f" && rmdir -- {' '.join(folders)}" if folders else ""
    taught = (
        f'to finish the move, run sh "{MOVER.resolve()}" --moved -- {OLD} {new}'
        if finish
        else f"the system does not say that {OLD} is gone, and --moved needs it gone, so no command is given"
        " to finish the move"
    )
    return f"{place}; {taught}; to undo it, run git mv -- {new} {OLD}{rmdir}\n" + STOPPED_MIDWAY


VERDICT_MAY = (  # typed by hand: the one sentence once the scan has begun to print its verdict
    "BROKEN: the act was done, and the check of the whole tree was printing its verdict, which may stand"
    " above or may be missing: run the scan to see it"
)


def folders_line(*made: str) -> str:  # typed by hand
    return (
        f"BROKEN: the move could not run — the file stands at {OLD}, as before, but the folder(s) the"
        f" move made stand: {', '.join(made)}; look inside, and remove them with rmdir"
    )


def interrupts() -> list[str]:
    """An interrupt (Ctrl-C) at each moment of a move: the mover dies by the signal, as Python does for an
    interrupt nobody caught, and prints the shared interrupt line, then a line made from what it observes
    when the line is asked for, with no traceback. It asks git's index and the disk, by the exact name,
    where the file stands, and which folders the move would make now stand. The file at the old path with
    no such folder is "nothing was changed"; with folders standing, the line names them. At the new path,
    the act stopped after git moved the file. Where the two disagree, or a second interrupt comes while it
    asks, the file may stand at either path. Whether a document was rewritten is the one thing it cannot
    observe, so one flag set before the first write opens says it. Only the move back under the plan's
    failure is made; an interrupt settles nothing else. Each window a flag once left between two statements
    is a case."""
    problems: list[str] = []
    case_new = "docs/notes/One.md"
    deep, moved = "docs/moved/deep", "docs/moved"

    locked = "docs/notes/two.md"  # read-only: a refusal in the plan, so that the move back runs
    cases: list[dict[str, object]] = [
        {"label": "in the plan", "git": {"interrupt": True}, "closing": STOPPED_NOTHING, "unchanged": True},
        {
            "label": "in the plan, the move back refused",
            "git": {"interrupt": True, "on_move_back": "echo 'fatal: planted' >&2; exit 128"},
            # git's own words, and no undo: the undo is the command git has just refused
            "closing": (
                "BROKEN: the move could not be undone — git mv refused to move docs/moved/deep/first.md back"
                " to docs/notes/one.md: fatal: planted; the file is at docs/moved/deep/first.md\n"
                + STOPPED_MIDWAY
            ),
        },
        {"label": "between the move's folders", "python": "mkdir@_move:2", "closing": folders_line(moved)},
        {
            "label": "between a folder made and its entry in the list of folders made",
            "python": "return:mkdir@_move:1",
            "closing": folders_line(moved),
        },
        {
            "label": "before git moves the file",
            "git": {"cut_move": "before"},
            "closing": folders_line(deep, moved),
        },
        {"label": "after git moved the file", "git": {"cut_move": "after"}, "closing": at_new_line()},
        {
            "label": "as git's move returns, before its exit is read",
            "python": "return:git@_move:1",
            "closing": at_new_line(),
        },
        {
            "label": "as the move returns, before the plan begins",
            "python": "return:_move:1",
            "closing": at_new_line(),
        },
        {
            "label": "after git moved the file, and again while the mover asks git's index",
            "git": {"cut_move": "after", "interrupt": True},
            "closing": either_line(),
        },
        {
            "label": "after git moved the file back",
            "git": {"cut_back": "after"},
            "closing": folders_line(deep, moved),
            "locked": locked,
        },
        {
            "label": "after a move back, before the folders it made are removed",
            "python": "rmdir@_unmake:1",
            "closing": folders_line(deep, moved),
            "locked": locked,
        },
        {
            "label": "after a move back, between the two folders it removes",
            "python": "rmdir@_unmake:2",
            "closing": folders_line(moved),
            "locked": locked,
        },
        {
            "label": "in the plan, and again while the move back removes the folders",
            "git": {"interrupt": True},
            "python": "rmdir@_unmake:1",
            "closing": folders_line(deep, moved),
        },
        {
            "label": "while the move removes its folders after git refused",
            "git": {"on_move": "echo 'fatal: planted' >&2; exit 128"},
            "python": "rmdir@_unmake:1",
            "closing": folders_line(deep, moved),
        },
        {
            "label": "before git moves the file back",
            "git": {"cut_back": "before"},
            "closing": at_new_line(),
            "locked": locked,
        },
        {
            "label": "between the disk's move and git's index",
            "git": {"cut_move": "before", "on_move": f"mv -- {OLD} {NEW}"},
            "closing": either_line(),
        },
        {
            "label": "between the disk's move back and git's index",
            "git": {"cut_back": "before", "on_move_back": f"mv -- {NEW} {OLD}"},
            "closing": either_line(),
            "locked": locked,
        },
        {  # where the disk ignores case, only the exact name tells the two paths apart
            "label": "a case-only rename, after git renamed it",
            "git": {"cut_move": "after"},
            "closing": at_new_line(case_new, finish=not folds_case()),
            "new": case_new,
        },
        {
            "label": "a case-only rename, the disk renamed and git's index not",
            "git": {"cut_move": "before", "on_move": f"mv -- {OLD} {case_new}"},
            "closing": either_line(case_new),
            "new": case_new,
        },
    ]
    for case in cases:
        consumer = moving_consumer()
        state = whole_state(consumer)
        env: dict[str, str] = fake_git(H.scratch_dir() / "git.log", **case.get("git", {}))  # type: ignore[arg-type]
        if "python" in case:
            env = {**env, **interrupt_at(H.scratch_dir(), str(case["python"]))}
        new = str(case.get("new", NEW))
        if "locked" in case:
            done, after, _ = under_mode(consumer, str(case["locked"]), 0o444, OLD, new, env=env)
        else:
            done = mover(consumer, OLD, new, env=env)
            after = whole_state(consumer)
        wanted = INTERRUPTED + "\n" + str(case["closing"]) + "\n"
        moved_nothing = after == state
        if (done.code, done.stdout, done.stderr) != (KILLED, "", wanted) or (
            case.get("unchanged") and not moved_nothing
        ):
            problems.append(f"an interrupt {case['label']}: exit {done.code}: {done.stdout}{done.stderr}")
    problems.extend(interrupts_late())
    return problems


def observed_line(consumer: Consumer, new: str = NEW) -> str:
    """The line an interrupt must leave, worked out here from the tree as the run left it: git's index and
    the disk by the exact name, and the folders the move to NEW would make. No document is rewritten before
    the plan has passed, so the rewrite flag plays no part."""

    listed = subprocess.run(
        ["git", "ls-files", "-z"], cwd=consumer.root, capture_output=True, text=True, check=True
    ).stdout.split("\0")

    def indexed(rel: str) -> bool:
        return rel in listed

    def on_disk(rel: str) -> bool:
        path = consumer.root / rel
        return path.parent.is_dir() and path.name in os.listdir(path.parent)

    index, disk = (indexed(OLD), indexed(new)), (on_disk(OLD), on_disk(new))
    if index == disk == (False, True):
        return at_new_line(new)
    if index != disk or index != (True, False):
        return either_line(new)
    standing = [rel for rel in ("docs/moved/deep", "docs/moved") if (consumer.root / rel).is_dir()]
    return folders_line(*standing) if standing else STOPPED_NOTHING


def interrupts_late() -> list[str]:
    """An interrupt after the move: after the first write, as a rewrite opens, at the scan's verdict, in
    --moved and --ids, and the closing's own look at a folder. Each line says only what the mover observed,
    or what may be, and every fix it teaches is right where it is said."""
    problems: list[str] = []
    # after the first write: the link checker of the closing scan is where the interrupt lands
    late = moving_consumer()
    dying = 'case "$1" in --version) echo "lychee 0.24.2";; *) kill -INT $PPID; sleep 2;; esac\n'
    done = mover(late, OLD, NEW, env=path_with(dying))
    lines = done.stdout.splitlines()
    wrote = any(line.startswith("REWROTE: ") for line in lines)
    if (done.code, done.stderr) != (
        KILLED,
        INTERRUPTED + "\n" + at_new_line(teach=False) + "\n",
    ) or not wrote:
        problems.append(f"an interrupt after the first write: exit {done.code}: {done.stdout}{done.stderr}")
    # a document opened for its rewrite, and so emptied, before its text is written: the line names it, though
    # no REWROTE line does. Where git's index holds it, git restore brings its text back; an untracked one,
    # which the mover rewrites too, has no copy in git, and the line says its text may be lost
    seen: set[bool] = set()
    for k in (1, 2, 3):
        cut = moving_consumer()
        cut.write(
            "docs/notes/loose.md", note("# Loose\n\nSee [one](one.md).\n", "note-loose")
        )  # never committed
        done = mover(cut, OLD, NEW, env=interrupt_at(H.scratch_dir(), f"return:open@act:{k}"))
        out = done.stdout.splitlines()
        rewrote = [
            line.removeprefix("REWROTE: ").rsplit(": ", 1)[0] for line in out if line.startswith("REWROTE: ")
        ]
        emptied = [
            rel
            for rel in (NEW, "docs/notes/two.md", "docs/notes/loose.md")
            if (cut.root / rel).read_bytes() == b""
        ]
        if len(emptied) != 1 or emptied[0] in rewrote or len(rewrote) != k - 1:
            problems.append(
                f"an interrupt as rewrite {k} opens: emptied {emptied}, rewrote {rewrote}: {done.stderr}"
            )
            continue
        rel = emptied[0]
        tracked = rel != "docs/notes/loose.md"
        seen.add(tracked)
        head = (
            f"BROKEN: {rel} may have been opened for its rewrite when the act stopped, so it may be cut"
            " short or empty:"
        )
        cut_short = (  # typed by hand
            f"{head} git --literal-pathspecs restore -- {rel} brings back the text git's index holds"
            if tracked
            else f"{head} git keeps no copy of it, so its text may be lost"
        )
        place = at_new_line(teach=False).splitlines()[0]
        wanted = INTERRUPTED + "\n" + place + "\n" + cut_short + "\n" + STOPPED_MIDWAY + "\n"
        if (done.code, done.stderr) != (KILLED, wanted):
            problems.append(
                f"an interrupt as rewrite {k} opens: exit {done.code}: {done.stdout}{done.stderr}"
            )
    if seen != {True, False}:
        problems.append(f"the rewrites cut short were not one tracked and one untracked: {seen}")
    problems.extend(second_interrupt_writing())
    # once the closing scan is about to print its verdict, before it prints, as it prints and after, the
    # line is the one sentence that says the verdict may stand above or may be missing
    for label, args, setup, spec, closing in (
        ("after the scan's verdict", (OLD, NEW), None, "return:scan_mode:1", VERDICT_MAY),
        (
            "--ids, after the scan's verdict",
            ("--ids",),
            hand_moved_for_ids,
            "return:scan_mode:1",
            VERDICT_MAY,
        ),
        ("as the scan's verdict prints", (OLD, NEW), None, "return:report_scan:1", VERDICT_MAY),
        ("--ids, as its verdict prints", ("--ids",), hand_moved_for_ids, "return:report_scan:1", VERDICT_MAY),
        ("before the scan's verdict prints", (OLD, NEW), None, "report_scan@scan_mode:1", VERDICT_MAY),
    ):
        late = moving_consumer()
        if setup is not None:
            setup(late)
        done = mover(late, *args, env=interrupt_at(H.scratch_dir(), spec))
        verdict = done.stdout.splitlines()[-1] if done.stdout else ""
        wanted = INTERRUPTED + "\n" + (closing + "\n" if closing else "")
        printed = verdict.startswith(("GREEN: ", "RED: "))
        if (done.code, done.stderr) != (KILLED, wanted) or printed == spec.startswith("report_scan@"):
            problems.append(f"an interrupt {label}: exit {done.code}: {done.stdout}{done.stderr}")
    # --ids interrupted as its first rewrite is about to open: nothing was opened, and the line says only what
    # may be, the tree unchanged
    early = moving_consumer()
    hand_moved_for_ids(early)
    state = whole_state(early)
    done = mover(early, "--ids", env=interrupt_at(H.scratch_dir(), "open@act:1"))
    maybe = (  # typed by hand
        "BROKEN: docs/notes/two.md may have been opened for its rewrite when the act stopped, so it may be"
        " cut short or empty: git --literal-pathspecs restore -- docs/notes/two.md brings back the text git's"
        " index holds"
    )
    wanted = INTERRUPTED + "\n" + maybe + "\n" + STOPPED_MIDWAY + "\n"
    if (done.code, done.stderr) != (KILLED, wanted) or whole_state(early) != state:
        problems.append(
            f"an interrupt as --ids's first rewrite opens: exit {done.code}: {done.stdout}{done.stderr}"
        )
    problems.extend(lines_from_elsewhere())
    problems.extend(taught_commands())
    # the closing's own look at a folder of the move: one whose parent can be listed and not searched cannot
    # be asked whether it is a folder, on any Python, and the line says nobody can say where the file stands
    if os.geteuid() != 0:
        looked = moving_consumer()
        shut = looked.root / "docs/half"
        (shut / "made").mkdir(parents=True)
        observer = Closing(root=looked.root, move=(OLD, NEW), planned=(shut / "made",))
        shut.chmod(0o444)  # readable: its names are listed; not searchable: no name in it can be asked
        try:
            said = observer.interrupted()
        finally:
            shut.chmod(0o755)
        if said != either_line():
            problems.append(f"a folder of the move that cannot be asked: {said}")
    # --moved moves nothing: only the flag set before the first write tells a rewrite, the one thing the
    # line cannot observe; before the first write nothing was changed
    for label, env, closing in (
        ("--moved, after the first write", path_with(dying), STOPPED_MIDWAY),
        ("--moved, in the plan", interrupt_at(H.scratch_dir(), "_plan:1"), STOPPED_NOTHING),
    ):
        by_hand = moving_consumer()
        hand_moved(by_hand)
        done = mover(by_hand, "--moved", OLD, NEW, env=env)
        if (done.code, done.stderr) != (KILLED, INTERRUPTED + "\n" + closing + "\n"):
            problems.append(f"an interrupt {label}: exit {done.code}: {done.stdout}{done.stderr}")
    return problems


def second_interrupt_writing() -> list[str]:
    """A second interrupt while the line is made, a document open: the line names the document."""
    problems: list[str] = []
    # a second interrupt while the line is made, a document open: the line cannot look, so it says nobody can
    # say where the file stands, and still names the document that may be cut short or empty, with no
    # command, since a command's path would need the working folder
    # the second by statement (sys.settrace): the profile hook that landed the first is turned off by the
    # interrupt it raised, as CPython turns off a profile function that raises
    # the third: the first interrupt right after the first open, the second as `_place` reads the move
    for second in (
        "return:open@act:2,line:_held:3",
        "return:open@act:2,line:from_here:1",
        "return:open@act:1,line:_place:2",
    ):
        twice = moving_consumer()
        done = mover(twice, OLD, NEW, env=interrupt_at(H.scratch_dir(), second))
        emptied = [rel for rel in (NEW, "docs/notes/two.md") if (twice.root / rel).read_bytes() == b""]
        if len(emptied) != 1:
            problems.append(f"a second interrupt at {second}: emptied {emptied}: {done.stderr}")
            continue
        cut_unknown = (  # typed by hand
            f"BROKEN: {emptied[0]} may have been opened for its rewrite when the act stopped, so it may be"
            " cut"
            " short or empty: where git's index holds it, git restore brings that text back; else it may be"
            " lost"
        )
        wanted = "\n".join([INTERRUPTED, either_line().splitlines()[0], cut_unknown, STOPPED_MIDWAY]) + "\n"
        if (done.code, done.stderr) != (KILLED, wanted):
            problems.append(
                f"a second interrupt at {second}, a document open: exit {done.code}: {done.stderr}"
            )
    return problems


def lines_from_elsewhere() -> list[str]:
    """The line's commands from a subfolder, a second interrupt while the line is made, and an interrupt
    while a failure's closing looks."""
    problems: list[str] = []
    # from a subfolder: every command the line prints gives its paths from where the mover ran, as the user
    # typed them, quoted, options ended; the prose names them from the repository's top
    here = moving_consumer()
    env = interrupt_at(H.scratch_dir(), "return:_move:1")
    done = mover(here, "notes/one.md", "moved/deep/first.md", cwd="docs", env=env)
    wanted_lines = [
        INTERRUPTED,
        f"BROKEN: the act stopped after git moved {OLD} to {NEW}: the file stands at {NEW}; to finish the"
        " move,"
        f' run sh "{MOVER.resolve()}" --moved -- notes/one.md moved/deep/first.md; to undo it, run git mv --'
        " moved/deep/first.md notes/one.md && rmdir -- moved/deep moved",
        STOPPED_MIDWAY,
    ]
    if (done.code, done.stderr.splitlines()) != (KILLED, wanted_lines):
        problems.append(f"an interrupt from docs/ as the move returns: exit {done.code}: {done.stderr}")
    cut = moving_consumer()
    env = interrupt_at(H.scratch_dir(), "open@act:1")
    done = mover(cut, "notes/one.md", "moved/deep/first.md", cwd="docs", env=env)
    restores = [line for line in done.stderr.splitlines() if " may have been opened for its rewrite " in line]
    restore_ok = len(restores) == 1 and any(
        restores[0].startswith(f"BROKEN: {top} may have been opened")
        and restores[0].endswith(
            f"git --literal-pathspecs restore -- {from_docs} brings back the text git's index holds"
        )
        for top, from_docs in ((NEW, "moved/deep/first.md"), ("docs/notes/two.md", "notes/two.md"))
    )
    if done.code != KILLED or not restore_ok:
        problems.append(f"an interrupt from docs/ as a rewrite opens: exit {done.code}: {done.stderr}")
    # the mover's own code asks for the working folder, where the system may not give it: the stated failure
    # naming the working folder, then that nothing was changed; never the defect line
    if os.geteuid() != 0:
        stood = moving_consumer()
        mover_harness = Harness(SCRIPTS, "move-document.sh", "move-document.py", start.GATE.namespace)
        args = ["notes/one.md", "moved/deep/first.md"]
        done, refused = mover_harness.run_below_shut(stood.root / "docs", stood.root, args)
        working = (  # typed by hand
            "BROKEN: the working folder cannot be reached (Permission denied), so nobody can say what stands"
            " there — fix: repair what the brackets name — the system's own reason, which may lie in a folder"
            " above the path, or above the target of a link on it — then run it again"
        )
        # the stated line, the closing line, then the traceback, which always stands
        head = working + "\n" + STOPPED_NOTHING + "\nTraceback (most recent call last):\n"
        if refused and ((done.code, done.stdout) != (1, "") or not done.stderr.startswith(head)):
            problems.append(f"the mover where the working folder cannot be reached: {done}")
        if not refused and "unexpected failure inside the checker" in done.stderr:
            problems.append(f"the mover below a shut folder: {done}")
    # a second interrupt while the line is made, outside its look: the line says nobody can say
    second = moving_consumer()
    env = {
        **fake_git(H.scratch_dir() / "git.log", cut_move="after"),
        **interrupt_at(H.scratch_dir(), "from_here:1"),
    }
    done = mover(second, OLD, NEW, env=env)
    if (done.code, done.stderr) != (KILLED, INTERRUPTED + "\n" + either_line() + "\n"):
        problems.append(f"a second interrupt while the line is made: exit {done.code}: {done.stderr}")
    # an interrupt while a failure's closing looks: the failure's line, then the interrupt as the guard
    # handles it, the process dying by the signal; the tree as it was
    failing = moving_consumer()
    state = whole_state(failing)
    env = interrupt_at(H.scratch_dir(), "_indexed@where:1")  # the closing's look, not the preflight's
    done, after, _ = under_mode(failing, "docs/notes/two.md", 0o444, OLD, NEW, env=env)
    wanted = UNWRITABLE.format(path="docs/notes/two.md") + "\n" + INTERRUPTED + "\n" + STOPPED_NOTHING + "\n"
    if (done.code, done.stderr) != (KILLED, wanted) or after != state:
        problems.append(f"an interrupt while a failure's line looks: exit {done.code}: {done.stderr}")
    return problems


def folds_case() -> bool:
    """Whether the disk under the scratch folder answers for a name in another case."""
    folder = H.scratch_dir()
    (folder / "case-probe").write_text("", encoding="utf-8")
    return (folder / "CASE-PROBE").exists()


def taught(line: str, before: str, after: str = "") -> str:
    """The command a line teaches, between `before` and `after`; empty where it teaches none."""
    if before not in line:
        return ""
    rest = line.split(before, 1)[1]
    return rest.split(after, 1)[0] if after else rest


def taught_commands() -> list[str]:
    """Every command a closing line teaches names the path it means, when pasted. A path the echo rule would
    change, a backslash or a line break, is named as echoed, with no command. git reads every path literally:
    `?`, `*`, `[` and a leading `:` name only themselves, in the restore taught and in the index asked. The
    finish by --moved is taught only where the old path was seen gone, so not after a rename in case alone
    where the disk ignores case. The either line, where a rewrite may have begun, teaches no git mv."""
    problems: list[str] = []
    for new, shown in (
        ("docs/notes/a\\b.md", "docs/notes/a\\\\b.md"),
        ("docs/notes/a\nb.md", "docs/notes/a\\nb.md"),
    ):
        consumer = moving_consumer()
        done = mover(consumer, OLD, new, env=interrupt_at(H.scratch_dir(), "return:_move:1"))
        wanted = (  # typed by hand
            f"{INTERRUPTED}\nBROKEN: the act stopped after git moved {OLD} to {shown}: the file stands at"
            f" {shown}; {shown} cannot be given to a shell as printed, so no command is given to finish or"
            f" undo the move\n{STOPPED_MIDWAY}\n"
        )
        if (done.code, done.stderr) != (KILLED, wanted):
            problems.append(f"a new path {shown}: exit {done.code}: {done.stderr}")
    # the finish and the undo as printed, each run by a POSIX shell where the mover ran: green, and the tree
    # as it was
    for which in ("finish", "undo"):
        consumer = moving_consumer()
        state = whole_state(consumer)
        done = mover(consumer, OLD, NEW, env=interrupt_at(H.scratch_dir(), "return:_move:1"))
        line = done.stderr.splitlines()[1] if done.code == KILLED else ""
        command = (
            taught(line, "to finish the move, run ", "; to undo it")
            if which == "finish"
            else taught(line, "to undo it, run ")
        )
        ran = subprocess.run(  # noqa: S602 — the point is to run the line as a reader would paste it
            command,
            shell=True,
            cwd=consumer.root,
            capture_output=True,
            text=True,
            env=H.environment(),
            check=False,
        )
        last = ran.stdout.splitlines()[-1] if ran.stdout else ""
        ok = (
            ran.returncode == 0 and last.startswith("GREEN: const-referencing: ")
            if which == "finish"
            else ran.returncode == 0 and whole_state(consumer) == state
        )
        if not ok:
            problems.append(
                f"the {which} as printed: {done.stderr}: exit {ran.returncode}: {ran.stdout}{ran.stderr}"
            )
    # a document being written whose path holds a backslash or a line break: named as echoed, no command
    for rel, shown in (("d/t\\w.md", "d/t\\\\w.md"), ("d/t\nw.md", "d/t\\nw.md")):
        consumer = H.fresh_consumer((Write(rel, "# T\n"),))
        with contextlib.chdir(consumer.root):
            line = Closing(root=consumer.root, writing=rel).interrupted()
        wanted = (  # typed by hand
            f"BROKEN: {shown} may have been opened for its rewrite when the act stopped, so it may be cut"
            f" short or empty: git's index holds its text, which git restore can bring back; {shown} cannot"
            " be given to a shell as printed, so no command is given to bring its text back"
        )
        if line != wanted:
            problems.append(f"a document being written, {shown}: {line}")
    # where git cannot say whether its index holds the document, as outside a repository, the same
    loose = H.scratch_dir()
    with contextlib.chdir(loose):
        line = Closing(root=loose, writing="d/t\\w.md").interrupted()
    wanted = (  # typed by hand
        "BROKEN: d/t\\\\w.md may have been opened for its rewrite when the act stopped, so it may be cut"
        " short or empty: where git's index holds it, git restore brings that text back; else it may be"
        " lost; d/t\\\\w.md cannot be given to a shell as printed, so no command is given to bring its text"
        " back"
    )
    if line != wanted:
        problems.append(f"a document being written, git unable to say: {line}")
    problems.extend(literal_paths())
    problems.extend(finish_precondition())
    problems.extend(cut_line_through_a_link())
    return problems


def literal_paths() -> list[str]:
    """git reads every path literally, in the restore a line teaches and in the index the line asks."""
    problems: list[str] = []
    # the restore taught, run as printed: it brings back the document alone, never a neighbour its name
    # matches as a pattern, nor one a leading `:` would name
    for rel, neighbour, here in (
        ("d/b?.md", "d/b1.md", ""),
        ("d/b*.md", "d/b1.md", ""),
        ("d/b[1].md", "d/b1.md", ""),
        ("d/:b.md", "d/b.md", "d"),
    ):
        consumer = H.fresh_consumer((Write(rel, "# kept\n"), Write(neighbour, "# neighbour\n")))
        (consumer.root / rel).write_text("", encoding="utf-8")  # emptied by the open
        (consumer.root / neighbour).write_text("# edited\n", encoding="utf-8")  # an edit of the user's own
        where = consumer.root / here
        with contextlib.chdir(where):
            line = Closing(root=consumer.root, writing=rel).interrupted()
        command = taught(line, "cut short or empty: ", " brings back the text git's index holds")
        ran = subprocess.run(  # noqa: S602 — as above
            command, shell=True, cwd=where, capture_output=True, text=True, check=False
        )
        texts = ((consumer.root / rel).read_text(), (consumer.root / neighbour).read_text())
        if ran.returncode != 0 or texts != ("# kept\n", "# edited\n"):
            problems.append(f"the restore of {rel} as printed: {command!r}: {ran.stderr}: {texts}")
    # git's index asked by the exact name: an untracked `c?.md` beside a tracked `c1.md` is not held, and the
    # mover refuses to move it as no file git lists
    consumer = H.fresh_consumer((Write("docs/notes/c1.md", "# C\n"),))
    consumer.write("docs/notes/c?.md", "# Q\n")
    with contextlib.chdir(consumer.root):
        line = Closing(root=consumer.root, writing="docs/notes/c?.md").interrupted()
    if _indexed(consumer.root, "docs/notes/c?.md") is not False or not line.endswith(
        ": git keeps no copy of it, so its text may be lost"
    ):
        problems.append(f"an untracked c?.md beside a tracked c1.md: {line}")
    state = whole_state(consumer)
    done = mover(consumer, "docs/notes/c?.md", "docs/notes/z.md")
    if done.stderr.splitlines()[:1] != [messages.v5_not_listed("docs/notes/c?.md").render()] or (
        whole_state(consumer) != state
    ):
        problems.append(f"the mover asked to move an untracked c?.md: exit {done.code}: {done.stderr}")
    # an old path `a?.md` moved, a tracked `a1.md` beside it: the file stands at the new path
    consumer = H.fresh_consumer((Write("d/a?.md", "# A\n"), Write("d/a1.md", "# One\n")))
    consumer.git("mv", "--", "d/a?.md", "d/new.md")
    if where_it_stands(consumer.root, "d/a?.md", "d/new.md") != "d/new.md":
        problems.append("an old path a?.md beside a tracked a1.md: not at the new path")
    return problems


def cut_line_through_a_link() -> list[str]:
    """A document that is a link: the mover writes through it, so the cut line asks git about the file the
    link leads to and teaches the restore of that file, never of the link."""
    problems: list[str] = []
    head = (  # typed by hand
        "BROKEN: d/l.md may have been opened for its rewrite when the act stopped, so it may be cut short or"
        " empty:"
    )
    # a tracked link to an untracked file: git keeps the link, not the text, so no restore is taught
    consumer = H.fresh_consumer((Write("d/a.md", "# A\n"),))
    consumer.write("d/t.md", "# T\n")
    os.symlink("t.md", consumer.root / "d/l.md")
    consumer.git("add", "--", "d/l.md")
    with contextlib.chdir(consumer.root):
        line = Closing(root=consumer.root, writing="d/l.md").interrupted()
    if line != f"{head} git keeps no copy of it, so its text may be lost":  # typed by hand
        problems.append(f"a tracked link to an untracked file: {line}")
    # an untracked link to a tracked file: the restore names the file, and run as printed brings its text back
    for here in ("", "d"):
        consumer = H.fresh_consumer((Write("d/t.md", "# kept\n"),))
        os.symlink("t.md", consumer.root / "d/l.md")
        (consumer.root / "d/t.md").write_text("", encoding="utf-8")  # emptied by the open, through the link
        where = consumer.root / here
        with contextlib.chdir(where):
            line = Closing(root=consumer.root, writing="d/l.md").interrupted()
        shown = "t.md" if here else "d/t.md"
        wanted = f"{head} git --literal-pathspecs restore -- {shown} brings back the text git's index holds"
        command = taught(line, "cut short or empty: ", " brings back the text git's index holds")
        ran = subprocess.run(  # noqa: S602 — as above
            command, shell=True, cwd=where, capture_output=True, text=True, check=False
        )
        text = (consumer.root / "d/t.md").read_text()
        if (
            line != wanted
            or ran.returncode != 0
            or text != "# kept\n"
            or not (consumer.root / "d/l.md").is_symlink()
        ):
            problems.append(
                f"an untracked link to a tracked file, from {here!r}: {line}: {ran.stderr}: {text!r}"
            )
    # a link that leads outside the repository: git keeps no copy of that file
    consumer = H.fresh_consumer((Write("d/a.md", "# A\n"),))
    outside = H.scratch_dir() / "outside.md"
    outside.write_text("# O\n", encoding="utf-8")
    os.symlink(outside, consumer.root / "d/l.md")
    consumer.git("add", "--", "d/l.md")
    with contextlib.chdir(consumer.root):
        line = Closing(root=consumer.root, writing="d/l.md").interrupted()
    if line != f"{head} git keeps no copy of it, so its text may be lost":
        problems.append(f"a link that leads outside the repository: {line}")
    return problems


def finish_precondition() -> list[str]:
    """The either line, where a rewrite may have begun, teaches no git mv; the finish is taught only where the
    system said the old path is gone, and the undo not where the system refused that question."""
    problems: list[str] = []
    # where nobody can say where the file stands after a rewrite flag: the either line teaches no git mv
    consumer = moving_consumer()
    consumer.write(NEW, ONE)  # both paths on the disk, the new one untracked: the two do not agree
    with contextlib.chdir(consumer.root):
        line = Closing(root=consumer.root, move=(OLD, NEW), rewrote=True).interrupted()
    if line != either_line() or "git mv" in line:
        problems.append(f"the either line after a rewrite flag: {line}")
    # the old path's folder can be listed and not searched: the system will not say whether the old path is
    # gone, so neither the finish nor the undo is taught: git mv could not put the file back there either
    if os.geteuid() != 0:
        shut = moving_consumer()
        shut.git("mv", "--", OLD, "docs/moved.md")
        (shut.root / "docs/notes").chmod(0o444)
        try:
            with contextlib.chdir(shut.root):
                line = Closing(root=shut.root, move=(OLD, "docs/moved.md")).interrupted()
        finally:
            (shut.root / "docs/notes").chmod(0o755)
        wanted = (  # typed by hand
            f"BROKEN: the act stopped after git moved {OLD} to docs/moved.md: the file stands at"
            f" docs/moved.md; the system will not say whether {OLD} is gone, so no command is given to finish"
            " or undo the move\n" + STOPPED_MIDWAY
        )
        if line != wanted:
            problems.append(f"the old path's folder not searchable: {line}")
    # a rename in case alone where the disk ignores case: the finish is not taught, and the undo as printed
    # brings the file back; where the disk keeps case, the case of item 80 teaches the finish
    if folds_case():
        consumer = moving_consumer()
        state = whole_state(consumer)
        done = mover(
            consumer, OLD, "docs/notes/One.md", env=fake_git(H.scratch_dir() / "git.log", cut_move="after")
        )
        line = done.stderr.splitlines()[1] if done.code == KILLED else ""
        command = taught(line, "to undo it, run ")
        ran = subprocess.run(  # noqa: S602 — as above
            command, shell=True, cwd=consumer.root, capture_output=True, text=True, check=False
        )
        if "to finish the move, run" in line or ran.returncode != 0 or whole_state(consumer) != state:
            problems.append(f"a rename in case alone: {line}: {command!r}: {ran.stderr}")
    return problems


def interrupt_anywhere() -> list[str]:
    """An interrupt at a statement picked at random among those `_move`, `_move_back` and `_unmake`
    run: wherever it lands, the line says what the tree shows. The two last run in the move back after a
    refusal in the plan. The seed is in each problem, so that a red run can be run again."""
    problems: list[str] = []
    seed = random.randrange(1 << 30)
    draw = random.Random(seed)
    # each function's statements as one move runs them, a few over: 22 in `_move` to NEW, 4 in `_move_back`,
    # 9 in `_unmake` (counted on 2026-11-15); a draw past the last lands nowhere and is passed over
    spans = {"_move": 24, "_move_back": 5, "_unmake": 10}
    for name in ("_move", "_move", "_move_back", "_move_back", "_unmake", "_unmake"):
        k = draw.randint(1, spans[name])
        consumer = moving_consumer()
        env = interrupt_at(H.scratch_dir(), f"line:{name}:{k}")
        if name == "_move":
            done = mover(consumer, OLD, NEW, env=env)
        else:
            done, _, _ = under_mode(consumer, "docs/notes/two.md", 0o444, OLD, NEW, env=env)
        if done.code != KILLED:
            continue  # the function ran fewer than k statements: no interrupt landed
        wanted = INTERRUPTED + "\n" + observed_line(consumer) + "\n"
        if done.stderr != wanted:
            problems.append(f"seed {seed}, line:{name}:{k}: exit {done.code}: {done.stderr}")
    return problems


def notes_only(consumer: Consumer) -> None:
    consumer.write("constitution.yaml", dials_text(own(territories=["docs/notes/**"])))
    consumer.commit()


def hand_moved(consumer: Consumer) -> None:
    (consumer.root / NEW).parent.mkdir(parents=True)
    consumer.git("mv", OLD, NEW)


def hand_moved_for_ids(consumer: Consumer) -> None:
    """The move by hand of item 63, with the one link left that only the id can repair."""
    hand_moved(consumer)
    two = TWO.replace(", [r]", "").replace("[r]: one.md\n", "")
    consumer.write(
        "docs/notes/two.md",
        two + '\n<a href="one.md#k1">\nnote-one\n</a> and <a href="one.md">`note-one`</a>.\n',
    )


STOPPED_NOTHING = "BROKEN: the move could not run — nothing was changed"
STOPPED_MIDWAY = (  # typed by hand
    "BROKEN: the act stopped midway — documents may have been rewritten, and the check of the whole tree"
    " may not have run: look at git status, repair the cause, then run the scan"
)


@item(81, "a failure after the move says the act stopped midway, never that nothing changed")
def test_mover_says_when_it_stopped_midway() -> None:
    """A failure after the move must not claim that nothing was changed."""
    consumer = moving_consumer()
    dying = 'case "$1" in --version) echo "lychee 0.24.2";; *) echo "error: gone wrong" >&2; exit 3;; esac\n'
    merged = H.environment(path_with(dying))
    done = subprocess.run(
        [H.sh, str(MOVER), OLD, NEW],
        cwd=consumer.root,
        capture_output=True,
        text=True,
        env=merged,
        check=False,
    )
    ok = (  # the closing lines, typed by hand: where the file stands, as observed, then the midway line
        done.returncode == 1
        and done.stderr.splitlines()[-2:] == at_new_line(teach=False).splitlines()
        and messages.v4_nothing_changed() not in done.stderr
        and (consumer.root / NEW).exists()
    )
    assert ok, done.stdout + done.stderr
    # --moved moves nothing itself: its first rewrite is what makes a later failure a stop midway
    by_hand = moving_consumer()
    hand_moved(by_hand)
    late = subprocess.run(
        [H.sh, str(MOVER), "--moved", OLD, NEW],
        cwd=by_hand.root,
        capture_output=True,
        text=True,
        env=merged,
        check=False,
    )
    lines = late.stderr.splitlines()
    assert late.returncode == 1 and lines[-1:] == [STOPPED_MIDWAY] and STOPPED_NOTHING not in lines, (
        late.stderr
    )


@item(82, "the mover keeps CRLF and a byte order mark, and leaves a file that is not UTF-8 alone")
def test_mover_keeps_every_other_character() -> None:
    """CRLF line endings and a byte order mark survive a rewrite; a file that is not UTF-8 is
    left alone, and the mover says so."""
    consumer = H.fresh_consumer((Write(OLD, ONE),))
    crlf = "\ufeff# Two\r\n\r\nSee [one](one.md).\r\n"
    (consumer.root / "docs/notes/crlf.md").write_bytes(crlf.encode("utf-8"))
    (consumer.root / "docs/notes/latin.md").write_bytes("# Caf\xe9\n\nSee [one](one.md).\n".encode("latin-1"))
    odd_latin = (
        "docs/notes/l\\y" + "n" * 80 + ".md"
    )  # a path over 80 characters with a backslash: named whole
    (consumer.root / odd_latin).write_bytes("# Caf\xe9\n\nSee [one](one.md).\n".encode("latin-1"))
    consumer.commit()
    done = mover(consumer, OLD, NEW)
    after = (consumer.root / "docs/notes/crlf.md").read_bytes().decode("utf-8")
    latin = (consumer.root / "docs/notes/latin.md").read_bytes()
    assert after == crlf.replace("one.md", "../moved/deep/first.md"), f"CRLF document: {after!r}"
    assert b"Caf\xe9" in latin and b"(one.md)" in latin, "the latin-1 file was rewritten"
    assert messages.v2_left_alone("docs/notes/latin.md") in done.stdout, done.stdout
    assert (
        "LEFT ALONE: docs/notes/l\\\\y" + "n" * 80 + ".md is not UTF-8 text — its links, if any, were not"
        " repaired" in done.stdout.splitlines()
    ), done.stdout
    # a moved file that is no Markdown is moved and nothing in it is rewritten
    plain = moving_consumer()
    plain.write("tools/guide.txt", "see [a](../docs/notes/one.md)\n")
    plain.commit()
    moved_plain = mover(plain, "tools/guide.txt", "tools/sub/guide.txt")
    assert (plain.root / "tools/sub/guide.txt").read_text() == "see [a](../docs/notes/one.md)\n"
    assert "0 file(s) rewritten, 0 link(s), 0 mention(s) listed; the whole tree is checked next" in (
        moved_plain.stdout.splitlines()
    ), moved_plain.stdout


@item(83, "a new path under a file, and a git mv that git refuses: refused, no directory left behind")
def test_mover_refuses_cleanly() -> None:
    consumer = moving_consumer()
    before = porcelain(consumer)
    under_a_file = mover(consumer, OLD, "docs/notes/two.md/inside.md")
    (consumer.root / ".git" / "index.lock").write_text("")
    locked = mover(consumer, OLD, "brand/new/dir/first.md")
    (consumer.root / ".git" / "index.lock").unlink()
    # the path under a file, and git's own line naming the repository, are whole, escaped, over 80 characters
    odd = moving_consumer()
    odd.write(HOOK_RAW, note("# W\n", "note-w"))
    odd.commit()
    under_odd = mover(odd, OLD, HOOK_RAW + "/inside.md")
    parent = H.scratch_dir()
    in_folder = Consumer(parent / BS_DIR).build()
    in_folder.write(OLD, ONE)
    in_folder.commit()
    (in_folder.root / ".git" / "index.lock").write_text("")
    locked_odd = mover(in_folder, OLD, "brand/new/dir/first.md")
    broken_first_line(
        under_odd,
        f"BROKEN: {HOOK_SHOWN} is a file, so nothing can lie inside it — fix: name a new path whose"
        " directories exist or can be made",
    )
    broken_first_line(
        locked_odd,
        f"BROKEN: git mv refused: fatal: Unable to create '{parent}/{BS_DIR_SHOWN}/.git/index.lock':"
        " File exists. — fix: repair what git names, then run the move again",
    )
    broken_first_line(under_a_file, messages.v5_parent_is_a_file("docs/notes/two.md").render())
    assert locked.code == 1 and "BROKEN: git mv refused: " in locked.stderr, locked.stderr
    assert messages.v4_nothing_changed() in locked.stderr, "no closing line"
    assert not (consumer.root / "brand").exists(), "directories made for a move git refused were left behind"
    assert porcelain(consumer) == before, "the tree changed"


@item(84, "the mover escapes a space in a link; a longer name is no mention of a shorter one")
def test_mover_quotes_and_bounds() -> None:
    """A new name with a space is escaped in the link, so it stays a link; a longer name that ends
    in the old one is no mention of it."""
    consumer = H.fresh_consumer(
        (
            Write("docs/notes/a.md", note("# A\n", "note-a")),
            Write("docs/notes/b.md", note(body("See [a](a.md). The file data.md is another."), "note-b")),
            Write("docs/notes/data.md", note("# D\n", "note-d")),
        )
    )
    done = mover(consumer, "docs/notes/a.md", "docs/notes/new name.md")
    b = (consumer.root / "docs/notes/b.md").read_text()
    assert "See [a](new%20name.md)." in b, f"the link: {b}"
    expect(done, 0, messages.v4_count(1, 1, 0), "stdout")
    expect(scan(consumer), 0, "and 1 link(s) examined", "stdout")
    # the form of a link is kept: a query, a leading slash and angle brackets stay as written, and a document
    # at the top of the repository is no mention of a path that climbs out of it
    forms = moving_consumer()
    forms.write(
        "README.md",
        "# R\n\nSee [one](docs/notes/one.md?plain=1#k1), [r](/docs/notes/one.md), [s](<docs/notes/one.md>)"
        " and [q](docs/notes/one.md?x).\nAlso ../docs/notes/one.md here.\n",
    )
    forms.commit()
    moved = mover(forms, OLD, "docs/moved/new name.md")
    assert (forms.root / "README.md").read_text() == (
        "# R\n\nSee [one](docs/moved/new%20name.md?plain=1#k1), [r](/docs/moved/new%20name.md),"
        " [s](<docs/moved/new name.md>) and [q](docs/moved/new%20name.md?x).\nAlso ../docs/notes/one.md"
        " here.\n"
    )
    assert "REWROTE: README.md: 4 link(s)" in moved.stdout.splitlines(), moved.stdout
    assert "MENTION: README.md" not in moved.stdout, moved.stdout


@item(85, "reference-style links: a usage is a link, and is judged by what its label opens")
def test_reference_style_links() -> None:
    definitions = f"\n\n[o]: {TO_OWNER}\n[r]: ../policies/root-policy.md\n"
    astray = messages.r3_id_link_astray(DOC, LINE, OWNER_ID, "../policies/root-policy.md", OWNER, TO_OWNER)
    passes(f"# Fixture\nSee [`{OWNER_ID}`][o], [{OWNER_ID}][O] and [o].{definitions}")
    blocks(f"# Fixture\nSee [{OWNER_ID}][r].{definitions}", astray)
    passes(f"# Fixture\nSee [REQ-7][r].{definitions}")
    # a usage in the text of an `<a href>` is still a link, with its own R3
    blocks(f'# Fixture\nSee <a href="{TO_OWNER}">[{OWNER_ID}][r]</a>.{definitions}', astray)


@item(86, "a fence indented under a list item is code")
def test_a_fence_under_a_list_item() -> None:
    shown = "# F\n\n1. Configure:\n\n    ```yaml\n    # implements REQ-7\n\n    key: value\n    ```\n"
    deeper = "# F\n\n- a\n  - b\n\n      ~~~\n      REQ-7\n\n      more\n      ~~~\n"
    passes(shown)
    passes(deeper)


@item(87, "R4 leaves alone a route, an address, a tilde path and a bare home directory")
def test_what_is_no_path_on_one_machine() -> None:
    lines = [
        "The route `/home/feed` and the page https://example.invalid/home/ann/page are no machines.",
        "Neither is ~/Users/x, nor docs/home/ann/x.md, nor a bare /home/ or /Users/.",
    ]
    passes("# F\n\n" + "\n".join(lines) + "\n")


@item(88, "started inside the repository, the gate still takes nothing from its lychee files")
def test_owned_invocation_from_inside() -> None:
    """The gate started with the repository as its working directory — as a hook is — still takes
    nothing from the repository's own lychee files."""
    consumer = H.fresh_consumer()
    consumer.write(SOURCE, source("See [x](gone.md)."))
    consumer.write(".lycheeignore", "gone.md\n")
    consumer.write("lychee.toml", 'exclude_path = ["docs"]\n')
    merged = H.environment()
    done = subprocess.run(
        [H.sh, str(SCRIPTS / "check-references.sh"), "--scan"],
        cwd=consumer.root,
        capture_output=True,
        text=True,
        env=merged,
        check=False,
    )
    finding = messages.r5_no_target(SOURCE, LINE, "gone.md")
    expect(Result(done.returncode, done.stdout, done.stderr), 2, finding.render(), "stdout")


@item(89, "one large document, and openers never closed, are judged in seconds")
def test_one_large_document() -> None:
    """A table of 4,000 rows and 8,000 links, and two openers that are never closed, repeated:
    each judged in seconds, far inside the hook's timeout."""
    table = "".join(f"| [r{n}](t.md#k1) | `code{n}` | [s{n}](t.md) |\n" for n in range(4000))
    timings: list[str] = []
    shapes = {
        "table": table,
        "<a": "<a " * 20000,
        "<a href": '<a href="x"> ' * 20000,
        "<!--": "<!-- " * 20000,
        "[": "[" * 20000,
        "ticks": "`x` " * 30000,
    }
    for name, text in shapes.items():
        began = time.monotonic()
        result, _ = gate_on(Write(SOURCE, source("x") + text), files={TARGET: TARGET_TEXT})
        took = time.monotonic() - began
        timings.append(f"{name} {took:.1f} s")
        if result.code != 0 or took > 5:
            pytest.fail(f"{name}: exit {result.code} after {took:.1f} s: {result.stderr[:200]}")


@item(90, "after the write of an uncovered document, the covered links it broke are reported")
def test_uncovered_write_that_breaks_a_covered_link() -> None:
    only_source = own(territories=["*.md", "!" + TARGET])
    broken_target = TARGET_TEXT.replace('<a id="k1"></a>\n', "")
    files = {TARGET: broken_target, SOURCE: source("See [x](t.md#k1).")}
    finding = messages.r6_no_anchor(SOURCE, LINE, "t.md#k1", "k1", TARGET, None)
    harmless = {TARGET: TARGET_TEXT, SOURCE: source("See [x](t.md#k1).")}
    expect(after_write(TARGET, files, only_source), 2, finding.render(), "stderr")
    expect(
        after_write(TARGET, harmless, only_source),
        0,
        shared.g1_green_skip(messages.g1_skip_not_covered(TARGET)),
        "stdout",
    )


@item(91, "a misspelt dial is a configuration failure, never a setting ignored in silence")
def test_a_misspelt_dial() -> None:
    result, _ = gate_on(VALID, dials_patch=own(heading_anchor="allow"))
    broken_typed(
        result,
        "BROKEN: constitution.yaml: const-referencing.heading_anchor is no dial of this module — fix: a"
        " misspelt dial would be ignored in silence, so none is: write one of accepted, bare_ids,"
        " governed_only, heading_anchors, lanes, local_paths, log_dir, mentions, severity, territories",
    )


@item(92, "one break is one finding: R6 without R7, and said once for links alike on a line")
def test_one_break_one_finding() -> None:
    """A missing anchor is R6 and not R7 as well; two links alike on one line are one finding."""
    out = tree_scan("See [a](t.md#nope) and [b](t.md#nope).")
    ok = out.code == 2 and "RED: 1 finding(s)" in out.stdout and "resolves only through" not in out.stdout
    assert ok, out.stdout


@item(93, "an `a name` is an explicit anchor; an escaped path is read for R7")
def test_anchors_by_name_and_encoded_paths() -> None:
    named = note('# N\n\n<a name="old-style"></a>\n## Section Here\n', "note-n")
    spaced = "docs/notes/my dir/t.md"
    finding = messages.r7_heading_anchor(SOURCE, LINE, "my%20dir/t.md#first-section", spaced)
    expect(
        scan_of({"docs/notes/n.md": named, SOURCE: source("See [x](n.md#old-style).")}),
        0,
        "GREEN: ",
        "stdout",
    )
    expect(
        scan_of({spaced: TARGET_TEXT, SOURCE: source("See [x](my%20dir/t.md#first-section).")}),
        2,
        finding.render(),
        "stdout",
    )
    # an `id` on any element and a `name` on an `a` are anchors; a `name` on another element is none
    markup = masking.mask('<span id="k1"></span> <a name="n1"></a> <div name="no"></div> <A NAME="n2"></A>')
    assert anchors.explicit_anchors(markup) == frozenset({"k1", "n1", "n2"})


@item(94, "a byte order mark does not open the YAML block to R4")
def test_byte_order_mark_before_the_block() -> None:
    text = "\ufeff" + document(
        "# F\n", id="note-a", type="non-authoritative", title="In /Users/ann/x.md", status="active"
    )
    expect(gate_on(Write(DOC, text))[0], 0, messages.g1_covered(), "stdout")


@item(95, "the scan's findings inside one document come in line order")
def test_scan_findings_in_line_order() -> None:
    out = scan_of(
        {TARGET: TARGET_TEXT, SOURCE: note("# S\nSee [x](gone.md).\nThen `note-t` bare.\n", "note-s")}
    ).stdout
    order = [out.find("link target gone.md"), out.find("document id 'note-t'")]
    assert -1 not in order and order == sorted(order), (
        "line 9 before line 10, whichever check found it" if order == sorted(order) else out
    )


@item(96, "a break of a kind the module has no text for is reported in the checker's words")
def test_a_break_in_words_of_lychee() -> None:
    """A kind of break this module has no text of its own for is reported in the checker's words."""
    plain = _lychee_words("Some new failure")
    odd = _lychee_words("Some\nnew failure\\ " + "w" * 90, "x\\y" + "n" * 100 + ".md")  # both only point: cut
    expect(
        plain,
        2,
        messages.r5_unresolved(SOURCE, LINE, "/nowhere/x.md", "Some new failure").render(),
        "stdout",
    )
    lychee_entry_cases()
    expect(
        odd,
        2,
        f"RED: {SOURCE}:{LINE}: link target /nowhere/x\\\\y" + "n" * 68 + "… [115 characters] does not"
        " resolve: Some\\nnew failure\\\\ " + "w" * 62 + "… [108 characters]",
        "stdout",
    )


def has_line(result: Result, line: str) -> bool:
    return line in result.stdout.splitlines()


def lychee_entry_cases() -> None:
    """The report's entries the checker may leave short: each is read for what it holds, and nothing else."""
    base: dict[str, object] = {"url": "file:///nowhere/x.md", "status": {"text": "T"}, "span": {"line": 9}}
    head = f"RED: {SOURCE}:9: link target /nowhere/x.md does not resolve: "
    # a link no link of the document can be told for keeps its fragment, named after the path
    with_fragment = _lychee_entries([{**base, "url": "file:///nowhere/x.md#frag"}])
    assert has_line(with_fragment, f"RED: {SOURCE}:9: link target /nowhere/x.md#frag does not resolve: T")
    assert has_line(
        with_fragment,
        "  fix: correct the link so that it names a file of this repository by its relative path",
    )
    no_words = _lychee_entries([{**base, "status": {}}])
    assert has_line(no_words, head), no_words.stdout
    status_is_text = _lychee_entries([{**base, "status": "bad"}])
    assert has_line(status_is_text, head), status_is_text.stdout
    no_url = _lychee_entries([{key: value for key, value in base.items() if key != "url"}])
    assert has_line(no_url, f"RED: {SOURCE}:9: link target  does not resolve: T"), no_url.stdout
    no_line = _lychee_entries([{**base, "span": {}}])
    assert has_line(no_line, f"RED: {SOURCE}:0: link target /nowhere/x.md does not resolve: T"), (
        no_line.stdout
    )
    # a missing fragment the report does not name is an anchor with no name
    nameless = _lychee_entries([{**base, "status": {"text": "Cannot find fragment"}}])
    assert has_line(nameless, f"RED: {SOURCE}:9: /nowhere/x.md has no anchor ''"), nameless.stdout
    # two breaks on one line to one target: the one without a fragment comes first
    order = _lychee_entries(
        [
            {**base, "url": "file:///nowhere/x.md#A", "status": {"text": "A"}},
            {**base, "status": {"text": "B"}},
        ]
    )
    shown = [line for line in order.stdout.splitlines() if line.startswith("RED: docs")]
    assert shown == [head + "B", f"RED: {SOURCE}:9: link target /nowhere/x.md#A does not resolve: A"], shown


def _lychee_words(text: str, name: str = "x.md") -> Result:
    entry = {"url": f"file:///nowhere/{name}", "status": {"text": text}, "span": {"line": 9, "column": 5}}
    return _lychee_entries([entry])


def _lychee_entries(entries: list[object]) -> Result:
    """The scan of a document whose checker answers with exactly these entries of its report, for the
    document `SRC` stands for."""
    report = json.dumps({"error_map": {"SRC": entries}})
    # the fake's PATH holds no cat: the shell's own read and printf do
    script = (
        'case "$1" in --version) echo "lychee 0.24.2";; *) while read -r _; do :; done;'
        ' while IFS= read -r line; do printf "%s\\n" "$line"; done < "$0.json"; exit 2;; esac\n'
    )
    env = path_with(script)
    consumer = H.fresh_consumer()
    consumer.write(SOURCE, source("See [x](gone.md)."))
    Path(env["PATH"], "lychee.json").write_text(
        report.replace("SRC", str(consumer.root / SOURCE)) + "\n"
    )  # read needs the line closed
    return H.run_gate("", args=["--scan", str(consumer.root)], env=env)


@item(97, "the mover's absences: no python3 and no shared code before the guard, no PyYAML inside it")
def test_mover_entry_absences() -> None:
    """The mover's own exits before the guard — no python3, an install without the shared code — and
    the shared C2 inside it, closed by the mover's clause."""
    consumer = moving_consumer()
    bare = H.scratch_dir()
    os.symlink(shutil.which("dirname") or "/usr/bin/dirname", bare / "dirname")
    no_python = subprocess.run(
        [H.sh, str(MOVER), OLD, NEW],
        cwd=consumer.root,
        capture_output=True,
        text=True,
        env=H.environment({"PATH": str(bare)}),
        check=False,
    )
    no_shared = subprocess.run(  # the shared package missing for python3: no site-packages, no shared folder
        [sys.executable, "-S", str(SCRIPTS / "move-document.py"), OLD, NEW],
        cwd=consumer.root,
        capture_output=True,
        text=True,
        env=H.environment({"PYTHONPATH": ""}, shared=False),
        check=False,
    )
    shadow = H.scratch_dir()  # the shared C2, printed by the preflight, closes with the mover's own clause
    (shadow / "yaml.py").write_text("raise ImportError('simulated absence')\n", encoding="utf-8")
    no_library = subprocess.run(
        [H.sh, str(MOVER), OLD, NEW],
        cwd=consumer.root,
        capture_output=True,
        text=True,
        env=H.environment({"PYTHONPATH": str(shadow)}),
        check=False,
    )
    library_first = no_library.stderr.splitlines()[0] if no_library.stderr else ""
    closing = "BROKEN: the move could not run — nothing was changed"
    assert (
        no_python.returncode == 1
        and "BROKEN: const-referencing needs python3" in no_python.stderr
        and closing in no_python.stderr
    ), no_python.stderr
    assert (
        no_shared.returncode == 1
        and no_shared.stderr.splitlines()[0]
        == "BROKEN: const-referencing needs the Python package constitution-layer-kit 2.16.0 or a later 2.x"
        " release, and python3 cannot import it — fix: install it for python3 as"
        f" {PLUGIN / 'INSTALL.md'} says"
        and closing in no_shared.stderr
    ), no_shared.stderr
    assert (
        no_library.returncode == 1
        and library_first
        == "BROKEN: const-referencing needs PyYAML — fix: run: python3 -m pip install -r"
        f" '{PLUGIN / 'requirements.txt'}' — until then nothing is moved"
        and "pass unchecked" not in no_library.stderr
        and closing in no_library.stderr
    ), no_library.stderr
    assert (consumer.root / OLD).exists(), "the file moved"


WHYS = {
    "R2": "  why: an id names a document that can move: only a link lets a reader reach it and lets a move"
    " repair it",
    "R3": "  why: a link that shows one document's id and opens another misleads every reader who trusts"
    " the text",
    "R4": "  why: it resolves on the machine it was written on and nowhere else",
    "R5": "  why: a reference that does not resolve fails the reader exactly when they need it, and nobody"
    " else sees it",
    "R6": "  why: a reference that does not resolve fails the reader exactly when they need it, and nobody"
    " else sees it",
    "R7": "  why: a generated name changes when the heading is reworded, and every link through it breaks"
    " unseen",
    "R8": "  why: outside Markdown no link checker follows a name, so it dangles unseen once the document"
    " is renamed or deleted",
    "R9": "  why: a scan that examines no document checks no link, and its green would read as a checked"
    " tree",
    "R10": "  why: a lane is silent at home; with a home that matches nothing, a bare form in a covered home"
    " document gets a wrong fix",
    "R11": "  why: a mention that reads no file finds no dangling name, and its green would read as checked"
    " files",
}


@item(98, "golden reasons: the why-line of every finding, typed by hand")
def test_golden_why_lines() -> None:
    """The reason of every finding, typed by hand: R1's is in the first golden item."""
    lint_runs = {str(case.expect.key): gate_on(case.red, dials_patch=LANES)[0].stderr for case in CASES[:4]}
    tree_out = tree_scan("See [a](gone.md), [b](t.md#nope) and [d](t.md#first-section).").stdout
    named = scan_of({SOURCE: source("x"), "tools/x.sh": "# note-gone\n"}, own(mentions=[MENTION])).stdout
    nothing = own(
        territories=["nowhere/**"],
        lanes=[{**LANE, "home": ["nowhere.md"]}],
        mentions=[{**MENTION, "files": ["src/**"]}],
    )
    dead = scan_of({}, nothing).stdout
    outputs = {**lint_runs, "R5": tree_out, "R6": tree_out, "R7": tree_out, "R8": named}
    outputs |= {"R9": dead, "R10": dead, "R11": dead}
    missing = [key for key, line in WHYS.items() if line not in outputs[key]]
    assert not missing, f"not found: {missing}"


# ------------------------------------------------------------------ found by the second validation

DYING = 'case "$1" in --version) echo "lychee 0.24.2";; *) echo "error: gone wrong" >&2; exit 3;; esac\n'


def mover_with(consumer: Consumer, lychee_script: str | None, *arguments: str) -> Result:
    merged = H.environment(path_with(lychee_script))
    done = subprocess.run(
        [H.sh, str(MOVER), *arguments],
        cwd=consumer.root,
        capture_output=True,
        text=True,
        env=merged,
        check=False,
    )
    return Result(done.returncode, done.stdout, done.stderr)


@item(99, "the act stopped midway: after the move alone, and after a rewrite with no move")
def test_midway_after_the_move_alone() -> None:
    """A lone document, nothing to rewrite: the move alone is a change, and the closing line
    must say so when the check dies after it."""
    alone = H.fresh_consumer((Write(OLD, note("# One\n", "note-one")),))
    done = mover_with(alone, DYING, OLD, NEW)
    by_hand = moving_consumer()
    (by_hand.root / NEW).parent.mkdir(parents=True)
    by_hand.git("mv", OLD, NEW)
    repaired = mover_with(by_hand, DYING, "--moved", OLD, NEW)
    assert done.code == 1 and STOPPED_MIDWAY in done.stderr.splitlines(), f"move alone: {done.stderr}"
    assert repaired.code == 1 and STOPPED_MIDWAY in repaired.stderr.splitlines(), (
        f"--moved: {repaired.stderr}"
    )
    assert "REWROTE: docs/notes/two.md" in repaired.stdout, "--moved rewrote nothing"


@item(100, "a fence closes at its opener's depth; a tab counts; one never closed masks to the end")
def test_fences_close_at_their_depth() -> None:
    """A fence closes at its opener's depth: a deeper fence shown inside it is content, not its
    end; a fence under a list item closes when indented like it, a tab counting."""
    inner = "1. Configure:\n\n    ```yaml\n    key: v\n    ```\n"
    shows_a_fence = "# F\n\nHow to:\n\n```\n" + inner + "```\n\nAfter it, REQ-7 is bare.\n"
    tabbed = "# F\n\n- item\n\n\t```\n\tcode REQ-9\n\t```\n\nAfter REQ-7.\n"
    unclosed_in_list = "# F\n\n- item\n\n    ```\n    REQ-9\n\nAfter REQ-7.\n"
    blocks(shows_a_fence, r1(line=20))
    blocks(tabbed, r1(line=16))
    passes(unclosed_in_list)
    # A line ends where Markdown ends one, at a line feed, a carriage return or both, and nowhere else. Each
    # of these characters breaks a line for `str.splitlines()` and for no Markdown reader. It stands inside a
    # fenced line, before a run of ticks: the run closes nothing, so REQ-9 on the next line is still code,
    # and the one finding is REQ-7 after the real closer. Typed by hand: the fence opens on line 10, the
    # character stands on 11, REQ-9 on 12, the closer on 13, REQ-7 on 15.
    for char in NO_LINE_END:
        inside = f"# F\n\n```\nshown{char}```\nREQ-9 is code\n```\n\nAfter REQ-7.\n"
        only_red(f"U+{ord(char):04X} in a fenced line", inside, [r1_line(15)])
    # A lone carriage return does end a line: the run after it opens the fence, and the next one closes it.
    # The whole text is line 8 for the finding, which counts line feeds: REQ-9 is code, REQ-7 stands after
    # the closer. The fence is of tildes, since a run of ticks would also read as a code span within one line.
    only_red("a lone carriage return", "# F\r\r~~~\rREQ-9 is code\r~~~\r\rAfter REQ-7.\r", [r1_line(8)])


NO_LINE_END = "\x0b\x0c\x1c\x1d\x1e\x85\u2028\u2029"  # where `str.splitlines()` breaks and Markdown does not


def r1_line(line: int) -> str:
    return f"RED: {DOC}:{line}: 'REQ-7' cites a requirement by a bare handle"


def only_red(name: str, text: str, wanted: list[str]) -> None:
    """The write is blocked with exactly the wanted finding lines, the count line aside."""
    result, _ = gate_on(wrote(text), dials_patch=LANES)
    got = [line for line in red_lines(result.stderr) if line.startswith(f"RED: {DOC}:")]
    assert got == wanted and result.code == 2, (
        f"{name}: wanted exit 2 with {wanted}; got exit {result.code}: {got}"
    )


@item(74, "a footnote is no link: a bare form in it is red, a path in it is left alone")
def test_footnotes_are_no_links() -> None:
    named = messages.r1_bare_form(DOC, 12, "REQ-9", str(LANE["names"]), str(LANE["fix"]))
    with_footnote = "# F\n\nA claim.[^1]\n\n[^1]: REQ-9 says so, see [x](../policies/root-policy.md).\n"
    consumer = H.fresh_consumer(
        (
            Write("docs/notes/a.md", note("# A\n", "note-a")),
            Write(
                "docs/notes/b.md", note("# B\n\nA claim.[^1]\n\n[^1]: a.md was the first note.\n", "note-b")
            ),
        )
    )
    moved = mover(consumer, "docs/notes/a.md", "docs/notes/h/a.md")
    prose = (consumer.root / "docs/notes/b.md").read_text()
    blocks(with_footnote, named)
    expect(tree_scan("A claim.[^note]\n\n[^note]: t.md#first-section is named."), 0, "GREEN: ", "stdout")
    assert "[^1]: a.md was the first note." in prose and messages.v4_count(0, 0, 1) in moved.stdout, (
        f"footnote prose rewritten: {prose}"
    )


# What follows `[r]: ` on a line that is a definition, typed by hand, and the path it names.
DEFINED = {
    "a path alone": ("b.md", "b.md"),
    "blanks after the path": ("b.md \t ", "b.md"),
    "a title in double quotes": ('b.md "T"', "b.md"),
    "a title in single quotes, then blanks": ("b.md 'T' \t", "b.md"),
    "a title in round brackets, after a tab": ("b.md\t(T)", "b.md"),
    "a title over two lines": ('b.md "T\nU"', "b.md"),
    "an escaped quote in a title": (r'b.md "T \" U"', "b.md"),
    "a title at its bound": (f'b.md "{"t" * 1000}"', "b.md"),
    "a Windows line end": ("b.md\r", "b.md"),
    "a title, then a Windows line end": ('b.md "T"\r', "b.md"),
    "angle brackets with a space": ("<b c.md>", "b c.md"),
    "angle brackets with an escaped one inside": (r"<b\<c.md>", r"b\<c.md"),
    "angle brackets at their bound": (f"<{'b' * 2000}>", "b" * 2000),
    "a no-break space in the path": ("b\u00a0c.md", "b\u00a0c.md"),
    "a line separator in the path": ("b\u2028c.md", "b\u2028c.md"),
    "a form feed in the path": ("b\fc.md", "b\fc.md"),
    "an opening bracket in the path": ("(b.md", "(b.md"),
    "a path at its bound": ("b" * 2000, "b" * 2000),
}
# What follows `[r]: ` on a line that is prose, typed by hand.
PROSE = {
    "words after the path": "see the page",
    "words after angle brackets": "<b.md> says so",
    "words after a title": 'b.md "T" says so',
    "a quote inside a title": 'b.md "the "big" one"',
    "an attribute after a title": 'b.md "T" {#id}',
    "a title never closed": 'b.md "T',
    "a title whose closing quote is escaped": r'b.md "T\"',
    "a title over a blank line": 'b.md "T\n\nU"',
    "a title over a blank line, with Windows line ends": 'b.md "T\r\n\r\nU"\r',
    "a title over a line of blanks": 'b.md "T\n \t\nU"',
    "a title right after angle brackets": '<b.md>"T"',
    "an angle bracket inside angle brackets": "<b<c.md>",
    "a title over its bound": f'b.md "{"t" * 1001}"',
    "an angle bracket never closed": "<b.md",
    "angle brackets over their bound": f"<{'b' * 2001}>",
    "a path over its bound": "b" * 2001,
    "a link of several words": "[Smith Jones](b.md)",
    "a link, then words": "[Smith](b.md), page 4",
    "a word, then a link": "Smith, [Title](b.md)",
}


def definition_paths(rest: str) -> list[list[str]]:
    """The paths read on the line twice: as the last thing in a file, and with a line end after it."""
    read = []
    for shown in (f"# F\n\n[r]: {rest}", f"# F\n\n[r]: {rest}\n"):
        found = links.find_links(shown, masking.mask(shown))
        read.append([link.destination for link in found if link.kind is LinkKind.DEFINITION])
    return read


def check_definition_lines() -> None:
    lost = [name for name, (rest, path) in DEFINED.items() if definition_paths(rest) != [[path], [path]]]
    taken = [name for name, rest in PROSE.items() if definition_paths(rest) != [[], []]]
    assert not lost and not taken, f"definitions read otherwise: {lost}; prose read as a definition: {taken}"


@item(75, "labels fold case; a usage in a link's text is none; one R7 per definition; words after a path")
def test_labels_fold_case_and_nest() -> None:
    passes(f"# Fixture\nSee [`{OWNER_ID}`][O].\n\n[o]: {TO_OWNER}\n")
    expect(tree_scan("See [x [o] y](t.md#k1).\n\n[o]: t.md\n"), 0, "and 2 link(s)", "stdout")
    passes("# Fixture\nSee [REQ-7]: and more.\n\n[REQ-7]: ../policies/root-policy.md\n")
    via_label = messages.r7_heading_anchor(SOURCE, 11, "t.md#first-section", TARGET)
    once = tree_scan("See [via][h] and [again][h].\n\n[h]: t.md#first-section\n")
    expect(once, 2, via_label.render(), "stdout")
    expect(once, 2, "1 finding(s)", "stdout")
    check_definition_lines()
    # a link on a line of prose that opens like a definition is whole: the id in its text is no bare one
    whole = (
        f"[Note]: [the record `{OWNER_ID}`]({TO_OWNER})",
        f"[1]: [Smith (2020), see `{OWNER_ID}`]({TO_OWNER})",
        f'[1]: [the "big" record `{OWNER_ID}`]({TO_OWNER})',
    )
    for line in whole:
        passes(body(line))
    expect(tree_scan("\n\n".join(whole)), 0, "and 3 link(s)", "stdout")
    # such a line defines no label, so nothing is judged by it
    passes(body(f"[{OWNER_ID}][Note]\n\n[Note]: ../policies/root-policy.md says so"))
    expect(tree_scan("See [Note].\n\n[Note]: t.md#first-section says so"), 0, "and 0 link(s)", "stdout")
    # what stands bare on it is judged as prose is, and a usage on it as a usage
    blocks(body(f"[Note]: `{OWNER_ID}` says so"), R2)
    blocks(body("[Note]: REQ-7 says so"), r1())
    blocks(body(f"[1]: [{OWNER_ID}][2], page 4\n\n[2]: ../policies/root-policy.md"), R3)
    # a definition with a title is still one, and an id where two links cross is still bare
    blocks(body(f'[{OWNER_ID}][r]\n\n[r]: ../policies/root-policy.md "T"'), R3)
    blocks(body(f'<a href="{TO_OWNER}">x [y</a> `{OWNER_ID}`](t.md)'), R2)
    blocks(body(f'[x <a href="{TO_OWNER}">y](t.md) `{OWNER_ID}`</a>'), R2)
    # the mover leaves the prose as it was, and writes the path of each definition
    shown = "# B\n\n[Note]: see the page\n\n[1]: [B C][2], page 4\n\n[2]: {0}a.md\n[3]: {0}a.md 'T'\n"
    consumer = H.fresh_consumer(
        (
            Write("docs/notes/a.md", note("# A\n", "note-a")),
            Write("docs/notes/b.md", note(shown.format(""), "note-b")),
        )
    )
    moved = mover(consumer, "docs/notes/b.md", "docs/notes/h/b.md")
    assert (consumer.root / "docs/notes/h/b.md").read_text() == note(shown.format("../"), "note-b")
    expect(moved, 0, "GREEN: ", "stdout")


@item(76, "R4: a PATH entry and C:/Users/ann/x are red; C:/Users/ann alone and tilde paths are not")
def test_r4_more_shapes() -> None:
    reds = [
        ("PATH: `PATH=/usr/bin:/home/ann/bin`", "/home/ann/bin"),
        ("Windows: `C:/Users/ann/x`", "C:/Users/ann/x"),
    ]
    for text, path in reds:
        blocks(body(text), messages.r4_one_machine(DOC, LINE, path))
    passes(body("Mine: ~/Users/x/y and ~/home/ann/z."))
    passes(body("A user's directory alone is a route: C:/Users/ann and C:\\Users\\ann\\ are one."))


# A text of docs/notes/top.md where a link stands inside another link, the mover's paths beside that file, and
# the same text after the act, whole and typed by hand: the paths replaced, every other character kept.
NESTED = '[see <a href="note-b.md">b</a>](note-b.md)\n\nThe next paragraph.\n'
INSIDE_A_LINK = {
    "links to the moved document, the new path shorter": (
        NESTED,
        ("note-b.md", "m.md"),
        '[see <a href="m.md">b</a>](m.md)\n\nThe next paragraph.\n',
    ),
    "links to the moved document, the new path longer": (
        NESTED,
        ("note-b.md", "archive/note-b.md"),
        '[see <a href="archive/note-b.md">b</a>](archive/note-b.md)\n\nThe next paragraph.\n',
    ),
    "the moved document's own links": (
        '[see <a href="note-b.md">b</a>](c.md)\n\nThe next paragraph.\n',
        ("top.md", "sub/top.md"),
        '[see <a href="../note-b.md">b</a>](../c.md)\n\nThe next paragraph.\n',
    ),
    "a link right after a label, whole, over two lines, with words after it, and an href": (
        "[1]: [Smith](https://example.com/smith)\n\n[2]: [Smith\nand Jones](note-b.md)\n\n"
        '[3]: [Smith Jones](https://example.com/jones), page 4\n\n[4]: <a href="note-b.md">\nb</a>\n',
        ("top.md", "sub/top.md"),
        "[1]: [Smith](https://example.com/smith)\n\n[2]: [Smith\nand Jones](../note-b.md)\n\n"
        '[3]: [Smith Jones](https://example.com/jones), page 4\n\n[4]: <a href="../note-b.md">\nb</a>\n',
    ),
    "the repair by id, a link in a title": (
        '<a title="[doc-b](c.md)" href="c.md">doc-b</a>\n\nThe next paragraph.\n',
        ("--ids",),
        '<a title="[doc-b](note-b.md)" href="note-b.md">doc-b</a>\n\nThe next paragraph.\n',
    ),
    "links side by side, and one in the text of an href": (
        '[b](note-b.md), <a href="note-b.md">b</a>, [b][r] and <a href="note-b.md">[b](note-b.md)</a>\n\n'
        "[r]: note-b.md\n\nThe next paragraph.\n",
        ("note-b.md", "m.md"),
        '[b](m.md), <a href="m.md">b</a>, [b][r] and <a href="m.md">[b](m.md)</a>\n\n'
        "[r]: m.md\n\nThe next paragraph.\n",
    ),
}


def check_links_inside_links() -> None:
    wrong: dict[str, str] = {}
    for name, (before, paths, after) in INSIDE_A_LINK.items():
        consumer = H.fresh_consumer(
            (
                Write("docs/notes/note-b.md", note("# B\n", "doc-b")),
                Write("docs/notes/c.md", note("# C\n", "note-c")),
                Write("docs/notes/top.md", note(before, "note-top")),
            )
        )
        done = mover(consumer, *paths, cwd="docs/notes")
        top = consumer.root / "docs/notes" / (paths[1] if paths[0] == "top.md" else "top.md")
        if done.code != 0 or top.read_text() != note(after, "note-top"):
            wrong[name] = f"exit {done.code}: {top.read_text().split('---', 2)[2]}"
    assert not wrong, f"a text not as it should be: {wrong}"


@item(77, "a mention ends where the name does; an href is rewritten, not listed; a link inside a link")
def test_a_mention_ends_where_the_name_does() -> None:
    consumer = H.fresh_consumer(
        (
            Write("docs/notes/a.md", note("# A\n", "note-a")),
            Write(
                "docs/notes/b.md", note('# B\n\nThe a.mdx-notes tool, and <a href="a.md">it</a>.\n', "note-b")
            ),
        )
    )
    done = mover(consumer, "docs/notes/a.md", "docs/notes/h/a.md")
    b = (consumer.root / "docs/notes/b.md").read_text()
    assert messages.v4_count(1, 1, 0) in done.stdout, done.stdout
    assert '<a href="h/a.md">' in b, f"the href: {b}"
    check_links_inside_links()


@item(78, "after a write, an older heading link elsewhere is not repeated")
def test_older_heading_link_not_repeated() -> None:
    files = {
        TARGET: TARGET_TEXT,
        SOURCE: source("See [x](t.md#first-section)."),
        "docs/notes/u.md": note("# U\n", "note-u"),
    }
    expect(after_write("docs/notes/u.md", files), 0, messages.g1_covered(), "stdout")


# typed by hand: the first line of a check after a write that waited its 20 s for lychee, then the count line
TOO_SLOW_TYPED = (
    "BROKEN: lychee gave no report within the 20 s a check after a write waits, the tree's reading and"
    " masking counted — fix: a large tree can take lychee longer than that; run the scan, which waits"
    " for lychee as long as it takes — until then no reference is checked for resolving"
)
# typed by hand: the first line when lychee is missing, and when it is too old to be used
X1_TYPED = (
    "BROKEN: const-referencing needs lychee 0.24.2 or newer and found none on PATH — fix: install it"
    " (https://lychee.cli.rs/installation/), then run the scan — until then no reference is checked for"
    " resolving"
)
X2_TYPED = (
    "BROKEN: const-referencing needs lychee 0.24.2 or newer, found 'lychee 0.23.0' — fix: install a"
    " current one (https://lychee.cli.rs/installation/), then run the scan — until then no reference is"
    " checked for resolving"
)
# typed by hand: the first line of a check after a write whose 20 s went on the tree before lychee ran
OUT_OF_TIME_TYPED = (
    "BROKEN: the check after a write used its 20 s reading and masking the tree before lychee could run"
    " — fix: a large tree takes longer than that to read; run the scan, which waits as long as it takes"
    " — until then no reference is checked for resolving"
)
# typed by hand: the first line of a check before a write whose 20 s went on reading the tree; no checker
# is run before a write, so the line names the reading alone and does not say the references are unresolved
OUT_OF_TIME_BEFORE_TYPED = (
    "BROKEN: the check before a write used its 20 s reading the covered documents — fix: a large tree"
    " takes longer than that to read; run the scan, which waits as long as it takes — until then the"
    " references of this write are not checked"
)

# A run of the real entry point, `start.main`, with the budget's clock stood still and moved by hand: it
# advances by the seconds the environment names for the file list, for the territory matching, for each
# document read, each masked, once more at the first masking, and once at the version probe. Nothing waits
# for real. The trace holds one word per read and per masking, and what lychee's run was given as its
# timeout, with the clock then. The clock moved by hand is the check's own; the hook's deadline reads a
# clock of the driver's own that stands still, and HOOK_BUDGET declares the gate with that many seconds in
# place of its own.
BUDGET_DRIVER = """\
import dataclasses
import os
import subprocess
import sys
import types

sys.path.insert(0, {scripts!r})
from constitution_layer_kit import identity
from referencing_gate import lychee, modes, start, tree

# the hook's one deadline reads a clock that stands still, so it is the whole of its seconds at every wait:
# the real seconds before the check's budget begins, which a loaded machine stretches, never shorten it
identity.time = types.SimpleNamespace(monotonic=lambda: 0.0)
if os.environ.get("HOOK_BUDGET"):
    start.GATE = dataclasses.replace(start.GATE, hook_seconds=float(os.environ["HOOK_BUDGET"]))

now = [0.0]
extra = [float(os.environ.get("MASK_FIRST", "0"))]
trace = open(os.environ["TRACE"], "a")


def note(text):
    trace.write(text + "\\n")
    trace.flush()


def reading(*args):
    now[0] += float(os.environ.get("READ_STEP", "0"))
    note("read")
    return read(*args)


def masking(text):
    now[0] += float(os.environ.get("MASK_STEP", "0")) + extra[0]
    extra[0] = 0.0
    note("mask")
    return mask(text)


def spy(command, *args, **kwargs):
    if os.path.basename(str(command[0])) == "lychee" and command[1] == "--version":
        now[0] += float(os.environ.get("PROBE_STEP", "0"))
        if not os.environ.get("PROBE_WAITS"):  # a probe that answers at once: no clock can cut it
            kwargs.pop("timeout", None)
    elif os.path.basename(str(command[0])) == "lychee":
        note("run timeout=%r clock=%r" % (kwargs.get("timeout"), now[0]))
    return run(command, *args, **kwargs)


def listing(*args):
    now[0] += float(os.environ.get("LIST_STEP", "0"))
    return listed(*args)


def matching(*args, **kwargs):
    now[0] += float(os.environ.get("MATCH_STEP", "0"))
    return matched(*args, **kwargs)


read, mask, run = modes.read_text, tree.mask, subprocess.run
listed, matched = modes.list_markdown, modes.covered_documents
lychee.monotonic = lambda: now[0]
modes.read_text, tree.mask, subprocess.run = reading, masking, spy
modes.list_markdown, modes.covered_documents = listing, matching
sys.exit(start.main(sys.argv[1:]))
"""


def deadline_line(seconds: int, before: str) -> str:
    """The shared C12.14 line a wait the hook's deadline cut short ends in, for a gate declared with a hook
    budget of `seconds`: the wait is named by `before`, typed by hand in the case that asks for it."""
    return shared.c12_hook_budget(seconds, before).render()


# What a run cut at its timeout may take in all, the gate's start included. It only tells a cut run from one
# that waited out its fake's 30 s, so it stays far above any start a loaded machine takes; the trace's
# timeout and the line prove the cut. It was 6 s and, for the version probe, 8: those measured the machine,
# since the first start of a fake just written has taken 3.1 s on a loaded one.
CUT_BOUND = 20.0
BUDGET_LYCHEE = (  # logs the first argument of each call; says its version, then an empty report or nothing
    'echo "$1" >> "$LYCHEE_LOG"\ncase "$1" in --version) {wait}echo \'{version}\';; *) {run};; esac\n'
)


def on_a_patched_clock(
    clock: dict[str, str],
    run: str = "echo '{\"error_map\": {}}'",
    scan: bool = False,
    version: str | None = "lychee 0.24.2",
    event: str = AFTER,
    probe_seconds: int = 0,
) -> tuple[Result, list[str], list[str], float, int]:
    """The check after a write (or the scan; or, with `event`, the check before a write) of a tree of
    documents, run through the entry point with
    the clock patched as `clock` says (the seconds, as LIST_STEP, MATCH_STEP, MASK_FIRST, MASK_STEP, READ_STEP
    and PROBE_STEP). `version` is what the fake lychee says to --version, None for no lychee on PATH, after
    `probe_seconds` of real waiting where that is not 0. The fake is a file just written, whose first start
    on a loaded machine has taken seconds (0.2 to 3.1 s measured on macOS on 2026-10-16): so `path_with`
    starts the fake once before the run, the hook's deadline stands still on a clock of the driver's own,
    and a probe with no real wait runs with no clock; only the waits a case sets can run out. Gives
    the result, the trace, the fake lychee's own log of its calls, the real seconds it took, and the
    number of documents the tree holds."""
    consumer = H.fresh_consumer()
    consumer.write("constitution.yaml", dials_text())
    consumer.write(TARGET, TARGET_TEXT)
    consumer.write(SOURCE, source("See [x](t.md)."))
    documents = sum(1 for found in consumer.root.rglob("*.md") if ".git" not in found.parts)
    scratch = H.scratch_dir()
    (scratch / "driver.py").write_text(BUDGET_DRIVER.format(scripts=str(SCRIPTS)))
    wait = f"{shutil.which('sleep') or '/bin/sleep'} {probe_seconds}; " if probe_seconds else ""
    waits = {"PROBE_WAITS": "1"} if probe_seconds else {}
    script = None if version is None else BUDGET_LYCHEE.format(run=run, version=version, wait=wait)
    env = {
        **path_with(script),
        "TRACE": str(scratch / "trace"),
        "LYCHEE_LOG": str(scratch / "lychee"),
        **waits,
        **clock,
    }
    stdin = "" if scan else event_json(consumer.root, Write(SOURCE, source("See [x](t.md).")), event=event)
    began = time.monotonic()
    result = H.run_gate(
        stdin,
        args=["--scan", str(consumer.root)] if scan else [],
        env=env,
        command=[sys.executable, str(scratch / "driver.py")],
    )
    took = time.monotonic() - began
    lines = [
        (scratch / name).read_text().splitlines() if (scratch / name).exists() else []
        for name in ("trace", "lychee")
    ]
    return result, lines[0], lines[1], took, documents


def the_budget_is_one() -> None:
    """The check after a write has one deadline for the reads, the masking and lychee's run, and the
    check before a write the same deadline for its reads; the scan has none. Every case moves a patched
    clock by the document: the longest real wait is half a second, bar the probe cut by a hook of 2 s,
    which waits those 2. The hook's deadline stands still, so the seconds it leaves are exact.
    A wait the hook's deadline cut short that runs out ends in the shared C12.14 line, for each of the four
    waits: the probe, the run, the reads and the masking after a write, the reads before one.
    The order of two configuration failures is held here too: with a missing lychee and a document that
    cannot be read, the check after a write says X1 and the scan says C12.10."""
    # masking, document by document, passes the deadline at the last of them: no run, and one probe,
    # made before the budget began
    count = on_a_patched_clock({})[4]
    each = 20 / (count - 0.5)
    late, trace, ran, _, _ = on_a_patched_clock({"MASK_STEP": repr(each)})
    broken_typed(late, OUT_OF_TIME_TYPED)
    assert trace.count("mask") == count and trace.count("read") == count and ran == ["--version"], (
        f"{count} documents read and masked, lychee called: {ran}; trace {trace}"
    )
    # the first of several documents masked passes it: the clock is read after each document, so the
    # check stops there and the other documents are never masked
    first, trace, ran, _, _ = on_a_patched_clock({"MASK_FIRST": "25"})
    broken_typed(first, OUT_OF_TIME_TYPED)
    assert count > 1 and trace.count("mask") == 1 and trace.count("read") == count and ran == ["--version"], (
        f"{count} documents read, one masked, lychee probed and never run: trace {trace}, lychee {ran}"
    )
    # a read passes it before any masking starts (reading is counted)
    late, trace, ran, _, _ = on_a_patched_clock({"READ_STEP": "25"})
    broken_typed(late, OUT_OF_TIME_TYPED)
    assert trace == ["read"] and ran == ["--version"], (
        f"one read and no masking, lychee probed and never run: trace {trace}, lychee {ran}"
    )
    # the run is given what the reads and the masking left, never more than the budget
    spent = 9.0
    done, trace, ran, _, _ = on_a_patched_clock({"READ_STEP": repr(3 / count), "MASK_STEP": repr(6 / count)})
    given = [line for line in trace if line.startswith("run ")]
    timeout, clock = (float(part.split("=")[1]) for part in given[0].split()[1:]) if given else (-1.0, 0.0)
    assert (
        done.code == 0
        and len(given) == 1
        and abs(clock - spent) < 1e-6
        and timeout == 20.0 - clock
        and 0 < timeout <= 20
    ), f"exit {done.code}, the run was given {timeout!r} s with the clock at {clock!r}: {trace}"
    # lychee's run times out with 0.5 s left: the line names the whole budget, not the half second
    hung, trace, ran, took, _ = on_a_patched_clock(
        {"MASK_FIRST": "19.5"}, run=f"exec {shutil.which('sleep') or '/bin/sleep'} 30"
    )
    broken_typed(hung, TOO_SLOW_TYPED)
    assert "run timeout=0.5 clock=19.5" in trace and took < CUT_BOUND, (
        f"the run was given 0.5 s and ended after {took:.1f} s: {trace}"
    )
    # the reads and the masking leave 0.005 s, the deadline not yet passed: the run is given the floor,
    # 0.01 s, never less; its timeout is the only place the floor shows
    near, trace, ran, _, _ = on_a_patched_clock(
        {"MASK_FIRST": "19.995"}, run=f"exec {shutil.which('sleep') or '/bin/sleep'} 30"
    )
    broken_typed(near, TOO_SLOW_TYPED)
    # the fake's own log is a race with the kill
    assert "run timeout=0.01 clock=19.995" in trace, (
        f"the run was given 0.01 s with 0.005 s left: trace {trace}"
    )
    # the version probe has its own seconds, before the budget begins: a probe that takes 25 s of the
    # patched clock leaves the run what the reads and the masking left of the whole 20 s
    probed, trace, ran, _, _ = on_a_patched_clock(
        {"PROBE_STEP": "25", "READ_STEP": repr(3 / count), "MASK_STEP": repr(6 / count)}
    )
    given = [line for line in trace if line.startswith("run ")]
    timeout, clock = (float(part.split("=")[1]) for part in given[0].split()[1:]) if given else (-1.0, 0.0)
    assert (
        probed.code == 0
        and ran == ["--version", "--offline"]
        and abs(clock - 34.0) < 1e-6
        and abs(timeout - 11.0) < 1e-6
    ), (
        f"exit {probed.code}, one probe, then the run was given {timeout!r} s with the clock at"
        f" {clock!r}: {trace}, lychee {ran}"
    )
    # the hook's own deadline, declared as 12 s, is shorter than the check's cap of 20 s: the run is given
    # what that deadline has left, all 12 s on its standing clock, never the cap
    short, trace, ran, _, _ = on_a_patched_clock({"HOOK_BUDGET": "12"})
    given = [line for line in trace if line.startswith("run ")]
    timeout = float(given[0].split()[1].split("=")[1]) if given else -1.0
    assert short.code == 0 and timeout == 12.0, (
        f"exit {short.code}, the run was given {timeout!r} s of a hook that declares 12 s: {trace}"
    )
    # a wait the hook's deadline cut short that then runs out ends in the deadline's shared line, naming the
    # wait and the hook's whole budget, never lychee's or the check's own line with the shortened number.
    # The run: given 0.5 s of a hook that declares 12 s, it hangs
    sleep = shutil.which("sleep") or "/bin/sleep"
    cut_run, trace, ran, took, _ = on_a_patched_clock(
        {"HOOK_BUDGET": "12", "MASK_FIRST": "11.5"}, run=f"exec {sleep} 30"
    )
    broken_typed(cut_run, deadline_line(12, "lychee finished the link check"))
    assert any(line.startswith("run timeout=0.") for line in trace) and took < CUT_BOUND, (
        f"the run was given under a second and ended after {took:.1f} s: {trace}"
    )
    # the reads of a check after a write pass that deadline before any masking
    cut_read, trace, ran, _, _ = on_a_patched_clock({"HOOK_BUDGET": "12", "READ_STEP": "25"})
    broken_typed(cut_read, deadline_line(12, "lychee finished the link check"))
    assert trace == ["read"] and ran == ["--version"], f"one read, lychee probed: {trace}, {ran}"
    # the check before a write: one read moves the clock past what the hook's 12 s leave, 15 s, and no
    # later document is read; with the cap of 20 s, which that budget must not be given, the second read
    # would be the one to pass it, and with the check's own line
    cut_before, trace, ran, _, _ = on_a_patched_clock({"HOOK_BUDGET": "12", "READ_STEP": "15"}, event=BEFORE)
    broken_typed(cut_before, deadline_line(12, "the covered documents were read"))
    assert count > 1 and trace == ["read"] and ran == [], f"{count} documents, one read: {trace}, {ran}"
    # the version probe of a check after a write: a hook that declares 2 s, a lychee that answers after 4 s,
    # under the probe's cap of 5 s; the probe is given what the deadline has left and is cut. Given its cap
    # it would answer, and the budget that follows would find the deadline spent and name itself
    cut_probe, trace, ran, took, _ = on_a_patched_clock(
        {"HOOK_BUDGET": "2"}, probe_seconds=int(lychee.VERSION_SECONDS) - 1
    )
    broken_typed(cut_probe, deadline_line(2, "lychee reported its version"))
    assert trace == [] and ran == ["--version"], (
        f"lychee probed, nothing read, after {took:.1f} s: {trace}, {ran}"
    )
    # lychee is missing or too old: whatever the tree's size and however the reads spend the budget,
    # the failure is the checker's own, X1 or X2, found before the first document is read
    no_lychee, trace, ran, _, _ = on_a_patched_clock({"READ_STEP": "25"}, version=None)
    broken_typed(no_lychee, X1_TYPED)
    assert trace == [] and ran == [], f"nothing read, no lychee: trace {trace}, lychee {ran}"
    old, trace, ran, _, _ = on_a_patched_clock({"READ_STEP": "25"}, version="lychee 0.23.0")
    broken_typed(old, X2_TYPED)
    assert trace == [] and ran == ["--version"], f"nothing read, one probe: trace {trace}, lychee {ran}"
    # a document nobody can read and no lychee together: the check after a write finds the checker before
    # it reads anything and says X1, the scan reads the texts first and says C12.10; the same tree with
    # the document readable says X1 in both, so the missing lychee is real in the scan too
    if os.geteuid() == 0:
        _not_exercised = (
            "NOT EXERCISED: running as root, where a mode bit does not deny a read, so the order of a"
            " missing lychee and an unreadable document is not pinned — 3 results skipped"
        )
    else:
        both = H.fresh_consumer()
        both.write("constitution.yaml", dials_text())
        both.write(TARGET, TARGET_TEXT)
        both.write(SOURCE, source("See [x](t.md)."))
        shut = "docs/notes/zz-unreadable.md"
        both.write(shut, note("# Shut\n", "note-z"))
        both.commit()
        (both.root / shut).chmod(0o000)
        try:
            hooked = H.run_gate(
                event_json(both.root, Write(SOURCE, source("See [x](t.md).")), event=AFTER),
                env=path_with(None),
            )
            scanned = H.run_gate("", args=["--scan", str(both.root)], env=path_with(None))
        finally:
            (both.root / shut).chmod(0o644)
        readable = H.run_gate("", args=["--scan", str(both.root)], env=path_with(None))
        unreadable_typed = (  # typed by hand: a scan's first line for a file git lists and nobody reads
            f"BROKEN: {shut} is listed by git but cannot be read — fix: read the file to see the system's"
            " own reason, then repair what it names and run it again"
        )
        broken_typed(hooked, X1_TYPED)
        broken_typed(scanned, unreadable_typed)
        broken_typed(readable, X1_TYPED)
    # the file list and the territory matching, which stand before the budget, take 25 s of the clock
    # each: the check still reads, masks and runs, the whole 20 s its own
    for step in ("LIST_STEP", "MATCH_STEP"):
        slow, trace, ran, _, _ = on_a_patched_clock({step: "25"})
        given = [line for line in trace if line.startswith("run ")]
        assert (
            slow.code == 0
            and trace.count("read") == count
            and trace.count("mask") == count
            and given == ["run timeout=20.0 clock=25.0"]
        ), f"{step}: exit {slow.code}, {count} documents read and masked, the run: {given}"
    # the check before a write has the same budget for its reads, and no checker to run or to find: a read
    # that passes the deadline stops it there with the X3 line in its before-a-write form, no later document
    # read, lychee neither probed nor run, however many it is told of
    before, trace, ran, _, _ = on_a_patched_clock({"READ_STEP": "25"}, event=BEFORE)
    broken_typed(before, OUT_OF_TIME_BEFORE_TYPED)
    assert count > 1 and trace == ["read"] and ran == [], (
        f"{count} documents, one read and nothing masked, lychee not called: trace {trace}, lychee {ran}"
    )
    # reads within the budget give the verdict they gave: green, with no lychee on PATH at all, as before
    within, trace, ran, _, _ = on_a_patched_clock({"READ_STEP": repr(3 / count)}, version=None, event=BEFORE)
    assert within.code == 0 and trace.count("read") >= 1 and "mask" not in trace and ran == [], (
        f"exit {within.code}: {within.stderr[:200]}; trace {trace}, lychee {ran}"
    )
    # the file list and the territory matching stand before this budget too: 25 s of the clock each, the
    # reads are still all made
    for step in ("LIST_STEP", "MATCH_STEP"):
        slow, trace, ran, _, _ = on_a_patched_clock({step: "25"}, event=BEFORE)
        assert slow.code == 0 and trace.count("read") >= 1 and ran == [], (
            f"{step} before a write: exit {slow.code}: {slow.stderr[:200]}; trace {trace}"
        )
    # the scan has no clock: a patched one that runs far away changes nothing, and the run has no timeout
    scanned, trace, ran, _, _ = on_a_patched_clock({"READ_STEP": "1000", "MASK_STEP": "1000"}, scan=True)
    far = [line for line in trace if line.startswith("run timeout=None clock=")]
    assert (
        scanned.code == 0
        and scanned.stderr == ""
        and ran.count("--version") == 1
        and len(far) == 1
        and float(far[0].rsplit("=", 1)[1]) > 20 * count
    ), f"exit {scanned.code}: {scanned.stderr[:200]}; trace {trace}"


@item(
    79,
    "a link checker that hangs is a configuration failure inside the hook's timeout; the scan has none;"
    " no lychee and an unreadable document: X1 at the write, C12.10 in the scan",
)
def test_a_link_checker_that_hangs() -> None:
    """A checker that never answers is a configuration failure inside the hook's timeout, never
    a hook the platform gives up on: the version probe and the run have a budget each. The run's
    budget belongs to the check after a write, and it is one budget with the reading and the masking
    of the tree (`the_budget_is_one`): the scan waits for a slow checker, as long as it takes.
    The three runs go side by side, the longest about 21 s, and the budget cases follow one after the
    other: the item costs about 30 s. Each fake is started once before the runs (`path_with`), since the
    first start of a file just written has taken seconds on a loaded machine, and the hook run's deadline
    stands still (`git_patch`, `unclocked`): the start of a slow machine shortens no wait.

    The cases, from the second validation of the module:

    - A version probe that does not answer in 5 s is X3 `no answer in 5 s`.
    - A checker that answers `--version` and then runs 21 s is waited for by the scan, which is green,
      while the check after a write gives up at its budget with its own X3 line.
    - The one budget is held beside them (`the_budget_is_one`, its checks on a patched clock).
    - A deadline passed in a read or in a masking stops the check there, with the third X3 line, no
      later document masked, lychee probed, not run.
    - Before a write, a deadline passed in a read stops the check there with the fourth X3 line, no
      later document read, lychee neither probed nor run; reads within the budget leave it green with
      no lychee on PATH.
    - The run is given what the reads and the masking left, and 0.01 s when they leave 0.005 s. A run
      cut with 0.5 s left names the whole 20 s. A 25 s probe leaves the run what the reads and
      masking left.
    - A missing or too-old lychee is X1 or X2 before any read, however slow the reads.
    - With no lychee and a covered file nobody can read, the check after a write says X1 and the scan
      says C12.10; the same tree with the file readable says X1 in the scan too.
    - A 25 s file list or territory matching leaves the check its 20 s.
    - Under the hook's deadline: a hook that declares 12 s gives the run its 12 s, the deadline's clock
      standing still, and the check before a write a budget of what the 12 s leave, never the cap of
      20 s. A wait cut short ends in the shared C12.14, built from the shared message with the seconds
      and the wait's name typed: a run, `lychee finished the link check`; the reads after a write, the
      same; the reads before one, `the covered documents were read`; and, for a hook that declares 2 s
      and a `lychee` that answers `--version` after 4 s, the probe, `lychee reported its version`.
    - The scan, on a clock far past 20 s, is unchanged: one probe, its run with no timeout."""
    sleep = shutil.which("sleep") or "/bin/sleep"  # the fake's PATH holds no sleep
    slow_version = f'case "$1" in --version) {sleep} 30; echo "lychee 0.24.2";; *) exit 0;; esac\n'
    # answers --version at once; any other call is 1 s past the hook's 20 s, then an empty report
    report = '{"error_map": {}}'
    slow_run = f"case \"$1\" in --version) echo 'lychee 0.24.2';; *) {sleep} 21; echo '{report}';; esac\n"
    consumer = H.fresh_consumer()
    consumer.write(SOURCE, source("See [x](gone.md)."))
    in_the_scan, in_the_hook = H.fresh_consumer(), H.fresh_consumer()
    for tree in (in_the_scan, in_the_hook):
        tree.write("constitution.yaml", dials_text())
        tree.write(TARGET, TARGET_TEXT)
        tree.write(SOURCE, source("See [x](t.md)."))
    event = event_json(in_the_hook.root, Write(SOURCE, source("See [x](t.md).")), event=AFTER)
    scan_env = path_with(slow_run)
    hook_env = {**path_with(slow_run), **git_patch(H, unclocked=True)[0]}

    def timed(stdin: str, args: list[str], env: dict[str, str]) -> tuple[Result, float]:
        began = time.monotonic()
        return H.run_gate(stdin, args=args, env=env), time.monotonic() - began

    with ThreadPoolExecutor(max_workers=3) as pool:
        probe = pool.submit(timed, "", ["--scan", str(consumer.root)], path_with(slow_version))
        scanned = pool.submit(timed, "", ["--scan", str(in_the_scan.root)], scan_env)
        hooked = pool.submit(timed, event, [], hook_env)
    result, took = probe.result()
    scan, scan_took = scanned.result()
    hook, hook_took = hooked.result()
    # typed by hand: the first line for a version probe that gave no answer in its 5 s, then the count line
    probe_typed = (
        "BROKEN: lychee gave no report: no answer in 5 s — fix: this is a defect of the gate's invocation"
        " or of the installed lychee, not of the repository; run lychee --version and report both to"
        " whoever maintains the plugin — until then no reference is checked for resolving"
    )
    broken_typed(result, probe_typed)
    hand_typed = TOO_SLOW_TYPED
    the_budget_is_one()
    assert result.code == 1 and 4 < took < CUT_BOUND, (
        f"the version: exit {result.code} after {took:.1f} s: {result.stderr}"
    )
    expect(scan, 0, shared.g1_green_scan(messages.f9_scan_tail(5, 1, 5, 0, 0, 0)), "stdout")
    assert scan_took > 20, f"the scan stopped after {scan_took:.1f} s: {scan.stdout[:160]}{scan.stderr[:160]}"
    broken_typed(hook, hand_typed)
    assert hook_took > 19, f"the check after a write gave up after {hook_took:.1f} s"


def a_path_with_dot_git_is_refused() -> None:
    """git lists no file at a path with .git in it, at any depth: the mover asks before it moves."""
    consumer = moving_consumer()
    consumer.write("tools/post.sh", "#!/bin/sh\n")
    (consumer.root / "into").symlink_to(".git")
    consumer.commit()
    before = tree_state(consumer)
    odd = [
        (OLD, ".git/one.md"),
        (OLD, ".GIT/one.md"),
        (OLD, "vendor/n/.git/one.md"),
        ("tools/post.sh", ".git/hooks/post-commit"),
    ]
    results = [(new, mover(consumer, old, new)) for old, new in odd]
    results.append((".git/one.md", mover(consumer, OLD, "into/one.md")))
    results.append(
        (".git/n\\nx\\\\y" + "d" * 80 + ".md", mover(consumer, OLD, ".git/n\nx\\y" + "d" * 80 + ".md"))
    )
    after = tree_state(consumer)
    by_hand = moving_consumer()
    (by_hand.root / OLD).rename(by_hand.root / ".git/one.md")
    results.append((".git/one.md", mover(by_hand, "--moved", OLD, ".git/one.md")))
    near = [".github/one.md", "docs.git/one.md"]
    moved = [(new, mover(moving_consumer(), OLD, new)) for new in near]
    for new, result in results:
        broken_first_line(
            result,
            f"BROKEN: {new} has .git in its path, and git lists no file there — fix: choose a path without"
            " it; to install a git hook, copy the script there and keep the tracked one",
        )
    assert after == before, "a refusal changed the tree"
    for new, result in moved:
        expect(result, 0, messages.v1_moved(OLD, new), "stdout")


@item(69, "the mover refuses a directory, a name that is no Markdown, .git, a link, and no repository")
def test_mover_refuses_what_would_leave_coverage() -> None:
    consumer = moving_consumer()
    (consumer.root / "docs/notes/link.md").symlink_to("one.md")
    consumer.commit()
    before = tree_state(consumer)
    refused = [
        (mover(consumer, OLD, "docs/newdir/"), messages.v5_names_a_directory("docs/newdir/")),
        (mover(consumer, OLD, "docs/notes/one.txt"), messages.v5_leaves_markdown(OLD, "docs/notes/one.txt")),
        (mover(consumer, "docs/notes/link.md", NEW), messages.v5_is_a_link("docs/notes/link.md")),
    ]
    for result, failure in refused:
        broken_first_line(result, failure.render())
    outside = H.scratch_dir()
    merged = H.environment()
    nowhere = subprocess.run(
        [H.sh, str(MOVER), "a.md", "b.md"],
        cwd=outside,
        capture_output=True,
        text=True,
        env=merged,
        check=False,
    )
    # a path the reader opens or goes to is whole, escaped; the new path as typed only says which one is wrong
    odd = moving_consumer()
    odd.write(HOOK_RAW, note("# W\n", "note-w"))
    link = "docs/notes/l\nx\\y" + "k" * 80 + ".md"
    (odd.root / link).symlink_to("one.md")
    odd.commit()
    odd_before = tree_state(odd)
    odd_typed = [
        (
            mover(odd, OLD, "docs/n\nx\\y" + "d" * 80 + "/"),
            "BROKEN: docs/n\\nx\\\\y"
            + "d" * 70
            + "… [91 characters] names a directory, not the file's new path"
            " — fix: give the new path in full, file name included — a document is never moved 'into' a"
            " directory",
        ),
        (
            mover(odd, HOOK_RAW, "docs/notes/n\nx\\y" + "k" * 80 + ".txt"),
            f"BROKEN: {HOOK_SHOWN} is a Markdown document and docs/notes/n\\nx\\\\y"
            + "k" * 80
            + ".txt is not"
            " named as one — fix: keep the .md ending: a document that loses it is no longer checked, and its"
            " own links are never repaired",
        ),
        (
            mover(odd, link, NEW),
            "BROKEN: docs/notes/l\\nx\\\\y"
            + "k" * 80
            + ".md is a symbolic link, not a document — fix: move the"
            " document it points at; move the link itself with git mv, its target being relative to it",
        ),
    ]
    parent = H.scratch_dir()
    outside_odd = parent / ("o" + WEIRD_DIR)
    outside_odd.mkdir()
    nowhere_odd = subprocess.run(
        [H.sh, str(MOVER), "a.md", "b.md"],
        cwd=outside_odd,
        capture_output=True,
        text=True,
        env=merged,
        check=False,
    )
    assert tree_state(consumer) == before, "the tree changed"
    assert nowhere.returncode == 1 and "is not inside a git repository" in nowhere.stderr, nowhere.stderr
    for result, line in odd_typed:
        broken_first_line(result, line)
    assert tree_state(odd) == odd_before, "a refusal of a long path changed the tree"
    assert nowhere_odd.returncode == 1 and nowhere_odd.stderr.startswith(
        f"BROKEN: {parent}/o{WEIRD_DIR_SHOWN} is not inside a git repository — fix: run the mover"
        " from inside the repository\n"
    ), nowhere_odd.stderr
    a_path_with_dot_git_is_refused()


@item(47, "a case-only rename is a move; a document moved out of coverage keeps its links")
def test_case_only_rename_and_uncovered_destination() -> None:
    """A rename in case alone is a move; a document moved out of coverage still has its own
    links repaired, and the links to it."""
    consumer = moving_consumer()
    renamed = mover(consumer, OLD, "docs/notes/One.md")
    two = (consumer.root / "docs/notes/two.md").read_text()
    out = moving_consumer()
    out.write("constitution.yaml", dials_text(own(territories=["docs/notes/**"])))
    out.commit()
    moved_out = mover(out, OLD, "docs/elsewhere/one.md")
    own_links = (out.root / "docs/elsewhere/one.md").read_text()
    expect(renamed, 0, messages.v1_moved(OLD, "docs/notes/One.md"), "stdout")
    # the others still reach
    expect(moved_out, 0, messages.v2_rewrote("docs/elsewhere/one.md", 1), "stdout")
    assert "[note-one](One.md#k1)" in two, f"inbound after the case rename: {two}"
    assert "[sib](../notes/two.md#k2)" in own_links, f"own links of the document moved out: {own_links}"
    assert "[note-one](../elsewhere/one.md#k1)" in (out.root / "docs/notes/two.md").read_text(), (
        "inbound to the document moved out"
    )


@item(49, "the mover routes its log to log_dir before any refusal")
def test_mover_routes_its_log() -> None:
    """The earliest refusal after the log is routed — a malformed namespace — lands in the log the
    dial names: the routing stands before every refusal that follows it."""
    consumer = moving_consumer()
    consumer.write("constitution.yaml", dials_text(own(log_dir=".gate-logs", bare_ids="maybe")))
    consumer.write(".gitignore", ".gate-logs/\n")
    consumer.commit()
    refused = mover(consumer, OLD, "docs/notes/two.md")
    log = consumer.root / ".gate-logs" / "const-referencing.jsonl"
    lines = [json.loads(line) for line in log.read_text().splitlines()] if log.exists() else []
    ok = refused.code == 1 and any(
        "bare_ids must be refuse or allow" in entry.get("text", "") for entry in lines
    )
    assert ok, f"log: {lines[-2:]}"


GOLDEN_TREE = {
    "R5": f"RED: {SOURCE}:9: link target gone.md does not exist",
    "R5 fix": '  fix: correct the path; if the target was moved by hand, repair every link to it by: sh "',
    "R5 fix, the rest": 'scripts/move-document.sh" --moved <old path> <new path>; if it was deleted,'
    " remove the link and state here what it was cited for",
    "R6": f"RED: {SOURCE}:9: t.md#nope has no anchor 'nope'",
    "R6 fix": f'  fix: cite an anchor the target carries, or add <a id="nope"></a> on its own line before the'
    f" cited place in {TARGET}",
    "R6 case": f"RED: {SOURCE}:9: t.md#K1 has no anchor 'K1' (it has 'k1': an anchor's case counts)",
    "R6 case fix": "  fix: cite 'k1' as it is written",
    "R7": f"RED: {SOURCE}:9: t.md#first-section resolves only through a heading — its generated name, or a"
    f" {{#key}} written after it — not through an anchor written in {TARGET}",
    "R7 fix": '  fix: add <a id="<short fixed key>"></a> on its own line before that heading in'
    f" {TARGET} and cite the key; a repository whose links go through headings sets const-referencing:"
    " {heading_anchors: allow} in constitution.yaml until they are converted",
}


def wide_tree_lines() -> list[str]:
    """A scan of a document whose path, ids, targets and anchors run over 80 characters with a backslash:
    every line typed by hand. A path is whole, escaped; an id, a link's target and a match only point:
    cut at 80 with the cut said, then escaped; the anchor the fix tells the reader to write is whole."""
    doc = "docs/notes/w\\x" + "z" * 80 + ".md"
    shown = "docs/notes/w\\\\x" + "z" * 80 + ".md"
    owner = "docs/notes/o\\y" + "q" * 80 + ".md"
    target = "docs/notes/t\\z" + "t" * 80 + ".md"  # lychee reads its backslash as a separator: R7 only
    long_target = "docs/notes/" + "t" * 100 + ".md"
    doc_id = "i" * 100
    lines = (
        f"See `{doc_id}`.\n"
        f"See [{doc_id}]({'l' * 100}.md).\n"
        "See /Users/ann/" + "p" * 100 + " there.\n"
        "See [e](an.md#K\\z" + "x" * 100 + ").\n"
        "See [a](gone-" + "g" * 100 + ".md).\n"
        "See [b](t.md#a%0Ab).\n"
        "See [c](" + "t" * 100 + ".md#" + "f" * 100 + ").\n"
        "See [d](t\\z" + "t" * 80 + ".md#first-section).\n"
        "See [f](t%5Cz" + "t" * 80 + ".md#nope).\n"
    )
    files = {
        TARGET: TARGET_TEXT,
        target: TARGET_TEXT.replace("id: note-t\n", "id: note-tw\n"),
        long_target: TARGET_TEXT.replace("id: note-t\n", "id: note-tl\n"),
        doc: note(body(lines), "note-w"),
        owner: note("# O\n", doc_id),
        "docs/notes/" + "l" * 100 + ".md": note("# L\n", "long-t"),
        "docs/notes/an.md": note('# An\n\n<a id="k\\z' + "x" * 100 + '"></a>\n', "note-an"),
        "tools/w\\x" + "t" * 80 + ".sh": "see note-" + "n" * 100 + "\n",
        "docs/notes/c\rd.md": note(body("See [g](gone-cr.md).\n"), "note-c"),  # a lone carriage return
    }
    out = scan_of(files, own(mentions=[{"pattern": r"\bnote-[a-z]+\b"}])).stdout.splitlines()
    owner_shown = "docs/notes/o\\\\y" + "q" * 80 + ".md"
    owner_rel = "o\\\\y" + "q" * 80 + ".md"
    target_shown = "docs/notes/t\\\\z" + "t" * 80 + ".md"
    cut_target = "t\\\\z" + "t" * 77  # a destination of over 80 characters, cut, its backslash escaped
    wanted = (
        f"RED: {shown}:9: document id '{doc_id}' stands in backticks and is no link",
        f"  fix: write [{doc_id}]({owner_rel}) — the path from this document to {owner_shown}",
        f"RED: {shown}:10: the link's text is document id '"
        + "i" * 80
        + "… [100 characters]', and its target "
        + "l" * 80
        + f"… [103 characters] is not that document ({owner_shown})",
        f"RED: {shown}:11: '/Users/ann/" + "p" * 69 + "… [111 characters]' is a path on one machine",
        f"RED: {shown}:12: an.md#K\\\\z"
        + "x" * 71
        + "… [109 characters] has no anchor 'K\\\\z"
        + "x" * 100
        + "' (it has 'k\\\\z"
        + "x" * 100
        + "': an anchor's case counts)",
        "  fix: cite 'k\\\\z" + "x" * 100 + "' as it is written",
        f"RED: {shown}:13: link target gone-" + "g" * 75 + "… [108 characters] does not exist",
        f"RED: {shown}:14: t.md#a%0Ab has no anchor 'a\\nb'",
        '  fix: cite an anchor the target carries, or add <a id="a\\nb"></a> on its own line before the cited'
        " place in docs/notes/t.md",
        f"RED: {shown}:15: " + "t" * 80 + "… [204 characters] has no anchor '" + "f" * 100 + "'",
        '  fix: cite an anchor the target carries, or add <a id="'
        + "f" * 100
        + '"></a> on its own line before'
        f" the cited place in {long_target}",
        f"RED: {shown}:16: {cut_target}… [100 characters] resolves only through a heading — its generated"
        " name, or a {#key} written after it — not through an anchor written in " + target_shown,
        f"RED: {shown}:17: t%5Cz" + "t" * 75 + "… [93 characters] has no anchor 'nope'",
        '  fix: cite an anchor the target carries, or add <a id="nope"></a> on its own line before the cited'
        " place in " + target_shown,
        "RED: docs/notes/c\\rd.md:9: link target gone-cr.md does not exist",
        "RED: tools/w\\\\x"
        + "t" * 80
        + ".sh:1: 'note-"
        + "n" * 75
        + "… [105 characters]' names a document no covered document carries as its id",
    )
    prefixes = (
        f"  fix: point it at {owner_rel}; after a move, every such link is repaired at once by: ",
        '  fix: add <a id="<short fixed key>"></a> on its own line before that heading in '
        + target_shown
        + " and cite",
    )
    absent = [line for line in wanted if line not in out]
    return absent + [p for p in prefixes if not any(line.startswith(p) for line in out)]


@item(39, "golden lines of the whole-tree findings, typed by hand")
def test_golden_tree_lines() -> None:
    out = tree_scan("See [a](gone.md), [b](t.md#nope), [c](t.md#K1) and [d](t.md#first-section).").stdout
    missing = [key for key, line in GOLDEN_TREE.items() if line not in out]
    missing += wide_tree_lines()
    absent = scan_with(path_with(None)).stderr
    x1 = (
        "BROKEN: const-referencing needs lychee 0.24.2 or newer and found none on PATH — fix: install it"
        " (https://lychee.cli.rs/installation/), then run the scan"
    )
    if x1 not in absent:
        missing.append("X1")
    assert not missing, f"not found: {missing}"


# ----------------------------------------------------------------- the effect report (section 13)

WAY_AT = "2026-11-03T10:00:00.000Z"
CHECK = "check-references.sh"


def tr_tool(sid: str, cwd: Path, call_id: str, name: str, **given: object) -> str:
    """A tool call of any tool, with its input as given."""
    block = {"type": "tool_use", "id": call_id, "name": name, "input": given}
    return tr_line("assistant", sid, cwd, WAY_AT, message={"role": "assistant", "content": [block]})


def tr_say(sid: str, cwd: Path, text: str) -> str:
    block = {"type": "text", "text": text}
    return tr_line("assistant", sid, cwd, WAY_AT, message={"role": "assistant", "content": [block]})


def tr_red(sid: str, cwd: Path, call_id: str, text: str) -> str:
    """A run of the gate's hook script that blocked its call, with the text it printed."""
    done = {
        "type": "hook_blocking_error",
        "hookName": "PreToolUse:Write",
        "toolUseID": call_id,
        "hookEvent": "PreToolUse",
        "blockingError": {"blockingError": f"[sh /x/plugin/scripts/{CHECK}]: {text}"},
    }
    return tr_line("attachment", sid, cwd, WAY_AT, attachment=done)


def effect_lines(root: Path, sessions: dict[str, list[str]], env: dict[str, str] | None = None) -> list[str]:
    """The lines of the report over the sessions, one transcript each; the report must exit 0."""
    folder = H.scratch_dir()
    for name, lines in sessions.items():
        (folder / f"{name}.jsonl").write_text("\n".join(lines) + "\n", encoding="utf-8")
    result = H.run_gate(
        "",
        args=["--transcripts", str(folder)],
        env={"CLAUDE_PLUGIN_DATA": str(H.scratch_dir()), **(env or {})},
        command=[H.sh, str(SCRIPTS / "effect-report.sh")],
        cwd=root,
    )
    assert result.code == 0, result.stdout + result.stderr
    return result.stdout.splitlines()


def no_plugins(listed: str = "[]") -> dict[str, str]:
    return fake_claude(H.scratch_dir(), f"echo {shlex.quote(listed)}\n")


def w1_lines() -> list[str]:
    consumer = H.fresh_consumer()
    consumer.write_dials(own(territories=["docs/notes/**"]))
    root, sid = consumer.root, "w1"
    lines = [
        tr_call(sid, root, WAY_AT, "t1", "Write", root / "docs/notes/a.md"),
        tr_hook(sid, root, WAY_AT, "t1", CHECK),
        tr_call(sid, root, WAY_AT, "t2", "Write", root / "docs/notes/b.md"),
        tr_tool(sid, root, "t3", "Bash", command="echo x > docs/notes/c.md"),
        tr_call(sid, root, WAY_AT, "t4", "Write", root / "docs/other/d.md"),  # outside the territories
        tr_call(sid, root, WAY_AT, "t5", "Write", root / "docs/notes/e.txt"),  # no Markdown
    ]
    return effect_lines(root, {sid: lines}, no_plugins())


def w2_lines() -> tuple[list[str], list[str]]:
    lane = {"pattern": r"\bREQ-[0-9]+\b", "names": "a requirement", "fix": "[REQ-7](reqs.md#req-7)"}
    consumer = H.fresh_consumer()
    steps = [
        own(severity="block"),  # the namespace appears: applied
        own(severity="warn"),  # bypassed: severity falls
        own(severity="warn", bare_ids="allow"),  # bypassed: a switch turned to allow
        own(severity="warn", bare_ids="allow", lanes=[lane]),  # applied: a lane added
        own(severity="warn", bare_ids="allow", lanes=[]),  # bypassed: a lane removed
        own(severity="warn", bare_ids="allow", territories=["*.md", "!vendor/**"]),  # bypassed: a tree out
        own(severity="warn", territories=["*.md", "!vendor/**"]),  # applied: the switch back to refuse
    ]
    for step in steps:
        consumer.write_dials(step)
        consumer.commit()
    history = effect_lines(consumer.root, {}, no_plugins())
    other = H.fresh_consumer().root
    here = {"projectPath": str(other)}
    entries = [
        {"id": f"{NAMESPACE}@a", "enabled": True, **here},
        {"id": f"{NAMESPACE}@b", "enabled": False, **here},
    ]
    return history, effect_lines(other, {}, no_plugins(json.dumps(entries)))


def w3_w4_lines() -> list[str]:
    root = H.fresh_consumer().root
    note = root / "docs/notes/a.md"
    asked = f"RED: x\nload the skill {NAMESPACE}:referencing before you fix this"

    def red(sid: str, *after: str, said: str = "RED: x") -> list[str]:
        return [tr_call(sid, root, WAY_AT, "r", "Write", note), tr_red(sid, root, "r", said), *after]

    fixed = tr_call("s", root, WAY_AT, "n", "Write", note)
    sed = tr_tool("s", root, "n", "Bash", command="sed -i '' s/a/b/ docs/notes/a.md")
    load = tr_tool("s", root, "k", "Skill", skill=f"{NAMESPACE}:referencing")
    sessions = {
        "a": red("a", fixed),  # W3 applied
        "b": red("b", sed),  # W3 bypassed
        "c": red("c", load, fixed, said=asked),  # W3 applied, W4 applied
        "d": red("d", fixed, said=asked),  # W3 applied, W4 missed
    }
    return effect_lines(root, sessions, no_plugins())


def effect_taught_elsewhere() -> None:
    """W3 on the fixes a red teaches outside the document, each red's text made by its own message. The anchor
    added in the file a link cites, both anchors of two findings, and the mover run for a moved target are
    applied. An edit there with no anchor, the anchor added in another file, one anchor of two, or both with
    the first edit failed, the anchor added where a second finding asks for a write of the document, and the
    mover run for a red that does not name it or for another file are bypassed."""
    root = H.fresh_consumer().root

    def no_anchor(key: str) -> str:
        return messages.r6_no_anchor("docs/a.md", 3, f"b.md#{key}", key, "docs/b.md", None).render()

    gone = messages.r5_no_target("docs/a.md", 3, "c.md").render()
    bare = messages.r4_one_machine("docs/a.md", 4, "/x/y.md").render()

    def case(text: str, *acts: str) -> list[str]:
        lines = [tr_call("s", root, WAY_AT, "r", "Write", root / "docs/a.md"), tr_red("s", root, "r", text)]
        for number, act in enumerate(acts):
            if act.startswith("sh "):
                lines.append(tr_tool("s", root, f"a{number}", "Bash", command=act))
            else:
                given = {"file_path": str(root / "docs/b.md"), "old_string": "x", "new_string": act}
                lines.append(tr_tool("s", root, f"a{number}", "Edit", **given))
        return lines

    mover = 'sh "/p/scripts/move-document.sh" --moved docs/c.md docs/b.md'
    first, second = '<a id="k1"></a>\nx', '<a id="k2"></a>\nx'
    fixes = [
        case(no_anchor("k1"), first),
        case(f"{no_anchor('k1')}\n{no_anchor('k2')}", first, second),
        case(gone, mover),
    ]
    elsewhere = {"file_path": str(root / "docs/d.md"), "old_string": "x", "new_string": first}
    failed = {"type": "tool_result", "tool_use_id": "a0", "is_error": True, "content": "no such text"}
    refused = tr_line("user", "s", root, WAY_AT, message={"role": "user", "content": [failed]})
    rounds = [
        case(no_anchor("k1"), "y"),
        [*case(no_anchor("k1")), tr_tool("s", root, "a0", "Edit", **elsewhere)],
        [*case(f"{no_anchor('k1')}\n{no_anchor('k2')}", first, second), refused],
        case(f"{no_anchor('k1')}\n{no_anchor('k2')}", first),
        case(f"{no_anchor('k1')}\n{bare}", first),
        case(bare, mover),
        case(gone, 'sh "/p/scripts/move-document.sh" --moved docs/y.md docs/b.md'),
    ]
    good = effect_lines(root, {f"f{n}": lines for n, lines in enumerate(fixes)}, no_plugins())
    assert "  W3 (pattern): 3 moment(s): 3 applied, 0 bypassed, 0 missed" in good, good
    bad = effect_lines(root, {f"r{n}": lines for n, lines in enumerate(rounds)}, no_plugins())
    assert "  W3 (pattern): 7 moment(s): 0 applied, 7 bypassed, 0 missed — B3 7" in bad, bad


def w5_lines() -> list[str]:
    root, sid = H.fresh_consumer().root, "w5"
    doc, link = str(root / "docs/a.md"), "See [b](b.md).\n"
    skill = tr_tool(sid, root, "k", "Skill", skill="referencing")
    sessions = {
        "a": [skill, tr_tool(sid, root, "w", "Write", file_path=doc, content=link)],  # applied
        "b": [tr_tool(sid, root, "w", "Write", file_path=doc, content=link)],  # missed
        "c": [tr_tool(sid, root, "w", "Write", file_path=doc, content="No link here.\n")],
        "d": [  # the link was already there: not added
            tr_tool(sid, root, "w", "Edit", file_path=doc, old_string=link, new_string=link + "More.\n")
        ],
        "e": [tr_tool(sid, root, "w", "Write", file_path=doc, content="[x](https://example.com/y)\n")],
        "f": [tr_tool(sid, root, "w", "Write", file_path=str(root / "a.txt"), content=link)],
        "g": [tr_tool(sid, root, "w", "Edit", file_path=doc, old_string="Old.\n", new_string=link)],  # missed
    }
    return effect_lines(root, sessions, no_plugins())


def w6_lines() -> list[str]:
    root, sid = H.fresh_consumer().root, "w6"
    texts = [
        "See [a](docs/a.md).",  # applied
        "See docs/a.md.",  # missed
        "Run `scripts/x.py` first.",  # missed: a code span is no link
        "Both [a](docs/a.md) and README.md.",  # missed
        "```\nsh scripts/x.sh\n```",  # a fence illustrates
        "The page https://example.com/a/b.md says so.",  # an address
        'See <a href="docs/a.md">docs/b.md</a>.',  # missed: the text of an `<a href>` is no markdown link
        "Nothing to show.",
    ]
    return effect_lines(root, {sid: [tr_say(sid, root, text) for text in texts]}, no_plugins())


def w7_lines() -> list[str]:
    consumer = H.fresh_consumer()
    consumer.git("branch", "-M", "main")
    consumer.write("docs/notes/a.md", document(f"See `{OWNER_ID}`.\n", id="a", title="A", status="active"))
    consumer.commit()
    consumer.write("docs/notes/a.md", document(f"See [{OWNER_ID}]({TO_OWNER}).\n", id="a", title="A"))
    consumer.commit()
    return effect_lines(consumer.root, {}, no_plugins())


def effect_counts_that_do_not_cancel() -> None:
    """Counts that a wrong rule could keep in total: each is asserted, line by line, on a short history."""
    # a repository with no dials file covers nothing: a write in it is no moment of W1, and no crash
    bare = H.fresh_consumer()
    (bare.root / "constitution.yaml").unlink()
    writes = [
        tr_call("w", bare.root, WAY_AT, "t1", "Write", bare.root / "docs/notes/a.md"),
        tr_tool("w", bare.root, "t2", "Bash", command="echo x > docs/notes/c.md"),
    ]
    got = effect_lines(bare.root, {"w": writes}, no_plugins())
    assert "  W1 (pattern): 0 moment(s): 0 applied, 0 bypassed, 0 missed" in got, got
    # the namespace appears, then a switch turns to allow: one applied and one bypassed, not two applied
    turned = H.fresh_consumer()
    for step in (own(severity="block"), own(severity="block", bare_ids="allow")):
        turned.write_dials(step)
        turned.commit()
    got = effect_lines(turned.root, {}, no_plugins())
    assert "  W2 (pattern): 2 moment(s): 1 applied, 1 bypassed, 0 missed — B2 1" in got, got
    # a namespace nobody can read is no loosening: the commit is applied
    unreadable = H.fresh_consumer()
    for step in (own(severity="block"), own(bare_ids="maybe")):
        unreadable.write_dials(step)
        unreadable.commit()
    got = effect_lines(unreadable.root, {}, no_plugins())
    assert "  W2 (pattern): 2 moment(s): 2 applied, 0 bypassed, 0 missed" in got, got
    # a file name written right before a link is still bare
    root = H.fresh_consumer().root
    said = ["See [a](docs/a.md).", "Read README.md[a](docs/a.md)."]
    got = effect_lines(root, {"c": [tr_say("c", root, text) for text in said]}, no_plugins())
    assert "  W6 (pattern): 2 moment(s): 1 applied, 0 bypassed, 1 missed — B6 1" in got, got


@item(9, "effect report: W1 to W7 each count their moments and outcomes, typed by hand")
def test_effect_rules() -> None:
    """One hand-made history for each rule; the line of the rule is typed by hand. W1 reads the module's own
    territories; W2 its dials, loosened and tightened; W3 and W4 a red and what follows it; W5 a write that
    adds a link, W6 a chat text that names a file, W7 the scan on each commit of main.

    The histories: W1, a write examined, one not, a shell redirect, a path outside the territories and
    a file that is no Markdown. W2, seven changes of the dials, and the plugin enabled and disabled. W3,
    a fix and a `sed -i`, and the cases of `effect_taught_elsewhere`. W4, the skill loaded and not. W5,
    a write that adds a link, one that does not, one that keeps a link and an address. W6, a path linked,
    bare, as the text of an `<a href>`, in a code span, in a fence and in an address. W7, a clean commit, a
    red one and the fix. Each rule was seen red under one mutation of its own code."""
    count = "  {key} (pattern): {n} moment(s): {a} applied, {b} bypassed, {m} missed{by}"
    wanted = {
        "W1": count.format(key="W1", n=3, a=1, b=2, m=0, by=" — B1 2"),
        "W3": count.format(key="W3", n=4, a=3, b=1, m=0, by=" — B3 1"),
        "W4": count.format(key="W4", n=2, a=1, b=0, m=1, by=" — B5 1"),
        "W5": count.format(key="W5", n=3, a=1, b=0, m=2, by=" — B5 2"),
        "W6": count.format(key="W6", n=5, a=1, b=0, m=4, by=" — B6 4"),
        "W7": count.format(key="W7", n=3, a=2, b=1, m=0, by=" — B4 1"),
    }
    got = {
        "W1": w1_lines(),
        "W3": w3_w4_lines(),
        "W4": w3_w4_lines(),
        "W5": w5_lines(),
        "W6": w6_lines(),
        "W7": w7_lines(),
    }
    history, plugin = w2_lines()
    missing = [key for key, line in wanted.items() if line not in got[key]]
    if count.format(key="W2", n=7, a=3, b=4, m=0, by=" — B2 4") not in history:
        missing.append("W2 dials")
    if count.format(key="W2", n=2, a=1, b=1, m=0, by=" — B2 1") not in plugin:
        missing.append("W2 plugin")
    assert not missing, (missing, got, history, plugin)
    effect_taught_elsewhere()
    effect_counts_that_do_not_cancel()


# The module's other entry files, beside the harness's, each with its clause and closing line typed by hand:
# the shared items about the interpreter's floor and the shared package run each.
ENTRY_FILES = (
    EntryFile("effect-report.py", "", "BROKEN: the report could not run — no rule counted"),
    EntryFile("move-document.py", "", "BROKEN: the move could not run — nothing was changed"),
    EntryFile("diagnose.py", "", "BROKEN: the checks could not run — none was made"),
)

SUBJECT = Subject(
    harness=H,
    gate_on=gate_on,
    own=own,
    valid=VALID,
    red=wrote(body(f"See `{OWNER_ID}`.")),
    red_finding=R2,
    green=messages.g1_covered(),
    territory=["*.md"],
    claim=claim,
    # the skip reason once a negated pattern takes `red` out of the territory, typed by hand
    outside="docs/notes/a.md is not covered (const-referencing.territories)",
    resolves_policies=False,
    bare_readme="1 document examined",
    judges_envelopes=False,
    pattern_dial=PatternDial("territories", lambda pattern: own(territories=[pattern])),
    skill="referencing",  # the skill a red names (F10), typed by hand
    effect="effect-report.sh",
    entries=ENTRY_FILES,
    effect_clause="until then the effect report is not made",  # its C2 clause, typed by hand
    scan_skill="referencing",  # the skill a red of the scan names (F10), typed by hand
)
