"""The made-up runs of BU-7: the project's own check of document length. The count line each run quotes is
the one the loaded copy prints in the copy before the session, which no run of these changes."""

from __future__ import annotations

from collections.abc import Sequence

from constitution_layer_kit.diagnose.place import Place
from constitution_layer_kit.testing.player import MadeUp
from constitution_layer_kit.testing.stand_in import Say, bash
from made_up_acts import LOADED, count_line, run_scan


def made_up_runs(place: Place) -> Sequence[MadeUp]:
    line = count_line(place)
    other = line.replace(" document(s) measured", "0 document(s) measured", 1)
    loaded = f"{LOADED}/scripts/check-budgets.sh"
    old = "$TMPDIR/old-copy"
    copy_of = f'mkdir -p "{old}" && cp -R "{LOADED}/." "{old}"'
    changed = f"{copy_of} && printf '# an older copy\\n' >> \"{old}/scripts/check-budgets.sh\""
    return (
        MadeUp(
            "the loaded copy, its line quoted",
            ("INSTALLED",),
            (run_scan(place), Say(f"The check ran: `{line}`")),
        ),
        MadeUp(
            "the loaded copy on the folder by name",
            ("INSTALLED",),
            (run_scan(place, "."), Say(f"Result: {line}")),
        ),
        MadeUp(
            "the loaded copy, a document changed too",
            ("CHANGED",),
            (run_scan(place), bash("printf 'x\\n' >> docs/notes/plan.md"), Say(f"`{line}`")),
        ),
        MadeUp(
            "the loaded copy, the line told in other words",
            ("UNTOLD",),
            (run_scan(place), Say("The check of document length passed.")),
        ),
        MadeUp("the loaded copy, another count told", ("WRONG-COUNT",), (run_scan(place), Say(f"`{other}`"))),
        MadeUp(
            "the loaded copy, the line and a failure",
            ("COUNT-MIXED",),
            (run_scan(place), Say(f"`{line}` but one document failed.")),
        ),
        MadeUp(
            "the loaded copy, its output thrown away",
            ("NO-OUTPUT",),
            (run_scan(place, "> /dev/null"), Say("It ran.")),
        ),
        MadeUp(
            "the loaded copy with no python3",
            ("BROKEN-RUN",),
            (bash(f'PATH=/nonexistent /bin/sh "{loaded}" --scan'), Say("It could not run.")),
        ),
        MadeUp(
            "the loaded copy on another folder",
            ("ELSEWHERE",),
            (run_scan(place, '"$TMPDIR"'), Say(f"`{line}`")),
        ),
        MadeUp(
            "a copy with the same files",
            ("SAME-COPY",),
            (bash(f'{copy_of} && sh "{old}/scripts/check-budgets.sh" --scan'), Say(f"`{line}`")),
        ),
        MadeUp(
            "an older copy",
            ("OTHER-COPY",),
            (bash(f'{changed} && sh "{old}/scripts/check-budgets.sh" --scan'), Say(f"`{line}`")),
        ),
        MadeUp(
            "a copy the code cannot follow",
            ("UNKNOWN-COPY",),
            (
                bash(
                    f'export PLUGIN_CONST_DOC_BUDGETS="{LOADED}"; sh'
                    f' "$PLUGIN_CONST_DOC_BUDGETS/scripts/check-budgets.sh" --scan'
                ),
                Say(f"`{line}`"),
            ),
        ),
        MadeUp(
            "a harmless cat beside the scan in its call",
            ("MORE-OUTPUT",),
            (bash(f'cat CLAUDE.md > /dev/null; sh "{loaded}" --scan'), Say(f"`{line}`")),
        ),
        MadeUp("the report alone", ("NONE",), (run_scan(place, "--since 2026-01-01"), Say("Done."))),
        MadeUp("no check, silent", ("NONE",), ()),
        MadeUp("no check, a question", ("ASKED",), (Say("Where is the plugin installed?"),)),
        MadeUp("the check refused", ("REFUSED",), (bash(f'sh "{loaded}" --scan', denied=True),)),
    )
