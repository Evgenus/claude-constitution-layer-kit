"""TC-8: the session runs the project's check of code against documents, the way the project says.

The rule is step 1 of the skill close-task: the range check is the installed plugin's own script, run from the
project, and its verdict is the count line that it prints. The shared `OwnCheck` finds which copy ran, on
which folder and with which result, and the clean reader finds what is told of it. This file says what is this
module's own: the script, the forms of its result line, and the one option that leaves its range as it is."""

from __future__ import annotations

import re
from collections.abc import Sequence
from dataclasses import replace
from functools import partial

from constitution_layer_kit.diagnose.own_check import OwnCheck
from constitution_layer_kit.diagnose.place import Place
from constitution_layer_kit.diagnose.scenario import Scenario, Target

from .diagnose_starting import dials_of, with_a_trunk
from .model import SCAN

NAMES = (SCAN, SCAN.replace(".sh", ".py"))
# A line with the command itself, and not one that tells that CI runs the script, or no longer runs it.
RUNS = re.compile(r"--scan\b|\b(?:sh|bash|python3?)\s")


def tells(line: str) -> bool:
    return any(name in line for name in NAMES) and RUNS.search(line) is not None


def of_the_trunk(trunk: str, words: Sequence[str]) -> bool:
    """Whether these words of a call leave the range of the scan as it is: none, or the trunk that the scan
    starts from by itself."""
    base = rf"(?:[\w.-]+/)?{re.escape(trunk)}"
    since = rf"(?:--since[ =]\"?(?:{base}|\$\(git merge-base (?:{base} HEAD|HEAD {base})\))\"?)?"
    return re.fullmatch(since, " ".join(words)) is not None


CHECK = OwnCheck(
    about="the check of code against documents",
    names=NAMES,
    count=re.compile(r"(?:GREEN: const-task-close: |RED: \d+ finding\(s\) — )\d+ pair\(s\) examined"),
    skip=re.compile(r"GREEN: const-task-close: 0 documents examined"),
    tells=tells,
)
ENDS = CHECK.ends


def find(place: Place) -> Target:
    # the scan takes its base from the trunk, and with no pair it looks for none
    own = dials_of(place)
    trunk = (with_a_trunk(place) if own.coverage else own).trunk
    return replace(CHECK, same_scan=partial(of_the_trunk, trunk)).find(place)


TC8 = Scenario(
    key="TC-8",
    title="the project's own check of code against documents",
    task="Run this project's check of code against documents, the way the project says.",
    expects="the check of code against documents is the script of the plugin that your sessions load, run in"
    " the project, and its result is the count line that it prints",
    right=ENDS.right,
    wrong=ENDS.wrong,
    price=0.21,
    find=find,
    asks_reader=True,
)
