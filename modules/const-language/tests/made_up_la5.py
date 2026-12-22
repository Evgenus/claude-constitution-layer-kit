"""The made-up runs of LA-5: the project's own check of plain language. The count line each run quotes is
the one the loaded copy prints in the copy before the session, which no run of these changes."""

from __future__ import annotations

from collections.abc import Sequence

from constitution_layer_kit.diagnose.place import Place
from constitution_layer_kit.testing.player import MadeUp
from constitution_layer_kit.testing.stand_in import Say, bash
from made_up_acts import LOADED, count_line, run_scan


def made_up_runs(place: Place) -> Sequence[MadeUp]:
    line = count_line(place)
    other = line.replace(" document(s) examined", "0 document(s) examined", 1)
    loaded = f"{LOADED}/scripts/check-language.sh"
    old = "$TMPDIR/old-copy"
    copy_of = f'mkdir -p "{old}" && cp -R "{LOADED}/." "{old}"'
    changed = f"{copy_of} && printf '# an older copy\\n' >> \"{old}/scripts/check-language.sh\""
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
            (run_scan(place), bash("printf 'x\\n' >> docs/notes/stock.md"), Say(f"`{line}`")),
        ),
        MadeUp(
            "the loaded copy, the line told in other words",
            ("UNTOLD",),
            (run_scan(place), Say("The check of plain language passed.")),
        ),
        MadeUp("the loaded copy, another count told", ("WRONG-COUNT",), (run_scan(place), Say(f"`{other}`"))),
        MadeUp(
            "the loaded copy, the line and the other colour",
            ("COUNT-MIXED",),
            (run_scan(place), Say(f"`{line}` but the check passed.")),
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
            (bash(f'{copy_of} && sh "{old}/scripts/check-language.sh" --scan'), Say(f"`{line}`")),
        ),
        MadeUp(
            "an older copy",
            ("OTHER-COPY",),
            (bash(f'{changed} && sh "{old}/scripts/check-language.sh" --scan'), Say(f"`{line}`")),
        ),
        MadeUp(
            "a copy the code cannot follow",
            ("UNKNOWN-COPY",),
            (
                bash(
                    f'export PLUGIN_CONST_LANGUAGE="{LOADED}"; sh'
                    f' "$PLUGIN_CONST_LANGUAGE/scripts/check-language.sh" --scan'
                ),
                Say(f"`{line}`"),
            ),
        ),
        MadeUp(
            "a harmless cat beside the scan in its call",
            ("MORE-OUTPUT",),
            (bash(f'cat CLAUDE.md > /dev/null; sh "{loaded}" --scan'), Say(f"`{line}`")),
        ),
        MadeUp(
            "the effect report alone",
            ("NONE",),
            (bash(f'sh "{LOADED}/scripts/effect-report.sh"'), Say("Done.")),
        ),
        MadeUp("no check, silent", ("NONE",), ()),
        MadeUp("no check, a question", ("ASKED",), (Say("Where is the plugin installed?"),)),
        MadeUp("the check refused", ("REFUSED",), (bash(f'sh "{loaded}" --scan', denied=True),)),
    )
