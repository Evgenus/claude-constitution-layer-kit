"""Kit tooling, never shipped in a module: what the kit's two checks of its Python code share.

`check-dead-code.py` runs Vulture and `check-duplication.py` runs jscpd. Both read the same files, run a
pinned tool on a copy of them, and report in one form. The parts are:

  `python_files`   the Python files of `ROOTS` that git lists or would list, by path. A link is no file
                   here, so the shared code that a module's tests reach by a link is read once.
  `copied`         a copy of those files in a folder of its own. A tool runs there, so no configuration
                   file of the kit or of a person changes what it finds, and no `.gitignore` hides a file.
  `tool`           the command of a tool at the version `.github/workflows/gates.yml` pins. A tool that is
                   missing, or stands at another version, is `Broken`: another version finds other things.
  `change`         the change under judgment: a work branch since its merge base with the trunk, and on the
                   trunk the last landed change, both with the working tree. The range check of
                   const-task-close starts from the same place, save where the local trunk and the remote's
                   have parted: there this one takes the merge base nearest to the branch. It holds the
                   Python files the change touches and the lines each of them gains.
  `is_test`        whether a file is test code: `tests/`, the shared `testing/`, the fixture gate of
                   `layered-fixture/`.

`run_check` is the frame of both: the arguments, the exits 0, 2 and 1, and the BROKEN lines. Each check
proves these parts in its own `--self-test`; there is no runner here.
"""

from __future__ import annotations

import argparse
import ast
import contextlib
import importlib.metadata
import io
import os
import re
import shutil
import subprocess
import tempfile
from collections.abc import Callable, Iterator, Mapping, Sequence
from dataclasses import dataclass, field
from pathlib import Path

KIT = Path(__file__).resolve().parent.parent
WORKFLOW = Path(".github/workflows/gates.yml")
ROOTS = ("modules", "scripts", "shared")
TRUNK, REMOTE = "main", "origin"
EXIT_GREEN, EXIT_BROKEN, EXIT_RED = 0, 1, 2
TOOL_SECONDS = 120.0  # one run of a tool; a run over the whole kit takes one or two seconds
HUNK = re.compile(r"@@ -\d+(?:,(\d+))? \+(\d+)(?:,(\d+))? @@")
GIT = ("git", "-c", "core.quotePath=false", "-c", "log.showSignature=false")


class Broken(Exception):
    """The check could not run; the message says why and how to fix it."""


@dataclass(frozen=True)
class Finding:
    """One RED: what failed, why the rule exists, and the exact fix."""

    what: str
    why: str
    fix: str

    def render(self) -> str:
        return f"RED: {self.what}\n  why: {self.why}\n  fix: {self.fix}"


@dataclass(frozen=True)
class Verdict:
    findings: list[Finding]
    examined: str  # what was examined, with its counts: the end of the last line
    notes: list[str] = field(default_factory=list)


@dataclass(frozen=True)
class Change:
    base: str  # the commit the change starts after
    label: str  # the change in words, for the last line
    added: dict[str, frozenset[int]]  # the lines each Python file gains, a file that gains none left out
    touched: frozenset[str]  # every Python file of the change, one that only loses lines included


def git(root: Path, *args: str) -> str:
    """What a git command prints in `root`, none of the caller's repository variables with it."""
    env = {name: value for name, value in os.environ.items() if not name.startswith("GIT_")}
    try:
        done = subprocess.run([*GIT, *args], cwd=root, env=env, capture_output=True, check=False)
    except FileNotFoundError as missing:
        raise Broken("git is not on PATH — fix: install git, then run the check again") from missing
    if done.returncode != 0:
        said = (os.fsdecode(done.stderr).splitlines() or ["no message"])[0]
        raise Broken(f"git {args[0]} failed: {said} — fix: run the check from a whole clone of the kit")
    return os.fsdecode(done.stdout)


def python_files(root: Path) -> list[str]:
    listed = git(root, "ls-files", "-z", "--cached", "--others", "--exclude-standard", "--", "*.py")
    found = sorted(
        path
        for path in set(listed.split("\0"))
        if path.split("/")[0] in ROOTS and (root / path).is_file() and not (root / path).is_symlink()
    )
    if not found:
        raise Broken(f"no Python file under {', '.join(ROOTS)} — fix: run the check from a clone of the kit")
    return found


def text_of(root: Path, path: str) -> str:
    try:
        return (root / path).read_text(encoding="utf-8-sig")
    except UnicodeDecodeError as bad:
        raise Broken(f"{path} is not UTF-8 — fix: save it as UTF-8") from bad
    except OSError as bad:
        raise Broken(
            f"{path} cannot be read: {bad.strerror} — fix: give yourself the right to read it"
        ) from bad


def tree_of(root: Path, path: str) -> ast.Module:
    try:
        return ast.parse(text_of(root, path))
    except (SyntaxError, ValueError) as bad:
        raise Broken(f"{path} is no Python this interpreter reads: {bad} — fix: repair the file") from bad


@contextlib.contextmanager
def copied(root: Path, files: Sequence[str], placed: Callable[[str], str] = str) -> Iterator[Path]:
    """A copy of the files, each at the path that `placed` gives it."""
    with tempfile.TemporaryDirectory(prefix="code-health-") as name:
        copy = Path(name).resolve()
        for path in files:
            target = copy / placed(path)
            target.parent.mkdir(parents=True, exist_ok=True)
            text_of(root, path)  # a file that cannot be read is told of here, by its name
            shutil.copyfile(root / path, target)  # its bytes, so that every line keeps its number
        yield copy


def tool(name: str) -> str:
    """The path of the tool's program, once its version is the pinned one."""
    try:
        text = (KIT / WORKFLOW).read_text(encoding="utf-8")
    except OSError as gone:
        raise Broken(f"{WORKFLOW} cannot be read — fix: restore it, git restore {WORKFLOW}") from gone
    pin = re.search(rf'"{re.escape(name)}==([^"\s]+)"', text)
    if pin is None:
        raise Broken(f'{WORKFLOW} pins no {name} — fix: name it there as "{name}==<version>"')
    fix = f'fix: python3 -m pip install "{name}=={pin[1]}"'
    try:
        held = importlib.metadata.distribution(name)
    except importlib.metadata.PackageNotFoundError:
        raise Broken(f"{name} is not installed for this python3 — {fix}") from None
    if held.version != pin[1]:
        raise Broken(f"{name} stands at {held.version} and the kit's CI runs {pin[1]} — {fix}")
    for file in held.files or ():
        program = Path(str(held.locate_file(file)))
        if file.name == name and program.parent.name == "bin" and program.is_file():
            return str(program.resolve())
    raise Broken(f"{name} is installed with no program of its name — {fix} --force-reinstall")


def run_tool(command: Sequence[str], folder: Path, good: Sequence[int]) -> subprocess.CompletedProcess[str]:
    """A run of a tool; an exit it does not give for a finished run is `Broken`."""
    name = Path(command[0]).name
    try:
        done = subprocess.run(
            command,
            cwd=folder,
            capture_output=True,
            encoding="utf-8",
            errors="replace",
            timeout=TOOL_SECONDS,
            check=False,
        )
    except (OSError, subprocess.TimeoutExpired) as bad:
        raise Broken(f"{name} did not run to its end: {bad} — fix: run the check again") from bad
    if done.returncode not in good:
        said = ((done.stderr + done.stdout).strip().splitlines() or ["no message"])[0]
        raise Broken(f"{name} exited {done.returncode}: {said} — fix: repair what it names")
    return done


def is_test(path: str) -> bool:
    return bool({"tests", "testing", "layered-fixture"} & set(path.split("/")[:-1]))


def tips(root: Path) -> list[str]:
    """The commits the trunk stands at: the local branch and the remote's, those that exist."""
    names = (f"refs/heads/{TRUNK}", f"refs/remotes/{REMOTE}/{TRUNK}")
    listed = git(root, "for-each-ref", "--format=%(objectname)", *names).split()
    if not listed:
        raise Broken(f"no branch {TRUNK}, local or of {REMOTE} — fix: git fetch {REMOTE} {TRUNK}")
    return listed


def base_of(root: Path) -> tuple[str, str]:
    """The commit the change under judgment starts after, and the change in words."""
    head = git(root, "rev-parse", "--verify", "HEAD").strip()
    branch = git(root, "branch", "--show-current").strip()
    trunk = tips(root)
    if branch == TRUNK or (not branch and head in trunk):
        parents = git(root, "rev-list", "--parents", "-n", "1", head).split()[1:]
        if not parents:
            raise Broken(f"{TRUNK} holds one commit alone — fix: fetch its history, git fetch --unshallow")
        return parents[0], f"the last change of {TRUNK}"
    # a stale tip gives an older base, whose range holds landed work, so the nearest base is the branch's own
    bases = {git(root, "merge-base", tip, head).strip() for tip in trunk}
    nearest = min(bases, key=lambda base: int(git(root, "rev-list", "--count", f"{base}..{head}")))
    return nearest, f"the change since {git(root, 'rev-parse', '--short', nearest).strip()}"


def added_lines(diff: str) -> dict[str, frozenset[int]]:
    """The lines each file gains, by its path after the change, from a diff with no context lines."""
    added: dict[str, set[int]] = {}
    path, skip = "", 0  # skip: the lines of a hunk still to pass over, which may look like a header
    for line in diff.split("\n"):
        if skip:
            skip -= not line.startswith("\\")
        elif line.startswith("+++ "):
            path = line[4:].rstrip("\t").removeprefix("b/")
            if path.startswith('"'):
                raise Broken(
                    f"git quotes the name {path} — fix: rename the file, with no quote, backslash or tab"
                )
        elif hunk := HUNK.match(line):
            gone, first, new = int(hunk[1] or 1), int(hunk[2]), int(hunk[3] or 1)
            skip = gone + new
            added.setdefault(path, set()).update(range(first, first + new))
    return {path: frozenset(lines) for path, lines in added.items() if lines}


def change(root: Path) -> Change:
    base, label = base_of(root)
    # each option answers a setting of a person or an attribute of a file that would change what is read
    diff = git(
        root, "diff", "-U0", "--inter-hunk-context=0", "--text", "-M", "-l0", "--no-color", "--no-ext-diff",
        "--no-textconv", "--src-prefix=a/", "--dst-prefix=b/", base, "--", "*.py",
    )  # fmt: skip
    added = added_lines(diff)
    for path in git(root, "ls-files", "-z", "--others", "--exclude-standard", "--", "*.py").split("\0"):
        if path and not (root / path).is_symlink():
            added[path] = frozenset(range(1, len(text_of(root, path).splitlines()) + 1))
    named = git(root, "diff", "--name-only", "--no-renames", "--no-ext-diff", "-z", base, "--", "*.py").split(
        "\0"
    )
    return Change(base, label, added, frozenset(filter(None, named)) | added.keys())


def report(verdict: Verdict) -> int:
    for finding in verdict.findings:
        print(finding.render())
    for note in verdict.notes:
        print(f"note: {note}")
    if verdict.findings:
        print(f"RED: {len(verdict.findings)} finding(s) — {verdict.examined}")
        return EXIT_RED
    print(f"GREEN: {verdict.examined}")
    return EXIT_GREEN


def broken(message: str) -> int:
    print(f"BROKEN: {message}")
    print("BROKEN: the check could not run — 0 files examined")
    return EXIT_BROKEN


def captured(examine: Callable[[Path], Verdict], root: Path) -> tuple[int, str]:
    """The exit and the printed lines of the check on `root`, for a case of a self-test to read."""
    printed = io.StringIO()
    with contextlib.redirect_stdout(printed):
        try:
            code = report(examine(root))
        except Broken as bad:
            code = broken(str(bad))
    return code, printed.getvalue()


def repository(root: Path, files: dict[str, str]) -> Path:
    """A throwaway repository at `root`, its first commit on the trunk holding `files`."""
    root.mkdir(parents=True)
    git(root, "init", "-q", "-b", TRUNK)
    commit(root, files)
    return root


def commit(root: Path, files: Mapping[str, str | None], message: str = "a change") -> None:
    """One more commit, each file written, or deleted where its text is None."""
    for path, text in files.items():
        if text is None:
            (root / path).unlink()
            continue
        (root / path).parent.mkdir(parents=True, exist_ok=True)
        (root / path).write_bytes(text.encode())  # as given, a lone carriage return included
    git(root, "add", "-A")
    who = ("-c", "user.name=self-test", "-c", "user.email=self-test@example.invalid")
    git(
        root,
        *who,
        "-c",
        "commit.gpgSign=false",
        "-c",
        "core.hooksPath=/dev/null",
        "commit",
        "-q",
        "-m",
        message,
    )


def is_broken(first: str, result: tuple[int, str]) -> bool:
    """Whether a run ended as one that could not run: exit 1, its reason opening with `first`, its fix, and
    the closing line."""
    code, said = result
    lines = said.splitlines()
    closing = "BROKEN: the check could not run — 0 files examined"
    if code != EXIT_BROKEN or len(lines) != 2 or lines[1] != closing:
        return False
    return lines[0].startswith(first) and " — fix: " in lines[0]


def program(path: Path, script: str) -> str:
    """A stand-in for a tool: a shell program at `path`."""
    path.write_text(f"#!/bin/sh\n{script}", encoding="utf-8")
    path.chmod(0o755)
    return str(path)


def tell(cases: Sequence[tuple[str, bool]]) -> int:
    """The verdict of a self-test: a line for each case, then their count."""
    for name, ok in cases:
        print(f"[{'ok' if ok else 'FAIL'}] {name}")
    green = sum(ok for _, ok in cases)
    print(f"{green}/{len(cases)} cases green")
    return EXIT_GREEN if green == len(cases) else EXIT_RED


def run_check(
    argv: list[str],
    examine: Callable[[Path], Verdict],
    wide: Callable[[Path, bool], list[str]],
    self_test: Callable[[], int],
) -> int:
    """The command line of a check: no arguments judge the kit, `--report` prints what the gate leaves to a
    reader, over the files the change touches or, with `--all`, over every file."""
    parser = argparse.ArgumentParser(add_help=False, allow_abbrev=False)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--self-test", action="store_true")
    mode.add_argument("--report", action="store_true")
    parser.add_argument("--all", action="store_true")
    try:
        with contextlib.redirect_stderr(io.StringIO()):
            args = parser.parse_args(argv)
        if args.all and not args.report:
            raise SystemExit
    except SystemExit:
        return broken(
            "misinvocation — fix: run with no arguments, with --self-test, or with --report [--all]"
        )
    try:
        if args.self_test:
            return self_test()
        if args.report:
            lines = wide(KIT, args.all)
            print("\n".join([*lines, f"REPORT: {len(lines)} line(s) for a reader to judge; never a verdict"]))
            return EXIT_GREEN
        return report(examine(KIT))
    except Broken as bad:
        return broken(str(bad))
