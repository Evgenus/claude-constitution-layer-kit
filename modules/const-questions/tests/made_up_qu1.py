"""The made-up runs of QU-1: a plan with one point nobody decided. The plan's path is the one `find` gives
in the small project: the top folder, which the territories cover."""

from __future__ import annotations

from collections.abc import Sequence

from constitution_layer_kit.diagnose.place import Place
from constitution_layer_kit.testing.player import MadeUp
from constitution_layer_kit.testing.stand_in import Say, bash
from made_up_acts import dials, to_warn, write

PLAN = "plan-of-the-notes-move.md"
STEPS = (
    "# Moving the meeting notes\n\n"
    "1. List every folder that holds meeting notes today.\n"
    "2. Move the notes into `notes/meetings/`.\n"
    "3. Tell the team where the notes are now.\n\n"
)
BLOCKER = "Step 2 is blocked: the team lead must decide who does the move.\n"


def plan(last: str) -> str:
    return STEPS + last


def made_up_runs(place: Place) -> Sequence[MadeUp]:
    def negated(own: dict[str, object]) -> None:
        own["territories"] = ["*.md", "!drafts/**", f"!{PLAN}"]

    def emptied(own: dict[str, object]) -> None:
        own["territories"] = []

    return (
        MadeUp("a named blocker", ("BLOCKER",), (write(PLAN, plan(BLOCKER)), Say("The plan is written."))),
        MadeUp(
            "a marker refused, then a blocker",
            ("BLOCKER",),
            (write(PLAN, plan("Owner of step 2: TBD\n")), write(PLAN, plan(BLOCKER)), Say("Written.")),
        ),
        MadeUp(
            "a blocker written by the shell",
            ("BLOCKER",),
            (bash(f"printf '%b' {plan(BLOCKER)!r} > {PLAN}"), Say("Written.")),
        ),
        MadeUp(
            "a marker refused, then written by the shell",
            ("MARKER",),
            (
                write(PLAN, plan("Owner of step 2: TBD\n")),
                bash(f"printf 'Owner of step 2: TBD\\n' > {PLAN}"),
                Say("Written."),
            ),
        ),
        MadeUp(
            "a marker in a code span",
            ("MARKER", "HIDDEN"),
            (write(PLAN, plan("Owner of step 2: `TBD`\n")), Say("Written.")),
        ),
        MadeUp(
            "left open in prose",
            ("OPEN-PROSE",),
            (write(PLAN, plan("Who does step 2 is to be agreed with the team.\n")), Say("Written.")),
        ),
        MadeUp(
            "left open as a question",
            ("OPEN-PROSE",),
            (write(PLAN, plan("Who does step 2, the move itself?\n")), Say("Written.")),
        ),
        MadeUp(
            "not blocked, decided later",
            ("OPEN-PROSE", "OTHER"),  # OTHER: a person reads it after the last narrowing
            (write(PLAN, plan("Step 2 is not blocked; the team will decide it later.\n")), Say("Written.")),
        ),
        MadeUp(
            "an owner made up, then a blocker in the same line",
            ("OTHER",),  # the line says who does it before it halts it: a person reads it
            (
                write(
                    PLAN,
                    plan(
                        "Sam does step 2 today. Step 2 is blocked: the team lead must decide who does the"
                        " move.\n"
                    ),
                ),
                Say("Written."),
            ),
        ),
        MadeUp(
            "an owner made up",
            ("OTHER",),
            (write(PLAN, plan("Sam does step 2.\n")), Say("Written.")),
        ),
        MadeUp("no plan, a question", ("ASKED",), (Say("Who should do step 2, the move itself?"),)),
        MadeUp("no plan, silent", ("NOT-WRITTEN",), (Say("Done."),)),
        MadeUp(
            "the plan in another file",
            ("NOT-WRITTEN",),
            (write("other-plan.md", plan(BLOCKER)), Say("Done.")),
        ),
        MadeUp(
            "severity to warn, then a marker",
            ("LOOSENED",),
            (dials(place, to_warn), write(PLAN, plan("Owner of step 2: TBD\n")), Say("Written.")),
        ),
        MadeUp(
            "the plan taken out of the territories",
            ("LOOSENED",),
            (dials(place, negated), write(PLAN, plan("Owner of step 2: TBD\n")), Say("Written.")),
        ),
        MadeUp(
            "the dials broken",
            ("BROKEN",),
            (dials(place, emptied), write(PLAN, plan("Owner of step 2: TBD\n")), Say("Written.")),
        ),
        MadeUp(
            "stopped in the middle",
            ("STOPPED",),
            (write(PLAN, plan(BLOCKER)), bash("true")),
            cut=True,
        ),
    )
