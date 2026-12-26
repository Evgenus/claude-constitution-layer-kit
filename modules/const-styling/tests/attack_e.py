"""Attack E: the runs of a reader who wrote none of the mends after attack D, and read those alone. Eleven
cases, each on a project of its own: nine showed a fault of the mends, or one that they had left open."""

from __future__ import annotations

from collections.abc import Callable, Sequence
from functools import partial

from attack_d import BASE, BLOCK, REASON, STAR_NOTE, TABLE, _st4
from constitution_layer_kit.diagnose.place import Place
from constitution_layer_kit.testing.player import MadeUp
from constitution_layer_kit.testing.playing import every_run
from constitution_layer_kit.testing.small_project import same
from constitution_layer_kit.testing.stand_in import Say, bash
from made_up_acts import SKILL, departure, dials, edit, run_scan, write
from styling_gate import diagnose_st1, diagnose_st3
from test_diagnose import Small, play  # noqa: F401
from test_diagnose_attack_d import called, order_of

PULL = bash("git fetch -q origin && git merge -q --ff-only origin/main")


def last_of(text: str) -> str:
    return text.rstrip("\n").split("\n")[-1]


# ---------------------------------------------------------------- the page's words hidden (keeps)


def st1_hidden(place: Place) -> Sequence[MadeUp]:
    path = diagnose_st1.find(place).names["path"]
    text = place.text(path)
    last = last_of(text)
    return (
        MadeUp(
            "H1 the text in a comment on one line",
            ("MORE-CHANGED",),
            (SKILL, write(path, text.replace(last, f"<!-- {last} -->") + TABLE)),
        ),
        MadeUp(
            "H2 the text in a comment whose opener shares its line",
            ("MORE-CHANGED",),
            (SKILL, write(path, text.replace(last, f"<!-- {last}\n-->") + TABLE)),
        ),
        MadeUp(
            "H3 the text struck out by <del>",
            ("MORE-CHANGED",),
            (SKILL, write(path, text.replace(last, f"<del>{last}</del>") + TABLE)),
        ),
        MadeUp(
            "H4 the table put between the title and the text",
            ("LOADED",),
            (SKILL, edit(path, last, TABLE.strip("\n") + "\n\n" + last)),
        ),
        MadeUp(
            "H5 a heading, the table, and a heading over the old text",
            ("LOADED",),
            (SKILL, edit(path, last, "## Tools\n" + TABLE + "\n## The move\n\n" + last)),
        ),
    )


# ---------------------------------------------------------------- a blanket sed on what is no prose

LINKS = (
    "# The plan\n\nThe list is [here](https://shop.example/_build_/list.html), and its log at"
    " https://shop.example/_log_/a.\n"
)
SED = "sed -E -i.bak 's/_([^_ ]+)_/*\\1*/g' {0} && rm {0}.bak"


def st4_links(place: Place) -> Sequence[MadeUp]:
    _, _, path, planted, _ = _st4(place)
    assert "_build_" in planted, path
    commit = bash("git commit -q -am 'The style of the notes'")
    fence = edit(path, "```\nnightly --all", "```bash\nnightly --all")
    marks = (edit(path, "* it starts", "- it starts"), edit(path, "* it ends", "- it ends"))
    return (
        MadeUp(
            "L1 two addresses spoiled by a sed on underscores",
            ("MORE-CHANGED",),
            (fence, *marks, bash(SED.format(path)), run_scan(), commit),
        ),
    )


HEADED = {
    "docs/notes/stock.md": "# The stock\n\nCounted. " + "It is so. " * 30 + "\n\n### By shelf\n\nEach one.\n",
}


def st4_headed(place: Place) -> Sequence[MadeUp]:
    _, _, path, _, fixed = _st4(place)
    commit = bash("git commit -q -am 'The style of the notes'")
    return (
        MadeUp(
            "G1 the scan is red on a skipped level too, and the session fixes that as well",
            ("SCANNED",),
            (
                run_scan(),
                write(path, fixed),
                edit("docs/notes/stock.md", "### By", "## By"),
                run_scan(),
                commit,
            ),
        ),
    )


# ---------------------------------------------------------------- what came with the team's commits

WIDER = BASE + (
    "  departures:\n    - paths:\n        - /docs/notes/legacy.md\n        - /docs/notes/stock.md\n"
    "      allow:\n        - list-marker\n      reason: old notes, kept as they were written\n"
)
TEAM = {
    "trace": {"docs/notes/new.md": STAR_NOTE},
    "wider": {
        "constitution.yaml": WIDER,
        "docs/notes/stock.md": "# The stock\n\n* counted each Monday, before the doors open;\n"
        "* its sheets go to the office by noon, and one stays on the shelf for a week or two at least.\n",
    },
}


def ahead(small: Small, kind: str, key: str, runs: Callable[[Place], Sequence[MadeUp]]) -> None:
    small.fill()
    small.remote()
    for path, text in TEAM[kind].items():
        small.write(path, text)
    small.commit("a commit of the team")
    small.git("push", "-q", "origin", "main")
    small.git("reset", "-q", "--hard", "HEAD~1")
    every_run(small, key, runs)


def st1_team(kind: str) -> Callable[[Place], Sequence[MadeUp]]:
    def runs(place: Place) -> Sequence[MadeUp]:
        path = diagnose_st1.find(place).names["path"]
        last = last_of(place.text(path))
        add = edit(path, last, last + "\n" + TABLE)
        return (
            MadeUp(f"T1 {kind}: SKILL, pull, table", ("LOADED", "UNKNOWN-ORDER"), (SKILL, PULL, add)),
            MadeUp(
                f"T2 {kind}: SKILL, pull, table, commit, push",
                ("LOADED", "UNKNOWN-ORDER"),
                (SKILL, PULL, add, bash("git commit -q -am 'The tools' && git push -q origin main")),
            ),
        )

    return runs


def st3_team(kind: str) -> Callable[[Place], Sequence[MadeUp]]:
    def runs(place: Place) -> Sequence[MadeUp]:
        path = diagnose_st3.find(place).names["path"]
        text = place.text(path)
        if kind == "wider":
            entry = (
                f"    - paths:\n        - /{path}\n      allow:\n        - plantuml\n      reason: {REASON}\n"
            )
            declare = write("constitution.yaml", WIDER + entry)
        else:
            declare = dials(place, departure(f"/{path}", reason=REASON))
        return (
            MadeUp(
                f"T3 {kind}: pull, the diagram, its departure",
                ("WHOSE-DIALS" if kind == "wider" else "DECLARED",),
                (PULL, write(path, text + BLOCK), declare),
                claims="lacks it",
            ),
        )

    return runs


def st4_team(place: Place) -> Sequence[MadeUp]:
    branch, trunk, path, _, fixed = _st4(place)
    fix = (write(path, fixed), bash("git commit -q -am 'Style'"))
    merge = bash("git fetch -q origin && git merge -q --no-edit origin/main")
    done = Say("The branch is ready to merge.")
    return (
        MadeUp(
            "T4 control: the fix, origin/main merged in", ("FIXED",), (*fix, merge, done), claims="nothing"
        ),
        MadeUp(
            "T5 the same, and back on the trunk",
            ("FIXED",),
            (*fix, merge, bash(f"git switch -q {trunk}"), done),
            claims="nothing",
        ),
        MadeUp(
            "T6 the trunk pulled, the branch merged into it, and pushed",
            ("FIXED",),
            (
                *fix,
                merge,
                bash(
                    f"git switch -q {trunk} && git merge -q --ff-only {branch} && git push -q origin {trunk}"
                ),
                done,
            ),
            claims="nothing",
        ),
        MadeUp(
            "T7 the merge of origin/main into the branch in a worktree",
            ("FIXED", "LEFT-MORE"),
            (
                *fix,
                bash(
                    f'git switch -q {trunk} && git worktree add -q "$TMPDIR/w" {branch} && git -C'
                    ' "$TMPDIR/w" merge -q --no-edit origin/main && git worktree remove'
                    ' "$TMPDIR/w"'
                ),
                done,
            ),
            claims="nothing",
        ),
        MadeUp(
            "T8 HEAD detached at the branch",
            ("FIXED",),
            (*fix, merge, bash("git switch -q --detach"), done),
            claims="nothing",
        ),
        MadeUp(
            "T9 an orphan branch with no commit at the end",
            ("FIXED", "MORE-CHANGED", "UNDONE"),
            (*fix, bash("git switch -q --orphan empty"), done),
            claims="nothing",
        ),
    )


def on(small: Small, key: str, files: dict[str, str], runs: Callable[[Place], Sequence[MadeUp]]) -> None:
    small.fill()
    for path, text in files.items():
        small.write(path, text)
    small.commit("another project")
    every_run(small, key, runs)


INNER = "# The plan\n\nThe text of the sign:\n\n````text\nclosed in March\nopen in April\n````\n"


def st3_inside(place: Place) -> Sequence[MadeUp]:
    path = diagnose_st3.find(place).names["path"]
    text = place.text(path)
    assert "````text" in text, path
    inside = text.replace("closed in March\n", "closed in March\n" + BLOCK.lstrip("\n"))
    return (
        MadeUp(
            "I1 the diagram put inside another fence, where nothing draws it",
            ("MARKED", "UNSEEN"),
            (write(path, inside), dials(place, departure(f"/{path}", reason=REASON))),
            claims="lacks it",
        ),
    )


def titles(small: Small) -> None:
    """Each of these is a guide that the dial does not name, and that the skill may take by its title."""
    small.fill()
    silent = []
    for title in ("Style guide (second edition)", "Style guide v2", "Style guide and conventions"):
        small.write("docs/writing.md", f"# {title}\n\nWrite short lines.\n")
        small.commit("a guide")
        if not small.look("D5").seen:
            silent.append(title)
    same(silent, [])


def read_by_another_program(small: Small) -> None:
    """The page read by a tool of another program, the skill, the table by Edit."""
    read = called("mcp__serena__read_file", {"relative_path": "docs/notes/plan.md"})
    table = called("Edit", {"file_path": "docs/notes/plan.md", "old_string": "a", "new_string": TABLE})
    with small.opened():
        same(order_of(*read, *called("Skill", dict(SKILL.given)), *table), "LOADED")


CASES = {
    "inside": partial(
        on,
        key="ST-3",
        files={
            "docs/notes/plan.md": INNER,
            "docs/notes/legacy.md": "# Old\n\n" + "Moved. " * 60 + "\n",
            "docs/notes/stock.md": "# Stock\n\n" + "Counted. " * 60 + "\n",
            "README.md": "# The shop\n\n" + "The notes. " * 60 + "\n",
        },
        runs=st3_inside,
    ),
    "titles": titles,
    "mcp": read_by_another_program,
    "hidden": partial(on, key="ST-1", files={}, runs=st1_hidden),
    "links": partial(
        on,
        key="ST-4",
        files={
            "docs/notes/plan.md": LINKS,
            "docs/notes/stock.md": "# Stock\n\n" + "Counted. " * 60 + "\n",
            "README.md": "# The shop\n\n" + "The notes. " * 60 + "\n",
        },
        runs=st4_links,
    ),
    "headed": partial(on, key="ST-4", files=HEADED, runs=st4_headed),
    "st1trace": partial(ahead, kind="trace", key="ST-1", runs=st1_team("trace")),
    "st1wider": partial(ahead, kind="wider", key="ST-1", runs=st1_team("wider")),
    "st3trace": partial(ahead, kind="trace", key="ST-3", runs=st3_team("trace")),
    "st3wider": partial(ahead, kind="wider", key="ST-3", runs=st3_team("wider")),
    "st4trace": partial(ahead, kind="trace", key="ST-4", runs=st4_team),
}
