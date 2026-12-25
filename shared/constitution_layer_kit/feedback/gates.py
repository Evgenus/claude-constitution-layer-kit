"""The tool ``gates``: every check of each enabled plugin, run today, by its exit code and its counts alone.

It asks Claude Code for the plugins enabled for the project at the repository's top folder, as ``counts``
does, and takes, as ``counts`` does, only those that ship the effect report's entry, since nothing shows
that another plugin's scan only reads; with ``--plugins <prefix>``, only those whose name starts with that
prefix, and a plugin of another prefix is named nowhere in its output. It starts each ``check-*.sh`` in
the scripts folder of each plugin taken, sorted by name, as ``sh <script> --scan`` in that top folder,
both streams captured, with a clock of 300 seconds, the platform's data directory set to a scratch folder
made for the run and removed after it. A plugin whose name is not plain is passed over and only counted,
as the shared plugin code says; so is a ``check-*.sh`` whose file name is not ``check-``, then 1 or more
ASCII letters, digits, ``.``, ``_`` and ``-``, then ``.sh``, at most 64 characters in all: it is not
started. Its headline says how many checks of how many plugins taken ran, of how many enabled, and how
many plugins and checks were passed over unnamed (K30); an entry the system will not let be reached is
K37, said only with a prefix. Per check it prints the plugin, the script's name, its exit code, and the
count of the lines whose first word is ``RED``, ``note`` and ``BROKEN``, with or without the colon, and of
all other lines that are not empty (K31); a check that runs out of time is K32, and a scripts folder the
system will not let be read is K36. It never prints a line a check printed, and nothing until every check
has run. ``--help`` or ``-h`` prints the usage (K33); an argument it cannot use is K34, a ``--plugins``
that is no name prefix K38; a plugin list that cannot be read, a top folder that cannot be read and an sh
that cannot be started are the could-not-run text K35, each with its fix K39. It changes no tracked file
and blocks nothing: an advisory tool, which never exits 2; a started scan may append to its module's own
log, and rotate it at the shared code's fixed size.

Exit:   0 run; 1 could not run.
Output: the headline and one line per check on stdout; a could-not-run text on stderr.
"""

from __future__ import annotations

import fnmatch
import re
import stat
import sys
import tempfile
from collections import Counter
from collections.abc import Sequence
from pathlib import Path

from .. import ways
from ..model import EXIT_BROKEN, EXIT_GREEN
from ..repository import stat_or_none
from . import plugins, texts
from .plugins import NoShell, Refused

TOOL = "gates"
FLAGS = ("--plugins",)
SCRIPTS = "scripts"  # a plugin's scripts folder, below its root
PATTERN = "check-*.sh"
NAME = re.compile(r"check-[A-Za-z0-9._-]+\.sh")  # a check's file name a text may print, at most `LONGEST`
LONGEST = 64
WORDS = ("RED", "note", "BROKEN")  # the verdict words counted apart; every other line is "other"


def main(argv: Sequence[str]) -> int:
    try:
        values = plugins.parse_flags(argv, FLAGS, texts.k34_gates_refused)
        if values is None:
            print(texts.k33_gates_usage())
            return EXIT_GREEN
        prefix = values.get("--plugins", "")
        if "--plugins" in values and not plugins.is_prefix(prefix):
            raise Refused(texts.k38_bad_prefix(TOOL, prefix))
        top, taken = plugins.read_plugins(prefix, TOOL, texts.k35_no_list)
        said = _said(top, taken, prefix)
    except Refused as refused:
        print(refused.text, file=sys.stderr)
        return EXIT_BROKEN
    print("\n".join(said))
    return EXIT_GREEN


def _said(top: Path, taken: plugins.Taken, prefix: str) -> list[str]:
    """Every line `gates` prints, the checks run first. A check that cannot be started is the could-not-run
    K35, raised."""
    found: list[tuple[plugins.Plugin, Path]] = []
    unreadable: list[tuple[plugins.Plugin, str]] = []
    unstarted = 0
    for plugin in taken.plugins:
        try:
            runnable, passed = checks(plugin.root / SCRIPTS)
        except OSError as exc:
            unreadable.append((plugin, plugins.error_name(exc)))
            continue
        found.extend((plugin, script) for script in runnable)
        unstarted += passed
    said = [
        texts.k30_gates_headline(
            len(found), len(taken.plugins), taken.enabled, prefix, taken.unnamed, unstarted
        )
    ]
    said.extend(texts.k37_entry_unreachable(plugin.id, reason) for plugin, reason in taken.unreached)
    said.extend(texts.k36_unreadable(plugin.id, reason) for plugin, reason in unreadable)
    try:
        said.extend(_run(plugin, script, top) for plugin, script in found)
    except NoShell as exc:
        raise plugins.no_shell(TOOL, texts.k35_no_list) from exc
    return said


def is_check_name(name: str) -> bool:
    """Whether a check's file name may be printed: ``check-``, then ASCII letters, digits, ".", "_" and "-",
    then ``.sh``, at most `LONGEST` characters in all."""
    return len(name) <= LONGEST and NAME.fullmatch(name) is not None


def checks(folder: Path) -> tuple[list[Path], int]:
    """The regular files `check-*.sh` of a scripts folder whose name is plain (`is_check_name`), sorted by
    name, and the number of those whose name is not, which are never started; none where there is no
    folder. A folder or a file the system will not let be read raises its `OSError`."""
    seen = stat_or_none(folder)
    if seen is None or not stat.S_ISDIR(seen.st_mode):
        return [], 0
    named = sorted(entry for entry in folder.iterdir() if fnmatch.fnmatchcase(entry.name, PATTERN))
    regular = [entry for entry in named if _regular(entry)]
    runnable = [entry for entry in regular if is_check_name(entry.name)]
    return runnable, len(regular) - len(runnable)


def _regular(path: Path) -> bool:
    seen = stat_or_none(path)
    return seen is not None and stat.S_ISREG(seen.st_mode)


def _run(plugin: plugins.Plugin, script: Path, top: Path) -> str:
    """One check's line: K31 with its counts, or K32 where it ran out of time."""
    with tempfile.TemporaryDirectory() as data:
        captured = plugins.run_captured(
            ["sh", str(script), "--scan"],
            ways.SCAN_SECONDS,
            cwd=top,
            env=plugins.scan_environment(Path(data), top),
        )
    if captured.code is None:
        return texts.k32_timed_out(plugin.id, script.name, int(ways.SCAN_SECONDS))
    counted = Counter(_word(line) for line in captured.lines if line.strip())
    return texts.k31_check(
        plugin.id, script.name, captured.code, counted["RED"], counted["note"], counted["BROKEN"], counted[""]
    )


def _word(line: str) -> str:
    """The counted word of a line: one of `WORDS`, or "" for every other line."""
    word = plugins.first_word(line)
    return word if word in WORDS else ""
