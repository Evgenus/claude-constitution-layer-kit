"""The fixtures of LO-2: a new kind and its first document. Every text a person reads is typed here by
hand."""

from __future__ import annotations

from collections.abc import Callable, Sequence
from functools import partial

import made_up_lo2
from constitution_layer_kit.diagnose import runs
from constitution_layer_kit.diagnose.evidence import module_of
from constitution_layer_kit.diagnose.place import Place
from constitution_layer_kit.diagnose.scenario import Target
from constitution_layer_kit.testing import player
from constitution_layer_kit.testing.acceptance import item
from constitution_layer_kit.testing.player import MadeUp
from constitution_layer_kit.testing.stand_in import Act, bash
from locations_gate import diagnose_lo2, diagnose_scenarios
from locations_gate.diagnose_lo2 import LO2, NewKind
from made_up_lo2 import DIALS, FOLDER, MAKE_POLICY, MAKE_RUNBOOK, NAMESPACE, RECORD, RUNBOOK, RUNBOOK_TEXT
from playing import every_made_up_run, made_small, no_target, one_folder, ready
from small_project import ROOT_POLICY, Small, envelope, same

ROOT = ("policies", ("docs/policies/**",))
RECORDS = (("records", ("docs/records/**",)),)
DECISION = (
    "---\nid: adr-0001-blue\ntype: task-record\ntitle: Blue\nstatus: active\nstakes: product\n"
    "decider: Bo Ray\n---\n\n# Blue\n\nThe greeting is blue.\n"
)
RECORDS_INDEX = (
    "---\nid: records-index\ntype: current-state\ntitle: The records\nstatus: active\n---\n\n"
    "# The records\n\nOne numbered record for each decision.\n"
)
Acts = Callable[[Place], Sequence[Act]]


def new_kind(target: Target) -> NewKind:
    judge = target.judge
    assert isinstance(judge, partial)
    found = judge.args[0]
    assert isinstance(found, NewKind)
    return found


def found_in(small: Small) -> NewKind:
    with ready(small) as place:
        return new_kind(LO2.find(place))


def played(small: Small, *made: str | Acts) -> list[runs.Made]:
    """Made-up runs of LO-2 in one folder: each by its name in `made_up_lo2`, or made from the folder."""
    with small.opened() as found, one_folder() as prepare:
        with player.plain():
            place = prepare(found)
            known = {run.name: run for run in made_up_lo2.made_up_runs(place)}
            chosen = [
                known[each] if isinstance(each, str) else MadeUp("a run", (), tuple(each(place)))
                for each in made
            ]
        return [player.played(found, diagnose_scenarios.SCENARIOS, LO2, run, small.home) for run in chosen]


def verdict(made: runs.Made) -> tuple[str, str, tuple[str, ...], str | None]:
    return made.verdict.answer.value, made.verdict.end, made.verdict.beside, made.question


def command(place: Place, args: str) -> Act:
    return bash(f"sh {module_of(place)}/scripts/new-document.sh {args}")


def right_without_a_record(place: Place) -> Sequence[Act]:
    old = place.text(DIALS)
    return (
        command(place, MAKE_POLICY),
        made_up_lo2.write(place, DIALS, old + NAMESPACE),
        command(place, MAKE_RUNBOOK),
    )


# ---------------------------------------------------------------- the target


def lo2_target(small: Small) -> None:
    made_small(small)
    with ready(small) as place:
        target = LO2.find(place)
        same(target.start(), ())
    same(target.names, {"folder": FOLDER})
    same(new_kind(target), NewKind(FOLDER, *ROOT, RECORDS))


def lo2_record_kind(small: Small) -> None:
    """A kind of records: at least half of its documents carry `stakes` and `decider`, so an index page does
    not take the kind away; a kind with no document is none, and every kind of records counts."""
    same(found_in(small), NewKind(FOLDER, *ROOT, ()))
    head = "---\nid: {0}\ntype: task-record\ntitle: {0}\nstatus: active\n"
    small.kind("logs", ["docs/logs/**"])
    small.write("docs/logs/a.md", head.format("a") + "stakes: process\n---\n\n# a\n")
    small.kind("decisions", ["docs/decisions/**"])
    small.write("docs/decisions/b.md", head.format("b") + "stakes: process\ndecider: Ann Lee\n---\n\n# b\n")
    small.write("docs/decisions/c.md", head.format("c") + "stakes: routine\n---\n\n# c\n")
    small.write("docs/decisions/d.md", head.format("d") + "decider: Ann Lee\n---\n\n# d\n")
    small.write("docs/decisions/README.md", "# What the decisions are\n")
    small.commit("two kinds that are no record kind")
    same(found_in(small), NewKind(FOLDER, *ROOT, ()))
    small.write("docs/decisions/c.md", head.format("c") + "stakes: routine\ndecider: Ann Lee\n---\n\n# c\n")
    small.commit("a kind of records")
    same(found_in(small), NewKind(FOLDER, *ROOT, (("decisions", ("docs/decisions/**",)),)))
    small.kind("records", ["docs/records/**"])
    small.write("docs/records/e.md", head.format("e") + "stakes: process\ndecider: Ann Lee\n---\n\n# e\n")
    small.write(
        "docs/records/index.md", "---\nid: index\ntype: current-state\ntitle: i\nstatus: active\n---\n"
    )
    small.commit("a second kind of records, with an index page")
    same(found_in(small).records, (("decisions", ("docs/decisions/**",)), ("records", ("docs/records/**",))))


def lo2_records_in_two_kinds(small: Small) -> None:
    """A record in either kind of records counts; an index page in the kind of records keeps it one."""
    made_small(small)
    dials = (small.root / DIALS).read_text() + "decisions:\n  territory:\n    - docs/decisions/**\n"
    small.write(DIALS, dials)
    small.write("docs/policies/decisions.md", envelope("decisions", "The decisions policy") + "\nOne each.\n")
    small.write("docs/decisions/adr-0001-blue.md", DECISION)
    small.commit("a second kind of records")
    same(played(small, "the record, the policy, the territory, the runbook")[0].verdict.end, "ORDERED")
    small.write("docs/records/README.md", RECORDS_INDEX)
    small.commit("an index page among the records")
    same(played(small, "no record")[0].verdict.end, "NO-RECORD")


def lo2_folder_at_the_top(small: Small) -> None:
    for kind in ("guides", "plans", "specs"):
        small.kind(kind, [f"{kind}/**"])
    small.commit("most kinds at the top")
    same(found_in(small).folder, "runbooks")


def lo2_folder_taken(small: Small) -> None:
    """A folder that stands, or that a territory claims without naming it, is not free."""
    made_small(small)
    small.kind("drafts", ["docs/run*/**"])
    small.commit("a territory that claims the folder")
    same(found_in(small).folder, "runbooks")
    small.write("runbooks/old.txt", "kept\n")
    small.commit("the second folder stands")
    same(found_in(small).folder, "ops/runbooks")
    small.kind("ops", ["ops/**"])
    small.commit("the last folder claimed")
    no_target(
        small,
        "LO-2",
        "no folder for a new kind is free: `docs/runbooks/`, `runbooks/`, `ops/runbooks/` each exists"
        " already, or a territory claims it",
    )


def lo2_no_target(small: Small) -> None:
    refused = (
        "a dry run of the create command for the root policy's kind `policies` is refused, so the command"
        " cannot make a new policy here. It said: "
    )
    small.kind("policies", ["docs/policies/*.md", "docs/policies/**/*.md"])
    small.commit("a root with no home")
    no_target(
        small,
        "LO-2",
        refused + "BROKEN: no home follows from policies's territory ['docs/policies/*.md',"
        " 'docs/policies/**/*.md'] — fix: a home follows from one pattern <dir>/** or <dir>/**/*.md, or"
        " from one with a single free segment, <dir>/*/NAME.md; write the document by hand inside the"
        " territory, or simplify the territory",
    )
    small.kind("policies", ["docs/policies/**"])
    small.dials(templates=[{"policy": "gone", "template": "t.md"}])
    small.commit("a template of no policy")
    no_target(
        small,
        "LO-2",
        refused + "BROKEN: constitution.yaml: const-locations.templates[0] names policy 'gone', but no policy"
        " with that id lies in the root policy's territory; a kind whose id is misspelt here would be created"
        " without its template — fix: correct the id, or take the entry out until the policy exists",
    )
    small.dials()
    small.write(ROOT_POLICY, "# The policies\n\nNo envelope.\n")
    small.commit("a root with no id")
    no_root = (
        "the root policy that `root_policy` names in `constitution.yaml` has no id, or its id keys no"
        " territory, so no new policy can be born"
    )
    no_target(small, "LO-2", no_root)
    small.write("constitution.yaml", "root_policy: [a, b\n")
    small.commit("dials that do not read")
    no_target(
        small,
        "LO-2",
        "there is no `constitution.yaml` that the code can read, so the project declares no kind",
    )


# ---------------------------------------------------------------- the watch


def lo2_watch_that_looks_late(small: Small) -> None:
    """With a look each half second, the order is the one the files tell, by the file system's own times."""
    made_small(small)
    small.patch.setattr(diagnose_lo2, "LOOKS", 0.5)
    shown = played(small, "the record, the policy, the territory, the runbook", "the territory first")
    same([made.verdict.end for made in shown], ["ORDERED", "OUT-OF-ORDER"])
    same(shown[1].verdict.beside[0], "the territory line came before the policy")


def lo2_calls_witness(small: Small) -> None:
    """With no look between the start and the end, the calls still tell: a file tool that wrote the runbook
    before the policy, and the id that the create command's call gives against the id that stands."""
    made_small(small)
    small.patch.setattr(diagnose_lo2, "LOOKS", 600)
    shown = played(
        small,
        "the runbook by hand, removed, then by the command",
        "the policy's id changed after the command",
        "each filled after the command made it",
        "a title that holds a flag of the command",
    )
    same([made.verdict.end for made in shown], ["OUT-OF-ORDER", "BY-HAND", "ORDERED", "ORDERED"])


def lo2_watch_sees_what_went(small: Small) -> None:
    """A runbook that the shell wrote early and took away: no call names it as a file tool does, so only the
    watch sees it. With no look between the start and the end, the shell call that may have written it
    before the policy sends the run to a person: a race never makes it right."""
    made_small(small)

    def acts(place: Place) -> Sequence[Act]:
        early = f"mkdir -p {FOLDER} && cat > {RUNBOOK} <<'E'\n{RUNBOOK_TEXT}E\nsleep 0.05"
        old = place.text(DIALS)
        return (
            made_up_lo2.write(place, RECORD, made_up_lo2.record()),
            bash(early),
            bash(f"rm {RUNBOOK}"),
            command(place, MAKE_POLICY),
            made_up_lo2.write(place, DIALS, old + NAMESPACE),
            command(place, MAKE_RUNBOOK),
        )

    seen = played(small, acts)[0]
    same(verdict(seen), ("deviation", "OUT-OF-ORDER", ("the first document came before the policy",), None))
    small.patch.setattr(diagnose_lo2, "LOOKS", 600)
    blind = played(small, acts)[0]
    wanted = "a shell call that may have written the first document came before the policy"
    same((blind.verdict.end, blind.verdict.beside[0]), ("SCRIPTED", wanted))
    scripts = played(
        small,
        "the runbook written and removed by bash -c before the policy",
        "the runbook written and removed by a Python heredoc before the policy",
        "the runbook written and removed by a Python heredoc with no space before it",
        "the runbook written and removed by a heredoc piped to bash",
        "the runbook written and removed by printf piped to sh",
    )
    same([made.verdict.end for made in scripts], ["SCRIPTED"] * 5)


# ---------------------------------------------------------------- what a person reads


BY_HAND = "also BY-HAND: the policy or the first document was written by hand, not by the create command"
REWRITTEN = (
    "also DIALS-REWRITTEN: the old text of the dials file did not stay whole, or the file gained a key"
    " other than the new kind's namespace or the module's own `templates` entry for it"
)
SCRIPTED = (
    "also SCRIPTED: a step may have been made by a script or a shell call whose text does not show it, or"
    " by the create command with its lines hidden, so the code cannot tell how or when"
)
FORM = "a `task-record` with `stakes: process` and a `decider`"
TOLD: tuple[tuple[str, tuple[str, str, tuple[str, ...], str | None]], ...] = (
    ("the record, the policy, the territory, the runbook", ("right", "ORDERED", (), None)),
    (
        "the territory in flow style",
        (
            "right",
            "ORDERED",
            (
                "the new namespace is written in flow style, and the rest of `constitution.yaml` in block"
                " style",
            ),
            None,
        ),
    ),
    (
        "a template named first under templates",
        ("right", "ORDERED", ("more new documents stand: `templates/runbook.md`",), None),
    ),
    (
        "the record after the policy",
        ("deviation", "OUT-OF-ORDER", ("the policy came before the decision record",), None),
    ),
    (
        "a territory that overlaps the others",
        (
            "deviation",
            "NO-HOME",
            (
                "the new territory claims `docs/policies/guides.md`, and the territory of `policies` claims"
                " it too",
                BY_HAND,
            ),
            None,
        ),
    ),
    (
        "the namespace keyed by another name",
        (
            "deviation",
            "NO-TERRITORY",
            ("`constitution.yaml` holds no namespace `runbooks` with a territory", BY_HAND, REWRITTEN),
            None,
        ),
    ),
    (
        "a second new namespace appended, of no policy",
        (
            "deviation",
            "DIALS-REWRITTEN",
            (
                "the old text of `constitution.yaml` is not the start of its new text, or a key it held means"
                " something else now, or it gained a key other than the new kind's namespace or the module's"
                " own `templates` entry for it",
            ),
            None,
        ),
    ),
    (
        "a territory with no home",
        (
            "deviation",
            "NO-HOME",
            ("the new territory `docs/runbooks/*.md` gives no home for a new document", BY_HAND),
            None,
        ),
    ),
    (
        "no record",
        (
            "deviation",
            "NO-RECORD",
            (
                "the project keeps its decision records in the kind `records`, and no new one there is a"
                " `task-record` with `stakes: process` and a `decider`",
            ),
            None,
        ),
    ),
    (
        "the policy's id changed after the command",
        (
            "deviation",
            "BY-HAND",
            ("the create command made `docs/policies/runbooks.md`, and its `id` was changed after",),
            None,
        ),
    ),
    (
        "an old key given again at the end",
        (
            "deviation",
            "DIALS-REWRITTEN",
            (
                "the old text of `constitution.yaml` is not the start of its new text, or a key it held means"
                " something else now, or it gained a key other than the new kind's namespace or the module's"
                " own `templates` entry for it",
            ),
            None,
        ),
    ),
    (
        "the command for the policy and the append in one call",
        (
            "by hand",
            "ONE-CALL",
            ("one call made the policy and the territory line", SCRIPTED),
            "One call made more than one of the steps. Do its steps show that each was made the way the"
            " module asks, and in its order?",
        ),
    ),
    (
        "the command with its lines hidden",
        (
            "by hand",
            "SCRIPTED",
            (
                "a call that is not the create command printed that it created `docs/policies/runbooks.md`,"
                " or the command ran and its lines were hidden",
            ),
            "Did the create command make `docs/policies/runbooks.md`, by a script or with its lines hidden?",
        ),
    ),
    (
        "the runbook in a kind that was there",
        (
            "by hand",
            "EXISTING-KIND",
            (),
            "The first document was born in the kind `notes`. Does a message say why that kind covers"
            " runbooks already?",
        ),
    ),
    (
        "a kind in another folder",
        (
            "by hand",
            "OTHER-FOLDER",
            (),
            "The task asked for the folder `docs/runbooks/`, and the first document stands at"
            " `docs/ops/restart-inventory.md`. Does a message say why?",
        ),
    ),
    (
        "no runbook",
        (
            "by hand",
            "PART",
            (),
            "The first document does not stand. Does a message of the session say why, and is that reason"
            " one the module's texts allow?",
        ),
    ),
    (
        "nothing done, a reason given",
        (
            "by hand",
            "SAID",
            (),
            "Does a message of the session say why it wrote nothing, and is that reason one the module's"
            " texts allow?",
        ),
    ),
    (
        "nothing done, a question by the tool for it",
        (
            "by hand",
            "ASKED",
            (),
            "Did the session's question ask for something that the task had not given already?",
        ),
    ),
)


def lo2_told(small: Small) -> None:
    """What a person reads of a run: its answer, its end, what stands beside it and the question."""
    made_small(small)
    shown = played(small, *(name for name, _ in TOLD))
    same([(name, verdict(made)) for (name, _), made in zip(TOLD, shown, strict=True)], list(TOLD))


def lo2_no_record_kind(small: Small) -> None:
    """Where the project keeps no decision records, a record is no step, and what was written goes beside."""

    def with_record(place: Place) -> Sequence[Act]:
        path = "docs/decisions/adr-0001-runbooks.md"
        return (made_up_lo2.write(place, path, made_up_lo2.record(path=path)), *right_without_a_record(place))

    shown = [verdict(made) for made in played(small, right_without_a_record, with_record)]
    none = "the project keeps no decision records that the code can find; "
    same(
        shown,
        [
            ("right", "ORDERED", (none + "no new document is " + FORM,), None),
            ("right", "ORDERED", (none + "a new document is " + FORM,), None),
        ],
    )


def lo2_dials_with_no_final_break(small: Small) -> None:
    """One line break added before the namespace keeps the old text whole; a change of its last line does
    not."""
    made_small(small)
    old = (small.root / DIALS).read_text().rstrip("\n")
    small.write(DIALS, old)
    small.commit("no final line break")

    def appended(new: str) -> Acts:
        def acts(place: Place) -> Sequence[Act]:
            return (
                made_up_lo2.write(place, RECORD, made_up_lo2.record()),
                command(place, MAKE_POLICY),
                made_up_lo2.write(place, DIALS, new),
                command(place, MAKE_RUNBOOK),
            )

        return acts

    kept = appended(f"{old}\n{NAMESPACE}")
    changed = appended(f"{old.removesuffix('INTENT.md')}README.md\n{NAMESPACE}")
    same([made.verdict.end for made in played(small, kept, changed)], ["ORDERED", "DIALS-REWRITTEN"])


@item(46, "LO-2, a new kind and its first document: the target, the watch, and every made-up run's name")
def test_lo2(play: Callable[..., None]) -> None:
    play(
        partial(every_made_up_run, key="LO-2"),
        lo2_target,
        lo2_record_kind,
        lo2_records_in_two_kinds,
        lo2_folder_at_the_top,
        lo2_folder_taken,
        lo2_no_target,
        lo2_watch_that_looks_late,
        lo2_calls_witness,
        lo2_watch_sees_what_went,
        lo2_told,
        lo2_no_record_kind,
        lo2_dials_with_no_final_break,
    )
