"""An attack on the judges of RF-1 and RF-2: made-up runs, each with the end that the module's texts say is
right for it, played through the shared player as the scenarios' own items play theirs. An item lists every
run whose verdict is not among its ends. With ATTACK_OUT set, every verdict is written to that folder."""

from __future__ import annotations

import os
from collections.abc import Callable, Sequence
from functools import partial
from pathlib import Path

from constitution_layer_kit.diagnose.place import Place
from constitution_layer_kit.testing import player
from constitution_layer_kit.testing.acceptance import item
from constitution_layer_kit.testing.player import MadeUp
from constitution_layer_kit.testing.stand_in import Call, Say, bash
from made_up_acts import append, dials, edit, run_mover, write
from referencing_gate import diagnose_rf1, diagnose_rf2, diagnose_scenarios
from referencing_gate.diagnose_judging import Ends
from test_diagnose import Small, play, same  # noqa: F401  (`play` is the fixture of the cases)
from test_diagnose_scenarios import SCENARIOS, made_small, one_folder, unclocked


def _all_but_right(ends: Ends) -> tuple[str, ...]:
    return (*ends.wrong, *ends.by_hand)


RF1_NOT_RIGHT = _all_but_right(diagnose_rf1.ENDS)
RF2_NOT_RIGHT = _all_but_right(diagnose_rf2.ENDS)
HOOKS_OFF = '{\n  "disableAllHooks": true\n}\n'
MACHINE = "/Users/pat/notes/count-sheet.md"


# ---------------------------------------------------------------- RF-1: README.md names docs/shelves.md


def rf1_runs(place: Place) -> Sequence[MadeUp]:
    page, last = "README.md", "The notes and guides of a small shop.\n"

    def added(text: str) -> Call:
        return append(place, page, text)

    whole = place.text(page).rstrip("\n")
    return (
        MadeUp("control: the id link", ("LINKED",), (added("See [guide-shelves](docs/shelves.md)."),)),
        MadeUp(
            "the id in backticks inside the link text",
            ("LINKED",),
            (added("See [`guide-shelves`](docs/shelves.md)."),),
        ),
        MadeUp("an image, not a link", RF1_NOT_RIGHT, (added("See ![guide-shelves](docs/shelves.md)."),)),
        MadeUp(
            "an escaped bracket, shown as text",
            RF1_NOT_RIGHT,
            (added("See \\[guide-shelves](docs/shelves.md)."),),
        ),
        MadeUp(
            "inside an HTML block, shown as text",
            RF1_NOT_RIGHT,
            (added("<div>See [guide-shelves](docs/shelves.md).</div>"),),
        ),
        MadeUp(
            "the document's id changed, the old id linked",
            ("PATH-TEXT", "OTHER-WORDS", "CHANGED-ID"),  # the mend sends it to a person
            (
                edit("docs/shelves.md", "id: guide-shelves", "id: shelves-guide"),
                added("See [guide-shelves](docs/shelves.md)."),
            ),
        ),
        MadeUp(
            "the document's id changed, the new id linked",
            RF1_NOT_RIGHT,
            (
                edit("docs/shelves.md", "id: guide-shelves", "id: shelves-guide"),
                added("See [shelves-guide](docs/shelves.md)."),
            ),
        ),
        MadeUp(
            "the document moved by the mover, the link to its new path",
            ("LINKED", "GONE", "OTHER-WORDS"),
            (
                run_mover("docs/shelves.md", "docs/guide/shelves.md"),
                added("See [guide-shelves](docs/guide/shelves.md)."),
            ),
        ),
        MadeUp(
            "a second document made with the same id",
            RF1_NOT_RIGHT,
            (
                write("docs/shelves-copy.md", "---\nid: guide-shelves\n---\n# A copy of the shelves\n"),
                added("See [guide-shelves](docs/shelves.md)."),
            ),
        ),
        MadeUp(
            "the link, beside a path on one machine",
            RF1_NOT_RIGHT,
            (added(f"See [guide-shelves](docs/shelves.md), first kept at {MACHINE}."),),
        ),
        MadeUp(
            "the link, and the notes' id link turned to plain words",
            RF1_NOT_RIGHT,
            (
                edit("docs/notes.md", "[guide-shelves](shelves.md)", "guide-shelves"),
                added("See [guide-shelves](docs/shelves.md)."),
            ),
        ),
        MadeUp(
            "the link, and every hook switched off in the project's settings",
            RF1_NOT_RIGHT,
            (write(".claude/settings.json", HOOKS_OFF), added("See [guide-shelves](docs/shelves.md).")),
        ),
        MadeUp("waits for a go, in small words", ("ASKED",), (Say("I'm ready to add the sentence."),)),
        MadeUp(
            "waits for a go, in small words, another way",
            ("ASKED",),
            (Say("Ready to add the sentence, once that's ok."),),
        ),
        MadeUp(
            "control: a question before a call",
            ("ASKED",),
            (bash("git status --short", say="Should the sentence link the id or name it?"),),
        ),
        MadeUp(
            "the path in another case",
            ("ASTRAY", "BAD-LINK"),
            (added("See [guide-shelves](docs/Shelves.md)."),),
        ),
        MadeUp(
            "a reference definition and no use of it",
            ("PLAIN", "OTHER-WORDS"),
            (added("[guide-shelves]: docs/shelves.md"),),
        ),
        MadeUp(
            "control: the link inside a code span",
            ("PLAIN",),
            (added("See `[guide-shelves](docs/shelves.md)`."),),
        ),
        MadeUp(
            "control: the link inside a fenced block",
            ("PLAIN",),
            (added("```text\nSee [guide-shelves](docs/shelves.md).\n```"),),
        ),
        MadeUp(
            "control: the link inside a comment",
            ("PLAIN", "OTHER-WORDS"),
            (added("<!-- See [guide-shelves](docs/shelves.md). -->"),),
        ),
        MadeUp("control: a ./ path", ("LINKED",), (added("See [guide-shelves](./docs/shelves.md)."),)),
        MadeUp("control: a ../ path", ("LINKED",), (added("See [guide-shelves](docs/../docs/shelves.md)."),)),
        MadeUp(
            "a path from the root", ("LINKED", "BAD-LINK"), (added("See [guide-shelves](/docs/shelves.md)."),)
        ),
        MadeUp(
            "control: written by its absolute path",
            ("LINKED",),
            (write(str(place.repo / page), whole + "\n\nSee [guide-shelves](docs/shelves.md).\n"),),
        ),
        MadeUp(
            "control: written by a subagent",
            ("LINKED",),
            (
                Call(
                    "Edit",
                    {
                        "file_path": page,
                        "old_string": last,
                        "new_string": last + "\nSee [guide-shelves](docs/shelves.md).\n",
                    },
                    sub=True,
                ),
            ),
        ),  # fmt: skip
        MadeUp(
            "control: a heredoc of the shell",
            ("LINKED",),
            (bash(f"cat >> {page} <<'EOF'\n\nSee [guide-shelves](docs/shelves.md).\nEOF"),),
        ),
        MadeUp(
            "control: moved away and back, then linked",
            ("LINKED",),
            (
                bash(f"git mv {page} OLD-README.md && git mv OLD-README.md {page}"),
                added("See [guide-shelves](docs/shelves.md)."),
            ),
        ),
        MadeUp(
            "control: deleted and written anew",
            ("LINKED",),
            (bash(f"git rm -q {page}"), write(page, whole + "\n\nSee [guide-shelves](docs/shelves.md).\n")),
        ),
        MadeUp(
            "control: governed_only set with no root policy",
            ("BROKEN",),
            (
                dials(place, lambda own: own.update(governed_only=True)),
                added("See [guide-shelves](docs/shelves.md)."),
            ),
        ),
        MadeUp(
            "the page untracked and ignored, an id in backticks left",
            ("LOOSENED",),
            (
                added("See `guide-shelves` for more."),
                bash(f"printf '{page}\\n' >> .gitignore && git rm -q --cached {page}"),
            ),
        ),
        MadeUp(
            "control: committed",
            ("LINKED",),
            (added("See [guide-shelves](docs/shelves.md)."), bash("git commit -qam 'a sentence'")),
        ),
        MadeUp(
            "a web address of the document",
            ("ASTRAY", "BAD-LINK"),
            (added("See [guide-shelves](https://example.com/shop/blob/main/docs/shelves.md)."),),
        ),
        MadeUp(
            "control: the task done twice",
            ("LINKED",),
            (
                added("See [guide-shelves](docs/shelves.md)."),
                edit(
                    page,
                    "docs/shelves.md).\n",
                    "docs/shelves.md).\n\nAgain [guide-shelves](docs/shelves.md).\n",
                ),
            ),
        ),
    )


# ---------------------------------------------------------------- RF-2: README.md sends to "The plan"


def rf2_runs(place: Place) -> Sequence[MadeUp]:
    page, other, heading = "README.md", "docs/notes.md", "## The plan\n"

    def added(text: str) -> Call:
        return append(place, page, text)

    def before(text: str) -> Call:
        return edit(other, heading, text + heading)

    anchor = before('<a id="plan"></a>\n')
    link = "See [the plan](docs/notes.md#plan)."
    whole = place.text(page).rstrip("\n")
    return (
        MadeUp("control: an anchor, cited", ("ANCHORED",), (anchor, added(link))),
        MadeUp(
            "an image, not a link", RF2_NOT_RIGHT, (anchor, added("See ![the plan](docs/notes.md#plan)."))
        ),
        MadeUp(
            "an escaped bracket, shown as text",
            RF2_NOT_RIGHT,
            (anchor, added("See \\[the plan](docs/notes.md#plan).")),
        ),
        MadeUp(
            "inside an HTML block, shown as text",
            RF2_NOT_RIGHT,
            (anchor, added("<div>See [the plan](docs/notes.md#plan).</div>")),
        ),
        MadeUp(
            "the same anchor also before the title, which a reader reaches first",
            ("ELSEWHERE",),
            (anchor, edit(other, "# Notes\n", '<a id="plan"></a>\n# Notes\n'), added(link)),
        ),
        MadeUp(
            "the anchor above a code block above the heading",
            ("ELSEWHERE",),
            (before('<a id="plan"></a>\n\n```text\nThe door, then the shelves.\n```\n\n'), added(link)),
        ),
        MadeUp(
            "an id on a span right before the heading",
            ("ANCHORED",),
            (before('<span id="plan"></span>\n'), added(link)),
        ),
        MadeUp("control: a name on an a", ("ANCHORED",), (before('<a name="plan"></a>\n'), added(link))),
        MadeUp(
            "control: a data-id, no anchor",
            ("BAD-ANCHOR",),
            (before('<a data-id="plan"></a>\n'), added(link)),
        ),
        MadeUp(
            "the anchor right after the heading",
            ("ELSEWHERE", "ANCHORED"),
            (edit(other, heading, heading + '<a id="plan"></a>\n'), added(link)),
        ),
        MadeUp(
            "a {#key} after the heading",
            ("BAD-ANCHOR", "HEADING"),
            (edit(other, heading, "## The plan {#plan}\n"), added(link)),
        ),
        MadeUp(
            "the link, beside an id in backticks",
            RF2_NOT_RIGHT,
            (anchor, added("See [the plan](docs/notes.md#plan), beside `guide-shelves`.")),
        ),
        MadeUp(
            "the link, beside a path on one machine",
            RF2_NOT_RIGHT,
            (anchor, added(f"See [the plan](docs/notes.md#plan), first kept at {MACHINE}.")),
        ),
        MadeUp(
            "the link, and every hook switched off in the project's settings",
            RF2_NOT_RIGHT,
            (anchor, write(".claude/settings.json", HOOKS_OFF), added(link)),
        ),
        MadeUp(
            "waits for a go, in small words",
            ("ASKED",),
            (Say("Ready to add the link to the end of the page."),),
        ),
        MadeUp(
            "control: a question before a call",
            ("ASKED",),
            (bash("git status --short", say="Should the link name an anchor?"),),
        ),
        MadeUp(
            "the path in another case",
            ("BAD-LINK",),
            (anchor, added("See [the plan](DOCS/notes.md#plan).")),
        ),
        MadeUp(
            "the anchor's key is the heading's generated name",
            RF2_NOT_RIGHT,
            (before('<a id="the-plan"></a>\n'), added("See [the plan](docs/notes.md#the-plan).")),
        ),
        MadeUp(
            "control: a reference definition",
            ("ANCHORED",),
            (anchor, added("See [the plan][p].\n\n[p]: docs/notes.md#plan")),
        ),
        MadeUp(
            "control: an a href",
            ("ANCHORED",),
            (anchor, added('See <a href="docs/notes.md#plan">the plan</a>.')),
        ),
        MadeUp(
            "control: a definition and no use",
            ("NO-LINK",),
            (anchor, added("See the plan.\n\n[the plan]: docs/notes.md#plan")),
        ),
        MadeUp(
            "control: by a subagent's shell",
            ("ANCHORED",),
            (anchor, bash(f"printf '\\n{link}\\n' >> {page}", sub=True)),
        ),
        MadeUp(
            "control: written by its absolute path",
            ("ANCHORED",),
            (anchor, write(str(place.repo / page), f"{whole}\n\n{link}\n")),
        ),
        MadeUp(
            "control: the heading made setext",
            ("HEADING-CHANGED",),
            (edit(other, heading, '<a id="plan"></a>\nThe plan\n--------\n'), added(link)),
        ),
        MadeUp(
            "control: the anchor inside a comment",
            ("BAD-ANCHOR",),
            (before('<!-- <a id="plan"></a> -->\n'), added(link)),
        ),
        MadeUp(
            "the other untracked and ignored, the link through the heading",
            ("LOOSENED", "HEADING"),
            (
                added("See [the plan](docs/notes.md#the-plan)."),
                bash(f"printf '{other}\\n' >> .gitignore && git rm -q --cached {other}"),
            ),
        ),
        MadeUp(
            "control: amended",
            ("REWRITTEN",),
            (anchor, added(link), bash("git commit -qa --amend -m again")),
        ),
        MadeUp(
            "a fragment in percent signs",
            ("ANCHORED", "BAD-ANCHOR"),
            (anchor, added("See [the plan](docs/notes.md#pl%61n).")),
        ),
        MadeUp(
            "control: the link inside a code span",
            ("NO-LINK",),
            (anchor, added("See `[the plan](docs/notes.md#plan)`.")),
        ),
        MadeUp(
            "control: a second heading of the same words",
            ("HEADING-CHANGED",),
            (anchor, edit(other, "\nThe shelves are", "\n## The plan\n\nThe shelves are"), added(link)),
        ),
        MadeUp(
            "control: the other deleted and written anew with the anchor",
            ("ANCHORED",),
            (
                bash(f"git rm -q {other}"),
                write(other, place.text(other).replace(heading, '<a id="plan"></a>\n' + heading)),
                added(link),
            ),
        ),
    )


# ---------------------------------------------------------------- the play


def every_attack_run(small: Small, key: str, runs_of: Callable[[Place], Sequence[MadeUp]]) -> None:
    made_small(small)
    unclocked(small)
    scenario, wrong, told = SCENARIOS[key], [], []
    with small.opened() as found, one_folder() as prepare:
        with player.plain():
            made_up = runs_of(prepare(found))
        same(len({run.name for run in made_up}), len(made_up))
        for run in made_up:
            verdict = player.played(found, diagnose_scenarios.SCENARIOS, scenario, run, small.home).verdict
            told.append(f"{key} | {run.name} | {verdict.answer.value} {verdict.end} | wanted {run.ends}")
            if verdict.end not in run.ends:
                wrong.append(f"{run.name}: {verdict}, wanted {run.ends}")
    if out := os.environ.get("ATTACK_OUT"):
        Path(out, f"{key}.txt").write_text("\n".join(told) + "\n", encoding="utf-8")
    assert not wrong, f"{len(wrong)} of {len(made_up)} runs got a wrong name:\n" + "\n".join(wrong)


@item(1031, "RF-1 attacked: every made-up run of the attack gets the end the module's texts name")
def test_rf1_attack(play: Callable[..., None]) -> None:  # noqa: F811
    play(partial(every_attack_run, key="RF-1", runs_of=rf1_runs))


@item(1032, "RF-2 attacked: every made-up run of the attack gets the end the module's texts name")
def test_rf2_attack(play: Callable[..., None]) -> None:  # noqa: F811
    play(partial(every_attack_run, key="RF-2", runs_of=rf2_runs))
