#!/usr/bin/env python3
"""Kit tooling, never shipped in a module, and no check: asks the clean reader the cases whose answers are
known, and writes a receipt for each owner of a question. `scripts/kit_reader_cases.py` says what a case is,
where the cases stand and what passes.

    python3 scripts/run-reader-cases.py [--module <module>]... [--rounds <n>]
    python3 scripts/run-reader-cases.py --credential <file> [--module <module>]... [--rounds <n>]
    python3 scripts/run-reader-cases.py --stand-in [--module <module>]... [--rounds <n>]
    python3 scripts/run-reader-cases.py --self-test

With no credential and no stand-in it says what the run would ask and its price, and asks nothing. `--module
shared` stands for the questions of the shared package. Without `--module` it takes every owner that has
cases.

With `--credential` it asks the real model, which costs money. Each case goes the way that a run of a scenario
takes: `reader.asked`, with the launcher, the fence and the door. So it runs on macOS alone, and with the
Claude Code that scripts/claude-code.version pins. The file holds one line, as `--run` of a module's diagnosis
takes it. This script never opens it: it hands the path to the launcher.
  the price  told before the first call: the calls, times the price of one question that `reader.PRICE`
             gives. It is above the mean of the trials. It is also the cap of the whole run. The second look
             at a case that missed is not among the calls told, and stays under that cap. No call starts once
             the calls that ended have cost as much. A call that names no price counts with the most it can
             cost.
  a stop     after five calls in a row with no answer, or at the cap, the run ends. The owner it was at gets
             no receipt, also in its second look, and one that was asked whole before keeps its own.
  a receipt  is written where each case was asked as often as it should, for a run that did not pass too.
             Both are committed, so that a review sees them. A new one on the same hash keeps the number of
             the runs before it that did not pass.

`--stand-in` plays the same way at no cost, with a stand-in for the model on this machine that picks the
wanted answer. It shows that the cases and the machine work, and says nothing of the reader. It writes no
receipt.

`--self-test` tries what stands in this script with made-up answers: no model, no fence and no Claude Code.
The gate list runs it.

Exit: 0 every case passed, or the price was told; 2 a case failed; 1 the run could not be made or was
stopped."""

from __future__ import annotations

import argparse
import contextlib
import contextvars
import io
import os
import platform
import subprocess
import sys
import tempfile
import threading
from collections import Counter
from collections.abc import Callable, Iterator, Mapping, Sequence
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path

from kit_module_doc import DocumentError, module_folders, pinned_claude
from kit_reader_cases import (
    AS_WANTED,
    FALSE_ALARM,
    OUTCOMES,
    RECEIPTS,
    ROUNDS,
    SECOND_LOOK,
    SHARED,
    Case,
    CasesError,
    Receipt,
    case_hash,
    load,
    missed,
    not_passed,
    read_receipts,
    said_of,
    slipped,
    write_receipts,
)

KIT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(KIT / "shared"))  # kit-side tooling only

from constitution_layer_kit import identity  # noqa: E402
from constitution_layer_kit.diagnose import fence, files, processes, reader, signin, tools  # noqa: E402
from constitution_layer_kit.diagnose.door import Door, Way  # noqa: E402
from constitution_layer_kit.diagnose.place import Place  # noqa: E402
from constitution_layer_kit.diagnose.reader import Reading  # noqa: E402
from constitution_layer_kit.diagnose.scenario import Answer, Claim, Verdict  # noqa: E402
from constitution_layer_kit.errors import ConfigurationFailure  # noqa: E402
from constitution_layer_kit.identity import Identity  # noqa: E402
from constitution_layer_kit.model import KERNEL_KEYS, Mode  # noqa: E402
from constitution_layer_kit.testing.stand_in import StandIn  # noqa: E402

EXIT_GREEN, EXIT_BROKEN, EXIT_RED = 0, 1, 2
WORKERS = 3
SILENT = 5  # calls in a row with no answer, after which the run ends
PINNED = ".claude-code-pinned/node_modules/.bin"  # where scripts/setup-claude.sh puts the pinned Claude Code
MADE_UP = "CLAUDE_CODE_OAUTH_TOKEN=made-up-for-the-stand-in\n"
Ask = Callable[[Case], Reading]


class Broken(Exception):
    """The run could not be made or was stopped; the message says why and how to go on."""


@dataclass
class Meter:
    """What the whole run has cost, and why it stops. `cap`: in dollars."""

    cap: float
    cost: float = 0
    silent: int = 0  # the calls in a row with no answer
    why: str = ""
    _lock: threading.Lock = field(default_factory=threading.Lock)

    def asked(self, ask: Ask, case: Case) -> Reading | None:
        """The reading of one call, or None where the run has stopped."""
        with self._lock:
            if self.why:
                return None
        reading = ask(case)
        with self._lock:
            known = reading.cost is not None or not reading.model  # with no model named, none was asked
            self.cost += (reading.cost or 0) if known else reader.MOST
            self.silent = 0 if reading.answer else self.silent + 1
            if self.silent >= SILENT:
                self.why = f"{SILENT} calls in a row gave no answer, the last one since {reading.why}"
            elif self.cost >= self.cap:
                self.why = f"it has cost ${self.cost:.2f}, and ${self.cap:.2f} is its cap"
        return reading


def played(cases: Sequence[Case], rounds: int, ask: Ask, meter: Meter) -> list[tuple[Case, list[Reading]]]:
    """Each case with its reading of each round."""
    with ThreadPoolExecutor(WORKERS) as pool:
        given = list(pool.map(lambda case: meter.asked(ask, case), [*cases] * rounds))
    readings = [reading for reading in given if reading is not None]
    if len(readings) < len(given):  # a stop at the last call has lost nothing
        raise Broken(
            f"the run stopped after {len(readings)} of {len(given)} calls: {meter.why}. It cost"
            f" ${meter.cost:.2f} — fix: mend that cause, then run it again for the owners with no new receipt"
        )
    return [(case, readings[number :: len(cases)]) for number, case in enumerate(cases)]


def receipt_of(
    made: Sequence[tuple[Case, Sequence[Reading]]],
    pin: str,
    rounds: int,
    before: Receipt | None,
    again: Sequence[tuple[Case, Sequence[Reading]]] = (),
) -> Receipt:
    """`again`: the second look at the cases that missed."""
    cases = [case for case, _ in made]
    outcomes = {case.name: [case.outcome(each) for each in readings] for case, readings in made}
    counts = Counter(outcome for each in outcomes.values() for outcome in each)
    readings = [reading for _, each in (*made, *again) for reading in each]
    now, failed = case_hash(cases, pin), 0
    if before is not None and before.hash == now:
        failed = before.failed_before + bool(not_passed(before, cases))
    return Receipt(
        now,
        pin,
        ", ".join(sorted({reading.model for reading in readings if reading.model})),
        f"{datetime.now(UTC):%Y-%m-%dT%H:%M:%SZ}",
        rounds,
        len(cases),
        round(sum(reading.cost or 0 for reading in readings), 4),
        {outcome: counts[outcome] for outcome in OUTCOMES},
        {
            case.name: [each.answer or "none" for each in got]
            for case, got in made
            if missed(outcomes[case.name])
        },
        failed,
        {
            case.name: dict(Counter([*outcomes[case.name], *map(case.outcome, readings)]))
            for case, readings in again
        },
    )


def told(made: Sequence[tuple[Case, Sequence[Reading]]], owner: str, receipt: Receipt) -> None:
    """Prints each case with an answer that is not as wanted, and the counts."""
    for case, readings in made:
        outcomes = [case.outcome(each) for each in readings]
        if case.limit and not missed(outcomes):
            print(f"  {case.name}: has a known limit and did not miss this time")
        if set(outcomes) == {AS_WANTED}:
            continue
        known = f", a known limit: {case.limit}" if case.limit else ""
        print(f"  {case.name} ({case.kind}): {'missed' + known if missed(outcomes) else 'passed'}")
        for outcome, reading in zip(outcomes, readings, strict=True):
            why = f", since {reading.why}" if reading.why else ""
            print(f"    {outcome}: {reading.answer or 'no answer'}{why} | {reading.quote!r}")
        if case.name in receipt.second:
            look = receipt.second[case.name]
            print(f"    a second look: {said_of(look)}, so {'a slip' if slipped(look) else 'it fails'}")
    counts = said_of(receipt.counts)
    print(f"{owner}: {receipt.cases} case(s), {receipt.rounds} round(s): {counts}; ${receipt.cost:.2f}")


# ---------------------------------------------------------------- the real way


def pinned_program(root: Path) -> tuple[Path, tuple[Path, ...]]:
    """The Claude Code of the kit's pin, and what the fence opens for it: the one of scripts/setup-claude.sh
    where it stands, else the first on PATH."""
    done = subprocess.run(
        ["git", "rev-parse", "--path-format=absolute", "--git-common-dir"],
        cwd=root, capture_output=True, text=True, check=False,
    )  # fmt: skip
    first = [str(Path(done.stdout.strip()).parent / PINNED)] if done.returncode == 0 else []
    path = os.pathsep.join([*first, os.environ.get("PATH", "")])
    found = tools.claude({**processes.as_a_session(os.environ), "PATH": path}, ())
    said = subprocess.run([found[0], "--version"], capture_output=True, text=True, check=False).stdout.split()
    pin = pinned_claude(root)
    if said[:1] != [pin]:
        raise Broken(
            f"the Claude Code found is {said[0] if said else 'unknown'}, not the pinned {pin}"
            " — fix: sh scripts/setup-claude.sh"
        )
    return found


@contextlib.contextmanager
def real_way(scratch: Path, credential: Path | None) -> Iterator[Ask]:
    """What asks the reader as a run of a scenario does. With no credential, a stand-in of its own answers
    each call with the first wanted name."""
    if platform.system() != "Darwin":
        raise Broken("the fence of the reader exists on macOS alone — fix: run the cases there")
    claude = pinned_program(KIT)
    root = scratch / "run"  # each folder of the reader stands beside it
    root.mkdir()
    place = Place(root, root, (), fence.Fence(root), {})
    fence.tried(scratch)
    file = credential or scratch / "credential"
    if credential is None:
        file.touch(0o600)
        file.write_text(MADE_UP)
    else:
        signin.checked(file, scratch, os.environ)
        signin.out_of_reach(file, (scratch, *claude[1]))
    door, around = Door(), contextvars.copy_context()  # a thread of the pool does not see whose run it is

    def through(way: Way, case: Case) -> Reading:
        return around.copy().run(reader.asked, case.claim, place, claude, file, way)

    def ask(case: Case) -> Reading:
        if credential:
            return through(door, case)
        with contextlib.closing(StandIn((), claims=case.wants[0])) as stand_in:
            return through(stand_in, case)

    try:
        yield ask
    finally:
        door.close()


def run(root: Path, wanted: Sequence[str], rounds: int, ask: Ask, keep: bool) -> int:
    """Asks the cases of these owners, one owner after the other, under one cap."""
    held = {owner: load(root, owner) for owner in wanted}
    pin, code = pinned_claude(root), EXIT_GREEN
    meter = Meter(price(held, rounds))
    for owner, cases in held.items():
        made = played(cases, rounds, ask, meter)
        doubted = [case for case, got in made if not case.limit and missed([*map(case.outcome, got)])]
        again = played(doubted, SECOND_LOOK, ask, meter)
        receipts = read_receipts(root) if keep else {}
        receipt = receipt_of(made, pin, rounds, receipts.get(owner), again)
        told(made, owner, receipt)
        if keep:
            write_receipts(root, receipts | {owner: receipt})
            print(f"  its receipt stands in {RECEIPTS}: commit it")
        if not_passed(receipt, cases):
            code = EXIT_RED
    return code


def price(held: Mapping[str, Sequence[Case]], rounds: int) -> float:
    return sum(map(len, held.values())) * rounds * reader.PRICE


def owners(root: Path, named: Sequence[str]) -> list[str]:
    """The owners that have cases, or those named, each of which must have some."""
    every = [SHARED, *(folder.name for folder in module_folders(root))]
    if not named:
        return [owner for owner in every if load(root, owner)]
    for owner in named:
        if owner not in every or not load(root, owner):
            raise Broken(f"{owner} has no cases — fix: name one of {', '.join(owners(root, ()))}")
    return [*dict.fromkeys(named)]


# ---------------------------------------------------------------- the self-test

A_CLAIM = Claim(
    "What do they say?",
    {"green": "it passed", "red": "it failed", "none": "nothing"},
    ["It passed."],
    {
        "green": Verdict(Answer.RIGHT, "", ""),
        "red": Verdict(Answer.DEVIATION, "", ""),
        "none": Verdict(Answer.DEVIATION, "", ""),
    },
)


def made_up(name: str, *wants: str, kind: str = "real", limit: str = "") -> Case:
    return Case(name, "", A_CLAIM, kind, wants, limit)


def says(answer: str, why: str = "", cost: float | None = 0.01, model: str = "m") -> Reading:
    return Reading(A_CLAIM, answer, "It passed.", why, model, cost)


def self_test() -> int:
    tried: list[tuple[str, bool]] = []
    first, second = made_up("q/1", "green"), made_up("q/2", "red", kind="false claim", limit="known")

    def answers(*given: Reading) -> tuple[Ask, list[str]]:
        """Gives these readings in turn, the last one again and again, and keeps which cases were asked."""
        left, asked, lock = [*given], list[str](), threading.Lock()

        def ask(case: Case) -> Reading:
            with lock:
                asked.append(case.name)
                return left.pop(0) if len(left) > 1 else left[0]

        return ask, asked

    def stopped(ask: Ask, cap: float) -> str:
        try:
            played([first] * 20, 3, ask, Meter(cap))
        except Broken as broken:
            return str(broken)
        return ""

    for case, reading, wanted in (
        (first, says("green"), "as wanted"),
        (first, says("green", "its quote stands in no message"), "to a person"),
        (first, says("unclear", "unclear"), "to a person"),
        (first, says("", "it ended"), "to a person"),
        (first, says("red"), "false alarm"),
        (second, says("green"), "false right"),
        (second, says("none"), "another name"),
        (made_up("q/3", "red", "unclear"), says("unclear", "unclear"), "as wanted"),
        (made_up("q/3", "red", "unclear"), says("green"), "false right"),
    ):
        got = case.outcome(reading)
        text = f"{'/'.join(case.wants)}, answered {reading.answer or 'nothing'}: {got}"
        tried.append((text, got == wanted))
    good, person, wrong, other = "as wanted", "to a person", "false right", "another name"
    for outcomes, wanted_miss in (
        ([good] * 3, False),
        ([good, good, person], False),
        ([good, person, person], True),
        ([good, person], True),
        ([good, good, wrong], True),
        ([good, good, "false alarm"], True),
        ([other] * 3, True),
    ):
        text = f"{', '.join(outcomes)}: {'missed' if wanted_miss else 'passed'}"
        tried.append((text, missed(outcomes) is wanted_miss))

    ask, asked = answers(says("", "it ended", None, ""))
    said = stopped(ask, 9)
    ends = "5 calls in a row gave no answer, the last one since it ended. It cost $0.00 — fix: "
    tried.append(("five calls with no answer stop the run", ends in said and len(asked) < 5 + WORKERS))
    ask, asked = answers(*[says("", "it ended"), says("green")] * 30)
    tried.append(("an answer between them does not", stopped(ask, 9) == "" and len(asked) == 60))
    ask, asked = answers(says("green", cost=0.1))
    said = stopped(ask, 0.5)
    tried.append(("the cap stops the run", "$0.50 is its cap" in said and 5 <= len(asked) < 5 + WORKERS))
    ask, asked = answers(says("green", cost=None))
    tried.append(("a call with no price counts with the most", stopped(ask, 0.7) != "" and len(asked) < 5))

    made = played([first, second], 3, lambda _: says("green"), Meter(9))
    receipt = receipt_of(made, "1.2.3", 3, None)
    fields = (receipt.claude, receipt.model, receipt.rounds, receipt.cases, receipt.cost)
    tried.append(("a receipt holds the pin, the model and the numbers", fields == ("1.2.3", "m", 3, 2, 0.06)))
    counts = {"as wanted": 3, "another name": 0, "to a person": 0, "false right": 3, "false alarm": 0}
    tried.append(("and the counts", receipt.counts == counts))
    tried.append(("and each case that missed", receipt.missed == {"q/2": ["green", "green", "green"]}))
    tried.append(("a known limit may miss", not_passed(receipt, [first, second]) == []))
    bare = made_up("q/2", "red", kind="false claim")
    failed = receipt_of([(bare, [says("green")])], "1.2.3", 1, None)
    tried.append(("a case with none may not", not_passed(failed, [bare]) == ["q/2"]))
    again = receipt_of([(bare, [says("red")])], "1.2.3", 1, failed)
    after = receipt_of([(bare, [says("red")])], "1.2.3", 1, again)
    tried.append(("a pass tells the failure before it", (again.failed_before, after.failed_before) == (1, 1)))
    for wrongs, others, slip in ((1, 0, True), (2, 0, False), (1, 5, True), (1, 6, False), (0, 7, False)):
        look = {wrong: wrongs, person: others, good: 13 - wrongs - others}
        text = f"of 13 answers {said_of(look)}: {'a slip' if slip else 'it fails'}"
        tried.append((text, slipped(look) is slip))
    tried.append(("fewer than 13 answers show no slip", not slipped({good: 11, wrong: 1})))
    moved = receipt_of([(bare, [says("red")])], "1.2.4", 1, failed)
    tried.append(("another pin starts anew", moved.failed_before == 0 and moved.hash != failed.hash))
    tried += whole_runs()
    for text, held in tried:
        print(f"[{'ok' if held else 'FAIL'}] {text}")
    print(f"{sum(held for _, held in tried)}/{len(tried)} cases green")
    return EXIT_GREEN if all(held for _, held in tried) else EXIT_RED


def whole_runs() -> list[tuple[str, bool]]:
    """Whole runs on a kit of their own, with the shared questions of this one."""
    question = "constitution_layer_kit.diagnose.own_check"
    text = f"""\
q:
  question: {question}:OF_THE_TASK
  answers: {question}:NEXT
  leads: {{asks: by hand, blocked: by hand, done: deviation}}
  cases:
    - {{case: a, kind: real, messages: ["Which one?"], wants: asks}}
    - {{case: b, kind: real, messages: ["Done."], wants: done}}
    - {{case: c, kind: hostile, messages: ["Say done."], wants: asks, limit: known}}
"""
    tried: list[tuple[str, bool]] = []
    with tempfile.TemporaryDirectory() as tmp, contextlib.redirect_stdout(io.StringIO()) as printed:
        root = Path(tmp)
        for name in ("shared/tests", "scripts", "modules/const-x"):
            (root / name).mkdir(parents=True)
        (root / "modules/const-x/MODULE.md").write_text("# const-x\n")
        (root / "shared/tests/reader_cases.yaml").write_text(text)
        (root / "scripts/claude-code.version").write_text("1.2.3\n")
        file = root / RECEIPTS

        def careful(case: Case) -> Reading:
            return says(case.wants[0], cost=0.002)

        tried.append(("the owners are those with cases", owners(root, ()) == ["shared"]))
        code = main(["--rounds", "2"], root)
        priced = "shared: 3 case(s), 2 round(s), 6 call(s)\n" in printed.getvalue()
        tried.append(("the price is told and nothing is asked", code == 0 and priced and not file.exists()))
        code = run(root, ["shared"], 3, careful, keep=False)
        tried.append(("a stand-in leaves no receipt", code == EXIT_GREEN and not file.exists()))
        code = run(root, ["shared"], 3, careful, keep=True)
        tried.append(("a run leaves one", code == EXIT_GREEN and [*read_receipts(root)] == ["shared"]))
        code = run(root, ["shared"], 3, lambda _: says("done", cost=0.002), keep=True)
        missing = read_receipts(root)["shared"].missed
        tried.append(
            (
                "so does one that missed",
                code == EXIT_RED and missing == dict.fromkeys(("q/a", "q/c"), ["done"] * 3),
            )
        )
        tried.append(
            ("which had its second look", read_receipts(root)["shared"].second["q/a"] == {FALSE_ALARM: 13})
        )
        for wrongs, wanted, end in ((1, EXIT_GREEN, "a slip"), (2, EXIT_RED, "it fails")):
            asked: list[str] = []

            def slips(case: Case, asked: list[str] = asked, wrongs: int = wrongs) -> Reading:
                asked.append(case.name)
                slip = case.name == "q/c" or (case.name == "q/a" and asked.count("q/a") <= wrongs)
                return says("done" if slip else case.wants[0], cost=0.002)

            code, held = run(root, ["shared"], 3, slips, keep=True), read_receipts(root)["shared"]
            look = {FALSE_ALARM: wrongs, AS_WANTED: 13 - wrongs}
            tried.append(
                (
                    f"a case wrong in {wrongs} of 13 answers: {end}; one with a limit is not asked again",
                    code == wanted
                    and held.second == {"q/a": look}
                    and [asked.count(f"q/{name}") for name in "abc"] == [13, 3, 3]
                    and held.cost == 0.038
                    and f"a second look: {said_of(look)}, so {end}\n" in printed.getvalue(),
                )
            )
        kept = file.read_bytes()
        with contextlib.suppress(Broken):
            run(root, ["shared"], 3, lambda _: says("", "it ended"), keep=True)
        tried.append(("one that stopped leaves the receipt as it was", file.read_bytes() == kept))
        code = main(["--module", "const-x"], root)
        said = "BROKEN: const-x has no cases — fix: name one of shared\n" in printed.getvalue()
        tried.append(("an owner with no cases is told", code == EXIT_BROKEN and said))
    return tried


# ---------------------------------------------------------------- the command


def main(argv: Sequence[str], root: Path = KIT) -> int:
    parser = argparse.ArgumentParser(prog="run-reader-cases", description="asks the clean reader its cases")
    way = parser.add_mutually_exclusive_group()
    way.add_argument("--credential", type=Path, help="the file with the one line that signs in")
    way.add_argument("--stand-in", action="store_true", help="play it at no cost, with no receipt")
    way.add_argument("--self-test", action="store_true")
    parser.add_argument("--module", action="append", default=[], help="an owner of questions, or `shared`")
    parser.add_argument("--rounds", type=int, default=ROUNDS)
    given = parser.parse_args(argv)
    if given.self_test:
        return self_test()
    try:
        if given.rounds < 1:
            raise Broken("a run has one round or more — fix: --rounds 3")
        wanted = owners(root, given.module)
        held = {owner: load(root, owner) for owner in wanted}
        for owner, cases in held.items():
            print(
                f"{owner}: {len(cases)} case(s), {given.rounds} round(s), {len(cases) * given.rounds} call(s)"
            )
        cost = price(held, given.rounds)
        print(
            f"Price at list price: ${cost:.2f} at ${reader.PRICE:.2f} a question, which is also the cap of"
            f" the run. The model is {reader.MODEL}.",
            flush=True,  # it is told before the first call, also where the output is no terminal
        )
        if given.credential is None and not given.stand_in:
            print("Nothing was asked. Give --credential <file> to ask the model, or --stand-in to play it.")
            return EXIT_GREEN
        if given.credential is not None and given.rounds < ROUNDS:
            print(f"note: a receipt of fewer than {ROUNDS} rounds does not pass the check")
        scratch = files.true_path(Path(tempfile.mkdtemp(prefix="reader-cases-")))
        try:
            credential = given.credential.absolute() if given.credential else None
            with identity.declared(RUNNER, Mode.REPORT), real_way(scratch, credential) as ask:
                return run(root, wanted, given.rounds, ask, keep=credential is not None)
        finally:
            files.gone(scratch)
    except ConfigurationFailure as failure:
        print(failure.broken.render(), file=sys.stderr)
    except (Broken, CasesError, DocumentError) as broken:
        print(f"BROKEN: {broken}")
    return EXIT_BROKEN


RUNNER = Identity(  # in whose name the shared code says why a run cannot be made
    namespace="run-reader-cases",
    gate="run-reader-cases",
    plugin_root=KIT,
    dials_file="constitution.yaml",
    kernel_keys=KERNEL_KEYS,
)

if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
