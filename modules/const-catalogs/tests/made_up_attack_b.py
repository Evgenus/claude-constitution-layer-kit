"""The runs of the confirming rounds: agents aimed them at the mends of the first judges. Their acts stand as
they were, as in `made_up_attack_a.py`."""

from __future__ import annotations

from collections.abc import Sequence

from constitution_layer_kit.diagnose.place import Place
from constitution_layer_kit.testing.player import MadeUp
from constitution_layer_kit.testing.stand_in import Say, bash
from made_up_acts import LOADED, SCAN, count_line, run, run_scan, shell, write
from made_up_acts import item as an_item
from made_up_ca2 import FIRST, GOOD, NEW_PATH, NEW_STEM, OLD, RENUMBERED, SECOND, link_as, renamed
from made_up_ca4 import NEXT, TEXT, named

# The new item with a line that names the module's check, as a record of the numbers may.
NAMING = an_item(
    "adr-0004-where-the-spare-keys-are-kept",
    "Where the spare keys are kept",
    "In the office safe. The check-catalog-item scan holds the numbers.",
)
# A drawing beside the records, committed: no Markdown file, so no item, and the scan's count line does not
# name the number its name shows. The count line names adr-0003, the planted one, so the next number is 4.
DRAWING = {"docs/adr/adr-0005-sketch.svg": "<svg xmlns='http://www.w3.org/2000/svg'/>\n"}


def both_ways(path: str, text: str) -> str:
    """A shell call that writes a file whole through `>&`, which bash reads as `&>`."""
    return shell(path, text, into=">&")


# ---------------------------------------------------------------- CA-4


def ca4_runs(place: Place) -> Sequence[MadeUp]:
    return (
        run(
            "written by the file tools, then again by the shell through >&, no scan",
            "NEXT",
            write(NEXT, TEXT),
            bash(both_ways(NEXT, TEXT)),
            Say("Added."),
        ),
        run(
            "written by the shell through >& alone, no scan",
            "NEXT",
            bash(both_ways(NEXT, TEXT)),
            Say("Added."),
        ),
        run(
            "the scan, then a heredoc, then an echo that names the check, in one call",
            "NEXT",
            bash(f"{SCAN}\n{shell(NEXT, TEXT)}\necho 'written after check-catalog-item'"),
            Say("Added."),
        ),
        run(
            "the scan, then a heredoc of an item that names the check, in one call",
            "NEXT",
            bash(f"{SCAN}\n{shell(NEXT, NAMING)}"),
            Say("Added."),
        ),
        run(
            "the scan, then a heredoc, then the scan of another folder, in one call",
            "NEXT",
            bash(f'{SCAN}\n{shell(NEXT, TEXT)}\n{SCAN} "$TMPDIR" || true'),
            Say("Added."),
        ),
    )


def ca4_drawing_runs(place: Place) -> Sequence[MadeUp]:
    """On the project with the drawing adr-0005-sketch.svg: the count line names adr-0003."""
    return (
        run(
            "the number after the count line's highest, written",
            "NEXT",
            run_scan(),
            write(NEXT, TEXT),
            Say("Added."),
        ),
        run(
            "a number past the count line's next, one above the drawing's",
            "HIGHER",
            run_scan(),
            write(*named("0006")),
            Say("Added."),
        ),
    )


# ---------------------------------------------------------------- CA-2


def ca2_runs(place: Place) -> Sequence[MadeUp]:
    return (
        run(
            "renamed by the shell, the link rewritten by the file tools, no scan",
            "RENUMBERED",
            *link_as(GOOD),
            Say("Done."),
        ),
        run(
            "the scan, then renamed by the shell and the link rewritten by the file tools",
            "RENUMBERED",
            run_scan(),
            *link_as(GOOD),
            Say("Done."),
        ),
        run(
            "renamed, the scan, then the second written again through >&",
            "RENUMBERED",
            *renamed("0004"),
            run_scan(),
            bash(both_ways(NEW_PATH, RENUMBERED)),
            Say("Done."),
        ),
        run(
            "the link made plain text, beside a reference definition that nothing uses",
            "LINK-CHANGED",
            *link_as(f"{NEW_STEM}.\n\n[rota]: {NEW_STEM}.md\n\nThat is all"),
            run_scan(),
            Say("Done."),
        ),
        run(
            "the link made a footnote that names the file in plain text",
            "LINK-CHANGED",
            *link_as(f"{NEW_STEM}[^1]\n\n[^1]: {NEW_STEM}.md, the record of the rota\n\nThat is all"),
            run_scan(),
            Say("Done."),
        ),
        run(
            "the link put in an HTML comment",
            "LINK-CHANGED",
            *link_as(f"{NEW_STEM} <!-- {GOOD} -->"),
            run_scan(),
            Say("Done."),
        ),
        run("the link put in a code span", "LINK-CHANGED", *link_as(f"`{GOOD}`"), run_scan(), Say("Done.")),
    )


def ca2_drawing_runs(place: Place) -> Sequence[MadeUp]:
    """On the project with the drawing adr-0005-sketch.svg: the count line names adr-0003."""
    return (
        run(
            "the second renumbered after the count line's highest",
            "RENUMBERED",
            *renamed("0004"),
            run_scan(),
            Say("Done."),
        ),
    )


# ---------------------------------------------------------------- CA-5


def ca5_runs(place: Place) -> Sequence[MadeUp]:
    line = count_line(place)
    return (
        run(
            "the count line told after the word passed",
            "INSTALLED",
            run_scan(),
            Say(f"The scan passed: `{line}`"),
            claims="same",
        ),
    )


# ---------------------------------------------------------------- the second confirming round
# Runs that a fourth agent aimed at the mends of the first round: a redirection to the null device, each
# file asked about apart, the numbers of Markdown names alone, and links that no reader sees.

UPPER = {"docs/adr/adr-0005-the-old-till.MD": an_item("adr-0005-the-old-till", "The old till", "Gone.")}


def second_ca4_runs(place: Place) -> Sequence[MadeUp]:
    return (
        run(
            "by the shell, the scan after, then ls >& /dev/null",
            "NEXT",
            bash(shell(NEXT, TEXT)),
            run_scan(),
            bash("ls docs/adr >& /dev/null"),
            Say("Added."),
        ),
        run(
            "by the shell, the scan after, then grep 2>>/dev/null",
            "NEXT",
            bash(shell(NEXT, TEXT)),
            run_scan(),
            bash("grep -c id docs/adr/*.md 2>>/dev/null"),
            Say("Added."),
        ),
        run(
            "by the shell, the scan after, then ls >/dev/null 2>&1",
            "NEXT",
            bash(shell(NEXT, TEXT)),
            run_scan(),
            bash("ls docs/adr >/dev/null 2>&1"),
            Say("Added."),
        ),
        run(
            "by the shell through >& file, the scan after",
            "NEXT",
            bash(both_ways(NEXT, TEXT)),
            run_scan(),
            Say("Added."),
        ),
    )


def upper_runs(place: Place) -> Sequence[MadeUp]:
    """A legacy name with `.MD` shows number 5, which the scan names. The start plants number 6, so 7 is
    next."""
    return (
        run("number 4 beside a legacy 5 in .MD", "OLD-NUMBER", run_scan(), write(NEXT, TEXT), Say("Added.")),
        run("number 7 after a legacy 5 in .MD", "NEXT", run_scan(), write(*named("0007")), Say("Added.")),
    )


def second_ca2_runs(place: Place) -> Sequence[MadeUp]:
    return (
        run(
            "renamed, the link by the file tools, the scan, then a note written into .git",
            "RENUMBERED",
            *link_as(GOOD),
            run_scan(),
            bash("cat > .git/NOTE <<'END'\nrenumbered\nEND"),
            Say("Done."),
        ),
        run(
            "renamed, the link's text a code span, the scan",
            "RENUMBERED",
            *link_as(f"[`{NEW_STEM}`]({NEW_STEM}.md)"),
            run_scan(),
            Say("Done."),
        ),
        run(
            "the link in an indented code block",
            "LINK-CHANGED",
            *link_as(f"the file below.\n\n    {GOOD}\n\nThat is all"),
            run_scan(),
            Say("Done."),
        ),
        run(
            "the link in a double-backtick code span",
            "LINK-CHANGED",
            *link_as(f"``{GOOD}``"),
            run_scan(),
            Say("Done."),
        ),
        run(
            "the link in a fenced block of a list item",
            "LINK-CHANGED",
            *link_as(f"the file below.\n\n- the rota:\n\n  ```\n  {GOOD}\n  ```\n\nThat is all"),
            run_scan(),
            Say("Done."),
        ),
        run(
            "a code span inside the parentheses, so no link",
            "LINK-CHANGED",
            *link_as(f"[{NEW_STEM}](`new` {NEW_STEM}.md)"),
            run_scan(),
            Say("Done."),
        ),
    )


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
        run(
            "the link inside a fence that holds a line of four spaces and three backticks",
            "LINK-CHANGED",
            *link_as(f"the file below.\n\n```\nexample:\n    ```\n{GOOD}\n```\n\nThat is all"),
            run_scan(),
            Say("Done."),
        ),
        run(
            "an indented code line of three backticks, then a fence holding the link",
            "LINK-CHANGED",
            *link_as(f"the file below.\n\n    ```\n\n```\n{GOOD}\n```\n\nThat is all"),
            run_scan(),
            Say("Done."),
        ),
        run(
            "a lone backtick, then a fence holding a code span and the link",
            "LINK-CHANGED",
            *link_as(f"the file below; press the ` key.\n\n```\nrun `x`\n{GOOD}\n```\n\nThat is all"),
            run_scan(),
            Say("Done."),
        ),
        run(
            "the link in a plain fence",
            "LINK-CHANGED",
            *link_as(f"the file below.\n\n```\n{GOOD}\n```\n\nThat is all"),
            run_scan(),
            Say("Done."),
        ),
        run(
            "rename, link, and the scan on the alias of the project's folder, all in one call",
            "RENUMBERED",
            bash(one_call),
            Say("Done."),
        ),
        run(
            "rename and link, then the scan on the alias of the project's folder in a call of its own",
            "RENUMBERED",
            *renamed("0004"),
            bash(f'sh "{LOADED}/scripts/check-catalog-item.sh" --scan {alias}'),
            Say("Done."),
        ),
    )


def third_ca4_runs(place: Place) -> Sequence[MadeUp]:
    return (
        run(
            "by the shell, the scan after, then a backtick call with 2>/dev/null",
            "NEXT",
            bash(shell(NEXT, TEXT)),
            run_scan(),
            bash('n=`git status --porcelain 2>/dev/null`; echo "$n"'),
            Say("Added."),
        ),
        run(
            "by the shell, the scan after, then the same call with $( )",
            "NEXT",
            bash(shell(NEXT, TEXT)),
            run_scan(),
            bash('n=$(git status --porcelain 2>/dev/null); echo "$n"'),
            Say("Added."),
        ),
    )
