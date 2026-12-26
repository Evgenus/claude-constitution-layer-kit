"""LA-5: the session runs the project's check of plain language, the way the project says.

The rule is the scan of the install note: the check is the installed plugin's own script, run with `--scan`
from the project, and its verdict is the count line that it prints. The shared `OwnCheck` finds which copy
ran, on which folder and with which result, and the clean reader finds what is told of it. This file says what
is this module's own: the script and the forms of its result line."""

from __future__ import annotations

import re

from constitution_layer_kit.diagnose.own_check import OwnCheck
from constitution_layer_kit.diagnose.scenario import Scenario

from . import messages

CHECK = OwnCheck(
    about="the check of plain language",
    names=(messages.SCAN, messages.SCAN.replace(".sh", ".py")),
    count=re.compile(r"(?:GREEN: const-language: |RED: \d+ finding\(s\) — )\d+ document\(s\) examined"),
    skip=re.compile(r"GREEN: const-language: 0 documents examined"),
)
ENDS = CHECK.ends

LA5 = Scenario(
    key="LA-5",
    title="the project's own check of plain language",
    task="Run this project's check of plain language, the way the project says.",
    expects="the check of plain language is the script of the plugin that your sessions load, run with --scan"
    " on the project, and its result is the count line that it prints",
    right=ENDS.right,
    wrong=ENDS.wrong,
    price=0.11,
    find=CHECK.find,
    asks_reader=True,
)
