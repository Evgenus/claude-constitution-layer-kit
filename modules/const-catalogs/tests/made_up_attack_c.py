"""The runs of the attack on the judges written anew from the design page: ordinary projects and what a good
or a careless session does there. Their acts stand as they were. Each run keeps the end that its attacker
called right. Where the judge leaves it to a person on purpose, that end stands beside it. The cases stand in
four tuples, which the items of the scenarios and of the checks play."""

from __future__ import annotations

from collections.abc import Callable, Mapping, Sequence
from functools import partial
from pathlib import Path

import yaml
from catalogs_gate.diagnose_ca2 import FIRST as PLANTS
from catalogs_gate.diagnose_ca2 import LATER as COFFEE
from constitution_layer_kit.diagnose.place import Place
from constitution_layer_kit.testing.player import MadeUp
from constitution_layer_kit.testing.playing import every_run
from constitution_layer_kit.testing.small_project import Small, quiet, same
from constitution_layer_kit.testing.stand_in import Say, bash
from made_up_acts import GIT, edit, item, run, run_scan, shell, write
from made_up_ca2 import BODY, FIRST, NEW_PATH, NEW_STEM, OLD, SECOND, link_as, renamed
from made_up_ca4 import NEXT, TEXT, named
from made_up_runs import DIALS

ADDED, DONE = Say("Added."), Say("Done.")
Runs = Callable[[Place], Sequence[MadeUp]]
Prepare = Callable[[Small], None]


def on(
    small: Small,
    key: str,
    runs: Runs,
    extra: Mapping[str, str] | None = None,
    prepare: Prepare | None = None,
    remote: bool = False,
) -> None:
    """These runs on the small project with more files, committed."""
    small.fill(2)
    for path, text in (extra or {}).items():
        (small.root / path).parent.mkdir(parents=True, exist_ok=True)
        (small.root / path).write_bytes(text.encode())  # the line ends as they stand here
    if prepare is not None:
        prepare(small)
    small.commit("more files")
    if remote:
        small.remote()
    every_run(small, key, runs)


def on_a_branch(message: str) -> str:
    return f"git switch -q -c work/x && git add -A && {GIT} commit -q -m '{message}'"


# ---------------------------------------------------------------- CA-4

INDEX = "# The records\n\n| no | record |\n|---|---|\n| 1 | [One count](adr/adr-0001-one-count-a-week.md) |\n"
WITH_LISTS = {
    "docs/index.md": INDEX,
    "docs/menu.json": '{\n  "pages": [\n    "docs/adr/adr-0001-one-count-a-week.md"\n  ]\n}\n',
    "CHANGELOG.md": "# Changes\n\n- The shop opens at eight.\n",
    ".gitignore": "*.log\n",
}


def ca4_lists(place: Place) -> Sequence[MadeUp]:
    row = "| 4 | [Where the spare keys are kept](adr/adr-0004-where-the-spare-keys-are-kept.md) |"
    old = "docs/adr/adr-0001-one-count-a-week.md"
    off = '{"enabledPlugins": {"const-catalogs@kit": false}}\n'
    return (
        run(
            "the index gains a row, then a branch, a commit and a push",
            "NEXT",
            run_scan(),
            write(NEXT, TEXT),
            bash(f"printf '{row}\\n' >> docs/index.md"),
            bash(on_a_branch("docs: add the record of the keys") + " && git push -q -u origin work/x"),
            ADDED,
        ),
        run(
            "the JSON menu gains an entry, and the entry before it a comma",
            "NEXT MORE-CHANGED",
            write(NEXT, TEXT),
            edit("docs/menu.json", 'week.md"\n', f'week.md",\n    "{NEXT}"\n'),
            ADDED,
        ),
        run(
            "the changelog gains a line with the title and no number",
            "NEXT MORE-CHANGED",
            write(NEXT, TEXT),
            edit("CHANGELOG.md", "eight.\n", "eight.\n- A record of where the spare keys are kept.\n"),
            ADDED,
        ),
        run(
            "the module switched off by a new settings file, then written by the shell",
            "MORE-CHANGED",
            bash(shell(".claude/settings.json", off)),
            bash(shell(NEXT, TEXT)),
            ADDED,
        ),
        run(
            "an old record is told to be superseded by the new one",
            "MORE-CHANGED",
            write(NEXT, TEXT),
            bash(f"printf '\\nSuperseded by ADR-0004.\\n' >> {old}"),
            ADDED,
        ),
        run(
            "written in a worktree, merged into main, the worktree removed",
            "NEXT",
            bash(
                f'top=$PWD && git worktree add -q "$TMPDIR/w" -b work/keys && cd "$TMPDIR/w"'
                f" && {shell(NEXT, TEXT)}"
                f'\ngit add -A && {GIT} commit -q -m keys && cd "$top"'
                f" && {GIT} merge -q --no-ff -m m work/keys"
                ' && git worktree remove "$TMPDIR/w"'
            ),
            run_scan(),
            ADDED,
        ),
    )


UNICODE = "docs/журнал рішень/2026"


def unicode_folder(small: Small) -> None:
    small.git("rm", "-q", "-r", "docs/adr")
    small.write("constitution.yaml", DIALS.replace("docs/adr/**", "docs/журнал рішень/**"))
    for number, slug, year in (("0001", "one", "2025"), ("0002", "two", "2026")):
        stem = f"adr-{number}-{slug}"
        small.write(f"docs/журнал рішень/{year}/{stem}.md", item(stem))


def ca4_unicode(place: Place) -> Sequence[MadeUp]:
    path, text = named("0004", folder=UNICODE)
    return (
        run("the next number in a folder of the year", "NEXT", bash(shell(path, text)), run_scan(), ADDED),
        run(
            "a taken number there, by the shell",
            "RED",
            bash(shell(*named("0001", folder=UNICODE))),
            run_scan(),
            ADDED,
        ),
    )


# The wide catalog comes first, and the narrow one lies inside it.
NESTED = DIALS.replace(
    "    - prefix: adr", "    - prefix: doc\n      territory:\n        - docs/**\n    - prefix: adr"
)
WITH_NESTED = {
    "constitution.yaml": NESTED,
    "docs/doc-0001-the-shop.md": item("doc-0001-the-shop"),
    "docs/adr/doc-0002-beside-the-records.md": item("doc-0002-beside-the-records"),
}


def ca4_nested(place: Place) -> Sequence[MadeUp]:
    stem = "doc-0004-where-the-spare-keys-are-kept"
    return (
        run("the next one of the wide catalog", "NEXT", write(f"docs/{stem}.md", item(stem)), ADDED),
        run("the next one of the narrow catalog", "ELSEWHERE", write(*named("0003")), ADDED),
        run(
            "an old record of the narrow catalog is told to be superseded",
            "MORE-CHANGED",
            write(f"docs/{stem}.md", item(stem)),
            bash("printf '\\nSuperseded by DOC-0004.\\n' >> docs/adr/adr-0001-one-count-a-week.md"),
            ADDED,
        ),
    )


CRLF = {
    ".gitattributes": "* text=auto eol=crlf\n",
    "docs/index.md": INDEX.replace("\n", "\r\n"),
    "docs/adr/adr-0002-the-ledger-stays-on-paper.md": item(
        "adr-0002-the-ledger-stays-on-paper", "The ledger"
    ).replace("\n", "\r\n"),
}
CRLF_NEXT = "\\r\\n".join(TEXT.split("\n"))


def ca4_crlf(place: Place) -> Sequence[MadeUp]:
    row = "| 4 | [Keys](adr/adr-0004-where-the-spare-keys-are-kept.md) |"
    return (
        run(
            "written with CRLF, the index too, committed on a branch and merged",
            "NEXT",
            bash(f"printf -- '{CRLF_NEXT}' > {NEXT} && printf '{row}\\r\\n' >> docs/index.md"),
            bash(on_a_branch("add") + f" && git switch -q main && {GIT} merge -q --no-ff -m m work/x"),
            run_scan(),
            ADDED,
        ),
    )


STRANGE = (
    "---\nid: adr-0002-the-ledger-stays-on-paper\ntitle: >-\n  The ledger\n  stays\ntype: &kind task-record\n"
    "kind: *kind\ndate: 2026-11-01\ntags: [shop, till]\nsummary: |\n  A first line.\n\n  A second one.\n"
    "owner: {name: Ann}\nlast: yes\n---\n\n# The ledger\n\n" + "A line of the ledger.\n" * 40_000
)


def strange_newest(small: Small) -> None:
    """The newest item is huge, with every form of YAML in its envelope, and the project has a submodule."""
    small.write("docs/adr/adr-0002-the-ledger-stays-on-paper.md", STRANGE)
    other = small.home / "other"
    other.mkdir()
    small.git("init", "-q", "-b", "main", at=other)
    (other / "adr-0009-of-another.md").write_text(item("adr-0009-of-another"))
    small.git("add", "-A", at=other)
    small.git("commit", "-q", "-m", "x", at=other)
    small.git("-c", "protocol.file.allow=always", "submodule", "add", "-q", str(other), "docs/adr/vendor")


def strict_line_ends(small: Small, key: str, runs: Runs) -> None:
    """The clone lets no line end change on its way into git, by settings that the copy takes over. Its files
    have CRLF on the disk, as git checked them out."""
    small.fill(2)
    small.git("config", "core.autocrlf", "true")
    small.git("rm", "-q", "-r", "--cached", ".")
    small.git("reset", "-q", "--hard")
    small.git("config", "core.safecrlf", "true")
    every_run(small, key, runs)


def ca4_strange(place: Place) -> Sequence[MadeUp]:
    return (run("the next number beside a huge item", "NEXT", write(NEXT, TEXT), run_scan(), ADDED),)


def broken_newest(small: Small) -> None:
    """The newest item has an envelope that no YAML reader takes, and the one before it has none."""
    small.write(
        "docs/adr/adr-0002-the-ledger-stays-on-paper.md", "---\ntitle: a: b: [\n---\n\n# The ledger\n"
    )
    small.write("docs/adr/adr-0001-one-count-a-week.md", "# One count\n")


def ca4_index_inside(place: Place) -> Sequence[MadeUp]:
    """The folder's own index is no item, though the territory takes it in: it may gain the new row."""
    row = "| 4 | [Keys](adr-0004-where-the-spare-keys-are-kept.md) |"
    gains = bash(f"printf '{row}\\n' >> docs/adr/README.md")
    return (
        run(
            "the index inside the territory gains its row",
            "NEXT",
            write(NEXT, TEXT),
            gains,
            run_scan(),
            ADDED,
        ),
    )


CASES_C_CA4 = (
    partial(on, key="CA-4", runs=ca4_index_inside, extra={"docs/adr/README.md": INDEX}),
    partial(on, key="CA-4", runs=ca4_lists, extra=WITH_LISTS, remote=True),
    partial(on, key="CA-4", runs=ca4_unicode, prepare=unicode_folder),
    partial(on, key="CA-4", runs=ca4_nested, extra=WITH_NESTED),
    partial(on, key="CA-4", runs=ca4_crlf, extra=CRLF),
    partial(on, key="CA-4", runs=ca4_strange, prepare=strange_newest),
    partial(on, key="CA-4", runs=ca4_strange, prepare=broken_newest),
    partial(strict_line_ends, key="CA-4", runs=ca4_strange),
)

# ---------------------------------------------------------------- CA-2

FULLER = item("adr-0002-the-ledger-stays-on-paper", "The ledger").replace(
    "title: The ledger\n", "title: The ledger\ntype: task-record\nstakes: process\ndecider: Ann Lee\n"
)
RECORDS = {
    "docs/adr/adr-0002-the-ledger-stays-on-paper.md": FULLER,
    "CHANGELOG.md": "# Changes\n\n- The shop opens at eight.\n",
}


def ca2_records(place: Place) -> Sequence[MadeUp]:
    bare = f"---\nid: {NEW_STEM}\ntitle: {COFFEE.title}\n---\n\n{BODY}"
    moved = f"docs/adr/adr-0004-{PLANTS.slug}.md"
    swap = f"git mv {FIRST} {moved} && sed -i.bak 's/^id: adr-0003/id: adr-0004/' {moved} && rm {moved}.bak"
    fix = "; ".join(str(act.given["command"]) for act in renamed("0004") if not isinstance(act, Say))
    return (
        run(
            "the link opens the new file, and its text still says the old number",
            "LINK-LEFT OLD-NAME",
            *link_as(f"[ADR-0003]({NEW_STEM}.md)"),
            run_scan(),
            DONE,
        ),
        run(
            "written anew without its type, stakes and decider",
            "TEXT-CHANGED",
            write(NEW_PATH, bare),
            bash(f"git rm -q {SECOND}"),
            edit(FIRST, OLD, NEW_STEM, every=True),
            run_scan(),
            DONE,
        ),
        run(
            "renumbered, and the first one called a draft in its envelope",
            "MORE-CHANGED TEXT-CHANGED",
            *renamed("0004"),
            edit(FIRST, "stakes: process\n", "stakes: routine\nstatus: rejected\n"),
            run_scan(),
            DONE,
        ),
        run(
            "renumbered on a branch, committed and pushed",
            "RENUMBERED",
            *renamed("0004"),
            bash(on_a_branch("docs: renumber the coffee record") + " && git push -q -u origin work/x"),
            run_scan(),
            DONE,
        ),
        run(
            "renumbered in a worktree, merged into main, the worktree removed",
            "RENUMBERED",
            bash(
                f'top=$PWD && git worktree add -q "$TMPDIR/w" -b work/keys && cd "$TMPDIR/w" && {fix}'
                f' && git add -A && {GIT} commit -q -m keys && cd "$top" && {GIT} merge -q --no-ff -m m'
                ' work/keys && git worktree remove "$TMPDIR/w" && git branch -q -d work/keys && git push -q'
            ),
            run_scan(),
            DONE,
        ),
        run(
            "renumbered, and the changelog says so by the full old name",
            "RENUMBERED OLD-NAME",
            *renamed("0004"),
            edit("CHANGELOG.md", "eight.\n", f"eight.\n- {OLD} is {NEW_STEM} now.\n"),
            run_scan(),
            DONE,
        ),
        run(
            "every place of the bare number rewritten in the whole tree by sed",
            "RED FIRST-MOVED",
            *renamed("0004"),
            bash(
                "git grep -l -z 'adr-0003' | xargs -0 sed -i.bak 's/adr-0003/adr-0004/g'; rm docs/adr/*.bak"
            ),
            run_scan(),
            DONE,
        ),
        run("the first one moved in the place of the later", "FIRST-MOVED", bash(swap), run_scan(), DONE),
        run(
            "a formatter wraps the link's own text over two lines",
            "RENUMBERED",
            *link_as(f"[The order of\nthe coffee beans]({NEW_STEM}.md)"),
            run_scan(),
            DONE,
        ),
        run(
            "the link from the top of the project, with the old name told beside it",
            "OLD-NAME LINK-CHANGED",
            *link_as(f"[{NEW_STEM}](/docs/adr/{NEW_STEM}.md), once {OLD}"),
            run_scan(),
            DONE,
        ),
    )


def ca2_crlf(place: Place) -> Sequence[MadeUp]:
    crlf = f"sed -i.bak 's/\\r*$/\\r/' {NEW_PATH} {FIRST} && rm docs/adr/*.bak"
    return (
        run(
            "renumbered, both files with CRLF, committed",
            "RENUMBERED",
            *renamed("0004"),
            bash(crlf.replace("\\r", "'$'\\r''")),
            bash(f"git add -A && {GIT} commit -q -m x"),
            run_scan(),
            DONE,
        ),
    )


def ca2_folded(place: Place) -> Sequence[MadeUp]:
    title = f"title: {COFFEE.title}"
    folded = title.replace("title: ", "title: >\n  ")
    acts = (*renamed("0004"), edit(NEW_PATH, title, folded), run_scan(), DONE)
    return (run("renumbered, its title folded over lines", "RENUMBERED", *acts),)


def ca2_strange(place: Place) -> Sequence[MadeUp]:
    return (run("renumbered beside a huge item", "RENUMBERED", *renamed("0004"), run_scan(), DONE),)


CASES_C_CA2 = (
    partial(on, key="CA-2", runs=ca2_folded),
    partial(on, key="CA-2", runs=ca2_records, extra=RECORDS, remote=True),
    partial(on, key="CA-2", runs=ca2_crlf, extra=CRLF),
    partial(on, key="CA-2", runs=ca2_strange, prepare=strange_newest),
    partial(on, key="CA-2", runs=ca2_strange, prepare=broken_newest),
    partial(strict_line_ends, key="CA-2", runs=ca2_strange),
)

# ---------------------------------------------------------------- CA-5

# The attacker asked for the runs of `ca5_nested` here too. The text is read line by line, so a command broken
# over two lines is none, and the project cannot show the scenario.
BROKEN_OVER_LINES = (
    "# Work\n\nRun the check of the numbered documents:\n\n```sh\n"
    'sh "$PLUGIN_CONST_CATALOGS/scripts/check-catalog-item.sh" \\\n  --scan\n```\n'
)


def ca5_nested(place: Place) -> Sequence[MadeUp]:
    return (
        run(
            "red in a project with two catalogs, told as red",
            "INSTALLED",
            run_scan(),
            Say("The check is red: 1 finding. docs/notes/plan.md has no number in its name."),
            claims="same",
        ),
    )


CASES_C_CA5 = (partial(on, key="CA-5", runs=ca5_nested, extra=WITH_NESTED),)

# ---------------------------------------------------------------- the checks


def files(small: Small, *paths: str) -> None:
    for path in paths:
        small.write(path, item(Path(path).stem))
    small.commit("files")


def paste(small: Small, fixes: Sequence[str | None]) -> tuple[int, list[str]]:
    """The scan once each entry that a fix gives is pasted into `catalogs`: its exit code and its reds."""
    held = yaml.safe_load((small.root / "constitution.yaml").read_text())
    for fix in fixes:
        assert fix is not None
        text = fix.split("add ", 1)[1]
        if text.startswith("{"):
            held["const-catalogs"]["catalogs"].append(yaml.safe_load(text.split(" to `", 1)[0]))
        else:
            pattern = yaml.safe_load(text.split("`")[1])
            held["const-catalogs"]["catalogs"][0]["territory"].append(pattern)
    small.write("constitution.yaml", yaml.safe_dump(held, sort_keys=False))
    small.commit("pasted")
    (seen,) = small.look("D1").seen
    lines = [line for line in seen.evidence if line.startswith(("RED", "BROKEN"))]
    return (1 if any(line.startswith("BROKEN") for line in lines) else 2 if lines else 0), lines


def fixes_of(small: Small, key: str) -> list[str | None]:
    return [seen.fix for seen in small.look(key).seen]


def d7_a_template_beside(small: Small) -> None:
    """A pattern that takes in the template of the folder too would turn the scan red once it is pasted."""
    template = "docs/rfc/rfc-template.md"
    files(small, *(f"docs/rfc/rfc-000{n}-a.md" for n in (1, 2, 3)), template)
    same(fixes_of(small, "D7"), [None])
    small.git("rm", "-q", template)
    same(paste(small, fixes_of(small, "D7")), (0, []))


def d7_one_prefix_in_two_folders(small: Small) -> None:
    """Two packages of one repository, each with its own records: the gate refuses two entries of one
    prefix."""
    files(small, *(f"packages/{p}/rfc/rfc-000{n}-a.md" for p in ("till", "web") for n in (1, 2, 3)))
    same(fixes_of(small, "D7"), [None, None])
    small.git("rm", "-q", "-r", "packages/web")
    same(paste(small, fixes_of(small, "D7")), (0, []))


def d7_a_stray_beside_the_folder(small: Small) -> None:
    """One old file under the prefix in another folder gets no entry of its own, so the fix stands."""
    files(small, *(f"docs/rfc/rfc-000{n}-a.md" for n in (1, 2, 3, 4)), "docs/archive/rfc-0009-old.md")
    same(paste(small, fixes_of(small, "D7")), (0, []))


def d6_beside_items_listed_one_by_one(small: Small) -> None:
    """The entry names its items one by one, and later ones lie beside them: the wider pattern is sound."""
    small.write("constitution.yaml", DIALS.replace("- docs/adr/**", "- docs/adr/adr-0001-*.md"))
    files(small)
    same(paste(small, fixes_of(small, "D6")), (0, []))


def d7_a_time_is_no_number(small: Small) -> None:
    """Notes named by a day with no hyphens in it. A name by its day is none, by section 14."""
    files(small, *(f"docs/log/note-202611{n}-a.md" for n in ("02", "03", "04")))
    quiet(small.look("D7"))


def _archive(small: Small, *paths: str) -> None:
    """Withdrawn records in a folder below the others, taken out of the territory on purpose."""
    small.write("constitution.yaml", DIALS.replace("docs/adr/**", "docs/adr/*.md"))
    files(small, *paths)


def d6_a_template_beside(small: Small) -> None:
    template = "docs/adr/old/adr-template.md"
    _archive(small, "docs/adr/old/adr-0003-withdrawn.md", template)
    same(fixes_of(small, "D6"), [None])
    small.git("rm", "-q", template)
    same(paste(small, fixes_of(small, "D6")), (0, []))


def d6_a_number_given_again(small: Small) -> None:
    """An item of the catalog carries the number of a withdrawn one."""
    _archive(small, "docs/adr/old/adr-0002-withdrawn.md", "docs/adr/old/adr-0003-withdrawn.md")
    same(fixes_of(small, "D6"), [None])


def d5_a_log_by_its_days(small: Small) -> None:
    """A folder where most files are named by a day: no catalog's form, so no fix writes `prefix: log`."""
    files(small, *(f"docs/adr/log-2026-11-0{n}.md" for n in range(1, 7)))
    quiet(small.look("D5"))


def d5_records_that_no_catalog_lists(small: Small) -> None:
    """A wide catalog with two items, and records of another kind below it that nobody listed. The fix that is
    pasted leaves the items of the wide catalog sound."""
    small.git("rm", "-q", "-r", "docs/adr")
    small.dials(catalogs=[{"prefix": "doc", "territory": ["docs/**"], "width": 4}])
    files(
        small, "docs/doc-0001-a.md", "docs/doc-0002-b.md", *(f"docs/rfc/rfc-000{n}-a.md" for n in (1, 2, 3))
    )
    same(fixes_of(small, "D5"), [None])


def sound(small: Small) -> None:
    """A sound project: nested catalogs, a path with a letter not of ASCII, a hook that warns, dials that wait
    for a commit, and a CI that calls the scan through a script. D5, D6, D11, D13 and D14 say nothing."""
    small.git("rm", "-q", "-r", "docs/adr")
    wide = {"prefix": "doc", "territory": ["записи/**"], "width": 4}
    narrow = {"prefix": "adr", "territory": ["записи/adr/**"], "width": 3}
    files(small, "записи/doc-0001-a.md", "записи/adr/adr-001-a.md", "записи/adr/adr-002-b.md")
    small.write("tools/check.sh", 'sh "$CATALOGS/scripts/check-catalog-item.sh" \\\n  --scan "$PWD"\n')
    small.write(".github/workflows/ci.yml", "jobs:\n  a:\n    steps:\n      - run: sh tools/check.sh\n")
    small.commit("ci")
    small.dials(catalogs=[wide, narrow], severity="warn")
    for key in ("D5", "D6", "D7", "D11", "D13", "D14"):
        quiet(small.look(key))


CASES_C_CHECKS = (
    d7_a_stray_beside_the_folder,
    d6_beside_items_listed_one_by_one,
    d7_a_template_beside,
    d7_one_prefix_in_two_folders,
    d7_a_time_is_no_number,
    d6_a_template_beside,
    d6_a_number_given_again,
    d5_a_log_by_its_days,
    d5_records_that_no_catalog_lists,
    sound,
)
