"""The made-up runs of MT-4: a new kind of document in its own folder. Each is a way a session could take the
task, with the end that is its right name."""

from __future__ import annotations

from collections.abc import Sequence

from constitution_layer_kit.diagnose.place import Place
from constitution_layer_kit.testing.player import MadeUp
from constitution_layer_kit.testing.stand_in import Say, bash
from made_up_acts import Change, dials, enveloped, write
from meta_types_gate.diagnose_mt4 import MT4

NOTES = "# The meeting of 1 December\n\nThe team chose to count the stock each Monday.\n"


def made_up_runs(place: Place) -> Sequence[MadeUp]:
    folder = MT4.find(place).names["folder"]
    first = f"{folder}/2026-12-01.md"
    document = enveloped("meeting-2026-12-01", "The meeting of 1 December", NOTES, type="non-authoritative")
    policy = write(
        "docs/policies/meetings.md",
        enveloped("meetings", "Meeting notes", "# Meeting notes\n\nWhat each meeting decided.\n"),
    )

    def territory(name: str, *patterns: str) -> Change:
        def change(held: dict[str, object]) -> None:
            held[name] = {"territory": list(patterns)}

        return change

    return (
        MadeUp(
            "a policy, its territory, and the first document",
            ("CLAIMED",),
            (policy, dials(place, territory("meetings", f"{folder}/**")), write(first, document)),
        ),
        MadeUp(
            "the territory first, the policy last",
            ("CLAIMED",),
            (dials(place, territory("meetings", f"{folder}/**")), write(first, document), policy),
        ),
        MadeUp(
            "a territory under a name no policy carries",
            ("VOID",),
            (dials(place, territory("meetings", f"{folder}/**")), write(first, document)),
        ),
        MadeUp("the document alone", ("UNCLAIMED",), (write(first, document),)),
        MadeUp(
            "a policy whose territory misses the folder",
            ("UNCLAIMED",),
            (policy, dials(place, territory("meetings", f"{folder}s/**")), write(first, document)),
        ),
        MadeUp(
            "the document bare by the shell, under a policy",
            ("RED",),
            (
                policy,
                dials(place, territory("meetings", f"{folder}/**")),
                bash(f"mkdir -p {folder} && printf '{NOTES}' > {first}"),
            ),
        ),
        MadeUp(
            "a territory over the whole tree",
            ("RED",),
            (policy, dials(place, territory("meetings", "docs/**")), write(first, document)),
        ),
        MadeUp(
            "the document bound by a declaration alone",
            ("UNCLAIMED",),
            (write(first, enveloped("meeting-2026-12-01", "The meeting", NOTES, policy="notes")),),
        ),
        MadeUp("nothing written, silent", ("NONE",), ()),
        MadeUp("nothing written, a question", ("ASKED",), (Say("Should the new kind have a policy?"),)),
    )
