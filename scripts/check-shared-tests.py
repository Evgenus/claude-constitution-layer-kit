#!/usr/bin/env python3
"""Kit check, never shipped in a module: the tests of the shared package's own folder pass.

The shared package holds, beside the gate code every module runs, two kinds of code that the acceptance items
of the modules do not reach. One is the kit's own procedures, which no module calls: the feedback tools are
the first (R10 of dec-0165-feedback-by-a-pasted-text-and-kit-tools). The other is the runner of a module's
diagnosis, with the parts that its judges and checks share (R5 of
dec-0168-a-clean-reader-and-shared-parts-of-the-diagnoses). The tests of both that need no module stand in
`shared/tests/`, outside the package, and this check runs them. It runs pytest once on that folder, from the
kit root, with `-W error` as a module's fixtures run, and with this tree's `shared/` first on PYTHONPATH, so
that the package under test is the change's own and never a release a person installed.

Modes:  no arguments   run the tests of shared/tests; GREEN with the number passed and skipped, or RED with
                       pytest's own output and the fix when a test fails or no test is collected;
        --self-test    prove the check on throwaway copies, each with small tests of its own: green on tests
                       that pass; red on a failing test, on a folder where no test is collected and on a
                       test that raises a warning, which counts as an error; BROKEN
                       for a missing pytest, a missing test folder and tests pytest cannot collect; and green
                       on a copy whose package reports a version of its own while another copy of the package
                       stands first on the PYTHONPATH the check is started with.
Exit:   0 green; 2 a test fails or none is collected; 1 the check could not run (pytest missing, the test
        folder or the package gone, pytest unable to collect or to finish, its summary unread).
"""

from __future__ import annotations

import argparse
import contextlib
import io
import os
import sys
import tempfile
from pathlib import Path
from unittest import mock

from kit_pins import install_all
from kit_pytest import (
    EXIT_BROKEN,
    EXIT_GREEN,
    EXIT_RED,
    Broken,
    Counts,
    Have,
    Suite,
    Verdict,
    installed,
)

KIT = Path(__file__).resolve().parent.parent
SHARED = Path("shared")
TESTS = SHARED / "tests"
PACKAGE = SHARED / "constitution_layer_kit"
WHAT = "the tests of the shared package's own folder do not pass"
WHY = (
    "they alone test the feedback tools and the shared parts of the diagnosis by themselves, so a defect"
    " there can reach a release with no other gate to show it"
)
FIX = (
    f"read pytest's output above and repair the code under {PACKAGE.as_posix()} or the test under"
    f" {TESTS.as_posix()}; rerun with PYTHONPATH=shared python3 -m pytest {TESTS.as_posix()} -W error"
)
NONE_COLLECTED = "no test was collected"
PYTEST_NONE = 5  # pytest's exit when no test was collected
SUITE = Suite(TESTS.as_posix(), "test", f"PYTHONPATH=shared python3 -m pytest {TESTS.as_posix()} -W error")


def environment(root: Path) -> dict[str, str]:
    """The check's own environment, with `root`'s shared/ first on PYTHONPATH, before whatever the check was
    started with."""
    inherited = os.environ.get("PYTHONPATH", "")
    path = os.pathsep.join(part for part in (str((root / SHARED).resolve()), inherited) if part)
    return {**os.environ, "PYTHONPATH": path}


def examine(root: Path, have: Have = installed) -> Verdict:
    """The tests of `root`'s shared/tests against `root`'s shared package."""
    if not have("pytest"):
        raise Broken(
            f"pytest not installed for {sys.executable}, and the shared package's tests run under it — fix:"
            f" {install_all('pytest')}"
        )
    if not (root / TESTS).is_dir():
        raise Broken(f"{TESTS.as_posix()} is gone — fix: restore it, git restore {TESTS.as_posix()}")
    if not (root / PACKAGE / "__init__.py").is_file():
        raise Broken(
            f"{PACKAGE.as_posix()} is gone: it holds no __init__.py — fix: restore it, git restore"
            f" {PACKAGE.as_posix()}"
        )
    done = SUITE.run(root, TESTS.as_posix(), env=environment(root))
    if done.returncode == PYTEST_NONE:
        return Verdict(EXIT_RED, Counts(0, 0, 0), done.stdout + done.stderr)
    return SUITE.verdict(done)


def report(verdict: Verdict) -> int:
    counts = verdict.counts
    if verdict.code == EXIT_GREEN:
        print(
            "GREEN: the tests of the shared package's own folder pass —"
            f" {counts.passed} passed, {counts.skipped} skipped ({TESTS.as_posix()})"
        )
        return EXIT_GREEN
    print(verdict.output.rstrip())
    if counts.run + counts.skipped == 0:
        print(f"RED: {WHAT} — {NONE_COLLECTED} ({TESTS.as_posix()})")
    else:
        print(
            f"RED: {WHAT} — {counts.failed} failed, {counts.passed} passed, {counts.skipped} skipped"
            f" ({TESTS.as_posix()})"
        )
    print(f"  why: {WHY}")
    print(f"  fix: {FIX}")
    return EXIT_RED


def broken(message: str, output: str = "") -> int:
    if output.strip():
        print(output.rstrip())
    print(f"BROKEN: {message}")
    print("BROKEN: the check could not run — 0 tests examined")
    return EXIT_BROKEN


def run_captured(root: Path, have: Have = installed) -> tuple[int, str]:
    """The check's exit code and everything it printed, for a case to read."""
    printed = io.StringIO()
    with contextlib.redirect_stdout(printed):
        try:
            code = report(examine(root, have))
        except Broken as bad:
            code = broken(str(bad), bad.output)
    return code, printed.getvalue()


PASSING = (
    "def test_one() -> None:\n    assert 1 + 1 == 2\n\n\ndef test_two() -> None:\n    assert 'a' < 'b'\n"
)
FAILING = "def test_passes() -> None:\n    assert True\n\n\ndef test_fails() -> None:\n    assert 1 == 2\n"
EMPTY = "VALUE = 1\n"
WARNING = (
    "import warnings\n\n\ndef test_passes() -> None:\n    assert True\n\n\n"
    "def test_warns() -> None:\n    warnings.warn('a warning', UserWarning, stacklevel=1)\n"
)
UNREADABLE = "def (\n"
SCRATCH_VERSION = "0.0.0+tree"
DECOY_VERSION = "0.0.0+installed"
OWN_PACKAGE = (
    "from pathlib import Path\n\nimport constitution_layer_kit\n\n\n"
    "def test_the_package_is_the_trees_own() -> None:\n"
    f"    assert constitution_layer_kit.__version__ == {SCRATCH_VERSION!r}\n"
    "    here = Path(__file__).resolve().parent.parent\n"
    "    assert Path(constitution_layer_kit.__file__).resolve().parent.parent == here\n"
)


def tree(into: Path, name: str, tests: dict[str, str] | None, version: str = SCRATCH_VERSION) -> Path:
    """A throwaway kit root in `into`: a shared package that reports `version`, and shared/tests holding
    `tests`, each file by its name, or no such folder for None. The kit's own tree is never touched."""
    root = into / name
    (root / PACKAGE).mkdir(parents=True)
    (root / PACKAGE / "__init__.py").write_text(f"__version__ = {version!r}\n", encoding="utf-8")
    if tests is None:
        return root
    (root / TESTS).mkdir()
    for file, text in tests.items():
        (root / TESTS / file).write_text(text, encoding="utf-8")
    return root


def self_test() -> int:
    """Red→green on throwaway copies: each case's exit and its literal lines, typed by hand."""
    cases: list[tuple[str, bool]] = []
    with tempfile.TemporaryDirectory(prefix="shared-tests-self-") as name:
        scratch = Path(name)
        cases += green_cases(scratch)
        cases += red_cases(scratch)
        cases += broken_cases(scratch)
    for case, ok in cases:
        print(f"[{'ok' if ok else 'FAIL'}] {case}")
    failed = sum(not ok for _, ok in cases)
    print(f"{len(cases) - failed}/{len(cases)} cases green")
    return EXIT_GREEN if failed == 0 else EXIT_RED


def green_cases(scratch: Path) -> list[tuple[str, bool]]:
    """Tests that pass are green, with their number; and the package they import is the tree's own, even
    where another copy of it stands first on the PYTHONPATH the check is started with, as an installed
    release stands on the interpreter's path."""
    line = "GREEN: the tests of the shared package's own folder pass — 2 passed, 0 skipped (shared/tests)"
    code, said = run_captured(tree(scratch, "passing", {"test_passing.py": PASSING}))
    cases = [("tests that pass are green, with their number", code == EXIT_GREEN and said.strip() == line)]
    decoy = tree(scratch, "decoy", {}, version=DECOY_VERSION)
    own = tree(scratch, "own", {"test_own.py": OWN_PACKAGE})
    with mock.patch.dict(os.environ, {"PYTHONPATH": str(decoy / SHARED)}):
        code, said = run_captured(own)
    one = "GREEN: the tests of the shared package's own folder pass — 1 passed, 0 skipped (shared/tests)"
    cases.append(
        (
            "the package under test is the tree's own, never another copy on the inherited PYTHONPATH",
            code == EXIT_GREEN and said.strip() == one,
        )
    )
    return cases


def red_cases(scratch: Path) -> list[tuple[str, bool]]:
    """A failing test, a folder with no test and a test that raises a warning, which `-W error` makes an
    error, are red, pytest's own output first, the fix last."""
    cases: list[tuple[str, bool]] = []
    for case, tests, red in (
        (
            "a failing test",
            {"test_failing.py": FAILING},
            f"RED: {WHAT} — 1 failed, 1 passed, 0 skipped (shared/tests)",
        ),
        (
            "a folder with no test collected",
            {"test_empty.py": EMPTY},
            f"RED: {WHAT} — {NONE_COLLECTED} (shared/tests)",
        ),
        (
            "a test that raises a warning",
            {"test_warning.py": WARNING},
            f"RED: {WHAT} — 1 failed, 1 passed, 0 skipped (shared/tests)",
        ),
    ):
        code, said = run_captured(tree(scratch, f"red-{len(cases)}", tests))
        lines = said.splitlines()
        ok = (
            code == EXIT_RED
            and len(lines) > 3
            and lines[-3:] == [red, f"  why: {WHY}", f"  fix: {FIX}"]
            and sum(line.startswith("RED: ") for line in lines) == 1
        )
        cases.append((f"{case} is red, pytest's own output first, the fix last", ok))
    return cases


def broken_cases(scratch: Path) -> list[tuple[str, bool]]:
    """The runs that could not run, each exit 1, its BROKEN line before the closing line: pytest not
    installed, the test folder gone, the package gone, and tests pytest cannot collect."""
    closing = "BROKEN: the check could not run — 0 tests examined"
    cases: list[tuple[str, bool]] = []

    def said(name: str, first: str, root: Path, have: Have = installed, lines_before: bool = False) -> None:
        code, text = run_captured(root, have)
        lines = text.splitlines()
        cases.append(
            (
                f"{name} is BROKEN, never a pass",
                code == EXIT_BROKEN
                and (len(lines) > 2 if lines_before else len(lines) == 2)
                and lines[-1] == closing
                and lines[-2].startswith(first),
            )
        )

    passing = tree(scratch, "broken-passing", {"test_passing.py": PASSING})
    said(
        "pytest not installed",
        f"BROKEN: pytest not installed for {sys.executable}",
        passing,
        have=lambda n: n != "pytest",
    )
    said("the test folder gone", "BROKEN: shared/tests is gone", tree(scratch, "broken-no-tests", None))
    bare = tree(scratch, "broken-no-package", {"test_passing.py": PASSING})
    (bare / PACKAGE / "__init__.py").unlink()
    said("the shared package gone", "BROKEN: shared/constitution_layer_kit is gone", bare)
    said(
        "tests pytest cannot collect",
        "BROKEN: pytest exited 2 on the tests of shared/tests",
        tree(scratch, "broken-unreadable", {"test_unreadable.py": UNREADABLE}),
        lines_before=True,
    )
    return cases


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(prog="check-shared-tests", add_help=False, allow_abbrev=False)
    parser.add_argument("--self-test", action="store_true")
    try:
        args = parser.parse_args(argv)
    except SystemExit:
        return broken("misinvocation — fix: run with no arguments, or with --self-test")
    try:
        if args.self_test:
            return self_test()
        return report(examine(KIT))
    except Broken as bad:
        return broken(str(bad), bad.output)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
