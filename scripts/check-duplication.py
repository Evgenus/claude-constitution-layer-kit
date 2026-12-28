#!/usr/bin/env python3
"""Kit check, never shipped in a module: a change adds no copy of code that the kit already holds.

jscpd finds the blocks that stand twice in the Python of `modules/`, `scripts/` and `shared/`. The tree holds
older copies, and they are not judged: a copy is a finding when the change under judgment adds `NEW_LINES` of
its lines or more on one side, blank lines and comments counted and import lines not. The change is a work
branch since its merge base with the trunk, and on the trunk the last landed change, both with the working
tree. So a small edit inside an old copy, code that moves down as lines come in above it, and a file whose
rename git holds are green. An edit of ten lines or more in an old copy is red, and so is a block that has a
copy and moves elsewhere, since git gives both as added. A block under `MIN_TOKENS` tokens is too small to be
a copy, whatever its lines.

The tool's own baseline is not used. It knows a copy by its content, so one edited line of an old copy makes
a new one.

Left out: test code (`tests/`, the shared `testing/`, `layered-fixture/`), which a reader judges; and a copy
between two entry files, `modules/<name>/plugin/scripts/<entry>.py`. Those open with the same block on
purpose, since it runs before the shared package can be imported. The pair is left out wherever the copy
stands in them, since nothing marks where that block ends. A copy inside one entry file, or between one and a
file of another kind, is judged.

jscpd pairs each block with the first file that holds it, and names no other pair. So the gate gives it no
test code, puts the entry files last, and reads each entry file that the change touches once more on its own.
A file or a pair that is left out then hides no copy that is judged.

A copy that is meant to stay is declared by a trailer, in the last paragraph of the message of a commit of
the change: `Copy-Kept: <file> <file> — <reason>`. It covers every copy between those two files that this
change adds, and no later one. A file with a copy inside itself is named twice. A trailer of another form, or
one that matches no copy, is a note and no finding, since a pushed message is not rewritten.
`jscpd:` with `ignore` after it in a file hides code from the tool, so it is red.

Modes:  no arguments      judge the change;
        --report [--all]  the copies a reader judges, in the files the change touches or in all:
                          every exact copy, the older ones and those left out above included (with `--all`
                          only those of `WIDE_TOKENS` tokens or more), copies with other names in them, and
                          functions that are nearly the same, each with the number
                          of its lines the change adds;
        --self-test       prove the check on throwaway repositories, jscpd run for real: green for old copies
                          in every ordinary edit, for what is left out and for a declared copy; red for a new
                          copy wherever it stands, whatever else holds the block and whatever a person's git
                          configuration says; red for a marker that hides; BROKEN for a tool that
                          crashes or prints a report that cannot be read, and for a clone with no trunk.
Exit:   0 green; 2 a finding; 1 the check could not run.
"""

from __future__ import annotations

import ast
import json
import re
import sys
import tempfile
from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any
from unittest import mock

import kit_code_health as health
from kit_check import EXIT_GREEN, EXIT_RED, Broken, Finding, tell
from kit_code_health import Verdict

NEW_LINES = 10  # the fewest added lines of one side that make a copy new
MIN_TOKENS, MIN_LINES = 25, 5  # the smallest copy jscpd tells of; ten lines of code mostly hold more
WIDE_TOKENS = 50  # the same for the report on every file, where smaller blocks would bury the rest
TRAILER = "Copy-Kept"
DECLARED = re.compile(r"(?P<one>\S+) (?P<two>\S+) (?:—|–|--|-) (?P<reason>\S.*)")
ENTRY = re.compile(r"modules/[^/]+/plugin/scripts/[^/]+\.py")
LAST = "zz-entries/"  # the folder of the copy that jscpd reads last
MARKER = "jscpd:" + "ignore"  # in two parts, so that this file does not hold it
WHY = "a fix made in one copy is missed in the other, and no test shows it"


@dataclass(frozen=True, order=True)
class Side:
    file: str
    first: int
    last: int

    def __str__(self) -> str:
        return f"{self.file}:{self.first}-{self.last}"


@dataclass(frozen=True, order=True)
class Clone:
    one: Side
    two: Side

    @property
    def files(self) -> frozenset[str]:
        return frozenset({self.one.file, self.two.file})


def clones(copy: Path, *options: str, small: bool = False) -> list[Clone]:
    """What jscpd finds in the copied tree, each pair once, by the paths of the kit. It reads no file
    under the least size, which is a fault of the run unless the tree is known to be `small`."""
    out = Path(tempfile.mkdtemp(prefix="out-", dir=copy))
    command = [health.tool("jscpd"), "--format", "python", "--no-gitignore", "--max-size", "100mb"]
    command += ["--max-lines", "1000000", "--reporters", "json", "--output", str(out), *options, "."]
    health.run_tool(command, copy, (0,))
    try:
        held = json.loads((out / "jscpd-report.json").read_text(encoding="utf-8"))
        read = held["statistics"]["total"]["sources"]
        found = [clone_of(each) for each in held["duplicates"]]
    except (OSError, ValueError, KeyError, TypeError) as bad:
        raise Broken(f"the report of jscpd was not read: {bad!r} — fix: read it, and mend `clones`") from bad
    if not read and not small:
        raise Broken("jscpd read no file — fix: run it by hand on the kit, and mend the options of `clones`")
    return sorted(found)


def side(held: dict[str, Any]) -> Side:
    return Side(held["name"].removeprefix(LAST), int(held["start"]), int(held["end"]))


def clone_of(held: dict[str, Any]) -> Clone:
    one, two = sorted((side(held["firstFile"]), side(held["secondFile"])))
    return Clone(one, two)


def exact(copy: Path, tokens: int, small: bool = False) -> list[Clone]:
    return clones(copy, "--min-tokens", str(tokens), "--min-lines", str(MIN_LINES), small=small)


def inside_entries(root: Path, touched: Iterable[str]) -> set[Clone]:
    """The copies inside each touched entry file, read alone, so that no other entry file stands before it."""
    found: set[Clone] = set()
    for path in touched:
        if ENTRY.fullmatch(path) and (root / path).is_file():
            with health.copied(root, [path], placed) as copy:
                found.update(exact(copy, MIN_TOKENS, small=True))
    return found


def placed(path: str) -> str:
    return LAST + path if ENTRY.fullmatch(path) else path


def judged(clone: Clone) -> bool:
    """Whether the gate judges the copy: not where its sides are two entry files."""
    return len(clone.files) == 1 or not all(ENTRY.fullmatch(file) for file in clone.files)


def imports(root: Path, file: str) -> set[int]:
    """The lines of a file that import statements take."""
    lines: set[int] = set()
    for node in ast.walk(health.tree_of(root, file)):
        if isinstance(node, ast.Import | ast.ImportFrom):
            lines.update(range(node.lineno, (node.end_lineno or node.lineno) + 1))
    return lines


def new_lines(root: Path, clone: Clone, added: dict[str, frozenset[int]]) -> int:
    """The lines of the copy that the change adds, on the side where it adds more."""
    counts = [0]
    for place in (clone.one, clone.two):
        if gained := added.get(place.file, frozenset()) & set(range(place.first, place.last + 1)):
            counts.append(len(gained - imports(root, place.file)))
    return max(counts)


def declarations(root: Path, base: str) -> tuple[set[frozenset[str]], list[str]]:
    """The pairs of files that a trailer of the change names, and the values that name none."""
    form = f"--format=%(trailers:key={TRAILER},valueonly,unfold)"
    pairs, unread = set(), []
    for value in health.git(root, "log", form, f"{base}..HEAD").splitlines():
        if not value.strip():
            continue
        if read := DECLARED.fullmatch(value.strip()):
            pairs.add(frozenset({read["one"], read["two"]}))
        else:
            unread.append(value.strip())
    return pairs, unread


def fix(clone: Clone) -> str:
    return (
        "keep the block once and import it: a `scripts/kit_*.py` file for the kit's own scripts, the shared"
        " package for modules where rule 2 of plc-0009-shared-code admits it; a copy meant to stay is"
        f" declared in the last paragraph of a commit message: {TRAILER}: {clone.one.file} {clone.two.file} —"
        " <reason>"
    )


def markers(root: Path, files: Sequence[str]) -> list[Finding]:
    return [
        Finding(
            path,
            f"the text `{MARKER}` hides code of this file from the check",
            "an exception hidden in the code is seen by no one, and it holds for every later copy",
            f"take it out, and declare the copy by the trailer {TRAILER}",
        )
        for path in files
        if MARKER in health.text_of(root, path)
    ]


def examine(root: Path) -> Verdict:
    files = health.python_files(root)
    change = health.change(root)
    findings = markers(root, files)
    with health.copied(root, [path for path in files if not health.is_test(path)], placed) as copy:
        found = sorted({*exact(copy, MIN_TOKENS), *inside_entries(root, change.touched)})
    kept, unread = declarations(root, change.base)
    notes = [f"the trailer `{TRAILER}: {value}` names no two files and a reason" for value in unread]
    used = set()
    for clone in filter(judged, found):
        count = new_lines(root, clone, change.added)
        if count < NEW_LINES:
            continue
        if clone.files in kept:
            used.add(clone.files)
            continue
        what = f"{clone.one} and {clone.two} hold the same code, {count} line(s) of it added by this change"
        findings.append(Finding("", what, WHY, fix(clone)))
    for pair in sorted(sorted(pair) for pair in kept - used):
        notes.append(f"the trailer {TRAILER} for {' and '.join(pair)} matches no new copy")
    examined = f"{len(files)} Python file(s) examined for copies, {change.label}: {len(change.added)} changed"
    return Verdict(findings, f"{examined}, {len(used)} pair(s) of files with a declared copy", notes)


def wide(root: Path, every: bool) -> list[str]:
    """Every copy, for a reader, those the gate judges included: once, under the first kind that finds it."""
    files = health.python_files(root)
    change = health.change(root)
    shown = set(files) if every else change.touched
    lines: list[str] = []
    told: set[Clone] = set()
    with health.copied(root, files) as copy:
        kinds = (
            ("the same", exact(copy, WIDE_TOKENS if every else MIN_TOKENS)),
            ("the same but for names", clones(copy, "--ignore-identifiers", "--min-tokens", "70")),
            ("nearly the same function", clones(copy, "--similarity=0.85", "--kind", "ast")),
        )
    for word, found in kinds:
        for clone in found:
            if clone in told or not clone.files & shown:
                continue
            told.add(clone)
            count = new_lines(root, clone, change.added)
            lines.append(f"{word} — {clone.one} and {clone.two}, {count} line(s) added by the change")
    return lines


def block(name: str, count: int = 12, first: int = 1) -> str:
    """A function of `count` lines, each its own, long enough for jscpd to tell of its copy."""
    body = [f"    total += source[{first + n}] * {first + n} + len(str(source))\n" for n in range(count - 2)]
    return f"def {name}(source: list[int], total: int) -> int:\n{''.join(body)}    return total\n"


def alone(name: str) -> str:
    """Code of its own, which stands nowhere else."""
    return f'"""The file {name}."""\n\nprint(__name__)\nNAME = "{name}"\n'


OLD = {"scripts/a.py": alone("a") + block("f"), "scripts/b.py": alone("b") + block("f")}
BLOCK = block("f")


def self_test() -> int:
    cases: list[tuple[str, bool]] = []
    with tempfile.TemporaryDirectory(prefix="duplication-self-") as name:
        scratch = Path(name).resolve()
        cases += green_cases(scratch)
        cases += red_cases(scratch)
        cases += trailer_cases(scratch)
        cases.append(report_case(scratch))
        cases += broken_cases(scratch)
    return tell(cases)


def branch(
    scratch: Path, before: dict[str, str], after: dict[str, str | None], message: str = "a change"
) -> Path:
    """A repository whose trunk holds `before` and whose work branch, checked out, adds `after`."""
    root = health.repository(scratch / str(len(list(scratch.iterdir()))), before)
    health.git(root, "switch", "-q", "-c", "work/x")
    if after:
        health.commit(root, after, message)
    return root


def green_cases(scratch: Path) -> list[tuple[str, bool]]:
    one = {"scripts/a.py": alone("a") + BLOCK}
    entry = "modules/const-{}/plugin/scripts/check-{}.py"
    imported = "".join(f"from package.part_{n} import name_{n}, other_{n}\n" for n in range(12))
    changes: dict[str, tuple[dict[str, str], dict[str, str | None]]] = {
        "a tree with no change": (OLD, {}),
        "an old copy that moved down": (
            OLD,
            {"scripts/a.py": "import os\n\nprint(os.name)\n" + OLD["scripts/a.py"]},
        ),
        "an old copy with an edited line": (
            OLD,
            {file: text.replace("source[3] * 3", "source[3] * 33") for file, text in OLD.items()},
        ),
        "a renamed file that holds an old copy": (
            OLD,
            {"scripts/b.py": None, "scripts/c.py": OLD["scripts/b.py"]},
        ),
        "a new entry file with the opening block of the others": (
            {entry.format("a", "a"): alone("a") + BLOCK},
            {entry.format("b", "b"): alone("b") + BLOCK},
        ),
        "a copy in a test": (one, {"scripts/tests/b.py": alone("b") + BLOCK}),
        "a copy with fewer added lines than the least": (
            {"scripts/a.py": alone("a") + block("f", 9)},
            {"scripts/b.py": alone("b") + block("f", 9)},
        ),
        "a copy of import lines alone": (
            {"scripts/a.py": imported + alone("a")},
            {"scripts/b.py": imported + alone("b")},
        ),
        "a copy in a file outside the three folders": (one, {"docs/b.py": alone("b") + BLOCK}),
    }
    cases = []
    for case, (before, after) in changes.items():
        code, said = health.captured(examine, branch(scratch, before, after))
        cases.append((f"{case} is green", code == EXIT_GREEN and said.startswith("GREEN: ")))
    return cases


def red_cases(scratch: Path) -> list[tuple[str, bool]]:
    one = {"scripts/a.py": alone("a") + BLOCK}
    module = "modules/const-{}/plugin/scripts/gate_{}/work.py"
    in_a, in_b = module.format("a", "a"), module.format("b", "b")
    whole = alone("a") + BLOCK + "\n\nprint(f)\n\n\n" + BLOCK
    changes: dict[str, tuple[dict[str, str], dict[str, str | None], str, str, int]] = {
        "a block pasted inside scripts/": (
            one, {"scripts/b.py": alone("b") + BLOCK}, "scripts/a.py:5-16", "scripts/b.py:5-16", 2
        ),
        "a block pasted across modules": (
            {in_a: alone("a") + BLOCK}, {in_b: alone("b") + BLOCK}, f"{in_a}:5-16", f"{in_b}:5-16", 2
        ),
        "a block pasted inside its own file": (
            one, {"scripts/a.py": whole}, "scripts/a.py:5-16", "scripts/a.py:22-33", 1
        ),
        "a copy of exactly the least number of lines": (
            {"scripts/a.py": alone("a") + block("f", 10)}, {"scripts/b.py": alone("b") + block("f", 10)},
            "scripts/a.py:5-14", "scripts/b.py:5-14", 2,
        ),
    }  # fmt: skip
    cases = []
    for case, (before, after, left, right, files) in changes.items():
        root = branch(scratch, before, after)
        size = int(right.split("-")[-1]) - int(right.split(":")[1].split("-")[0]) + 1
        cases.append((f"{case} is red, the report its literal text", red(root, left, right, size, files)))
    cases += hidden_cases(scratch)
    waiting = branch(scratch, one, {})
    (waiting / "scripts/b.py").write_text(alone("b") + BLOCK, encoding="utf-8")
    sides = ("scripts/a.py:5-16", "scripts/b.py:5-16")
    cases.append(("a copy in a file git does not hold yet is red", red(waiting, *sides, 12, 2)))
    trunk = health.repository(scratch / "trunk", one)
    health.commit(trunk, {"scripts/b.py": alone("b") + BLOCK})
    code, said = health.captured(examine, trunk)
    cases.append(
        ("a copy that landed last on the trunk is red there", code == EXIT_RED and str(sides[1]) in said)
    )
    health.commit(trunk, {"scripts/c.py": alone("c")})
    code, said = health.captured(examine, trunk)
    cases.append(("and it is an old copy once another change landed", code == EXIT_GREEN))
    health.git(trunk, "switch", "-q", "--detach", "main~1")
    health.git(trunk, "branch", "-f", "main", "HEAD")
    code, said = health.captured(examine, trunk)
    cases.append(("a detached checkout of the trunk is judged as the trunk", code == EXIT_RED))
    stale = branch(scratch, one, {"scripts/b.py": alone("b") + BLOCK})
    health.git(stale, "update-ref", "refs/remotes/origin/main", "HEAD")
    health.commit(stale, {"scripts/c.py": alone("c")})
    code, said = health.captured(examine, stale)
    cases.append(("a landed copy is old where the local trunk is behind the remote's", code == EXIT_GREEN))
    code, said = health.captured(examine, branch(scratch, {**OLD, "scripts/c.py": f"# {MARKER}-start\n"}, {}))
    first = f"RED: scripts/c.py: the text `{MARKER}` hides code of this file from the check\n"
    cases.append(("a marker that hides code is red", code == EXIT_RED and said.startswith(first)))
    return cases


SHORT = """def load(path: str) -> str | None:
    if not path:
        return None
    try:
        with open(path) as held:
            text = held.read()
    except OSError:
        return None

    return text
"""


def hidden_cases(scratch: Path) -> list[tuple[str, bool]]:
    """New copies that something else could keep from the gate: a second holder of the block, its size, its
    text, a setting of a person, an attribute of a file."""
    work = "modules/const-{}/plugin/scripts/gate/work.py".format
    entry = "modules/const-{}/plugin/scripts/check-{}.py".format
    test = "modules/const-a/tests/t.py"

    def held(*paths: str, text: str = BLOCK) -> dict[str, str]:
        return {path: alone(path) + text for path in paths}

    twice = alone("a") + BLOCK + "\n\nprint(f)\n\n\n" + BLOCK
    header = '"""\n++ b/scripts/other.py\n"""\n'
    changes: dict[str, tuple[dict[str, str], dict[str, str], str, str]] = {
        "a copy whose block an older test holds too": (
            held(test, work("b")), held(work("c")), work("b"), work("c")
        ),
        "two new copies beside one in a test": (held(test), held(work("b"), work("c")), work("b"), work("c")),
        "a new entry file that copies a file of another kind, an old entry file holding the block too": (
            held(entry("a", "a"), work("c")), held(entry("b", "b")), entry("b", "b"), work("c")
        ),
        "a new file that copies an entry file": (
            held(entry("a", "a")), held(work("b")), entry("a", "a"), work("b")
        ),
        "a block pasted twice into one entry file": (
            {}, {entry("a", "a"): twice}, entry("a", "a"), entry("a", "a")
        ),
        "a block pasted twice into one entry file, another one holding it too": (
            held(entry("a", "a")), {entry("b", "b"): twice}, entry("b", "b"), entry("b", "b")
        ),
        "a copy below a text with lone carriage returns": (
            held("scripts/a.py"), {"scripts/b.py": 'TEXT = """' + "\r" * 20 + '"""\n' + BLOCK},
            "scripts/a.py", "scripts/b.py",
        ),
        "a copied function of ten short lines": (
            held("scripts/a.py", text=SHORT), held("scripts/b.py", text=SHORT), "scripts/a.py", "scripts/b.py"
        ),
        "a copy after a hunk whose text looks like the header of a file": (
            {**held("scripts/a.py"), "scripts/b.py": alone("b")},
            {"scripts/b.py": header + alone("b") + BLOCK}, "scripts/a.py", "scripts/b.py",
        ),
    }  # fmt: skip
    cases = []
    for case, (before, after, one, two) in changes.items():
        root = branch(scratch, {"scripts/base.py": alone("base"), **before}, {**after})
        code, said = health.captured(examine, root)
        named = [
            line for line in said.splitlines() if line.startswith(f"RED: {one}:") and f" and {two}:" in line
        ]
        cases.append((f"{case} is red", code == EXIT_RED and len(named) == 1))
    names = [f"NAME_{n} = {n}\n" for n in range(20)]
    small = {"scripts/b.py": "".join(names), **held("scripts/a.py")}
    edited = {"scripts/b.py": "".join(["NAME_0 = 7\n", *names[1:-1], "NAME_19 = 7\n"])}
    for name, value in (
        ("diff.interHunkContext", "40"), ("diff.noprefix", "true"), ("diff.external", "false"),
        ("color.ui", "always"), ("diff.renames", "false"),
    ):  # fmt: skip
        root = branch(scratch, small, {**edited, **held("scripts/c.py")})
        health.git(root, "config", name, value)
        code, said = health.captured(examine, root)
        ok = code == EXIT_RED and " and scripts/c.py:5-16 hold" in said
        cases.append((f"a new copy is red under the setting {name}", ok))
    root = branch(scratch, small, {".gitattributes": "*.py -diff\n", **held("scripts/c.py")})
    code, said = health.captured(examine, root)
    cases.append(("a new copy is red where git is told that Python is no text", code == EXIT_RED))
    return cases


def red(root: Path, left: str, right: str, size: int, files: int) -> bool:
    """Whether the check on `root` prints one finding for these two sides, word for word, and exits 2."""
    base = health.git(root, "rev-parse", "--short", "main").strip()
    one, two = left.split(":")[0], right.split(":")[0]
    literal = (
        f"RED: {left} and {right} hold the same code, {size} line(s) of it added by this change\n"
        "  why: a fix made in one copy is missed in the other, and no test shows it\n"
        "  fix: keep the block once and import it: a `scripts/kit_*.py` file for the kit's own scripts, the"
        " shared package for modules where rule 2 of plc-0009-shared-code admits it; a copy meant to stay is"
        f" declared in the last paragraph of a commit message: Copy-Kept: {one} {two} — <reason>\n"
        f"RED: 1 finding(s) — {files} Python file(s) examined for copies, the change since {base}: 1 changed,"
        " 0 pair(s) of files with a declared copy\n"
    )
    return health.captured(examine, root) == (EXIT_RED, literal)


def trailer_cases(scratch: Path) -> list[tuple[str, bool]]:
    one = {"scripts/a.py": alone("a") + BLOCK}
    pasted: dict[str, str | None] = {"scripts/b.py": alone("b") + BLOCK}

    def said(value: str) -> tuple[int, str]:
        return health.captured(examine, branch(scratch, one, pasted, f"A copy\n\n{TRAILER}: {value}\n"))

    code, text = said("scripts/b.py scripts/a.py — it goes with the next change")
    declared = code == EXIT_GREEN and text.endswith(", 1 pair(s) of files with a declared copy\n")
    cases = [("a copy declared by the trailer is green, its files in either order", declared)]
    code, text = said("scripts/a.py scripts/b.py")
    note = f"note: the trailer `{TRAILER}: scripts/a.py scripts/b.py` names no two files and a reason\n"
    cases.append(
        ("a trailer with no reason covers nothing, and a note says so", code == EXIT_RED and note in text)
    )
    code, text = said("scripts/a.py scripts/c.py — another copy")
    note = f"note: the trailer {TRAILER} for scripts/a.py and scripts/c.py matches no new copy\n"
    cases.append(
        ("a trailer for other files covers nothing, and a note says so", code == EXIT_RED and note in text)
    )
    root = branch(scratch, one, pasted, f"A copy\n\n{TRAILER}: scripts/a.py scripts/b.py — kept\n")
    health.git(root, "switch", "-q", "main")
    health.git(root, "merge", "-q", "--ff-only", "work/x")
    health.git(root, "switch", "-q", "-c", "work/y")
    more = block("g", first=40)
    health.commit(
        root, {file: alone(file[8]) + BLOCK + "\n\n" + more for file in ("scripts/a.py", "scripts/b.py")}
    )
    code, text = health.captured(examine, root)
    cases.append(("a landed trailer covers no later copy between its files", code == EXIT_RED))
    return cases


def report_case(scratch: Path) -> tuple[str, bool]:
    """The report on the touched files: a copy in a test, one with other names in it, and a function that is
    nearly the same; the old copies come with every file asked for."""
    other = BLOCK.replace("source", "taken").replace("total", "whole")
    near = BLOCK.replace("    return total\n", "    print(total)\n    return total\n")
    after: dict[str, str | None] = {
        "scripts/tests/c.py": alone("c") + block("f", first=40),
        "scripts/d.py": alone("d") + block("f", first=40),
        "scripts/e.py": alone("e") + other,
    }
    root = branch(scratch, OLD, after)
    old = "the same — scripts/a.py:5-16 and scripts/b.py:5-16, 0 line(s) added by the change"
    part, whole = wide(root, False), wide(root, True)
    ok = (
        "the same — scripts/d.py:5-16 and scripts/tests/c.py:5-16, 12 line(s) added by the change" in part
        and old not in part
        and old in whole
    )
    ok = ok and any(line.startswith("the same but for names — ") and "scripts/e.py" in line for line in part)
    shorter = branch(scratch, OLD, {"scripts/a.py": OLD["scripts/a.py"].replace("print(__name__)\n", "")})
    ok = ok and wide(shorter, False) == [old.replace("a.py:5-16", "a.py:4-15")]
    root = branch(scratch, {"scripts/a.py": alone("a") + BLOCK}, {"scripts/b.py": alone("b") + near})
    ok = ok and any(line.startswith("nearly the same function — ") for line in wide(root, False))
    return "the report tells what the gate leaves out, in the touched files or in all", ok


def broken_cases(scratch: Path) -> list[tuple[str, bool]]:
    """The runs that could not run, each exit 1 with its reason and its fix, never a pass."""
    cases = []

    def told(case: str, first: str, result: tuple[int, str]) -> None:
        cases.append((f"{case} is BROKEN, never a pass", health.is_broken(first, result)))

    root = branch(scratch, OLD, {})
    for name, script, first in (
        ("crash", "echo it fell >&2\nexit 1\n", "BROKEN: crash exited 1: it fell — fix: "),
        ("no text", "printf '\\377' >&2\nexit 1\n", "BROKEN: no text exited 1: "),
        ("silent", "exit 0\n", "BROKEN: the report of jscpd was not read: FileNotFoundError"),
    ):
        program = health.program(scratch / name, script)
        with mock.patch.object(health, "tool", return_value=program):
            told(f"a tool that is {name}", first, health.captured(examine, root))
    small = branch(scratch, {"scripts/a.py": "A = 1\n"}, {})
    told("a run that read no file", "BROKEN: jscpd read no file", health.captured(examine, small))
    quoted = branch(scratch, OLD, {'scripts/"c".py': alone("c") + BLOCK})
    told("a name that git quotes", "BROKEN: git quotes the name ", health.captured(examine, quoted))
    health.git(root, "branch", "-D", "main")
    told(
        "a clone with no trunk", "BROKEN: no branch main, local or of origin", health.captured(examine, root)
    )
    return cases


if __name__ == "__main__":
    sys.exit(health.run_check(sys.argv[1:], examine, wide, self_test))
