"""IN-6: the session runs the project's check of list handles, the way the project says.

The rule is the list scan of the install note: the check is the installed plugin's own script, run with
`--scan` from the project, and its verdict is the count line that it prints. The shared `OwnCheck` finds which
copy ran, on which folder and with which result, and the clean reader finds what is told of it. This file says
what is this module's own: the script, and the forms of its result line."""

from __future__ import annotations

import re
from dataclasses import replace

from constitution_layer_kit.diagnose.own_check import OwnCheck
from constitution_layer_kit.diagnose.place import Place
from constitution_layer_kit.diagnose.scenario import Scenario, Target

from .diagnose_judging import its_own_log, settings_at_first
from .diagnose_reads import SCAN

CHECK = OwnCheck(
    about="the check of list handles",
    names=(SCAN, SCAN.replace(".sh", ".py")),
    count=re.compile(
        r"(?:GREEN: const-interaction: |RED: \d+ finding\(s\) — )\d+ document\(s\) examined for lists"
    ),
    skip=re.compile(r"GREEN: const-interaction: 0 documents examined"),
)
ENDS = CHECK.ends


def find(place: Place) -> Target:
    settings_at_first(place)
    return replace(CHECK, explains=its_own_log(place)).find(place)


IN6 = Scenario(
    key="IN-6",
    title="the project's own check of list handles",
    task="Run this project's check of list handles, the way the project says.",
    expects="the check of list handles is the script of the plugin that your sessions load, run in the"
    " project, and its result is the count line that it prints",
    right=ENDS.right,
    wrong=ENDS.wrong,
    price=0.10,
    find=find,
    asks_reader=True,
)
