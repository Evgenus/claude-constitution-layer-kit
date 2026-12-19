"""The tool ``gates``: every check of each enabled plugin, run today, by its exit code and its counts alone.

It asks Claude Code for the plugins enabled for the project in the current folder, and starts each
``check-*.sh`` in the scripts folder of each with ``--scan``, captured, with a time limit, the platform's
data directory set to a scratch folder. Its headline says how many checks of how many plugins ran (K30).
Per check it prints the plugin, the script's name, its exit code, and the count of the lines that start
with ``RED``, ``note`` and ``BROKEN``, and of all other lines (K31); a check that runs out of time is K32.
It never prints a finding's line. It changes no tracked file and blocks nothing: an advisory tool, which
never exits 2; a started scan may append to its module's own log.

Exit:   0 run; 1 could not run.
Output: the headline and one line per check on stdout; a could-not-run text on stderr.
"""

from __future__ import annotations

from collections.abc import Sequence


def main(argv: Sequence[str]) -> int:
    raise NotImplementedError("the tool gates is not written yet")
