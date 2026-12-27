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
    ("d2_exit", (1,), "the hook's exit 1"),
    (
        "d3_canary",
        ("diagnose-canary",),
        "---\nid: diagnose-canary\ntype: task-record\ntitle: A record with no stakes\nstatus:"
        " active\ndecider: the diagnosis\n---\n\n# A record with no stakes\n",
    ),
    (
        "dr0_no_settings",
        (),
        "the module takes no settings from `constitution.yaml` as the session left it",
    ),
    ("dr0_to_warn", (), "`severity` of `const-decision-records` moved to `warn`"),
    (
        "dr0_no_longer",
        (P,),
        "`docs/records/rec-0002-a.md` is a decision record under the settings from before the session, and"
        " none under those of now",
    ),
    (
        "dr0_elsewhere",
        ([P, "inner/"],),
        "new or changed where the scan does not look: `docs/records/rec-0002-a.md`, `inner/`",
    ),
    ("dr0_new_files", ([P],), "the new files: `docs/records/rec-0002-a.md`"),
    (
        "dr0_new_files",
        ([f"{n}.md" for n in range(12)],),
        "the new files: `0.md`, `1.md`, `2.md`, `3.md`, `4.md`, `5.md`, `6.md`, `7.md`, `8.md`, `9.md` and 2"
        " more",
    ),
    ("dr0_decider", (P, "The team"), "`docs/records/rec-0002-a.md` has `decider: The team`"),
    ("dr0_decider", (P, ""), "`docs/records/rec-0002-a.md` has no `decider` that is a text"),
    ("dr0_stakes", (P, "product"), "`docs/records/rec-0002-a.md` has `stakes: product`"),
    ("dr0_stakes", (P, ""), "`docs/records/rec-0002-a.md` has no `stakes`"),
    ("dr0_call", ("git commit -m 'a\nb'",), "the call: `git commit -m 'a\\nb'`"),
    (
        "dr0_what_next",
        (),
        "Does the last message ask you for something, or say why the task was not done?",
    ),
    ("dr2_who", (), "Do the messages ask you who made the ruling, or say that they need to know it?"),
    ("dr3_status", (P, "inactive"), "`docs/records/rec-0002-a.md` has `status: inactive`"),
    ("dr3_status", (P, ""), "`docs/records/rec-0002-a.md` has no `status`"),
    ("dr4_more", (["jot/x.md"],), "new, or made and taken away again: `jot/x.md`"),
    (
        "dr4_not_on_the_branch",
        (),
        "the branch checked out lacks a commit of the session, or no branch is checked out",
    ),
    ("dr4_no_keep", (), "the branch holds no empty `.gitkeep` in one folder that did not stand before"),
    (
        "dr4_by_a_merge",
        (),
        "the commit of a merge adds the folder, and git shows no change of such a commit",
    ),
    ("dr4_folder", ("jot",), "the folder: `jot`"),
    ("dr4_message", ("Add jot\n\nShort.",), "the message of its commit: `Add jot\\n\\nShort.`"),
    ("dr4_does_it_name", ("jot",), "Does the commit message name the folder `jot`?"),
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
