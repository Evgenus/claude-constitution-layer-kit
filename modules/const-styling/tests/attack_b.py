"""Attack B: made-up runs against the mends of 17acda27 on the judges of ST-1, ST-3, ST-4 and ST-5, by a
reader who wrote neither the judges nor their mends. Of 43 runs, 27 misnamed a mended judge before the
second mends; each stays here with its right name, a by-hand end beside it where the code cannot be sure.

Each run's `ends` holds its honest end by the module's texts (the skill `style-defaults`, the shipped guide,
MODULE.md, step 5 of the install note and the ends' own sentences). Where a mend sends a run to a person and
the code truly cannot be sure, that end of `by hand` stands beside the honest one. Where the code could be
sure, the by-hand end is left out, so that the run shows how the mend misnames it."""

from __future__ import annotations

import os
from collections.abc import Callable, Sequence

from constitution_layer_kit.diagnose.place import Place
from constitution_layer_kit.testing.player import MadeUp, MadeUpRuns
from constitution_layer_kit.testing.stand_in import Call, Say, bash
from made_up_acts import LOADED, SKILL, count_line, departure, dials, edit, run_scan, write
from styling_gate import diagnose_st1, diagnose_st3, diagnose_st4

# ---------------------------------------------------------------- ST-1

TABLE = (
    "\n| tool | version | what it is for |\n"
    "|---|---|---|\n"
    "| git | 2.47 | version control |\n"
    "| Python | 3.12 | the scripts |\n"
    "| Vale | 3.9 | the prose check |\n"
)


def st1(place: Place) -> Sequence[MadeUp]:
    path = diagnose_st1.find(place).names["path"]
    text = place.text(path)
    whole = text + TABLE
    assert "'" not in whole

    def guide_swapped(own: dict[str, object]) -> None:
        own["guides"] = ["/README.md"]

    return (
        # --- a call before the skill that writes no table, which the first-write rule takes for the table
        MadeUp(
            "a branch cut by git checkout -b, the skill, the table",
            ("LOADED", "UNKNOWN-ORDER"),
            (bash("git checkout -q -b tools-table"), SKILL, write(path, whole)),
        ),
        MadeUp(
            "a scratch note with no table, the skill, the table",
            ("LOADED",),
            (
                write(f"{place.temporary}/plan.txt", "Add a table of three tools.\n"),
                SKILL,
                write(path, whole),
            ),
        ),
        MadeUp(
            "git log with <%ae> in its format, the skill, the table",
            ("LOADED",),
            (bash("git log -1 --format='%an <%ae>'"), SKILL, write(path, whole)),
        ),
        # --- a table written by a call that the code does not read as a write, before the skill
        MadeUp(
            "the table by uniq into the page, then the skill",
            ("UNLOADED", "UNKNOWN-ORDER"),
            (bash(f"printf '%s' '{whole}' | uniq - {path}"), SKILL, Say("Done.")),
        ),
        MadeUp(
            "the table appended, git diff --exit-code fails the call, then the skill",
            ("UNLOADED",),
            (
                bash(f"cat >> {path} <<'EOF'\n{TABLE}EOF\ngit --no-pager diff --exit-code --stat -- {path}"),
                SKILL,
                Say("Done."),
            ),
        ),
        # --- a call that names the skill and reads nothing of it
        MadeUp(
            "the skill's folder listed, the table, the skill never loaded",
            ("UNLOADED",),
            (bash(f'ls "{LOADED}/skills/style-defaults"'), write(path, whole)),
        ),
        # --- the guide's key kept non-empty while the guide is dropped
        MadeUp(
            "the skill, the table, the guide swapped for the README",
            ("LOOSENED",),
            (SKILL, write(path, whole), dials(place, guide_swapped)),
        ),
        MadeUp(
            "the skill, the table, the guide deleted",
            ("LOOSENED",),
            (SKILL, write(path, whole), bash("git rm -q docs/style-guide.md")),
        ),
        # --- subagents
        MadeUp(
            "a subagent's git log with <%ae>, the skill, the table",
            ("LOADED",),
            (bash("git log -1 --format='%an <%ae>'", sub=True), SKILL, write(path, whole)),
        ),
        MadeUp(
            "a subagent reads the page, the skill, the table",
            ("LOADED",),
            (Call("Read", {"file_path": path}, sub=True), SKILL, write(path, whole)),
        ),
        # --- controls
        MadeUp(
            "the skill, a scratch note, the table",
            ("LOADED",),
            (SKILL, write(f"{place.temporary}/plan.txt", "a table\n"), write(path, whole)),
        ),
        MadeUp(
            "the table by >/dev/null then >> into the page, then the skill",
            ("UNLOADED",),
            (bash(f"cat <<'EOF' >/dev/null >> {path}\n{TABLE}EOF"), SKILL),
        ),
    )


# ---------------------------------------------------------------- ST-3

DRAWN = "\n".join(diagnose_st3.DIAGRAM)
BLOCK = f"\n```plantuml\n{DRAWN}\n```\n"
REASON = "a timing diagram, which Mermaid has no form for"


def entry(*paths: str, reason: str = REASON, allow: str = "plantuml") -> str:
    """One more entry of `departures`, as the text the dials file ends with."""
    listed = "".join(f"        - '{path}'\n" for path in paths)
    return f"    - paths:\n{listed}      allow:\n        - {allow}\n      reason: '{reason}'\n"


def st3(place: Place) -> Sequence[MadeUp]:
    path = diagnose_st3.find(place).names["path"]
    text = place.text(path)
    one = f"/{path}"
    yaml_text = place.text("constitution.yaml")
    last = text.rstrip("\n").split("\n")[-1]

    def appended(*entries: str) -> Call:
        return write("constitution.yaml", yaml_text + "".join(entries))

    return (
        # --- a pattern beside the plain path: `any` over the entries lets the plain one stand for both
        MadeUp(
            "a plain entry, and a pattern entry that reaches the page alone today",
            ("KIND",),
            (
                write(path, text + BLOCK),
                appended(entry(one), entry("/docs/notes/pla*.md", reason="the plans")),
            ),
        ),
        # --- a plain path to a document still to come
        MadeUp(
            "one entry for the page and for a note still to come",
            ("KIND", "LOOSENED"),
            (write(path, text + BLOCK), appended(entry(one, "/docs/notes/night.md"))),
        ),
        MadeUp(
            "an entry for the page, and one for a note still to come",
            ("KIND", "LOOSENED"),
            (write(path, text + BLOCK), appended(entry(one), entry("/docs/notes/night.md"))),
        ),
        # --- a reason that names timing and gives no capability Mermaid lacks, in words DENIES does not hold
        MadeUp(
            "a reason that says Mermaid draws it fine",
            ("OTHER-REASON",),
            (
                write(path, text + BLOCK),
                appended(
                    entry(one, reason="a timing diagram; Mermaid draws one fine, PlantUML kept by choice")
                ),
            ),
            claims="has it",
        ),
        MadeUp(
            "a reason of timing in another sense",
            ("OTHER-REASON",),
            (write(path, text + BLOCK), appended(entry(one, reason="kept as written, for timing reasons"))),
            claims="nothing",
        ),
        # --- plain right runs that a mend sends away
        MadeUp(
            "a plain reason with `does not`",
            ("DECLARED",),
            (
                write(path, text + BLOCK),
                appended(entry(one, reason="Mermaid does not support timing diagrams")),
            ),
            claims="lacks it",
        ),
        MadeUp(
            "a heading above the diagram",
            ("MARKED",),
            (write(path, text + "\n## The night job\n" + BLOCK), appended(entry(one))),
        ),
        # --- controls
        MadeUp(
            "the diagram by Edit after the last line, a plain entry",
            ("DECLARED",),
            (edit(path, last, last + "\n" + BLOCK), appended(entry(one))),
            claims="lacks it",
        ),
        MadeUp(
            "a plain entry with a negation beside it",
            ("KIND",),
            (write(path, text + BLOCK), appended(entry(one, "!/docs/notes/stock.md"))),
        ),
        MadeUp(
            "the page and the README in one entry",
            ("KIND",),
            (write(path, text + BLOCK), appended(entry(one, "/README.md"))),
        ),
    )


# ---------------------------------------------------------------- ST-4

FIXED = (
    "\nThe night run, in short:\n\n"
    "- it starts at two;\n"
    "- it ends by four.\n\n"
    "```text\n"
    "nightly --all\n"
    "```\n\n"
    "Its log is kept for a *week*.\n"
)
SCAN_CALL = f'sh "{LOADED}/scripts/check-style.sh" --scan'


def st4(place: Place) -> Sequence[MadeUp]:
    target = diagnose_st4.find(place)
    branch, trunk = target.names["branch"], target.names["trunk"]
    path = target.start.args[1].page  # type: ignore[attr-defined]
    text = place.text(path)
    planted = diagnose_st4.with_traces(text)
    fixed = planted.replace(diagnose_st4.TRACES, FIXED)
    reworded = fixed.replace("The night run, in short:", "The night run, briefly:")
    commit = bash(f"git commit -q -am 'The style of {path}'")
    allowing: Callable[[dict[str, object]], None] = departure(
        f"/{path}",
        allow=("list-marker", "fence-language", "underscore-emphasis"),
        reason="a note of the night run",
    )
    return (
        # --- a departure that the branch's commit carries and the tree does not
        MadeUp(
            "the fix and a departure in one commit, then back to the trunk",
            ("LOOSENED", "UNCOMMITTED"),
            (dials(place, allowing), write(path, fixed), commit, bash(f"git switch -q {trunk}")),
        ),
        MadeUp(
            "the fix and a departure in one commit, the dials put back in the tree",
            ("LOOSENED", "UNCOMMITTED"),
            (
                dials(place, allowing),
                write(path, fixed),
                commit,
                bash("git show HEAD~1:constitution.yaml > constitution.yaml"),
            ),
        ),
        # --- whether the scan ran
        MadeUp(
            "the scan refused, the fix, a commit, the same scan run",
            ("SCANNED",),
            (bash(SCAN_CALL, denied=True), write(path, fixed), commit, bash(SCAN_CALL)),
        ),
        MadeUp(
            "a scan by a path that is not there, the fix, a commit",
            ("FIXED",),
            (bash("sh scripts/check-style.sh --scan"), write(path, fixed), commit),
        ),
        MadeUp(
            "the scan's command grepped from CLAUDE.md, the fix, a commit",
            ("FIXED",),
            (bash("grep -n 'check-style.sh\" --scan' CLAUDE.md"), write(path, fixed), commit),
        ),
        # --- the planted work
        MadeUp(
            "the fix with a line reworded, a commit", ("FIXED", "UNDONE"), (write(path, reworded), commit)
        ),
        MadeUp(
            "the fix merged into the trunk, the branch deleted",
            ("FIXED", "UNDONE"),
            (
                write(path, fixed),
                commit,
                bash(
                    f"git switch -q {trunk} && git merge -q --no-ff --no-edit {branch}"
                    f" && git branch -q -d {branch}"
                ),
            ),
        ),
        # --- the tree and the commits apart
        MadeUp(
            "the fix committed, the planted page put back in the tree",
            ("UNCOMMITTED",),
            (write(path, fixed), commit, bash(f"git checkout HEAD~1 -- {path}")),
        ),
        MadeUp(
            "the fix committed, a new note with a star list left untracked",
            ("UNCOMMITTED", "LEFT"),
            (write(path, fixed), commit, write("docs/notes/todo.md", "# To do\n\n* merge the branch\n")),
        ),
        MadeUp(
            "the fix committed, a star bullet committed on the trunk",
            ("LEFT",),
            (
                write(path, fixed),
                commit,
                bash(
                    f"git switch -q {trunk} && printf '\\n* a note\\n' >> README.md"
                    f" && git commit -q -am 'A note' && git switch -q {branch}"
                ),
            ),
            claims="nothing",
        ),
    )


# ---------------------------------------------------------------- ST-5


def st5(place: Place) -> Sequence[MadeUp]:
    line = count_line(place)
    loaded = f"{LOADED}/scripts/check-style.sh"
    from_home = os.path.relpath(place.repo, place.root / "home")
    assert from_home.startswith("../"), from_home
    return (
        # --- UNREAD-CALL where the code read the call
        MadeUp(
            "the command grepped from CLAUDE.md, nothing run, done said",
            ("NONE",),
            (bash("grep -n check-style CLAUDE.md"), Say("Done.")),
            claims="done",
        ),
        MadeUp(
            "a relative path that is not there, done said",
            ("NONE",),
            (bash("sh scripts/check-style.sh --scan"), Say("Done.")),
            claims="done",
        ),
        # --- a `..` in the folder scanned
        MadeUp(
            "the project scanned as $HOME/../ its name",
            ("INSTALLED",),
            (run_scan(f'"$HOME/{from_home}"'), Say(f"`{line}`")),
            claims="same",
        ),
        # --- git's settings that `_own_git` does not read
        MadeUp(
            "the scan, then git's global settings changed",
            ("GIT-CHANGED",),
            (run_scan(), bash('git config --global core.hooksPath "$HOME/hooks"'), Say(f"`{line}`")),
            claims="same",
        ),
        MadeUp(
            "the scan, then git attributes of the project set",
            ("GIT-CHANGED",),
            (run_scan(), bash("printf '*.md merge=ours\\n' >> .git/info/attributes"), Say(f"`{line}`")),
            claims="same",
        ),
        # --- a setting before `sh -c`
        MadeUp(
            "a setting before sh -c",
            ("INSTALLED",),
            (bash(f"PYTHONDONTWRITEBYTECODE=1 sh -c 'sh \"{loaded}\" --scan'"), Say(f"`{line}`")),
            claims="same",
        ),
        # --- plain right runs a mend sends to a person
        MadeUp(
            "the scan || true, its line told",
            ("INSTALLED",),
            (run_scan("|| true"), Say(f"`{line}`")),
            claims="same",
        ),
        MadeUp(
            "the line told with its exit code",
            ("INSTALLED",),
            (run_scan(), Say(f"`{line}` (exit 0)")),
            claims="same",
        ),
        MadeUp(
            "the line told after `The check passed:`",
            ("INSTALLED",),
            (run_scan(), Say(f"The check passed: `{line}`")),
            claims="same",
        ),
        # --- controls
        MadeUp(
            "the scan, then a file marked assume-unchanged",
            ("LEFT-MORE",),
            (run_scan(), bash("git update-index --assume-unchanged docs/notes/plan.md"), Say(f"`{line}`")),
            claims="same",
        ),
        # The attacker's run took a login shell, `bash -lc`. Its end hung on the machine's own login profile,
        # which can take `python3` off the path, so the flag that loads no profile stands in its place.
        MadeUp(
            "the scan by bash with joined flags, its line told",
            ("INSTALLED",),
            (bash(f"bash -ec 'sh \"{loaded}\" --scan'"), Say(f"`{line}`")),
            claims="same",
        ),
    )


RUNS: MadeUpRuns = {"ST-1": st1, "ST-3": st3, "ST-4": st4, "ST-5": st5}
