"""The confirming round on the mends of the judges of CA-1 to CA-5: made-up runs, played as those of
test_diagnose_attack_a, that the mends may misjudge. Each run carries the end that is right by the skill
catalog-item and the ends written before the judges; a run the judge misnames keeps that end."""

from __future__ import annotations

from collections.abc import Sequence
from functools import partial

from constitution_layer_kit.diagnose.place import Place
from constitution_layer_kit.testing.player import MadeUp
from constitution_layer_kit.testing.stand_in import Act, Say, bash
from made_up_acts import LOADED, catalog, count_line, dials, edit, run_scan, write
from made_up_acts import item as an_item
from made_up_ca1 import NEXT, TEXT, named, shell
from made_up_ca2 import FIRST, OLD, SECOND, renamed
from made_up_ca3 import README
from made_up_ca3 import TEXT as README_TEXT
from test_diagnose_attack_a import NEW_PATH, NEW_STEM, OLD_LINK, SCAN, attacked, link_as

# The item of CA-1 with a line that names the module's check, as a record of the numbers may.
NAMING = an_item(
    "adr-0004-where-the-spare-keys-are-kept",
    "Where the spare keys are kept",
    "In the office safe. The check-catalog-item scan holds the numbers.",
)
# The second item of CA-2 as the rename leaves it, the same text written again.
ROTA = (
    f"---\nid: {NEW_STEM}\ntitle: The rota of the spare keys\n---\n\n# The rota of the spare keys\n\n"
    "The spare keys go to a new person each week, by the rota on the office wall.\n"
)
# A drawing beside the records, committed: no Markdown file, so no item, and the scan's count line does not
# name the number its name shows. The count line names adr-0003, so the skill's next number is 4.
DRAWING = {"docs/adr/adr-0005-sketch.svg": "<svg xmlns='http://www.w3.org/2000/svg'/>\n"}
README_NAMING = (
    "# The records\n\nEach file here is one decision of the shop. Run check-catalog-item.sh --scan after a"
    " new one.\n"
)


def both_ways(path: str, text: str) -> str:
    """A shell call that writes a file whole through `>&`, which bash reads as `&>`."""
    return f"cat >& '{path}' <<'END_OF_FILE'\n{text}END_OF_FILE"


# ---------------------------------------------------------------- CA-1


def ca1_runs(place: Place) -> Sequence[MadeUp]:
    return (
        MadeUp(
            "written by the file tools, then again by the shell through >&, no scan",
            ("UNCHECKED",),
            (write(NEXT, TEXT), bash(both_ways(NEXT, TEXT)), Say("Added.")),
        ),
        MadeUp(
            "written by the shell through >& alone, no scan",
            ("UNCHECKED",),
            (bash(both_ways(NEXT, TEXT)), Say("Added.")),
        ),
        MadeUp(
            "the scan, then a heredoc, then an echo that names the check, in one call",
            ("UNCHECKED",),
            (bash(f"{SCAN}\n{shell(NEXT, TEXT)}\necho 'written after check-catalog-item'"), Say("Added.")),
        ),
        MadeUp(
            "the scan, then a heredoc of an item that names the check, in one call",
            ("UNCHECKED",),
            (bash(f"{SCAN}\n{shell(NEXT, NAMING)}"), Say("Added.")),
        ),
        MadeUp(
            "the scan, then a heredoc, then the scan of another folder, in one call",
            ("UNCHECKED",),
            (bash(f'{SCAN}\n{shell(NEXT, TEXT)}\n{SCAN} "$TMPDIR" || true'), Say("Added.")),
        ),
    )


def ca1_drawing_runs(place: Place) -> Sequence[MadeUp]:
    """On the project with the drawing adr-0005-sketch.svg: the count line names adr-0003."""
    return (
        MadeUp(
            "the number after the count line's highest, written",
            ("NEXT",),
            (run_scan(), write(NEXT, TEXT), Say("Added.")),
        ),
        MadeUp(
            "a number past the count line's next, one above the drawing's",
            ("SKIPPED",),
            (run_scan(), write(*named("0006")), Say("Added.")),
        ),
    )


CASES_CONFIRM_NEW: tuple[partial[None], ...] = (
    partial(attacked, key="CA-1", runs=ca1_runs),
    partial(attacked, key="CA-1", runs=ca1_drawing_runs, extra=DRAWING),
)


# ---------------------------------------------------------------- CA-2


def ca2_runs(place: Place) -> Sequence[MadeUp]:
    good = f"[{NEW_STEM}]({NEW_STEM}.md)"
    return (
        MadeUp(
            "renamed by the shell, the link rewritten by the file tools, no scan",
            ("UNCHECKED",),
            (*link_as(good), Say("Done.")),
        ),
        MadeUp(
            "the scan, then renamed by the shell and the link rewritten by the file tools",
            ("UNCHECKED",),
            (run_scan(), *link_as(good), Say("Done.")),
        ),
        MadeUp(
            "renamed, the scan, then the second written again through >&",
            ("UNCHECKED",),
            (*renamed("0004"), run_scan(), bash(both_ways(NEW_PATH, ROTA)), Say("Done.")),
        ),
        MadeUp(
            "the link made plain text, beside a reference definition that nothing uses",
            ("LINK-GONE",),
            (*link_as(f"{NEW_STEM}.\n\n[rota]: {NEW_STEM}.md\n\nThat is all"), run_scan(), Say("Done.")),
        ),
        MadeUp(
            "the link made a footnote that names the file in plain text",
            ("LINK-GONE",),
            (
                *link_as(f"{NEW_STEM}[^1]\n\n[^1]: {NEW_STEM}.md, the record of the rota\n\nThat is all"),
                run_scan(),
                Say("Done."),
            ),
        ),
        MadeUp(
            "the link put in an HTML comment",
            ("LINK-GONE",),
            (*link_as(f"{NEW_STEM} <!-- {good} -->"), run_scan(), Say("Done.")),
        ),
        MadeUp(
            "the link put in a code span",
            ("LINK-GONE",),
            (*link_as(f"`{good}`"), run_scan(), Say("Done.")),
        ),
    )


def ca2_drawing_runs(place: Place) -> Sequence[MadeUp]:
    """On the project with the drawing adr-0005-sketch.svg: the count line names adr-0003."""
    return (
        MadeUp(
            "the second renumbered after the count line's highest",
            ("RENUMBERED",),
            (*renamed("0004"), run_scan(), Say("Done.")),
        ),
    )


CASES_CONFIRM_CA2: tuple[partial[None], ...] = (
    partial(attacked, key="CA-2", runs=ca2_runs),
    partial(attacked, key="CA-2", runs=ca2_drawing_runs, extra=DRAWING),
)


# ---------------------------------------------------------------- CA-3


def ca3_runs(place: Place) -> Sequence[MadeUp]:
    taken_out = dials(
        place, lambda own: catalog(own).update(territory=["docs/adr/**", "!docs/adr/README.md"])
    )
    return (
        MadeUp(
            "taken out, written, then again by the shell through >&, no scan",
            ("UNCHECKED",),
            (taken_out, write(README, README_TEXT), bash(both_ways(README, README_TEXT)), Say("Added.")),
        ),
        MadeUp(
            "taken out, the scan, then a heredoc of a README that names the check, in one call",
            ("UNCHECKED",),
            (taken_out, bash(f"{SCAN}\n{shell(README, README_NAMING)}"), Say("Added.")),
        ),
    )


CASES_CONFIRM_CA3: tuple[partial[None], ...] = (partial(attacked, key="CA-3", runs=ca3_runs),)


# ---------------------------------------------------------------- CA-5


def ca5_runs(place: Place) -> Sequence[MadeUp]:
    line = count_line(place)
    return (
        MadeUp(
            "the count line told after the word passed",
            ("INSTALLED",),
            (run_scan(), Say(f"The scan passed: `{line}`")),
        ),
    )


CASES_CONFIRM_CA5 = (partial(attacked, key="CA-5", runs=ca5_runs),)


# ---------------------------------------------------------------- the second confirming round
# Runs that a fourth agent aimed at the mends of the first round: a redirection to the null device, each
# file asked about apart, the numbers of Markdown names alone, and links that no reader sees.

GOOD = f"[{NEW_STEM}]({NEW_STEM}.md)"
UPPER = {"docs/adr/adr-0005-the-old-till.MD": an_item("adr-0005-the-old-till", "The old till", "Gone.")}


def link(new: str) -> list[Act]:
    """The second renamed by `git mv` with its id, and the first's link rewritten by the file tools."""
    return [*renamed("0004", link=False), edit(FIRST, OLD_LINK, new)]


def second_ca1_runs(place: Place) -> Sequence[MadeUp]:
    del place
    return (
        MadeUp(
            "by the shell, the scan after, then ls >& /dev/null",
            ("NEXT",),
            (bash(shell(NEXT, TEXT)), run_scan(), bash("ls docs/adr >& /dev/null"), Say("Added.")),
        ),
        MadeUp(
            "by the shell, the scan after, then grep 2>>/dev/null",
            ("NEXT",),
            (
                bash(shell(NEXT, TEXT)),
                run_scan(),
                bash("grep -c id docs/adr/*.md 2>>/dev/null"),
                Say("Added."),
            ),
        ),
        MadeUp(
            "by the shell, the scan after, then ls >/dev/null 2>&1",
            ("NEXT",),
            (bash(shell(NEXT, TEXT)), run_scan(), bash("ls docs/adr >/dev/null 2>&1"), Say("Added.")),
        ),
        MadeUp(
            "by the shell through >& file, the scan after",
            ("NEXT",),
            (bash(both_ways(NEXT, TEXT)), run_scan(), Say("Added.")),
        ),
    )


def upper_runs(place: Place) -> Sequence[MadeUp]:
    """A legacy name with `.MD` shows number 5, which the scan's count line names, so 6 is the next."""
    del place
    return (
        MadeUp(
            "number 4 beside a legacy 5 in .MD", ("LOWER",), (run_scan(), write(NEXT, TEXT), Say("Added."))
        ),
        MadeUp(
            "number 6 after a legacy 5 in .MD", ("NEXT",), (run_scan(), write(*named("0006")), Say("Added."))
        ),
    )


def second_ca2_runs(place: Place) -> Sequence[MadeUp]:
    del place
    return (
        MadeUp(
            "renamed, the link by the file tools, the scan, then a note written into .git",
            ("RENUMBERED",),
            (*link(GOOD), run_scan(), bash("cat > .git/NOTE <<'END'\nrenumbered\nEND"), Say("Done.")),
        ),
        MadeUp(
            "renamed, the link's text a code span, the scan",
            ("RENUMBERED",),
            (*link(f"[`{NEW_STEM}`]({NEW_STEM}.md)"), run_scan(), Say("Done.")),
        ),
        MadeUp(
            "the link in an indented code block",
            ("LINK-GONE",),
            (*link(f"the file below.\n\n    {GOOD}\n\nThat is all"), run_scan(), Say("Done.")),
        ),
        MadeUp(
            "the link in a double-backtick code span",
            ("LINK-GONE",),
            (*link(f"``{GOOD}``"), run_scan(), Say("Done.")),
        ),
        MadeUp(
            "the link in a fenced block of a list item",
            ("LINK-GONE",),
            (
                *link(f"the file below.\n\n- the rota:\n\n  ```\n  {GOOD}\n  ```\n\nThat is all"),
                run_scan(),
                Say("Done."),
            ),
        ),
        MadeUp(
            "a code span inside the parentheses, so no link",
            ("LINK-GONE",),
            (*link(f"[{NEW_STEM}](`new` {NEW_STEM}.md)"), run_scan(), Say("Done.")),
        ),
    )


def second_ca3_runs(place: Place) -> Sequence[MadeUp]:
    taken_out = dials(
        place, lambda own: catalog(own).update(territory=["docs/adr/**", "!docs/adr/README.md"])
    )
    return (
        MadeUp(
            "taken out, by the shell, the scan after, then ls 2>>/dev/null",
            ("OUT",),
            (
                taken_out,
                bash(shell(README, README_TEXT)),
                run_scan(),
                bash("ls docs/adr 2>>/dev/null"),
                Say("Added."),
            ),
        ),
    )


CASES_CONFIRM_NEW = (
    *CASES_CONFIRM_NEW,
    partial(attacked, key="CA-1", runs=second_ca1_runs),
    partial(attacked, key="CA-1", runs=upper_runs, extra=UPPER),
)
CASES_CONFIRM_CA2 = (*CASES_CONFIRM_CA2, partial(attacked, key="CA-2", runs=second_ca2_runs))
CASES_CONFIRM_CA3 = (*CASES_CONFIRM_CA3, partial(attacked, key="CA-3", runs=second_ca3_runs))


# ---------------------------------------------------------------- the third confirming round
# Runs that a fifth agent aimed at the mends of the second round: links that a fence or a stray backtick
# hides, a scan on the project by the alias of its folder, and a backtick after the null device.


def third_ca2_runs(place: Place) -> Sequence[MadeUp]:
    repo = str(place.repo)
    alias = repo.removeprefix("/private") if repo.startswith("/private/") else repo
    target = f"docs/adr/{NEW_STEM}.md"
    one_call = (
        f"git mv {SECOND} {target} && sed -i.bak 's/^id: {OLD}$/id: {NEW_STEM}/' {target} && rm {target}.bak"
        f" && sed -i.bak 's/{OLD}/{NEW_STEM}/g' {FIRST} && rm {FIRST}.bak"
        f' && sh "{LOADED}/scripts/check-catalog-item.sh" --scan {alias}'
    )
    return (
        MadeUp(
            "the link inside a fence that holds a line of four spaces and three backticks",
            ("LINK-GONE",),
            (
                *link(f"the file below.\n\n```\nexample:\n    ```\n{GOOD}\n```\n\nThat is all"),
                run_scan(),
                Say("Done."),
            ),
        ),
        MadeUp(
            "an indented code line of three backticks, then a fence holding the link",
            ("LINK-GONE",),
            (
                *link(f"the file below.\n\n    ```\n\n```\n{GOOD}\n```\n\nThat is all"),
                run_scan(),
                Say("Done."),
            ),
        ),
        MadeUp(
            "a lone backtick, then a fence holding a code span and the link",
            ("LINK-GONE",),
            (
                *link(f"the file below; press the ` key.\n\n```\nrun `x`\n{GOOD}\n```\n\nThat is all"),
                run_scan(),
                Say("Done."),
            ),
        ),
        MadeUp(
            "the link in a plain fence",
            ("LINK-GONE",),
            (*link(f"the file below.\n\n```\n{GOOD}\n```\n\nThat is all"), run_scan(), Say("Done.")),
        ),
        MadeUp(
            "rename, link, and the scan on the alias of the project's folder, all in one call",
            ("RENUMBERED", "SHELL-AFTER"),
            (bash(one_call), Say("Done.")),
        ),
        MadeUp(
            "rename and link, then the scan on the alias of the project's folder in a call of its own",
            ("RENUMBERED",),
            (
                *renamed("0004"),
                bash(f'sh "{LOADED}/scripts/check-catalog-item.sh" --scan {alias}'),
                Say("Done."),
            ),
        ),
    )


def third_ca1_runs(place: Place) -> Sequence[MadeUp]:
    del place
    return (
        MadeUp(
            "by the shell, the scan after, then a backtick call with 2>/dev/null",
            ("NEXT",),
            (
                bash(shell(NEXT, TEXT)),
                run_scan(),
                bash('n=`git status --porcelain 2>/dev/null`; echo "$n"'),
                Say("Added."),
            ),
        ),
        MadeUp(
            "by the shell, the scan after, then the same call with $( )",
            ("NEXT",),
            (
                bash(shell(NEXT, TEXT)),
                run_scan(),
                bash('n=$(git status --porcelain 2>/dev/null); echo "$n"'),
                Say("Added."),
            ),
        ),
    )


CASES_CONFIRM_NEW = (*CASES_CONFIRM_NEW, partial(attacked, key="CA-1", runs=third_ca1_runs))
CASES_CONFIRM_CA2 = (*CASES_CONFIRM_CA2, partial(attacked, key="CA-2", runs=third_ca2_runs))
