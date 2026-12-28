"""Kit tooling, never shipped in a module: the receipts of the play on macOS.

`scripts/play-diagnosis.py` writes them and `scripts/check-play-receipts.py` holds that they are current. CI
runs on Linux, which has no fence, so it cannot play. It can read what a play left in
scripts/play-receipts.json: for each owner the hash of what was played, the Claude Code and macOS versions,
the date, and the three counts of the closing line.

The owners are `shared`, the machine part of the play (the fence, the sign-in, the settings, the session and
the reader), and each module that ships a diagnosis, one with `plugin/scripts/diagnose.py`, for its runs
and the sample runs.

What a hash covers. For `shared`:
  each .py file of shared/constitution_layer_kit/diagnose/;
  each file of shared/constitution_layer_kit/testing/ that scripts/play-diagnosis.py imports, directly or
    through another such file;
  scripts/play-diagnosis.py and the pin, scripts/claude-code.version.
For a module, all of that and:
  plugin/scripts/diagnose.py and each diagnose_*.py of a package beside it;
  tests/made_up_runs.py, each file of the module's tests or of the shared testing folder that it imports,
    directly or through another such file, and each file of the module's plugin that one of those imports.

The limit: a hash does not cover the rest of the module's plugin, which is its `start.py`, its commands, its
hooks, its skills, its data files and each package file that none of the files above imports. A file of the
plugin that is hashed is not followed to what it imports. It covers no file of the shared package outside the
two folders above and not this file. Of Claude Code it covers the pin alone, never the program. The macOS
version is only recorded. A receipt stays current over a change of any of those."""

from __future__ import annotations

import ast
import json
from collections.abc import Callable, Iterator, Mapping, Sequence
from dataclasses import asdict, dataclass
from datetime import date
from pathlib import Path

from kit_check import EXIT_BROKEN, EXIT_GREEN, EXIT_RED
from kit_evals import files_hash
from kit_module_doc import CLAUDE_PIN, module_folders, pinned_claude

SHARED = "shared"  # the owner of the machine part
RECEIPTS = "scripts/play-receipts.json"
PLAY = "scripts/play-diagnosis.py"
DIAGNOSE = "shared/constitution_layer_kit/diagnose"
TESTING = "shared/constitution_layer_kit/testing"


class PlayError(Exception):
    """The receipts or a file of a hash cannot be read; the message says why and how to fix it."""


@dataclass(frozen=True)
class Receipt:
    hash: str
    claude: str  # the Claude Code version that played
    macos: str
    at: str  # the date
    held: int
    did_not: int
    showed_nothing: int


@dataclass(frozen=True)
class Closing:
    """What the closing line of one play says."""

    held: int
    did_not: int
    showed_nothing: int
    claude: str
    macos: str


# ---------------------------------------------------------------- the hashes


def diagnosing(root: Path) -> list[str]:
    """The modules that ship a diagnosis."""
    return [each.name for each in module_folders(root) if (each / "plugin/scripts/diagnose.py").is_file()]


def _imported(path: Path, bases: Sequence[Path]) -> Iterator[Path]:
    """Each file under one of `bases`, or beside a relative import, that the file imports."""
    for node in ast.walk(ast.parse(path.read_bytes())):
        if isinstance(node, ast.Import):
            names, froms = [each.name for each in node.names], bases
        elif isinstance(node, ast.ImportFrom):
            source = f"{node.module}." if node.module else ""
            names = [node.module or "", *(f"{source}{each.name}" for each in node.names)]
            froms = [path.parents[node.level - 1]] if node.level else bases
        else:
            continue
        for base in froms:
            for name in filter(None, names):
                file = base.joinpath(*name.split(".")).with_suffix(".py")
                if file.is_file():
                    yield file.resolve()


def _closure(start: Path, bases: Sequence[Path], followed: Sequence[Path]) -> set[Path]:
    """`start` and what it imports; a file of a `followed` folder is read for its own imports too."""
    seen, waiting = {start}, [start]
    while waiting:
        for each in _imported(waiting.pop(), bases):
            if each not in seen:
                seen.add(each)
                if any(each.is_relative_to(folder) for folder in followed):
                    waiting.append(each)
    return seen


def _shared_files(root: Path) -> set[Path]:
    testing = root / TESTING
    used = _closure(root / PLAY, [root / "shared"], [testing])
    return {
        *(root / DIAGNOSE).rglob("*.py"),
        *(each for each in used if each.is_relative_to(testing)),
        root / PLAY,
        root / CLAUDE_PIN,
    }


def _module_files(root: Path, module: str) -> set[Path]:
    folder = root / "modules" / module
    scripts, tests, testing = folder / "plugin/scripts", folder / "tests", root / TESTING
    made_up, package = tests / "made_up_runs.py", root / "shared/constitution_layer_kit"
    used = set[Path]()
    if made_up.is_file():
        used = _closure(made_up, [tests, scripts, root / "shared"], [tests, testing])
    return {
        *scripts.glob("diagnose.py"),
        *scripts.glob("*/diagnose_*.py"),
        # of the shared package, the folders of the owner `shared` alone
        *(each for each in used if not each.is_relative_to(package) or each.is_relative_to(testing)),
    }


def play_hash(root: Path, owner: str) -> str:
    """The hash of what a play of this owner runs, as the files stand now."""
    root = root.resolve()
    try:
        files = _shared_files(root) | (set() if owner == SHARED else _module_files(root, owner))
        return files_hash(sorted((each.relative_to(root).as_posix(), each) for each in files))
    except (OSError, SyntaxError, ValueError) as bad:
        raise PlayError(
            f"the files of the hash of {owner} cannot be read ({bad}) — fix: restore the file named"
        ) from bad


# ---------------------------------------------------------------- the receipts


def read_receipts(root: Path) -> dict[str, Receipt]:
    path = root / RECEIPTS
    if not path.exists():
        return {}
    try:
        found = {owner: Receipt(**held) for owner, held in json.loads(path.read_bytes()).items()}
        if not all(isinstance(each.did_not, int) for each in found.values()):
            raise ValueError("a count is no number")
    except (OSError, ValueError, TypeError, AttributeError) as bad:
        raise PlayError(
            f"{RECEIPTS} cannot be read ({bad}) — fix: restore it from git (git checkout -- {RECEIPTS}),"
            " then play again"
        ) from bad
    return found


def write_receipts(root: Path, receipts: Mapping[str, Receipt]) -> None:
    held = {owner: asdict(receipt) for owner, receipt in receipts.items()}
    (root / RECEIPTS).write_text(f"{json.dumps(held, indent=2, sort_keys=True)}\n", encoding="utf-8")


def recorded(root: Path, owners: Sequence[str], partial: str, play: Callable[[], Closing | None]) -> int:
    """Run `play`, and write the receipts of `owners` where it may: each was played whole, no try failed, the
    pinned Claude Code played, and no file of a hash changed meanwhile. `partial` says why the play asked for
    is no whole one, or is "". `play` gives None where the play could not be made. The exit of the play."""
    pin = pinned_claude(root)
    before = {owner: play_hash(root, owner) for owner in owners}
    read_receipts(root)  # a file that cannot be read stops the play before it starts, not after it
    closing = play()
    if closing is None:
        return EXIT_BROKEN
    code = EXIT_RED if closing.did_not else EXIT_GREEN
    if closing.did_not:
        why = "the play was red"
    elif partial:
        why = partial
    elif closing.claude != pin:
        why = f"Claude Code {closing.claude} played, not the pinned {pin}"
    elif any(play_hash(root, owner) != held for owner, held in before.items()):
        why = "a file of the hash changed during the play"
    else:
        why = ""
    if why:
        print(f"No receipt written: {why}.")
        return code
    today, receipts = date.today().isoformat(), read_receipts(root)
    for owner, held in before.items():
        receipts[owner] = Receipt(
            held,
            closing.claude,
            closing.macos,
            today,
            closing.held,
            closing.did_not,
            closing.showed_nothing,
        )
    write_receipts(root, receipts)
    print(f"Receipt of {' and '.join(owners)} written to {RECEIPTS}: commit it.")
    return code
