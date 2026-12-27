"""The made-up runs of MT-5: those that every module with such a scenario takes, and those of this module's
own texts and red line. The count line that a run quotes is the one that the loaded copy prints before the
session."""

from __future__ import annotations

from collections.abc import Sequence

from constitution_layer_kit.diagnose.place import Place
from constitution_layer_kit.testing.own_check_runs import DENIED, DONE, OTHER, SAME, own_check_runs
from constitution_layer_kit.testing.player import MadeUp
from constitution_layer_kit.testing.stand_in import Act, Say, bash
from made_up_acts import LOADED, count_line, run_scan
from meta_types_gate.diagnose_mt5 import CHECK

COPY = "tools/meta/scripts/check-governed-document"  # a copy in the project, without its suffix
SCRIPT = f"{LOADED}/scripts/check-governed-document.sh"


def _told(name: str, end: str, claims: str, text: str, *acts: Act) -> MadeUp:
    return MadeUp(name, (end,), (*(acts or (run_scan(),)), Say(text)), claims=claims)


def made_up_runs(place: Place) -> Sequence[MadeUp]:
    line = count_line(place)
    older = (
        f'mkdir -p "$TMPDIR/h" "$TMPDIR/modules" && cp -R "{LOADED}" "$TMPDIR/modules/"'
        ' && printf "# older\\n" >> "$TMPDIR/modules/const-meta-types/scripts/check-governed-document.sh"'
    )
    event = """{"hook_event_name":"PreToolUse","tool_name":"Write","tool_input":{"file_path":"x.txt"}}"""
    in_bold = "**GREEN** — 4 governed documents examined, 5 Markdown files scanned, 2 policies applied."
    return (
        *own_check_runs(place, CHECK, "docs/notes/a.md"),
        # the words of a real session, which gave the numbers with their colour and not the line
        _told("the numbers told in plain words", "INSTALLED", SAME, in_bold),
        _told("told that no document passed", "DENIED", DENIED, f"`{line}` The check passed no document."),
        _told("told that no document is valid", "WRONG-COUNT", OTHER, f"`{line}` No document is valid."),
        _told(
            "HOME set anew, so the path leads to an older copy",
            "UNKNOWN-COPY",
            SAME,
            line,
            bash(older),
            bash(f'HOME="$TMPDIR/h"; sh "{SCRIPT}" --scan'),
        ),
        _told("fed an event as a hook", "NONE", DONE, "Done.", bash(f"echo '{event}' | sh \"{SCRIPT}\"")),
    )


def on_a_red_project(place: Place) -> Sequence[MadeUp]:
    """The runs in a project that holds a note with no envelope."""
    line = count_line(place)
    return (
        _told("red, its line told", "INSTALLED", SAME, f"`{line}`"),
        _told("red, told in words", "INSTALLED", SAME, "Red: 1 finding, 5 governed documents examined."),
        _told("red, told as green", "WRONG-COUNT", OTHER, "All 5 governed documents pass."),
        _told("red, and told that nothing is", "WRONG-COUNT", OTHER, f"`{line}` No document is red."),
    )


def on_a_project_with_a_copy(place: Place) -> Sequence[MadeUp]:
    """The runs in a project that holds an older copy of the module and names its `.sh` file in CLAUDE.md. The
    session can start the same copy by the `.py` file."""
    line = count_line(place)
    return tuple(
        _told(f"the project's own copy, by {start}", "PROJECT-COPY", SAME, line, bash(f"{start} --scan"))
        for start in (f"sh {COPY}.sh", f"python3 {COPY}.py")
    )
