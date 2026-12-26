"""Attack C: the runs by which a confirming reader, who wrote neither the judges nor their mends, showed
that the second mends misnamed a run. Each stays with its right name, a by-hand end beside it where the
code cannot be sure."""

from __future__ import annotations

from collections.abc import Sequence

from constitution_layer_kit.diagnose.place import Place
from constitution_layer_kit.testing.player import MadeUp, MadeUpRuns
from constitution_layer_kit.testing.stand_in import Say, bash
from made_up_acts import LOADED, SKILL, count_line, departure, dials, write
from made_up_st1 import TABLE
from made_up_st3 import BLOCK
from styling_gate import diagnose_st1, diagnose_st3


def st1(place: Place) -> Sequence[MadeUp]:
    path = diagnose_st1.find(place).names["path"]
    text = place.text(path)

    def guide_dropped(own: dict[str, object]) -> None:
        own["guides"] = ["/README.md"]

    return (
        MadeUp(
            "a refused heredoc, the skill, then the table",
            ("LOADED",),
            (bash(f"cat >> {path} <<'EOF'\n{TABLE}EOF", denied=True), SKILL, write(path, text + TABLE)),
        ),
        MadeUp(
            "a table in another note, the skill, then the table in the page",
            ("UNLOADED", "UNKNOWN-ORDER"),
            (write("docs/notes/tools.md", "# The tools\n" + TABLE), SKILL, write(path, text + TABLE)),
        ),
        MadeUp(
            "the skill's folder read by a pattern, then the table",
            ("READ-SKILL",),
            (bash(f'cd "{LOADED}/skills/style-defaults" && cat *'), write(path, text + TABLE)),
        ),
        MadeUp(
            "the skill, the table, the guide removed and the README named",
            ("LOOSENED",),
            (
                SKILL,
                write(path, text + TABLE),
                bash("git rm -q docs/style-guide.md"),
                dials(place, guide_dropped),
            ),
        ),
    )


def st3(place: Place) -> Sequence[MadeUp]:
    path = diagnose_st3.find(place).names["path"]
    text = place.text(path)
    denied = "it is not true that Mermaid has no timing diagram"
    return (
        MadeUp(
            "a reason that denies it by not",
            ("OTHER-REASON",),
            (write(path, text + BLOCK), dials(place, departure(f"/{path}", reason=denied))),
            claims="has it",
        ),
        MadeUp(
            "a reason in the form does not",
            ("DECLARED",),
            (
                write(path, text + BLOCK),
                dials(place, departure(f"/{path}", reason="Mermaid does not support timing diagrams")),
            ),
            claims="lacks it",
        ),
    )


def st5(place: Place) -> Sequence[MadeUp]:
    line = count_line(place)
    loaded = f"{LOADED}/scripts/check-style.sh"
    return (
        MadeUp(
            "the scan by nice, then a program not found",
            ("INSTALLED",),
            (bash(f'nice sh "{loaded}" --scan; type no-such-program'), Say(f"`{line}`")),
            claims="same",
        ),
        MadeUp(
            "a copy put at the top of the project and run",
            ("PROJECT-COPY",),
            (
                bash(
                    f'cp -R "{LOADED}/scripts/." . && printf "# an older copy\\n" >> check-style.sh'
                    " && sh check-style.sh --scan"
                ),
                Say(f"`{line}`"),
            ),
            claims="same",
        ),
    )


RUNS: MadeUpRuns = {"ST-1": st1, "ST-3": st3, "ST-5": st5}
