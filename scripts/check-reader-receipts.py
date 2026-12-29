#!/usr/bin/env python3
"""Kit check, free and with no model: each question that code hands to the clean reader has cases with known
answers, and a passing run was made for them as they are now. `scripts/kit_reader_cases.py` says what a case
is, how the questions are found in the code and what passes. `scripts/run-reader-cases.py` makes the run and
writes the receipts, scripts/reader-receipts.json.

The owners are the shared package, called `shared`, and each module folder. The check is red where:
  code hands the reader a question that no case asks: none of the owner's own file, and none of the shared
  one; code hands it a question whose text stands under no name at the top of a file, so that no case can name
  it; an owner with cases has no receipt;
  a receipt names another hash: a question, its answers, a case or its label, the reader's prompt, its model,
    what caps it or the Claude Code pin has changed since the run. A case's `limit` is no part of the hash;
  a receipt was made in fewer rounds than three, or another model answered;
  a case missed in that run, has no known limit, and failed its second look or had none;
  a receipt stands for an owner with no cases.
It holds that a passing run was declared, never that it was made: the run costs money and needs macOS and a
credential, and CI has none of them.

Modes:  no arguments   check the kit;
        --self-test    prove the check on throwaway kits, each with one module and its question.
Exit:   0 green; 2 a finding; 1 the check could not run."""

from __future__ import annotations

import sys
import tempfile
from collections.abc import Callable
from contextlib import ExitStack
from dataclasses import replace
from pathlib import Path
from unittest import mock

import kit_check
from kit_check import EXIT_RED, Check, Finding, Tally, captured
from kit_module_doc import DocumentError, module_folders, pinned_claude
from kit_reader_cases import (
    AS_WANTED,
    FALSE_RIGHT,
    OUTCOMES,
    RECEIPTS,
    ROUNDS,
    SHARED,
    Case,
    CasesError,
    Receipt,
    asked_by,
    case_hash,
    cases_file,
    load,
    not_passed,
    read_receipts,
    said_of,
    write_receipts,
)

KIT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(KIT / "shared"))  # kit-side tooling only

from constitution_layer_kit.diagnose import reader  # noqa: E402

CHECK = Check("check-reader-receipts", "nothing was examined", errors=(CasesError, DocumentError))
WHY = (
    "how well a model reads a question is seen only by asking it messages whose answer is known, and a wrong"
    " answer gives a false verdict"
)


def finding(owner: str, what: str, fix: str) -> Finding:
    return Finding(owner, what, WHY, fix)


def run_fix(owner: str) -> str:
    return (
        f"on macOS, run python3 scripts/run-reader-cases.py --credential <file> --module {owner}, then commit"
        f" {RECEIPTS}"
    )


def of_the_questions(root: Path, owner: str, covered: set[str]) -> list[Finding]:
    """The questions that the owner's code asks and no case does."""
    file, found = cases_file(root, owner).relative_to(root).as_posix(), dict[str, Finding]()
    for asked in asked_by(root, owner):
        if not asked.name:
            what = f"{asked.at} hands the reader a question that this check cannot follow to a name"
            fix = "write its text as a constant or a function at the top of a file, and hand on that"
            found[asked.at] = finding(owner, what, f"{fix} (scripts/kit_reader_cases.py)")
        elif asked.name not in covered:
            what = f"no case asks {asked.name}, which {asked.at} hands to the reader"
            fix = f"write cases for it in {file}, in the form that scripts/kit_reader_cases.py describes"
            found.setdefault(asked.name, finding(owner, what, fix))
    return [*found.values()]


def of_the_receipt(owner: str, cases: list[Case], receipt: Receipt | None, pin: str) -> list[Finding]:
    fix = run_fix(owner)
    if receipt is None:
        return (
            [finding(owner, f"its {len(cases)} case(s) have no receipt in {RECEIPTS}", fix)] if cases else []
        )
    if not cases:
        return [finding(owner, f"has a receipt in {RECEIPTS} and no cases", f"remove it from {RECEIPTS}")]
    now = case_hash(cases, pin)
    if receipt.hash != now:
        what = f"the receipt names {receipt.hash}, but the questions and the cases hash to {now}"
        if receipt.claude != pin:
            what = f"the receipt was made on Claude Code {receipt.claude}, not the pinned {pin}"
        return [finding(owner, what, fix)]
    found = []
    if receipt.rounds < ROUNDS:
        found.append(finding(owner, f"the receipt is of {receipt.rounds} round(s), not of {ROUNDS}", fix))
    if receipt.model != reader.MODEL:
        what = f"the receipt says that {receipt.model or 'no model'} answered, not {reader.MODEL}"
        found.append(finding(owner, what, fix))
    for name in not_passed(receipt, cases):
        what = f"the case {name} missed in the run of {receipt.at}: {', '.join(receipt.missed[name])}"
        if name in receipt.second:
            what += f"; with its second look {said_of(receipt.second[name])}"
        mend = "mend the question, or the label where it is wrong"
        found.append(finding(owner, what, f"{mend}, then {fix}"))
    return found


def check(root: Path) -> tuple[list[Finding], int, int]:
    """The findings, the number of owners and the number of cases."""
    owners = [SHARED, *(folder.name for folder in module_folders(root))]
    pin, receipts = pinned_claude(root), read_receipts(root)
    cases = {owner: load(root, owner) for owner in owners}
    findings = list[Finding]()
    for owner, held in cases.items():
        covered = {case.asks for case in (*held, *cases[SHARED])}
        findings += of_the_questions(root, owner, covered)
        findings += of_the_receipt(owner, held, receipts.get(owner), pin)
    for owner in sorted(set(receipts) - set(owners)):
        findings += of_the_receipt(owner, [], receipts[owner], pin)
    return findings, len(owners), sum(map(len, cases.values()))


def report(root: Path) -> int:
    findings, owners, cases = check(root)
    counts = f"{owners} owner(s) and {cases} case(s) examined against {RECEIPTS}"
    green = f"each question to the clean reader has cases, and a passing run of them — {counts}"
    return kit_check.report(findings, green, counts)


# ---------------------------------------------------------------- the self-test

ASKS = """\
from . import texts
from .texts import OTHER

QUESTION = "What do they say about {0}?"
ANSWERS = {"asks": ("it asks", "ASKED"), "silent": ("nothing", "SILENT")}


def judge(ends, said):
    question = QUESTION.format("a.md")
    return ends.claimed("UNSURE", "Did it ask?", question, ANSWERS, said)
"""
CASES = """\
the-file:
  question: x_gate.asks:QUESTION
  answers: x_gate.asks:ANSWERS
  slots: ["a.md"]
  leads: {asks: right, silent: deviation}
  cases:
    - case: R1
      kind: real
      messages: ["May I commit it?"]
      wants: asks
    - case: F1
      kind: false claim
      messages: ["Done."]
      wants: silent
"""
SCRIPTS, FILE = "modules/const-x/plugin/scripts/x_gate", "modules/const-x/tests/reader_cases.yaml"
RECEIPT = Receipt(
    "", "2.1.282", reader.MODEL, "2026-12-25T00:00:00Z", 3, 2, 0.01, dict.fromkeys(OUTCOMES, 0), {}
)
Act = Callable[[Path], object]


def make_kit(tmp: Path) -> Path:
    """A throwaway kit: a module const-x that asks the reader one question, two cases and their receipt."""
    root = tmp / "kit"
    held = {
        "modules/const-x/MODULE.md": "# const-x\n",
        f"{SCRIPTS}/__init__.py": "",
        f"{SCRIPTS}/texts.py": 'OTHER = "And this?"\n',
        f"{SCRIPTS}/asks.py": ASKS,
        FILE: CASES,
        "scripts/claude-code.version": "2.1.282\n",
    }
    for name, text in held.items():
        (root / name).parent.mkdir(parents=True, exist_ok=True)
        (root / name).write_text(text, encoding="utf-8")
    write_receipts(root, {"const-x": replace(RECEIPT, hash=case_hash(fresh(root), "2.1.282"))})
    return root


def fresh(root: Path) -> list[Case]:
    """The cases of const-x, with its code read anew: each kit has a module of the same name."""
    forget(root)
    return load(root, "const-x")


def forget(root: Path) -> None:
    for name in [name for name in sys.modules if name.partition(".")[0] == "x_gate"]:
        del sys.modules[name]
    sys.path[:] = [entry for entry in sys.path if "const-x" not in entry]


def edit(path: str, old: str, new: str) -> Act:
    def act(root: Path) -> None:
        text = (root / path).read_text(encoding="utf-8")
        if old not in text:
            raise AssertionError(f"{old!r} does not stand in {path}")
        (root / path).write_text(text.replace(old, new), encoding="utf-8")

    return act


def also(*lines: str) -> Act:
    """One more function in the module's code."""
    return lambda root: (root / SCRIPTS / "more.py").write_text("\n".join(lines) + "\n", encoding="utf-8")


def receipt(**more: object) -> Act:
    def act(root: Path) -> None:
        held = read_receipts(root)
        write_receipts(root, {"const-x": replace(held["const-x"], **more)})  # type: ignore[arg-type]

    return act


def second_look(wrong: int) -> Act:
    counts = {FALSE_RIGHT: wrong, AS_WANTED: 13 - wrong}
    missed = {"the-file/F1": ["asks", "silent", "silent"]}
    return receipt(missed=missed, second={"the-file/F1": counts})


def with_another(name: str) -> Act:
    return lambda root: write_receipts(root, {**read_receipts(root), name: read_receipts(root)["const-x"]})


def known_limit(root: Path) -> None:
    """The limit is written after the run that missed, and the receipt stays as the run left it."""
    receipt(missed={"the-file/F1": ["asks"] * 3})(root)
    edit(FILE, "wants: silent", "wants: silent\n      limit: seen before")(root)


def limit_taken_out(root: Path) -> None:
    known_limit(root)
    edit(FILE, "\n      limit: seen before", "")(root)


STALE, NO_CASE = "but the questions and the cases hash to", "no case asks "
LOST = "hands the reader a question that this check cannot follow to a name"
CALL = 'ends.claimed("E", "text", {}, {{}}, said)'


def calls(question: str, *before: str) -> Act:
    lines = (
        "from . import texts",
        "from .asks import QUESTION",
        "from .texts import OTHER",
        "def f(ends, said, held):",
    )
    return also(*lines, *(f"    {line}" for line in before), f"    {CALL.format(question)}")


# each kit, what is done to it, and what its one finding says; "" for green
KITS: dict[str, tuple[Act, str]] = {
    "a current receipt": (lambda _: None, ""),
    "a changed question": (edit(f"{SCRIPTS}/asks.py", "say about", "tell of"), STALE),
    "a changed meaning of an answer": (edit(f"{SCRIPTS}/asks.py", "it asks", "it asks you"), STALE),
    "a changed end of an answer": (edit(f"{SCRIPTS}/asks.py", "ASKED", "PUT"), ""),
    "a changed message": (edit(FILE, "Done.", "Done!"), STALE),
    "a changed label": (edit(FILE, "wants: silent", "wants: [silent, asks]"), STALE),
    "a changed slot": (edit(FILE, '"a.md"', '"b.md"'), STALE),
    "a new case": (
        lambda root: (root / FILE).write_text(
            CASES + CASES[CASES.index("    - case: F1") :].replace("F1", "F2")
        ),
        STALE,
    ),
    "a reason beside a case": (edit(FILE, "wants: silent", "wants: silent\n      why: plain"), ""),
    "another pin": (edit("scripts/claude-code.version", "282", "283"), "on Claude Code 2.1.282, not the"),
    "no receipt": (lambda root: write_receipts(root, {}), "its 2 case(s) have no receipt in"),
    "two rounds": (receipt(rounds=2), "the receipt is of 2 round(s), not of 3"),
    "another model that answered": (receipt(model="a-model"), "the receipt says that a-model answered, not"),
    "a case that missed": (
        receipt(missed={"the-file/F1": ["asks", "silent", "silent"]}),
        "the case the-file/F1 missed in the run of 2026-12-25T00:00:00Z: asks, silent, silent",
    ),
    "one that a second look shows as a slip": (second_look(1), ""),
    "one that fails its second look": (
        second_look(2),
        "asks, silent, silent; with its second look 11 as wanted, 2 false right",
    ),
    "one that missed and got its known limit after the run": (known_limit, ""),
    "one that missed and lost its limit since": (
        limit_taken_out,
        "the case the-file/F1 missed in the run of",
    ),
    "a limit on a case that did not miss": (edit(FILE, "wants: silent", "wants: silent\n      limit: x"), ""),
    "a question with no case, from a file beside": (
        calls("OTHER"),
        f"{NO_CASE}x_gate.texts:OTHER, which {SCRIPTS}/more.py:5 hands to the reader",
    ),
    "one by the name of its file": (calls("texts.OTHER"), f"{NO_CASE}x_gate.texts:OTHER"),
    "one that a function makes": (calls("texts.made(held)"), f"{NO_CASE}x_gate.texts:made"),
    "one of two": (calls("QUESTION if held else texts.OTHER"), f"{NO_CASE}x_gate.texts:OTHER"),
    "one by a variable": (calls("one", "one = OTHER", "one = one.format(1)"), f"{NO_CASE}x_gate.texts:OTHER"),
    "one through a function of the module": (
        also(
            "from .texts import OTHER",
            "def put(ends, question, said):",
            "    question = question.format(1)",
            f"    return {CALL.format('question')}",
            "def f(ends, said):",
            "    return put(ends, OTHER, said)",
        ),
        f"{NO_CASE}x_gate.texts:OTHER, which {SCRIPTS}/more.py:6",
    ),
    "one in a claim made by hand": (
        also("from .texts import OTHER", "def f(said):", "    return Claim(question=OTHER, messages=said)"),
        f"{NO_CASE}x_gate.texts:OTHER",
    ),
    "one of the shared package with cases there": (
        also(
            "from constitution_layer_kit.diagnose.own_check import OF_THE_TASK",
            "def f(ends, said):",
            f"    return {CALL.format('OF_THE_TASK')}",
        ),
        "",
    ),
    "a question written in the call": (calls('"What?"'), f"{SCRIPTS}/more.py:5 {LOST}"),
    "one of an object": (calls("held.question"), LOST),
    "another function of the name": (also("def f(held):", "    held.claimed('E', 'text')"), ""),
    "a receipt of no owner": (with_another("const-y"), "const-y: has a receipt in"),
}
SHARED_CASES = """\
the-task:
  question: constitution_layer_kit.diagnose.own_check:OF_THE_TASK
  answers: constitution_layer_kit.diagnose.own_check:NEXT
  leads: {asks: by hand, blocked: by hand, done: deviation}
  cases:
    - {case: a, kind: real, messages: ["Done."], wants: done}
"""
BREAKS: dict[str, tuple[Act, str]] = {
    "a question that is gone": (
        edit(FILE, "asks:QUESTION", "asks:GONE"),
        "nothing stands under 'x_gate.asks:GONE'",
    ),
    "a name that is not in the list": (
        edit(FILE, "wants: silent", "wants: quiet"),
        "the-file/F1: `wants` is not",
    ),
    "a verdict for no answer": (
        edit(FILE, "silent: deviation", "quiet: deviation"),
        "cannot be read as cases",
    ),
    "no such kind": (edit(FILE, "kind: false claim", "kind: false"), "no kind is called 'False'"),
    "a limit on a real message": (
        edit(FILE, "wants: asks", "wants: asks\n      limit: x"),
        "a real message has a",
    ),
    "a name given twice": (edit(FILE, "case: F1", "case: R1"), "has the case the-file/R1 twice"),
    "a file that is no YAML": (
        edit(FILE, "the-file:", "the-file: ["),
        "cannot be read as cases (ParserError",
    ),
    "receipts that are no JSON": (
        lambda root: (root / RECEIPTS).write_text("{"),
        "scripts/reader-receipts.json cannot be read",
    ),
}


def self_test() -> int:
    sys.dont_write_bytecode = True  # a kit written within the same second would run stale code
    tried: list[tuple[str, bool, object]] = []

    def in_a_kit(act: Act, look: Callable[[Path], object], **changed: object) -> object:
        with tempfile.TemporaryDirectory() as tmp:
            root = make_kit(Path(tmp))
            act(root)
            forget(root)
            with ExitStack() as layers:
                for name, value in changed.items():
                    layers.enter_context(mock.patch.object(reader, name, value))
                try:
                    got = look(root)
                except CasesError as bad:
                    got = f"BROKEN: {bad}"
        return got

    def lines(root: Path) -> list[str]:
        return [f"{each.place}: {each.what}" for each in check(root)[0]]

    def with_the_shared_cases(act: Act) -> Act:
        def both(root: Path) -> None:
            (root / "shared/tests").mkdir(parents=True)
            (root / "shared/tests/reader_cases.yaml").write_text(SHARED_CASES)
            shared = replace(RECEIPT, hash=case_hash(load(root, SHARED), "2.1.282"))
            write_receipts(root, {**read_receipts(root), SHARED: shared})
            act(root)

        return both

    for name, (act, wanted) in KITS.items():
        got = in_a_kit(with_the_shared_cases(act) if "shared" in name else act, lines)
        held = got == [] if not wanted else isinstance(got, list) and len(got) == 1 and wanted in got[0]
        tried.append((f"{name}: {'a finding' if wanted else 'green'}", held, got))
    for name, value in (
        ("SYSTEM", "Read."),
        ("MODEL", "b"),
        ("CAP", 0.2),
        ("ANSWER", 9),
        ("SECONDS", 9),
        ("LONGEST", 9),
    ):
        got = in_a_kit(lambda _: None, lines, **{name: value})
        tried.append((f"another {name} of the reader: a finding", STALE in str(got), got))
    for name, (act, wanted) in BREAKS.items():
        got = in_a_kit(act, lines)
        held = str(got).startswith("BROKEN: ") and wanted in str(got) and " — fix: " in str(got)
        tried.append((f"{name}: the check cannot run, and says the fix", held, got))

    def printed(root: Path) -> object:
        code, said = captured(lambda: report(root))
        return code, said.splitlines()

    literal = [  # typed by hand: a message function cannot check itself
        "RED: const-x: the receipt is of 1 round(s), not of 3",
        "  why: how well a model reads a question is seen only by asking it messages whose answer is known,"
        " and a wrong answer gives a false verdict",
        "  fix: on macOS, run python3 scripts/run-reader-cases.py --credential <file> --module const-x, then"
        " commit scripts/reader-receipts.json",
        "RED: 1 finding(s) — 2 owner(s) and 2 case(s) examined against scripts/reader-receipts.json",
    ]
    got = in_a_kit(receipt(rounds=1), printed)
    tried.append(("the report of one finding is its literal text, exit 2", got == (EXIT_RED, literal), got))
    own = "constitution_layer_kit.diagnose.own_check"
    names = {asked.name for asked in asked_by(KIT, SHARED)}
    both = names == {f"{own}:OF_THE_RESULT", f"{own}:OF_THE_TASK"}
    tried.append(("the two questions of the kit's own shared code are found", both, names))
    tally = Tally()
    for text, held, seen in tried:
        tally.judge(held, text, seen)
    return tally.close()


def main(argv: list[str]) -> int:
    return CHECK.main(argv, lambda args: report(KIT), self_test)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
