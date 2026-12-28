"""Kit tooling, never shipped in a module: the one frame of the kit's checks, `scripts/check-*.py`.

Every check prints and exits alike. Exit 0 is green, 2 a finding, 1 a check that could not run. This file
holds what they share. A check takes the parts of this list from here and writes none of them itself, save
where it needs another form or other facts, as told below. A check holds what it alone knows: how it
judges, and its words.

  `Finding`    one RED: where it stands, what failed, why the rule exists, the exact fix. `at` gives a place
               its line.
  `Broken`     the check cannot run. Its message ends with the fix.
  `report`     prints the findings and the verdict, GREEN or RED, and gives the exit.
  `Check`      a check's name, the words of its last BROKEN line and its usage. Its `broken` prints the two
               BROKEN lines, and its `run` turns a `Broken` into them. Its `main` is the command line: no
               arguments judge the kit, `--self-test` proves the check, and a check adds its own options.
  `Tally`      the cases of a self-test: a line for each, then how many are green. `tell` takes a list.

Three helpers stand beside them, for the check they suit: `read`, a text file of the kit, `Broken` where it
cannot be read, `allow_list`, the entries of a TOML list of allowed cases, and `captured`, the exit and the
printed lines of a run, for a case to read.

A check may write code of its own for a part where it needs another form, or facts that a `Finding` does not
hold. The docstring of that code, or a comment at it, says what it needs. A class of its own for a finding
has a `render` like that of `Finding`, so that `report` can print it. What a case of a self-test prints under
its line when it fails is the check's own.

`check-dials-schema.py` proves in its self-test what every self-test rests on: that a failed case makes the
exit red. The other parts are proved by the self-tests that use them.
"""

from __future__ import annotations

import argparse
import contextlib
import io
import tomllib
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Protocol

EXIT_GREEN, EXIT_BROKEN, EXIT_RED = 0, 1, 2


class Broken(Exception):
    """The check could not run; the message says why and how to fix it, `output` what a tool it ran printed,
    for a check that shows it."""

    def __init__(self, message: str, output: str = "") -> None:
        super().__init__(message)
        self.output = output


class Renders(Protocol):
    def render(self, note: str = "") -> str: ...


@dataclass(frozen=True)
class Finding:
    """One RED: where it stands, or "" for a finding about the whole, what failed, why the rule exists, and
    the exact fix."""

    place: str
    what: str
    why: str
    fix: str

    def render(self, note: str = "") -> str:
        """The finding as lines, a note on the whole run at the end of its headline."""
        where = f"{self.place}: " if self.place else ""
        return f"RED: {where}{self.what}{note}\n  why: {self.why}\n  fix: {self.fix}"


def at(path: str, line: int) -> str:
    """The place of a finding in a file: with its line, or the file alone for line 0."""
    return f"{path}:{line}" if line else path


def read(root: Path, path: str) -> str:
    try:
        return (root / path).read_text(encoding="utf-8")
    except UnicodeDecodeError as bad:
        raise Broken(
            f"{path} is not UTF-8 ({bad.reason} at byte {bad.start}) — fix: save it as UTF-8"
        ) from bad
    except OSError as bad:
        raise Broken(f"{path} cannot be read ({bad.strerror}) — fix: make it readable") from bad


def allow_list(root: Path, path: str, keys: Sequence[str]) -> list[dict[str, str]]:
    """The entries `[[allowed]]` of a TOML list of the kit. Each has these keys and no other, each with a
    text that says something."""
    named = [f"`{key}`" for key in keys]
    form = (
        f"fix: give {path} entries `[[allowed]]`, each with {', '.join(named[:-1])} and {named[-1]} alone,"
        " as texts"
    )
    try:
        held = tomllib.loads(read(root, path))
    except tomllib.TOMLDecodeError as bad:
        raise Broken(f"{path} is no TOML: {bad} — {form}") from bad
    entries = held.pop("allowed", [])
    if held or not isinstance(entries, list):
        raise Broken(f"{path} holds something other than entries — {form}")
    for number, entry in enumerate(entries, start=1):
        if not isinstance(entry, dict) or set(entry) != set(keys):
            raise Broken(f"entry {number} of {path} has other keys — {form}")
        if not all(isinstance(value, str) and value.strip() for value in entry.values()):
            raise Broken(f"entry {number} of {path} has an empty value or one that is no text — {form}")
    return entries


def report(
    findings: Sequence[Renders], green: str, red: str, note: str = "", notes: Sequence[str] = ()
) -> int:
    """The findings and the notes, then the verdict: `green` is the whole claim with its counts, `red` what
    was examined. `note` is about the whole run and stands at the end of each headline."""
    for finding in findings:
        print(finding.render(note))
    for line in notes:
        print(f"note: {line}")
    if findings:
        print(f"RED: {len(findings)} finding(s) — {red}{note}")
        return EXIT_RED
    print(f"GREEN: {green}{note}")
    return EXIT_GREEN


@dataclass(frozen=True)
class Check:
    name: str  # the script's name, with no suffix
    nothing: str  # what the last BROKEN line says was examined, as `0 files examined`
    usage: str = "run with no arguments, or with --self-test"
    errors: tuple[type[Exception], ...] = ()  # those of the kit_*.py files it calls that mean Broken
    shows_output: bool = False  # whether the output a `Broken` carries is printed before its lines

    def broken(self, message: str, note: str = "") -> int:
        print(f"BROKEN: {message}{note}")
        print(f"BROKEN: the check could not run — {self.nothing}{note}")
        return EXIT_BROKEN

    def run(self, call: Callable[[], int]) -> int:
        """The exit of `call`, one that cannot run told by the two BROKEN lines."""
        stops: tuple[type[Exception], ...] = (Broken, *self.errors)
        try:
            return call()
        except stops as bad:
            output = bad.output.rstrip() if isinstance(bad, Broken) and self.shows_output else ""
            if output:
                print(output)
            return self.broken(str(bad))

    def main(
        self,
        argv: list[str],
        judge: Callable[[argparse.Namespace], int],
        self_test: Callable[[], int],
        options: Callable[[argparse.ArgumentParser], None] = lambda parser: None,
        wrong: Callable[[argparse.Namespace], bool] = lambda args: False,
    ) -> int:
        """The command line. `options` adds a check's own, and `wrong` names the ones that do not go
        together. argparse's own words are left out, since the BROKEN line gives the usage."""
        parser = argparse.ArgumentParser(prog=self.name, add_help=False, allow_abbrev=False)
        parser.add_argument("--self-test", action="store_true")
        options(parser)
        try:
            with contextlib.redirect_stderr(io.StringIO()):
                args = parser.parse_args(argv)
        except SystemExit:
            return self.broken(f"misinvocation — fix: {self.usage}")
        if wrong(args):
            return self.broken(f"misinvocation — fix: {self.usage}")
        return self.run(self_test if args.self_test else lambda: judge(args))


def captured(call: Callable[[], int]) -> tuple[int, str]:
    """The exit of a run and what it printed on standard output."""
    printed = io.StringIO()
    with contextlib.redirect_stdout(printed):
        code = call()
    return code, printed.getvalue()


@dataclass
class Tally:
    """The cases a self-test has judged, and those that failed."""

    judged: int = 0
    failed: int = 0

    def judge(self, ok: bool, text: str, got: object = None) -> None:
        """Count one case and print its line, and under a failed one what was got, where that is given."""
        self.judged += 1
        self.failed += 0 if ok else 1
        print(f"[{'ok' if ok else 'FAIL'}] {text}")
        if not ok and got is not None:
            print(f"        got {got}")

    def close(self, words: str = "cases green") -> int:
        """The verdict of the self-test: how many cases are green, and its exit."""
        print(f"{self.judged - self.failed}/{self.judged} {words}")
        return EXIT_RED if self.failed else EXIT_GREEN


def tell(cases: Sequence[tuple[str, bool]]) -> int:
    """The verdict of a self-test that has its cases in a list."""
    tally = Tally()
    for name, ok in cases:
        tally.judge(ok, name)
    return tally.close()
