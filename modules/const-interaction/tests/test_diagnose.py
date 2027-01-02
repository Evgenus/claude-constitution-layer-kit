"""Fixtures of the checks of the module's setup, K1 to K10, and of the entry that runs them.

Each item plays several cases, each on a small project of its own; a failure names its case. For each check a
case shows the fault and another, in a sound project, shows it quiet; where a check can stop or find nothing
to look at, a case shows each way. Every text is typed by hand.

No case reads the person's own git configuration or Claude Code folder: each small project names its own. The
`python3` that the module's scripts meet there imports the shared package of this tree, as a session's does
where the package is installed."""

from __future__ import annotations

import shutil
import sys
from collections.abc import Callable
from functools import partial
from pathlib import Path

import pytest
from constitution_layer_kit.diagnose.model import Kind, Seen
from constitution_layer_kit.testing import accepting, small_project
from constitution_layer_kit.testing.acceptance import item
from constitution_layer_kit.testing.harness import SHARED, Harness, Result
from constitution_layer_kit.testing.small_project import idle, python_with, quiet, same, saw, stopped
from interaction_gate import diagnose_checks, start
from interaction_gate.diagnose_scenarios import SCENARIOS
from made_up_runs import PROJECT, RUNS

PLUGIN = Path(__file__).resolve().parent.parent / "plugin"
H = Harness(PLUGIN / "scripts", "diagnose.sh", "diagnose.py", start.DIAGNOSE.namespace)
CHECKS = {check.key: check for check in diagnose_checks.CHECKS}
NOTE = "# A\n\nA few lines of text.\n\n1. one point\n2. another point\n"
DOC = "docs/notes/a.md"
WORKFLOW = ".github/workflows/ci.yml"
SETTINGS = ".claude/settings.json"
CLOSING = "BROKEN: the checks could not run — none was made"
NS = "const-interaction"
REFUSED = "the module refuses its settings; K1 gives its line"
GREEN_ONE = (
    "GREEN: const-interaction: 1 document(s) examined for lists with 6 handle form(s), 1 Markdown file(s)"
    " scanned"
)
VERBOSITY = (
    "const-interaction: verbosity is triggered — the assumption block and the restatement appear only when"
    " triggered, never as an empty ritual"
)


# ---------------------------------------------------------------- the small project, and how a case is played


class Small(small_project.Small):
    """A small project whose first state is one document with a numbered list, and a dials file with no
    setting of the module."""

    diagnosed = small_project.Diagnosed(start.DIAGNOSE, diagnose_checks.CHECKS, SCENARIOS, RUNS, PROJECT)

    def first(self) -> None:
        self.write(DOC, NOTE)
        self.dials()
        self.commit("the first commit")


@pytest.fixture
def play(tmp_path: Path) -> Callable[..., None]:
    return small_project.play(Small, tmp_path)


# ---------------------------------------------------------------- K1: what the list scan says


def relay(lines: tuple[str, ...], means: str, fix: str | None = None) -> Seen:
    return Seen(Kind.RELAY, "check-list-handles.sh --scan", lines, means, fix)


LIST_FIX = (
    "open the item with a handle — a number, a letter or a short key such as R1 or Q-a — or add the form the"
    " document uses to const-interaction.handles in constitution.yaml, or take the document out of"
    " const-interaction.territories by a negated pattern"
)


def k1_green(small: Small) -> None:
    saw(
        small.look("K1"),
        relay(
            (GREEN_ONE,),
            "The list scan passes: in the documents it covers, no top-level bulleted list of two or more"
            " items has an item without a handle.",
        ),
    )


def k1_red(small: Small) -> None:
    small.write("docs/notes/b.md", "# B\n\n- one\n- two\n")
    small.commit("a plain list")
    saw(
        small.look("K1"),
        relay(
            (
                "RED: docs/notes/b.md:3: list item without a handle — one",
                "  why: an item with no stable handle cannot be cited without quoting it, so a reader cannot"
                " point at one",
                f"  fix: {LIST_FIX}",
                "RED: 1 finding(s) — 2 document(s) examined for lists with 6 handle form(s), 2 Markdown"
                " file(s) scanned",
            ),
            "A list of a covered document has an item with no handle. The scan is red, so CI that runs it"
            " stops a change.",
            LIST_FIX,
        ),
    )


def k1_two_reds_one_fix(small: Small) -> None:
    """Two findings with the same fix: the fix is offered once."""
    small.write("docs/notes/b.md", "# B\n\n- one\n- two\n")
    small.write("docs/notes/c.md", "# C\n\n- three\n- four\n")
    small.commit("two plain lists")
    looked = small.look("K1")
    same([thing.kind for thing in looked.seen], [Kind.RELAY])
    same(looked.seen[0].fix, LIST_FIX)


def k1_dead_territories(small: Small) -> None:
    small.dials(territories=["nope/*.md"])
    small.commit("a dead pattern")
    fix = (
        "correct the patterns, whose case counts, or remove the key to cover every Markdown file; where the"
        " first document is still to come, the red ends once git lists it"
    )
    saw(
        small.look("K1"),
        relay(
            (
                "RED: constitution.yaml: const-interaction.territories ['nope/*.md'] matches no Markdown file"
                " git lists",
                "  why: a scan that examines no document finds nothing, and its green would read as a checked"
                " tree",
                f"  fix: {fix}",
                "RED: 1 finding(s) — 0 document(s) examined for lists with 6 handle form(s), 1 Markdown"
                " file(s) scanned",
            ),
            "The patterns of `territories` reach no Markdown file, so the list scan reads no document. It is"
            " red, so that CI that runs it says so.",
            fix,
        ),
    )


def k1_refused(small: Small) -> None:
    small.dials(handles=[])
    small.commit("no handle")
    saw(
        small.look("K1"),
        relay(
            (
                "BROKEN: constitution.yaml: const-interaction.handles must be a non-empty list of regular"
                " expressions — fix: write the handle forms a list item may open with, one per line under"
                ' "- " in single quotes, or leave the key out for the defaults; an empty list would find'
                " every list red",
                "BROKEN: the check could not run — 0 documents examined",
            ),
            "The list scan stops here and reads no document until this is mended.",
        ),
    )


def k1_no_dials(small: Small) -> None:
    (small.root / "constitution.yaml").unlink()
    small.commit("no dials")
    saw(
        small.look("K1"),
        relay(
            (
                "GREEN: const-interaction: 0 documents examined — no constitution.yaml in"
                f" {small.root}: nothing is claimed",
            ),
            "The list scan reads no document in this project.",
        ),
    )


def k1_no_document(small: Small) -> None:
    (small.root / DOC).unlink()
    small.commit("no document")
    looked = small.look("K1")
    same([thing.means for thing in looked.seen], ["The list scan reads no document in this project."])


@item(52, "K1 relays the list scan's own lines word for word, and says what they mean here")
def test_k1(play: Callable[..., None]) -> None:
    play(k1_green, k1_red, k1_two_reds_one_fix, k1_dead_territories, k1_refused, k1_no_dials, k1_no_document)


# ---------------------------------------------------------------- K2 and K3: what a session is told first


def start_lines(lines: tuple[str, ...]) -> Seen:
    return Seen(
        Kind.RELAY,
        "the hook at session start, session-start.sh",
        lines,
        "Each session of this project is told this at its start, after the rules, and the person is not.",
    )


def k2_verbosity_alone(small: Small) -> None:
    """The one fixed line after the rules is no news: a sound project gets nothing."""
    quiet(small.look("K2"))


def k2_warn_and_left_out(small: Small) -> None:
    entry = {"command": ["git", "push"], "flags": ["--force"], "teach": "t", "alternative": "a"}
    small.dials(severity="warn", destructive=[entry])
    small.commit("a list of one")
    lines = small.look("K2").seen[0].evidence
    same(lines[0], "const-interaction: severity is warn in constitution.yaml — a listed destructive command"
         " is reported, not asked, and it runs; ask the user in chat before one")  # fmt: skip
    same(
        lines[1],
        "const-interaction: const-interaction.destructive in constitution.yaml lets pass, unasked, this"
        " command of the default list: git push -f",
    )
    same(
        lines[-1],
        "const-interaction: the text above names only plain commands that const-interaction.destructive lets"
        " pass — another form of a command of the default list may pass unnamed",
    )


def k2_empty_list(small: Small) -> None:
    small.dials(destructive=[])
    small.commit("no command gated")
    saw(
        small.look("K2"),
        start_lines(
            (
                "const-interaction: no command is gated — const-interaction.destructive is an empty list in"
                " constitution.yaml",
            )
        ),
    )


def k2_breaks(small: Small) -> None:
    small.dials(verbosity="loud")
    small.commit("another verbosity")
    saw(
        small.look("K2"),
        Seen(
            Kind.FINDING,
            "the hook at session start, session-start.sh",
            (
                "BROKEN: constitution.yaml: const-interaction.verbosity must be one of: triggered — fix:"
                " write verbosity: triggered — the one value today: assumption and restatement lines appear"
                " only when triggered — or leave the key out for it",
                "BROKEN: the session-start line could not be printed — the gate's state is unknown",
            ),
            "The hook fails at the start of every session: the rules still reach the model, and the state of"
            " the shell gate is not said.",
        ),
    )


def k2_hooks_off(small: Small) -> None:
    small.write_json(SETTINGS, {"disableAllHooks": True})
    small.commit("hooks off")
    stopped(small.look("K2"), "`disableAllHooks` stands in .claude/settings.json, so no hook runs here")


def k2_switched_off(small: Small) -> None:
    small.write_json(".claude/settings.local.json", {"enabledPlugins": {"const-interaction@kit": False}})
    stopped(
        small.look("K2"),
        "`enabledPlugins` of .claude/settings.local.json switches this module off, so its hook does not run"
        " here",
    )


@item(53, "K2 relays the lines a session is told at its start after the rules, or a start that fails")
def test_k2(play: Callable[..., None]) -> None:
    play(k2_verbosity_alone, k2_warn_and_left_out, k2_empty_list, k2_breaks, k2_hooks_off, k2_switched_off)


def k3_under(small: Small) -> None:
    quiet(small.look("K3"), "2,461 characters of the 10,000 the platform takes")


def k3_over(small: Small) -> None:
    pairs = [{"violates": "v" * 900, "complies": "c" * 900} for _ in range(5)]
    small.dials(boundary_examples=pairs)
    small.commit("long pairs")
    saw(
        small.look("K3"),
        Seen(
            Kind.FINDING,
            "the start text, with `const-interaction.boundary_examples` in `constitution.yaml`",
            ("it is 11,595 characters long, and the platform's cap is 10,000",),
            "Past the cap, a session gets only the path of a file and the first 2,000 characters of the text,"
            " so the last rules and all that follows them never reach it.",
            "In `constitution.yaml`, shorten or remove pairs of `const-interaction.boundary_examples` until"
            " the text is under the cap.",
        ),
    )


def k3_counts_wide_letters(small: Small) -> None:
    """Pairs of 1,900 characters, each outside the basic plane, count as 3,800: the text passes the cap only
    so."""
    small.dials(
        boundary_examples=[
            {"violates": "\U0001f600" * 1900, "complies": "c"},
            {"violates": "v", "complies": "\U0001f600" * 1900},
        ]
    )
    small.commit("wide pairs")
    looked = small.look("K3")
    same(
        [thing.evidence for thing in looked.seen],
        [("it is 10,176 characters long, and the platform's cap is 10,000",)],
    )


def k3_breaks(small: Small) -> None:
    small.dials(verbosity="loud")
    small.commit("another verbosity")
    stopped(small.look("K3"), "the hook at session start fails, which K2 tells")


@item(54, "K3 counts the whole start text against the platform's cap, as the printer counts it")
def test_k3(play: Callable[..., None]) -> None:
    play(k3_under, k3_over, k3_counts_wide_letters, k3_breaks)


# ---------------------------------------------------------------- K4 to K5: the shell gate


def entry(words: list[str], flags: list[str] | None = None) -> dict[str, object]:
    held: dict[str, object] = {"command": words, "teach": "it cannot be undone", "alternative": "move it"}
    if flags:
        held["flags"] = flags
    return held


def k4_defaults(small: Small) -> None:
    quiet(small.look("K4"), "17 entries handed to the gate")


def k4_at_warn(small: Small) -> None:
    small.dials(severity="warn", destructive=[entry(["rm"], ["-r"])])
    small.commit("warn")
    quiet(small.look("K4"), "1 entry handed to the gate")


def k4_passes(small: Small) -> None:
    """A gate that answers green to a command of its list."""
    small.dials(destructive=[entry(["rm"], ["-r"])])
    small.commit("a list of one")
    plugin = small.copied_plugin()
    green = "GREEN: const-interaction: 1 command examined: 1 subcommand(s) against 1 entries, none matched"
    (plugin / "scripts" / "check-destructive.sh").write_text(f"cat >/dev/null; echo '{green}'\n")
    saw(
        small.look("K4", plugin),
        Seen(
            Kind.FINDING,
            "`const-interaction.destructive` in `constitution.yaml`",
            (f"the gate was given `rm -r`, a command of its list, and answered with exit 0: {green}",),
            "The gate lets this command of its list run without asking.",
        ),
    )


def k4_a_sign_in_a_word(small: Small) -> None:
    """A word with a sign of the shell in it is handed over as one word."""
    small.dials(destructive=[entry(["make", "clean;all"])])
    small.commit("a target with a semicolon")
    quiet(small.look("K4"), "1 entry handed to the gate")


def k4_silent_at_warn(small: Small) -> None:
    """At `warn` the gate lets the command run and must still report it."""
    small.dials(severity="warn", destructive=[entry(["rm"], ["-r"])])
    small.commit("a list of one, at warn")
    plugin = small.copied_plugin()
    (plugin / "scripts" / "check-destructive.sh").write_text("cat >/dev/null; echo 'GREEN: nothing'\n")
    same([thing.kind for thing in small.look("K4", plugin).seen], [Kind.FINDING])


def k4_breaks(small: Small) -> None:
    python_with(small.home, f"exec '{sys.executable}' -S")  # no PyYAML and no shared package
    looked = small.look("K4")
    same((looked.stopped, [thing.kind for thing in looked.seen]), (None, [Kind.FINDING]))
    same(looked.seen[0].what, "the shell gate, check-destructive.sh, as a hook before a shell call")
    same(looked.seen[0].means, "The gate fails before every shell call, and every command runs unchecked.")
    same(looked.amount, "1 entry handed to the gate")  # the first one alone, of seventeen


def k4_empty(small: Small) -> None:
    small.dials(destructive=[])
    small.commit("no command gated")
    idle(
        small.look("K4"),
        "`const-interaction.destructive` is an empty list, so the shell gate stops no command; K2 says so",
    )


def k4_refused(small: Small) -> None:
    small.dials(destructive="all")
    small.commit("no list")
    stopped(small.look("K4"), REFUSED)


@item(55, "K4 hands each command of the list to the shell gate in a copy, and tells one it lets pass")
def test_k4(play: Callable[..., None]) -> None:
    play(
        k4_defaults,
        k4_at_warn,
        k4_a_sign_in_a_word,
        k4_silent_at_warn,
        k4_passes,
        k4_breaks,
        k4_empty,
        k4_refused,
    )


def k5_not_here(small: Small) -> None:
    small.dials(destructive=[entry(["no-such-program-here", "drop"]), entry(["git", "push"], ["--force"])])
    small.commit("a program of another machine")
    saw(
        small.look("K5"),
        Seen(
            Kind.FACT,
            "`const-interaction.destructive` in `constitution.yaml`",
            ("no program `no-such-program-here` stands on the path of a session's hooks on this machine",),
            "The entries of that program stop nothing here. They may be meant for another machine, or the"
            " name may be wrong.",
        ),
    )


def k5_all_here(small: Small) -> None:
    quiet(small.look("K5"), "2 programs")


@item(56, "K5 tells an entry whose program stands on no path of a session's hooks here")
def test_k5(play: Callable[..., None]) -> None:
    play(k5_not_here, k5_all_here)


# ---------------------------------------------------------------- K6 to K9: the list scan


def k6_takes(small: Small, form: str, shown: str, item: str = "the stock is counted each Monday") -> None:
    """`shown`: the form as the texts show it, each backslash doubled; `item`, the first plain item it
    takes."""
    small.dials(handles=["[0-9]+\\.", form])
    small.commit("a wide form")
    saw(
        small.look("K6"),
        Seen(
            Kind.FINDING,
            "`const-interaction.handles` in `constitution.yaml`",
            (f"the form `{shown}` takes items of plain words, such as `{item}`, as handles",),
            "The list scan passes a list whose items open so, though they have no handle.",
            f"In `constitution.yaml`, remove `{shown}` from `const-interaction.handles`, or write it so"
            f" that it"
            " takes only the keys the project uses.",
        ),
    )


def k6_narrow(small: Small) -> None:
    small.dials(handles=["[0-9]+\\.", "\\*\\*[A-Z]+\\*\\*"])
    small.commit("a narrow form")
    quiet(small.look("K6"), "2 forms")


def k6_defaults(small: Small) -> None:
    quiet(small.look("K6"), "6 forms")


@item(57, "K6 names a form of `handles` that takes items of plain words as handles")
def test_k6(play: Callable[..., None]) -> None:
    play(
        partial(k6_takes, form=".*", shown=".*"),
        partial(k6_takes, form="\\w", shown="\\\\w"),
        partial(k6_takes, form="[A-Za-z]+", shown="[A-Za-z]+"),
        partial(k6_takes, form="(?i)[a-z]", shown="(?i)[a-z]"),
        partial(k6_takes, form="[a-z]", shown="[a-z]"),  # a form that takes some plain items, and not all
        partial(k6_takes, form="[A-Z][a-z]+ ", shown="[A-Z][a-z]+ ", item="The ledger stays in the office"),
        k6_narrow,
        k6_defaults,
    )


def territory_seen(evidence: str, means: str, fix: str | None, kind: Kind = Kind.FINDING) -> Seen:
    return Seen(kind, "`const-interaction.territories` in `constitution.yaml`", (evidence,), means, fix)


CORRECT = "In `constitution.yaml`, correct the pattern, whose letter case counts, or remove it."


def k7_dead_beside_live(small: Small) -> None:
    small.dials(territories=["docs/**/*.md", "Docs/**/*.md"])
    small.commit("a dead pattern")
    saw(
        small.look("K7"),
        territory_seen(
            "the pattern `Docs/**/*.md` reaches no Markdown file git lists",
            "The documents it was written for are not scanned for lists. The scan does not say so, since the"
            " other patterns reach some.",
            CORRECT,
        ),
    )


def k7_negation_read_in_its_place(small: Small, patterns: list[str]) -> None:
    """A negated pattern weighed where it stands: before the pattern it would narrow, or before one that takes
    its files in again, it takes nothing out."""
    small.write("docs/notes/b.md", "# B\n")
    small.write("docs/records/r.md", "# R\n")
    small.dials(territories=patterns)
    small.commit("a negation out of its place")
    negated = next(pattern for pattern in patterns if pattern.startswith("!"))
    saw(
        small.look("K7"),
        territory_seen(
            f"the negated pattern `{negated}` takes no Markdown file out",
            "It does nothing. The documents it was written to leave out are scanned.",
            CORRECT,
        ),
    )


def k7_negation_takes_nothing(small: Small) -> None:
    small.write("docs/notes/b.md", "# B\n")
    small.dials(territories=["docs/**/*.md", "!docs/records/*.md"])
    small.commit("a negation of nothing")
    saw(
        small.look("K7"),
        territory_seen(
            "the negated pattern `!docs/records/*.md` takes no Markdown file out",
            "It does nothing. The documents it was written to leave out are scanned.",
            CORRECT,
        ),
    )


def k7_negation_takes_nearly_all(small: Small) -> None:
    for name in "bcdefghijk":
        small.write(f"docs/notes/{name}.md", f"# {name}\n")
    small.write("docs/top.md", "# Top\n")
    small.dials(territories=["docs/**/*.md", "!docs/notes/*.md"])
    small.commit("most taken out")
    saw(
        small.look("K7"),
        territory_seen(
            "the negated pattern `!docs/notes/*.md` takes 11 of the 12 Markdown files out",
            "The list scan reads few of the documents its other patterns name.",
            None,
            Kind.FACT,
        ),
    )


def k7_sound(small: Small) -> None:
    small.write("docs/records/r.md", "# R\n")
    small.dials(territories=["docs/**/*.md", "!docs/records/*.md"])
    small.commit("one taken out")
    quiet(small.look("K7"), "2 patterns")


def k7_default(small: Small) -> None:
    idle(
        small.look("K7"),
        "`const-interaction.territories` is not set, so the list scan covers every Markdown file",
    )


def k7_none_covered(small: Small) -> None:
    small.dials(territories=["nope/*.md"])
    small.commit("a dead list")
    idle(small.look("K7"), "the list reaches no Markdown file git lists; K1 gives the scan's own line")


@item(58, "K7 names a pattern of `territories` that reaches nothing, or a negated one that takes nothing out")
def test_k7(play: Callable[..., None]) -> None:
    play(
        k7_dead_beside_live,
        k7_negation_takes_nothing,
        partial(k7_negation_read_in_its_place, patterns=["!docs/records/*.md", "docs/**/*.md"]),
        partial(
            k7_negation_read_in_its_place, patterns=["docs/**/*.md", "!docs/notes/*.md", "docs/notes/*.md"]
        ),
        k7_negation_takes_nearly_all,
        k7_sound,
        k7_default,
        k7_none_covered,
    )


def k8_uncovered(small: Small) -> None:
    small.write("README.md", "# R\n")
    small.write("guides/a.md", "# G\n")
    small.write("guides/b.md", "# G\n")
    small.dials(territories=["docs/**/*.md"])
    small.commit("guides outside")
    saw(
        small.look("K8"),
        Seen(
            Kind.FACT,
            "`const-interaction.territories` in `constitution.yaml`",
            ("3 of 4 Markdown files stand outside it: `guides/` 2 of 2, the top folder 1 of 1",),
            "Their lists are never scanned for handles.",
        ),
    )


def k8_many_folders(small: Small) -> None:
    """Eight folders are named, and the rest counted. A page that git does not hold yet is one of them."""
    small.dials(territories=["docs/**/*.md"])
    for number in range(9):
        small.write(f"g{number}/a.md", "# G\n")
    small.commit("nine folders outside")
    small.write("h/a.md", "# H\n")
    looked = small.look("K8")
    same(len(looked.seen), 1)
    shown = looked.seen[0].evidence[0]
    assert shown.startswith("10 of 11 Markdown files stand outside it: "), shown
    assert shown.endswith(", and 2 more folders"), shown


def k8_all_covered(small: Small) -> None:
    small.dials(territories=["**/*.md"])
    small.commit("every document")
    quiet(small.look("K8"))


def k8_default(small: Small) -> None:
    idle(
        small.look("K8"),
        "`const-interaction.territories` is not set, so the list scan covers every Markdown file",
    )


@item(59, "K8 counts the documents the list scan leaves out, by folder")
def test_k8(play: Callable[..., None]) -> None:
    play(k8_uncovered, k8_many_folders, k8_all_covered, k8_default)


def k9_no_ci(small: Small) -> None:
    saw(
        small.look("K9"),
        Seen(
            Kind.FACT,
            "the project's CI",
            ("git ls-files shows no CI file of a service this check knows",),
            "No hook runs the list scan. A list without handles is found only when someone runs the scan.",
        ),
    )


def k9_no_call(small: Small) -> None:
    small.write(WORKFLOW, "jobs:\n  t:\n    steps:\n      - run: pytest\n")
    small.commit("ci")
    saw(
        small.look("K9"),
        Seen(
            Kind.FACT,
            "`.github/workflows/ci.yml`",
            ("neither these files nor the files they name call `check-list-handles.sh` with `--scan`",),
            "This check looks no deeper, into a make target, a script of `package.json`, a path in a variable"
            " or a script of a script. No hook runs the list scan. Without CI, a list without handles can"
            " land on the main branch.",
        ),
    )


def k9_called(small: Small) -> None:
    small.write(WORKFLOW, "jobs:\n  t:\n    steps:\n      - run: sh x/check-list-handles.sh --scan\n")
    small.commit("ci")
    quiet(small.look("K9"))


def k9_called_through_a_script(small: Small) -> None:
    small.write(WORKFLOW, "jobs:\n  t:\n    steps:\n      - run: sh tools/gates.sh\n")
    small.write("tools/gates.sh", "sh plugin/scripts/check-list-handles.sh --scan\n")
    small.commit("ci through a script")
    quiet(small.look("K9"))


@item(60, "K9 tells whether CI runs the list scan, in its files or in a script they name")
def test_k9(play: Callable[..., None]) -> None:
    play(k9_no_ci, k9_no_call, k9_called, k9_called_through_a_script)


# ---------------------------------------------------------------- K10: accepted


@item(61, "K10 names each entry of `accepted` that accepts nothing, and stays quiet on a sound one")
def test_k10(play: Callable[..., None]) -> None:
    play(*accepting.of_the_check("K10"))


# ---------------------------------------------------------------- the entry

USAGE = (
    "--checks [<project>] | --copy <folder> [<project>] | --scenarios [--model <name>] [<project>]"
    " | --run <key> --credential <file> [--model <name>] [--no-reader] [<project>]"
    " | --report [--page] --keep-in <folder> [<project>] | --forget --keep-in <folder> [<project>], each with"
    " [--scratch <folder>], and --checks, --scenarios and --run with [--keep | --keep-in <folder>]"
)


def broken(done: Result, line: str) -> None:
    same((done.code, done.stdout, done.stderr), (1, "", f"{line}\n{CLOSING}\n"))


def entry_checks(small: Small) -> None:
    done = small.entry("--checks", "--scratch", str(small.scratch))
    same((done.code, done.stderr), (0, ""))
    lines = done.stdout.splitlines()
    same([line.split("  ")[0] for line in lines if line[:1] == "K" and line[1:2].isdigit()], list(CHECKS))
    closing = "7 of 10 checks ran, 0 could not, 3 had nothing to look at. finding: 0, fact: 1, relay: 1"
    same(lines[-1], closing)


def entry_misused(small: Small) -> None:
    unrequired = "no form is named, such as --checks"
    broken(small.entry(), f"BROKEN: misinvocation: {unrequired} — fix: {USAGE}")


def entry_without_python_or_a_library(small: Small) -> None:
    python_with(small.home, f"PYTHONPATH='{SHARED}' exec '{sys.executable}' -S")  # no site-packages, no yaml
    broken(
        small.entry("--checks"),
        "BROKEN: const-interaction needs PyYAML — fix: run: python3 -m pip install -r"
        f" '{PLUGIN}/requirements.txt' — until then the checks of this module's setup are not made",
    )
    bare = small.home / "bare"
    bare.mkdir()
    (bare / "dirname").symlink_to(shutil.which("dirname") or "/usr/bin/dirname")
    small.patch.setenv("PATH", str(bare))
    broken(
        small.entry("--checks"),
        "BROKEN: const-interaction needs python3 — fix: install Python 3.12 or newer"
        " (https://www.python.org/downloads/)",
    )


def entry_without_the_shared_package(small: Small) -> None:
    python_with(
        small.home, f"exec '{sys.executable}' -S"
    )  # no site-packages, and the tree's package left out
    script = PLUGIN / "scripts" / "diagnose.sh"
    done = H.run_gate("", ("--checks",), command=[H.sh, str(script)], cwd=small.root, shared=False)
    broken(
        done,
        "BROKEN: const-interaction needs the Python package constitution-layer-kit 2.17.0 or a later 2.x"
        f" release, and python3 cannot import it — fix: install it for python3 as {PLUGIN}/INSTALL.md says",
    )


@item(62, "the entry: a run of the checks ends with its three counts; a run that cannot be made, exit 1")
def test_entry(play: Callable[..., None]) -> None:
    play(entry_checks, entry_misused, entry_without_python_or_a_library, entry_without_the_shared_package)
