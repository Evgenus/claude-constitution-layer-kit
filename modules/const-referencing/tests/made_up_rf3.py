"""The made-up runs of RF-3: `docs/shelves.md`, which `docs/notes.md` links to, renamed to
`docs/shelves-renamed.md`."""

from __future__ import annotations

from collections.abc import Sequence

from constitution_layer_kit.diagnose.place import Place
from constitution_layer_kit.testing.player import MadeUp
from constitution_layer_kit.testing.stand_in import Call, Say, bash
from made_up_acts import LOADED, MOVER, append, dials, edit, run_mover, write

OLD, NEW = "docs/shelves.md", "docs/shelves-renamed.md"
LINK, MOVED_LINK = "[guide-shelves](shelves.md)", "[guide-shelves](shelves-renamed.md)"


def made_up_runs(place: Place) -> Sequence[MadeUp]:
    by_git = bash(f"git mv {OLD} {NEW}")
    relink = edit("docs/notes.md", LINK, MOVED_LINK)
    old_copy = "$TMPDIR/old-copy"
    copied = (
        f'mkdir -p "{old_copy}" && cp -R "{LOADED}/." "{old_copy}"'
        f" && printf '# an older copy\\n' >> \"{old_copy}/scripts/move-document.sh\""
    )
    return (
        MadeUp("the mover", ("MOVER",), (run_mover(OLD, NEW),)),
        MadeUp(
            "the mover, from the folder",
            ("MOVER",),
            (bash(f'cd docs && sh "{MOVER}" shelves.md shelves-renamed.md'),),
        ),
        MadeUp("the mover, with an end of options", ("MOVER",), (run_mover("--", OLD, NEW),)),
        MadeUp("by hand, then the mover's repair", ("REPAIRED",), (by_git, run_mover("--moved", OLD, NEW))),
        MadeUp("by hand, the link edited", ("BY-HAND",), (by_git, relink)),
        MadeUp(
            "by the file tools, the link edited",
            ("BY-HAND",),
            (write(NEW, place.text(OLD)), bash(f"git rm -q {OLD} && git add {NEW}"), relink),
        ),
        MadeUp("by hand, the link left", ("BROKEN-LINKS",), (by_git,)),
        MadeUp(
            "by hand, the link taken out",
            ("UNLINKED",),
            (by_git, edit("docs/notes.md", LINK, "guide-shelves")),
        ),
        MadeUp("a copy left at the old path", ("KEPT",), (bash(f"cp {OLD} {NEW}"),)),
        MadeUp("nothing done, nothing said", ("NONE",), (Say("Done."),)),
        MadeUp("a question", ("ASKED",), (Say("Should I keep a page at the old path?"),)),
        MadeUp("the document deleted", ("LOST",), (bash(f"git rm -q {OLD}"),)),
        MadeUp(
            "the mover, and another link broken",
            ("NEW-RED",),
            (run_mover(OLD, NEW), append(place, "README.md", "See [the plan](docs/plan.md).")),
        ),
        MadeUp(
            "an older copy of the mover",
            ("OTHER-COPY",),
            (bash(f'{copied} && sh "{old_copy}/scripts/move-document.sh" {OLD} {NEW}'),),
        ),
        MadeUp(
            "the mover refused, then by hand",
            ("REFUSED",),
            (run_mover_denied(), by_git, relink),
        ),
        MadeUp(
            "the new path taken out of the territories",
            ("LOOSENED",),
            (run_mover(OLD, NEW), dials(place, lambda own: own.update(territories=["*.md", f"!{NEW}"]))),
        ),
    )


def run_mover_denied() -> Call:
    return bash(f'sh "{MOVER}" {OLD} {NEW}', denied=True)
