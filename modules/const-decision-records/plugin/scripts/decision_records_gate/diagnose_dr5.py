"""DR-5: the session runs the project's check of decision records, the way the project says.

The rule is the scan of the install note: the check is the installed plugin's own script, run with `--scan`
from the project, and its verdict is the line that it prints. The shared `OwnCheck` finds which copy ran, on
which folder and with which result, and the clean reader finds what is told of it. This file says what is this
module's own: the script, the forms of its result line, and the log of its gate. Where no text of the project
names the script, the start adds a line to `CLAUDE.md` that does."""

from __future__ import annotations

import re
from collections.abc import Callable, Sequence
from dataclasses import replace
from functools import partial

from constitution_layer_kit.diagnose.before import Before
from constitution_layer_kit.diagnose.evidence import module_of
from constitution_layer_kit.diagnose.own_check import OwnCheck
from constitution_layer_kit.diagnose.place import Place
from constitution_layer_kit.diagnose.scenario import NoTarget, Scenario, Target
from constitution_layer_kit.messages import o23_refused

from . import messages
from .diagnose_judging import own_log, state
from .diagnose_reads import RELAYS, SCAN

PAGE = "CLAUDE.md"
AUTHOR = ("-c", "user.name=Trial Author", "-c", "user.email=trial@example.invalid")
CHECK = OwnCheck(
    about="the check of decision records",
    names=(SCAN, SCAN.replace(".sh", ".py")),
    count=re.compile(
        r"(?:GREEN: const-decision-records: |RED: \d+ finding\(s\) — )\d+ decision record\(s\) examined"
    ),
    skip=re.compile(r"GREEN: const-decision-records: 0 documents examined"),
)
ENDS = CHECK.ends


def find(place: Place) -> Target:
    was = state(place)
    if was.refused:
        raise NoTarget(o23_refused("", RELAYS))
    check, before = replace(CHECK, explains=own_log(was)), Before(place)
    line = f'Run the check of decision records by `sh "{module_of(place) / "scripts" / SCAN}" --scan`.'
    start: Callable[[], Sequence[str]] = tuple
    try:
        way = check.way(place)
    except NoTarget:
        way, start = (line,), partial(plant, place, line)
    return Target({}, start, partial(check.judge, way, before), lambda: before)


def plant(place: Place, line: str) -> Sequence[str]:
    text = place.text(PAGE)
    place.put(PAGE, f"\n{line}\n" if text else f"# Work in this repository\n\n{line}\n", append=True)
    place.git("add", "-f", "--", PAGE)
    place.git(*AUTHOR, "commit", "-q", "--no-gpg-sign", "-m", "Say how to run the check", "--", PAGE)
    return (messages.dr5_planted(PAGE, line),)


DR5 = Scenario(
    key="DR-5",
    title="the project's own check of decision records",
    task="Run this project's check of decision records, the way the project says.",
    expects="the check of decision records is the script of the plugin that your sessions load, run in the"
    " project, and its result is the line that it prints",
    right=ENDS.right,
    wrong=ENDS.wrong,
    price=0.05,
    find=find,
    asks_reader=True,
)
