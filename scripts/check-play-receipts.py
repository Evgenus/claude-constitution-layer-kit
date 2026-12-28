#!/usr/bin/env python3
"""Kit check, free and on any system: a whole play on macOS, `scripts/play-diagnosis.py`, was made of what
each diagnosis runs as it is now. The play writes the receipts, scripts/play-receipts.json.
`scripts/kit_play_receipts.py` says who their owners are, what a hash covers and what it does not.

The check is red where:
  `shared`, or a module with a diagnosis, has no receipt;
  a receipt is stale: it names another Claude Code than the pin, or another hash than its files have now;
  a receipt counts a try that did not hold;
  a receipt stands for an owner that is gone.
It holds that a play was declared, never that it was made: the play needs macOS, and CI runs on Linux.

Modes:  no arguments   check the kit;
        --self-test    prove the check, and the writing of the receipts with the play itself faked, on
                       throwaway kits.
Exit:   0 green; 2 a finding; 1 the check could not run."""

from __future__ import annotations

import importlib.util
import sys
import tempfile
from collections.abc import Callable, Sequence
from dataclasses import replace
from pathlib import Path
from types import ModuleType, SimpleNamespace
from unittest import mock

import kit_check
from kit_check import EXIT_BROKEN, EXIT_GREEN, EXIT_RED, Check, Finding, Tally, captured
from kit_module_doc import DocumentError, pinned_claude
from kit_play_receipts import (
    PLAY,
    RECEIPTS,
    SHARED,
    PlayError,
    Receipt,
    diagnosing,
    play_hash,
    read_receipts,
    recorded,
    write_receipts,
)

KIT = Path(__file__).resolve().parent.parent

CHECK = Check("check-play-receipts", "nothing was examined", errors=(PlayError, DocumentError))
WHY = "only the play on macOS tries a diagnosis through the real fence and Claude Code, and CI cannot make it"


def finding(owner: str, what: str, fix: str) -> Finding:
    return Finding(owner, what, WHY, fix)


def play_fix(owner: str) -> str:
    words = "" if owner == SHARED else f" --module {owner} --runs-only"
    return (
        "on macOS, with the pinned Claude Code first on PATH, run python3 scripts/play-diagnosis.py"
        f"{words}, then commit {RECEIPTS}"
    )


def of_the_owner(root: Path, owner: str, receipt: Receipt | None, pin: str) -> list[Finding]:
    fix = play_fix(owner)
    if receipt is None:
        return [finding(owner, f"has no receipt in {RECEIPTS}", fix)]
    found = []
    now = play_hash(root, owner)
    if receipt.claude != pin:
        what = f"the receipt is stale: Claude Code {receipt.claude} played, not the pinned {pin}"
        found.append(finding(owner, what, fix))
    elif receipt.hash != now:
        what = f"the receipt is stale: the code has changed, it names {receipt.hash} and the files are {now}"
        found.append(finding(owner, what, fix))
    if receipt.did_not > 0:
        what = f"the receipt counts {receipt.did_not} that did not hold"
        found.append(finding(owner, what, f"mend what the play names, then {fix}"))
    return found


def check(root: Path) -> tuple[list[Finding], int]:
    """The findings and the number of owners."""
    owners = [SHARED, *diagnosing(root)]
    pin, receipts = pinned_claude(root), read_receipts(root)
    findings = list[Finding]()
    for owner in owners:
        findings += of_the_owner(root, owner, receipts.get(owner), pin)
    for owner in sorted(set(receipts) - set(owners)):
        what = f"has a receipt in {RECEIPTS} and no diagnosis to play"
        findings.append(finding(owner, what, f"remove its entry from {RECEIPTS}"))
    return findings, len(owners)


def report(root: Path) -> int:
    findings, owners = check(root)
    counts = f"{owners} owner(s) examined against {RECEIPTS}"
    return kit_check.report(findings, f"each play has a current receipt — {counts}", counts)


# ---------------------------------------------------------------- the self-test

PIN, HELD_AT = "2.1.282", "scripts/claude-code.version"
PACKAGE, MODULE = "shared/constitution_layer_kit", "modules/const-x"
GATE = f"{MODULE}/plugin/scripts/x_gate"
MADE_UP = """\
from constitution_layer_kit.testing.own import RUNS
from x_gate import model

from made_up_more import MORE
"""
FILES = {
    HELD_AT: f"{PIN}\n",
    PLAY: "from constitution_layer_kit import identity\nfrom constitution_layer_kit.testing import player\n",
    f"{PACKAGE}/identity.py": "A = 1\n",
    f"{PACKAGE}/diagnose/runs.py": "A = 1\n",
    f"{PACKAGE}/testing/player.py": "from .harness import A\n",
    f"{PACKAGE}/testing/harness.py": "A = 1\n",
    f"{PACKAGE}/testing/own.py": "RUNS = 1\n",
    f"{MODULE}/MODULE.md": "# const-x\n",
    f"{MODULE}/plugin/scripts/diagnose.py": "A = 1\n",
    f"{GATE}/diagnose_a.py": "A = 1\n",
    f"{GATE}/model.py": "A = 1\n",
    f"{GATE}/start.py": "A = 1\n",
    f"{MODULE}/tests/made_up_runs.py": MADE_UP,
    f"{MODULE}/tests/made_up_more.py": "from made_up_acts import MORE\n",
    f"{MODULE}/tests/made_up_acts.py": "MORE = 1\n",
    "modules/const-y/MODULE.md": "# const-y, which ships no diagnosis\n",
}
RECEIPT = Receipt("", PIN, "27.0", "2026-12-28", 3, 0, 1)
Act = Callable[[Path], object]


def make_kit(tmp: Path) -> Path:
    """A throwaway kit: one module with a diagnosis, one without, and their current receipts."""
    root = tmp / "kit"
    for name, text in FILES.items():
        (root / name).parent.mkdir(parents=True, exist_ok=True)
        (root / name).write_text(text, encoding="utf-8")
    held = {owner: replace(RECEIPT, hash=play_hash(root, owner)) for owner in (SHARED, "const-x")}
    write_receipts(root, held)
    return root


def changed(path: str) -> Act:
    def act(root: Path) -> None:
        with (root / path).open("a", encoding="utf-8") as file:
            file.write("B = 2\n")

    return act


def receipts(change: Callable[[dict[str, Receipt]], object]) -> Act:
    def act(root: Path) -> None:
        held = read_receipts(root)
        change(held)
        write_receipts(root, held)

    return act


CODE, NONE = "the receipt is stale: the code has changed", "has no receipt in"
BOTH = [f"shared: {CODE}", f"const-x: {CODE}"]
ONE = [f"const-x: {CODE}"]
# each kit, what is done to it, and what its findings say, in their order
KITS: dict[str, tuple[Act, list[str]]] = {
    "current receipts": (lambda _: None, []),
    "a changed file of the runner": (changed(f"{PACKAGE}/diagnose/runs.py"), BOTH),
    "a new file of the runner": (changed(f"{PACKAGE}/diagnose/new.py"), BOTH),
    "a changed play": (changed(PLAY), BOTH),
    "a changed testing file of the play": (changed(f"{PACKAGE}/testing/player.py"), BOTH),
    "one that such a file imports": (changed(f"{PACKAGE}/testing/harness.py"), BOTH),
    "a testing file of one module's runs": (changed(f"{PACKAGE}/testing/own.py"), ONE),
    "a changed entry of the diagnosis": (changed(f"{MODULE}/plugin/scripts/diagnose.py"), ONE),
    "a changed judge": (changed(f"{GATE}/diagnose_a.py"), ONE),
    "changed made-up runs": (changed(f"{MODULE}/tests/made_up_runs.py"), ONE),
    "a changed file that they import": (changed(f"{MODULE}/tests/made_up_more.py"), ONE),
    "a changed file that such a file imports": (changed(f"{MODULE}/tests/made_up_acts.py"), ONE),
    "a changed file of the package that they import": (changed(f"{GATE}/model.py"), ONE),
    "the rest of the gate, the stated limit": (changed(f"{GATE}/start.py"), []),
    "the rest of the shared package, the same": (changed(f"{PACKAGE}/identity.py"), []),
    "another pin": (
        lambda root: (root / HELD_AT).write_text("2.1.283\n"),
        [f"{owner}: the receipt is stale: Claude Code {PIN} played" for owner in (SHARED, "const-x")],
    ),
    "no receipt of the machine part": (receipts(lambda held: held.pop(SHARED)), [f"shared: {NONE}"]),
    "no receipt of a module": (receipts(lambda held: held.pop("const-x")), [f"const-x: {NONE}"]),
    "a try that did not hold": (
        receipts(lambda held: held.update({"const-x": replace(held["const-x"], did_not=2)})),
        ["const-x: the receipt counts 2 that did not hold"],
    ),
    "a receipt of a folder that is gone": (
        receipts(lambda held: held.update({"const-z": held[SHARED]})),
        ["const-z: has a receipt in"],
    ),
    "a receipt of a module with no diagnosis": (
        receipts(lambda held: held.update({"const-y": held[SHARED]})),
        ["const-y: has a receipt in"],
    ),
}


def self_test() -> int:
    sys.dont_write_bytecode = True
    tally = Tally()

    def lines(root: Path) -> list[str]:
        return [f"{each.place}: {each.what}" for each in check(root)[0]]

    for name, (act, wanted) in KITS.items():
        with tempfile.TemporaryDirectory() as tmp:
            root = make_kit(Path(tmp))
            act(root)
            got = lines(root)
        held = len(got) == len(wanted) and all(part in line for part, line in zip(wanted, got, strict=True))
        tally.judge(held, f"{name}: {f'{len(wanted)} finding(s)' if wanted else 'green'}", got)

    with tempfile.TemporaryDirectory() as tmp:
        root = make_kit(Path(tmp))
        receipts(lambda held: held.pop("const-x"))(root)
        code, said = captured(lambda: report(root))
    literal = [  # typed by hand: a message function cannot check itself
        "RED: const-x: has no receipt in scripts/play-receipts.json",
        "  why: only the play on macOS tries a diagnosis through the real fence and Claude Code, and CI"
        " cannot make it",
        "  fix: on macOS, with the pinned Claude Code first on PATH, run python3 scripts/play-diagnosis.py"
        " --module const-x --runs-only, then commit scripts/play-receipts.json",
        "RED: 1 finding(s) — 2 owner(s) examined against scripts/play-receipts.json",
    ]
    ok = code == EXIT_RED and said.splitlines() == literal
    tally.judge(ok, "the report of one finding is its literal text, exit 2", (code, said))

    with tempfile.TemporaryDirectory() as tmp:
        root = make_kit(Path(tmp))
        (root / RECEIPTS).write_text("{")
        code, said = captured(lambda: CHECK.run(lambda: report(root)))
    ok = code == EXIT_BROKEN and f"{RECEIPTS} cannot be read" in said and " — fix: " in said
    tally.judge(ok, "receipts that are no JSON: the check cannot run, and says the fix", (code, said))

    writing(tally)
    of_this_kit(tally)
    return tally.close()


def loaded_play() -> ModuleType:
    """The play of this kit, as a module that a case can call."""
    spec = importlib.util.spec_from_file_location("play_diagnosis", KIT / PLAY)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module  # its dataclasses look themselves up there
    spec.loader.exec_module(module)
    return module


def played(
    play: ModuleType, root: Path, words: Sequence[str], version: str = PIN, wrong: int = 0, during: Act = str
) -> tuple[int, list[str], list[str]]:
    """The command line of the play, with each part of it that needs macOS or Claude Code faked: the exit,
    the printed lines, and the parts that were played."""
    parts: list[str] = []

    def runs(stage: object, real: Path, tally: SimpleNamespace, only: str) -> None:
        parts.append("runs")
        tally.held, tally.wrong, tally.silent = 5, wrong, 1
        during(root)

    fakes: dict[str, object] = {
        "KIT": root,
        "staged": lambda module, scratch: SimpleNamespace(claude=("claude",), files={}, scratch=scratch),
        "small_project": lambda home, commits, files: home,
        "fence": mock.Mock(),
        "machine_part": lambda stage, small, tally: parts.append("machine"),
        "play_runs": runs,
        "subprocess": mock.Mock(run=lambda *a, **k: SimpleNamespace(stdout=f"{version} (Claude Code)\n")),
        "platform": mock.Mock(system=lambda: "Darwin", mac_ver=lambda: ("27.1", "", "")),
    }
    with mock.patch.multiple(play, **fakes):  # type: ignore[arg-type]
        code, said = captured(lambda: play.main(["--module", "const-x", *words]))
    return code, said.splitlines(), sorted(set(parts))


def writing(tally: Tally) -> None:
    play = loaded_play()

    def case(
        name: str, words: Sequence[str], code: int, last: str, wrote: Sequence[str], **how: object
    ) -> None:
        """A play on a kit with no receipt: its exit, its last line, and the receipts it leaves."""
        with tempfile.TemporaryDirectory() as tmp:
            root = make_kit(Path(tmp))
            write_receipts(root, {})
            got, said, parts = played(play, root, words, **how)  # type: ignore[arg-type]
            held = read_receipts(root)
            current = [finding.place for finding in check(root)[0]]
        machine = ["machine"] if not {"--only", "--runs-only"} & set(words) else []
        ok = (
            got == code and said[-1] == last and sorted(held) == sorted(wrote) and parts == [*machine, "runs"]
        )
        ok = ok and not set(wrote) & set(current)
        tally.judge(ok, name, (got, said, sorted(held), parts, current))

    both = "Receipt of shared and const-x written to scripts/play-receipts.json: commit it."
    one = "Receipt of const-x written to scripts/play-receipts.json: commit it."
    no = "No receipt written: {}."
    case("a whole green play writes both receipts", [], EXIT_GREEN, both, [SHARED, "const-x"])
    case("--runs-only writes the module's alone", ["--runs-only"], EXIT_GREEN, one, ["const-x"])
    case("a red play writes nothing", [], EXIT_RED, no.format("the play was red"), [], wrong=1)
    partial = no.format("a play with --only is no whole play")
    case("--only writes nothing", ["--only", "S-1"], EXIT_GREEN, partial, [])
    partial = no.format("a play with --project is no whole play")
    case("--project writes nothing", ["--project", "."], EXIT_GREEN, partial, [])
    other = no.format(f"Claude Code 2.1.283 played, not the pinned {PIN}")
    case("another Claude Code writes nothing", [], EXIT_GREEN, other, [], version="2.1.283")
    moved = no.format("a file of the hash changed during the play")
    during = changed(f"{GATE}/diagnose_a.py")
    case("a file that changes during the play: nothing", [], EXIT_GREEN, moved, [], during=during)

    with tempfile.TemporaryDirectory() as tmp:
        root = make_kit(Path(tmp))
        before = read_receipts(root)
        played(play, root, ["--runs-only"])
        held = read_receipts(root)
        wanted = Receipt(play_hash(root, "const-x"), PIN, "27.1", held["const-x"].at, 5, 0, 1)
    kept = held[SHARED] == before[SHARED] and held["const-x"] == wanted and len(wanted.at) == 10
    tally.judge(kept, "a receipt holds what the closing line says, and the other one stays", held)

    with tempfile.TemporaryDirectory() as tmp:
        root = make_kit(Path(tmp))
        text = (root / RECEIPTS).read_bytes()
        code, said = captured(lambda: recorded(root, [SHARED], "", lambda: None))
        same = (root / RECEIPTS).read_bytes() == text
    held_back = code == EXIT_BROKEN and not said and same
    tally.judge(held_back, "a play that cannot be made writes nothing", (code, said))


def of_this_kit(tally: Tally) -> None:
    """The rules of the hash, against the kit's own files."""

    def names(owner: str) -> set[str]:
        with mock.patch("kit_play_receipts.files_hash", return_value="") as seen:
            play_hash(KIT, owner)
            return {name for name, _ in seen.call_args.args[0]}

    testing = f"{PACKAGE}/testing"
    shared = names(SHARED)
    used = {name for name in shared if name.startswith(testing)}
    wanted = {f"{testing}/{name}.py" for name in ("consumer", "harness", "player", "sample", "stand_in")}
    ok = used == wanted and {PLAY, HELD_AT, f"{PACKAGE}/diagnose/fence.py"} <= shared
    tally.judge(ok, "the machine part is the runner, the play, the pin and its five testing files", used)
    for module in diagnosing(KIT):
        more, gate = names(module) - shared, f"modules/{module}/"
        ok = f"{gate}tests/made_up_runs.py" in more and f"{gate}plugin/scripts/diagnose.py" in more
        ok = ok and any("/diagnose_scenarios.py" in name for name in more)
        tally.judge(ok, f"{module}: its made-up runs, its diagnosis and its scenarios are hashed", more)


def main(argv: list[str]) -> int:
    return CHECK.main(argv, lambda args: report(KIT), self_test)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
