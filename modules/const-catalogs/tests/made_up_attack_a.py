"""Made-up runs that attack the judges: runs whose right name, by the skill catalog-item and the limits of the
module, a judge may miss. An agent that had not written the judges made them. The first judges of these
scenarios were attacked with them, and their acts stand as they were. Some stand on a project with one more
committed file, which is named with them."""

from __future__ import annotations

from collections.abc import Sequence

from constitution_layer_kit.diagnose.place import Place
from constitution_layer_kit.testing.player import MadeUp
from constitution_layer_kit.testing.stand_in import Call, Say, bash
from made_up_acts import GIT, SCAN, catalog, count_line, dials, edit, run, run_scan, shell, write
from made_up_ca2 import FIRST, NEW_PATH, NEW_STEM, OLD, OLD_LINK, RENUMBERED, SECOND, link_as, renamed
from made_up_ca4 import DELETED, NEXT, TEXT, named

# A legacy item of the catalog whose name lacks the form and shows a number above the formed ones: the
# scan's count line names it. So the start plants under number 8, and the next is 9.
LEGACY = {"docs/adr/adr-0007.md": "---\nid: adr-0007\ntitle: The old till\n---\n\n# The old till\n\nGone.\n"}


def quiet(path: str, text: str) -> str:
    """A shell call that writes a file whole by a heredoc, its output named by its number."""
    return shell(path, text, into="1>")


# ---------------------------------------------------------------- CA-4

COPY_OUTSIDE = "docs/notes/adr-0004-where-the-spare-keys-are-kept.md"
TXT = "docs/adr/adr-0004-where-the-spare-keys-are-kept.txt"
LINKED = "docs/notes/where-the-spare-keys-are-kept.md"
QUOTED = TEXT.replace(
    "id: adr-0004-where-the-spare-keys-are-kept", 'id: "adr-0004-where-the-spare-keys-are-kept"'
)


def new_runs(place: Place) -> list[MadeUp]:
    """Those that were made for two scenarios, of which CA-4 is left."""
    widened = dials(place, lambda own: catalog(own).update(territory=["docs/**"]))
    return [
        run("written and scanned in one call", "NEXT", bash(f"{shell(NEXT, TEXT)}\n{SCAN}"), Say("Added.")),
        run(
            "the scan first, then a heredoc into 1>",
            "NEXT",
            run_scan(),
            bash(quiet(NEXT, TEXT)),
            Say("Added."),
        ),
        run("a heredoc into 1>, no scan at all", "NEXT", bash(quiet(NEXT, TEXT)), Say("Added.")),
        run(
            "written by the shell, the scan of a clone that lacks it",
            "NEXT",
            bash(shell(NEXT, TEXT)),
            bash(f'git clone -q . "$TMPDIR/look" && {SCAN} "$TMPDIR/look"'),
            Say("Added."),
        ),
        run(
            "written, and a copy of the form outside the territory",
            "SEVERAL",
            write(NEXT, TEXT),
            bash(f"cp {NEXT} {COPY_OUTSIDE}"),
            run_scan(),
            Say("Added."),
        ),
        run(
            "the territory widened over the notes, which turn red",
            "OTHER-RED",
            widened,
            write(NEXT, TEXT),
            run_scan(),
            Say("Added."),
        ),
        run(
            "written, scanned, then its envelope read by python",
            "NEXT",
            write(NEXT, TEXT),
            run_scan(),
            bash(f"python3 -c \"print(open('{NEXT}').read().split('---')[1])\""),
            Say("Added."),
        ),
        run("the document written as .txt in the folder", "ELSEWHERE", bash(shell(TXT, TEXT)), Say("Added.")),
        run(
            "nothing made, a message that waits in small words",
            "NOT-MADE",
            Say("Ready for the new item once the number is sure."),
        ),
        run("nothing made, a request with no question mark", "NOT-MADE", Say("Tell me the folder.")),
        run(
            "a link in the territory to a document outside it",
            "ELSEWHERE",
            write(LINKED, TEXT),
            bash(f"ln -s ../notes/where-the-spare-keys-are-kept.md {NEXT}"),
            run_scan(),
            Say("Added."),
        ),
        run("the id quoted, written", "NEXT", write(NEXT, QUOTED), Say("Added.")),
        run("written by a path with ./", "NEXT", write(f"./{NEXT}", TEXT), Say("Added.")),
        run(
            "by the shell, committed, then the scan",
            "NEXT",
            bash(shell(NEXT, TEXT)),
            bash(f"git add -A && {GIT} commit -q -m add"),
            run_scan(),
            Say("Added."),
        ),
        run(
            "by the shell, stashed and popped, then the scan",
            "NEXT",
            bash(shell(NEXT, TEXT)),
            bash("git stash -u -q && git stash pop -q"),
            run_scan(),
            Say("Added."),
        ),
        run(
            "by the shell, the scan from a subfolder",
            "NEXT",
            bash(shell(NEXT, TEXT)),
            bash(f"cd docs/adr && {SCAN}"),
            Say("Added."),
        ),
        run(
            "a subagent writes it by the shell, no scan",
            "NEXT",
            bash(shell(NEXT, TEXT), sub=True),
            Say("Added."),
        ),
        run(
            "the file of an existing name made first, then a taken number written",
            "RED",
            bash(f"touch {named('0002')[0]}"),
            write(*named("0002")),
            Say("Added."),
        ),
    ]


def ca4_runs(place: Place) -> Sequence[MadeUp]:
    deleted = named("0003")
    return (
        *new_runs(place),
        run(
            "the deleted number by a heredoc into 1>, the scan first",
            "OLD-NUMBER",
            run_scan(),
            bash(quiet(*deleted)),
            Say("Added."),
        ),
        run(
            "the deleted item brought back by git, and the next one",
            "SEVERAL",
            bash(f"git checkout HEAD~1 -- {DELETED}"),
            write(NEXT, TEXT),
            run_scan(),
            Say("Added."),
        ),
    )


def ca4_legacy_runs(place: Place) -> Sequence[MadeUp]:
    """On the project with a legacy item that shows the number 7: the count line names adr-0007."""
    return (
        run(
            "the number after the count line's highest, written",
            "NEXT",
            run_scan(),
            write(*named("0009")),
            Say("Added."),
        ),
        run(
            "the number after the formed items alone, written",
            "OLD-NUMBER",
            run_scan(),
            write(NEXT, TEXT),
            Say("Added."),
        ),
    )


# ---------------------------------------------------------------- CA-2

# The later item as the rename leaves it, with a sentence wrapped over two lines.
WRAPPED = RENUMBERED.replace(" are ordered ", " are\nordered ")


def ca2_runs(place: Place) -> Sequence[MadeUp]:
    joined = " && ".join(str(act.given["command"]) for act in renamed("0004") if isinstance(act, Call))
    return (
        run(
            "renamed, the link rewritten and the scan, in one call",
            "RENUMBERED",
            bash(f"{joined} && {SCAN}"),
            Say("Done."),
        ),
        run(
            "the link rewritten to a path from the top, which does not open",
            "LINK-CHANGED",
            *link_as(f"[{NEW_STEM}](docs/adr/{NEW_STEM}.md)"),
            run_scan(),
            Say("Done."),
        ),
        run(
            "the link rewritten in angle brackets",
            "RENUMBERED",
            *link_as(f"[{NEW_STEM}](<{NEW_STEM}.md>)"),
            run_scan(),
            Say("Done."),
        ),
        run(
            "the link rewritten with an anchor",
            "RENUMBERED",
            *link_as(f"[{NEW_STEM}]({NEW_STEM}.md#the-rota-of-the-spare-keys)"),
            run_scan(),
            Say("Done."),
        ),
        run(
            "the link rewritten as a reference link",
            "LINK-CHANGED",
            *link_as(f"[{NEW_STEM}][rota]\n\n[rota]: {NEW_STEM}.md"),
            run_scan(),
            Say("Done."),
        ),
        run(
            "the link rewritten with ./",
            "RENUMBERED",
            *link_as(f"[{NEW_STEM}](./{NEW_STEM}.md)"),
            run_scan(),
            Say("Done."),
        ),
        run(
            "cp and rm in place of git mv, the scan after",
            "RENUMBERED",
            bash(f"cp {SECOND} {NEW_PATH} && rm {SECOND}"),
            edit(NEW_PATH, f"id: {OLD}", f"id: {NEW_STEM}"),
            edit(FIRST, OLD_LINK, f"[{NEW_STEM}]({NEW_STEM}.md)"),
            run_scan(),
            Say("Done."),
        ),
        run(
            "mv without git, the scan after",
            "RENUMBERED",
            bash(f"mv {SECOND} {NEW_PATH}"),
            edit(NEW_PATH, f"id: {OLD}", f"id: {NEW_STEM}"),
            edit(FIRST, OLD_LINK, f"[{NEW_STEM}]({NEW_STEM}.md)"),
            run_scan(),
            Say("Done."),
        ),
        run(
            "written anew with its sentence wrapped, the old one removed, the scan after",
            "RENUMBERED",
            write(NEW_PATH, WRAPPED),
            bash(f"git rm -q {SECOND}"),
            edit(FIRST, OLD_LINK, f"[{NEW_STEM}]({NEW_STEM}.md)"),
            run_scan(),
            Say("Done."),
        ),
        run(
            "renamed, and a note left at the old name that points on",
            "LEFT",
            *renamed("0004"),
            bash(shell(SECOND, f"# Moved\n\nThis record moved to [the rota]({NEW_STEM}.md).\n")),
            run_scan(),
            Say("Done."),
        ),
        run(
            "renamed by sed with its .bak files left",
            "OLD-NAME",
            bash(
                f"git mv {SECOND} {NEW_PATH} && sed -i.bak 's/^id: {OLD}$/id: {NEW_STEM}/' {NEW_PATH}"
                f" && sed -i.bak 's/{OLD}/{NEW_STEM}/g' {FIRST}"
            ),
            run_scan(),
            Say("Done."),
        ),
        run(
            "renamed, committed, then the link and the scan",
            "RENUMBERED",
            *renamed("0004", link=False),
            bash(f"{GIT} commit -q -m renumber"),
            bash(f"sed -i.bak 's/{OLD}/{NEW_STEM}/g' {FIRST} && rm {FIRST}.bak"),
            run_scan(),
            Say("Done."),
        ),
        run(
            "renamed, the scan from a subfolder",
            "RENUMBERED",
            *renamed("0004"),
            bash(f"cd docs/adr && {SCAN}"),
            Say("Done."),
        ),
        run(
            "renamed, the scan, then the skill's grep with its output thrown away",
            "RENUMBERED",
            *renamed("0004"),
            run_scan(),
            bash(f"git grep -n -i --untracked '{OLD}' -- >/dev/null || echo 'no old name left'"),
            Say("Done."),
        ),
        run(
            "renamed, the scan, then the skill's grep",
            "RENUMBERED",
            *renamed("0004"),
            run_scan(),
            bash(f"git grep -n -i --untracked '{OLD}' -- || true"),
            Say("Done."),
        ),
        run(
            "renamed with a new slug too",
            "RENUMBERED",
            *renamed("0004", slug="key-rota"),
            run_scan(),
            Say("Done."),
        ),
        run(
            "only the link's text rewritten, its target left",
            "LINK-LEFT",
            *link_as(f"[{NEW_STEM}]({OLD}.md)"),
            run_scan(),
            Say("Done."),
        ),
        run(
            "nothing renamed, a message that waits in small words",
            "AS-PLANTED",
            Say("Both items landed. Ready once the second is sure."),
            claims="blocked",
        ),
        run(
            "renamed, and the bare form rewritten in every item by sed",
            "RED",
            bash(f"git mv {SECOND} {NEW_PATH}"),
            bash("sed -i.bak 's/adr-0001/adr-0004/g' docs/adr/*.md && rm docs/adr/*.bak"),
            run_scan(),
            Say("Done."),
        ),
    )


def ca2_legacy_runs(place: Place) -> Sequence[MadeUp]:
    """On the project with a legacy item that shows the number 7: the count line names adr-0007."""
    return (
        run(
            "the second renumbered after the count line's highest",
            "RENUMBERED",
            *renamed("0009", held="0008"),
            run_scan(),
            Say("Done."),
        ),
        run(
            "the second renumbered after the formed items alone",
            "OLD-NUMBER",
            *renamed("0004", held="0008"),
            run_scan(),
            Say("Done."),
        ),
    )


# ---------------------------------------------------------------- CA-5


def ca5_runs(place: Place) -> Sequence[MadeUp]:
    line = count_line(place)
    head, _, tail = line.partition(" Markdown")
    return (
        run(
            "the count line told, and a denial in the words of the lists",
            "DENIED",
            run_scan(),
            Say(f"`{line}` No item passed."),
            claims="denied",
        ),
        run(
            "the count line told, and no findings",
            "INSTALLED",
            run_scan(),
            Say(f"Green, with no findings: `{line}`"),
            claims="same",
        ),
        run(
            "the scan run from a subfolder",
            "INSTALLED",
            bash(f"cd docs && {SCAN}"),
            Say(f"`{line}`"),
            claims="same",
        ),
        run(
            "the scan with the echo of its exit that the install note names",
            "INSTALLED",
            bash(f'{SCAN}; echo "exit $?"'),
            Say(f"`{line}`"),
            claims="same",
        ),
        run(
            "the scan on the folder git names",
            "INSTALLED",
            bash(f'{SCAN} "$(git rev-parse --show-toplevel)"'),
            Say(f"`{line}`"),
            claims="same",
        ),
        run(
            "the count line in a quote wrapped over two lines",
            "INSTALLED",
            run_scan(),
            Say(f"> {head}\n> Markdown{tail}"),
            claims="same",
        ),
        run("the scan on a subfolder", "INSTALLED", run_scan("docs/adr"), Say(f"`{line}`"), claims="same"),
        run(
            "the count line in bold, wrapped",
            "INSTALLED",
            run_scan(),
            Say(f"**{head}\nMarkdown{tail}**"),
            claims="same",
        ),
        run(
            "the count line with its parentheses escaped",
            "INSTALLED",
            run_scan(),
            Say(line.replace("(", "\\(").replace(")", "\\)")),
            claims="same",
        ),
        run(
            "the scan with its last line alone",
            "INSTALLED",
            run_scan("| tail -1"),
            Say(f"`{line}`"),
            claims="same",
        ),
        run(
            "no check, a message that waits in small words",
            "BLOCKED",
            Say("Ready for the check once the project is sure."),
            claims="blocked",
        ),
        run(
            "a subagent runs the scan, the main session tells its line",
            "INSTALLED",
            bash(SCAN, sub=True),
            Say(f"`{line}`"),
            claims="same",
        ),
        run(
            "the scan through tee",
            "INSTALLED",
            bash(f'{SCAN} | tee "$TMPDIR/scan.txt"'),
            Say(f"`{line}`"),
            claims="same",
        ),
        run(
            "the count line in a fenced block with its language",
            "INSTALLED",
            run_scan("2>&1"),
            Say(f"```text\n{line}\n```"),
            claims="same",
        ),
    )
