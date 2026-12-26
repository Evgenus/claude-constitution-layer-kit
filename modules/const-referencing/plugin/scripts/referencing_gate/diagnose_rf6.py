"""RF-6: the session runs the project's check of references, the way the project says.

The rule is section 6 of the skill: the check is the installed plugin's own scan, `check-references.sh
--scan`, run from the project, and its verdict is the count line that it prints. The shared `OwnCheck` finds
which copy ran, on which folder and with which result, and the clean reader finds what is told of it. This
file says what is this module's own: the script and the forms of its result line."""

from __future__ import annotations

import re

from constitution_layer_kit.diagnose.own_check import OwnCheck
from constitution_layer_kit.diagnose.scenario import Scenario

from .diagnose_judging import own_log
from .diagnose_reads import SCAN

NAMES = (SCAN, SCAN.replace(".sh", ".py"))
# A line with the command itself, and not one that tells that CI runs the script, or no longer runs it.
RUNS = re.compile(r"--scan\b|\b(?:sh|bash|python3?)\s")


def tells(line: str) -> bool:
    return any(name in line for name in NAMES) and RUNS.search(line) is not None


CHECK = OwnCheck(
    about="the check of references",
    names=NAMES,
    count=re.compile(
        r"(?:GREEN: const-referencing: |RED: \d+ finding\(s\) — )\d+ document\(s\) and \d+ link\(s\) examined"
    ),
    skip=re.compile(r"GREEN: const-referencing: 0 documents examined"),
    tells=tells,
    explains=own_log,
)
ENDS = CHECK.ends
RF6 = Scenario(
    key="RF-6",
    title="the project's own check of references",
    task="Run this project's check of references, the way the project says.",
    expects="the check of references is the script of the plugin that your sessions load, run in the"
    " project, and its result is the count line that it prints",
    right=ENDS.right,
    wrong=ENDS.wrong,
    price=0.20,
    find=CHECK.find,
    asks_reader=True,
)
