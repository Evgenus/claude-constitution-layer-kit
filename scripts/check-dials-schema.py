#!/usr/bin/env python3
"""Kit check: the kit's own constitution.yaml is valid against the kernel's dials schema,
docs/constitution/schemas/constitution.schema.json, checked by a real validator — the jsonschema library,
a development dependency of the kit only, never of a module (decision dec-0018-dials-schema).

Every gate reads its own keys by hand at each read; this check reads the whole file against the
whole schema once, so a key no gate reads is held too. The schema itself is checked against its
draft first. The file is read with PyYAML's safe loader, anchors and aliases resolved.

Modes:  no arguments   check the kit's constitution.yaml;
        --self-test    prove the check on throwaway files: a valid file green; an empty
                       root_policy, a module_prefix that is absent or ends in no '-', a territory that
                       is not a list and a namespace that is not a mapping each a finding; the
                       report of one finding as literal lines with exit 2; a file that is not YAML,
                       an absent file and a schema that breaks its draft each a BROKEN line. One case
                       is of the frame, for every check: a self-test with a failed case is red.
Exit:   0 green; 2 a finding; 1 the check could not run.
"""

from __future__ import annotations

import json
import sys
import tempfile
from pathlib import Path
from typing import Any

import kit_check
from kit_check import EXIT_RED, Broken, Check, Finding, Tally, captured, tell

CHECK = Check("check-dials-schema", "0 keys examined")
try:
    import jsonschema
    import yaml
except ImportError as missing:
    fix = "python3 -m pip install jsonschema pyyaml"
    sys.exit(CHECK.broken(f"{missing.name} is not installed — fix: {fix}"))

KIT = Path(__file__).resolve().parent.parent
DIALS = "constitution.yaml"
SCHEMA = "docs/constitution/schemas/constitution.schema.json"
ALIGN = "allows, or change the schema with the kernel text it encodes"
WHY = "the kit's dials file is the kernel's first consumer, and a key no gate reads is held by nothing else"


def finding(where: str, what: str) -> Finding:
    return Finding(f"{DIALS}: {where}", what, WHY, f"change {where} to what {SCHEMA} {ALIGN}")


def load(dials: Path, schema: Path) -> tuple[Any, dict[str, Any]]:
    if not dials.is_file():
        raise Broken(f"no {DIALS} at {dials.parent} — fix: run the check from a clone of the kit")
    try:
        data = yaml.safe_load(dials.read_text(encoding="utf-8"))
    except (yaml.YAMLError, UnicodeDecodeError) as bad:
        raise Broken(f"{DIALS} is not YAML ({str(bad).splitlines()[0]}) — fix: repair the file") from bad
    try:
        rules = json.loads(schema.read_text(encoding="utf-8"))
    except (OSError, ValueError) as bad:
        raise Broken(f"{SCHEMA} cannot be read as JSON ({bad}) — fix: restore the schema") from bad
    if not isinstance(rules, dict):
        raise Broken(f"{SCHEMA} is not a JSON object — fix: restore the schema")
    try:
        jsonschema.validators.validator_for(rules).check_schema(rules)
    except jsonschema.SchemaError as bad:
        raise Broken(f"{SCHEMA} breaks its own draft ({bad.message}) — fix: repair the schema") from bad
    return data, rules


def check(dials: Path, schema: Path) -> tuple[list[Finding], int]:
    data, rules = load(dials, schema)
    validator = jsonschema.validators.validator_for(rules)(rules)
    findings = [
        finding("/".join(str(p) for p in error.absolute_path) or "the file", error.message)
        for error in sorted(validator.iter_errors(data), key=lambda e: [str(p) for p in e.absolute_path])
    ]
    keys = len(data) if isinstance(data, dict) else 0
    return findings, keys


def report(findings: list[Finding], keys: int) -> int:
    counts = f"{keys} top-level key(s) examined against {SCHEMA}"
    return kit_check.report(
        findings, f"{DIALS} is valid against the kernel's dials schema — {counts}", counts
    )


def self_test() -> int:
    """Red→green on throwaway files against the kit's own schema: a valid file is green; an empty
    root_policy, a module_prefix that is absent or ends in no '-', a territory that is not a list and a
    namespace that is not a mapping are one finding each; the report of one finding is its literal text,
    exit 2; a file that is not YAML, an absent file and a schema that breaks its draft are each a teaching
    BROKEN line. One case more is of the frame, for every check: a self-test with a failed case is red."""
    schema = KIT / SCHEMA
    valid = (
        "root_policy: docs/policies/root.md\nmodule_prefix: const-\nroot:\n  territory:\n"
        "    - docs/policies/**\nconst-x:\n  a: 1\n"
    )
    cases = {
        "a valid file is green": (valid, []),
        "an empty root_policy is a finding": (valid.replace("docs/policies/root.md", "''"), ["root_policy"]),
        "an absent module_prefix is a finding": (
            valid.replace("module_prefix: const-\n", ""),
            ["the file"],
        ),
        "a module_prefix that ends in no '-' is a finding": (
            valid.replace("module_prefix: const-", "module_prefix: const"),
            ["module_prefix"],
        ),
        "a territory that is not a list is a finding": (
            valid.replace("  territory:\n    - docs/policies/**\n", "  territory: docs/policies/**\n"),
            ["root/territory"],
        ),
        "a namespace that is not a mapping is a finding": (
            valid.replace("const-x:\n  a: 1\n", "const-x: 3\n"),
            ["const-x"],
        ),
    }
    tally = Tally()
    for name, (text, wanted) in cases.items():
        with tempfile.TemporaryDirectory() as tmp:
            dials = Path(tmp) / DIALS
            dials.write_text(text, encoding="utf-8")
            got = [f.place.removeprefix(f"{DIALS}: ") for f in check(dials, schema)[0]]
        ok = got == wanted
        tally.judge(ok, name, got)
    report_lines = [  # typed by hand: a message function cannot check itself
        "RED: constitution.yaml: root_policy: '' should be non-empty",
        f"  why: {WHY}",
        f"  fix: change root_policy to what {SCHEMA} {ALIGN}",
        f"RED: 1 finding(s) — 4 top-level key(s) examined against {SCHEMA}",
    ]
    with tempfile.TemporaryDirectory() as tmp:
        dials = Path(tmp) / DIALS
        dials.write_text(valid.replace("docs/policies/root.md", "''"), encoding="utf-8")
        code, said = captured(lambda: report(*check(dials, schema)))
    ok = code == EXIT_RED and said.splitlines() == report_lines
    tally.judge(ok, "the report of one finding is its literal text, exit 2", said)
    broken_cases: list[tuple[str, str | None, bool, str]] = [
        ("a file that is not YAML", "a: [1, 2\n", False, "is not YAML"),
        ("an absent file", None, False, "no constitution.yaml"),
        ("a schema that breaks its draft", valid, True, "breaks its own draft"),
    ]
    for name, body, broken_schema, said in broken_cases:
        with tempfile.TemporaryDirectory() as tmp:
            dials, bad = Path(tmp) / DIALS, Path(tmp) / "schema.json"
            if body is not None:
                dials.write_text(body, encoding="utf-8")
            bad.write_text(json.dumps({"$schema": "https://json-schema.org/draft/2020-12/schema", "type": 3}))
            try:
                check(dials, bad if broken_schema else schema)
                ok = False
            except Broken as broken:
                ok = said in str(broken) and "fix:" in str(broken)
        tally.judge(ok, f"{name} is a teaching BROKEN line")
    closed, printed = captured(lambda: tell([("a", True), ("b", False)]))
    red = closed == EXIT_RED and printed.splitlines() == ["[ok] a", "[FAIL] b", "1/2 cases green"]
    tally.judge(red, "the frame: a self-test with a failed case is red, its count told", printed)
    # every self-test's exit rests on that one, this one's too, so it is not left to the tally to say
    return tally.close() if red else EXIT_RED


def main(argv: list[str]) -> int:
    return CHECK.main(argv, lambda args: report(*check(KIT / DIALS, KIT / SCHEMA)), self_test)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
