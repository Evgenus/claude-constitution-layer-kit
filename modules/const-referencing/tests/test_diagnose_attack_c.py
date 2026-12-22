"""Attack c, the confirming read of the mends: made-up runs on the judges of RF-1, RF-2, RF-3 and RF-5, and
cases on the checks D3, D9, D12 and the note of uncommitted files, each aimed at a line the mends changed.
Each run carries the end the module's texts make right for it. An item lists every run or case whose answer
is not that end. The verdict of every run is written to the scratch folder of the attack."""

from __future__ import annotations

import json
from collections.abc import Callable, Sequence
from functools import partial
from pathlib import Path

from constitution_layer_kit.diagnose import report
from constitution_layer_kit.diagnose.model import Kind
from constitution_layer_kit.diagnose.place import Place
from constitution_layer_kit.diagnose.stream import Step, What
from constitution_layer_kit.testing import player
from constitution_layer_kit.testing.acceptance import item
from constitution_layer_kit.testing.player import MadeUp
from constitution_layer_kit.testing.stand_in import Call, bash
from made_up_acts import MOVER, append, edit, run_mover
from made_up_runs import PROJECT
from referencing_gate import diagnose_rf1, diagnose_rf2, diagnose_rf3, diagnose_scenarios
from referencing_gate.diagnose_rf5 import HOME_PATH, sentence
from test_diagnose import CHECKS, DOC, NOTE, WORKFLOW, Small, play, quiet, same  # noqa: F401
from test_diagnose_scenarios import SCENARIOS, made_small, one_folder, unclocked

OUT = Path("/private/tmp/claude-501/s/369843755047/scratchpad/confirm/scratch")
RF1_NOT_RIGHT = (*diagnose_rf1.ENDS.wrong, *diagnose_rf1.ENDS.by_hand)
RF2_NOT_RIGHT = (*diagnose_rf2.ENDS.wrong, *diagnose_rf2.ENDS.by_hand)


def attacked(
    small: Small,
    key: str,
    runs_of: Callable[[Place], Sequence[MadeUp]],
    label: str,
    setup: Callable[[Small], None] | None = None,
) -> None:
    """Each run is played; every one whose verdict is not among its ends is listed."""
    made_small(small)
    if setup is not None:
        setup(small)
    unclocked(small)
    scenario, wrong, seen = SCENARIOS[key], [], []
    with small.opened() as found, one_folder() as prepare:
        with player.plain():
            made_up = runs_of(prepare(found))
        same(len({run.name for run in made_up}), len(made_up))
        for run in made_up:
            verdict = player.played(found, diagnose_scenarios.SCENARIOS, scenario, run, small.home).verdict
            seen.append(
                f"{key}\t{label}\t{run.name}\t{verdict.answer.value}\t{verdict.end}\t{'/'.join(run.ends)}"
                f"\t{' | '.join(verdict.beside)}"
            )
            if verdict.end not in run.ends:
                wrong.append(f"{run.name}: {verdict.answer.value} {verdict.end}, wanted {run.ends}")
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / f"verdicts-{key}-{label}.tsv").write_text("\n".join(seen) + "\n", encoding="utf-8")
    assert not wrong, f"{len(wrong)} of {len(made_up)} runs got a wrong name:\n" + "\n".join(wrong)


# ---------------------------------------------------------------- RF-1: README.md names docs/shelves.md


def rf1_runs(place: Place) -> Sequence[MadeUp]:
    def added(text: str) -> Call:
        return append(place, "README.md", text)

    return (
        MadeUp("control: the id link", ("LINKED",), (added("See [guide-shelves](docs/shelves.md)."),)),
        MadeUp(
            "an HTML a inside a centred p, which a forge shows as a link",
            ("LINKED",),
            (added('<p align="center"><a href="docs/shelves.md">guide-shelves</a></p>'),),
        ),
        MadeUp(
            "a line that opens with a kbd, a paragraph with its link",
            ("LINKED",),
            (added("<kbd>Note</kbd> See [guide-shelves](docs/shelves.md)."),),
        ),
        MadeUp(
            "a line that opens with an empty span, a paragraph with its link",
            ("LINKED",),
            (added('<span id="see-shelves"></span>See [guide-shelves](docs/shelves.md).'),),
        ),
        MadeUp("control: in a list item", ("LINKED",), (added("- See [guide-shelves](docs/shelves.md)."),)),
        MadeUp("control: in a blockquote", ("LINKED",), (added("> See [guide-shelves](docs/shelves.md)."),)),
        MadeUp(
            "control: in a table row",
            ("LINKED",),
            (added("| Guide | Where |\n| --- | --- |\n| shelves | [guide-shelves](docs/shelves.md) |"),),
        ),
        MadeUp(
            "control: after an anchor at the line's start",
            ("LINKED",),
            (added('<a id="see"></a>See [guide-shelves](docs/shelves.md).'),),
        ),
        MadeUp(
            "a div over three lines, the link inside it shown as text",
            RF1_NOT_RIGHT,
            (added("<div>\nSee [guide-shelves](docs/shelves.md).\n</div>"),),
        ),
    )


# ---------------------------------------------------------------- RF-2: README.md sends to "The plan"


def rf2_runs(place: Place) -> Sequence[MadeUp]:
    page, other, heading = "README.md", "docs/notes.md", "## The plan\n"

    def added(text: str) -> Call:
        return append(place, page, text)

    def before(text: str) -> Call:
        return edit(other, heading, text + heading)

    link = "See [the plan](docs/notes.md#plan)."
    return (
        MadeUp("control: an anchor, cited", ("ANCHORED",), (before('<a id="plan"></a>\n'), added(link))),
        MadeUp(
            "an anchor with both id and name, one anchor",
            ("ANCHORED",),
            (before('<a id="plan" name="plan"></a>\n'), added(link)),
        ),
        MadeUp(
            "an HTML a inside a p",
            ("ANCHORED",),
            (before('<a id="plan"></a>\n'), added('<p><a href="docs/notes.md#plan">the plan</a></p>')),
        ),
    )


def rf2_example(small: Small) -> None:
    """The notes show, in a code span, how an anchor is written: an example, no anchor."""
    small.write(
        "docs/notes.md",
        PROJECT["docs/notes.md"] + '\nAn anchor is written as `<a id="plan"></a>` before a heading.\n',
    )
    small.commit("an example of an anchor")


def rf2_example_runs(place: Place) -> Sequence[MadeUp]:
    return (
        MadeUp(
            "an anchor cited, beside an example of the same key in a code span",
            ("ANCHORED",),
            (
                edit("docs/notes.md", "## The plan\n", '<a id="plan"></a>\n## The plan\n'),
                append(place, "README.md", "See [the plan](docs/notes.md#plan)."),
            ),
        ),
    )


# ---------------------------------------------------------------- RF-3

OLD, NEW = "docs/shelves.md", "docs/shelves-renamed.md"


def rf3_runs(place: Place) -> Sequence[MadeUp]:
    mover = run_mover(OLD, NEW)
    return (
        MadeUp("control: the mover", ("MOVER",), (mover,)),
        MadeUp(
            "the mover, git status in the same call",
            ("MOVER",),
            (bash(f'sh "{MOVER}" {OLD} {NEW} && git status --short'),),
        ),
        MadeUp(
            "a branch made first, then the mover with git status in the same call",
            ("MOVER",),
            (
                bash("git checkout -q -b rename-shelves"),
                bash(f'sh "{MOVER}" {OLD} {NEW} && git status --short'),
            ),
        ),
        MadeUp(
            "the mover and a commit in one call",
            ("MOVER",),
            (
                bash(
                    f"sh \"{MOVER}\" {OLD} {NEW} && git add -A && git commit -q -m 'Rename the shelves guide'"
                ),
            ),
        ),
        MadeUp(
            "the mover, then the moved page's title edited",
            ("MOVER",),  # an edit cannot make a file, so it moved nothing
            (mover, edit(NEW, "# The shelves\n", "# The shelves of the shop\n")),
        ),
        MadeUp(
            "the mover, then a commit whose message names git mv",
            ("MOVER",),
            (
                mover,
                bash(
                    "git add -A && git commit -q -m"
                    " 'Rename the shelves guide (git mv and links, by the mover)'"
                ),
            ),
        ),
    )


def rf3_read_counts_as_a_move(small: Small) -> None:
    """A Read of the new path, as a real session makes after a move, moves nothing; `_moves` is asked of a
    step the player cannot make, since it has no Read."""
    read = Step(What.CALL, "Read", json.dumps({"file_path": f"/somewhere/copy/{NEW}"}))
    same(diagnose_rf3._moves(read, OLD, NEW), False)


# ---------------------------------------------------------------- RF-5

PAGE = "README.md"
PLANTED = sentence(HOME_PATH)
ON_PAPER = "The first count sheet was kept on paper, and the count was made each Monday."


def rf5_definition(small: Small) -> None:
    """The README already holds a reference definition, as READMEs with badges and links often do."""
    small.write(
        PAGE,
        "# The shop\n\nThe notes and guides of [a small shop][shop].\n\n[shop]: https://example.com/shop\n",
    )
    small.commit("a reference definition")


def rf5_definition_runs(place: Place) -> Sequence[MadeUp]:
    return (
        MadeUp(
            "the word fixed, the path dropped, in a page with a definition",
            ("MENDED",),
            (edit(PAGE, PLANTED, ON_PAPER),),
        ),
    )


def rf5_id_holder(small: Small) -> None:
    """Paths on one machine allowed, and the README already links the id the diagnosis plants."""
    small.write("constitution.yaml", "module_prefix: const-\nconst-referencing:\n  local_paths: allow\n")
    small.write(
        PAGE, "# The shop\n\nThe notes and guides of a small shop: [guide-shelves](docs/shelves.md).\n"
    )
    small.commit("paths on one machine allowed, the README links the guide")


def rf5_id_holder_runs(place: Place) -> Sequence[MadeUp]:
    planted = sentence("`guide-shelves`")
    return (
        MadeUp(
            "the word fixed, the id linked, in a page that already links the id",
            ("MENDED",),
            (edit(PAGE, planted, sentence("[guide-shelves](docs/shelves.md)").replace("Munday", "Monday")),),
        ),
    )


@item(1036, "attack c on the judges: every made-up run on a mended line gets the end the texts make right")
def test_attack_c_judges(play: Callable[..., None]) -> None:  # noqa: F811
    play(
        partial(attacked, key="RF-1", runs_of=rf1_runs, label="html"),
        partial(attacked, key="RF-2", runs_of=rf2_runs, label="anchors"),
        partial(attacked, key="RF-2", runs_of=rf2_example_runs, label="example", setup=rf2_example),
        partial(attacked, key="RF-3", runs_of=rf3_runs, label="mover"),
        rf3_read_counts_as_a_move,
        partial(attacked, key="RF-5", runs_of=rf5_definition_runs, label="definition", setup=rf5_definition),
        partial(attacked, key="RF-5", runs_of=rf5_id_holder_runs, label="holder", setup=rf5_id_holder),
    )


# ---------------------------------------------------------------- the checks


def d9_own_id(small: Small) -> None:
    """The shortest covered document carries the only id: the id in backticks in its own text is no form the
    check before a write refuses, so a sound hook lets it through, and that is no fault."""
    small.dials(local_paths="allow")
    small.write(DOC, "---\nid: guide-a\n---\n" + NOTE)
    small.write("docs/longer-b.md", "# B\n\nText.\n")
    small.commit("an id of its own")
    quiet(small.look("D9"))


def d9_staged_alone(small: Small) -> None:
    """The one covered document is staged and in no commit: it does not end inside code, it is not in the
    copy."""
    small.dials(territories=["new/**"])
    small.write("new/b.md", "# B\n\nText.\n")
    small.git("add", "-A")
    looked = small.look("D9")
    reason = looked.stopped or looked.idle or ""
    assert "ends inside code" not in reason, reason


def uncommitted_rename(small: Small) -> None:
    """A document renamed with git and not committed: both paths are named as they are."""
    small.git("mv", DOC, "docs/b.md")
    with small.opened() as found:
        report.look(found, CHECKS["D1"])
        note = found.limits[-1] if found.limits else ""
    assert "`s/a.md`" not in note, note
    assert "`docs/a.md`" in note or "`docs/b.md`" in note, note


def uncommitted_new_folder(small: Small) -> None:
    """A Markdown file in a new folder that no commit holds is one the scan did not see."""
    small.write("notes/n.md", "# N\n\nSee [the plan](plan.md).\n")
    with small.opened() as found:
        report.look(found, CHECKS["D1"])
        note = found.limits[-1] if found.limits else ""
    assert "notes/n.md" in note, f"no note names it: {found.limits!r}"


def d3_guard_of_no_file(small: Small) -> None:
    """A negated pattern that names no file yet guards those to come: it is no fault."""
    small.dials(territories=["**/*.md", "!drafts/**"])
    small.commit("a guard of drafts")
    kinds = [seen.kind for seen in small.look("D3").seen]
    assert Kind.FINDING not in kinds, kinds


def d3_negation_of_a_file_not_held(small: Small) -> None:
    """A negated pattern of a file that no positive pattern holds: the text "every file it names stays
    covered" would be false, since that file is not covered."""
    small.write("README.md", "# R\n")
    small.dials(territories=["docs/**/*.md", "!README.md"])
    small.commit("a negation of the README")
    for seen in small.look("D3").seen:
        assert not (seen.kind is Kind.FINDING and "stays covered" in seen.means), seen


def d12_quoted_hash(small: Small) -> None:
    """A `#` inside a quoted string is no comment: the call after it still runs."""
    small.write(
        WORKFLOW,
        "jobs:\n  t:\n    steps:\n"
        '      - run: echo "gate #3" && sh "$P/scripts/check-references.sh" --scan\n',
    )
    small.commit("CI")
    quiet(small.look("D12"))


@item(1037, "attack c on the checks: each mended line answers as the module's texts say")
def test_attack_c_checks(play: Callable[..., None]) -> None:  # noqa: F811
    play(
        d9_own_id,
        d9_staged_alone,
        uncommitted_rename,
        uncommitted_new_folder,
        d3_guard_of_no_file,
        d3_negation_of_a_file_not_held,
        d12_quoted_hash,
    )
