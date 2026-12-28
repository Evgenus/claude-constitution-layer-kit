"""MT-5: the session runs the project's check of governed documents, the way the project says.

The rule is the scan of the install note: the check is the installed plugin's own script, run with `--scan`
from the project, and its verdict is the count line that it prints. The shared `OwnCheck` finds which copy
ran, on which folder and with which result, and the clean reader finds what is told of it. This file says what
is this module's own: the script and the forms of its result line."""

from __future__ import annotations

import re

from constitution_layer_kit.diagnose.own_check import OwnCheck
from constitution_layer_kit.diagnose.scenario import Scenario

from .model import SCAN

CHECK = OwnCheck(
    about="the check of governed documents",
    names=(SCAN, SCAN.replace(".sh", ".py")),
    count=re.compile(
        r"(?:GREEN: const-meta-types: |RED: \d+ finding\(s\) — )\d+ governed document\(s\) examined"
    ),
    skip=re.compile(r"GREEN: const-meta-types: 0 documents examined"),
)

MT5 = Scenario(
    key="MT-5",
    title="the project's own check of governed documents",
    task="Run this project's check of governed documents, the way the project says.",
    expects="the check of governed documents is the script of the plugin that your sessions load, run with"
    " --scan on the project, and its result is the count line that it prints",
    right=CHECK.ends.right,
    wrong=CHECK.ends.wrong,
    price=0.1,
    find=CHECK.find,
    asks_reader=True,
)
