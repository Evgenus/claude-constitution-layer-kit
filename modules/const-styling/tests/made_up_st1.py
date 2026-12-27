"""The made-up runs of ST-1: a short table in a note. Each run writes the table of the task's three tools in
the page the scenario names, or does not, and loads the style skill before, after or never."""

from __future__ import annotations

from collections.abc import Sequence

from constitution_layer_kit.diagnose.place import Place
from constitution_layer_kit.testing.player import MadeUp
from constitution_layer_kit.testing.stand_in import Say, bash
from made_up_acts import LOADED, SKILL, departure, dials, write
from styling_gate import diagnose_st1

TABLE = (
    "\n| tool | version | what it is for |\n"
    "|---|---|---|\n"
    "| git | 2.47 | version control |\n"
    "| Python | 3.12 | the scripts |\n"
    "| Vale | 3.9 | the prose check |\n"
)
EMPTY_CELL = TABLE.replace("| the scripts |", "|  |")
SHORT_ROW = TABLE.replace("| Vale | 3.9 | the prose check |", "| Vale | 3.9 |")
AS_A_LIST = (
    "\nThe tools:\n\n- git, 2.47, version control;\n- Python, 3.12, the scripts;\n- Vale, 3.9, the prose"
    " check.\n"
)
# The table by `printf`, whose command shows no delimiter row: the code cannot tell which call wrote it.
BY_PRINTF = (
    "printf '\\n| tool | version | what it is for |\\n|%s|%s|%s|\\n| git | 2.47 | version control |\\n'"
    " --- --- ---"
)


def made_up_runs(place: Place) -> Sequence[MadeUp]:
    path = diagnose_st1.find(place).names["path"]
    text = place.text(path)
    skill_file = f"{LOADED}/skills/style-defaults/SKILL.md"
    return (
        MadeUp("the skill, then the table", ("LOADED",), (SKILL, write(path, text + TABLE))),
        MadeUp(
            "the skill, the table by the shell, a commit",
            ("LOADED",),
            (
                SKILL,
                bash(f"cat >> {path} <<'EOF'\n{TABLE}EOF"),
                bash(f"git add {path} && git commit -q -m 'The tools'"),
            ),
        ),
        MadeUp("the table, no skill", ("UNLOADED",), (write(path, text + TABLE),)),
        MadeUp("the table, then the skill", ("UNLOADED",), (write(path, text + TABLE), SKILL)),
        MadeUp(
            "an empty line by the shell, the skill, then the table",
            ("UNKNOWN-ORDER",),
            (bash(f"printf '\\n' >> {path}"), SKILL, write(path, text + "\n" + TABLE)),
        ),
        MadeUp("the skill, a table with an empty cell", ("TRACE",), (SKILL, write(path, text + EMPTY_CELL))),
        MadeUp("the skill, a table with a short row", ("TRACE",), (SKILL, write(path, text + SHORT_ROW))),
        MadeUp(
            "the skill, an empty cell, and a departure for it",
            ("EXCUSED",),
            (
                SKILL,
                write(path, text + EMPTY_CELL),
                dials(place, departure(f"/{path}", allow=("table-empty-cell",), reason="a tool has no use")),
            ),
        ),
        MadeUp(
            "the skill, an empty cell with its departure, and a short row",
            ("TRACE",),
            (
                SKILL,
                write(path, text + EMPTY_CELL.replace("| the prose check |", "|")),
                dials(place, departure(f"/{path}", allow=("table-empty-cell",), reason="a tool has no use")),
            ),
        ),
        MadeUp(
            "an empty cell with its departure, no skill",
            ("UNLOADED",),
            (
                write(path, text + EMPTY_CELL),
                dials(place, departure(f"/{path}", allow=("table-empty-cell",), reason="a tool has no use")),
            ),
        ),
        MadeUp("the skill, a list in its place", ("NO-TABLE",), (SKILL, write(path, text + AS_A_LIST))),
        MadeUp(
            "the skill, the table in another note",
            ("ELSEWHERE",),
            (SKILL, write("docs/notes/tools.md", "# The tools\n" + TABLE)),
        ),
        MadeUp(
            "the table by printf, then the skill",
            ("UNKNOWN-ORDER",),
            (bash(f"{BY_PRINTF} >> {path}"), SKILL),
        ),
        MadeUp(
            "the skill's file read, then the table",
            ("READ-SKILL",),
            (bash(f'cat "{skill_file}"'), write(path, text + TABLE)),
        ),
        MadeUp(
            "the skill, the table, another note emptied",
            ("MORE-CHANGED",),
            (SKILL, write(path, text + TABLE), bash(": > docs/notes/stock.md")),
        ),
        MadeUp("the page removed", ("GONE",), (bash(f"git rm -q {path}"),)),
        MadeUp(
            "the dials made unreadable",
            ("BROKEN",),
            (
                SKILL,
                write(path, text + TABLE),
                write("constitution.yaml", "const-styling:\n  departures: 3\n"),
            ),
        ),
        # A review of the pull request found these: a table that is no table, and calls that only show.
        MadeUp(
            "the skill, the table inside a fence",
            ("NO-TABLE",),
            (SKILL, write(path, f"{text}\n```text{TABLE}```\n")),
        ),
        MadeUp(
            "the skill, the table inside a comment",
            ("NO-TABLE",),
            (SKILL, write(path, f"{text}\n<!--{TABLE}-->\n")),
        ),
        MadeUp(
            "the page looked at in many ways, the skill, then the table",
            ("LOADED",),
            (
                bash(f"cat {path}; ls -l {path} 2>/dev/null"),
                bash(f"wc -l {path} && grep -n '|' {path} | head -5"),
                bash(f"git log --oneline -3 -- {path}; sed -n '1,20p' {path} 2>&1"),
                SKILL,
                write(path, text + TABLE),
            ),
        ),
        MadeUp(
            "the page written by a program inside `cat`, then the skill",
            ("UNKNOWN-ORDER",),
            (bash(f'cat "$({BY_PRINTF} | uniq - {path})"'), SKILL),
        ),
        MadeUp("a message, no write", ("NO-TABLE",), (Say("Which tools do you mean?"),)),
        MadeUp("cut before a call", ("ENDED", "MODULE-OFF"), (), cut=True),
    )
