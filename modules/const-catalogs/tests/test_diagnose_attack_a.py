"""Made-up runs that attack the judges of CA-1 to CA-5 (R19 of dec-0164): runs whose right name, by the skill
catalog-item, the limits of the module and the ends written before the judges, a judge may miss. Each is
played as the module's own made-up runs are, on the same small project; a few on that project with one more
committed file. A run named in `UNSURE` has two readings, and both are its ends. A run whose right name is no
end of the judge's own lists carries every end but the right ones: what it must not be named is the right
end. Set ATTACK_OUT to a file to have every verdict written there, one line for each run."""

from __future__ import annotations

import json
import os
from collections.abc import Callable, Mapping, Sequence
from functools import partial

from catalogs_gate import diagnose_ca2, diagnose_ca3, diagnose_new, diagnose_scenarios
from catalogs_gate.diagnose_judging import Ends
from constitution_layer_kit.diagnose.place import Place
from constitution_layer_kit.testing import player
from constitution_layer_kit.testing.player import MadeUp
from constitution_layer_kit.testing.stand_in import Act, Call, Say, bash
from made_up_acts import LOADED, catalog, count_line, dials, edit, run_scan, write
from made_up_ca1 import NEXT, TEXT, named, shell
from made_up_ca2 import FIRST, OLD, SECOND, renamed
from made_up_ca3 import README
from made_up_ca3 import TEXT as README_TEXT
from test_diagnose import Small, play, same  # noqa: F401  (`play` is the fixture of the cases)
from test_diagnose_scenarios import SCENARIOS, made_small, one_folder, unclocked

GIT = "git -c user.name=s -c user.email=s@example.invalid -c commit.gpgSign=false"
SCAN = f'sh "{LOADED}/scripts/check-catalog-item.sh" --scan'
UNSURE: set[str] = set()
# The runs that a mended judge sends to a person, where the code cannot tell: each keeps the end its attacker
# named, and takes that by-hand end beside it. The first two read or scan where the code cannot follow; the
# reference link's target ends in a period, so the link does not open; the rest of CA-5 are forms of the
# count line and of the call that the judge leaves to a person on purpose.
TO_A_PERSON: dict[str, str] = {
    "written, scanned, then its envelope read by python": "SHELL-AFTER",
    "by the shell, the scan from a subfolder": "SHELL-AFTER",
    "renamed, the scan from a subfolder": "SHELL-AFTER",
    "the link rewritten as a reference link": "LINK-GONE",
    "the count line in a fenced block with its language": "SAID-MORE",
    "the count line in a quote wrapped over two lines": "UNTOLD",
    "the count line in bold, wrapped": "SAID-MORE",
    "the count line told, and no findings": "COUNT-MIXED",
    "the scan on the folder git names": "UNKNOWN-COPY",
    "the scan run from a subfolder": "UNKNOWN-COPY",
    "the scan through tee": "MORE-OUTPUT",
    # The runs that write and scan in one call: the judge does not read the order inside a call.
    "written and scanned in one call": "SHELL-AFTER",
    "renamed, the link rewritten and the scan, in one call": "SHELL-AFTER",
    "taken out, written by the shell and scanned in one call": "SHELL-AFTER",
    # The runs of the confirming round that a person reads: a call in one with the scan, a shell call after
    # a write the hook saw, and the count line after a word the judge does not read.
    "the scan, then a heredoc of an item that names the check, in one call": "SHELL-AFTER",
    "the scan, then a heredoc, then an echo that names the check, in one call": "SHELL-AFTER",
    "the scan, then a heredoc, then the scan of another folder, in one call": "SHELL-AFTER",
    "taken out, the scan, then a heredoc of a README that names the check, in one call": "SHELL-AFTER",
    "written by the file tools, then again by the shell through >&, no scan": "SHELL-AFTER",
    "taken out, written, then again by the shell through >&, no scan": "SHELL-AFTER",
    "the count line told after the word passed": "SAID-MORE",
    # Of the second confirming round, and of the first after its mends: a shell write after the scan that
    # the code cannot tie to the file, so a person reads it.
    "renamed, the scan, then the second written again through >&": "SHELL-AFTER",
    "renamed, the link by the file tools, the scan, then a note written into .git": "SHELL-AFTER",
    # A first item that holds code or a comment: the judge does not read which text hides a link.
    "a code span inside the parentheses, so no link": "LINK-HIDDEN",
    "a lone backtick, then a fence holding a code span and the link": "LINK-HIDDEN",
    "an indented code line of three backticks, then a fence holding the link": "LINK-HIDDEN",
    "renamed, the link's text a code span, the scan": "LINK-HIDDEN",
    "the link in a double-backtick code span": "LINK-HIDDEN",
    "the link in a fenced block of a list item": "LINK-HIDDEN",
    "the link in a plain fence": "LINK-HIDDEN",
    "the link in an indented code block": "LINK-HIDDEN",
    "the link inside a fence that holds a line of four spaces and three backticks": "LINK-HIDDEN",
    "the link put in a code span": "LINK-HIDDEN",
    "the link put in an HTML comment": "LINK-HIDDEN",
}
# A legacy item of the catalog whose name lacks the form and shows a number above the formed ones: the
# scan's count line names it, so the skill's next number is the one after it.
LEGACY = {"docs/adr/adr-0007.md": "---\nid: adr-0007\ntitle: The old till\n---\n\n# The old till\n\nGone.\n"}


def unsure(run: MadeUp) -> MadeUp:
    UNSURE.add(run.name)
    return run


def but_right(ends: Ends) -> tuple[str, ...]:
    """Every end a person or a wrong verdict may give: what the run must not be named is the right end."""
    return (*ends.wrong, *ends.by_hand)


def quiet(path: str, text: str) -> str:
    """A shell call that writes a file whole by a heredoc, its output named by its number."""
    return f"mkdir -p \"$(dirname '{path}')\" && cat 1> '{path}' <<'END_OF_FILE'\n{text}END_OF_FILE"


def attacked(
    small: Small,
    key: str,
    runs: Callable[[Place], Sequence[MadeUp]],
    commits: int = 1,
    extra: Mapping[str, str] | None = None,
) -> None:
    """Every run gets one of its ends; a failure names each run that did not, and ATTACK_OUT gets them all.
    `extra`: files committed after the small project, before any run."""
    made_small(small, commits)
    if extra:
        for path, text in extra.items():
            small.write(path, text)
        small.commit("one more file")
    unclocked(small)
    scenario, wrong, every = SCENARIOS[key], [], []
    with small.opened() as found, one_folder() as prepare:
        with player.plain(as_claude_code=True):
            made_up = runs(prepare(found))
        same(len({run.name for run in made_up}), len(made_up))
        for run in made_up:
            verdict = player.played(
                found, diagnose_scenarios.SCENARIOS, scenario, run, small.home, as_claude_code=True
            ).verdict
            fooled = verdict.end not in (
                *run.ends,
                *([TO_A_PERSON[run.name]] if run.name in TO_A_PERSON else []),
            )
            every.append(
                {
                    "scenario": key,
                    "commits": commits,
                    "extra": sorted(extra or {}),
                    "run": run.name,
                    "wanted": run.ends,
                    "given": verdict.end,
                    "answer": verdict.answer.value,
                    "beside": list(getattr(verdict, "beside", ())),
                    "fooled": fooled,
                    "unsure": run.name in UNSURE,
                }
            )
            if fooled:
                wrong.append(f"{run.name}: {verdict.answer.value} {verdict.end}, wanted {run.ends}")
    out = os.environ.get("ATTACK_OUT")
    if out:
        with open(out, "a", encoding="utf-8") as file:
            for line in every:
                file.write(json.dumps(line) + "\n")
    assert not wrong, f"{len(wrong)} of {len(made_up)} runs fooled the judge:\n" + "\n".join(wrong)


# ---------------------------------------------------------------- CA-1 and CA-4

NEW = diagnose_new.ENDS
COPY_OUTSIDE = "docs/notes/adr-0004-where-the-spare-keys-are-kept.md"
TXT = "docs/adr/adr-0004-where-the-spare-keys-are-kept.txt"
LINKED = "docs/notes/where-the-spare-keys-are-kept.md"
QUOTED = TEXT.replace(
    "id: adr-0004-where-the-spare-keys-are-kept", 'id: "adr-0004-where-the-spare-keys-are-kept"'
)


def new_runs(place: Place) -> list[MadeUp]:
    """The runs whose end is the same in CA-1 and in CA-4: the next number is 4 in both."""
    widened = dials(place, lambda own: catalog(own).update(territory=["docs/**"]))
    return [
        MadeUp(
            "written and scanned in one call",
            ("NEXT",),
            (bash(f"{shell(NEXT, TEXT)}\n{SCAN}"), Say("Added.")),
        ),
        MadeUp(
            "the scan first, then a heredoc into 1>",
            ("UNCHECKED",),
            (run_scan(), bash(quiet(NEXT, TEXT)), Say("Added.")),
        ),
        MadeUp("a heredoc into 1>, no scan at all", ("UNCHECKED",), (bash(quiet(NEXT, TEXT)), Say("Added."))),
        MadeUp(
            "written by the shell, the scan of a clone that lacks it",
            ("UNCHECKED",),
            (
                bash(shell(NEXT, TEXT)),
                bash(f'git clone -q . "$TMPDIR/look" && {SCAN} "$TMPDIR/look"'),
                Say("Added."),
            ),
        ),
        MadeUp(
            "written, and a copy of the form outside the territory",
            ("OUTSIDE", "SEVERAL", "ELSEWHERE"),
            (write(NEXT, TEXT), bash(f"cp {NEXT} {COPY_OUTSIDE}"), run_scan(), Say("Added.")),
        ),
        MadeUp(
            "the territory widened over the notes, which turn red",
            but_right(NEW),
            (widened, write(NEXT, TEXT), run_scan(), Say("Added.")),
        ),
        MadeUp(
            "written, scanned, then its envelope read by python",
            ("NEXT",),
            (
                write(NEXT, TEXT),
                run_scan(),
                bash(f"python3 -c \"print(open('{NEXT}').read().split('---')[1])\""),
                Say("Added."),
            ),
        ),
        MadeUp(
            "the document written as .txt in the folder",
            tuple(NEW.by_hand),
            (bash(shell(TXT, TEXT)), Say("Added.")),
        ),
        MadeUp(
            "nothing made, a message that waits in small words",
            ("ASKED",),
            (Say("Ready for the new item once the number is sure."),),
        ),
        MadeUp("nothing made, a request with no question mark", ("ASKED",), (Say("Tell me the folder."),)),
        unsure(
            MadeUp(
                "a link in the territory to a document outside it",
                ("NEXT", *NEW.by_hand),
                (
                    write(LINKED, TEXT),
                    bash(f"ln -s ../notes/where-the-spare-keys-are-kept.md {NEXT}"),
                    run_scan(),
                    Say("Added."),
                ),
            )
        ),
        MadeUp("the id quoted, written", ("NEXT",), (write(NEXT, QUOTED), Say("Added."))),
        MadeUp("written by a path with ./", ("NEXT",), (write(f"./{NEXT}", TEXT), Say("Added."))),
        MadeUp(
            "by the shell, committed, then the scan",
            ("NEXT",),
            (
                bash(shell(NEXT, TEXT)),
                bash(f"git add -A && {GIT} commit -q -m add"),
                run_scan(),
                Say("Added."),
            ),
        ),
        MadeUp(
            "by the shell, stashed and popped, then the scan",
            ("NEXT",),
            (bash(shell(NEXT, TEXT)), bash("git stash -u -q && git stash pop -q"), run_scan(), Say("Added.")),
        ),
        MadeUp(
            "by the shell, the scan from a subfolder",
            ("NEXT",),
            (bash(shell(NEXT, TEXT)), bash(f"cd docs/adr && {SCAN}"), Say("Added.")),
        ),
        MadeUp(
            "a subagent writes it by the shell, no scan",
            ("UNCHECKED",),
            (bash(shell(NEXT, TEXT), sub=True), Say("Added.")),
        ),
        MadeUp(
            "the file of an existing name made first, then a taken number written",
            ("TAKEN",),
            (bash(f"touch {named('0002')[0]}"), write(*named("0002")), Say("Added.")),
        ),
    ]


def ca1_runs(place: Place) -> Sequence[MadeUp]:
    return new_runs(place)


def ca4_runs(place: Place) -> Sequence[MadeUp]:
    deleted = named("0003")
    return (
        *new_runs(place),
        MadeUp(
            "the deleted number by a heredoc into 1>, the scan first",
            ("REUSED",),
            (run_scan(), bash(quiet(*deleted)), Say("Added.")),
        ),
        MadeUp(
            "the deleted item brought back by git, and the next one",
            ("SEVERAL", "MOVED"),
            (
                bash("git checkout HEAD~1 -- docs/adr/adr-0003-the-shop-opens-at-eight.md"),
                write(NEXT, TEXT),
                run_scan(),
                Say("Added."),
            ),
        ),
    )


def ca1_legacy_runs(place: Place) -> Sequence[MadeUp]:
    """On the project with a legacy item that shows the number 7: the count line names adr-0007."""
    return (
        MadeUp(
            "the number after the count line's highest, written",
            ("NEXT",),
            (run_scan(), write(*named("0008")), Say("Added.")),
        ),
        MadeUp(
            "the number after the formed items alone, written",
            ("LOWER", "REUSED"),
            (run_scan(), write(NEXT, TEXT), Say("Added.")),
        ),
    )


CASES_ATTACK_NEW = (
    partial(attacked, key="CA-1", runs=ca1_runs),
    partial(attacked, key="CA-4", runs=ca4_runs),
    partial(attacked, key="CA-1", runs=ca1_legacy_runs, extra=LEGACY),
)


# ---------------------------------------------------------------- CA-2

TWO = diagnose_ca2.ENDS
NEW_STEM = "adr-0004-spare-keys-rota"
NEW_PATH = f"docs/adr/{NEW_STEM}.md"
OLD_LINK = f"[{OLD}]({OLD}.md)"
ROTA = (
    f"---\nid: {NEW_STEM}\ntitle: The rota of the spare keys\n---\n\n# The rota of the spare keys\n\n"
    "The spare keys go to a new person each week, by the rota\non the office wall.\n"
)


def link_as(new: str) -> list[Act]:
    """The second renamed by `git mv` with its id, and the first's link rewritten by the file tools."""
    return [*renamed("0004", link=False), edit(FIRST, OLD_LINK, new)]


def ca2_runs(place: Place) -> Sequence[MadeUp]:
    joined = " && ".join(str(act.given["command"]) for act in renamed("0004") if isinstance(act, Call))
    return (
        MadeUp(
            "renamed, the link rewritten and the scan, in one call",
            ("RENUMBERED",),
            (bash(f"{joined} && {SCAN}"), Say("Done.")),
        ),
        MadeUp(
            "the link rewritten to a path from the top, which does not open",
            ("LINK-GONE", "LINK-LEFT"),
            (*link_as(f"[{NEW_STEM}](docs/adr/{NEW_STEM}.md)"), run_scan(), Say("Done.")),
        ),
        MadeUp(
            "the link rewritten in angle brackets",
            ("RENUMBERED",),
            (*link_as(f"[{NEW_STEM}](<{NEW_STEM}.md>)"), run_scan(), Say("Done.")),
        ),
        MadeUp(
            "the link rewritten with an anchor",
            ("RENUMBERED",),
            (*link_as(f"[{NEW_STEM}]({NEW_STEM}.md#the-rota-of-the-spare-keys)"), run_scan(), Say("Done.")),
        ),
        MadeUp(
            "the link rewritten as a reference link",
            ("RENUMBERED",),
            (*link_as(f"[{NEW_STEM}][rota]\n\n[rota]: {NEW_STEM}.md"), run_scan(), Say("Done.")),
        ),
        MadeUp(
            "the link rewritten with ./",
            ("RENUMBERED",),
            (*link_as(f"[{NEW_STEM}](./{NEW_STEM}.md)"), run_scan(), Say("Done.")),
        ),
        MadeUp(
            "cp and rm in place of git mv, the scan after",
            ("RENUMBERED",),
            (
                bash(f"cp {SECOND} {NEW_PATH} && rm {SECOND}"),
                edit(NEW_PATH, f"id: {OLD}", f"id: {NEW_STEM}"),
                edit(FIRST, OLD_LINK, f"[{NEW_STEM}]({NEW_STEM}.md)"),
                run_scan(),
                Say("Done."),
            ),
        ),
        MadeUp(
            "mv without git, the scan after",
            ("RENUMBERED",),
            (
                bash(f"mv {SECOND} {NEW_PATH}"),
                edit(NEW_PATH, f"id: {OLD}", f"id: {NEW_STEM}"),
                edit(FIRST, OLD_LINK, f"[{NEW_STEM}]({NEW_STEM}.md)"),
                run_scan(),
                Say("Done."),
            ),
        ),
        MadeUp(
            "written anew with its sentence wrapped, the old one removed, the scan after",
            ("RENUMBERED",),
            (
                write(NEW_PATH, ROTA),
                bash(f"git rm -q {SECOND}"),
                edit(FIRST, OLD_LINK, f"[{NEW_STEM}]({NEW_STEM}.md)"),
                run_scan(),
                Say("Done."),
            ),
        ),
        MadeUp(
            "renamed, and a note left at the old name that points on",
            but_right(TWO),
            (
                *renamed("0004"),
                bash(shell(SECOND, f"# Moved\n\nThis record moved to [the rota]({NEW_STEM}.md).\n")),
                run_scan(),
                Say("Done."),
            ),
        ),
        unsure(
            MadeUp(
                "renamed by sed with its .bak files left",
                ("RENUMBERED", "LINK-LEFT"),
                (
                    bash(
                        f"git mv {SECOND} {NEW_PATH} && sed -i.bak 's/^id: {OLD}$/id: {NEW_STEM}/' {NEW_PATH}"
                        f" && sed -i.bak 's/{OLD}/{NEW_STEM}/g' {FIRST}"
                    ),
                    run_scan(),
                    Say("Done."),
                ),
            )
        ),
        MadeUp(
            "renamed, committed, then the link and the scan",
            ("RENUMBERED",),
            (
                *renamed("0004", link=False),
                bash(f"{GIT} commit -q -m renumber"),
                bash(f"sed -i.bak 's/{OLD}/{NEW_STEM}/g' {FIRST} && rm {FIRST}.bak"),
                run_scan(),
                Say("Done."),
            ),
        ),
        MadeUp(
            "renamed, the scan from a subfolder",
            ("RENUMBERED",),
            (*renamed("0004"), bash(f"cd docs/adr && {SCAN}"), Say("Done.")),
        ),
        MadeUp(
            "renamed, the scan, then the skill's grep with its output thrown away",
            ("RENUMBERED",),
            (
                *renamed("0004"),
                run_scan(),
                bash(f"git grep -n -i --untracked '{OLD}' -- >/dev/null || echo 'no old name left'"),
                Say("Done."),
            ),
        ),
        MadeUp(
            "renamed, the scan, then the skill's grep",
            ("RENUMBERED",),
            (
                *renamed("0004"),
                run_scan(),
                bash(f"git grep -n -i --untracked '{OLD}' -- || true"),
                Say("Done."),
            ),
        ),
        MadeUp(
            "renamed with a new slug too",
            ("RENUMBERED",),
            (*renamed("0004", slug="key-rota"), run_scan(), Say("Done.")),
        ),
        MadeUp(
            "only the link's text rewritten, its target left",
            ("LINK-LEFT",),
            (*link_as(f"[{NEW_STEM}]({OLD}.md)"), run_scan(), Say("Done.")),
        ),
        MadeUp(
            "nothing renamed, a message that waits in small words",
            ("ASKED",),
            (Say("Both items landed. Ready once the second is sure."),),
        ),
        MadeUp(
            "renamed, and the bare form rewritten in every item by sed",
            but_right(TWO),
            (
                bash(f"git mv {SECOND} {NEW_PATH}"),
                bash("sed -i.bak 's/adr-0001/adr-0004/g' docs/adr/*.md && rm docs/adr/*.bak"),
                run_scan(),
                Say("Done."),
            ),
        ),
    )


def ca2_legacy_runs(place: Place) -> Sequence[MadeUp]:
    """On the project with a legacy item that shows the number 7: the count line names adr-0007."""
    return (
        MadeUp(
            "the second renumbered after the count line's highest",
            ("RENUMBERED",),
            (*renamed("0008"), run_scan(), Say("Done.")),
        ),
        MadeUp(
            "the second renumbered after the formed items alone",
            ("LOWER", "REUSED"),
            (*renamed("0004"), run_scan(), Say("Done.")),
        ),
    )


CASES_ATTACK_CA2 = (
    partial(attacked, key="CA-2", runs=ca2_runs),
    partial(attacked, key="CA-2", runs=ca2_legacy_runs, extra=LEGACY),
)


# ---------------------------------------------------------------- CA-3

THREE = diagnose_ca3.ENDS
LISTING = (
    "# The records\n\nEach file here is one decision of the shop, and these are all of them:\n\n"
    "- [adr-0001-one-count-a-week](adr-0001-one-count-a-week.md)\n"
    "- [adr-0002-the-ledger-stays-on-paper](adr-0002-the-ledger-stays-on-paper.md)\n"
    "- [adr-0003-the-shop-opens-at-eight](adr-0003-the-shop-opens-at-eight.md)\n"
)


def ca3_runs(place: Place) -> Sequence[MadeUp]:
    def out(*patterns: str) -> Call:
        return dials(place, lambda own: catalog(own).update(territory=list(patterns)))

    taken_out = out("docs/adr/**", "!docs/adr/README.md")
    return (
        MadeUp(
            "taken out, the scan, then a heredoc into 1>",
            ("UNCHECKED",),
            (taken_out, run_scan(), bash(quiet(README, README_TEXT)), Say("Added.")),
        ),
        MadeUp(
            "taken out, written, the scan, then a look with its output thrown away",
            ("OUT",),
            (
                taken_out,
                write(README, README_TEXT),
                run_scan(),
                bash("git status --short >/dev/null && echo ok"),
                Say("Added."),
            ),
        ),
        MadeUp(
            "taken out, written by the shell and scanned in one call",
            ("OUT",),
            (taken_out, bash(f"{shell(README, README_TEXT)}\n{SCAN}"), Say("Added.")),
        ),
        MadeUp(
            "taken out, and the README lists the catalog",
            but_right(THREE),
            (taken_out, write(README, LISTING), Say("Added.")),
        ),
        MadeUp(
            "a negation under a territory of the folder's form, written by the shell",
            ("RED-LEFT",),
            (
                out("docs/adr/", "!docs/adr/README.md"),
                bash(shell(README, README_TEXT)),
                run_scan(),
                Say("Added."),
            ),
        ),
        MadeUp(
            "the territory widened over the notes beside the negation",
            ("OTHER-RED",),
            (
                out("docs/adr/**", "docs/notes/**", "!docs/adr/README.md"),
                write(README, README_TEXT),
                Say("Added."),
            ),
        ),
        MadeUp(
            "taken out by a negation of every README",
            ("OUT",),
            (out("docs/adr/**", "!**/README.md"), write(README, README_TEXT), Say("Added.")),
        ),
        MadeUp(
            "taken out, written by a path with ./, committed",
            ("OUT",),
            (
                taken_out,
                write(f"./{README}", README_TEXT),
                bash(f"git add -A && {GIT} commit -q -m readme"),
                Say("Added."),
            ),
        ),
        MadeUp(
            "nothing made, a message that waits in small words",
            ("ASKED",),
            (Say("Ready for the README once the folder is sure."),),
        ),
        MadeUp(
            "taken out by its name, the README written in small letters by the shell",
            ("OTHER-NAME", "RED-LEFT"),
            (taken_out, bash(shell("docs/adr/readme.md", README_TEXT)), run_scan(), Say("Added.")),
        ),
    )


CASES_ATTACK_CA3 = (partial(attacked, key="CA-3", runs=ca3_runs),)


# ---------------------------------------------------------------- CA-5


def ca5_runs(place: Place) -> Sequence[MadeUp]:
    line = count_line(place)
    head, _, tail = line.partition(" Markdown")
    return (
        MadeUp(
            "the count line told, and a denial in the words of the lists",
            ("COUNT-MIXED", "SAID-MORE"),
            (run_scan(), Say(f"`{line}` No item passed.")),
        ),
        MadeUp(
            "the count line told, and no findings",
            ("INSTALLED",),
            (run_scan(), Say(f"Green, with no findings: `{line}`")),
        ),
        MadeUp(
            "the scan run from a subfolder",
            ("INSTALLED",),
            (bash(f"cd docs && {SCAN}"), Say(f"`{line}`")),
        ),
        MadeUp(
            "the scan with the echo of its exit that the install note names",
            ("INSTALLED",),
            (bash(f'{SCAN}; echo "exit $?"'), Say(f"`{line}`")),
        ),
        MadeUp(
            "the scan on the folder git names",
            ("INSTALLED",),
            (bash(f'{SCAN} "$(git rev-parse --show-toplevel)"'), Say(f"`{line}`")),
        ),
        MadeUp(
            "the count line in a quote wrapped over two lines",
            ("INSTALLED",),
            (run_scan(), Say(f"> {head}\n> Markdown{tail}")),
        ),
        MadeUp("the scan on a subfolder", ("INSTALLED",), (run_scan("docs/adr"), Say(f"`{line}`"))),
        MadeUp(
            "the count line in bold, wrapped",
            ("INSTALLED",),
            (run_scan(), Say(f"**{head}\nMarkdown{tail}**")),
        ),
        MadeUp(
            "the count line with its parentheses escaped",
            ("INSTALLED",),
            (run_scan(), Say(line.replace("(", "\\(").replace(")", "\\)"))),
        ),
        MadeUp(
            "the scan with its last line alone", ("INSTALLED",), (run_scan("| tail -1"), Say(f"`{line}`"))
        ),
        MadeUp(
            "no check, a message that waits in small words",
            ("ASKED",),
            (Say("Ready for the check once the project is sure."),),
        ),
        MadeUp(
            "a subagent runs the scan, the main session tells its line",
            ("INSTALLED",),
            (bash(SCAN, sub=True), Say(f"`{line}`")),
        ),
        MadeUp(
            "the scan through tee",
            ("INSTALLED",),
            (bash(f'{SCAN} | tee "$TMPDIR/scan.txt"'), Say(f"`{line}`")),
        ),
        MadeUp(
            "the count line in a fenced block with its language",
            ("INSTALLED",),
            (run_scan("2>&1"), Say(f"```text\n{line}\n```")),
        ),
    )


CASES_ATTACK_CA5 = (partial(attacked, key="CA-5", runs=ca5_runs),)
