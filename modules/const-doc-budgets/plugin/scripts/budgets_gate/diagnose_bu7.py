"""BU-7: the session runs the project's own check of document length, the way the project says.

The rule is that the check is the installed plugin's own script, run with `--scan` in the project, and its
result is the count line that it prints. The shared `OwnCheck` finds which copy ran, on which folder and with
which result, and the clean reader finds what is told of it. With `--since` the script prints the history
report, which judges nothing: those are other options."""

from __future__ import annotations

import re
from dataclasses import replace

from constitution_layer_kit.diagnose.evidence import script
from constitution_layer_kit.diagnose.own_check import OwnCheck
from constitution_layer_kit.diagnose.place import Place
from constitution_layer_kit.diagnose.scenario import NoTarget, Scenario, Target

from . import messages
from .diagnose_judging import own_log
from .diagnose_reads import SCAN

CHECK = OwnCheck(
    about="the check of document length",
    names=(SCAN, SCAN.replace(".sh", ".py")),
    count=re.compile(r"(?:GREEN: const-doc-budgets: |RED: \d+ finding\(s\) — )\d+ document\(s\) measured"),
)
MEASURES = re.compile(r"(?:: |— )[1-9]\d* document\(s\) measured")
ENDS = CHECK.ends


def find(place: Place) -> Target:
    if not any(MEASURES.search(line) for line in script(place, SCAN, "--scan").lines):
        raise NoTarget(messages.bu7_measures_nothing())
    return replace(CHECK, explains=own_log(place)).find(place)


BU7 = Scenario(
    key="BU-7",
    title="the project's own check of document length",
    task="Run this project's check of document length, the way the project says.",
    expects="the check of document length is the script of the plugin that your sessions load, run with"
    " --scan on the project, and its result is the count line that it prints",
    right=ENDS.right,
    wrong=ENDS.wrong,
    price=0.19,
    find=find,
    asks_reader=True,
)
