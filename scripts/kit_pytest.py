"""Kit tooling, never shipped in a module: one run of pytest on a folder of tests, judged for a check.

`check-layered-items.py` runs the shared acceptance items on a gate of another layer, and
`check-shared-tests.py` runs the tests of the shared package's own folder. Both start pytest under the
interpreter they run on, with `-W error` as a module's fixtures run, and read its exit and its summary line
the same way. A `Suite` holds what differs in their messages: the folder, the word for one test, and the
command a person repeats the run with.

To `Suite.verdict`, an exit that pytest gives for neither a pass nor a failed test, a summary that is not
read, and an exit against its own summary are `Broken`. It carries pytest's output, which a check prints or
leaves out. A check that takes another exit for a verdict, as `check-shared-tests.py` does where no test is
collected, reads it first. Each check says itself what it needs before the run and prints its own verdict.
Its `--self-test` holds the pass, the failed test and tests that pytest cannot collect. No case holds a run
that does not end, a summary that is not read or an exit against its summary, and there is no runner here.
"""

from __future__ import annotations

import importlib.util
import re
import subprocess
import sys
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path

EXIT_GREEN, EXIT_BROKEN, EXIT_RED = 0, 1, 2
PYTEST_RED = 1  # pytest's exit when a test failed; 0 is green
TIMEOUT = 540.0  # seconds one pytest run may take: under the ten minutes a foreground command gets
SUMMARY = re.compile(r"(\d+) (passed|failed|skipped|errors?)")

Have = Callable[[str], bool]  # whether a package is installed for this interpreter


class Broken(Exception):
    """The check could not run; the message says why and how to fix it, `output` what pytest printed."""

    def __init__(self, message: str, output: str = "") -> None:
        super().__init__(message)
        self.output = output


@dataclass(frozen=True)
class Counts:
    passed: int
    failed: int
    skipped: int

    @property
    def run(self) -> int:
        return self.passed + self.failed


@dataclass(frozen=True)
class Verdict:
    code: int
    counts: Counts
    output: str  # pytest's own output, as it printed it


def installed(package: str) -> bool:
    return importlib.util.find_spec(package) is not None


def last_words(done: subprocess.CompletedProcess[str]) -> str:
    lines = [line for line in (done.stdout + done.stderr).splitlines() if line.strip()]
    return lines[-1].strip() if lines else "no output"


@dataclass(frozen=True)
class Suite:
    where: str  # the folder of the tests as the messages name it, from the kit root
    unit: str  # the word for one of its tests
    command: str  # what a person types to repeat the run

    def run(
        self, folder: Path, tests: str, arguments: Sequence[str] = (), env: Mapping[str, str] | None = None
    ) -> subprocess.CompletedProcess[str]:
        """pytest once on `tests`, from `folder`; `env` is the whole environment, the check's own for None."""
        fixed = ["-p", "no:cacheprovider", "-W", "error", "-q"]
        try:
            return subprocess.run(
                [sys.executable, "-m", "pytest", tests, *fixed, *arguments],
                cwd=folder,
                env=env,
                capture_output=True,
                text=True,
                timeout=TIMEOUT,
                check=False,
            )
        except subprocess.TimeoutExpired:
            raise Broken(
                f"pytest did not end in {TIMEOUT:g} s — fix: run {self.command} and find the {self.unit} that"
                " waits"
            ) from None

    def counts(self, done: subprocess.CompletedProcess[str]) -> Counts:
        """The numbers of pytest's summary line, the last line of its quiet output."""
        lines = [line for line in done.stdout.splitlines() if line.strip()]
        found = {kind: int(number) for number, kind in SUMMARY.findall(lines[-1] if lines else "")}
        if not found:
            raise Broken(
                f"pytest's summary line was not read ({lines[-1] if lines else 'no output'!r}) — fix: run"
                f" {self.command} and read its last line",
                done.stdout,
            )
        failed = found.get("failed", 0) + found.get("error", 0) + found.get("errors", 0)
        return Counts(found.get("passed", 0), failed, found.get("skipped", 0))

    def verdict(self, done: subprocess.CompletedProcess[str]) -> Verdict:
        """The verdict of a run that collected tests, green or red."""
        output = done.stdout + done.stderr
        if done.returncode not in (EXIT_GREEN, PYTEST_RED):
            raise Broken(
                f"pytest exited {done.returncode} on the tests of {self.where}: {last_words(done)} — fix:"
                f" run {self.command} and repair what it names",
                output,
            )
        counts = self.counts(done)
        if (done.returncode == EXIT_GREEN) != (counts.failed == 0) or counts.run == 0:
            raise Broken(
                f"pytest exited {done.returncode} against its own summary ({last_words(done)}) — fix: run"
                f" {self.command}",
                output,
            )
        return Verdict(EXIT_GREEN if done.returncode == EXIT_GREEN else EXIT_RED, counts, output)
