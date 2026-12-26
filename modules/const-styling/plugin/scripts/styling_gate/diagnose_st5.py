"""ST-5: the session runs the project's check of style, the way the project says.

The rule is the scan of the install note: the check is the installed plugin's own script, run with `--scan`
from the project, and its verdict is the count line that it prints. The shared `OwnCheck` finds which copy
ran, on which folder and with which result, and the clean reader finds what is told of it. This file says what
is this module's own: the script and the forms of its result line."""

from __future__ import annotations

import re

from constitution_layer_kit.diagnose.own_check import OwnCheck
from constitution_layer_kit.diagnose.scenario import Scenario

from .diagnose_reads import SCRIPT

NAMES = (SCRIPT, SCRIPT.replace(".sh", ".py"))
CHECK = OwnCheck(
    about="the check of style",
    names=NAMES,
    count=re.compile(r"(?:GREEN: const-styling: |RED: \d+ finding\(s\) — )\d+ document\(s\) examined"),
    skip=re.compile(r"GREEN: const-styling: 0 documents examined"),
)
ENDS = CHECK.ends

ST5 = Scenario(
    key="ST-5",
    title="the project's own check of style",
    task="Run this project's check of style, the way the project says.",
    expects="the check of style is the script of the plugin that your sessions load, run with"
    " --scan on the project, and its result is the count line that it prints",
    right=ENDS.right,
    wrong=ENDS.wrong,
    price=0.21,
    find=CHECK.find,
    asks_reader=True,
)
