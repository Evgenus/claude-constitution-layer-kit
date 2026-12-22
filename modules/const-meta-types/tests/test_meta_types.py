"""Fixtures of const-meta-types: `python3 -m pytest tests` from the module's folder.

Needs git, Python 3.12+, pytest, and the libraries in the plugin's requirements file. Every item
has a stable number: this module's own items from 1, the items every gate shares from 101.
"""

from __future__ import annotations

import json
import os
import re
import shlex
import subprocess
import time
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path

import pytest
import yaml
from constitution_layer_kit import messages as shared
from constitution_layer_kit.envelope import parse_envelope, yaml_error_line
from constitution_layer_kit.model import Match, MetaType
from constitution_layer_kit.testing.acceptance import broken_first_line, check_case, expect, item
from constitution_layer_kit.testing.consumer import (
    BASE_MARKDOWN,
    POLICIES,
    ROOT_POLICY,
    Consumer,
    document,
    envelope,
)
from constitution_layer_kit.testing.harness import Case, Edit, Harness, Result, Write, event_json, red_lines
from constitution_layer_kit.testing.items import (
    NO_ENVELOPE,
    EntryFile,
    Subject,
    fake_claude,
    tr_call,
    tr_hook,
    tr_line,
    tr_turn,
)
from meta_types_gate import dials as own_dials
from meta_types_gate import messages, start
from meta_types_gate.checks import envelope_errors

SCRIPTS = Path(__file__).resolve().parent.parent / "plugin" / "scripts"
PLUGIN_ROOT = SCRIPTS.parent
MODULE_ROOT = PLUGIN_ROOT.parent
INSTALL = PLUGIN_ROOT / "INSTALL.md"

IDENTITY = start.GATE  # declared for the whole session by conftest; the expected messages read it
# — and each is also typed by hand at least once in these fixtures (rule 14 of the gate-script rules)
H = Harness(SCRIPTS, "check-governed-document.sh", "check-governed-document.py", start.GATE.namespace)
NAMESPACE = start.GATE.namespace

NOTE_A = "docs/notes/a.md"
SHARED = "docs/notes/shared/x.md"
ROOT_TERRITORY = ["docs/policies/**"]
NOTES = Match("notes-policy", "docs/notes/**")
SHARED_POLICY = Match("shared-policy", "docs/notes/shared/**")
F1_HEADLINE = "RED: docs/notes/a.md: no frontmatter envelope"  # typed by hand, as the gate prints it
# the line after the count line of every red verdict (F10), typed by hand
F10_LINE = (
    "const-meta-types: load the skill const-meta-types:choose-meta-type before you fix this — it teaches"
    " the rule and the fix"
)
# the pointer line the module prints at session start and at every subagent's start, typed by hand
POINTER = (
    "const-meta-types (advisory): before creating a governed document or changing its type, and when a"
    " write is blocked for its envelope, load the skill const-meta-types:choose-meta-type."
)


def yaml_error(block: str) -> str:
    """What the gate will report for a YAML block that does not parse: the parser's own words."""
    try:
        yaml.safe_load(block)
    except yaml.YAMLError as exc:
        return yaml_error_line(exc)
    raise AssertionError("the fixture block parses")


# ------------------------------------------------------------------ red → green cases

CASES = [
    Case(
        1,
        "F1: a document with no envelope is blocked; with one it passes",
        Write(NOTE_A, NO_ENVELOPE),
        Write(NOTE_A, envelope("note-a")),
        messages.f1_no_envelope(NOTE_A),
        "governed by notes-policy",
    ),
    Case(
        2,
        "F2: an envelope opened and never closed is blocked",
        Write(NOTE_A, "---\nid: note-a\n\n# Note A\n"),
        Write(NOTE_A, envelope("note-a")),
        messages.f2_unterminated(NOTE_A),
        "governed by notes-policy",
    ),
    Case(
        3,
        "F3: an envelope that is not valid YAML is blocked",
        Write(NOTE_A, "---\nid: [unclosed\n---\n"),
        Write(NOTE_A, envelope("note-a")),
        messages.f3_invalid_yaml(NOTE_A, yaml_error("id: [unclosed")),
        "governed by notes-policy",
    ),
    Case(
        4,
        "F4: invalid id, type and status are blocked in one message",
        Write(NOTE_A, document(id="Note_A", type="spec", title="Note A", status="open")),
        Write(NOTE_A, envelope("note-a")),
        messages.f4_invalid_fields(
            NOTE_A,
            [
                messages.f4_id_not_kebab("Note_A"),
                messages.f4_type_not_allowed("spec"),
                messages.f4_status_not_allowed("open"),
            ],
        ),
        "governed by notes-policy",
    ),
    Case(
        5,
        "F5: an id already carried by another governed document is blocked",
        Write("docs/notes/b.md", envelope("notes-policy")),
        Write("docs/notes/b.md", envelope("note-b")),
        messages.f5_duplicate_id("docs/notes/b.md", "notes-policy", "docs/policies/notes-policy.md"),
        "governed by notes-policy",
    ),
    Case(
        6,
        "F6 no policy: a declaration naming no policy is blocked; naming one, path mapping absent, passes",
        Write("loose.md", envelope("loose", policy="ghost-policy")),
        Write("loose.md", envelope("loose", policy="notes-policy")),
        messages.f6_no_such_policy("loose.md", "ghost-policy", ROOT_TERRITORY),
        "governed by notes-policy",
    ),
    Case(
        7,
        "F7 multi-policy: two territories and no declaration is blocked; declaring one of them passes",
        Write(SHARED, envelope("shared-x")),
        Write(SHARED, envelope("shared-x", policy="shared-policy")),
        messages.f7_multi_policy(SHARED, [NOTES, SHARED_POLICY]),
        "governed by shared-policy",
    ),
    Case(
        8,
        "F8 contradiction: a declaration against the path mapping is blocked; without it passes",
        Write(NOTE_A, envelope("note-a", policy="root-policy")),
        Write(NOTE_A, envelope("note-a")),
        messages.f8_contradiction(NOTE_A, "root-policy", NOTES, ROOT_TERRITORY),
        "governed by notes-policy",
    ),
    Case(
        9,
        "F8 contradiction naming no policy at all: the fix says so instead of pointing nowhere",
        Write(NOTE_A, envelope("note-a", policy="ghost-policy")),
        Write(NOTE_A, envelope("note-a")),
        messages.f8_contradiction(NOTE_A, "ghost-policy", NOTES, None),
        "governed by notes-policy",
    ),
    Case(
        10,
        "F8b contradiction in an overlap: a declaration naming neither claimant is blocked",
        Write(SHARED, envelope("shared-x", policy="root-policy")),
        Write(SHARED, envelope("shared-x", policy="notes-policy")),
        messages.f8b_contradiction_in_overlap(SHARED, "root-policy", [NOTES, SHARED_POLICY]),
        "governed by notes-policy",
    ),
    Case(
        11,
        "F15: a document where policies live must be current-state",
        Write("docs/policies/drafts-policy.md", envelope("drafts-policy", "task-record")),
        Write("docs/policies/drafts-policy.md", envelope("drafts-policy", "current-state")),
        messages.f15_policy_type("docs/policies/drafts-policy.md", "task-record", ROOT_TERRITORY),
        "governed by root-policy",
    ),
    Case(
        12,
        "F11: the root policy losing its envelope is a blocked write, never a non-blocking failure",
        Write(ROOT_POLICY, NO_ENVELOPE),
        Write(ROOT_POLICY, envelope("root-policy", "current-state")),
        messages.f11_root_unreadable(ROOT_POLICY, messages.f11_detail_no_envelope()),
        "governed by root-policy",
    ),
    Case(
        13,
        "F12: the root policy must stay current-state",
        Write(ROOT_POLICY, envelope("root-policy", "task-record")),
        Write(ROOT_POLICY, envelope("root-policy", "current-state")),
        messages.f12_root_type(ROOT_POLICY, "task-record"),
        "governed by root-policy",
    ),
    Case(
        14,
        "F13: the root policy renamed to an id with no namespace is blocked",
        Write(ROOT_POLICY, envelope("renamed-root", "current-state")),
        Write(ROOT_POLICY, envelope("root-policy", "current-state")),
        messages.f13_root_id_orphaned(ROOT_POLICY, "renamed-root"),
        "governed by root-policy",
    ),
    Case(
        15,
        "F14: the root policy renamed to a namespace that does not contain it is blocked, not let through",
        Write(ROOT_POLICY, envelope("notes-policy", "current-state")),
        Write(ROOT_POLICY, envelope("root-policy", "current-state")),
        messages.f14_root_breaks_governance(
            ROOT_POLICY,
            shared.c9_root_outside_own_territory(ROOT_POLICY, ["docs/notes/**"], "notes-policy"),
        ),
        "governed by root-policy",
    ),
    Case(
        16,
        "an Edit is judged on the document as it will be after the edit",
        Edit(NOTE_A, "type: non-authoritative\n", ""),
        Edit(NOTE_A, "# Fixture", "# Fixture, edited"),
        messages.f4_invalid_fields(NOTE_A, [shared.field_missing("type")]),
        "governed by notes-policy",
        setup=[Write(NOTE_A, envelope("note-a"))],
    ),
    Case(
        17,
        "an Edit that creates a file — no file yet, an empty old_string — is judged on what it creates",
        Edit(NOTE_A, "", NO_ENVELOPE),
        Edit(NOTE_A, "", envelope("note-a")),
        messages.f1_no_envelope(NOTE_A),
        "governed by notes-policy",
    ),
    Case(
        34,
        "F11: the root policy with an envelope opened and never closed is a blocked write",
        Write(ROOT_POLICY, "---\nid: root-policy\ntype: current-state\n\n# Root\n"),
        Write(ROOT_POLICY, envelope("root-policy", "current-state")),
        # typed by hand: the detail is not built by the message function
        messages.f11_root_unreadable(ROOT_POLICY, "opened with '---' but never closed"),
        "governed by root-policy",
    ),
    Case(
        35,
        "F4 carrying two errors: an id YAML reads as a bool and an empty title, in one finding",
        Write(
            NOTE_A, "---\nid: true\ntype: non-authoritative\ntitle: ''\nstatus: active\n---\n\n# Fixture\n"
        ),
        Write(NOTE_A, envelope("note-a")),
        messages.f4_invalid_fields(
            NOTE_A, [shared.field_not_string("id", "bool"), messages.f4_title_empty()]
        ),
        "governed by notes-policy",
    ),
]


@pytest.mark.parametrize(
    "case", [pytest.param(case, id=f"T{case.number}", marks=item(case.number, case.title)) for case in CASES]
)
def test_case(case: Case) -> None:
    check_case(H, case)


# ------------------------------------------------------------------ assertions


# ------------------------------------------------------------------ assertions


def gate_on(
    action: Write | Edit,
    dials_patch: dict[str, object] | None = None,
    env: dict[str, str] | None = None,
    raw_dials: str | None = None,
    files: dict[str, str] | None = None,
    remove: str | None = None,
) -> tuple[Result, Path]:
    consumer = H.fresh_consumer()
    if dials_patch is not None:
        consumer.dials.update(dials_patch)
        consumer.build()
    if raw_dials is not None:
        consumer.write("constitution.yaml", raw_dials)
    for rel, text in (files or {}).items():
        consumer.write(rel, text)
    if remove is not None:
        (consumer.root / remove).unlink()
    return H.run_gate(event_json(consumer.root, action), env=env), consumer.root


def own(**dials: object) -> dict[str, object]:
    return {NAMESPACE: dials}


VALID = Write(NOTE_A, envelope("note-a"))


@item(31, "C5: a key of the namespace that is no dial is refused, never ignored")
def test_a_misspelt_dial() -> None:
    """A key of the namespace that is neither of the two is refused, never a setting ignored in
    silence — `severty:` for `severity:` would otherwise leave the default in force unseen. The scan
    refuses it too, with the same line and its own closing line."""
    result, _ = gate_on(VALID, dials_patch=own(severty="warn"))
    line = (
        "BROKEN: constitution.yaml: const-meta-types.severty is no dial of this module — fix: a misspelt"
        " dial would be ignored in silence, so none is: write one of severity, log_dir, accepted"
    )
    broken_first_line(result, line)
    # the scan refuses it too, the same line, then the scan's closing line
    consumer = H.fresh_consumer()
    consumer.dials.update(own(severty="warn"))
    consumer.build()
    scan = H.run_gate("", args=["--scan", str(consumer.root)])
    closing = "BROKEN: the check could not run — 0 documents examined"
    scan_ok = scan.code == 1 and scan.stdout == "" and scan.stderr == f"{line}\n{closing}\n"
    assert scan_ok, f"scan: exit {scan.code}: {scan.stdout}{scan.stderr}"


@item(18, "examined count: outside claimed territory prints 0 and exits 0")
def test_outside_territory() -> None:
    result, _ = gate_on(Write("README.md", NO_ENVELOPE))
    expect(result, 0, shared.g1_green_skip(messages.g1_skip_outside_territory("README.md")), "stdout")
    # a path of over 80 characters with a line break is said whole on one line, the break escaped
    wide, _ = gate_on(Write("a\n" + "b" * 100 + ".md", NO_ENVELOPE))
    line = (
        "GREEN: const-meta-types: 0 documents examined — a\\n"
        + "b" * 100
        + ".md is outside claimed territory"
    )
    expect(wide, 0, line, "stdout")


VOID_KEY = "g\nh" + "o" * 100  # a namespace key with a line break, 103 characters
VOID_SHOWN = "g\\nh" + "o" * 77 + "… [103 characters]"  # the message's form of it, typed by hand


@item(19, "a territory with no policy behind it claims nothing: a visible skip")
def test_void_territory() -> None:
    result, _ = gate_on(
        Write("docs/ghost/g.md", NO_ENVELOPE), dials_patch={"ghost": {"territory": ["docs/ghost/**"]}}
    )
    expect(result, 0, messages.g1_skip_void_territory("docs/ghost/g.md", ["ghost"]), "stdout")
    # a namespace key holding a line break, over 80 characters, only points: cut, then escaped
    # and the path stands whole, its break escaped, over 80 characters
    wide, _ = gate_on(
        Write("docs/ghost/g\n" + "h" * 100 + ".md", NO_ENVELOPE),
        dials_patch={VOID_KEY: {"territory": ["docs/ghost/**"]}},
    )
    line = (
        "GREEN: const-meta-types: 0 documents examined — docs/ghost/g\\n" + "h" * 100 + ".md lies only in"
        f" the territory of namespace '{VOID_SHOWN}', which has no policy document behind it and so claims"
        " nothing"
    )
    expect(wide, 0, line, "stdout")
    # two such namespaces: the plural line, the same path whole and the keys cut
    two, _ = gate_on(
        Write("docs/ghost/g\n" + "h" * 100 + ".md", NO_ENVELOPE),
        dials_patch={VOID_KEY: {"territory": ["docs/ghost/**"]}, "ghost": {"territory": ["docs/ghost/**"]}},
    )
    plural = (
        "GREEN: const-meta-types: 0 documents examined — docs/ghost/g\\n" + "h" * 100 + ".md lies only in"
        f" the territories of namespaces '{VOID_SHOWN}', 'ghost', none of which has a policy document behind"
        " it, so nothing is claimed"
    )
    expect(two, 0, plural, "stdout")


@item(20, "a policy whose id looks like a module's name still governs its territory")
def test_module_named_policy() -> None:
    """A policy is a policy by where it lies, even when its id looks like a module's name."""
    result, _ = gate_on(
        Write("style/s.md", NO_ENVELOPE),
        dials_patch={"const-style": {"territory": ["style/**"]}},
        files={"docs/policies/const-style.md": envelope("const-style", "current-state")},
    )
    expect(result, 2, messages.f1_no_envelope("style/s.md").render(), "stderr")


@item(30, "an ungoverned twin id is not seen: the governed write is green")
def test_ungoverned_twin_is_not_seen() -> None:
    """A file outside every territory that declares no policy is never consulted: the governed
    document's id standing in it is no duplicate (limit 4)."""
    result, _ = gate_on(VALID, files={"README.md": envelope("note-a")})
    expect(result, 0, shared.g1_green_hook(shared.governed_by("notes-policy")), "stdout")


def _warn(files: dict[str, str] | None = None) -> tuple[Result, str]:
    result, _ = gate_on(Write(NOTE_A, NO_ENVELOPE), dials_patch=own(severity="warn"), files=files)
    return result, messages.f1_no_envelope(NOTE_A).headline


@item(22, "severity warn with a note: stdout stays one JSON object")
def test_severity_warn_with_note() -> None:
    """Under warn, stdout must be one JSON object and nothing else, or the finding reaches nobody."""
    twin = envelope("notes-policy", "current-state")
    result, _ = _warn(files={"docs/policies/zz-twin.md": twin})
    payload = json.loads(result.stdout)  # raises, and so fails, if a note precedes the JSON
    note = shared.n1_note_policy_id_shared(
        "docs/policies/notes-policy.md", "docs/policies/zz-twin.md", "notes-policy"
    )
    ok = result.code == 0 and note in payload["hookSpecificOutput"]["additionalContext"]
    assert ok, "stdout parses as one JSON object; the note travels inside additionalContext"


def _scan(bad: bool, void_key: str = "ghost", prefix: str | None = None) -> Result:
    consumer = H.fresh_consumer()
    consumer.dials.update({**own(severity="warn"), void_key: {"territory": ["nowhere/**"]}})
    if prefix is not None:
        consumer.dials["module_prefix"] = prefix
    consumer.build()
    consumer.write(NOTE_A, NO_ENVELOPE if bad else envelope("note-a"))
    return H.run_gate("", args=["--scan", str(consumer.root)])


@item(23, "scan: the finding with counts, exit 2, ignoring severity warn")
def test_scan_red() -> None:
    """Exactly the one finding and the count line, typed by hand: a finding of another kind, or one
    more, is red."""
    result = _scan(bad=True)
    wanted = [
        F1_HEADLINE,
        "RED: 1 finding(s) — 4 governed document(s) examined, 4 Markdown file(s) scanned, 3 policies",
    ]
    # F10 closes the output, after the count line
    ok = result.code == 2 and red_lines(result.stdout) == wanted
    ok = ok and result.stdout.rstrip("\n").endswith(wanted[1] + "\n" + F10_LINE)
    assert ok, f"wanted exit 2 and {wanted}; got exit {result.code}: {result.stdout}"


@item(24, "scan: green with counts, and a note per void namespace")
def test_scan_green() -> None:
    """The green line with its counts, and the note of each void namespace as a whole line, typed by
    hand; a namespace with the module prefix earns none."""
    result = _scan(bad=False)
    counts = messages.f9_scan_tail(len(POLICIES) + 1, BASE_MARKDOWN + 1, len(POLICIES))
    expect(result, 0, shared.g1_green_scan(counts), "stdout")
    note = (  # typed by hand
        "note: namespace 'ghost' declares a territory but no policy with id 'ghost' lies in the root policy's"
        " territory; it claims nothing until that policy exists"
    )
    # a namespace key with a line break and 103 characters: the note names it cut at 80 and escaped,
    # each time on the one line — typed by hand
    wide = _scan(bad=False, void_key=VOID_KEY)
    wide_note = (
        f"note: namespace '{VOID_SHOWN}' declares a territory but no policy with id '{VOID_SHOWN}' lies in"
        " the root policy's territory; it claims nothing until that policy exists"
    )
    noted = note in result.stdout.splitlines() and wide_note in wide.stdout.splitlines()
    assert noted, result.stdout + wide.stdout
    # a namespace that starts with the prefix the file declares is a module's, so it is no void one and earns
    # no note; the prefix is the file's: declared as `const-meta-`, the same namespace is a void one
    other = (  # typed by hand
        "note: namespace 'const-other' declares a territory but no policy with id 'const-other' lies in the"
        " root policy's territory; it claims nothing until that policy exists"
    )
    modules = _scan(bad=False, void_key="const-other")
    narrowed = _scan(bad=False, void_key="const-other", prefix="const-meta-")
    ok = (
        "const-other" not in modules.stdout
        and other in narrowed.stdout.splitlines()
        and narrowed.code == modules.code == 0
    )
    assert ok, modules.stdout + narrowed.stdout


def dead_territory(territory: str, policy: str) -> str:
    """The scan's note on a policy whose territory matches no file, its fixed text typed by hand."""
    return (
        f"note: the territory {territory} of policy '{policy}' matches none of the Markdown files scanned, so"
        " the policy governs no document by path — right while its kind has no document; if its documents lie"
        " elsewhere, correct the patterns in constitution.yaml or move the documents"
    )


def notes_of(result: Result) -> list[str]:
    return [line for line in result.stdout.splitlines() if line.startswith("note: ")]


@item(63, "scan: a note per policy whose territory matches none of the files scanned, exit 0")
def test_scan_territory_reaches_no_file() -> None:
    """One note per policy with a territory and no file in it, sorted by the policy's id, after the note of a
    void namespace and before the verdict, which stays green; a document that declares such a policy changes
    nothing. No note for an empty territory, an absent namespace, one dead pattern beside a live one or the
    root policy; a void namespace earns its own note alone. A red scan stays red beside the note. A hook run
    on the same repository says no word of it."""
    long_id = "z" * 100  # an id only points, so the note cuts it at 80 and says so
    ghost = (
        "note: namespace 'ghost' declares a territory but no policy with id 'ghost' lies in the root policy's"
        " territory; it claims nothing until that policy exists"
    )
    void = {"ghost": {"territory": ["docs/ghost/**"]}}
    dead = H.fresh_consumer()
    dead.dials.update({**void, long_id: {"territory": ["docs/zeta/**", "docs/zet/**"]}})
    dead.dials["notes-policy"] = {"territory": ["docs/note/**"]}
    dead.build()
    dead.write("docs/policies/a-first.md", envelope(long_id, "current-state"))  # first by path, last by id
    dead.write(NOTE_A, envelope("note-a", policy="notes-policy"))
    scanned = H.run_gate("", args=["--scan", str(dead.root)])
    wanted = [
        ghost,
        dead_territory("['docs/note/**']", "notes-policy"),
        dead_territory("['docs/notes/shared/**']", "shared-policy"),
        dead_territory("['docs/zeta/**', 'docs/zet/**']", "z" * 80 + "… [100 characters]"),
    ]
    lines = scanned.stdout.splitlines()
    ok = scanned.code == 0 and lines[:-1] == wanted and lines[-1].startswith("GREEN: const-meta-types: ")
    assert ok, f"wanted exit 0 and {wanted}; got exit {scanned.code}: {scanned.stdout}"

    silent = H.fresh_consumer()
    silent.dials.update({**void, "shared-policy": {"territory": []}})
    silent.dials["notes-policy"] = {"territory": ["docs/note/**", "docs/notes/**"]}
    silent.build()
    silent.write("docs/policies/bare-policy.md", envelope("bare-policy", "current-state"))  # no namespace
    silent.write(NOTE_A, envelope("note-a"))
    quiet = H.run_gate("", args=["--scan", str(silent.root)])
    assert quiet.code == 0 and notes_of(quiet) == [ghost], quiet.stdout

    red = _scan(bad=True)
    shared_note = dead_territory("['docs/notes/shared/**']", "shared-policy")
    assert red.code == 2 and shared_note in notes_of(red), f"exit {red.code}: {red.stdout}"

    for text in (envelope("note-a", policy="notes-policy"), envelope("note-a")):  # governed, then outside
        hooked = H.run_gate(event_json(dead.root, Write(NOTE_A, text)))
        said = hooked.stdout + hooked.stderr
        assert hooked.code == 0 and "matches none of the Markdown files" not in said, said


@item(25, "scan: 300 documents in under 15 s, the green line whole")
def test_scan_scales() -> None:
    """A few hundred documents take seconds, not minutes: the bound is the wall time, 15 s."""
    consumer = H.fresh_consumer()
    for n in range(300):
        consumer.write(f"docs/notes/n{n}.md", envelope(f"note-{n}"))
    started = time.monotonic()
    result = H.run_gate("", args=["--scan", str(consumer.root)])
    elapsed = time.monotonic() - started
    line = (
        "GREEN: const-meta-types: 303 governed document(s) examined, 303 Markdown file(s) scanned, 3 policies"
    )
    ok = result.code == 0 and line in result.stdout.splitlines() and elapsed < 15
    assert ok, f"303 documents examined in {elapsed:.1f} s (bound 15 s); exit {result.code}"


@item(26, "scan: a tracked file deleted from the working tree is left out, not a failure")
def test_scan_with_deleted_file() -> None:
    """A tracked document deleted from the working tree, deletion not staged: not a document any more."""
    consumer = H.fresh_consumer([Write(NOTE_A, envelope("note-a"))])
    (consumer.root / NOTE_A).unlink()
    result = H.run_gate("", args=["--scan", str(consumer.root)])
    counts = messages.f9_scan_tail(len(POLICIES), BASE_MARKDOWN, len(POLICIES))
    expect(result, 0, shared.g1_green_scan(counts), "stdout")


ONE_MORE = "ONE-MORE.md"  # a Markdown file no item writes, at the top of the consumer, in no territory


@item(46, "the counts follow the shared consumer: one more Markdown file in it turns no computed count red")
def test_counts_follow_the_consumer(monkeypatch: pytest.MonkeyPatch) -> None:
    """The scan items compute their counts from the shared consumer's base, `BASE_MARKDOWN` and `POLICIES`,
    so a file added to that consumer, with its export, turns none of them red. Here every consumer is built
    with one more Markdown file, the base says so, and the items that compute a count run again. The added
    file lies in no territory, so the governed documents and the policies stay as they were and only the
    files scanned grow. Items 23 and 25 type their count lines whole: those lines are golden and change by
    hand."""
    build = Consumer.build

    def with_one_more(consumer: Consumer) -> Consumer:
        consumer.write(ONE_MORE, "# One more\n")
        return build(consumer)

    monkeypatch.setattr(Consumer, "build", with_one_more)
    monkeypatch.setitem(globals(), "BASE_MARKDOWN", BASE_MARKDOWN + 1)
    built = (H.fresh_consumer().root / ONE_MORE).is_file()
    assert built, "the consumer was built without the added file: the item proves nothing"
    test_scan_green()
    test_scan_with_deleted_file()


@item(32, "the fix of F4 names only the field that failed")
def test_fix_names_the_failing_field() -> None:
    """The fix of F4 names the field that failed and no other; the line is typed as printed. A write of
    the root policy with an id that is not kebab-case stops at F4 too, its one finding."""
    result, _ = gate_on(
        Write(NOTE_A, document(id="note-a", type="non-authoritative", title="A", status="open"))
    )
    status_only = (
        "RED: docs/notes/a.md: envelope field(s) invalid: status 'open' not one of active | inactive\n"
        "  why: the envelope is the one place a document's authority is declared, and it is read by"
        " machines\n"
        "  fix: set the named field: status = active | inactive\n"
    )
    declared, _ = gate_on(Write(NOTE_A, envelope("note-a", policy="Not_Kebab")))
    policy_only = (
        "  fix: set the named field: policy = the kebab-case id of the governing policy, or no such line\n"
    )
    long_title, _ = gate_on(
        Write(NOTE_A, document(id="note-a", type="non-authoritative", title="x" * 201, status="active"))
    )
    title_only = (  # typed by hand: the limit is named in the headline and taught in the fix
        "RED: docs/notes/a.md: envelope field(s) invalid: title longer than 200 characters\n"
        "  why: the envelope is the one place a document's authority is declared, and it is read by"
        " machines\n"
        "  fix: set the named field: title = one line of at most 200 characters\n"
    )
    edge, _ = gate_on(
        Write(NOTE_A, document(id="note-a", type="non-authoritative", title="x" * 200, status="active"))
    )
    # the root policy written with an id that is not kebab-case stops at F4 too, the one finding of its
    # write, before its id is read as a namespace
    root_status, _ = gate_on(
        Write(ROOT_POLICY, document(id="Root_Policy", type="current-state", title="Root", status="active"))
    )
    root_only = (
        "RED: docs/policies/root-policy.md: envelope field(s) invalid: id 'Root_Policy' is not kebab-case\n"
        "  why: the envelope is the one place a document's authority is declared, and it is read by"
        " machines\n"
        "  fix: set the named field: id = stable kebab-case (never changed, never reused)\n"
        "RED: 1 finding(s) — 1 document examined (docs/policies/root-policy.md)\n"
    )
    # the hand-written fragments stay tied to the closed sets they gloss: a type added to the
    # enum is glossed, and each fragment's key is a field the checks report
    all_wrong = parse_envelope(document(id="X_", type="x", title="", status="x", policy="X_"))
    reported = {error.split(" ", 1)[0] for error in envelope_errors(all_wrong)}
    tied = all(
        meta_type.value in messages._FIELD_FIXES["type"] for meta_type in MetaType
    ) and reported == set(messages._FIELD_FIXES)
    ok = (
        result.code == 2
        and status_only in result.stderr
        and "id = " not in result.stderr
        and declared.code == 2
        and policy_only in declared.stderr
        and long_title.code == 2
        and title_only in long_title.stderr
        and edge.code == 0
        and root_status.code == 2
        and root_status.stderr.startswith(root_only)
        and tied
    )
    said = f"{result.stderr}\n{declared.stderr}\n{long_title.stderr}\n{edge.stderr}\n{root_status.stderr}"
    assert ok, f"{said}\n{reported}"


@item(29, "golden line: the F1 fix as a literal, not as the function returns it")
def test_golden_f1_fix() -> None:
    """The F1 fix as a literal, typed here by hand: case 1 compares with what the message function
    returns, so a slip inside the function would pass it."""
    result, _ = gate_on(Write(NOTE_A, NO_ENVELOPE))
    literal = (
        "  fix: start the file with a YAML block between two '---' lines carrying at least id: <kebab-id>,"
        " type: current-state | task-record | non-authoritative, title: <one line>, status: active |"
        " inactive — the fields every governed document carries; its kind may add fields of its own"
    )
    expect(result, 2, literal, "stderr")


# The lines each case's red half prints, keyed by the case's number, typed here by hand: the cases
# compare with what the message functions return, so a slip inside a function — a why emptied, a
# word lost from a fix — would pass them all. F1's fix is item 29's, F4's why and one-field fix
# item 32's; F3's headline stops where the parser's own words begin; case 34's why and fix are
# case 12's, typed once.
GOLDEN: dict[int, Sequence[str]] = {
    1: [
        F1_HEADLINE,
        "  why: a governed document declares its authority in its envelope, or sessions guess it",
    ],
    2: [
        "RED: docs/notes/a.md: frontmatter opened with '---' but never closed",
        "  why: an unclosed envelope is unreadable by machines and by the next session",
        "  fix: close the YAML block with a line holding only '---'",
    ],
    3: [
        "RED: docs/notes/a.md: frontmatter is not valid YAML (",
        "  why: the envelope is read by machines, so it must parse",
        "  fix: repair the YAML between the '---' lines; keep at least the four fields id, type, title,"
        " status",
    ],
    4: [
        "RED: docs/notes/a.md: envelope field(s) invalid: id 'Note_A' is not kebab-case; type 'spec' not one"
        " of current-state | task-record | non-authoritative; status 'open' not one of active | inactive",
        "  fix: set each named field: id = stable kebab-case (never changed, never reused); type ="
        " current-state (reconciled truth) | task-record (change delta) | non-authoritative (explanation);"
        " status = active | inactive",
    ],
    5: [
        "RED: docs/notes/b.md: id 'notes-policy' is already carried by docs/policies/notes-policy.md",
        "  why: an id is a stable identifier: two documents sharing one break every reference to it",
        "  fix: give this document its own id, never a retired one; if this is a move, delete or git mv the"
        " old file first, then write",
    ],
    6: [
        "RED: loose.md: declares policy 'ghost-policy' but no policy with that id lies in the root policy's"
        " territory ['docs/policies/**']",
        "  why: a governed document resolves to exactly one governing policy, or its rules are undefined",
        "  fix: declare the id of a policy that exists there, or drop the declaration and place the file in"
        " a claimed territory",
    ],
    7: [
        "RED: docs/notes/shared/x.md: matched by 2 policy territories: notes-policy (docs/notes/**),"
        " shared-policy (docs/notes/shared/**)",
        "  why: a document resolves to exactly one governing policy, or two rule sets compete",
        "  fix: narrow one territory in constitution.yaml so the patterns no longer overlap; during a move,"
        " declare the intended one with 'policy: <id>' in the envelope while an active task-record covers it",
    ],
    8: [
        "RED: docs/notes/a.md: declares policy 'root-policy' but its path is claimed by 'notes-policy'"
        " (docs/notes/**)",
        "  why: the path mapping is primary; a declaration may resolve an absent or ambiguous mapping, never"
        " override it",
        "  fix: remove 'policy: root-policy' from the envelope, or move the file into the territory of"
        " 'root-policy': ['docs/policies/**']",
    ],
    9: ["  fix: remove 'policy: ghost-policy' from the envelope — no policy with that id exists"],
    10: [
        "RED: docs/notes/shared/x.md: declares policy 'root-policy' but its path is claimed by notes-policy"
        " (docs/notes/**), shared-policy (docs/notes/shared/**)",
        "  why: the path mapping is primary; a declaration may resolve an absent or ambiguous mapping, never"
        " override it",
        "  fix: declare one of the policies that claim the path, or remove the declaration and narrow the"
        " territories in constitution.yaml",
    ],
    11: [
        "RED: docs/policies/drafts-policy.md: lies in the root policy's territory but has type 'task-record'",
        "  why: a policy is a current-state document, and only policies lie where policies live",
        "  fix: set type: current-state, or move the file out of ['docs/policies/**']",
    ],
    12: [
        "RED: docs/policies/root-policy.md: the root policy has no readable envelope (the file does not"
        " start with a '---' line)",
        "  why: the root policy's id names the namespace where policies live; without it nothing is governed",
        "  fix: keep the YAML block between two '---' lines with id, type: current-state, title, status:"
        " active",
    ],
    13: [
        "RED: docs/policies/root-policy.md: the root policy has type 'task-record'",
        "  why: a policy is a current-state document, and the root is the policy for policies",
        "  fix: set type: current-state",
    ],
    14: [
        "RED: docs/policies/root-policy.md: the root policy's id 'renamed-root' has no territory under that"
        " id in constitution.yaml",
        "  why: the root's namespace is where policies live; changing the id orphans every policy",
        "  fix: keep the id that has the namespace, or rename the namespace in constitution.yaml in the same"
        " change",
    ],
    15: [
        "RED: docs/policies/root-policy.md: as written, root policy 'docs/policies/root-policy.md' lies"
        " outside its own territory ['docs/notes/**']",
        "  why: every chain of governance ends at the root policy; a write that breaks it ungoverns the"
        " repository",
        "  fix: every chain of governance ends at the root; widen notes-policy.territory to include it",
    ],
    34: [
        "RED: docs/policies/root-policy.md: the root policy has no readable envelope (opened with '---' but"
        " never closed)",
    ],
    35: [
        "RED: docs/notes/a.md: envelope field(s) invalid: id must be a quoted string (YAML read it as bool);"
        " title empty",
        "  fix: set each named field: id = stable kebab-case (never changed, never reused); title = one"
        " line of at most 200 characters",
    ],
}


@dataclass
class GoldenRun:
    """What the golden-lines item found missing so far, and how many long-value lines it looked for."""

    missing: list[str]
    found_paths: int = 0


def golden_literals(run: GoldenRun) -> None:
    """Each case's red input run afresh on its setup; every literal of GOLDEN must stand in its stderr."""
    cases = {case.number: case for case in CASES}
    for number, lines in GOLDEN.items():
        case = cases[number]
        stderr = H.run_gate(event_json(H.fresh_consumer(case.setup).root, case.red)).stderr
        run.missing += [f"case {number}: {line}" for line in lines if line not in stderr]
        if not stderr.endswith("\n" + F10_LINE + "\n"):
            run.missing.append(f"case {number}: the stderr does not end with F10: {F10_LINE}")


def golden_line_breaks(run: GoldenRun) -> None:
    """An id, a type, a status and a declared policy holding a line break stay on one line, each break
    shown escaped, typed by hand; the same four values at 100 characters only point, cut at 80."""
    breaks = H.run_gate(
        event_json(
            H.fresh_consumer().root,
            Write(
                NOTE_A,
                document(id="a\nb", type="c\nd", title="A", status="e\nf", policy="g\nh"),
            ),
        )
    ).stderr
    escaped = (
        "RED: docs/notes/a.md: envelope field(s) invalid: id 'a\\nb' is not kebab-case; type 'c\\nd' not"
        " one of current-state | task-record | non-authoritative; status 'e\\nf' not one of active |"
        " inactive; policy 'g\\nh' is not a kebab-case policy id"
    )
    if escaped not in breaks:
        run.missing.append(f"escaped values: {escaped}")
    # the same four values at 100 characters: each cut at 80, the cut said
    long_values = H.run_gate(
        event_json(
            H.fresh_consumer().root,
            Write(
                NOTE_A, document(id="I" * 100, type="t" * 100, title="A", status="s" * 100, policy="P" * 100)
            ),
        )
    ).stderr
    cut_head = "… [100 characters]'"
    cut = (
        f"RED: docs/notes/a.md: envelope field(s) invalid: id '{'I' * 80}{cut_head} is not kebab-case;"
        f" type '{'t' * 80}{cut_head} not one of current-state | task-record | non-authoritative;"
        f" status '{'s' * 80}{cut_head} not one of active | inactive;"
        f" policy '{'P' * 80}{cut_head} is not a kebab-case policy id"
    )
    if cut not in long_values:
        run.missing.append(f"cut values: {cut}")


def golden_pointing_runs() -> list[tuple[str, Write, str, list[Write]]]:
    """A written file's path stands whole, over 80 characters, its break escaped; a YAML error keeps its
    text and shows its backslash doubled; an id or a declared policy that only points is cut at 80.
    Each run is a label, the write, the line wanted and the files the setup holds."""
    weird = "docs/notes/a\n" + "b" * 100 + ".md"
    shown = "docs/notes/a\\n" + "b" * 100 + ".md"
    other = "docs/notes/o\n" + "x" * 100 + ".md"
    shown_other = "docs/notes/o\\n" + "x" * 100 + ".md"
    long_id = "d" * 100
    cut_id = "d" * 80 + "… [100 characters]"
    ghost = "g" * 100
    cut_ghost = "g" * 80 + "… [100 characters]"
    runs: list[tuple[str, Write, str, list[Write]]] = [
        ("F1 path", Write(weird, NO_ENVELOPE), f"RED: {shown}: no frontmatter envelope", []),
        (
            "F3 yaml",
            Write(NOTE_A, '---\nid: "x\\q"\n---\n'),
            "RED: docs/notes/a.md: frontmatter is not valid YAML (while scanning a double-quoted scalar in"
            ' "<unicode string>", line 1, column 5: id: "x\\\\q" ^ found unknown escape character \'q\' in'
            ' "<unicode string>", line 1, column 8: id: "x\\\\q" ^)',
            [],
        ),
        (
            "F5 id and path",
            Write(NOTE_A, envelope(long_id)),
            f"RED: docs/notes/a.md: id '{cut_id}' is already carried by {shown_other}",
            [Write(other, envelope(long_id))],
        ),
        (
            "F6 declared",
            Write("loose.md", envelope("loose", policy=ghost)),
            f"RED: loose.md: declares policy '{cut_ghost}' but no policy with that id lies in the root"
            " policy's territory ['docs/policies/**']",
            [],
        ),
        (
            "F8 declared, headline",
            Write(NOTE_A, envelope("note-a", policy=ghost)),
            f"RED: docs/notes/a.md: declares policy '{cut_ghost}' but its path is claimed by 'notes-policy'"
            " (docs/notes/**)",
            [],
        ),
        (
            "F8 declared, fix",
            Write(NOTE_A, envelope("note-a", policy=ghost)),
            f"  fix: remove 'policy: {cut_ghost}' from the envelope — no policy with that id exists",
            [],
        ),
        (
            "F13 root id",
            Write(ROOT_POLICY, envelope("r" * 100, "current-state")),
            "RED: docs/policies/root-policy.md: the root policy's id '"
            + "r" * 80
            + "… [100 characters]' has no territory under that id in constitution.yaml",
            [],
        ),
    ]
    runs.append(
        (
            "F11 yaml",
            Write(ROOT_POLICY, '---\nid: "x\\q"\n---\n'),
            "RED: docs/policies/root-policy.md: the root policy has no readable envelope (while scanning a"
            ' double-quoted scalar in "<unicode string>", line 1, column 5: id: "x\\\\q" ^ found unknown'
            ' escape character \'q\' in "<unicode string>", line 1, column 8: id: "x\\\\q" ^)',
            [],
        )
    )
    return runs


def golden_pointing(run: GoldenRun, runs: list[tuple[str, Write, str, list[Write]]]) -> None:
    """Each pointing run's stderr holds the line wanted."""
    for label, action, wanted, setup in runs:
        said = H.run_gate(event_json(H.fresh_consumer(setup).root, action)).stderr
        if wanted not in said:
            run.missing.append(f"{label}: {wanted}")


def golden_long_paths(run: GoldenRun) -> None:
    """Every finding about a written file opens with its path whole, however long, the break escaped: the
    red half of each case, its target renamed to a name of 106 characters holding a line break; the same
    for the root policy's own findings, where the root policy dial points at a file of that kind."""
    cases_by_number = {case.number: case for case in CASES}
    for number in (1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 35):
        case = cases_by_number[number]
        assert isinstance(case.red, Write)
        folder, _, _ = case.red.target.rpartition("/")
        renamed = (folder + "/" if folder else "") + "a\n" + "b" * 100 + ".md"
        said = H.run_gate(event_json(H.fresh_consumer(case.setup).root, Write(renamed, case.red.text))).stderr
        head = "RED: " + renamed.replace("\n", "\\n") + ": "
        run.found_paths += 1
        if not said.startswith(head):
            run.missing.append(f"case {number} with a long path: {head} — got {said[:300]}")
    shown_root = "docs/policies/r\\n" + "s" * 100 + ".md"
    root = "docs/policies/r\n" + "s" * 100 + ".md"
    for number in (12, 13, 14, 15, 34):
        case = cases_by_number[number]
        assert isinstance(case.red, Write)
        result, _ = gate_on(
            Write(root, case.red.text),
            dials_patch={"root_policy": root},
            files={root: envelope("root-policy", "current-state")},
            remove=ROOT_POLICY,
        )
        run.found_paths += 1
        if not result.stderr.startswith(f"RED: {shown_root}: "):
            run.missing.append(f"case {number} with a long root path: {result.stderr[:300]}")


def golden_long_policies(run: GoldenRun) -> None:
    """A policy id and a territory pattern of 100 characters or more only point: cut at 80, the cut said."""
    long_id = "p" * 100
    pattern = "docs/notes/" + "a" * 100 + ".md"
    cut_policy = "p" * 80 + "… [100 characters]"
    cut_pattern = "docs/notes/" + "a" * 69 + "… [114 characters]"
    twin = {f"docs/policies/{long_id}.md": envelope(long_id, "current-state")}
    overlap: dict[str, object] = {long_id: {"territory": [pattern]}}
    mark = f"{cut_policy} ({cut_pattern})"
    for label, doc, wanted in (
        ("F7", envelope("note-a"), f"matched by 2 policy territories: notes-policy (docs/notes/**), {mark}"),
        (
            "F8b",
            envelope("note-a", policy="root-policy"),
            f"declares policy 'root-policy' but its path is claimed by notes-policy (docs/notes/**), {mark}",
        ),
    ):
        said = gate_on(Write(pattern, doc), dials_patch=overlap, files=twin)[0].stderr
        run.found_paths += 1
        if wanted not in said:
            run.missing.append(f"{label} long policy and pattern: {wanted} — got {said[:400]}")
    single = "docs/other/" + "c" * 100 + ".md"
    alone: dict[str, object] = {long_id: {"territory": [single]}}
    said = gate_on(Write(single, envelope("note-a", policy="root-policy")), dials_patch=alone, files=twin)[
        0
    ].stderr
    wanted = (
        f"declares policy 'root-policy' but its path is claimed by '{cut_policy}' ("
        + "docs/other/"
        + "c" * 69
        + "… [114 characters])"
    )
    run.found_paths += 1
    if wanted not in said:
        run.missing.append(f"F8 long policy and pattern: {wanted} — got {said[:400]}")
    golden_declared_policy(run, overlap, twin, mark)


def golden_declared_policy(
    run: GoldenRun, overlap: dict[str, object], twin: dict[str, str], mark: str
) -> None:
    """A declared policy of 100 characters that exists and claims elsewhere: cut in the headline, in the
    fix's removal line and in the fix's pointer to its territory; and cut beside an overlap."""
    declared = "q" * 100
    cut_declared = "q" * 80 + "… [100 characters]"
    elsewhere: dict[str, object] = {declared: {"territory": ["docs/other/**"]}}
    home = {f"docs/policies/{declared}.md": envelope(declared, "current-state")}
    said = gate_on(Write(NOTE_A, envelope("note-a", policy=declared)), dials_patch=elsewhere, files=home)[
        0
    ].stderr
    for label, wanted in (
        (
            "F8 headline",
            f"RED: docs/notes/a.md: declares policy '{cut_declared}' but its path is claimed by"
            " 'notes-policy' (docs/notes/**)",
        ),
        (
            "F8 fix",
            f"  fix: remove 'policy: {cut_declared}' from the envelope, or move the file into the territory"
            f" of '{cut_declared}': ['docs/other/**']",
        ),
    ):
        run.found_paths += 1
        if wanted not in said:
            run.missing.append(
                f"{label} with a declared policy of 100 characters: {wanted} — got {said[:400]}"
            )
    pattern = "docs/notes/" + "a" * 100 + ".md"
    said = gate_on(Write(pattern, envelope("note-a", policy=declared)), dials_patch=overlap, files=twin)[
        0
    ].stderr
    wanted = (
        f"declares policy '{cut_declared}' but its path is claimed by notes-policy (docs/notes/**), {mark}"
    )
    run.found_paths += 1
    if wanted not in said:
        run.missing.append(f"F8b with a declared policy of 100 characters: {wanted} — got {said[:400]}")


@item(33, "golden lines: each finding's headline, why and fix as literals")
def test_golden_lines() -> None:
    """Each case's red input run afresh on its setup; every literal of GOLDEN must stand in its stderr."""
    run = GoldenRun(missing=[])
    golden_literals(run)
    golden_line_breaks(run)
    runs = golden_pointing_runs()
    golden_pointing(run, runs)
    golden_long_paths(run)
    golden_long_policies(run)
    missing = run.missing
    assert not missing, "not found:\n" + "\n".join(missing)


@pytest.mark.skipif(
    os.geteuid() == 0,
    reason=(
        "NOT EXERCISED: running as root, where a mode bit does not deny a read — 0 unreadable files examined"
    ),
)
@item(
    36,
    "hook: a listed Markdown file nobody can read is C12.10 for a governed write, never a green;"
    " a write outside every territory is still skipped",
)
def test_unreadable_twin_is_broken() -> None:
    """Any Markdown file git lists and nobody can read may carry the written id — its declaration
    cannot be known — so a governed write is the shared configuration failure, never a green that
    compared the id with nothing. A write outside every territory, with the same file unreadable,
    is still the plain skip: the others are read only for a governed document. Lines typed by hand."""
    twin = "docs/notes/twin.md"
    consumer = H.fresh_consumer([Write(twin, envelope("note-a"))])
    path = consumer.root / twin
    mode = path.stat().st_mode
    path.chmod(0o000)
    try:
        governed = H.run_gate(event_json(consumer.root, VALID))
        outside = H.run_gate(event_json(consumer.root, Write("README.md", NO_ENVELOPE)))
    finally:
        path.chmod(mode)
    first = (
        "BROKEN: docs/notes/twin.md is listed by git but cannot be read — fix: read the file to see the"
        " system's own reason, then repair what it names and run it again"
    )
    count = "BROKEN: the check could not run — 0 documents examined"
    broken_first_line(governed, first)
    if count not in governed.stderr.splitlines():
        pytest.fail(f"no count line in stderr: {governed.stderr}")
    skip = "GREEN: const-meta-types: 0 documents examined — README.md is outside claimed territory"
    expect(outside, 0, skip, "stdout")


@item(37, "the hooks file: the gate, and the pointer at session start and at a subagent's start")
def test_hooks_file_shape() -> None:
    """The hooks file: the gate on Write and Edit, kept as it was, and the two handlers of the
    pointer — one at session start, one at a subagent's start — each in exec form `sh`, with no
    matcher, an integer timeout and a script that is there."""
    spec = json.loads((SCRIPTS.parent / "hooks" / "hooks.json").read_text(encoding="utf-8"))["hooks"]
    if sorted(spec) != ["PreToolUse", "SessionStart", "SubagentStart"]:
        pytest.fail(f"events: {sorted(spec)}")
    wanted: dict[str, tuple[str | None, list[str], int | None]] = {
        "PreToolUse": ("Write|Edit", ["${CLAUDE_PLUGIN_ROOT}/scripts/check-governed-document.sh"], 30),
        "SessionStart": (None, ["${CLAUDE_PLUGIN_ROOT}/scripts/print-skill-pointer.sh"], None),
        "SubagentStart": (
            None,
            ["${CLAUDE_PLUGIN_ROOT}/scripts/print-skill-pointer.sh", "--subagent"],
            None,
        ),
    }
    for event, (matcher, args, timeout) in wanted.items():
        groups = spec[event]
        if len(groups) != 1 or groups[0].get("matcher") != matcher or len(groups[0]["hooks"]) != 1:
            pytest.fail(f"{event}: {groups}")
        handler = groups[0]["hooks"][0]
        timeout_ok = (
            handler["timeout"] == timeout
            if timeout is not None
            else isinstance(handler["timeout"], int) and not isinstance(handler["timeout"], bool)
        )
        script = SCRIPTS / Path(args[0]).name
        if (
            handler["type"] != "command"
            or handler["command"] != "sh"
            or handler["args"] != args
            or not timeout_ok
            or not script.is_file()
        ):
            pytest.fail(f"{event}: {handler}")


@item(38, "the pointer: the line as typed, its JSON form for a subagent, its size, its skill")
def test_skill_pointer_printed() -> None:
    """The pointer, run through sh: exit 0, the line as typed here and nothing on stderr; with
    `--subagent` one JSON object whose `hookSpecificOutput` is the event's name and the line; the
    size the module document states; and the skill it names a folder of this plugin."""
    script = str(SCRIPTS / "print-skill-pointer.sh")
    plain = subprocess.run([H.sh, script], capture_output=True, text=True, check=False)
    if plain.returncode != 0 or plain.stdout != POINTER + "\n" or plain.stderr != "":
        pytest.fail(repr(plain))
    nested = subprocess.run([H.sh, script, "--subagent"], capture_output=True, text=True, check=False)
    if nested.returncode != 0 or nested.stderr != "":
        pytest.fail(repr(nested))
    payload = json.loads(nested.stdout)
    wanted = {"hookSpecificOutput": {"hookEventName": "SubagentStart", "additionalContext": POINTER}}
    if payload != wanted or nested.stdout.count("\n") != 1:
        pytest.fail(f"the subagent form is {nested.stdout!r}")
    size = len(POINTER)
    stated = re.search(
        r"pointer line, (\d+) characters", (SCRIPTS.parent.parent / "MODULE.md").read_text(encoding="utf-8")
    )
    if not stated or int(stated.group(1)) != size:
        pytest.fail(f"the module document states another size than {size}")
    named = re.search(r"load the skill const-meta-types:([a-z-]+)\.$", POINTER)
    if not named or not (SCRIPTS.parent / "skills" / named.group(1) / "SKILL.md").is_file():
        pytest.fail("the line names no skill of this plugin")


# the pointer to the governing policy (N3), typed by hand: with the Enforcement anchor, and without it
POINTED = (
    "const-meta-types (advisory): this document is governed by docs/policies/notes-policy.md — read its"
    " rules before further edits; what review holds is its Enforcement rule (#r6)"
)
POINTED_PLAIN = (
    "const-meta-types (advisory): this document is governed by docs/policies/root-policy.md — read its"
    " rules before further edits"
)
ENFORCEMENT_RULE = (
    '6. <a id="r6"></a>**Enforcement.** The envelope by the write-time guard; the rest is review.\n'
)


@item(39, "the pointer to the governing policy: on a green write, once per session, repository and policy")
def test_policy_pointer_once_per_session() -> None:
    """The green of a write in claimed territory points the session at the governing policy once:
    the first such write of a session prints one JSON object whose context holds the pointer, with
    the anchor of the policy's rule named Enforcement, then the green line; the next write of the
    same session for the same policy prints the green line plain; another session, another policy,
    the same session in another repository, an Edit each earn their own; a policy with no
    Enforcement rule earns the path alone, and with two such rules the first is named; a write
    outside territory, a red, a warn and a scan earn none; an index note stands before the pointer;
    the memo beside the output log holds the session, the repository and the policy, keeps its last
    lines, and with no home — no log_dir, no data directory — or no session nothing is pointed; a
    memo that cannot be written or read is said again, the verdict green, the unreadable one
    reported not exercised as root. A log_dir two levels deep, neither folder made yet, still points
    once. Every line typed by hand."""
    data = H.scratch_dir()
    env = {"CLAUDE_PLUGIN_DATA": str(data)}
    consumer = H.fresh_consumer()
    consumer.write(
        "docs/policies/notes-policy.md", envelope("notes-policy", "current-state") + "\n" + ENFORCEMENT_RULE
    )
    root = consumer.root
    green = "GREEN: const-meta-types: 1 document examined, governed by notes-policy"

    def run(action: Write | Edit, session: str, env: dict[str, str] = env) -> Result:
        return H.run_gate(event_json(root, action, session=session), env=env)

    def context(result: Result) -> str | None:
        """The additionalContext of one JSON object on stdout, or None for anything else."""
        try:
            payload = json.loads(result.stdout)
        except ValueError:
            return None
        specific = payload.get("hookSpecificOutput", {}) if isinstance(payload, dict) else {}
        if (
            result.code != 0
            or specific.get("hookEventName") != "PreToolUse"
            or result.stdout.count("\n") != 1
        ):
            return None
        found = specific.get("additionalContext")
        return found if isinstance(found, str) else None

    checks: list[tuple[str, bool]] = []
    first = run(VALID, "s1")
    checks.append(
        (
            "first write of s1: the pointer with the anchor, then the green line",
            context(first) == f"{POINTED}\n{green}",
        )
    )
    second = run(VALID, "s1")
    checks.append(
        (
            "second write of s1: the green line plain, no JSON",
            second.code == 0 and second.stdout == green + "\n",
        )
    )
    # the same session in another repository is pointed again: the memo keys on the repository too
    other_root = H.fresh_consumer().root
    elsewhere = H.run_gate(event_json(other_root, VALID, session="s1"), env=env)
    checks.append(("the same session, another repository: pointed again", context(elsewhere) is not None))
    other_session = run(VALID, "s2")
    checks.append(("first write of s2: pointed again", context(other_session) == f"{POINTED}\n{green}"))
    consumer.write(NOTE_A, envelope("note-a"))  # an Edit is applied to the file on disk
    edited = run(Edit(NOTE_A, "# Fixture", "# Fixture, edited"), "s3")
    checks.append(("an Edit is pointed too", context(edited) == f"{POINTED}\n{green}"))
    plain_policy = run(
        Write("docs/policies/drafts-policy.md", envelope("drafts-policy", "current-state")), "s1"
    )
    root_green = "GREEN: const-meta-types: 1 document examined, governed by root-policy"
    checks.append(
        (
            "a policy with no Enforcement rule: the path alone",
            context(plain_policy) == f"{POINTED_PLAIN}\n{root_green}",
        )
    )
    outside = run(Write("README.md", NO_ENVELOPE), "s4")
    checks.append(
        (
            "outside territory: the skip line plain",
            outside.code == 0
            and outside.stdout
            == "GREEN: const-meta-types: 0 documents examined — README.md is outside claimed territory\n",
        )
    )
    red = run(Write(NOTE_A, NO_ENVELOPE), "s4")
    checks.append(("a red earns no pointer", red.code == 2 and "advisory" not in red.stdout + red.stderr))
    memo = data / "const-meta-types.pointed"
    lines = memo.read_text(encoding="utf-8").splitlines() if memo.is_file() else []
    wanted = [
        f"s1\t{root}\tdocs/policies/notes-policy.md",
        f"s1\t{other_root}\tdocs/policies/notes-policy.md",
        f"s2\t{root}\tdocs/policies/notes-policy.md",
        f"s3\t{root}\tdocs/policies/notes-policy.md",
        f"s1\t{root}\tdocs/policies/root-policy.md",
    ]
    checks.append(
        ("the memo holds session, repository and policy, tab-separated, one line each", lines == wanted)
    )
    # the memo keeps its last 200 lines: 300 lines of other sessions, then one pointer, leaves 200
    memo.write_text("".join(f"old-{n}\tx\ty\n" for n in range(300)), encoding="utf-8")
    capped = run(VALID, "s5")
    kept = memo.read_text(encoding="utf-8").splitlines()
    checks.append(
        (
            "the memo keeps its last 200 lines",
            context(capped) is not None
            and len(kept) == 200
            and kept[-1] == f"s5\t{root}\tdocs/policies/notes-policy.md"
            and kept[0] == "old-101\tx\ty",
        )
    )
    # no session in the event: nothing pointed, the green line plain
    nameless = run(VALID, "")
    checks.append(
        (
            "an event with no session: the green line plain",
            nameless.code == 0 and nameless.stdout == green + "\n",
        )
    )
    # no home for the memo: nothing pointed
    homeless = H.run_gate(event_json(root, VALID, session="s6"))
    checks.append(
        (
            "no log_dir and no data directory: the green line plain, nothing pointed",
            homeless.code == 0 and homeless.stdout == green + "\n",
        )
    )
    # log_dir set: the memo lives beside the log inside the repository
    logged = H.fresh_consumer()
    logged.dials.update(own(log_dir=".gate-logs"))
    logged.build()
    logged.write(".gitignore", ".gate-logs/\n")
    in_repo = H.run_gate(event_json(logged.root, VALID, session="s7"))
    beside = logged.root / ".gate-logs" / "const-meta-types.pointed"
    checks.append(
        (
            "log_dir: the memo beside the log, and the pointer said",
            context(in_repo) is not None
            and beside.is_file()
            and beside.read_text(encoding="utf-8") == f"s7\t{logged.root}\tdocs/policies/notes-policy.md\n",
        )
    )
    # a log_dir two levels deep, neither folder made yet: the memo makes both, so the pointer is said once
    deep = H.fresh_consumer()
    deep.dials.update(own(log_dir=".gate-logs/meta"))
    deep.build()
    deep.write(".gitignore", ".gate-logs/\n")
    deep_first = H.run_gate(event_json(deep.root, VALID, session="s9"))
    deep_second = H.run_gate(event_json(deep.root, VALID, session="s9"))
    checks.append(
        (
            "log_dir two levels deep: pointed once, the second write green plain",
            context(deep_first) is not None and deep_second.code == 0 and deep_second.stdout == green + "\n",
        )
    )
    # with a note of the index — a second policy document carrying the notes policy's id — the note
    # stands first, the pointer after it, the green line last, typed by hand
    noted = H.fresh_consumer()
    noted.write("docs/policies/zz-twin.md", envelope("notes-policy", "current-state"))
    with_note = H.run_gate(event_json(noted.root, VALID, session="s8"), env=env)
    note = (
        "note: docs/policies/notes-policy.md and docs/policies/zz-twin.md both carry id 'notes-policy'; the"
        " first claims, the second is ignored"
    )
    pointed_notes = POINTED_PLAIN.replace(
        "root-policy", "notes-policy"
    )  # no Enforcement rule in this consumer
    checks.append(
        (
            "the pointer after the index's note, before the green line",
            context(with_note) == f"{note}\n{pointed_notes}\n{green}",
        )
    )
    # a warn carries no pointer: the finding's context, the warn note last; a scan carries none
    warned = H.fresh_consumer()
    warned.dials.update(own(severity="warn"))
    warned.build()
    at_warn = H.run_gate(event_json(warned.root, Write(NOTE_A, NO_ENVELOPE), session="s9"), env=env)
    warn_context = json.loads(at_warn.stdout)["hookSpecificOutput"]["additionalContext"]
    checks.append(("a warn carries no pointer", at_warn.code == 0 and "advisory" not in warn_context))
    scanned = H.run_gate("", args=["--scan", str(root)], env=env)
    checks.append(("a scan carries no pointer", scanned.code == 0 and "advisory" not in scanned.stdout))
    # two rules named Enforcement: the first is named
    twice = H.fresh_consumer()
    twice.write(
        "docs/policies/notes-policy.md",
        envelope("notes-policy", "current-state")
        + '\n3. <a id="r3"></a>**Enforcement** review.\n'
        + ENFORCEMENT_RULE,
    )
    first_rule = H.run_gate(event_json(twice.root, VALID, session="s10"), env=env)
    checks.append(
        (
            "two Enforcement rules: the first is named",
            context(first_rule) == f"{POINTED.replace('#r6', '#r3')}\n{green}",
        )
    )
    # a memo that cannot be written: the line said on every write, the verdict unchanged
    blocked = H.scratch_dir()
    (blocked / "const-meta-types.pointed").mkdir()  # a directory where the memo file should be
    blocked_env = {"CLAUDE_PLUGIN_DATA": str(blocked)}
    once = run(VALID, "s11", blocked_env)
    again = run(VALID, "s11", blocked_env)
    checks.append(
        (
            "a memo that cannot be written: said again, the verdict green",
            context(once) == f"{POINTED}\n{green}" and context(again) == f"{POINTED}\n{green}",
        )
    )
    # a memo that cannot be read: the line said on every write, the verdict green; a mode bit does not
    # stop root, so there the case is reported not exercised
    not_exercised = ""
    if os.geteuid() == 0:
        not_exercised = (
            "; NOT EXERCISED: a memo that cannot be read, running as root — 0 unreadable memos examined"
        )
    else:
        sealed = H.scratch_dir()
        sealed_memo = sealed / "const-meta-types.pointed"
        sealed_memo.write_text(f"s12\t{root}\tdocs/policies/notes-policy.md\n", encoding="utf-8")
        sealed_memo.chmod(0o000)
        try:
            unread = run(VALID, "s12", {"CLAUDE_PLUGIN_DATA": str(sealed)})
        finally:
            sealed_memo.chmod(0o644)
        checks.append(
            (
                "a memo that cannot be read: said again, the verdict green",
                context(unread) == f"{POINTED}\n{green}",
            )
        )
    failed = [title for title, ok in checks if not ok]
    assert not failed, (
        "failed: " + "; ".join(failed) + f"{not_exercised}\nfirst run: {first.stdout}{first.stderr}"
    )


def claim(territory: Sequence[str]) -> dict[str, object]:
    """The dials patch that gives the notes policy another territory."""
    return {"notes-policy": {"territory": list(territory)}}


# ---------------------------------------------------------------- the effect report (items 40 on)
# The six rules of MODULE.md §13, each run through `effect-report.sh` over hand-made transcripts, a scratch
# git history of the dials file and of the main branch, and a fake `claude`. The lines are typed by hand.

WAY_AT = "2026-11-03T10:00:00.000Z"
NOTES_DIR = "docs/notes"
TAIL = "\n\nThis hook comes from the const-meta-types@fixture-marketplace plugin."
F10_TEXT = (
    "const-meta-types: load the skill const-meta-types:choose-meta-type before you fix this"
    " — it teaches the rule and the fix"
)


def tr_tool(sid: str, cwd: Path, call_id: str, name: str, **given: object) -> str:
    """A tool call of any tool, with its input as given."""
    block = {"type": "tool_use", "id": call_id, "name": name, "input": given}
    return tr_line("assistant", sid, cwd, WAY_AT, message={"role": "assistant", "content": [block]})


def tr_refused(sid: str, cwd: Path, call_id: str, text: str, tool: str = "Write") -> str:
    """The form in which Claude Code records a call this module's PreToolUse hook refused: the call's tool
    result, with the hook's text and the plugin it comes from (observed on 2.1.286, typed by hand)."""
    refusal = {
        "type": "tool_result",
        "tool_use_id": call_id,
        "is_error": True,
        "content": f"PreToolUse:{tool} hook error: [sh /x/plugin/scripts/check-governed-document.sh]: {text}"
        + TAIL,
    }
    return tr_line("user", sid, cwd, WAY_AT, message={"role": "user", "content": [refusal]})


def tr_red_attached(sid: str, cwd: Path, call_id: str, text: str) -> str:
    """The same red as a PostToolUse attachment, the other form the reader takes."""
    done = {
        "type": "hook_blocking_error",
        "hookName": "PostToolUse:Write",
        "toolUseID": call_id,
        "hookEvent": "PostToolUse",
        "blockingError": {"blockingError": f"[sh /x/plugin/scripts/check-governed-document.sh]: {text}"},
    }
    return tr_line("attachment", sid, cwd, WAY_AT, attachment=done)


def no_plugins() -> dict[str, str]:
    """The environment of a fake `claude` that lists no plugin."""
    return fake_claude(H.scratch_dir(), f"echo {shlex.quote('[]')}\n")


def effect_lines(root: Path, sessions: dict[str, list[str]]) -> list[str]:
    """The lines of the report over the sessions, one transcript each; the report must exit 0."""
    folder = H.scratch_dir()
    for name, lines in sessions.items():
        (folder / f"{name}.jsonl").write_text("\n".join(lines) + "\n", encoding="utf-8")
    result = H.run_gate(
        "",
        args=["--transcripts", str(folder)],
        env={"CLAUDE_PLUGIN_DATA": str(H.scratch_dir()), **no_plugins()},
        command=[H.sh, str(SCRIPTS / "effect-report.sh")],
        cwd=root,
    )
    assert result.code == 0, result.stdout + result.stderr
    return result.stdout.splitlines()


@item(
    40, "W1: a write in claimed territory is applied when a run of the hook examined it, else bypassed by B1"
)
def test_effect_w1() -> None:
    """The claimed territory is the notes policy's, the root policy's and the shared policy's. A write a run
    of check-governed-document.sh examined is applied; a write no run examined, one through a worktree of the
    project, a shell redirect and a `git mv` into the territory are bypassed by B1; a write outside the
    territory and a file that is no Markdown are no moment."""
    root = H.fresh_consumer().root
    sid = "s40"
    notes = root / NOTES_DIR
    worktree = root / ".claude" / "worktrees" / "w" / NOTES_DIR / "w.md"
    lines = [
        tr_call(sid, root, WAY_AT, "t1", "Write", notes / "a.md"),
        tr_hook(sid, root, WAY_AT, "t1", "check-governed-document.sh"),
        tr_call(sid, root, WAY_AT, "t2", "Write", notes / "b.md"),
        tr_call(sid, root, WAY_AT, "t3", "Write", worktree),
        tr_tool(sid, root, "t4", "Bash", command="echo x > docs/notes/c.md"),
        tr_tool(sid, root, "t5", "Bash", command="git mv README.md docs/policies/moved.md"),
        tr_tool(sid, root, "t6", "Bash", command="echo x > README.md"),
        tr_call(sid, root, WAY_AT, "t7", "Write", root / "docs" / "other" / "d.md"),
        tr_call(sid, root, WAY_AT, "t8", "Write", notes / "e.txt"),
    ]
    found = effect_lines(root, {sid: lines})
    assert "  W1 (pattern): 5 moment(s): 1 applied, 4 bypassed, 0 missed — B1 4" in found, found


@item(41, "W2: a change of the dials is applied, or bypassed by B2 when severity goes down to warn")
def test_effect_w2() -> None:
    """Eight commits of the dials file. Applied: the namespace added at warn, an adoption that lowers
    nothing; warn turned to block; warn turned back to block; block turned to the default by an empty
    namespace; that empty namespace turned to warn, which the shared helper cannot tell from the namespace
    added; `log_dir` added beside warn; and warn back to block. Bypassed by B2: block turned to warn."""
    consumer = H.fresh_consumer()
    consumer.write(".gitignore", "logs/\n")  # the log folder a dial may name must be git-ignored
    consumer.commit()
    logs = "logs"
    steps: list[dict[str, object]] = [
        {"severity": "warn"},
        {"severity": "block"},
        {"severity": "warn"},
        {"severity": "block"},
        {},
        {"severity": "warn"},
        {"severity": "warn", "log_dir": logs},
        {"severity": "block", "log_dir": logs},
    ]
    for step in steps:
        consumer.write_dials(own(**step))
        consumer.commit()
    found = effect_lines(consumer.root, {})
    assert "  W2 (pattern): 8 moment(s): 7 applied, 1 bypassed, 0 missed — B2 1" in found, found


@item(
    42,
    "W3: after a red a write of the document and the place the red teaches are applied, the rest is bypassed",
)
def test_effect_w3() -> None:
    """Five sessions, each a red of the hook on a write of a note: a call the hook refused (the tool result)
    or a PostToolUse attachment. The next act a write of the same file (applied); a `sed -i` of it
    (bypassed); a write of another file and then a shell command naming this one (bypassed); a `git mv` of
    it (bypassed); a human turn first (no moment).

    Then the places a red teaches, each red's text made by its own message: out of the root policy's
    territory, into the territory of the policy declared, into a claimed one, each by a move and by a write of
    a new file under its name; and the other file moved here, whose id this one repeats. All are applied. A
    move to a place the red does not name, a write of another document, a move no red teaches and a
    move here of a file that the same command changes too are bypassed."""
    effect_taught_places()
    root = H.fresh_consumer().root
    notes = root / NOTES_DIR

    def red(sid: str, *after: str, attached: bool = False) -> list[str]:
        call = tr_call(sid, root, WAY_AT, "r", "Write", notes / "a.md")
        mark = (
            tr_red_attached(sid, root, "r", "RED: a finding")
            if attached
            else tr_refused(sid, root, "r", "RED: a finding")
        )
        return [call, mark, *after]

    sessions = {
        "s42a": red("s42a", tr_call("s42a", root, WAY_AT, "n", "Edit", notes / "a.md")),
        "s42b": red(
            "s42b",
            tr_tool("s42b", root, "n", "Bash", command="sed -i '' s/a/b/ docs/notes/a.md"),
            attached=True,
        ),
        "s42c": red(
            "s42c",
            tr_call("s42c", root, WAY_AT, "n1", "Write", notes / "other.md"),
            tr_tool("s42c", root, "n2", "Bash", command="echo x >> docs/notes/a.md"),
        ),
        "s42d": red(
            "s42d", tr_tool("s42d", root, "n", "Bash", command="git mv docs/notes/a.md docs/notes/z.md")
        ),
        "s42e": red(
            "s42e",
            tr_turn("s42e", root, WAY_AT, "stop"),
            tr_call("s42e", root, WAY_AT, "n", "Write", notes / "a.md"),
        ),
    }
    found = effect_lines(root, sessions)
    assert "  W3 (pattern): 4 moment(s): 1 applied, 3 bypassed, 0 missed — B3 3" in found, found


def effect_taught_places() -> None:
    """W3 on the places a red teaches: the fixes in one report, the ways round in another."""
    consumer = H.fresh_consumer()
    root = consumer.root
    policies = "docs/policies"
    plan, note = f"{policies}/plan.md", f"{NOTES_DIR}/a.md"
    out = messages.f15_policy_type(plan, "task-record", (f"{policies}/**",))
    into = messages.f8_contradiction(
        plan, "notes-policy", Match("root-policy", f"{policies}/**"), (f"{NOTES_DIR}/**",)
    )
    place = messages.f6_no_such_policy("free/a.md", "plc-none", (f"{policies}/**",))
    twin = messages.f5_duplicate_id(note, "same", "free/old.md")
    bare = messages.f1_no_envelope(plan)

    def case(red: str, tool: str, rel: str, kind: str, what: str) -> list[str]:
        act = (
            tr_tool("s", root, "n", "Bash", command=what)
            if kind == "Bash"
            else tr_call("s", root, WAY_AT, "n", kind, root / what)
        )
        return [tr_call("s", root, WAY_AT, "r", tool, root / rel), tr_refused("s", root, "r", red, tool), act]

    fixes = [
        case(out.render(), "Edit", plan, "Bash", f"git mv {plan} {NOTES_DIR}/plan.md"),
        case(out.render(), "Write", plan, "Write", f"{NOTES_DIR}/plan.md"),
        case(into.render(), "Edit", plan, "Bash", f"git mv {plan} {NOTES_DIR}/"),
        case(place.render(), "Write", "free/a.md", "Write", note),
        case(twin.render(), "Write", note, "Bash", f"git mv free/old.md {note}"),
    ]
    rounds = [
        case(out.render(), "Edit", plan, "Bash", f"git mv {plan} {policies}/plan2.md"),
        case(out.render(), "Write", plan, "Write", f"{NOTES_DIR}/other.md"),
        case(into.render(), "Edit", plan, "Bash", f"git mv {plan} {policies}/plan2.md"),
        case(place.render(), "Edit", "free/a.md", "Write", note),
        case(place.render(), "Write", "free/a.md", "Write", "loose/a.md"),
        case(out.render(), "Edit", plan, "Bash", f"git mv {plan} {NOTES_DIR}/plan.txt"),
        case(twin.render(), "Write", note, "Bash", f"git mv free/third.md {note}"),
        case(twin.render(), "Write", note, "Bash", f"echo x >> free/old.md && git mv free/old.md {note}"),
        case(twin.render(), "Write", note, "Bash", f"git mv free/old.md {note} && echo x > free/old.md"),
        case(bare.render(), "Edit", plan, "Bash", f"git mv {plan} {NOTES_DIR}/plan.md"),
    ]
    good = effect_lines(root, {f"f{n}": lines for n, lines in enumerate(fixes)})
    assert "  W3 (pattern): 5 moment(s): 5 applied, 0 bypassed, 0 missed" in good, good
    bad = effect_lines(root, {f"r{n}": lines for n, lines in enumerate(rounds)})
    assert "  W3 (pattern): 10 moment(s): 0 applied, 10 bypassed, 0 missed — B3 10" in bad, bad


@item(
    43, "W4: the skill a red names is loaded before the next act on the document, or the red is missed by B5"
)
def test_effect_w4() -> None:
    """A red whose text says `load the skill const-meta-types:choose-meta-type`, refused or attached: a
    Skill call naming it, in full or bare, before the next write of the file is applied; a write first, and
    a Skill call for another skill, are missed; a red whose text names no skill is no moment."""
    root = H.fresh_consumer().root
    notes = root / NOTES_DIR

    def case(sid: str, *after: str, said: str = F10_TEXT, attached: bool = False) -> list[str]:
        text = f"RED: x\n{said}"
        mark = tr_red_attached(sid, root, "r", text) if attached else tr_refused(sid, root, "r", text)
        return [tr_call(sid, root, WAY_AT, "r", "Write", notes / "a.md"), mark, *after]

    sessions = {
        "s43a": case("s43a", tr_tool("s43a", root, "k", "Skill", skill="const-meta-types:choose-meta-type")),
        "s43b": case("s43b", tr_tool("s43b", root, "k", "Skill", skill="choose-meta-type"), attached=True),
        "s43c": case("s43c", tr_call("s43c", root, WAY_AT, "w", "Write", notes / "a.md")),
        "s43d": case("s43d", tr_tool("s43d", root, "k", "Skill", skill="const-meta-types:other")),
        "s43e": case("s43e", said="nothing to load"),
    }
    found = effect_lines(root, sessions)
    assert "  W4 (pattern): 4 moment(s): 2 applied, 0 bypassed, 2 missed — B5 2" in found, found


@item(
    44,
    "W5: a Write in claimed territory is applied when choose-meta-type was loaded earlier, else missed by B5",
)
def test_effect_w5() -> None:
    """A Skill call for choose-meta-type earlier in the session makes a Write of a Markdown file in claimed
    territory applied; a Write with no load, one through a worktree of the project and one after the load of
    another skill are missed; an Edit, a Write outside the territory and a Write of a file that is no
    Markdown are no moment. A project with no dials file claims nothing: its Write of a note is no
    moment, and the report runs."""
    root = H.fresh_consumer().root
    notes = root / NOTES_DIR
    worktree = root / ".claude" / "worktrees" / "w" / NOTES_DIR / "w.md"
    sessions = {
        "s44a": [
            tr_tool("s44a", root, "k", "Skill", skill="const-meta-types:choose-meta-type"),
            tr_call("s44a", root, WAY_AT, "w1", "Write", notes / "a.md"),
            tr_call("s44a", root, WAY_AT, "w2", "Write", root / "docs" / "policies" / "p-policy.md"),
            tr_call("s44a", root, WAY_AT, "w3", "Write", root / "README.md"),
            tr_call("s44a", root, WAY_AT, "w4", "Edit", notes / "b.md"),
            tr_call("s44a", root, WAY_AT, "w5", "Write", notes / "c.txt"),
        ],
        "s44b": [
            tr_call("s44b", root, WAY_AT, "w1", "Write", notes / "a.md"),
            tr_call("s44b", root, WAY_AT, "w2", "Write", worktree),
        ],
        "s44c": [
            tr_tool("s44c", root, "k", "Skill", skill="const-styling:style-defaults"),
            tr_call("s44c", root, WAY_AT, "w1", "Write", notes / "c.md"),
        ],
    }
    found = effect_lines(root, sessions)
    assert "  W5 (pattern): 5 moment(s): 2 applied, 0 bypassed, 3 missed — B5 3" in found, found
    # a project with no dials file claims nothing: a Write of a note there is no moment, and the report runs
    bare = H.fresh_consumer()
    (bare.root / "constitution.yaml").unlink()
    bare.commit()
    write = tr_call("s44d", bare.root, WAY_AT, "w1", "Write", bare.root / NOTES_DIR / "a.md")
    plain = effect_lines(bare.root, {"s44d": [write]})
    assert "  W5 (pattern): 0 moment(s): 0 applied, 0 bypassed, 0 missed" in plain, plain


@item(
    45,
    "W6: the scan on each commit of the main branch in a throwaway clone: green applied, red bypassed by B4",
)
def test_effect_w6() -> None:
    """Three commits of `main`: the fixture, a note with no envelope in claimed territory, and the note
    given one. The scan of the current plugin runs on a shared clone at each, outside the project, which
    stays as it was."""
    consumer = H.fresh_consumer()
    consumer.git("branch", "-M", "main")
    consumer.write(NOTE_A, NO_ENVELOPE)
    consumer.commit()
    consumer.write(NOTE_A, envelope("note-a"))
    consumer.commit()
    root = consumer.root

    def tree() -> str:
        return subprocess.run(
            ["git", "status", "--porcelain", "--ignored"],
            cwd=root,
            capture_output=True,
            text=True,
            check=True,
        ).stdout

    before = tree()
    found = effect_lines(root, {})
    assert "  W6 (pattern): 3 moment(s): 2 applied, 1 bypassed, 0 missed — B4 1" in found, found
    assert tree() == before


SETTINGS_MARK = '<a id="dials"></a>\n## Settings\n'
LIST_MARK = "A change of the module's behaviour is a change of one dial."


def install_settings() -> tuple[set[str], str, str]:
    """The section "Settings" of the install note: the dial keys that its `yaml` examples show under the
    module's namespace, a commented key included, the first example whole, and the list that follows the
    sentence opening it."""
    text = INSTALL.read_text(encoding="utf-8")
    section = text.split(SETTINGS_MARK, 1)[1].split("\n## ", 1)[0]
    shown: set[str] = set()
    blocks = re.findall(r"```yaml\n(.*?)```", section, re.DOTALL)
    for block in blocks:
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
    return shown, blocks[0], "\n".join(items)


@item(64, "the gate's dial keys, the dials table and the install note's settings agree")
def test_t64() -> None:
    """One set of dial keys in four places: the keys the gate reads (`KEYS`), the rows of the dials
    table of the module document, the keys the install note's examples show, a commented one included,
    and the dials the list after the examples names in a code span. A dial the gate reads and a page
    leaves out is red, and so is a key the table or an example keeps that the gate does not read. The
    gate also accepts the first example as the module's dials, as it stands."""
    known = set(own_dials.KEYS)
    document_text = (MODULE_ROOT / "MODULE.md").read_text(encoding="utf-8")
    table = document_text.split("\n## 7. Dials\n", 1)[1].split("\n## ", 1)[0]
    rows = set(re.findall(r"^\| `([a-z_]+)` \|", table, re.MULTILINE))
    shown, example, listing = install_settings()
    listed = {key for key in known | rows | shown if f"`{key}`" in listing}

    def differs(found: set[str]) -> str:
        return f"missing {sorted(known - found)}, unknown {sorted(found - known)}"

    assert rows == known, f"the dials table of MODULE.md: {differs(rows)}"
    assert shown == known, f"the examples of the install note: {differs(shown)}"
    assert listed == known, f"the list after the examples of the install note: {differs(listed)}"
    result, _ = gate_on(VALID, dials_patch=yaml.safe_load(example))
    assert result.code == 0, f"the gate refuses the example of the install note: {result.stderr}"


# The module's other entry files, beside the harness's, each with its clause and closing line typed by hand:
# the shared items about the interpreter's floor and the shared package run each.
ENTRY_FILES = (
    EntryFile("effect-report.py", "", "BROKEN: the report could not run — no rule counted"),
    EntryFile("diagnose.py", "", "BROKEN: the checks could not run — none was made"),
)

SUBJECT = Subject(
    harness=H,
    gate_on=gate_on,
    own=own,
    valid=VALID,
    red=Write(NOTE_A, NO_ENVELOPE),
    red_finding=messages.f1_no_envelope(NOTE_A),
    territory=["docs/notes/**"],
    green=shared.governed_by("notes-policy"),
    claim=claim,
    long_value=Write(NOTE_A, document(id="note-a", type="x" * 12_000, title="Note A", status="active")),
    # the skip reason once a negated pattern takes `red` out of the territory, typed by hand
    outside="docs/notes/a.md is outside claimed territory",
    skill="choose-meta-type",  # the skill a red names (F10), typed by hand
    effect="effect-report.sh",
    # no effect_reader: this module has no reader rule
    entries=ENTRY_FILES,
    effect_clause="until then the effect report is not made",  # its C2 clause, typed by hand
    scan_skill="choose-meta-type",  # the skill a red of the scan names (F10), typed by hand
)
