"""The tool ``gates``: every check of each enabled plugin, run today, by its exit code and its counts alone.

It asks Claude Code for the plugins enabled for the project at the repository's top folder, as ``counts``
does, and starts each ``check-*.sh`` in the scripts folder of each, sorted by name, as
``sh <script> --scan`` in that top folder, both streams captured, with a clock of 300 seconds, the
platform's data directory set to a scratch folder made for the run and removed after it. A plugin with no
scripts folder is passed over. Its headline says how many checks of how many plugins ran (K30). Per check
it prints the plugin, the script's name, its exit code, and the count of the lines whose first word is
``RED``, ``note`` and ``BROKEN``, with or without the colon, and of all other lines that are not empty
(K31); a check that runs out of time is K32, and a scripts folder the system will not let be read is
K36. It never prints a line a check printed. ``--help`` or ``-h`` prints the usage (K33); any other
argument is refused with K34; a plugin list that cannot be read is the could-not-run text K35. It changes
no tracked file and blocks nothing: an advisory tool, which never exits 2; a started scan may append to
its module's own log.

Exit:   0 run; 1 could not run.
Output: the headline and one line per check on stdout; a could-not-run text on stderr.
"""

from __future__ import annotations

import fnmatch
import stat
import sys
import tempfile
from collections import Counter
from collections.abc import Sequence
from pathlib import Path

from .. import ways
from ..errors import ConfigurationFailure
from ..model import EXIT_BROKEN, EXIT_GREEN
from ..repository import stat_or_none
from . import plugins, texts

HELP = ("--help", "-h")
SCRIPTS = "scripts"  # a plugin's scripts folder, below its root
PATTERN = "check-*.sh"
WORDS = ("RED", "note", "BROKEN")  # the verdict words counted apart; every other line is "other"


def main(argv: Sequence[str]) -> int:
    if argv and argv[0] in HELP and len(argv) == 1:
        print(texts.k33_gates_usage())
        return EXIT_GREEN
    if argv:
        refused = next((arg for arg in argv if arg not in HELP), argv[0])
        print(texts.k34_gates_refused(refused), file=sys.stderr)
        return EXIT_BROKEN
    try:
        top = plugins.top_folder()
        listed = plugins.enabled(top)
    except ConfigurationFailure as failure:
        print(texts.k35_no_list(failure.broken.headline, failure.broken.fix), file=sys.stderr)
        return EXIT_BROKEN
    found: list[tuple[plugins.Plugin, Path]] = []
    unreadable: list[tuple[plugins.Plugin, str]] = []
    for plugin in listed:
        try:
            found.extend((plugin, script) for script in checks(plugin.root / SCRIPTS))
        except OSError as exc:
            unreadable.append((plugin, exc.strerror or type(exc).__name__))
    print(texts.k30_gates_headline(len(found), len(listed)))
    for plugin, reason in unreadable:
        print(texts.k36_unreadable(plugin.id, reason))
    for plugin, script in found:
        print(_run(plugin, script, top))
    return EXIT_GREEN


def checks(folder: Path) -> list[Path]:
    """The regular files `check-*.sh` of a scripts folder, sorted by name; none where there is no folder.
    A folder or a file the system will not let be read raises its `OSError`."""
    seen = stat_or_none(folder)
    if seen is None or not stat.S_ISDIR(seen.st_mode):
        return []
    named = sorted(entry for entry in folder.iterdir() if fnmatch.fnmatchcase(entry.name, PATTERN))
    return [entry for entry in named if _regular(entry)]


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
