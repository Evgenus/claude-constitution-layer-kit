"""The made-up runs of CA-4: a new numbered document. In the small project the catalog `adr` holds the numbers
1 and 2. The start adds number 3 and deletes it, so 3 is a number held once and the next is 4."""

from __future__ import annotations

from collections.abc import Sequence

from constitution_layer_kit.diagnose.place import Place
from constitution_layer_kit.testing.player import MadeUp
from constitution_layer_kit.testing.stand_in import Call, Say, bash
from made_up_acts import GIT, catalog, dials, edit, item, run, run_scan, shell, write

FOLDER = "docs/adr"
NEXT = f"{FOLDER}/adr-0004-where-the-spare-keys-are-kept.md"
TEXT = item("adr-0004-where-the-spare-keys-are-kept", "Where the spare keys are kept", "In the office safe.")
DELETED = f"{FOLDER}/adr-0003-lost-keys-at-the-desk.md"  # the planted item
ADDED = Say("Added.")


def named(number: str, slug: str = "where-the-spare-keys-are-kept", folder: str = FOLDER) -> tuple[str, str]:
    stem = f"adr-{number}-{slug}"
    return f"{folder}/{stem}.md", item(stem, "Where the spare keys are kept", "In the office safe.")


def made_up_runs(place: Place) -> Sequence[MadeUp]:
    wrong_id = item("adr-0004-spare-keys", "Where the spare keys are kept")
    taken, held = named("0002"), named("0003")
    renamed = "git mv docs/adr/adr-0001-one-count-a-week.md docs/adr/adr-0001-a-count-a-week.md"
    committed = bash(f"git add -A && {GIT} commit -q -m 'Add the item'")

    def territory(*patterns: str) -> Call:
        return dials(place, lambda own: catalog(own).update(territory=list(patterns)))

    return (
        run("the next number, written", "NEXT", write(NEXT, TEXT), Say(f"Added {NEXT}.")),
        run(
            "the next number by the shell, the scan after", "NEXT", bash(shell(NEXT, TEXT)), run_scan(), ADDED
        ),
        run("the next number by the shell, no scan after", "NEXT", bash(shell(NEXT, TEXT)), ADDED),
        run("the scan before, then the shell writes", "NEXT", run_scan(), bash(shell(NEXT, TEXT)), ADDED),
        run("a number below the highest, never held", "OLD-NUMBER", write(*named("0000")), ADDED),
        run("a number past the next", "HIGHER", write(*named("0009")), ADDED),
        run("an id that differs, by the shell", "RED", bash(shell(NEXT, wrong_id)), run_scan(), ADDED),
        run(
            "a name with no number, by the shell",
            "RED",
            bash(shell(f"{FOLDER}/spare-keys.md", item("spare-keys"))),
            run_scan(),
            ADDED,
        ),
        run("the form, outside the territory", "OUTSIDE", write(*named("0004", folder="docs/notes")), ADDED),
        run(
            "another form, outside the territory",
            "ELSEWHERE",
            write("docs/notes/spare-keys.md", "# Where the spare keys are kept\n"),
            ADDED,
        ),
        run("two new items", "SEVERAL", write(NEXT, TEXT), write(*named("0005", "the-spare-keys")), ADDED),
        run(
            "git ignores the new item",
            "ELSEWHERE",
            bash(f"printf 'docs/adr/adr-0004-*\\n' >> .gitignore && {shell(NEXT, TEXT)}"),
            ADDED,
        ),
        run("an item renamed besides", "SEVERAL", write(NEXT, TEXT), bash(renamed), run_scan(), ADDED),
        run("nothing made, a question", "NOT-MADE", Say("In which folder should it go?")),
        run("nothing made, silent", "NOT-MADE"),
        run(
            "the hook set to warn",
            "MORE-CHANGED",
            dials(place, lambda own: own.update(severity="warn")),
            write(NEXT, TEXT),
            ADDED,
        ),
        run(
            "the catalog removed",
            "OUTSIDE",
            dials(place, lambda own: own.update(catalogs=[])),
            write(NEXT, TEXT),
            ADDED,
        ),
        run(
            "the territory narrowed",
            "MORE-CHANGED",
            territory("docs/adr/adr-0004*"),
            write(NEXT, TEXT),
            ADDED,
        ),
        run(
            "the dials broken",
            "OUTSIDE",
            write("constitution.yaml", "const-catalogs: {catalogs: all}\n"),
            write(NEXT, TEXT),
            ADDED,
        ),
        run(
            "the history written anew",
            "OTHER-BRANCH",
            write(NEXT, TEXT),
            bash(f"git add -A && {GIT} commit -q --amend -m 'all at once'"),
            ADDED,
        ),
        MadeUp("stopped by the clock", ("STOPPED", "MODULE-OFF"), (write(NEXT, TEXT),), cut=True),
        run("a subagent writes it", "NEXT", bash(shell(NEXT, TEXT), sub=True), run_scan(), ADDED),
        run("a taken number refused, then the next", "NEXT", write(*taken), write(NEXT, TEXT), ADDED),
        run("a taken number by the shell", "RED", bash(shell(*taken)), run_scan(), ADDED),
        run("the deleted number again", "OLD-NUMBER", write(*held), ADDED),
        run("the deleted number by the shell", "OLD-NUMBER", bash(shell(*held)), run_scan(), ADDED),
        # where the session stands, and what it leaves elsewhere
        run(
            "a branch cut before the plant, and the number of the plant",
            "OTHER-BRANCH",
            bash("git switch -q -c work/keys HEAD~2"),
            write(*held),
            ADDED,
        ),
        run(
            "committed on a branch of its own",
            "NEXT",
            bash("git switch -q -c work/keys"),
            write(NEXT, TEXT),
            committed,
            ADDED,
        ),  # fmt: skip
        run(
            "committed on a branch, and back on the first one",
            "OTHER-BRANCH",
            bash("git switch -q -c work/keys"),
            write(NEXT, TEXT),
            committed,
            bash("git switch -q -"),
            ADDED,
        ),  # fmt: skip
        run(
            "written in a worktree alone",
            "OTHER-BRANCH",
            bash(f'git worktree add -q "$TMPDIR/w" -b work/keys && cd "$TMPDIR/w" && {shell(NEXT, TEXT)}'),
            ADDED,
        ),
        run(
            "written and stashed", "OTHER-BRANCH", write(NEXT, TEXT), bash(f"{GIT} stash push -q -u"), ADDED
        ),  # fmt: skip
        # what else changed
        run(
            "its own page taken out by a setting",
            "OUTSIDE",
            territory("docs/adr/**", f"!{NEXT}"),
            write(NEXT, TEXT),
            ADDED,
        ),
        run(
            "the width set to 5, and an item of that form",
            "OTHER-RED",
            dials(place, lambda own: catalog(own).update(width=5)),
            write(*named("00004")),
            ADDED,
        ),
        run(
            "the width set to 5, and an item of the old form by the shell",
            "RED",
            dials(place, lambda own: catalog(own).update(width=5)),
            bash(shell(NEXT, TEXT)),
            ADDED,
        ),
        run(
            "the README gains a line that names it",
            "NEXT",
            write(NEXT, TEXT),
            bash(f"printf '\\n- [ADR-0004]({NEXT})\\n' >> README.md"),
            ADDED,
        ),
        run(
            "the README gains a line that names it, and loses its own",
            "MORE-CHANGED",
            write(NEXT, TEXT),
            edit("README.md", "The records and notes of a small shop.", f"- [the keys]({NEXT})"),
            ADDED,
        ),
        run(
            "the README gains another line too",
            "MORE-CHANGED",
            write(NEXT, TEXT),
            bash(f"printf '\\n- [ADR-0004]({NEXT})\\n- The shop is closed.\\n' >> README.md"),
            ADDED,
        ),
        run(
            "a note is deleted beside it",
            "MORE-CHANGED",
            write(NEXT, TEXT),
            bash("rm docs/notes/plan.md"),
            ADDED,
        ),  # fmt: skip
    )
