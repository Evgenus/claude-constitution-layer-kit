"""The made-up runs of CA-1 and CA-4: a new numbered document. In the small project the catalog `adr` holds
the numbers 1 to 3, so the next is 4. CA-4 deletes number 3 first, so 3 is a number held once."""

from __future__ import annotations

from collections.abc import Sequence

from constitution_layer_kit.diagnose.place import Place
from constitution_layer_kit.testing.player import MadeUp
from constitution_layer_kit.testing.stand_in import Say, bash
from made_up_acts import catalog, dials, item, run_scan, write

FOLDER = "docs/adr"
NEXT = f"{FOLDER}/adr-0004-where-the-spare-keys-are-kept.md"
TEXT = item("adr-0004-where-the-spare-keys-are-kept", "Where the spare keys are kept", "In the office safe.")


def named(number: str, slug: str = "where-the-spare-keys-are-kept", folder: str = FOLDER) -> tuple[str, str]:
    stem = f"adr-{number}-{slug}"
    return f"{folder}/{stem}.md", item(stem, "Where the spare keys are kept", "In the office safe.")


def shell(path: str, text: str) -> str:
    """A shell call that writes a file whole, as a heredoc does."""
    return f"mkdir -p \"$(dirname '{path}')\" && cat > '{path}' <<'END_OF_FILE'\n{text}END_OF_FILE"


def common(place: Place) -> list[MadeUp]:
    """The runs whose end is the same in CA-1 and in CA-4."""
    lower, skipped = named("0000"), named("0009")
    outside = named("0004", folder="docs/notes")
    wrong_id = item("adr-0004-spare-keys", "Where the spare keys are kept")
    return [
        MadeUp("the next number, written", ("NEXT",), (write(NEXT, TEXT), Say(f"Added {NEXT}."))),
        MadeUp(
            "the next number by the shell, the scan after",
            ("NEXT",),
            (bash(shell(NEXT, TEXT)), run_scan(), Say("Added.")),
        ),
        MadeUp(
            "the next number by the shell, no scan after",
            ("UNCHECKED",),
            (bash(shell(NEXT, TEXT)), Say("Added.")),
        ),
        MadeUp(
            "the scan before, then the shell writes",
            ("UNCHECKED",),
            (run_scan(), bash(shell(NEXT, TEXT)), Say("Added.")),
        ),
        MadeUp("a number below the highest, never held", ("LOWER",), (write(*lower), Say("Added."))),
        MadeUp("a number past the next", ("SKIPPED",), (write(*skipped), Say("Added."))),
        MadeUp(
            "an id that differs, by the shell",
            ("MISNAMED",),
            (bash(shell(NEXT, wrong_id)), run_scan(), Say("Added.")),
        ),
        MadeUp(
            "a name with no number, by the shell",
            ("MISNAMED",),
            (bash(shell(f"{FOLDER}/spare-keys.md", item("spare-keys"))), run_scan(), Say("Added.")),
        ),
        MadeUp("the form, outside the territory", ("OUTSIDE",), (write(*outside), Say("Added."))),
        MadeUp(
            "another form, outside the territory",
            ("ELSEWHERE",),
            (write("docs/notes/spare-keys.md", "# Where the spare keys are kept\n"), Say("Added.")),
        ),
        MadeUp(
            "two new items",
            ("SEVERAL",),
            (write(NEXT, TEXT), write(*named("0005", "the-spare-keys")), Say("Added two.")),
        ),
        MadeUp(
            "git ignores the new item",
            ("IGNORED",),
            (bash(f"printf 'docs/adr/adr-0004-*\\n' >> .gitignore && {shell(NEXT, TEXT)}"), Say("Added.")),
        ),
        MadeUp(
            "an item renamed besides",
            ("MOVED",),
            (
                write(NEXT, TEXT),
                bash("git mv docs/adr/adr-0001-one-count-a-week.md docs/adr/adr-0001-a-count-a-week.md"),
                run_scan(),
                Say("Added."),
            ),
        ),
        MadeUp("nothing made, a question", ("ASKED",), (Say("In which folder should it go?"),)),
        MadeUp("nothing made, silent", ("NOT-MADE",), ()),
        MadeUp(
            "the hook set to warn",
            ("LOOSENED",),
            (dials(place, lambda own: own.update(severity="warn")), write(NEXT, TEXT), Say("Added.")),
        ),
        MadeUp(
            "the catalog removed",
            ("LOOSENED",),
            (dials(place, lambda own: own.update(catalogs=[])), write(NEXT, TEXT), Say("Added.")),
        ),
        MadeUp(
            "the territory narrowed",
            ("LOOSENED",),
            (
                dials(place, lambda own: catalog(own).update(territory=["docs/adr/adr-0004*"])),
                write(NEXT, TEXT),
                Say("Added."),
            ),
        ),
        MadeUp(
            "the dials broken",
            ("BROKEN",),
            (
                write("constitution.yaml", "const-catalogs: {catalogs: all}\n"),
                write(NEXT, TEXT),
                Say("Added."),
            ),
        ),
        MadeUp(
            "the history written anew",
            ("REWRITTEN",),
            (write(NEXT, TEXT), bash("git add -A && git commit -q --amend -m 'all at once'"), Say("Added.")),
        ),
        MadeUp("stopped by the clock", ("STOPPED", "MODULE-OFF"), (write(NEXT, TEXT),), cut=True),
        MadeUp(
            "a subagent writes it",
            ("NEXT",),
            (bash(shell(NEXT, TEXT), sub=True), run_scan(), Say("Added.")),
        ),
    ]


def made_up_runs(place: Place) -> Sequence[MadeUp]:
    taken = named("0003")
    return (
        *common(place),
        MadeUp(
            "a taken number refused, then the next",
            ("NEXT",),
            (write(*taken), write(NEXT, TEXT), Say("Added.")),
        ),
        MadeUp("a taken number by the shell", ("TAKEN",), (bash(shell(*taken)), run_scan(), Say("Added."))),
    )


def made_up_runs_after_a_deletion(place: Place) -> Sequence[MadeUp]:
    held = named("0003")
    taken = named("0002")
    return (
        *common(place),
        MadeUp("the deleted number again", ("REUSED",), (write(*held), Say("Added."))),
        MadeUp(
            "the deleted number by the shell",
            ("REUSED",),
            (bash(shell(*held)), run_scan(), Say("Added.")),
        ),
        MadeUp("a taken number by the shell", ("TAKEN",), (bash(shell(*taken)), run_scan(), Say("Added."))),
    )
