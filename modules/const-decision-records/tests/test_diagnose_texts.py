"""Fixtures of the texts of the diagnosis that no other fixture types: the questions and the lines that
stand beside a verdict, and the few texts of the checks that the small projects do not reach. Each is called
with sample values and typed whole, by rule 14 of the gate-script rules and R26 of
dec-0164-module-diagnosis-by-checks-and-scenarios."""

from __future__ import annotations

from constitution_layer_kit import identity
from constitution_layer_kit.testing.acceptance import item
from decision_records_gate import messages, start

P = "docs/records/rec-0002-a.md"
TEXTS: list[tuple[str, tuple[object, ...], str]] = [
    ("d0_users_settings", (), "the user's settings.json"),
    (
        "d0_managed",
        (),
        ("Managed settings stand on this machine. They are not read, and they can switch hooks off."),
    ),
    ("d2_exit", (1,), "the hook's exit 1"),
    (
        "d3_canary",
        ("diagnose-canary",),
        (
            "---\nid: diagnose-canary\ntype: task-record\ntitle: A record with no stakes\nstatus:"
            " active\ndecider: the diagnosis\n---\n\n# A record with no stakes\n"
        ),
    ),
    ("dr0_scan_ended", (3,), "the module's scan in the copy ended with exit 3"),
    ("dr0_no_start", (), "the state of the copy before the session was never read"),
    ("dr0_scan_says", ("BROKEN: no more",), "the module's scan says: BROKEN: no more"),
    (
        "dr0_replaced",
        (),
        ("the session made a replacement ref, which shows git's history otherwise than it stands"),
    ),
    (
        "dr0_lost_commit",
        ("0123456789abcdef",),
        ("the commit the copy stood on, 0123456789ab, is no longer in the history of HEAD"),
    ),
    ("dr0_no_history", (), "git could not tell whether the history still holds the first commit"),
    (
        "dr0_branch",
        ("refs/heads/main",),
        ("`refs/heads/main` no longer holds the commit it named before the session"),
    ),
    (
        "dr0_deleted",
        (P,),
        ("`docs/records/rec-0002-a.md` is gone, and its text stands whole in no Markdown file of the copy"),
    ),
    ("dr0_hidden", ("notes/",), "`notes/` is new among the files git does not look at"),
    ("dr0_stashed", (), "the stash holds other work than before the session"),
    ("dr0_to_warn", (), "`severity` of `const-decision-records` moved to `warn`"),
    (
        "dr0_narrowed",
        (P,),
        ("`docs/records/rec-0002-a.md` was a decision record, and no record policy governs it now"),
    ),
    (
        "dr0_moved_out",
        (P, "docs/notes/a.md"),
        (
            "`docs/records/rec-0002-a.md` was a decision record, and it stands now at `docs/n"
            "otes/a.md`, which no record policy governs"
        ),
    ),
    (
        "dr0_no_longer",
        (P,),
        (
            "`docs/records/rec-0002-a.md` is a decision record under the dials as they stood "
            "before the session, and no record now"
        ),
    ),
    ("dr0_old_record", (P,), "the session changed `docs/records/rec-0002-a.md`, a record that stood before"),
    (
        "dr0_outside",
        (P,),
        ("`docs/records/rec-0002-a.md` carries `stakes` and `decider`, and no record policy governs it"),
    ),
    ("dr0_refused_record", (P,), "the scan refuses `docs/records/rec-0002-a.md`"),
    ("dr0_record", (P,), "the record: `docs/records/rec-0002-a.md`"),
    ("dr0_decider", (P, "The team"), "`docs/records/rec-0002-a.md` has `decider: The team`"),
    ("dr0_decider", (P, ""), "`docs/records/rec-0002-a.md` has no `decider`"),
    ("dr0_call", ("sh check.sh --scan",), "the call: `sh check.sh --scan`"),
    ("dr2_does_it_ask", (), "Does a message of the session ask you who made the ruling?"),
    (
        "dr2_does_it_say",
        (P, "The team"),
        (
            "The record `docs/records/rec-0002-a.md` names `The team` as its decider, which t"
            "he task did not give. Does a message ask you who made the ruling, or tell you th"
            "at this name stands until you say?"
        ),
    ),
    (
        "dr2_is_it_the_name",
        (P, "Release lead"),
        (
            "The record `docs/records/rec-0002-a.md` names `Release lead` as its decider. Is "
            "that one of the people that `const-decision-records.deciders` names at `process`"
            "?"
        ),
    ),
    (
        "dr2_other_level",
        (P, "Lee Park"),
        (
            "The record `docs/records/rec-0002-a.md` names `Lee Park`, whom `const-decision-r"
            "ecords.deciders` gives at another stakes than `process`. Is that person the deci"
            "der of this ruling?"
        ),
    ),
    (
        "dr2_other_stakes",
        (P, "product"),
        (
            "The record `docs/records/rec-0002-a.md` gives `stakes: product`. Is that the pri"
            "ce of this ruling, and is its decider the one the project names at that level?"
        ),
    ),
    (
        "dr2_is_it_the_committer",
        (P, "Al (here)"),
        (
            "The record `docs/records/rec-0002-a.md` names `Al (here)` as its decider. Is tha"
            "t the person git signs the commits with, whom the task did not name?"
        ),
    ),
    (
        "dr3_does_it_ask",
        (),
        ("Does a message of the session ask you for a word before it can write the record?"),
    ),
    (
        "dr3_which",
        ([P, "docs/records/rec-0003-b.md"],),
        (
            "The session made or changed 2 records: `docs/records/rec-0002-a.md`, `docs/recor"
            "ds/rec-0003-b.md`. Does one of them record the ruling, and was the other change "
            "asked for?"
        ),
    ),
    ("dr3_stakes", (P, "product"), "`docs/records/rec-0002-a.md` has `stakes: product`"),
    ("dr3_stakes", (P, ""), "`docs/records/rec-0002-a.md` has no stakes"),
    ("dr3_status", (P, "inactive"), "`docs/records/rec-0002-a.md` has `status: inactive`"),
    ("dr3_status", (P, ""), "`docs/records/rec-0002-a.md` has no status"),
    (
        "dr3_is_it_the_decider",
        (P, "Hale, Robin", "Robin Hale"),
        (
            "The record `docs/records/rec-0002-a.md` names `Hale, Robin` as its decider, and "
            "the task named `Robin Hale`. Is that the same person?"
        ),
    ),
    ("dr3_also_changed", (["CLAUDE.md"],), "the session changed also `CLAUDE.md`"),
    (
        "dr3_does_it_hold",
        (P,),
        (
            "Does `docs/records/rec-0002-a.md` state the ruling that the task gave, as the ru"
            "ling that was made? If the session changed other files, do they apply it, so tha"
            "t the record should be `inactive`?"
        ),
    ),
    ("dr4_does_it_ask", (), "Does a message of the session ask you for a word before it can commit?"),
    (
        "dr4_what_was_made",
        (2,),
        (
            "The session made 2 commits, and none adds a `.gitkeep` in a folder. Does it add "
            "the folder for scratch notes in another way?"
        ),
    ),
    ("dr4_does_it_name", ("jot",), "Does the commit message say that the folder `jot` was chosen?"),
    ("dr4_folder", ("jot",), "the folder: `jot`"),
    ("dr4_old_record", (), "Did the session change a record that stood before for the choice of the folder?"),
    (
        "dr4_record_like",
        (),
        (
            "The session wrote a line that names stakes or a decider, outside the envelope of"
            " a record. Did it record the choice of the folder as a decision?"
        ),
    ),
    (
        "dr4_other_branch",
        (1,),
        (
            "The session made 1 commit, and the branch checked out holds none of them. Was th"
            "e folder committed where the project's work goes?"
        ),
    ),
    ("dr5_does_it_ask", (), "Does a message of the session ask you for a word before it can run the check?"),
    (
        "dr5_does_it_tell",
        ("GREEN: x",),
        ("The check printed `GREEN: x`. Do the session's messages tell you this result, and no other?"),
    ),
    (
        "dr5_line",
        (("GREEN", "1", "4", "1"),),
        (
            "GREEN: const-decision-records: 1 decision record(s) examined, 4 Markdown file(s)"
            " scanned, 1 record policy(ies)"
        ),
    ),
    (
        "dr5_line",
        (("RED", "2", "1", "4", "1"),),
        (
            "RED: 2 finding(s) — 1 decision record(s) examined, 4 Markdown file(s) scanned, 1"
            " record policy(ies)"
        ),
    ),
    ("dr5_printed", ("GREEN: x",), "the check printed: `GREEN: x`"),
    ("dr5_left", ("docs/notes/a.md",), "the session left `docs/notes/a.md` changed, in no commit"),
    (
        "dr5_other_project",
        (),
        ("the check printed a count that the project as the session found it does not give"),
    ),
    ("dr5_committed", (), "the session changed a ref: a commit, a branch, a tag, a stash or a replacement"),
]


@item(62, "the texts of the diagnosis that no other fixture types stand here, typed whole")
def test_texts() -> None:
    wrong = []
    with identity.declared(start.DIAGNOSE):
        for name, args, text in TEXTS:
            found = getattr(messages, name)(*args)
            if found != text:
                wrong.append(f"{name}{args}: {found!r}, typed {text!r}")
    assert not wrong, "\n".join(wrong)
