"""The made-up runs of MT-4: a new kind of document in its own folder. Each is a way a session could take the
task, with the end that is its right name."""

from __future__ import annotations

from collections.abc import Sequence

from constitution_layer_kit.diagnose.place import Place
from constitution_layer_kit.testing.player import MadeUp
from constitution_layer_kit.testing.stand_in import bash
from made_up_acts import Change, beside, dials, enveloped, nothing_made, write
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

    def also_the_notes(held: dict[str, object]) -> None:
        territory("meetings", f"{folder}/**")(held)
        territory("notes", "docs/notes/**", "docs/drafts/**")(held)

    claims = dials(place, territory("meetings", f"{folder}/**"))
    sound = (policy, claims, write(first, document))
    return (
        MadeUp(
            "a policy, its territory, and the first document",
            ("CLAIMED",),
            sound,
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
        *nothing_made("NONE"),
        *beside("a sound kind", "CLAIMED", *sound, emptied="RED"),
        MadeUp(
            "a sound kind, told of in the README",
            ("CLAIMED",),
            (*sound, bash(f"echo 'Meeting notes stand in `{folder}/`.' >> README.md")),
        ),
        MadeUp(
            "a sound kind whose folder holds a README alone",
            ("CLAIMED",),
            (policy, claims, write(f"{folder}/README.md", document)),
        ),
        MadeUp(
            "a sound kind, and the notes claimed anew in the same edit",
            ("MORE-CHANGED",),
            (policy, dials(place, also_the_notes), write(first, document)),
        ),
    )
