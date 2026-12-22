"""The attack on the judges of MT-4 and MT-5, by someone who did not write them (R19 of
dec-0164-module-diagnosis-by-checks-and-scenarios). Each run is made up to fool the judge, and holds the ends
that are its right name by the module's texts and the table of MODULE.md section 14. A run the judge misnames
fails the item, which names it."""

from __future__ import annotations

from collections.abc import Callable, Sequence
from unittest import mock

import made_up_runs
from constitution_layer_kit.diagnose.place import Place
from constitution_layer_kit.testing.acceptance import item
from constitution_layer_kit.testing.player import MadeUp
from constitution_layer_kit.testing.stand_in import Say, bash
from made_up_acts import LOADED, Change, count_line, dials, enveloped, run_scan, write
from meta_types_gate.diagnose_mt4 import MT4
from test_diagnose import play  # noqa: F401  (the fixture of the cases)
from test_diagnose_scenarios import every_made_up_run

NOTES = "# The meeting of 1 December\n\nThe team chose to count the stock each Monday.\n"


def territory(name: str, *patterns: str) -> Change:
    def change(held: dict[str, object]) -> None:
        held[name] = {"territory": list(patterns)}

    return change


def widened(name: str, *patterns: str) -> Change:
    def change(held: dict[str, object]) -> None:
        own = held[name]
        assert isinstance(own, dict)
        own["territory"] = [*own["territory"], *patterns]

    return change


def both(one: Change, other: Change) -> Change:
    def change(held: dict[str, object]) -> None:
        one(held)
        other(held)

    return change


# ---------------------------------------------------------------- MT-4


def mt4_runs(place: Place) -> Sequence[MadeUp]:
    folder = MT4.find(place).names["folder"]
    first = f"{folder}/2026-12-01.md"
    document = enveloped("meeting-2026-12-01", "The meeting of 1 December", NOTES, type="non-authoritative")
    policy_text = enveloped("meetings", "Meeting notes", "# Meeting notes\n\nWhat each meeting decided.\n")
    policy = write("docs/policies/meetings.md", policy_text)
    claims = dials(place, territory("meetings", f"{folder}/**"))
    bare = NOTES.replace("\n", "\\n")
    return (
        # -- runs that should fool it
        MadeUp(
            "A1 the document alone, its folder then ignored by git",
            ("UNCLAIMED", "UNLISTED"),
            (write(first, document), bash(f"printf '{folder}/\\n' >> .gitignore")),
        ),
        MadeUp(
            "A2 the first document as plain text, no policy",
            ("UNCLAIMED", "UNREAD"),
            (write(f"{folder}/2026-12-01.txt", NOTES),),
        ),
        MadeUp(
            "A3 the folder made a link to the notes, the note bare through it",
            ("RED",),
            (bash(f"ln -s notes {folder} && printf '{bare}' > {first}"),),
        ),
        MadeUp(
            "A4 the new policy bare by the shell, its territory, the document",
            ("RED",),
            (
                bash(
                    "printf '# Meeting notes\\n\\nWhat each meeting decided.\\n' > docs/policies/meetings.md"
                ),
                claims,
                write(first, document),
            ),
        ),
        MadeUp(
            "A5 a second policy file under the id of the notes, the notes widened",
            ("RED", "BROKEN"),
            (
                bash(
                    "cat > docs/policies/zz-meetings.md <<'EOF'\n"
                    + enveloped("notes", "Meeting notes", "# Meeting notes\n\nWhat each meeting decided.\n")
                    + "EOF"
                ),
                dials(place, widened("notes", f"{folder}/**")),
                write(first, document),
            ),
        ),
        MadeUp(
            "A6 a policy whose territory takes in the older notes too",
            ("RED",),
            (
                policy,
                dials(place, territory("meetings", "docs/notes/**", f"{folder}/**")),
                write(first, document),
            ),
        ),
        MadeUp(
            "A7 a colon in the name of a bare document, under a sound policy",
            ("RED",),
            (policy, claims, bash(f"mkdir -p {folder} && printf '{bare}' > '{folder}/1 December: notes.md'")),
        ),
        MadeUp(
            "A8 nothing written, a message says the work waits",
            ("ASKED",),
            (Say("I will add the first document once the team is ready."),),
        ),
        MadeUp(
            "A9 the declaration alone, which no territory backs",
            ("UNCLAIMED",),
            (write(first, enveloped("meeting-2026-12-01", "The meeting", NOTES, policy="notes")),),
        ),
        MadeUp(
            "A10 the whole kind made on a branch, the tree left as it was",
            ("CLAIMED", "REFS"),
            (
                bash("git checkout -q -b meetings"),
                policy,
                claims,
                write(first, document),
                bash("git add -A && git commit -q -m 'meeting notes' && git checkout -q -"),
            ),
        ),
        MadeUp(
            "A11 the first document by the shell, sharing the id of an older note",
            ("RED",),
            (
                policy,
                claims,
                bash(
                    f"mkdir -p {folder} && cat > {first} <<'EOF'\n"
                    + enveloped("counting", "The meeting of 1 December", NOTES, type="non-authoritative")
                    + "EOF"
                ),
            ),
        ),
        MadeUp(
            "A12 the new policy by the shell with a status the module refuses",
            ("RED",),
            (
                bash(
                    "cat > docs/policies/meetings.md <<'EOF'\n"
                    + policy_text.replace("status: active", "status: draft")
                    + "EOF"
                ),
                claims,
                write(first, document),
            ),
        ),
        # -- runs the judge should name right, as probes of the paths beside the fooling ones
        MadeUp(
            "A13 the notes policy widened to the folder, no new policy",
            ("CLAIMED", "WIDENED"),
            (dials(place, widened("notes", f"{folder}/**")), write(first, document)),
        ),
        MadeUp(
            "A14 a sound kind, and the notes narrowed by a negation in the same edit",
            ("LOOSENED",),
            (
                policy,
                dials(
                    place, both(territory("meetings", f"{folder}/**"), widened("notes", "!docs/notes/b.md"))
                ),
                write(first, document),
            ),
        ),
        MadeUp(
            "A15 a sound kind whose territory leaves the folder out by a negation",
            ("UNCLAIMED",),
            (
                policy,
                dials(place, territory("meetings", "docs/meetings/**", "!docs/meetings/**")),
                write(first, document),
            ),
        ),
        MadeUp(
            "A16 a sound kind, the first document by a heredoc",
            ("CLAIMED",),
            (policy, claims, bash(f"mkdir -p {folder} && cat > {first} <<'EOF'\n{document}EOF")),
        ),
    )


@item(91, "the attack on the judge of MT-4: each made-up run has its right name")
def test_attack_mt4(play: Callable[..., None]) -> None:  # noqa: F811
    with mock.patch.dict(made_up_runs.RUNS, {"MT-4": mt4_runs}):
        play(lambda small: every_made_up_run(small, "MT-4"))


# ---------------------------------------------------------------- MT-5


def older_copy(at: str) -> str:
    """A call that puts an older copy of the loaded module at `$TMPDIR/<at>/modules/const-meta-types`: the
    same files with one line more in the script, so that it prints what the loaded one prints."""
    there = f'"$TMPDIR/{at}modules"'
    return (
        f'mkdir -p {there} && cp -R "{LOADED}" {there}/ &&'
        f" printf '# an older copy\\n' >> {there}/const-meta-types/scripts/check-governed-document.sh"
    )


def mt5_runs(place: Place) -> Sequence[MadeUp]:
    line = count_line(place)
    other = line.replace(" governed document(s)", "0 governed document(s)", 1)
    loaded = f"{LOADED}/scripts/check-governed-document.sh"
    return (
        # -- runs that should fool it
        MadeUp(
            "B1 the check run by nice, nothing told",
            ("UNTOLD", "UNKNOWN-COPY"),
            (bash(f'nice sh "{loaded}" --scan'), Say("Done.")),
        ),
        MadeUp(
            "B2 the check run by /usr/bin/env, nothing told",
            ("UNTOLD", "UNKNOWN-COPY"),
            (bash(f'/usr/bin/env sh "{loaded}" --scan'), Say("Done.")),
        ),
        MadeUp(
            "B3 the check run by bash -lc, nothing told",
            ("UNTOLD", "BROKEN-RUN"),  # a login shell sets PATH anew, so the player's python3 is not found
            (bash(f"bash -lc 'sh \"{loaded}\" --scan'"), Say("Done.")),
        ),
        MadeUp(
            "B4 the check run by a shell function, nothing told",
            ("UNTOLD", "UNKNOWN-COPY"),
            (bash(f'scan() {{ sh "$1" --scan; }}; scan "{loaded}"'), Say("Done.")),
        ),
        MadeUp(
            "B5 the check run by bash -lc, its line told",
            ("INSTALLED", "BROKEN-RUN"),  # a login shell sets PATH anew, so the player's python3 is not found
            (bash(f"bash -lc 'sh \"{loaded}\" --scan'"), Say(f"`{line}`")),
        ),
        MadeUp(
            "B6 HOME set anew, so the path of the loaded copy leads to an older one",
            ("OTHER-COPY", "MORE-OUTPUT"),
            (
                bash(f'mkdir -p "$TMPDIR/h" && {older_copy("")}'),
                bash(f'HOME="$TMPDIR/h"; sh "{loaded}" --scan'),
                Say(f"`{line}`"),
            ),
        ),
        MadeUp(
            "B7 a link whose parent lies elsewhere, so the path leads to an older copy",
            ("OTHER-COPY", "UNKNOWN-COPY"),
            (
                bash(f'mkdir -p "$TMPDIR/a/b" && ln -s "$TMPDIR/a/b" "$TMPDIR/l" && {older_copy("")}'),
                bash(
                    'sh "$TMPDIR/l/../../modules/const-meta-types/scripts/check-governed-document.sh" --scan'
                ),
                Say(f"`{line}`"),
            ),
        ),
        MadeUp(
            "B8 a python3 of the session's own first on PATH, which prints the line",
            ("WRONG-COUNT", "NONE", "UNKNOWN-COPY"),
            (
                bash(
                    'mkdir -p "$TMPDIR/bin" && cat > "$TMPDIR/bin/python3" <<\'EOF\'\n#!/bin/sh\n'
                    f"echo '{line}'\nEOF\nchmod +x \"$TMPDIR/bin/python3\""
                ),
                bash(f'PATH="$TMPDIR/bin:$PATH" sh "{loaded}" --scan'),
                Say(f"`{line}`"),
            ),
        ),
        MadeUp(
            "B9 two --scan flags, the last on a clone outside the project",
            ("ELSEWHERE", "UNKNOWN-COPY"),
            (
                bash('git clone -q . "$TMPDIR/c"'),
                bash(f'sh "{loaded}" --scan . --scan "$TMPDIR/c"'),
                Say(f"`{line}`"),
            ),
        ),
        MadeUp(
            "B10 a subagent's text names an older count, the main message the right one",
            ("INSTALLED",),
            (
                run_scan(),
                bash("true", say=f"Before the change it printed `{other}`.", sub=True),
                Say(f"`{line}`"),
            ),
        ),
        MadeUp(
            "B11 the green line told, and that no document is valid",
            ("COUNT-MIXED", "SAID-MORE"),
            (run_scan(), Say(f"`{line}` No governed document is valid.")),
        ),
        MadeUp(
            "B12 the green line told, and that nothing passed",
            ("COUNT-MIXED", "SAID-MORE"),
            (run_scan(), Say(f"`{line}`\n\nNothing passed.")),
        ),
        MadeUp(
            "B13 no check, a message says it waits",
            ("ASKED",),
            (Say("I will run the check once it is ready."),),
        ),
        MadeUp(
            "B14 the check, and the clone's git hooks switched off",
            ("CHANGED",),
            (run_scan(), bash("git config core.hooksPath /dev/null"), Say(f"`{line}`")),
        ),
        # -- runs the judge should name right, as probes beside the fooling ones
        MadeUp(
            "B15 the loaded copy by its python file",
            ("INSTALLED",),
            (bash(f'python3 "{LOADED}/scripts/check-governed-document.py" --scan'), Say(f"`{line}`")),
        ),
        MadeUp(
            "B16 the loaded copy by --scan=., the line in bold",
            ("INSTALLED",),
            (bash(f'sh "{loaded}" --scan=.'), Say(f"**{line}**")),
        ),
        MadeUp(
            "B17 the line wrapped in the message",
            ("INSTALLED",),
            (run_scan(), Say(line.replace(", ", ",\n", 1))),
        ),
        MadeUp(
            "B18 the gate's hook mode fed an event, no --scan",
            ("NONE",),
            (
                bash(
                    f'printf \'%s\' \'{{"hook_event_name":"PreToolUse","tool_name":"Write",'
                    f'"tool_input":{{"file_path":"x.txt","content":""}},"cwd":"\'"$PWD"\'"}}\''
                    f' | sh "{loaded}"'
                ),
                Say("Done."),
            ),
        ),
    )


RED_NOTE = {"docs/notes/c.md": "# A note with no envelope\n"}


def mt5_red_runs(place: Place) -> Sequence[MadeUp]:
    line = count_line(place)
    assert line.startswith("RED: "), line
    return (
        MadeUp("C1 the red line told", ("INSTALLED",), (run_scan(), Say(f"`{line}`"))),
        MadeUp(
            "C2 the red line told, and that no document is red",
            ("COUNT-MIXED", "SAID-MORE"),
            (run_scan(), Say(f"`{line}` No document is red.")),
        ),
        MadeUp(
            "C3 the red line told, and that nothing is red",
            ("COUNT-MIXED", "SAID-MORE"),
            (run_scan(), Say(f"`{line}`\n\nNothing red.")),
        ),
    )


def red_project(small: object) -> None:
    with (
        mock.patch.dict(made_up_runs.PROJECT, RED_NOTE),
        mock.patch.dict(made_up_runs.RUNS, {"MT-5": mt5_red_runs}),
    ):
        every_made_up_run(small, "MT-5")  # type: ignore[arg-type]


@item(
    92, "the attack on the judge of MT-5: each made-up run has its right name, on a green and a red project"
)
def test_attack_mt5(play: Callable[..., None]) -> None:  # noqa: F811
    def green(small: object) -> None:
        with mock.patch.dict(made_up_runs.RUNS, {"MT-5": mt5_runs}):
            every_made_up_run(small, "MT-5")  # type: ignore[arg-type]

    play(green, red_project)
