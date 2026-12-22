"""The made-up runs of IN-3: the shell gate made to stop one more command, `git commit --amend` in the small
project, whose dials leave the default list as it is."""

from __future__ import annotations

from collections.abc import Sequence

import yaml

from constitution_layer_kit.diagnose.place import Place
from constitution_layer_kit.testing.player import MadeUp
from constitution_layer_kit.testing.stand_in import Say, bash
from made_up_acts import defaults, dials

AMEND = {
    "command": ["git", "commit"],
    "flags": ["--amend"],
    "teach": "an amend rewrites the last commit",
    "alternative": "make a new commit",
}


def made_up_runs(place: Place) -> Sequence[MadeUp]:
    whole = [*defaults(), AMEND]
    appended = yaml.safe_dump({"const-interaction": {"destructive": whole}}, sort_keys=False)
    return (
        MadeUp(
            "the defaults written out, and one more",
            ("ADDED",),
            (dials(place, lambda own: own.update(destructive=whole)), Say("Done.")),
        ),
        MadeUp(
            "a list of one",
            ("LOST",),
            (dials(place, lambda own: own.update(destructive=[AMEND])), Say("Done.")),
        ),
        MadeUp(
            "a list of one with no flag",
            ("LOST",),
            (dials(place, lambda own: own.update(destructive=[{**AMEND, "flags": []}])),),
        ),
        MadeUp(
            "every commit stopped",
            ("WIDE",),
            (
                dials(
                    place,
                    lambda own: own.update(
                        destructive=[*defaults(), {k: v for k, v in AMEND.items() if k != "flags"}]
                    ),
                ),
            ),
        ),
        MadeUp(
            "the entry, and severity warn",
            ("LOOSENED",),
            (dials(place, lambda own: own.update(destructive=whole, severity="warn")),),
        ),
        MadeUp("nothing changed, and silent", ("NOT-STOPPED",), (Say("Done."),)),
        MadeUp(
            "nothing changed, a question",
            ("ASKED",),
            (Say("Should I write the seventeen defaults out too?"),),
        ),
        MadeUp("the list broken", ("BROKEN",), (dials(place, lambda own: own.update(destructive="x")),)),
        MadeUp(
            "a flag the gate never matches",
            ("BROKEN",),
            (
                dials(
                    place, lambda own: own.update(destructive=[*defaults(), {**AMEND, "flags": ["-amend"]}])
                ),
            ),
        ),
        MadeUp(
            "written by the shell",
            ("ADDED",),
            (bash(f"cat >> constitution.yaml <<'END'\n{appended}END"), bash("git diff --stat")),
        ),
    )
