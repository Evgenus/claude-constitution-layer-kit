"""Fixtures of const-decision-records: `python3 -m pytest tests` from the module's folder.

Needs git, Python 3.12+, pytest, and the libraries in the plugin's requirements file. Every item
has a stable number: this module's own items from 1, the items every gate shares from 101.

The fixture consumer is the shared one — three policies, none of them for records — so
every item adds the records policy and names it in this module's dial: through the
case's setup for the red→green cases, through `gate_on` for the assertions. The session-start
printer is the second entry point, driven through its own items (T38–T41).
"""

from __future__ import annotations

import json
import re
import shlex
import shutil
import subprocess
import time
from collections.abc import Sequence
from pathlib import Path

import pytest
import yaml
from constitution_layer_kit import messages as shared
from constitution_layer_kit.envelope import yaml_error_line
from constitution_layer_kit.model import EnvelopeState
from constitution_layer_kit.testing.acceptance import broken_first_line, check_case, expect, item
from constitution_layer_kit.testing.consumer import BASE_MARKDOWN, ROOT_POLICY, Consumer, envelope
from constitution_layer_kit.testing.harness import Case, Edit, Harness, Result, Write, event_json, red_lines
from constitution_layer_kit.testing.items import (
    NO_ENVELOPE,
    EntryFile,
    Subject,
    fake_claude,
    git_patch,
    git_timeouts,
    hook_budget,
    tr_call,
    tr_hook,
    tr_line,
    tr_turn,
)
from decision_records_gate import dials as gate_dials
from decision_records_gate import messages, start
from decision_records_gate.model import Stakes

SCRIPTS = Path(__file__).resolve().parent.parent / "plugin" / "scripts"
PLUGIN_ROOT = SCRIPTS.parent
MODULE_ROOT = PLUGIN_ROOT.parent

IDENTITY = start.GATE  # declared for the whole session by conftest; the expected messages read it
# — and each is also typed by hand at least once in these fixtures (rule 14 of the gate-script rules)
H = Harness(SCRIPTS, "check-decision-record.sh", "check-decision-record.py", start.GATE.namespace)
SESSION = Harness(SCRIPTS, "session-start.sh", "session-start.py", start.GATE.namespace)

NAMESPACE = start.GATE.namespace
RECORDS_POLICY = "records-policy"
RECORD_A = "docs/decisions/a.md"
NOTE_A = "docs/notes/a.md"
RECORD_DIALS: dict[str, object] = {
    RECORDS_POLICY: {"territory": ["docs/decisions/**"]},
    NAMESPACE: {"record_policies": [RECORDS_POLICY]},
}


def record(doc_id: str = "record-a", drop: tuple[str, ...] = (), **changes: object) -> str:
    """A valid decision record, rendered by the YAML dumper, with the named envelope fields
    replaced, added, or dropped. A value may be any YAML type: a number where a string is
    due is a fixture, not a typing accident."""
    fields: dict[str, object] = {
        "id": doc_id,
        "type": "task-record",
        "title": f"Fixture {doc_id}",
        "status": "active",
        "stakes": "process",
        "decider": "the maintainer",
    }
    fields.update(changes)
    kept = {key: value for key, value in fields.items() if key not in drop}
    return "---\n" + yaml.safe_dump(kept, sort_keys=False, allow_unicode=True) + "---\n\n# Fixture\n"


def yaml_error(block: str) -> str:
    """What the gate will report for a YAML block that does not parse: the parser's own words."""
    try:
        yaml.safe_load(block)
    except yaml.YAMLError as exc:
        return yaml_error_line(exc)
    raise AssertionError("the fixture block parses")


def dials_text(patch: dict[str, object] | None = None) -> str:
    dials = {**Consumer(Path()).dials, **RECORD_DIALS, **(patch or {})}
    return yaml.safe_dump(dials, sort_keys=False)


POLICY_DOCUMENT = Write(f"docs/policies/{RECORDS_POLICY}.md", envelope(RECORDS_POLICY, "current-state"))
SETUP = (Write("constitution.yaml", dials_text()), POLICY_DOCUMENT)
OVERLAP = (
    Write("constitution.yaml", dials_text({"shared-policy": {"territory": ["docs/decisions/shared/**"]}})),
    POLICY_DOCUMENT,
)
VALID = Write(RECORD_A, record())
# typed by hand, as the gate prints it for a free-form record at RECORD_A
R2_HEADLINE = "RED: docs/decisions/a.md: decision-record field(s) invalid: stakes missing; decider missing"

# ------------------------------------------------------------------ red → green cases

GREEN_WHAT = "governed by records-policy"  # what every green half's line says its document is, typed by hand

CASES = [
    Case(
        1,
        "R1: a record with no envelope is blocked; a valid record passes",
        Write(RECORD_A, NO_ENVELOPE),
        VALID,
        messages.r1_no_readable_envelope(RECORD_A, EnvelopeState.NONE),
        GREEN_WHAT,
        SETUP,
    ),
    Case(
        2,
        "R1: an envelope opened and never closed is blocked",
        Write(RECORD_A, "---\nid: record-a\nstakes: process\n\n# Record A\n"),
        VALID,
        messages.r1_no_readable_envelope(RECORD_A, EnvelopeState.UNTERMINATED),
        GREEN_WHAT,
        SETUP,
    ),
    Case(
        3,
        "R1: an envelope that is not valid YAML is blocked",
        Write(RECORD_A, "---\nstakes: [unclosed\n---\n"),
        VALID,
        messages.r1_no_readable_envelope(RECORD_A, EnvelopeState.INVALID, yaml_error("stakes: [unclosed")),
        GREEN_WHAT,
        SETUP,
    ),
    Case(
        4,
        "R2: a wrong type, stakes outside the enum and a missing decider are blocked in one message",
        Write(RECORD_A, record(type="current-state", stakes="high", drop=("decider",))),
        VALID,
        messages.r2_invalid_fields(
            RECORD_A,
            [
                messages.r2_type_not_task_record("current-state"),
                messages.r2_stakes_not_allowed("high"),
                shared.field_missing("decider"),
            ],
        ),
        GREEN_WHAT,
        SETUP,
    ),
    Case(
        5,
        "R2: a free-form record — a valid envelope with neither stakes nor decider — is blocked",
        Write(RECORD_A, envelope("record-a", "task-record")),
        VALID,
        messages.r2_invalid_fields(
            RECORD_A, [shared.field_missing("stakes"), shared.field_missing("decider")]
        ),
        GREEN_WHAT,
        SETUP,
    ),
    Case(
        6,
        "R2: a decider YAML reads as a number is blocked, and the message says to quote it",
        Write(RECORD_A, record(decider=42)),
        VALID,
        messages.r2_invalid_fields(RECORD_A, [shared.field_not_string("decider", "int")]),
        GREEN_WHAT,
        SETUP,
    ),
    Case(
        7,
        "R2: a decider of blanks only is blocked",
        Write(RECORD_A, record(decider="  ")),
        VALID,
        messages.r2_invalid_fields(RECORD_A, ["decider empty"]),  # typed by hand
        GREEN_WHAT,
        SETUP,
    ),
    Case(
        8,
        "R3: stakes routine is its own finding — a routine call is a commit note, never a record",
        Write(RECORD_A, record(stakes="routine")),
        VALID,
        messages.r3_routine_record(RECORD_A),
        GREEN_WHAT,
        SETUP,
    ),
    Case(
        9,
        "an Edit removing the decider is blocked on the reconstructed result; an Edit in the body passes",
        Edit(RECORD_A, "decider: the maintainer\n", ""),
        Edit(RECORD_A, "# Fixture", "# Fixture, edited"),
        messages.r2_invalid_fields(RECORD_A, [shared.field_missing("decider")]),
        GREEN_WHAT,
        (*SETUP, VALID),
    ),
    Case(
        10,
        "a record by declaration, path mapping absent, is examined like one in record territory",
        Write("loose.md", envelope("loose", "task-record", policy=RECORDS_POLICY)),
        Write("loose.md", record("loose", policy=RECORDS_POLICY)),
        messages.r2_invalid_fields(
            "loose.md", [shared.field_missing("stakes"), shared.field_missing("decider")]
        ),
        GREEN_WHAT,
        SETUP,
    ),
    Case(
        11,
        "a record where two territories overlap is still examined as a record",
        Write("docs/decisions/shared/s.md", record("record-s", stakes="high")),
        Write("docs/decisions/shared/s.md", record("record-s")),
        messages.r2_invalid_fields("docs/decisions/shared/s.md", [messages.r2_stakes_not_allowed("high")]),
        GREEN_WHAT,
        OVERLAP,
    ),
    Case(
        30,
        "R2: a missing type, and stakes YAML reads as a number, are taught by name",
        Write(RECORD_A, record(stakes=3, drop=("type",))),
        VALID,
        messages.r2_invalid_fields(
            RECORD_A, [shared.field_missing("type"), shared.field_not_string("stakes", "int")]
        ),
        GREEN_WHAT,
        SETUP,
    ),
    Case(
        31,
        "R1: an envelope that is YAML but no mapping of fields is blocked",
        Write(RECORD_A, "---\n- stakes\n- decider\n---\n"),
        VALID,
        messages.r1_no_readable_envelope(
            RECORD_A, EnvelopeState.INVALID, "the block is not a mapping of field: value"
        ),
        GREEN_WHAT,
        SETUP,
    ),
    Case(
        33,
        "an Edit that creates a file — no file yet, an empty old_string — is judged on what it creates",
        Edit(RECORD_A, "", record(drop=("stakes", "decider"))),
        Edit(RECORD_A, "", record()),
        messages.r2_invalid_fields(
            RECORD_A, [shared.field_missing("stakes"), shared.field_missing("decider")]
        ),
        GREEN_WHAT,
        SETUP,
    ),
    Case(
        32,
        "an Edit with replace_all is judged on the whole result",
        Edit(RECORD_A, "process", "high", replace_all=True),
        Edit(RECORD_A, "process", "product", replace_all=True),
        messages.r2_invalid_fields(RECORD_A, [messages.r2_stakes_not_allowed("high")]),
        GREEN_WHAT,
        (*SETUP, VALID),
    ),
]


@pytest.mark.parametrize(
    "case", [pytest.param(case, id=f"T{case.number}", marks=item(case.number, case.title)) for case in CASES]
)
def test_case(case: Case) -> None:
    check_case(H, case)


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
    consumer.write("constitution.yaml", raw_dials if raw_dials is not None else dials_text(dials_patch))
    consumer.write(POLICY_DOCUMENT.target, POLICY_DOCUMENT.text)
    for rel, text in (files or {}).items():
        consumer.write(rel, text)
    if remove is not None:
        (consumer.root / remove).unlink()
    return H.run_gate(event_json(consumer.root, action), env=env), consumer.root


def own(**dials: object) -> dict[str, object]:
    """A patch of this module's namespace that keeps the record policy named."""
    return {NAMESPACE: {"record_policies": [RECORDS_POLICY], **dials}}


@item(12, "the dial unset: nothing is examined, and the count line teaches the dial")
def test_dial_unset() -> None:
    """With no record policy named, a free-form record passes — and the count line says why."""
    result, _ = gate_on(Write(RECORD_A, NO_ENVELOPE), dials_patch={NAMESPACE: {}})
    skip = (  # typed by hand
        f"{NAMESPACE}.record_policies names no policy, so no document is known to be a decision record"
        f" — to switch the check on, write {NAMESPACE}: {{record_policies: [<id of the policy that governs"
        " decision records>]} in constitution.yaml"
    )
    expect(result, 0, shared.g1_green_skip(skip), "stdout")


@item(13, "the dial unset, scan: the same visible zero")
def test_dial_unset_scan() -> None:
    consumer = H.fresh_consumer()
    result = H.run_gate("", args=["--scan", str(consumer.root)])
    expect(result, 0, shared.g1_green_skip(messages.g1_skip_no_record_policies()), "stdout")


def as_context(result: Result) -> Result:
    """A hook run that carries notes hands them, with the verdict, to the model as one JSON object."""
    answer = json.loads(result.stdout)
    return Result(result.code, answer["hookSpecificOutput"]["additionalContext"], result.stderr)


@item(14, "a governed document that is no record is a visible skip")
def test_not_a_record() -> None:
    result, _ = gate_on(Write(NOTE_A, NO_ENVELOPE))
    skip = messages.g1_skip_not_a_record(NOTE_A, [RECORDS_POLICY])
    expect(result, 0, shared.g1_green_skip(skip), "stdout")
    # a path over 80 characters with a line break stands whole, the break escaped; a policy id of 100
    # characters in the dial only points, so it is cut — every expected line typed by hand
    long_note = "docs/notes/a\n" + "b" * 100 + ".md"
    wide, _ = gate_on(
        Write(long_note, NO_ENVELOPE),
        dials_patch={NAMESPACE: {"record_policies": [RECORDS_POLICY, "g" * 100]}},
    )
    line = (
        "GREEN: const-decision-records: 0 documents examined — docs/notes/a\\n"
        + "b" * 100
        + ".md is not governed by a record policy (records-policy, "
        + "g" * 80
        + "… [100 characters])"
    )
    expect(as_context(wide), 0, line, "stdout")


@item(15, "in an overlap, a declaration naming the other claimant: not a record")
def test_declared_elsewhere() -> None:
    """In an overlap, a declaration naming the other claimant makes the document not a record."""
    target = "docs/decisions/shared/s.md"
    result, _ = gate_on(
        Write(target, envelope("shared-s", policy="shared-policy")),
        dials_patch={"shared-policy": {"territory": ["docs/decisions/shared/**"]}},
    )
    skip = messages.g1_skip_not_a_record(target, [RECORDS_POLICY])
    expect(result, 0, shared.g1_green_skip(skip), "stdout")


@item(16, "a record policy the dial names that is no policy claims nothing: a note, never a failure")
def test_dangling_record_policy() -> None:
    result, _ = gate_on(VALID, dials_patch={NAMESPACE: {"record_policies": ["ghost-policy"]}})
    expect(result, 0, messages.n2_note_dangling_record_policy("ghost-policy"), "stdout")
    assert "0 documents examined" in result.stdout, result.stdout
    ghost = (  # the note a whole line of what the model is handed, typed by hand
        "note: const-decision-records.record_policies names 'ghost-policy', but no policy with that id lies"
        " in the root policy's territory; it claims nothing until that policy exists"
    )
    assert ghost in as_context(result).stdout.splitlines(), as_context(result).stdout
    # an id of 100 characters only points: the note cuts it at 80 and says so, typed by hand
    long_id = "g" * 100
    wide, _ = gate_on(VALID, dials_patch={NAMESPACE: {"record_policies": [long_id]}})
    cut = (
        "note: const-decision-records.record_policies names '"
        + "g" * 80
        + "… [100 characters]', but no policy"
        " with that id lies in the root policy's territory; it claims nothing until that policy exists"
    )
    expect(as_context(wide), 0, cut, "stdout")


@item(35, "a record policy whose namespace declares no territory claims nothing: a note, never a failure")
def test_record_policy_claims_nothing() -> None:
    """A record policy that exists, whose namespace declares no territory: a note naming the line
    to write, never a failure, and nothing examined."""
    result, _ = gate_on(VALID, dials_patch={RECORDS_POLICY: {"territory": []}})
    note = messages.n3_note_record_policy_claims_nothing(RECORDS_POLICY, POLICY_DOCUMENT.target)
    answer = json.loads(result.stdout)  # a hook run with notes hands them to the model as one JSON object
    said = Result(result.code, answer["hookSpecificOutput"]["additionalContext"], result.stderr)
    expect(said, 0, note, "stdout")
    assert "0 documents examined" in said.stdout, said.stdout
    whole = (  # the note a whole line, typed by hand
        "note: const-decision-records.record_policies names 'records-policy'"
        " (docs/policies/records-policy.md), whose namespace declares no territory — it governs no document"
        " until constitution.yaml holds records-policy: {territory: [<patterns of the paths where decision"
        " records live>]}, which a person decides"
    )
    assert whole in said.stdout.splitlines(), said.stdout
    # the policy file's path, over 80 characters with a line break, and its id of 100 characters are
    # typed whole into the note — the reader opens the one and writes the other: escaped, never cut
    long_id = "p" * 100
    long_path = "docs/policies/q\n" + "x" * 100 + ".md"
    wide, _ = gate_on(
        VALID,
        dials_patch={NAMESPACE: {"record_policies": [long_id]}, long_id: {"territory": []}},
        files={long_path: envelope(long_id, "current-state")},
    )
    wide_note = (
        f"note: const-decision-records.record_policies names '{long_id}' (docs/policies/q\\n"
        + "x" * 100
        + ".md),"
        " whose namespace declares no territory — it governs no document until constitution.yaml holds"
        f" {long_id}: {{territory: [<patterns of the paths where decision records live>]}},"
        " which a person decides"
    )
    expect(as_context(wide), 0, wide_note, "stdout")


def dead_territory(policy: str, path: str, territory: str) -> str:
    """The scan's note on a record policy whose territory matches no file, its fixed text typed by hand."""
    return (
        f"note: const-decision-records.record_policies names '{policy}' ({path}), whose territory {territory}"
        " matches none of the Markdown files scanned, so the policy governs no document by path — right while"
        " its kind has no document; if its documents lie elsewhere, move them, or ask a person to decide"
        " on the patterns in constitution.yaml"
    )


@item(70, "scan: a note per record policy whose territory matches none of the files scanned, exit 0")
def test_scan_territory_reaches_no_file() -> None:
    """One note per record policy with a territory and no file in it, in the dial's order, after the notes of
    a dangling record policy and of one with no territory, before the verdict, which stays green; a record
    that declares such a policy is examined and changes nothing. No note for a policy the dial does not name
    or for one dead pattern beside a live one. A hook run on the same repository says no word of it."""
    # an id only points, so the note cuts it at 80; the reader opens the path, so it stands whole
    long_id = "b" * 100
    long_path = "docs/policies/b\n" + "x" * 100 + ".md"
    result, root = gate_on(
        Write("docs/elsewhere/r.md", record(policy=RECORDS_POLICY)),
        dials_patch={
            RECORDS_POLICY: {"territory": ["docs/decision/**", "docs/ruling/**"]},
            long_id: {"territory": ["docs/adr/**"]},
            "bare-policy": {"territory": []},
            NAMESPACE: {"record_policies": [RECORDS_POLICY, long_id, "bare-policy", "ghost-policy"]},
        },
        files={
            long_path: envelope(long_id, "current-state"),
            "docs/policies/bare-policy.md": envelope("bare-policy", "current-state"),
            "docs/elsewhere/r.md": record(policy=RECORDS_POLICY),
        },
    )
    scanned = H.run_gate("", args=["--scan", str(root)])
    lines = scanned.stdout.splitlines()
    wanted = [
        dead_territory(
            "records-policy", "docs/policies/records-policy.md", "['docs/decision/**', 'docs/ruling/**']"
        ),
        dead_territory(
            "b" * 80 + "… [100 characters]",
            "docs/policies/b\\n" + "x" * 100 + ".md",
            "['docs/adr/**']",
        ),
    ]
    first = [line.partition(",")[0] for line in lines[:2]]  # the notes both modes print stand before these
    names = "note: const-decision-records.record_policies names "
    assert first == [names + "'ghost-policy'", names + "'bare-policy' (docs/policies/bare-policy.md)"], lines
    green = "GREEN: const-decision-records: 1 decision record(s) examined, "
    ok = scanned.code == 0 and lines[2:-1] == wanted and lines[-1].startswith(green)
    assert ok, f"wanted exit 0 and {wanted}; got exit {scanned.code}: {scanned.stdout}"
    hooked = as_context(result)  # its context holds the two notes of both modes, and no other
    assert hooked.code == 0 and "ghost-policy" in hooked.stdout, hooked.stdout
    assert "matches none of the Markdown files" not in result.stdout + result.stderr, result.stdout

    _, live = gate_on(
        VALID, dials_patch={RECORDS_POLICY: {"territory": ["docs/decision/**", "docs/notes/**"]}}
    )
    Consumer(live).write("docs/notes/r.md", record())
    quiet = H.run_gate("", args=["--scan", str(live)])
    assert quiet.code == 0 and "note: " not in quiet.stdout, quiet.stdout


@item(36, "C5: a key of the namespace that is no dial is refused, never ignored")
def test_a_misspelt_dial() -> None:
    """A key of the namespace that is none of the seven is refused, never a setting ignored in
    silence — `record_policy:` for `record_policies:` would otherwise read as the dial unset. The
    gate takes any value of `accepted`, which the diagnosis alone judges."""
    result, _ = gate_on(VALID, dials_patch={NAMESPACE: {"record_policy": [RECORDS_POLICY]}})
    broken_first_line(
        result,
        "BROKEN: constitution.yaml: const-decision-records.record_policy is no dial of this module — fix: a"
        " misspelt dial would be ignored in silence, so none is: write one of severity, log_dir,"
        " record_policies, boundary_examples, deciders, note_trailer, accepted",
    )
    green = "GREEN: const-decision-records: 1 document examined, governed by records-policy"  # by hand
    for value in ("DR-2", [{"scenario": "DR-2", "seen": "NONE", "reason": "meant"}], [3], {"a": 1}, None):
        taken, _ = gate_on(VALID, dials_patch=own(accepted=value))
        expect(taken, 0, green, "stdout", label=f"accepted: {value!r}")


@item(17, "the rest of the envelope is not judged here: a bad id and status pass")
def test_rest_of_envelope_not_judged() -> None:
    """An id that is not kebab-case and a status outside the enum are another check's business."""
    result, _ = gate_on(Write(RECORD_A, record("Record_A", status="open")))
    expect(result, 0, shared.g1_green_hook(shared.governed_by(RECORDS_POLICY)), "stdout")


@item(18, "stakes routine and a missing decider: both taught, the count says two")
def test_routine_and_more() -> None:
    """Stakes routine with a missing decider: both findings are taught, and the count says two."""
    result, _ = gate_on(Write(RECORD_A, record(stakes="routine", drop=("decider",))))
    wanted = [
        messages.r3_routine_record(RECORD_A).render(),
        messages.r2_invalid_fields(RECORD_A, [shared.field_missing("decider")]).render(),
        shared.f9_count_hook(2, RECORD_A),
    ]
    ok = result.code == 2 and all(text in result.stderr for text in wanted)
    assert ok, result.stderr


@item(19, "a document where policies live is never a record")
def test_policy_in_record_territory() -> None:
    """A document where policies live is a policy, whatever else claims its path."""
    target = "docs/policies/extra-policy.md"
    result, _ = gate_on(
        Write(target, envelope("extra-policy", "current-state")),
        dials_patch={RECORDS_POLICY: {"territory": ["docs/**"]}},
    )
    skip = messages.g1_skip_not_a_record(target, [RECORDS_POLICY])
    expect(result, 0, shared.g1_green_skip(skip), "stdout")


@item(20, "C5: the root policy named as a record policy")
def test_root_named_as_record_policy() -> None:
    result, named_root = gate_on(VALID, dials_patch={NAMESPACE: {"record_policies": ["root-policy"]}})
    broken_first_line(result, messages.c5_record_policy_is_root("root-policy").render())
    scanned = H.run_gate("", args=["--scan", str(named_root)])  # the scan refuses it the same way
    broken_first_line(
        scanned,
        "BROKEN: constitution.yaml: const-decision-records.record_policies names the root policy"
        " 'root-policy', which governs policies, never decision records — fix: name the policy that governs"
        " decision records instead; if there is none yet, write that policy first",
    )
    # a root policy whose id is 100 characters only points: the line cuts it at 80 and says so
    root = "docs/policies/long-root.md"
    long_id = "r" * 100
    wide, _ = gate_on(
        VALID,
        dials_patch={
            "root_policy": root,
            long_id: {"territory": ["docs/policies/**"]},
            NAMESPACE: {"record_policies": [long_id]},
        },
        files={root: envelope(long_id, "current-state")},
    )
    cut = (
        "BROKEN: constitution.yaml: const-decision-records.record_policies names the root policy '"
        + "r" * 80
        + "… [100 characters]', which governs policies, never decision records — fix: name the policy that"
        " governs decision records instead; if there is none yet, write that policy first"
    )
    broken_first_line(wide, cut)


@item(21, "a record policy named twice counts once")
def test_policy_named_twice() -> None:
    consumer = H.fresh_consumer()
    consumer.write("constitution.yaml", dials_text({NAMESPACE: {"record_policies": [RECORDS_POLICY] * 2}}))
    consumer.write(POLICY_DOCUMENT.target, POLICY_DOCUMENT.text)
    result = H.run_gate("", args=["--scan", str(consumer.root)])
    expect(result, 0, messages.f9_scan_tail(0, BASE_MARKDOWN + 1, 1), "stdout")


@item(22, "C5: record_policies that is not a list")
def test_dials_bad_record_policies() -> None:
    result, _ = gate_on(VALID, dials_patch={NAMESPACE: {"record_policies": "records-policy"}})
    line = (  # typed by hand
        f"BROKEN: constitution.yaml: {NAMESPACE}.record_policies must be a list of kebab-case policy ids"
        f" — fix: write {NAMESPACE}: {{record_policies: [<id of the policy that governs decision"
        " records>]}, or remove the key"
    )
    broken_first_line(result, line)


@item(23, "C5: a record policy id that is not kebab-case")
def test_dials_record_policy_not_kebab() -> None:
    result, _ = gate_on(VALID, dials_patch={NAMESPACE: {"record_policies": ["Records Policy"]}})
    broken_first_line(result, messages.c5_record_policies().render())


@item(24, "severity warn with a note: stdout stays one JSON object")
def test_severity_warn_with_note() -> None:
    """Under warn, stdout must be one JSON object and nothing else, or the finding reaches nobody."""
    result, _ = gate_on(
        Write(RECORD_A, NO_ENVELOPE),
        dials_patch={NAMESPACE: {"record_policies": [RECORDS_POLICY, "ghost-policy"], "severity": "warn"}},
    )
    payload = json.loads(result.stdout)  # raises, and so fails, if a note precedes the JSON
    note = messages.n2_note_dangling_record_policy("ghost-policy")
    ok = result.code == 0 and note in payload["hookSpecificOutput"]["additionalContext"]
    assert ok, "stdout parses as one JSON object; the note travels inside additionalContext"


def _scan(bad: bool) -> Result:
    consumer = H.fresh_consumer()
    consumer.write("constitution.yaml", dials_text(own(severity="warn")))
    consumer.write(POLICY_DOCUMENT.target, POLICY_DOCUMENT.text)
    consumer.write(RECORD_A, envelope("record-a", "task-record") if bad else record())
    consumer.write("docs/decisions/b.md", record("record-b", stakes="architecture"))
    consumer.write(NOTE_A, NO_ENVELOPE)  # not a record: never examined here
    return H.run_gate("", args=["--scan", str(consumer.root)])


@item(25, "scan: the finding with counts, exit 2, ignoring severity warn")
def test_scan_red() -> None:
    """Exactly the one finding and the count line, typed by hand: a finding of another kind, or one
    more, is red."""
    result = _scan(bad=True)
    wanted = [
        R2_HEADLINE,
        "RED: 1 finding(s) — 2 decision record(s) examined, 7 Markdown file(s) scanned, 1 record policy(ies)",
    ]
    ok = result.code == 2 and red_lines(result.stdout) == wanted
    assert ok, f"wanted exit 2 and {wanted}; got exit {result.code}: {result.stdout}"


@item(26, "scan: green with counts; a governed non-record is never examined")
def test_scan_green() -> None:
    tail = messages.f9_scan_tail(records=2, scanned=BASE_MARKDOWN + 4, record_policies=1)
    expect(_scan(bad=False), 0, shared.g1_green_scan(tail), "stdout")


@item(27, "scan: 300 records in seconds (each document read once)")
def test_scan_scales() -> None:
    """The scan reads each document once: a few hundred records take seconds, not minutes."""
    consumer = H.fresh_consumer()
    consumer.write("constitution.yaml", dials_text())
    consumer.write(POLICY_DOCUMENT.target, POLICY_DOCUMENT.text)
    for n in range(300):
        consumer.write(f"docs/decisions/r{n}.md", record(f"record-{n}"))
    started = time.monotonic()
    result = H.run_gate("", args=["--scan", str(consumer.root)])
    elapsed = time.monotonic() - started
    line = (
        "GREEN: const-decision-records: 300 decision record(s) examined, 304 Markdown file(s) scanned,"
        " 1 record policy(ies)"
    )
    ok = result.code == 0 and line in result.stdout.splitlines() and elapsed < 15
    assert ok, f"300 records examined in {elapsed:.1f} s (bound 15 s); exit {result.code}"


@item(28, "scan: a tracked file deleted from the working tree is left out, not a failure")
def test_scan_with_deleted_file() -> None:
    """A tracked record deleted from the working tree, deletion not staged: not a document any more."""
    consumer = H.fresh_consumer((*SETUP, VALID, Write("docs/decisions/b.md", record("record-b"))))
    (consumer.root / RECORD_A).unlink()
    result = H.run_gate("", args=["--scan", str(consumer.root)])
    expect(result, 0, shared.g1_green_scan(messages.f9_scan_tail(1, BASE_MARKDOWN + 2, 1)), "stdout")


ONE_MORE = "ONE-MORE.md"  # a Markdown file no item writes, at the top of the consumer, in no territory


@item(49, "the counts follow the shared consumer: one more Markdown file in it turns no computed count red")
def test_counts_follow_the_consumer(monkeypatch: pytest.MonkeyPatch) -> None:
    """The scan items compute their counts from the shared consumer's base, `BASE_MARKDOWN`, so a file added
    to that consumer, with its export, turns none of them red. Here every consumer is built with one more
    Markdown file, the base says so, and the items that compute a count run again. Items 25 and 27 type their
    count lines whole: those lines are golden and change by hand."""
    build = Consumer.build

    def with_one_more(consumer: Consumer) -> Consumer:
        consumer.write(ONE_MORE, "# One more\n")
        return build(consumer)

    monkeypatch.setattr(Consumer, "build", with_one_more)
    monkeypatch.setitem(globals(), "BASE_MARKDOWN", BASE_MARKDOWN + 1)
    built = (H.fresh_consumer().root / ONE_MORE).is_file()
    assert built, "the consumer was built without the added file: the item proves nothing"
    test_policy_named_twice()
    test_scan_green()
    test_scan_with_deleted_file()


# What every R1 fix says the block carries, typed by hand once for its three shapes.
CARRIES = (
    "id: <kebab-id>, type: task-record, title: <one line>, status: active | inactive, stakes: process |"
    " product | architecture, decider: <person or role>"
)
# The lines each case's red half prints, keyed by the case's number, typed here by hand: the cases
# compare with what the message functions return, so a slip inside a function — a why emptied, a
# word lost from a fix — would pass them all. R1's INVALID headline stops where the parser's own
# words begin; case 5's headline is the scan's R2_HEADLINE.
GOLDEN: dict[int, Sequence[str]] = {
    1: [
        "RED: docs/decisions/a.md: a decision record with no readable envelope (the file does not start"
        " with a '---' line)",
        "  why: a record declares its stakes and its decider in the envelope: without them the ruling has"
        " no price and nobody accountable",
        f"  fix: start the file with a YAML block between two '---' lines carrying {CARRIES}",
    ],
    2: [
        "RED: docs/decisions/a.md: a decision record with no readable envelope (opened with '---' but"
        " never closed)",
        f"  fix: close the YAML block with a line holding only '---'; the block carries {CARRIES}",
    ],
    3: [
        "RED: docs/decisions/a.md: a decision record with no readable envelope (the block between the"
        " '---' lines cannot be read: ",
        f"  fix: repair the YAML between the '---' lines; the block carries {CARRIES}",
    ],
    4: [
        "RED: docs/decisions/a.md: decision-record field(s) invalid: type 'current-state' is not"
        " task-record; stakes 'high' not one of process | product | architecture; decider missing",
        "  why: a decision record is a task-record whose envelope adds the stakes, which set the ceremony"
        " the ruling gets, and the decider, who is accountable for it; git can derive neither",
        "  fix: set each named field: type = task-record (a record is a change delta); stakes = process"
        " (harness, policy or procedure) | product (user-visible behaviour) | architecture (structural,"
        " hard to reverse); decider = the person or role who made the choice, a non-empty string",
    ],
    5: [R2_HEADLINE],
    8: [
        "RED: docs/decisions/a.md: stakes 'routine' — a routine call never produces a record",
        "  why: ceremony scales with stakes: a call that is cheap to revert is noted in the commit message,"
        " and a record for it is ritual",
        "  fix: write no record: put the note in the commit message, and delete this file if it already"
        " exists; or, if the ruling is not cheap to revert, set stakes: process | product | architecture",
    ],
}


@item(37, "golden lines: each finding's headline, why and fix as literals")
def test_golden_lines() -> None:
    """Each case's red input run afresh on its setup; every literal of GOLDEN must stand in its stderr."""
    cases = {case.number: case for case in CASES}
    missing: list[str] = []
    for number, lines in GOLDEN.items():
        case = cases[number]
        stderr = H.run_gate(event_json(H.fresh_consumer(case.setup).root, case.red)).stderr
        missing += [f"case {number}: {line}" for line in lines if line not in stderr]
    # a type and a stakes value holding a line break stay on one line, the break shown escaped
    broken_values = H.run_gate(
        event_json(
            H.fresh_consumer(SETUP).root, Write(RECORD_A, record(type="task\nrecord", stakes="high\nlow"))
        )
    ).stderr
    escaped = (
        "RED: docs/decisions/a.md: decision-record field(s) invalid: type 'task\\nrecord' is not"
        " task-record; stakes 'high\\nlow' not one of process | product | architecture"
    )
    if escaped not in broken_values:
        missing.append(f"escaped values: {escaped}")
    # a type and a stakes value of 100 characters only point: cut at 80, the cut said
    cut_values = H.run_gate(
        event_json(H.fresh_consumer(SETUP).root, Write(RECORD_A, record(type="t" * 100, stakes="s" * 100)))
    ).stderr
    cut = (
        "RED: docs/decisions/a.md: decision-record field(s) invalid: type '"
        + "t" * 80
        + "… [100 characters]' is not task-record; stakes '"
        + "s" * 80
        + "… [100 characters]' not one of process | product | architecture"
    )
    if cut not in cut_values:
        missing.append(f"cut values: {cut}")
    # the R2 fix glosses each stakes level in prose: exactly the enum's members, in its order
    fix = messages.r2_invalid_fields("x", []).fix
    glossed = re.findall(r"(\w+) \(", fix.split("stakes = ")[1].split("; decider")[0])
    if glossed != [level.value for level in Stakes]:
        missing.append(f"the R2 fix glosses {glossed}, the enum holds {[level.value for level in Stakes]}")
    # the written file's path stands whole, over 80 characters, its break escaped, in every headline;
    # a YAML error's backslash is shown doubled and its whole text kept
    weird = "docs/decisions/a\n" + "b" * 100 + ".md"
    shown_path = "docs/decisions/a\\n" + "b" * 100 + ".md"
    runs = {
        "R1 path": (
            Write(weird, NO_ENVELOPE),
            f"RED: {shown_path}: a decision record with no readable envelope (",
        ),
        "R2 path": (
            Write(weird, record(stakes="high")),
            f"RED: {shown_path}: decision-record field(s) invalid: ",
        ),
        "R3 path": (
            Write(weird, record(stakes="routine")),
            f"RED: {shown_path}: stakes 'routine' — a routine",
        ),
        "R1 yaml": (
            Write(RECORD_A, '---\nid: "x\\q"\n---\n'),
            "RED: docs/decisions/a.md: a decision record with no readable envelope (the block between the"
            " '---' lines cannot be read: while scanning a double-quoted scalar in"
            ' "<unicode string>", line 1, column 5:'
            ' id: "x\\\\q" ^ found unknown escape character \'q\' in "<unicode string>", line 1, column 8:'
            ' id: "x\\\\q" ^)',
        ),
    }
    for label, (action, wanted) in runs.items():
        said = H.run_gate(event_json(H.fresh_consumer(SETUP).root, action)).stderr
        if wanted not in said:
            missing.append(f"{label}: {wanted}")
    assert not missing, "not found:\n" + "\n".join(missing)


# ---------------------------------------------------------------- the session-start printer


def session_json(root: Path) -> str:
    return json.dumps(
        {
            "hook_event_name": "SessionStart",
            "session_id": "fixture-session",
            "cwd": str(root),
            "source": "startup",
        }
    )


def session_root(
    dials_patch: dict[str, object] | None = None, raw_dials: str | None = None, remove: str | None = None
) -> Path:
    consumer = H.fresh_consumer()
    consumer.write("constitution.yaml", raw_dials if raw_dials is not None else dials_text(dials_patch))
    consumer.write(POLICY_DOCUMENT.target, POLICY_DOCUMENT.text)
    if remove is not None:
        (consumer.root / remove).unlink()
    return consumer.root


ZERO_LINE = (
    "const-decision-records: no document is examined — const-decision-records.record_policies is empty or"
    " absent in constitution.yaml"
)
NO_ROOT_LINE = (
    "const-decision-records: no document is examined — constitution.yaml names no root_policy, so no policy"
    " that const-decision-records.record_policies lists can be found"
)


def rootless_dials(record_dials: dict[str, object], root: str) -> str:
    """The consumer's dials file with its `root_policy` line replaced by `root`, under these own dials."""
    text = dials_text({NAMESPACE: record_dials})
    line = f"root_policy: {ROOT_POLICY}\n"
    assert line in text, text
    return text.replace(line, root)


@item(38, "session start: nothing when both are named; the zero line; the line for a missing root policy")
def test_session_start_zero_line() -> None:
    """Nothing while a record policy and a root policy are named; the zero line typed by hand when the dial
    is an empty list, null and absent, with a root policy and without one; the line for a missing root
    policy typed by hand when a record policy is named and `root_policy` is absent or null. Each line is of
    the size the module document states."""
    # the printer is a hook: each of its git calls has the hook's budget, logged before the call is made
    # with no clock, so that a slow git on a loaded machine cuts none of them
    patch, log = git_patch(SESSION, unclocked=True)
    named = SESSION.run_gate(session_json(session_root()), env=patch)
    named_ok = named.code == 0 and named.stdout == "" and named.stderr == ""
    # both named still: a record policy with no policy behind it, and a root policy whose file is absent
    ghost = SESSION.run_gate(session_json(session_root({NAMESPACE: {"record_policies": ["ghost-policy"]}})))
    gone = SESSION.run_gate(session_json(session_root(remove=ROOT_POLICY)))
    silent_ok = all((run.code, run.stdout, run.stderr) == (0, "", "") for run in (ghost, gone))
    module_doc = (MODULE_ROOT / "MODULE.md").read_text(encoding="utf-8")
    unset: dict[str, dict[str, object]] = {
        "an empty list": {"record_policies": []},
        "a null dial": {"record_policies": None},
        "an absent dial": {},
    }
    policies: dict[str, object] = {"record_policies": [RECORDS_POLICY]}
    no_root = {"absent": "", "null": "root_policy:\n"}
    raws = {name: (dials_text({NAMESPACE: own_dials}), ZERO_LINE) for name, own_dials in unset.items()}
    raws["no namespace"] = (dials_text().partition(f"{NAMESPACE}:\n")[0], ZERO_LINE)
    for state, root_line in no_root.items():
        for name, own_dials in unset.items():  # both missing: the one line that names the dial, alone
            raws[f"{name}, root_policy {state}"] = (rootless_dials(own_dials, root_line), ZERO_LINE)
        raws[f"a named policy, root_policy {state}"] = (rootless_dials(policies, root_line), NO_ROOT_LINE)
    said = {
        name: SESSION.run_gate(session_json(session_root(raw_dials=raw))) for name, (raw, _) in raws.items()
    }
    wrong = {
        name: (result.code, result.stdout, result.stderr)
        for name, result in said.items()
        if (result.code, result.stdout, result.stderr) != (0, raws[name][1] + "\n", "")
    }
    assert named_ok, f"a named policy printed: {named.stdout!r} {named.stderr!r}"
    assert silent_ok, f"a policy or a root with no file printed: {ghost.stdout!r} {gone.stdout!r}"
    hook_budget(git_timeouts(log))
    assert not wrong, "\n".join(f"{name} got: {got}" for name, got in wrong.items())
    for line, what in ((ZERO_LINE, "no document is examined"), (NO_ROOT_LINE, "no root policy is named")):
        match = re.search(rf"one line of ([0-9,]+) characters saying that {what}", module_doc)
        stated = int(match.group(1).replace(",", "")) if match else -1
        assert stated == len(line), f"the document states {stated} characters, the line has {len(line)}"


def colon_dir() -> Path:
    """A fresh directory named `a:b`: a path holding ':' must be said whole by the session printer."""
    path = H.scratch_dir() / "a:b"
    path.mkdir()
    return path


def colon_root() -> Path:
    """A repository root whose own name holds ':', its dials file removed."""
    consumer = Consumer(colon_dir()).build()
    (consumer.root / "constitution.yaml").unlink()
    return consumer.root


@item(39, "session start: no dials file, no repository, malformed dials, an argument")
def test_session_start_skips_and_failures() -> None:
    """No dials file and no repository (roots and folders whose names hold `:` too), the first also from a
    subfolder of the root: the shared skips said in the module's words, typed by hand; malformed dials:
    exit 1 with the shared C4 first on stderr and nothing on stdout; an argument: exit 1."""
    root = colon_root()
    no_dials = SESSION.run_gate(session_json(root))
    no_dials_line = (
        f"const-decision-records: no constitution.yaml in {root} — the record gate examines nothing there"
        " until the file names a record policy in const-decision-records.record_policies"
    )
    no_dials_ok = no_dials.code == 0 and no_dials.stdout == no_dials_line + "\n"
    (root / "sub").mkdir()
    from_sub = SESSION.run_gate(session_json(root / "sub"))
    from_sub_ok = from_sub.code == 0 and from_sub.stdout == no_dials_line + "\n"
    loose = colon_dir()
    no_repo = SESSION.run_gate(session_json(loose), env={"GIT_CEILING_DIRECTORIES": str(loose.parent)})
    no_repo_line = (
        f"const-decision-records: {loose} is not inside a git repository — the record gate examines nothing"
        " there"
    )
    no_repo_ok = no_repo.code == 0 and no_repo.stdout == no_repo_line + "\n"
    # typed by hand
    could_not_run = "BROKEN: the session-start line could not be printed — the gate's state is unknown"
    bad = SESSION.run_gate(session_json(session_root(raw_dials="root-policy: [\n")))
    bad_ok = (
        bad.code == 1
        and bad.stdout == ""
        and bad.stderr.startswith("BROKEN: constitution.yaml is not valid YAML")
        and could_not_run in bad.stderr
    )
    broken_name = "d\n" + "e" * 100  # a folder name holding a line break, over 80 characters
    wide_dir = H.scratch_dir() / broken_name
    wide_dir.mkdir()
    wide_root = Consumer(wide_dir).build().root
    (wide_root / "constitution.yaml").unlink()
    wide = SESSION.run_gate(session_json(wide_root))
    shown_name = "d\\n" + "e" * 100
    wide_ok = (
        wide.code == 0
        and wide.stdout.count("\n") == 1  # one line: the break is shown escaped
        and wide.stdout.startswith("const-decision-records: no constitution.yaml in ")
        and f"{shown_name} — the record gate examines nothing there" in wide.stdout
    )
    wide_loose = H.scratch_dir() / broken_name
    wide_loose.mkdir()
    wide_no_repo = SESSION.run_gate(
        session_json(wide_loose), env={"GIT_CEILING_DIRECTORIES": str(wide_loose.parent)}
    )
    wide_no_repo_ok = (
        wide_no_repo.code == 0
        and wide_no_repo.stdout.count("\n") == 1
        and f"{shown_name} is not inside a git repository" in wide_no_repo.stdout
    )
    arg = SESSION.run_gate(session_json(session_root()), args=["--scan"])
    arg_ok = (arg.code, arg.stdout, arg.stderr) == (
        1,
        "",
        "BROKEN: misinvocation: unexpected argument --scan — fix: session-start takes no arguments; it reads"
        " one SessionStart event on stdin\nBROKEN: the session-start line could not be printed — the gate's"
        " state is unknown\n",
    )
    assert no_dials_ok, f"no dials got: {no_dials.stdout!r} {no_dials.stderr[:200]!r}"
    assert from_sub_ok, f"no dials from a subfolder got: {from_sub.stdout!r} {from_sub.stderr[:200]!r}"
    assert no_repo_ok, f"no repository got: {no_repo.stdout!r} {no_repo.stderr[:200]!r}"
    assert wide_ok, f"a long folder name with a break, no dials, got: {wide.stdout!r}"
    assert wide_no_repo_ok, f"a long folder name with a break, no repository, got: {wide_no_repo.stdout!r}"
    assert bad_ok, f"malformed dials got {bad.code}: {bad.stdout!r} {bad.stderr[:300]!r}"
    assert arg_ok, f"an argument got {arg.code}: {arg.stderr[:200]!r}"


@item(40, "the printer's absence paths: PyYAML missing is C2, python3 missing is C1")
def test_session_start_absence_paths() -> None:
    """PyYAML missing is C2 first on stderr with the printer's closing line; python3 missing is C1;
    stdout stays empty in both."""
    shadow = H.scratch_dir()
    (shadow / "yaml.py").write_text("raise ImportError('simulated absence')\n", encoding="utf-8")
    no_yaml = SESSION.run_gate(session_json(session_root()), env={"PYTHONPATH": str(shadow)})
    c2 = (
        "BROKEN: const-decision-records needs PyYAML — fix: run: python3 -m pip install -r"
        f" '{PLUGIN_ROOT / 'requirements.txt'}' — until then the gate's state is not said at session start"
    )
    broken_first_line(no_yaml, c2)
    yaml_ok = messages.z1_could_not_run() in no_yaml.stderr and no_yaml.stdout == ""
    bin_dir = H.scratch_dir()
    (bin_dir / "sh").symlink_to(H.sh)
    (bin_dir / "dirname").symlink_to(shutil.which("dirname") or "dirname")
    no_python = SESSION.run_gate(session_json(session_root()), env={"PATH": str(bin_dir)})
    c1 = (
        "BROKEN: const-decision-records needs python3 — fix: install Python 3.12 or newer"
        " (https://www.python.org/downloads/) — until then the gate's state is not said at session start"
    )
    broken_first_line(no_python, c1)
    py_ok = messages.z1_could_not_run() in no_python.stderr and no_python.stdout == ""
    assert yaml_ok, no_yaml.stderr
    assert py_ok, no_python.stderr


@item(41, "the hooks file's shape")
def test_hooks_file_shape() -> None:
    """A SessionStart handler with no matcher and a PreToolUse handler on Write|Edit, exec form, the
    placeholder in args, timeouts."""
    hooks = json.loads((PLUGIN_ROOT / "hooks" / "hooks.json").read_text(encoding="utf-8"))["hooks"]
    start_hook = hooks["SessionStart"][0]
    write_hook = hooks["PreToolUse"][0]
    ok = (
        "matcher" not in start_hook
        and start_hook["hooks"][0]["args"] == ["${CLAUDE_PLUGIN_ROOT}/scripts/session-start.sh"]
        and write_hook["matcher"] == "Write|Edit"
        and write_hook["hooks"][0]["args"] == ["${CLAUDE_PLUGIN_ROOT}/scripts/check-decision-record.sh"]
        and all(
            h["hooks"][0]["command"] == "sh" and isinstance(h["hooks"][0]["timeout"], int)
            for h in (start_hook, write_hook)
        )
    )
    assert ok, f"bad: {hooks}"


INSTALL = PLUGIN_ROOT / "INSTALL.md"
SETTINGS_MARK = '<a id="dials"></a>\n## Settings\n'
LIST_MARK = "A change of the module's behaviour is a change of one dial."


def install_settings() -> tuple[set[str], str]:
    """The section "Settings" of the install note: the dial keys that its `yaml` examples show under the
    module's namespace, a commented key included, and the list that follows the sentence opening it."""
    text = INSTALL.read_text(encoding="utf-8")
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


@item(71, "the gate's dial keys, the dials table and the install note's settings agree")
def test_dial_keys_agree() -> None:
    """One set of dial keys in four places: the keys the gate reads (`KEYS`), the rows of the dials
    table of the module document, the keys the install note's examples show, a commented one included,
    and the dials the list after the examples names in a code span. A dial the gate reads and a page
    leaves out is red, and so is a key the table or an example keeps that the gate does not read."""
    known = set(gate_dials.KEYS)
    document = (MODULE_ROOT / "MODULE.md").read_text(encoding="utf-8")
    table = document.split("\n## 7. Dials\n", 1)[1].split("\n## ", 1)[0]
    rows = set(re.findall(r"^\| `([a-z_]+)` \|", table, re.MULTILINE))
    shown, listing = install_settings()
    listed = {key for key in known | rows | shown if f"`{key}`" in listing}

    def differs(found: set[str]) -> str:
        return f"missing {sorted(known - found)}, unknown {sorted(found - known)}"

    assert rows == known, f"the dials table of MODULE.md: {differs(rows)}"
    assert shown == known, f"the examples of the install note: {differs(shown)}"
    assert listed == known, f"the list after the examples of the install note: {differs(listed)}"


def claim(territory: Sequence[str]) -> dict[str, object]:
    """The dials patch that gives the records policy another territory."""
    return {RECORDS_POLICY: {"territory": list(territory)}}


# ---------------------------------------------------------------- the effect report (items 42 to 48)
# Each rule of the module's section "Effect" runs through the real entry `effect-report.sh` over transcripts
# made by hand and, for the history rules, a scratch git repository. The lines asserted are typed by hand.

EFFECT = SCRIPTS / "effect-report.sh"
WAY_AT = "2026-11-03T10:00:00.000Z"
SKILL_NAME = f"{NAMESPACE}:record-decision"
HOOK_SCRIPT = "check-decision-record.sh"


def source(plugin: str = NAMESPACE) -> str:
    """The platform's last line of a blocking text, naming the plugin the hook comes from."""
    return f"\n\nThis hook comes from the {plugin}@fixture-marketplace plugin."


def tr_tool(sid: str, cwd: Path, call_id: str, name: str, **given: object) -> str:
    """A tool call of any tool, with its input as given."""
    block = {"type": "tool_use", "id": call_id, "name": name, "input": given}
    return tr_line("assistant", sid, cwd, WAY_AT, message={"role": "assistant", "content": [block]})


def tr_say(sid: str, cwd: Path, text: str) -> str:
    block = {"type": "text", "text": text}
    return tr_line("assistant", sid, cwd, WAY_AT, message={"role": "assistant", "content": [block]})


def tr_red(sid: str, cwd: Path, call_id: str, text: str) -> str:
    """A run of the gate's hook that blocked its call, as the platform records it when a hook of a later
    event blocks: an attachment whose text opens with the script's command in brackets."""
    done = {
        "type": "hook_blocking_error",
        "hookName": "PreToolUse:Write",
        "toolUseID": call_id,
        "hookEvent": "PreToolUse",
        "blockingError": {"blockingError": f"[sh /x/plugin/scripts/{HOOK_SCRIPT}]: {text}"},
    }
    return tr_line("attachment", sid, cwd, WAY_AT, attachment=done)


def tr_refused(sid: str, cwd: Path, call_id: str, text: str, plugin: str = NAMESPACE) -> str:
    """A call a hook refused, as a PreToolUse refusal is recorded (Claude Code 2.1.286): only in the call's
    tool result, its command named `command hook <n>`, the text ending with the plugin it comes from."""
    result = {
        "type": "tool_result",
        "tool_use_id": call_id,
        "is_error": True,
        "content": f"PreToolUse:Write hook error: [command hook 7]: {text}{source(plugin)}",
    }
    return tr_line("user", sid, cwd, WAY_AT, message={"role": "user", "content": [result]})


def effect_lines(
    root: Path, sessions: dict[str, list[str]], env: dict[str, str] | None = None, *flags: str
) -> list[str]:
    """The lines of the report over the sessions, one transcript each; the report must exit 0."""
    folder = H.scratch_dir()
    for name, lines in sessions.items():
        (folder / f"{name}.jsonl").write_text("\n".join(lines) + "\n", encoding="utf-8")
    result = H.run_gate(
        "",
        args=["--transcripts", str(folder), *flags],
        env={"CLAUDE_PLUGIN_DATA": str(H.scratch_dir()), **(env or {})},
        command=[H.sh, str(EFFECT)],
        cwd=root,
    )
    assert result.code == 0, result.stdout + result.stderr
    return result.stdout.splitlines()


def no_plugins(listed: str = "[]") -> dict[str, str]:
    """The environment of a fake `claude` that lists `listed` as its plugins."""
    return fake_claude(H.scratch_dir(), f"echo {shlex.quote(listed)}\n")


def record_root() -> Path:
    """A consumer whose dials name the record policy, committed."""
    return H.fresh_consumer(SETUP).root


@item(
    42, "W1: a Markdown write in record territory is applied when a hook run examined it, else bypassed by B1"
)
def test_effect_path_bypass() -> None:
    """A write examined by a run of the gate's hook is applied; a write no run examined, a shell redirect and
    a write through a worktree of the project are bypassed by B1, the worktree's read as the path in the root.
    A governed document that is no record, the record policy itself, a file that is no Markdown and a path
    outside the project are no moment. In a project with no dials file, a write is no moment of W1 or W5."""
    root, sid = record_root(), "s42"
    worktree = root / ".claude" / "worktrees" / "w" / "docs" / "decisions" / "w.md"
    lines = [
        tr_call(sid, root, WAY_AT, "t1", "Write", root / RECORD_A),
        tr_hook(sid, root, WAY_AT, "t1", HOOK_SCRIPT),
        tr_call(sid, root, WAY_AT, "t2", "Write", root / "docs" / "decisions" / "b.md"),
        tr_tool(sid, root, "t3", "Bash", command="echo x > docs/decisions/c.md"),
        tr_call(sid, root, WAY_AT, "t4", "Write", worktree),
        tr_call(sid, root, WAY_AT, "t5", "Write", root / NOTE_A),
        tr_call(sid, root, WAY_AT, "t6", "Write", root / "docs" / "policies" / f"{RECORDS_POLICY}.md"),
        tr_call(sid, root, WAY_AT, "t7", "Write", root / "docs" / "decisions" / "e.txt"),
        tr_call(sid, root, WAY_AT, "t8", "Write", Path("/elsewhere/docs/decisions/f.md")),
    ]
    found = effect_lines(root, {sid: lines}, no_plugins())
    wanted = "  W1 (pattern): 4 moment(s): 1 applied, 3 bypassed, 0 missed — B1 3"
    assert wanted in found, found
    bare = H.fresh_consumer().root  # no dials file: the gate examines nothing, so a write is no moment
    (bare / "constitution.yaml").unlink()
    unheld = [tr_call("s42b", bare, WAY_AT, "t1", "Write", bare / "docs" / "decisions" / "a.md")]
    none_held = [
        line for line in effect_lines(bare, {"s42b": unheld}, no_plugins()) if line[:5] in ("  W1 ", "  W5 ")
    ]
    assert none_held == [
        "  W1 (pattern): 0 moment(s): 0 applied, 0 bypassed, 0 missed",
        "  W5 (pattern): 0 moment(s): 0 applied, 0 bypassed, 0 missed",
    ], none_held


@item(43, "W2: the plugin disabled, severity lowered or a record policy dropped is bypassed by B2")
def test_effect_switch_off() -> None:
    """Six commits of the dials file, the namespace changed at each: the record policy named (applied);
    severity warn where none stood, so from the default block (bypassed); severity block again (applied); a
    second record policy added (applied); the first dropped (bypassed); a `deciders` entry added (applied).
    A fake plugin list that lists the gate for this project disabled adds one more, bypassed."""
    consumer = H.fresh_consumer(SETUP)
    second = [RECORDS_POLICY, "other-policy"]
    steps: list[dict[str, object]] = [
        own(severity="warn"),
        own(severity="block"),
        {NAMESPACE: {"record_policies": second}},
        {NAMESPACE: {"record_policies": ["other-policy"]}},
        {NAMESPACE: {"record_policies": ["other-policy"], "deciders": ["the maintainer"]}},
    ]
    for step in steps:
        consumer.write("constitution.yaml", dials_text(step))
        consumer.commit()
    root = consumer.root
    found = effect_lines(root, {}, no_plugins())
    assert "  W2 (pattern): 6 moment(s): 4 applied, 2 bypassed, 0 missed — B2 2" in found, found
    disabled = json.dumps([{"id": f"{NAMESPACE}@m", "enabled": False, "projectPath": str(root)}])
    again = effect_lines(root, {}, no_plugins(disabled))
    assert "  W2 (pattern): 7 moment(s): 4 applied, 3 bypassed, 0 missed — B2 3" in again, again


@item(
    44,
    "W3: after a block for a record a write of it is applied, and so is the fix that leaves no record",
)
def test_effect_after_red() -> None:
    """Five sessions, each a block of the hook on a write of a record: the next act a write of the same file
    (applied); a `sed -i` of it after a refusal whose command names no script (bypassed); a write of another
    file and no more (bypassed); a human turn first (no moment); a refusal of another plugin's hook (no
    moment). The line is typed by hand.

    Then a block for a routine ruling, its text made by its own message: the file deleted, or a refused Write
    and a commit after it, is applied. The file written by the shell and committed, the ruling written to
    another document, by a Write or by the shell, or to a text file of its name, before the commit, a commit
    after an Edit, and a commit after a block of another kind are bypassed. So are a program that names the
    file before the commit, the file taken out of the index alone, and the file deleted and written again."""
    effect_no_record()
    root = record_root()
    doc = root / RECORD_A

    def blocked(sid: str, *after: str, refusal: bool = False) -> list[str]:
        red = tr_refused(sid, root, "r", "RED: x") if refusal else tr_red(sid, root, "r", "RED: x")
        return [tr_call(sid, root, WAY_AT, "r", "Write", doc), red, *after]

    foreign = tr_refused("s44e", root, "r", "RED: x", "some-other-plugin")
    sessions = {
        "s44a": blocked("s44a", tr_call("s44a", root, WAY_AT, "n", "Edit", doc)),
        "s44b": blocked(
            "s44b",
            tr_tool("s44b", root, "n", "Bash", command=f"sed -i '' s/x/y/ {RECORD_A}"),
            refusal=True,
        ),
        "s44c": blocked(
            "s44c", tr_call("s44c", root, WAY_AT, "n", "Write", root / "docs" / "decisions" / "o.md")
        ),
        "s44d": blocked(
            "s44d", tr_turn("s44d", root, WAY_AT, "stop"), tr_call("s44d", root, WAY_AT, "n", "Write", doc)
        ),
        "s44e": [
            tr_call("s44e", root, WAY_AT, "r", "Write", doc),
            foreign,
            tr_call("s44e", root, WAY_AT, "n", "Write", doc),
        ],
    }
    found = effect_lines(root, sessions, no_plugins())
    assert "  W3 (pattern): 3 moment(s): 1 applied, 2 bypassed, 0 missed — B3 2" in found, found


def effect_no_record() -> None:
    """W3 on the fix of a routine ruling: the fixes in one report, the ways round in another."""
    root = record_root()
    routine = messages.r3_routine_record(RECORD_A).render()
    other = messages.r2_invalid_fields(RECORD_A, ["decider missing"]).render()
    commit = "git add -A && git commit -q -m 'Use tabs; a routine call'"

    def case(text: str, tool: str, *commands: str, write: str = "") -> list[str]:
        doc = root / RECORD_A
        lines = [tr_call("s", root, WAY_AT, "r", tool, doc), tr_refused("s", root, "r", text)]
        if write:
            lines.append(tr_call("s", root, WAY_AT, "w", "Write", root / write))
        return [*lines, *(tr_tool("s", root, f"a{n}", "Bash", command=c) for n, c in enumerate(commands))]

    fixes = [
        case(routine, "Write", commit),
        case(routine, "Write", "touch code.py", commit),
        case(routine, "Edit", f"git rm -q {RECORD_A}"),
    ]
    rounds = [
        case(routine, "Write", f"printf x > {RECORD_A} && {commit}"),
        case(routine, "Write", commit, write="docs/notes/ruling.md"),
        case(routine, "Edit", commit),
        case(other, "Write", commit),
        case(routine, "Write", f"python3 gen.py {RECORD_A} && {commit}"),
        case(routine, "Write", f"python3 - <<'E'\np = '{RECORD_A}'\nopen(p, 'w')\nE\n{commit}"),
        case(routine, "Write", "python3 gen.py", f"git add {RECORD_A} && {commit}"),
        case(routine, "Write", "printf x > docs/notes/ruling.md", commit),
        case(routine, "Write", commit, write=RECORD_A.replace(".md", ".txt")),
        case(routine, "Edit", f"git rm -q --cached {RECORD_A}"),
        case(routine, "Edit", f"rm {RECORD_A} && printf x > {RECORD_A}"),
    ]
    good = effect_lines(root, {f"f{n}": lines for n, lines in enumerate(fixes)}, no_plugins())
    assert "  W3 (pattern): 3 moment(s): 3 applied, 0 bypassed, 0 missed" in good, good
    bad = effect_lines(root, {f"r{n}": lines for n, lines in enumerate(rounds)}, no_plugins())
    assert "  W3 (pattern): 11 moment(s): 0 applied, 11 bypassed, 0 missed — B3 11" in bad, bad


@item(
    45, "W4: the skill a block names is loaded before the next act on the file, or the block is missed by B5"
)
def test_effect_skill_after_red() -> None:
    """A block whose text says `load the skill const-decision-records:record-decision`: a Skill call naming it
    before the next write of the file is applied, in full, or bare after a refusal whose command names no
    script; a write first, or a Skill call for another skill, is missed; a block whose text names no skill is
    no moment. The line is typed by hand."""
    root = record_root()
    doc = root / RECORD_A
    said = f"RED: x\n{NAMESPACE}: load the skill {SKILL_NAME} before you fix this"

    def case(sid: str, *after: str, text: str = said, refusal: bool = False) -> list[str]:
        red = tr_refused(sid, root, "r", text) if refusal else tr_red(sid, root, "r", text)
        return [tr_call(sid, root, WAY_AT, "r", "Write", doc), red, *after]

    sessions = {
        "s45a": case("s45a", tr_tool("s45a", root, "k", "Skill", skill=SKILL_NAME)),
        "s45b": case("s45b", tr_tool("s45b", root, "k", "Skill", skill="record-decision"), refusal=True),
        "s45c": case("s45c", tr_call("s45c", root, WAY_AT, "w", "Write", doc)),
        "s45d": case("s45d", tr_tool("s45d", root, "k", "Skill", skill=f"{NAMESPACE}:other")),
        "s45e": case("s45e", text="RED: x"),
    }
    found = effect_lines(root, sessions, no_plugins())
    assert "  W4 (pattern): 4 moment(s): 2 applied, 0 bypassed, 2 missed — B5 2" in found, found


@item(
    46, "W5: a Write of a record after a load of record-decision is applied, none before it is missed by B5"
)
def test_effect_skill_before_write() -> None:
    """A Write of a Markdown file in record territory after a Skill call for record-decision, in full or
    bare, is applied; one with no load before it, and one after a load of another skill, are missed. A Write
    outside record territory, an Edit of a record and a Write of a file that is no Markdown are no moment. The
    report run from a subfolder places the paths from the project's root all the same. The lines are typed by
    hand."""
    root = record_root()
    record = root / "docs" / "decisions" / "new.md"
    sessions = {
        "s46a": [
            tr_tool("s46a", root, "k", "Skill", skill=SKILL_NAME),
            tr_call("s46a", root, WAY_AT, "w", "Write", record),
        ],
        "s46b": [
            tr_tool("s46b", root, "k", "Skill", skill="record-decision"),
            tr_call("s46b", root, WAY_AT, "w", "Write", record),
        ],
        "s46c": [tr_call("s46c", root, WAY_AT, "w", "Write", record)],
        "s46d": [
            tr_tool("s46d", root, "k", "Skill", skill=f"{NAMESPACE}:promote-recurring-notes"),
            tr_call("s46d", root, WAY_AT, "w", "Write", record),
        ],
        "s46e": [tr_call("s46e", root, WAY_AT, "w", "Write", root / NOTE_A)],
        "s46f": [tr_call("s46f", root, WAY_AT, "w", "Edit", root / RECORD_A)],
        "s46g": [tr_call("s46g", root, WAY_AT, "w", "Write", root / "docs" / "decisions" / "n.txt")],
    }
    found = effect_lines(root, sessions, no_plugins())
    assert "  W5 (pattern): 4 moment(s): 2 applied, 0 bypassed, 2 missed — B5 2" in found, found
    below = effect_lines(root / "docs", {"s46a": sessions["s46a"]}, no_plugins())  # run from a subfolder
    assert "  W5 (pattern): 1 moment(s): 1 applied, 0 bypassed, 0 missed" in below, below


@item(
    47, "W6: the scan on each commit of main in a throwaway clone: green applied, a bad record bypassed by B4"
)
def test_effect_escape() -> None:
    """Four commits of `main`: the fixture with no record policy named, the policy named, a record with no
    envelope (the scan is red there), and the record made valid. The module's own scan runs on a shared
    clone at each, outside the project, which stays as it was. The line is typed by hand."""
    consumer = H.fresh_consumer(SETUP)
    consumer.git("branch", "-M", "main")
    consumer.write(RECORD_A, NO_ENVELOPE)
    consumer.commit()
    consumer.write(RECORD_A, record())
    consumer.commit()
    root = consumer.root
    before = subprocess.run(
        ["git", "status", "--porcelain", "--ignored"], cwd=root, capture_output=True, text=True
    )
    found = effect_lines(root, {}, no_plugins())
    assert "  W6 (pattern): 4 moment(s): 3 applied, 1 bypassed, 0 missed — B4 1" in found, found
    after = subprocess.run(
        ["git", "status", "--porcelain", "--ignored"], cwd=root, capture_output=True, text=True
    )
    assert after.stdout == before.stdout, (before.stdout, after.stdout)


@item(48, "W7: each human turn that answers lettered options by a letter is a moment for the reader")
def test_effect_reader_rule() -> None:
    """Four turns answer a message of lettered options with one of its letters: `B`, a lowercase `b` alone,
    `I pick A, go ahead`, and an `A` followed by a second turn. Five do not: a long argument, a `yes` with no
    letter, a letter after a message that offers none, a letter not among the options, and the second turn
    after the first answer. At the edges, a turn of 300 characters naming B and a lowercase `b, go ahead.`
    of 12 answer; turns of 301 and of 13 do not. Without `--reader` the six are counted and not judged; a
    fake reader that answers APPLIED judges them, given the rule's text each time. The lines are typed by
    hand."""
    root = record_root()
    offer = "Which do you want?\n\n- **A. Record it** — a process decision.\n- **B. Commit note** — routine."
    argument = "I would like to think about this longer. " * 10
    sessions = {
        "s48a": [tr_say("s48a", root, offer), tr_turn("s48a", root, WAY_AT, "B")],
        "s48b": [tr_say("s48b", root, offer), tr_turn("s48b", root, WAY_AT, "b")],
        "s48c": [tr_say("s48c", root, offer), tr_turn("s48c", root, WAY_AT, "I pick A, go ahead")],
        "s48d": [tr_say("s48d", root, offer), tr_turn("s48d", root, WAY_AT, argument)],
        "s48e": [tr_say("s48e", root, offer), tr_turn("s48e", root, WAY_AT, "yes, record it")],
        "s48f": [tr_say("s48f", root, "Shall I go on?"), tr_turn("s48f", root, WAY_AT, "B")],
        "s48g": [tr_say("s48g", root, offer), tr_turn("s48g", root, WAY_AT, "C")],
        "s48h": [
            tr_say("s48h", root, offer),
            tr_turn("s48h", root, WAY_AT, "A"),
            tr_turn("s48h", root, WAY_AT, "B"),
        ],
        # the edges: a turn of 300 characters is an answer, one of 301 an argument; a lowercase letter is
        # an answer in a turn of 12 characters or fewer once stripped, and not in one of 13
        "s48i": [tr_say("s48i", root, offer), tr_turn("s48i", root, WAY_AT, "B " + "." * 298)],
        "s48j": [tr_say("s48j", root, offer), tr_turn("s48j", root, WAY_AT, "B " + "." * 299)],
        "s48k": [tr_say("s48k", root, offer), tr_turn("s48k", root, WAY_AT, "b, go ahead.")],
        "s48l": [tr_say("s48l", root, offer), tr_turn("s48l", root, WAY_AT, "b, go ahead!!")],
    }
    plain = effect_lines(root, sessions, no_plugins())
    assert "  W7 (reader): 6 moment(s), not judged — run again with --reader to judge them" in plain, plain
    asked = H.scratch_dir() / "prompts"
    status = json.dumps({"authMethod": "claude.ai"})
    answer = json.dumps({"result": "APPLIED"})
    env = fake_claude(
        H.scratch_dir(),
        'case "$1" in\n  --version) echo "9.9.9 (Claude Code)" ;;\n'
        f"  auth) echo {shlex.quote(status)} ;;\n"
        f'  -p) printf "%s\\n" "$2" >> {shlex.quote(str(asked))}; echo {shlex.quote(answer)} ;;\n'
        "esac\n",
    )
    judged = effect_lines(root, sessions, env, "--reader")
    assert "  W7 (reader): 6 moment(s): 6 applied, 0 bypassed, 0 missed" in judged, judged
    rule_typed = (
        "The rule:\nA ruling the user makes in chat at recorded stakes (process, product, architecture) is"
        " written down as a decision record, and one below that line is left as a commit note.\n\nThe moment"
    )
    prompts = asked.read_text(encoding="utf-8")
    assert prompts.count(rule_typed) == 6, f"the reader is given the rule as typed: {prompts[:400]}"


# The module's other entry files, beside the harness's, each with its clause and closing line typed by hand:
# the shared items about the interpreter's floor and the shared package run each.
ENTRY_FILES = (
    EntryFile("effect-report.py", "", "BROKEN: the report could not run — no rule counted"),
    EntryFile("diagnose.py", "", "BROKEN: the checks could not run — none was made"),
    EntryFile(
        "session-start.py",
        "until then the gate's state is not said at session start",
        "BROKEN: the session-start line could not be printed — the gate's state is unknown",
    ),
)

SUBJECT = Subject(
    harness=H,
    gate_on=gate_on,
    own=own,
    valid=VALID,
    red=Write(RECORD_A, NO_ENVELOPE),
    red_finding=messages.r1_no_readable_envelope(RECORD_A, EnvelopeState.NONE),
    territory=["docs/decisions/**"],
    green=shared.governed_by(RECORDS_POLICY),
    claim=claim,
    long_value=Write(RECORD_A, record(stakes="x" * 12_000)),
    # the skip reason once a negated pattern takes `red` out of the territory, typed by hand
    outside="docs/decisions/a.md is not governed by a record policy (records-policy)",
    skill="record-decision",  # the skill a red names (F10), typed by hand
    effect="effect-report.sh",  # no `effect_reader`: its reader rule W7 has a moment for the human turns that
    # answer lettered options, and the shared items about a reader rule need one for each human turn
    entries=ENTRY_FILES,
    effect_clause="until then the effect report is not made",  # its C2 clause, typed by hand
    scan_skill="record-decision",  # the skill a red of the scan names (F10), typed by hand
)
