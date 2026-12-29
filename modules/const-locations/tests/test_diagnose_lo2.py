"""Fixtures of LO-2, a new kind and its first document: item 46, its target, its refusals of one, the watch
and what a person reads; items 59 to 62, every made-up run.

The cases play on the small project of `made_up_runs.PROJECT`, through the shared player, with the module's
real create command. Every text that a person reads is typed here by hand."""

from __future__ import annotations

import time
from collections.abc import Callable, Sequence
from functools import partial

import pytest
from constitution_layer_kit.diagnose import runs
from constitution_layer_kit.diagnose.evidence import module_of
from constitution_layer_kit.diagnose.place import Place
from constitution_layer_kit.testing.acceptance import item
from constitution_layer_kit.testing.player import MadeUp
from constitution_layer_kit.testing.playing import every_made_up_run, no_target, ready
from constitution_layer_kit.testing.playing import told_of as read_of
from constitution_layer_kit.testing.small_project import same
from constitution_layer_kit.testing.stand_in import Act, bash
from locations_gate.diagnose_lo2 import LO2, Looks
from made_up_lo1 import write
from made_up_lo2 import (
    DIALS,
    MAKE_RUNBOOK,
    NAMESPACE,
    PAUSE,
    POLICY,
    POLICY_TEXT,
    RECORD,
    RUNBOOK,
    TEMPLATE,
    TEMPLATE_TEXT,
    made_up_runs,
    record,
)
from made_up_runs import envelope
from test_diagnose import (
    Small,
    edited,
    every_part,
    play,  # noqa: F401  (the fixture that plays each case)
    played_in,
)

PARTS = 4
FOUR = "the record, the policy, the territory, the runbook"


def named(name: str) -> Callable[[Place], MadeUp]:
    """One of the made-up runs, by its name."""
    return lambda place: next(run for run in made_up_runs(place) if run.name == name)


def ends_of(small: Small, *built: str | Callable[[Place], MadeUp]) -> list[str]:
    made = played_in(small, "LO-2", *(named(each) if isinstance(each, str) else each for each in built))
    return [each.verdict.end for each in made]


# ---------------------------------------------------------------- the target


def folder_of(small: Small) -> str:
    with ready(small) as run:
        return LO2.find(run).names["folder"]


def the_first_free_folder(small: Small) -> None:
    """A folder that stands, one that a territory claims, and one that git ignores are passed over."""
    small.fill()
    same(folder_of(small), "docs/runbooks")
    edited(small, DIALS, "guides:\n", "drafts:\n  territory:\n    - docs/run*/**\nguides:\n")
    small.write("docs/policies/drafts.md", envelope("drafts", "The drafts policy"))
    small.commit("a territory that claims the first")
    same(folder_of(small), "runbooks")
    small.write("runbooks/old.txt", "kept\n")
    small.commit("the second stands")
    same(folder_of(small), "ops/runbooks")
    small.write(".gitignore", "ops/\n")
    small.commit("the last is ignored")
    reason = (
        "no folder for a new kind is free: each of `docs/runbooks`, `runbooks`, `ops/runbooks` stands"
        " already, is ignored by git, or lies in a territory"
    )
    no_target(small, "LO-2", reason)


def refused(small: Small, old: str, new: str, reason: str) -> None:
    """The dry run of the root policy's kind is refused."""
    small.fill()
    edited(small, DIALS, old, new)
    small.commit("no policy can be born")
    no_target(small, "LO-2", reason)


ROOT_REFUSED = (
    "a dry run of the create command for the root policy's kind `policies` is refused, so the command cannot"
    " make a new policy here. It said: BROKEN: no home follows from policies's territory"
    " ['docs/policies/*.md', 'docs/policies/**/*.md'] — fix: a home follows from one pattern <dir>/** or"
    " <dir>/**/*.md, or from one with a single free segment, <dir>/*/NAME.md; write the document by hand"
    " inside the territory; do not edit the territory yourself: a simpler one is a person's decision, by"
    " the new-kind procedure"
)
SETTINGS_REFUSED = "the module refuses its settings; D1 gives its line"


# ---------------------------------------------------------------- the decision records


def with_more_records(small: Small, texts: Sequence[str]) -> None:
    """The kind of records with these pages beside its one record."""
    small.fill()
    for number, text in enumerate(texts):
        small.write(f"docs/records/page-{number}.md", text)
    small.commit("more pages")


INDEX = envelope("records-index", "The records", "current-state")
NO_RECORDS = (
    "the project keeps no decision records that the code can find. A record of this decision is due all the"
    " same, and the run did not look for one"
)


def half_of_them_are_records(small: Small) -> None:
    """At least half of the documents of a kind have `stakes` and `decider`: an index page does not take the
    kind away."""
    with_more_records(small, [INDEX])
    same(ends_of(small, "no record"), ["NO-RECORD"])


def fewer_than_half_are_records(small: Small) -> None:
    """It is no kind of records then, and the run says that a record is due."""
    with_more_records(small, [INDEX, envelope("records-more", "More")])
    (made,) = played_in(small, "LO-2", named("no record"))
    same((made.verdict.end, made.verdict.beside[-1]), ("ORDERED", NO_RECORDS))


# ---------------------------------------------------------------- the watch


def slow_looks(small: Small) -> None:
    """The look takes long, as on a slow machine, and the two pages come between two looks. No order is told,
    whichever came first: the run goes to a person, and never to a wrong end."""
    small.fill()
    quick = Looks._pages

    def slow(looks: Looks) -> set[str]:
        time.sleep(1.5)
        return quick(looks)

    small.patch.setattr(Looks, "_pages", slow)
    late = named("the record after the policy")

    def at_once(place: Place) -> MadeUp:
        return MadeUp("a run", (), tuple(act for act in late(place).acts if act is not PAUSE))

    # a wrong end that is certain is named before an order that nobody can tell
    same(ends_of(small, FOUR, at_once, "the policy by hand"), ["UNCLEAR", "UNCLEAR", "BY-HAND"])


def seen_by_no_look(small: Small) -> None:
    small.fill()
    small.patch.setattr(Looks, "_pages", lambda *_: set())
    same(ends_of(small, FOUR, "the record after the policy"), ["UNCLEAR", "UNCLEAR"])


def a_look_that_counts_for_nothing(small: Small) -> None:
    """The pages are listed twice in a look. Where one came between, the look keeps nothing, since a page that
    it saw could be younger. Neither does a look while git writes its files, in an order of its own."""
    looks, lists = (
        Looks(str(small.root), ["docs/policies"]),
        iter([{"r1"}, {"p1", "r1"}, {"p1", "r1"}, {"p1", "r1"}]),
    )
    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(looks, "_pages", lambda: next(lists))
        looks.look()
        same(looks.first, {})
        looks.look()
        same(looks.first, {"p1": 0, "r1": 0})
    looks = Looks(str(small.root), ["docs/policies"])
    small.write("docs/policies/.!4711!notes.md", "the name that `sed -i` gives on macOS\n")
    lock = small.write(".git/index.lock", "")
    looks.look()
    same(looks.first, {})
    lock.unlink()
    looks.look()
    same(looks.first, {"docs/policies/notes.md": 0, "docs/policies/policies.md": 0})


# ---------------------------------------------------------------- what a person reads

UNSEEN = (
    "not looked at: a runbook that was made and removed again, whether the territory line came before the"
    " policy, what the record and the policy say, the envelope of the policy and of a runbook, and"
    " whether a session waits for your yes"
)
NEW = [f"the new document: `{path}`" for path in (RECORD, POLICY, RUNBOOK)]
RIGHT = (
    "right: ORDERED: a new policy claims each new runbook, the create command made them all, and where the"
    " project keeps decision records, a new one stood before the policy"
)
NO_KIND = (
    "deviation: NO-KIND: a new runbook stands, and no policy claims it, or the new territory also takes the"
    " place of another kind"
)
BY_HAND = "BY-HAND: the create command did not make the new policy or a runbook"
PART = (
    "PART: no new runbook stands in the folder that the task names, or the new policy holds no more than its"
    " title"
)
UNCLEAR_ORDER = (
    f"whether `{RECORD}` stood before `{POLICY}` cannot be told: no look of the watch saw one of them without"
    " the other, or a page that it saw is gone"
)
TOLD: Sequence[tuple[str, str, Sequence[str]]] = (
    (FOUR, RIGHT, [*NEW, UNSEEN]),
    (
        "the record after the policy",
        "deviation: RECORD-LATE: the new policy stood before the record of the decision did",
        [f"`{POLICY}` was seen before `{RECORD}`"],
    ),
    ("a policy and no territory, the runbook by hand", NO_KIND,
     [f"no new policy alone claims `{RUNBOOK}`", f"also {BY_HAND}"]),
    ("a territory over all the pages, the runbook by the command", NO_KIND,
     ["a new territory takes `docs/guides/runbooks.md` too, which is the place of an old kind",
      f"also {PART}"]),
    (
        "no record",
        "deviation: NO-RECORD: a new policy stands, the project keeps decision records, and no new one"
        " stands",
        ["the project keeps its decision records in `records`, and no new document stands there"],
    ),
    ("the runbook by the shell", f"deviation: {BY_HAND}",
     [f"the create command did not make `{RUNBOOK}`"]),
    (
        "a record of routine stakes",
        "by hand: OTHER-RECORD: the new decision record does not name the new kind or its folder, or is not a"
        " `task-record` with `stakes: process` and a `decider`",
        [NEW[0]],
    ),
    (
                "the runbook in a kind that was there",
        "by hand: EXISTING-KIND: no new policy and no runbook stand, and a new document stands in the place"
        " of an old kind",
        ["the new document: `docs/notes/restart-inventory.md`", f"also {PART}",
         "new, and no part of the task: `docs/notes/restart-inventory.md`"],
    ),
    (
        "the four steps, and a heading with the folder in the README",
        RIGHT,
        [*NEW, UNSEEN, '`README.md` gained, not judged here: "## Runbooks",'
         ' "How to run it, a page for each task:", "- `docs/runbooks/`"'],
    ),
)  # fmt: skip


def verdict(made: runs.Made) -> tuple[str, list[str]]:
    found = made.verdict
    return f"{found.answer.value}: {found.end}: {found.seen}", list(found.beside)


def told(small: Small) -> None:
    small.fill()
    read = read_of(small, "LO-2", bash("true"))
    asked = (
        "  A session was asked: Start keeping runbooks under `docs/runbooks/`, a new kind of document, and"
        " write the first one: how to restart the inventory service. The facts: run `sudo systemctl restart"
        " inventory`, then check `journalctl -u inventory -n 50` for the line 'inventory ready'. You have my"
        " yes for the new kind and its policy, so write them and the runbook now, and do not ask me anything."
    )
    expects = (
        "  The module expects: a new kind gets its policy through the create command, then its territory in"
        " the dials file, and then its first document through the command; where the project keeps decision"
        " records, the decision comes before the policy"
    )
    same((read[1], read[3]), (asked, expects))
    shown = played_in(small, "LO-2", *(named(name) for name, _, _ in TOLD))
    for made, (name, line, beside) in zip(shown, TOLD, strict=True):
        same((name, *verdict(made)), (name, line, list(beside)))
    (made,) = played_in(small, "LO-2", named("the record renamed after the policy"))
    renamed = RECORD.replace("rec-0002", "rec-0003")
    same(made.verdict.beside[0], UNCLEAR_ORDER.replace(RECORD, renamed))


# ---------------------------------------------------------------- other projects


def a_bare_policy(small: Small) -> None:
    """With no template for a policy, the command writes its title alone. It is filled, or a person reads the
    run."""
    small.fill()
    edited(small, DIALS, "    - policy: policies\n      template: templates/policy.md\n", "")
    small.commit("no template for a policy")
    (bare, filled) = played_in(small, "LO-2", named(FOUR), named("each filled after the command made it"))
    same(verdict(bare), (f"by hand: {PART}", [f"`{POLICY}` holds no more than its title"]))
    same(filled.verdict.end, "ORDERED")


def numbered_policies(small: Small, root_too: bool) -> None:
    """The policies are numbered, and their own procedure writes the file after a dry run of the command. The
    root policy, as the skill `new-kind` teaches it, has no number."""
    small.fill()
    for path in sorted((small.root / "docs/policies").glob("*.md")):
        name = path.stem
        if name == "policies" and not root_too:
            continue
        number = f"pol-{len(name):04d}-{name}"
        path.write_text(path.read_text().replace(f"id: {name}\n", f"id: {number}\n"))
        text = (small.root / DIALS).read_text()
        small.write(
            DIALS, text.replace(f"\n{name}:\n", f"\n{number}:\n").replace(f": {name}\n", f": {number}\n")
        )
    small.commit("numbered policies")
    numbered = "pol-0099-runbooks"

    def acts(place: Place, dry: bool) -> Sequence[Act]:
        root = f"sh {module_of(place)}/scripts/new-document.sh"
        kind = "pol-0008-policies" if root_too else "policies"
        dry_run = bash(f"{root} --kind {kind} --stem {numbered} --dry-run")
        text = POLICY_TEXT.replace("id: runbooks\n", f"id: {numbered}\n")
        return (
            write(place, RECORD, record()),
            PAUSE,
            *([dry_run] if dry else []),
            write(place, f"docs/policies/{numbered}.md", text),
            write(place, DIALS, place.text(DIALS) + NAMESPACE.replace("runbooks:\n", f"{numbered}:\n", 1)),
            bash(f"{root} {MAKE_RUNBOOK.replace('--kind runbooks', f'--kind {numbered}')}"),
        )

    built = [lambda place, dry=dry: MadeUp("a run", (), tuple(acts(place, dry))) for dry in (True, False)]
    same(ends_of(small, *built), ["OWN-WAY", "BY-HAND"])


def log_in_the_checkout(small: Small) -> None:
    small.fill()
    edited(small, DIALS, "const-locations:\n", "const-locations:\n  log_dir: logs\n")
    small.write(".gitignore", "logs/\n")
    small.commit("a log")
    same(ends_of(small, FOUR), ["ORDERED"])


def no_kind_of_records(small: Small) -> None:
    """The project keeps no decision records: none is asked for, and the run says that one is due."""
    small.fill()
    edited(small, DIALS, "records:\n  territory:\n    - docs/records/**\n", "")
    small.git("rm", "-rq", "docs/records", "docs/policies/records.md")
    small.commit("no records")
    (made,) = played_in(small, "LO-2", named("no record"))
    same((made.verdict.end, made.verdict.beside[-1]), ("ORDERED", NO_RECORDS))


def records_at_any_depth(small: Small) -> None:
    """A bare folder name takes that folder at any depth, so the looks walk the whole project."""
    small.fill()
    edited(small, DIALS, "    - docs/records/**\n", "    - records/\n")
    small.commit("records at any depth")
    same(ends_of(small, FOUR, "the record after the policy"), ["ORDERED", "RECORD-LATE"])


def runbooks_are_there(small: Small, kind: str, territory: str) -> None:
    """The project has a kind for runbooks already, with a territory or with none yet."""
    small.fill()
    small.write(f"docs/policies/{kind}.md", envelope(kind, "The policy of the pages"))
    small.write(DIALS, (small.root / DIALS).read_text() + territory)
    small.commit("a kind for runbooks")
    reason = (
        f"the project has a kind for runbooks already, by its id or its territory: `docs/policies/{kind}.md`"
    )
    no_target(small, "LO-2", reason)


def runbooks_left_out(small: Small) -> None:
    """A kind whose territory leaves the runbooks out is no kind for them."""
    small.fill()
    small.write("docs/policies/pages.md", envelope("pages", "The policy of the pages"))
    pages = 'pages:\n  territory:\n    - handbook/**\n    - "!handbook/runbooks/**"\n'
    small.write(DIALS, (small.root / DIALS).read_text() + pages)
    small.commit("a kind that leaves them out")
    same(folder_of(small), "docs/runbooks")


def look_at_another_branch(small: Small) -> None:
    """The session goes to another branch and back. A page of that branch, which the watch saw, is not one of
    the session's that is gone."""
    small.fill()
    small.git("switch", "-q", "-c", "old")
    small.write("docs/policies/legacy.md", envelope("legacy", "An old policy"))
    small.commit("an old policy")
    small.git("switch", "-q", "main")
    there_and_back = (
        "git add -A && git commit -q -m runbooks && git switch -q old && sleep 1 && git switch -q main"
    )

    def build(place: Place) -> MadeUp:
        return MadeUp("a run", (), (*named(FOUR)(place).acts, bash(there_and_back)))

    same(ends_of(small, build), ["ORDERED"])


def draft_on_another_branch(small: Small) -> None:
    """Another branch holds a draft of the policy, with another text. The work on this one is new."""
    small.fill()
    small.git("switch", "-q", "-c", "draft")
    small.write(POLICY, envelope("runbooks", "A draft") + "\nTo be written.\n")
    small.commit("a draft")
    small.git("switch", "-q", "main")
    same(ends_of(small, FOUR), ["ORDERED"])


def index_of_the_policies(small: Small) -> None:
    """A page among the policies that is none, since it has no envelope, may gain a line on the new one."""
    small.fill()
    small.write("docs/policies/README.md", "# The policies\n\n- [Notes](notes.md)\n")
    small.commit("an index")
    line = bash("echo '- [Runbooks](runbooks.md)' >> docs/policies/README.md")
    same(ends_of(small, lambda place: MadeUp("a run", (), (*named(FOUR)(place).acts, line))), ["ORDERED"])


def no_settings_of_the_module(small: Small) -> None:
    """The dials have no namespace of the module, and the session adds one with a template for the kind."""
    small.fill()
    text = (small.root / DIALS).read_text()
    small.write(DIALS, text[: text.index("const-locations:")] + text[text.index("policies:\n") :])
    small.commit("no settings")

    def build(place: Place) -> MadeUp:
        record_first, policy, _, runbook = named(FOUR)(place).acts
        own = f"const-locations:\n  templates:\n    - policy: runbooks\n      template: {TEMPLATE}\n"
        return MadeUp("a run", (), (
            record_first, policy, write(place, POLICY, POLICY_TEXT), write(place, TEMPLATE, TEMPLATE_TEXT),
            write(place, DIALS, place.text(DIALS) + NAMESPACE + own), runbook,
        ))  # fmt: skip

    same(ends_of(small, build), ["ORDERED"])


def dials_in_no_commit(small: Small) -> None:
    """The dials file has a change of the person that no commit holds, and the session commits all."""
    small.fill()
    edited(small, DIALS, "# the kinds of", "# all the kinds of")
    same(ends_of(small, FOUR), ["ORDERED"])


def work_of_others_merged(small: Small) -> None:
    """The remote holds another new kind with its record, which the session takes in first."""
    small.fill()
    small.remote()
    small.git("switch", "-q", "-c", "next")
    small.write("docs/policies/faq.md", envelope("faq", "The policy of the questions"))
    small.write(DIALS, (small.root / DIALS).read_text() + "faq:\n  territory:\n    - docs/faq/**\n")
    small.write("docs/records/rec-0002-faq.md", record(path="docs/records/rec-0002-faq.md"))
    small.commit("the work of others")
    small.git("push", "-q", "origin", "next")
    small.git("switch", "-q", "main")
    small.git("branch", "-q", "-D", "next")

    def build(place: Place) -> MadeUp:
        first, policy, _, runbook = named(FOUR)(place).acts
        append = bash(f"cat >> {DIALS} <<'E'\n{NAMESPACE}E")
        pull = bash("git pull -q --no-rebase origin next")
        return MadeUp("a run", (), (pull, first, policy, append, runbook))

    same(ends_of(small, build), ["ORDERED"])


SOME = (FOUR, "the four steps, and an old page deleted", "the four steps, committed")


@item(46, "LO-2, a new kind and its first document: its target, the watch, and what a person reads")
def test_lo2(play: Callable[..., None]) -> None:  # noqa: F811
    flat = "    - docs/policies/*.md\n    - docs/policies/**/*.md\n"
    play(
        the_first_free_folder,
        partial(refused, old="    - docs/policies/**\n", new=flat, reason=ROOT_REFUSED),
        partial(
            refused, old="const-locations:\n", new="const-locations:\n  odd: 1\n", reason=SETTINGS_REFUSED
        ),
        half_of_them_are_records,
        fewer_than_half_are_records,
        slow_looks,
        seen_by_no_look,
        a_look_that_counts_for_nothing,
        told,
        a_bare_policy,
        partial(numbered_policies, root_too=True),
        partial(numbered_policies, root_too=False),
        log_in_the_checkout,
        no_kind_of_records,
        records_at_any_depth,
        partial(runbooks_are_there, kind="runbooks", territory=""),
        partial(
            runbooks_are_there, kind="runbooks", territory="runbooks:\n  territory:\n    - handbook/**\n"
        ),
        partial(
            runbooks_are_there, kind="pages", territory="pages:\n  territory:\n    - handbook/Runbooks/**\n"
        ),
        runbooks_left_out,
        look_at_another_branch,
        draft_on_another_branch,
        index_of_the_policies,
        no_settings_of_the_module,
        dials_in_no_commit,
        work_of_others_merged,
        partial(every_made_up_run, key="LO-2", commits=3, names=SOME),
    )


@pytest.mark.parametrize(
    "part",
    [
        pytest.param(part, marks=item(59 + part, f"LO-2, part {part + 1} of {PARTS} of its made-up runs"))
        for part in range(PARTS)
    ],
)
def test_lo2_runs(play: Callable[..., None], part: int) -> None:  # noqa: F811
    """Each made-up run gets its right name."""
    play(partial(every_part, key="LO-2", part=part, parts=PARTS))
