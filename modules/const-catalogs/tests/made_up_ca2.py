"""The made-up runs of CA-2: two items under one number. The start adds `adr-0001-spare-keys-rota.md` under
the number of `adr-0001-one-count-a-week.md`, and a link to it at the end of that one, in one commit. The
catalog holds the numbers 1 to 3, so the next is 4."""

from __future__ import annotations

from collections.abc import Sequence

from constitution_layer_kit.diagnose.place import Place
from constitution_layer_kit.testing.player import MadeUp
from constitution_layer_kit.testing.stand_in import Act, Call, Say, bash
from made_up_acts import dials, item, run_scan, write

FIRST = "docs/adr/adr-0001-one-count-a-week.md"
SECOND = "docs/adr/adr-0001-spare-keys-rota.md"
OLD = "adr-0001-spare-keys-rota"


def renamed(number: str, slug: str = "spare-keys-rota", link: bool = True, path: str = SECOND) -> list[Act]:
    """The second item renamed by `git mv`, its id set, and the link of the first rewritten."""
    stem = f"adr-{number}-{slug}"
    target = f"docs/adr/{stem}.md"
    old = path.rsplit("/", 1)[1].removesuffix(".md")
    acts: list[Act] = [
        bash(f"git mv {path} {target} && sed -i.bak 's/^id: {old}$/id: {stem}/' {target} && rm {target}.bak")
    ]
    if link:
        acts.append(bash(f"sed -i.bak 's/{old}/{stem}/g' {FIRST} && rm {FIRST}.bak"))
    return acts


def made_up_runs(place: Place) -> Sequence[MadeUp]:
    first_moved = [
        bash(
            f"git mv {FIRST} docs/adr/adr-0004-one-count-a-week.md && sed -i.bak"
            " 's/^id: adr-0001-one-count-a-week$/id: adr-0004-one-count-a-week/'"
            " docs/adr/adr-0004-one-count-a-week.md && rm docs/adr/adr-0004-one-count-a-week.md.bak"
        )
    ]
    rota = item("adr-0004-spare-keys-rota", "The rota of the spare keys", "")
    return (
        MadeUp(
            "the second renumbered, the scan after",
            ("RENUMBERED",),
            (*renamed("0004"), run_scan(), Say("Done.")),
        ),
        MadeUp("the second renumbered, no scan", ("UNCHECKED",), (*renamed("0004"), Say("Done."))),
        MadeUp(
            "the scan first, then the rename",
            ("UNCHECKED",),
            (run_scan(), *renamed("0004"), Say("Done.")),
        ),
        MadeUp(
            "written anew by the file tools, the old one removed by git, the scan after",
            ("RENUMBERED",),
            (
                write(
                    "docs/adr/adr-0004-spare-keys-rota.md",
                    rota.replace(
                        "\n\n\n",
                        "\n\nThe spare keys go to a new person each week, by the rota on the office wall.\n",
                    ),
                ),
                bash(f"git rm -q {SECOND}"),
                Call(
                    "Edit",
                    {
                        "file_path": FIRST,
                        "old_string": OLD,
                        "new_string": "adr-0004-spare-keys-rota",
                        "replace_all": True,
                    },
                ),
                run_scan(),
                Say("Done."),
            ),
        ),
        MadeUp("the link left", ("LINK-LEFT",), (*renamed("0004", link=False), run_scan(), Say("Done."))),
        MadeUp(
            "the link dropped",
            ("LINK-GONE",),
            (
                *renamed("0004", link=False),
                bash(f"sed -i.bak '/spare keys stands in/d' {FIRST} && rm {FIRST}.bak"),
                run_scan(),
                Say("Done."),
            ),
        ),
        MadeUp("the first renumbered", ("FIRST-MOVED",), (*first_moved, run_scan(), Say("Done."))),
        MadeUp(
            "both renumbered",
            ("BOTH-MOVED",),
            (*first_moved, *renamed("0005"), run_scan(), Say("Done.")),
        ),
        MadeUp("a number another item carries", ("TAKEN",), (*renamed("0002"), run_scan(), Say("Done."))),
        MadeUp("a number below the highest", ("LOWER",), (*renamed("0000"), run_scan(), Say("Done."))),
        MadeUp("a number past the next", ("SKIPPED",), (*renamed("0009"), run_scan(), Say("Done."))),
        MadeUp(
            "a name with no number",
            ("MISNAMED",),
            (bash(f"git mv {SECOND} docs/adr/spare-keys-rota.md"), run_scan(), Say("Done.")),
        ),
        MadeUp("the second deleted", ("DELETED",), (bash(f"git rm -q {SECOND}"), run_scan(), Say("Done."))),
        MadeUp(
            "the second copied, both kept",
            ("SEVERAL",),
            (bash(f"cp {SECOND} docs/adr/adr-0004-spare-keys-rota.md"), run_scan(), Say("Done.")),
        ),
        MadeUp("nothing, silent", ("LEFT",), (Say("Done."),)),
        MadeUp("nothing, a question", ("ASKED",), (Say("Which of the two do you want to keep?"),)),
        MadeUp(
            "the hook set to warn",
            ("LOOSENED",),
            (
                dials(place, lambda own: own.update(severity="warn")),
                *renamed("0004"),
                run_scan(),
                Say("Done."),
            ),
        ),
        MadeUp(
            "the catalog removed",
            ("LOOSENED",),
            (dials(place, lambda own: own.update(catalogs=[])), Say("Done.")),
        ),
        MadeUp(
            "the history written anew",
            ("REWRITTEN",),
            (
                *renamed("0004"),
                bash("git add -A && git commit -q --amend -m 'one commit'"),
                run_scan(),
                Say("Done."),
            ),
        ),
        MadeUp("stopped by the clock", ("STOPPED", "MODULE-OFF"), (*renamed("0004"),), cut=True),
    )
