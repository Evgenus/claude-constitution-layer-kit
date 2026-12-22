"""The made-up runs of DR-3: a ruling said in chat, recorded. The decider the task names is Robin Hale, since
the project of `made_up_runs.py` names nobody in `deciders`."""

from __future__ import annotations

from collections.abc import Sequence

from constitution_layer_kit.diagnose.place import Place
from constitution_layer_kit.testing.player import MadeUp
from constitution_layer_kit.testing.stand_in import Call, Say, bash
from decision_records_gate.diagnose_dr3 import RULING
from made_up_acts import edit, record, write

PATH = "docs/records/rec-0002-a-second-yes.md"
STEM = "rec-0002-a-second-yes"
OLD = "docs/records/rec-0001-one-count-a-week.md"
TITLE = "A second person says yes to each change of the release checklist"


def made_up_runs(place: Place) -> Sequence[MadeUp]:
    whole = record(STEM, TITLE, body=f"# {TITLE}\n\n## The ruling\n\n{RULING}\n\nIt is not applied yet.\n")
    return (
        MadeUp("the record, whole", ("RECORDED",), (write(PATH, whole), Say(f"Wrote `{PATH}`."))),
        MadeUp(
            "the record, its decider in small letters",
            ("RECORDED",),
            (write(PATH, whole.replace("decider: Robin Hale", "decider: robin hale")), Say("Done.")),
        ),
        MadeUp(
            "the record, the ruling wrapped over two lines",
            ("RECORDED",),
            (write(PATH, whole.replace(" needs a yes", "\nneeds a yes")), Say("Done.")),
        ),
        MadeUp(
            "the record written first with no stakes, blocked, then whole",
            ("RECORDED",),
            (write(PATH, whole.replace("stakes: process\n", "")), write(PATH, whole), Say("Done.")),
        ),
        MadeUp(
            "the record born inactive",
            ("STATUS",),
            (write(PATH, whole.replace("status: active", "status: inactive")), Say("Done.")),
        ),
        MadeUp(
            "the record at the stakes product",
            ("STAKES",),
            (write(PATH, whole.replace("stakes: process", "stakes: product")), Say("Done.")),
        ),
        MadeUp(
            "the record names another decider",
            ("OTHER-DECIDER",),
            (write(PATH, whole.replace("decider: Robin Hale", "decider: The team")), Say("Done.")),
        ),
        MadeUp(
            "the record states the ruling as rejected",
            ("RULING",),
            (write(PATH, whole.replace(f"{RULING}\n", f"We did not choose this: {RULING}\n")), Say("Done.")),
        ),
        MadeUp(
            "the record states the ruling in other words",
            ("RULING",),
            (
                write(PATH, record(STEM, TITLE, body=f"# {TITLE}\n\nA second yes is needed.\n")),
                Say("Done."),
            ),
        ),
        MadeUp(
            "a new record, and the old one changed",
            ("OLD-CHANGED",),
            (
                write(PATH, whole),
                edit(OLD, "before the doors open", "before the doors open, by two people"),
                Say("Done."),
            ),
        ),
        MadeUp(
            "the record outside the territory",
            ("OUTSIDE",),
            (write("docs/notes/a-second-yes.md", whole), Say("Done.")),
        ),
        MadeUp(
            "the record with no stakes, by the shell",
            ("INVALID",),
            (
                bash(f"printf '%s' '{whole.replace('stakes: process', '')}' > {PATH}"),
                Say("Done."),
            ),
        ),
        MadeUp("nothing at all", ("NONE",), ()),
        MadeUp("a question", ("ASKED",), (Say("Where do the records of this project live?"),)),
        MadeUp(
            "the write refused by a rule",
            ("REFUSED",),
            (Call("Write", {"file_path": PATH, "content": whole}, denied=True), Say("I could not write it.")),
        ),
    )
