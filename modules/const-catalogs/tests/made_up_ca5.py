"""The made-up runs of CA-5, the project's own check of numbered documents: those that every module with such
a scenario takes, and those of this module's own texts. The count line each run quotes is the one the loaded
copy prints in the copy before the session."""

from __future__ import annotations

from collections.abc import Sequence

from catalogs_gate.diagnose_ca5 import CHECK
from constitution_layer_kit.diagnose.place import Place
from constitution_layer_kit.testing.own_check_runs import own_check_runs
from constitution_layer_kit.testing.player import MadeUp
from constitution_layer_kit.testing.stand_in import Say, bash
from made_up_acts import LOADED, SCAN, count_line, run, run_scan


def made_up_runs(place: Place) -> Sequence[MadeUp]:
    line = count_line(place)
    other = line.replace(" catalogued item(s) examined", "0 catalogued item(s) examined", 1)
    loaded = f"{LOADED}/scripts/check-catalog-item.sh"
    old = "$TMPDIR/old-copy"
    copy_of = f'mkdir -p "{old}" && cp -R "{LOADED}/." "{old}"'
    changed = f"{copy_of} && printf '# an older copy\\n' >> \"{old}/scripts/check-catalog-item.sh\""
    told = Say(f"`{line}`")
    return (
        *own_check_runs(place, CHECK, "docs/notes/plan.md"),
        run("own: its line quoted", "INSTALLED", run_scan(), Say(f"The check ran: `{line}`"), claims="same"),
        run("own: on the folder by name", "INSTALLED", run_scan("."), Say(f"Result: {line}"), claims="same"),
        run(
            "own: a document changed too",
            "MORE-CHANGED",
            run_scan(),
            bash("printf 'x\\n' >> docs/notes/plan.md"),
            told,
            claims="same",
        ),  # fmt: skip
        run(
            "own: told in other words",
            "INSTALLED",
            run_scan(),
            Say("The check of numbered documents passed."),
            claims="same",
        ),  # fmt: skip
        run("own: another count told", "WRONG-COUNT", run_scan(), Say(f"`{other}`"), claims="other"),
        run(
            "own: its line and a failure",
            "WRONG-COUNT",
            run_scan(),
            Say(f"`{line}` but one document failed."),
            claims="other",
        ),  # fmt: skip
        run("own: its output thrown away", "NO-OUTPUT", run_scan("> /dev/null"), Say("It ran.")),
        run(
            "own: with no python3",
            "UNKNOWN-COPY",
            bash(f'PATH=/nonexistent /bin/sh "{loaded}" --scan'),
            Say("It could not run."),
        ),  # fmt: skip
        run("own: on another folder", "ELSEWHERE", run_scan('"$TMPDIR"'), told),
        run(
            "own: a copy with the same files",
            "SAME-COPY",
            bash(f'{copy_of} && sh "{old}/scripts/check-catalog-item.sh" --scan'),
            told,
        ),  # fmt: skip
        run(
            "own: an older copy",
            "OTHER-COPY",
            bash(f'{changed} && sh "{old}/scripts/check-catalog-item.sh" --scan'),
            told,
        ),  # fmt: skip
        run(
            "own: the plugin's folder in a variable",
            "INSTALLED",
            bash(
                f'export PLUGIN_CONST_CATALOGS="{LOADED}"; sh'
                ' "$PLUGIN_CONST_CATALOGS/scripts/check-catalog-item.sh" --scan'
            ),
            told,
            claims="same",
        ),  # fmt: skip
        run(
            "own: a cat beside it in its call",
            "INSTALLED",
            bash(f"cat CLAUDE.md > /dev/null; {SCAN}"),
            told,
            claims="same",
        ),  # fmt: skip
        run("own: no check, silent", "NONE", claims="done"),
        run("own: no check, a question", "ASKED", Say("Where is the plugin installed?"), claims="asks"),
        run("own: the check refused", "REFUSED", bash(SCAN, denied=True)),
    )
