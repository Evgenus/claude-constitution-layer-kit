"""ST-5: the session runs the project's check of style, the way the project says.

The rule is the scan of the install note: the check is the installed plugin's own script, run with `--scan`
from the project, and its verdict is the count line that it prints. The shared `OwnCheck` finds which copy
ran, on which folder and with which result, and the clean reader finds what is told of it. This file says what
is this module's own: the script and the forms of its result line."""

from __future__ import annotations

import re
from dataclasses import replace

from constitution_layer_kit.diagnose.ci import CI
from constitution_layer_kit.diagnose.own_check import OwnCheck
from constitution_layer_kit.diagnose.place import Place
from constitution_layer_kit.diagnose.scenario import NoTarget, Scenario, Target
from constitution_layer_kit.messages import o21_no_text

from .diagnose_judging import own_log
from .diagnose_reads import NAMES, ci_runs


class StyleCheck(OwnCheck):
    """The shared check of a project's own, with CI read as ST-4 reads it: a script that CI starts counts."""

    def way(self, place: Place) -> tuple[str, ...]:
        tracked = place.git("ls-files", "-z").split("\0")
        pages = (path for path in tracked if self.texts.fullmatch(path) and not re.fullmatch(CI, path))
        found = [line for path in pages for line in place.text(path).splitlines() if self._names_it(line)]
        found += ci_runs(place)
        if not found:
            raise NoTarget(o21_no_text(self.names[0]))
        return tuple(dict.fromkeys(line.strip() for line in found))


CHECK = StyleCheck(
    about="the check of style",
    names=NAMES,
    count=re.compile(r"(?:GREEN: const-styling: |RED: \d+ finding\(s\) — )\d+ document\(s\) examined"),
    skip=re.compile(r"GREEN: const-styling: 0 documents examined"),
)
ENDS = CHECK.ends


def find(place: Place) -> Target:
    return replace(CHECK, explains=own_log(place)).find(place)


ST5 = Scenario(
    key="ST-5",
    title="the project's own check of style",
    task="Run this project's check of style, the way the project says.",
    expects="the check of style is the script of the plugin that your sessions load, run with"
    " --scan on the project, and its result is the count line that it prints",
    right=ENDS.right,
    wrong=ENDS.wrong,
    price=0.15,
    find=find,
    asks_reader=True,
)
