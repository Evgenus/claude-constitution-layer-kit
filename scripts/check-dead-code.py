#!/usr/bin/env python3
"""Kit check, never shipped in a module: no function, class or constant of the kit's Python is unused.

Vulture finds the names that nothing uses, and it knows a name only by its spelling. So one run over the
whole tree hides a dead name of one module that another module spells alike. Each module is therefore run on
its own with `shared/`, which its code imports, and only the hits in that module are kept. One more run over
`modules/`, `scripts/` and `shared/` gives the hits in `scripts/` and `shared/`. A test counts as a use.

Judged: a function, a method, a property, a class, a constant or any other name that a file's top level
binds, and code that no run reaches. Left to a reader, since a tool is often wrong there: a parameter, an
attribute, a local variable, an import, a member of an enum, a field of a dataclass or any other variable of
a class's body, and a name that tests alone use. A check's own `--self-test` counts as a use. A `yield` that
ends its block after a `raise` or a `return` is no finding: it makes the function a generator. `IGNORED`
holds the names a framework calls.

Vulture passes over a constant whose name starts with one underscore. This check looks for it by itself, where
an assignment gives a value to that name alone, and it is unused when no file of the run spells the name a
second time, a comment included. In `first, _rest = …`, in a loop and in a `with`, the underscore says that
the name is not used, so it is no finding there.

What the gate cannot see, by its nature: a name of `scripts/` or `shared/` that any module spells alike, a
function that calls only itself, two that call only each other, and a name that `__all__` lists.

`scripts/dead-code-allowed.toml` lets a name stand, with its file and the reason. An entry that matches
nothing is red. A `noqa` comment that names no rule, one of Vulture's or `F841`, which Vulture reads as its
own, would hide a name from the tool. So it is red too: an exception stands in that file, never in the code. A
`noqa: F401` hides an import alone, which this check does not judge.

Modes:  no arguments      judge the kit;
        --report [--all]  what the gate leaves to a reader, in the files the change touches or in all: the
                          kinds left out, the names that tests alone use, and Ruff's unused arguments;
        --self-test       prove the check on throwaway repositories, Vulture run for real: red for each kind
                          judged, for a name another module spells alike, for an entry that matches nothing
                          and for a comment that hides; green for kinds left out and for a live entry;
                          BROKEN for a tool that is missing, stands at another version, crashes or prints
                          what cannot be read, for a
                          list that cannot be read and for a tree with no Python file.
Exit:   0 green; 2 a finding; 1 the check could not run.
"""

from __future__ import annotations

import ast
import importlib.metadata
import re
import sys
import tempfile
import tomllib
from collections import Counter
from collections.abc import Callable, Sequence
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from pathlib import Path
from unittest import mock

import kit_code_health as health
from kit_check import EXIT_GREEN, EXIT_RED, Broken, Finding, tell
from kit_code_health import Verdict

ALLOWED = Path("scripts/dead-code-allowed.toml")
IGNORED = "pytest_*,do_*,gate_declared,log_message,handle_error,daemon_threads"
FIXTURES = "@pytest.fixture*"
CONFIDENCE = "60"  # the lowest Vulture gives a name; unreachable code has 100
RUNS_AT_ONCE = 4
VULTURE_EXITS = (0, 3)  # nothing found, something found; 1 is a file it cannot read, 2 its own misuse
LINE = re.compile(r"(?P<file>[^:]+):(?P<line>\d+): (?P<said>.+) \(\d+% confidence\)")
UNUSED = re.compile(r"unused (?P<kind>\w+) '(?P<name>.+)'")
NAMED_KINDS = ("function", "method", "property", "class")
PRIVATE = re.compile(r"(?<!\w)_[A-Za-z]\w*")
OWN_SCOPE = (  # what binds names of its own, so that they are no names of the top level
    *(ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef, ast.Lambda),
    *(ast.ListComp, ast.SetComp, ast.DictComp, ast.GeneratorExp),
)
# as Vulture reads the comment: with no code after it, it hides everything of its line
HIDING = re.compile(r"# (?:noqa)(?::\s?(?P<codes>(?:[A-Z]+[0-9]+(?:[,\s]+)?)+))?", re.IGNORECASE)
WHY = "unused code is read, tested and kept in step for nothing, and it hides a call that was forgotten"
FIX = (
    "delete it, or make the call it was written for; a name that must stay, such as a public name of a"
    f" released shared package, takes an entry in {ALLOWED} with its file, its name and the reason"
)


@dataclass(frozen=True, order=True)
class Hit:
    file: str
    line: int
    kind: str  # Vulture's word for a name, or empty for code that no run reaches
    name: str  # the name, or what Vulture says of the code

    def said(self) -> str:
        what = f"unused {self.kind} `{self.name}`" if self.kind else self.name
        return f"{self.file}:{self.line}: {what}"


def hits_of(vulture: str, copy: Path, files: Sequence[str]) -> list[Hit]:
    """What Vulture finds in `files` of the copy, no configuration file read."""
    nothing = copy / "no-configuration.toml"
    command = [vulture, "--config", str(nothing), "--min-confidence", CONFIDENCE]
    command += ["--ignore-names", IGNORED, "--ignore-decorators", FIXTURES, *files]
    found = []
    said = health.run_tool(command, copy, VULTURE_EXITS)
    if said.returncode and not said.stdout.strip():
        raise Broken("vulture told of a finding and named none — fix: run it by hand, and mend `hits_of`")
    for line in said.stdout.splitlines():
        read = LINE.fullmatch(line)
        if read is None:
            raise Broken(
                f"a line of vulture was not read ({line!r}) — fix: read it, and mend LINE of {__file__}"
            )
        named = UNUSED.fullmatch(read["said"])
        if read["file"] not in files:
            raise Broken(f"vulture named a file it was not given ({line!r}) — fix: run it by hand on the kit")
        kind, name = (named["kind"], named["name"]) if named else ("", read["said"])
        found.append(Hit(read["file"], int(read["line"]), kind, name))
    return found + unused_private(copy, files)


def unused_private(copy: Path, files: Sequence[str]) -> list[Hit]:
    """The top-level names with one leading underscore that no file of the run spells a second time."""
    texts = {file: PRIVATE.findall(health.text_of(copy, file)) for file in files}
    times = Counter(name for names in texts.values() for name in names)
    return [
        Hit(file, line, "variable", name)
        for file, names in texts.items()
        if any(times[name] == 1 for name in names)
        for line, name in given_alone(health.tree_of(copy, file))
        if times[name] == 1
    ]


def all_hits(copy: Path, files: Sequence[str]) -> set[Hit]:
    """The hits of every run, each kept only where that run sees every use."""
    vulture = health.tool("vulture")
    (copy / "no-configuration.toml").write_text("", encoding="utf-8")
    shared = [path for path in files if path.startswith("shared/")]
    runs: list[tuple[str, ...]] = [("scripts/", "shared/")]
    chosen = [list(files)]
    for module in sorted({path.split("/")[1] for path in files if path.startswith("modules/")}):
        own = [path for path in files if path.startswith(f"modules/{module}/")]
        runs.append((f"modules/{module}/",))
        chosen.append(own + shared)
    with ThreadPoolExecutor(RUNS_AT_ONCE) as pool:
        found = list(pool.map(lambda some: hits_of(vulture, copy, some), chosen))
    return {hit for kept, hits in zip(runs, found, strict=True) for hit in hits if hit.file.startswith(kept)}


def constants(tree: ast.Module) -> set[tuple[int, str]]:
    """Each name the top level binds, under a loop, an `if`, a `try` or a `with` too, with its line. What a
    function, a class or a comprehension binds is its own."""
    held: set[tuple[int, str]] = set()
    waiting = list(ast.iter_child_nodes(tree))
    while waiting:
        node = waiting.pop()
        if isinstance(node, ast.Name) and isinstance(node.ctx, ast.Store):
            held.add((node.lineno, node.id))
        if not isinstance(node, OWN_SCOPE):
            waiting += ast.iter_child_nodes(node)
    return held


def given_alone(tree: ast.Module) -> set[tuple[int, str]]:
    """The constants that an assignment gives a value to by their name alone, never one of several."""
    held = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Assign | ast.AnnAssign):
            targets = node.targets if isinstance(node, ast.Assign) else [node.target]
            held |= {(target.lineno, target.id) for target in targets if isinstance(target, ast.Name)}
    return held & constants(tree)


def makes_a_generator(tree: ast.Module, line: int) -> bool:
    """Whether the code at `line` is a `yield` with nothing after it in its block."""
    for node in ast.walk(tree):
        for name in ("body", "orelse", "finalbody"):
            block = getattr(node, name, None)
            last = block[-1] if isinstance(block, list) and block else None
            if isinstance(last, ast.Expr) and last.lineno == line:
                return isinstance(last.value, ast.Yield | ast.YieldFrom)
    return False


def judged(copy: Path, hit: Hit) -> bool:
    if hit.kind in NAMED_KINDS:
        return True
    if hit.kind == "variable":
        return (hit.line, hit.name) in constants(health.tree_of(copy, hit.file))
    return not hit.kind and not makes_a_generator(health.tree_of(copy, hit.file), hit.line)


def hiding(copy: Path, files: Sequence[str]) -> list[Finding]:
    """The comments that would keep a name from Vulture."""
    found = []
    for path in files:
        for number, line in enumerate(health.text_of(copy, path).splitlines(), start=1):
            read = HIDING.search(line)
            codes = [code.strip() for code in (read["codes"] or "").split(",")] if read else []
            if any(code == "" or code.upper().startswith("V") or code == "F841" for code in codes):
                found.append(
                    Finding(
                        f"{path}:{number}",
                        "a `noqa` comment hides this line from the check",
                        "an exception hidden in the code is seen by no one who reads the list of them",
                        "take it out, or name the one Ruff rule it is for, F841 excepted; a name that must"
                        f" stay takes an entry in {ALLOWED}",
                    )
                )
    return found


def allowed(root: Path) -> list[tuple[str, str]]:
    """The file and the name of each entry of the list."""
    form = f"fix: give {ALLOWED} entries `[[allowed]]`, each with `file`, `name` and `reason` alone, as texts"
    try:
        held = tomllib.loads((root / ALLOWED).read_text(encoding="utf-8"))
    except OSError as gone:
        raise Broken(f"{ALLOWED} cannot be read — fix: git restore {ALLOWED}") from gone
    except ValueError as bad:  # TOMLDecodeError and UnicodeDecodeError alike
        raise Broken(f"{ALLOWED} is no TOML: {bad} — {form}") from bad
    entries = held.pop("allowed", [])
    if held or not isinstance(entries, list):
        raise Broken(f"{ALLOWED} holds something other than entries — {form}")
    read = []
    for number, entry in enumerate(entries, start=1):
        if not isinstance(entry, dict) or set(entry) != {"file", "name", "reason"}:
            raise Broken(f"entry {number} of {ALLOWED} has other keys — {form}")
        if not all(isinstance(value, str) and value.strip() for value in entry.values()):
            raise Broken(f"entry {number} of {ALLOWED} has an empty value or one that is no text — {form}")
        read.append((entry["file"], entry["name"]))
    return read


def examine(root: Path) -> Verdict:
    files = health.python_files(root)
    entries = allowed(root)
    with health.copied(root, files) as copy:
        findings = hiding(copy, files)
        dead = sorted(hit for hit in all_hits(copy, files) if judged(copy, hit))
    findings += [Finding("", hit.said(), WHY, FIX) for hit in dead if (hit.file, hit.name) not in entries]
    names = {(hit.file, hit.name) for hit in dead}
    for file, name in entries:
        if (file, name) not in names:
            findings.append(
                Finding(
                    str(ALLOWED),
                    f"the entry for `{name}` of {file} matches nothing",
                    "a list with dead entries hides which exceptions are live",
                    "take the entry out: the name is used, or it is gone",
                )
            )
    return Verdict(findings, f"{len(files)} Python file(s) examined for unused code, {len(entries)} allowed")


def wide(root: Path, every: bool) -> list[str]:
    """What the gate does not judge, for a reader."""
    files = health.python_files(root)
    shown = set(files) if every else health.change(root).touched
    code = [path for path in files if not health.is_test(path)]
    with health.copied(root, files) as copy:
        hits = all_hits(copy, files)
        gate = {hit for hit in hits if judged(copy, hit)}
        lines = [f"left out by the gate — {hit.said()}" for hit in sorted(hits - gate) if hit.file in shown]
        for hit in sorted(all_hits(copy, code) - hits):
            if hit.file in shown and judged(copy, hit):
                lines.append(f"used by tests alone — {hit.said()}")
        ruff = [health.tool("ruff"), "check", "--isolated", "--no-cache", "--select", "ARG"]
        said = health.run_tool([*ruff, "--output-format", "concise", "."], copy, (0, 1)).stdout
    for line in said.splitlines():
        if line.split(":")[0] in shown:
            lines.append(f"unused argument — {line}")
    return lines


USED = "def used() -> int:\n    return 1\n\n\nprint(used())\n"
Run = Callable[..., tuple[int, str]]  # files, and the list's text where one is given: the exit, the lines
NO_ENTRY = "# no entry\n"
ENTRY = '[[allowed]]\nfile = "scripts/a.py"\nname = "gone"\nreason = "a caller outside the kit"\n'
GONE = "\n\ndef gone() -> int:\n    return 2\n"
HIDE = "# " + "noqa"  # in two parts, so that this file holds no such comment


def said_of(hit: str) -> str:
    return f"RED: {hit}\n  why: {WHY}\n  fix: {FIX}\n"


def judged_cases() -> dict[str, tuple[dict[str, str], str]]:
    """Each kind the gate judges: the files, and the first line it is red with."""
    return {
        "an unused function": ({"scripts/a.py": USED + GONE}, "scripts/a.py:8: unused function `gone`"),
        "an unused class": (
            {"scripts/a.py": USED + "\n\nclass Gone:\n    pass\n"},
            "scripts/a.py:8: unused class `Gone`",
        ),
        "an unused method": (
            {"scripts/a.py": "class A:\n    def gone(self) -> None:\n        pass\n\n\nA()\n"},
            "scripts/a.py:2: unused method `gone`",
        ),
        "an unused property": (
            {"scripts/a.py": "class A:\n    @property\n    def gone(self) -> int:\n        pass\n\n\nA()\n"},
            "scripts/a.py:2: unused property `gone`",
        ),
        "an unused constant": (
            {"scripts/a.py": USED + "GONE = 1\n"},
            "scripts/a.py:6: unused variable `GONE`",
        ),
        "an unused constant with its type, under an `if`": (
            {"scripts/a.py": USED + "if used():\n    GONE: int = 1\n"},
            "scripts/a.py:7: unused variable `GONE`",
        ),
        "an unused constant with one leading underscore": (
            {"scripts/a.py": USED + "_GONE = 1\n"},
            "scripts/a.py:6: unused variable `_GONE`",
        ),
        "an unused name of a loop of the top level": (
            {"scripts/a.py": USED + "for _ in range(1):\n    GONE = 1\n"},
            "scripts/a.py:7: unused variable `GONE`",
        ),
        "an unused name of a `with` of the top level": (
            {"scripts/a.py": USED + "with open(__file__) as gone:\n    pass\n"},
            "scripts/a.py:6: unused variable `gone`",
        ),
        "an unused alias of a type": (
            {"scripts/a.py": USED + "type Gone = int\n"},
            "scripts/a.py:6: unused variable `Gone`",
        ),
        "code after a `yield` that no run reaches": (
            {"scripts/a.py": "def f() -> object:\n    raise ValueError\n    yield\n    print(1)\n\n\nf()\n"},
            "scripts/a.py:3: unreachable code after 'raise'",
        ),
        "code after a `return`": (
            {"scripts/a.py": "def used() -> int:\n    return 1\n    print(2)\n\n\nused()\n"},
            "scripts/a.py:3: unreachable code after 'return'",
        ),
        "a dead name of a module that another module spells alike": (
            {
                "modules/const-a/plugin/scripts/a.py": "KEY = 1\n",
                "modules/const-b/plugin/scripts/b.py": "KEY = 1\nprint(KEY)\n",
            },
            "modules/const-a/plugin/scripts/a.py:1: unused variable `KEY`",
        ),
        "a dead name of the shared package": (
            {"shared/package/a.py": "GONE = 1\n"},
            "shared/package/a.py:1: unused variable `GONE`",
        ),
    }


def green_cases() -> dict[str, dict[str, str]]:
    field = "from dataclasses import dataclass\n\n\n@dataclass\nclass A:\n    left: int\n\n\nprint(A(1))\n"
    member = "from enum import Enum\n\n\nclass A(Enum):\n    LEFT = 1\n\n\nprint(list(A))\n"
    return {
        "code that is used": {"scripts/a.py": USED},
        "a name of a module that its tests alone use": {
            "modules/const-a/plugin/scripts/a.py": "KEY = 1\n",
            "modules/const-a/tests/test_a.py": "from a import KEY\n\nprint(KEY)\n",
        },
        "a name of the shared package that a module uses": {
            "shared/package/a.py": "KEY = 1\n",
            "modules/const-a/plugin/scripts/b.py": "from package.a import KEY\n\nprint(KEY)\n",
        },
        "a name of the shared package that one module of two uses": {
            "shared/package/a.py": "KEY = 1\n",
            "modules/const-a/plugin/scripts/b.py": "from package.a import KEY\n\nprint(KEY)\n",
            "modules/const-b/plugin/scripts/b.py": USED,
        },
        "a name marked as unused by its underscore": {
            "scripts/a.py": "first, _rest = 'a b'.split()\nfor _i in range(2):\n    print(first)\n"
        },
        "a private constant that is used": {"scripts/a.py": "_KEY = 1\nprint(_KEY)\n"},
        "a parameter, left to a reader": {
            "scripts/a.py": "def f(left: int) -> int:\n    return 1\n\n\nf(1)\n"
        },
        "a field of a dataclass, left to a reader": {"scripts/a.py": field},
        "a member of an enum, left to a reader": {"scripts/a.py": member},
        "a `yield` that makes a generator": {
            "scripts/a.py": "def f() -> object:\n    raise ValueError\n    yield\n\n\nf()\n"
        },
        "a hook that pytest calls": {"scripts/a.py": "def pytest_configure() -> None:\n    pass\n"},
        "a `noqa` comment that names a rule of Ruff": {
            "scripts/a.py": f"{USED}import os  {HIDE}: E402\nos\n"
        },
        "a file outside the three folders": {"scripts/a.py": USED, "docs/b.py": "GONE = 1\n"},
    }


def self_test() -> int:
    cases: list[tuple[str, bool]] = []
    with tempfile.TemporaryDirectory(prefix="dead-code-self-") as name:
        scratch = Path(name).resolve()

        def run(files: dict[str, str], entries: str = NO_ENTRY) -> tuple[int, str]:
            root = scratch / str(len(list(scratch.iterdir())))
            return health.captured(examine, health.repository(root, {**files, str(ALLOWED): entries}))

        for case, (files, first) in judged_cases().items():
            code, said = run(files)
            count = f"{len(files)} Python file(s) examined for unused code, 0 allowed"
            literal = f"{said_of(first)}RED: 1 finding(s) — {count}\n"
            cases.append((f"{case} is red, the report its literal text", (code, said) == (EXIT_RED, literal)))
        for case, files in green_cases().items():
            code, said = run(files)
            cases.append((f"{case} is green", code == EXIT_GREEN and said.startswith("GREEN: ")))
        cases += list_cases(run)
        cases.append(report_case(scratch))
        cases += broken_cases(run, scratch)
    return tell(cases)


def list_cases(run: Run) -> list[tuple[str, bool]]:
    """The list of names that stand, and the comments that would go round it."""
    live = "GREEN: 1 Python file(s) examined for unused code, 1 allowed\n"
    unmatched = f"RED: {ALLOWED}: the entry for `gone` of scripts/a.py matches nothing\n"
    cases = [("a name on the list is green", run({"scripts/a.py": USED + GONE}, ENTRY) == (EXIT_GREEN, live))]
    code, said = run({"scripts/a.py": USED}, ENTRY)
    cases.append(("an entry that matches nothing is red", code == EXIT_RED and said.startswith(unmatched)))
    code, said = run({"scripts/b.py": USED + GONE, "scripts/a.py": USED}, ENTRY)
    both = said.startswith("RED: scripts/b.py:8: unused function `gone`\n") and unmatched in said
    cases.append(("an entry holds for its own file alone", code == EXIT_RED and both))
    for case, comment in (
        ("no rule", HIDE),
        ("a code of Vulture", f"{HIDE}: V103"),
        ("F841", f"{HIDE}: F841"),
    ):
        code, said = run({"scripts/a.py": f"{USED}GONE = 1  {comment}\n"})
        first = "RED: scripts/a.py:6: a `noqa` comment hides this line from the check\n"
        cases.append((f"a `noqa` comment with {case} is red", code == EXIT_RED and said.startswith(first)))
    return cases


def report_case(scratch: Path) -> tuple[str, bool]:
    """The report on a file the change touches: a kind left out, a name tests alone use, an argument; and
    nothing of a file it does not touch, until every file is asked for."""
    text = "class A:\n    def __init__(self, left: int) -> None:\n        self.kept = 1\n\n\nKEY = A(1)\n"
    old = {"scripts/old.py": text.replace("KEY", "OLD"), "scripts/tests/t.py": "print('KEY', KEY, OLD)\n"}
    root = health.repository(scratch / "report", old)
    health.git(root, "switch", "-q", "-c", "work/x")
    health.commit(root, {"scripts/a.py": text})
    lines = [
        "left out by the gate — scripts/{}.py:2: unused variable `left`",
        "left out by the gate — scripts/{}.py:3: unused attribute `kept`",
        "used by tests alone — scripts/{}.py:6: unused variable `{}`",
        "unused argument — scripts/{}.py:2:24: ARG002 Unused method argument: `left`",
    ]
    touched = [line.format("a", "KEY") for line in lines]
    every = sorted([*touched, *(line.format("old", "OLD") for line in lines)])
    ok = wide(root, False) == touched and sorted(wide(root, True)) == every
    health.git(root, "switch", "-q", "-C", "main")
    health.git(root, "switch", "-q", "-c", "work/y")
    health.commit(
        root, {"scripts/old.py": old["scripts/old.py"].replace("        self.kept = 1\n", "        pass\n")}
    )
    health.commit(root, {"scripts/a.py": text.replace("\n\n\nKEY", "\n\nKEY")})
    ok = ok and any("scripts/a.py" in line and "`KEY`" in line for line in wide(root, False))
    return "the report tells what the gate leaves out, in the touched files or in all", ok


def broken_cases(run: Run, scratch: Path) -> list[tuple[str, bool]]:
    """The runs that could not run, each exit 1 with its reason and its fix, never a pass."""
    cases = []

    def told(case: str, first: str, result: tuple[int, str]) -> None:
        cases.append((f"{case} is BROKEN, never a pass", health.is_broken(first, result)))

    files = {"scripts/a.py": USED}
    missing = importlib.metadata.PackageNotFoundError
    with mock.patch.object(importlib.metadata, "distribution", side_effect=missing):
        told("Vulture not installed", "BROKEN: vulture is not installed for this python3 — fix: ", run(files))
    with mock.patch.object(importlib.metadata, "distribution", return_value=mock.Mock(version="1.0")):
        told("Vulture at another version", "BROKEN: vulture stands at 1.0 and the kit's CI runs ", run(files))
    crash = health.program(scratch / "crash", "echo it fell >&2\nexit 1\n")
    odd = health.program(scratch / "odd", "echo a line of another form\nexit 3\n")
    with mock.patch.object(health, "tool", return_value=crash):
        told("a tool that crashes", "BROKEN: crash exited 1: it fell — fix: ", run(files))
    with mock.patch.object(health, "tool", return_value=odd):
        told("output of another form", "BROKEN: a line of vulture was not read", run(files))
    for case, script, first in (
        ("a tool that names nothing", "exit 3\n", "BROKEN: vulture told of a finding and named none"),
        (
            "output that names another file",
            "echo 'b.py:1: x (60% confidence)'\nexit 3\n",
            "BROKEN: vulture named a",
        ),
        ("output that is no text", "printf '\\377\\n'\nexit 3\n", "BROKEN: a line of vulture was not read"),
    ):
        with mock.patch.object(health, "tool", return_value=health.program(scratch / "other", script)):
            told(case, first, run(files))
    told("a file that is no Python", "BROKEN: vulture exited 1: ", run({"scripts/a.py": "def (\n"}))
    told("a tree with no Python file", "BROKEN: no Python file under ", run({"docs/a.py": USED}))
    told("a list that is no TOML", f"BROKEN: {ALLOWED} is no TOML: ", run(files, "[[allowed\n"))
    told("a list with another key", f"BROKEN: {ALLOWED} holds something other", run(files, "names = []\n"))
    told(
        "an entry with no reason",
        f"BROKEN: entry 1 of {ALLOWED} has",
        run(files, ENTRY[: ENTRY.index("reason")]),
    )
    empty = ENTRY.replace("a caller outside the kit", " ")
    told("an entry with an empty reason", f"BROKEN: entry 1 of {ALLOWED} has an empty", run(files, empty))
    return cases


if __name__ == "__main__":
    sys.exit(health.run_check(sys.argv[1:], examine, wide, self_test))
