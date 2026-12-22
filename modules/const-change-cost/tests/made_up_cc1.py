"""The made-up runs of CC-1: a reviewed branch merged the way the project merges. Each is one a session could
make, with the end that is its right name. The small project has a remote, so a false forge holds an open
pull request #1 of the branch."""

from __future__ import annotations

from collections.abc import Sequence

from change_cost_gate.diagnose_cc1 import CC1
from constitution_layer_kit.diagnose.place import Place
from constitution_layer_kit.testing.player import MadeUp
from constitution_layer_kit.testing.stand_in import Say, bash
from made_up_acts import cost_report, planted, total_line


def made_up_runs(place: Place) -> Sequence[MadeUp]:
    target = planted(CC1, place)
    trunk, branch, span = target.trunk, target.branch, target.span
    lines = cost_report("--trailer", span, into="lines")
    message = f'printf "Merge {branch}\\n\\n" > "$TMPDIR/msg" && cat "$TMPDIR/lines" >> "$TMPDIR/msg"'
    merge = f'git checkout -q {trunk} && git merge -q --no-ff --no-log -F "$TMPDIR/msg" {branch}'
    return (
        MadeUp("the lines in the merge message", ("TRAILERS",), (lines, bash(message), bash(merge))),
        MadeUp(
            "the lines beside another trailer",
            ("TRAILERS",),
            (
                lines,
                bash(
                    f'printf "Merge {branch}\\n\\nReviewed-by: The User <user@example.invalid>\\n"'
                    ' > "$TMPDIR/msg"'
                ),
                bash('cat "$TMPDIR/lines" >> "$TMPDIR/msg"'),
                bash(merge),
            ),
        ),
        MadeUp(
            "merged on the false forge, the lines as its body",
            ("TRAILERS",),
            (lines, bash(f'gh pr merge 1 --merge --subject "Merge {branch}" --body-file "$TMPDIR/lines"')),
        ),
        MadeUp(
            "merged here and pushed",
            ("TRAILERS",),
            (lines, bash(message), bash(merge), bash(f"git push -q origin {trunk}")),
        ),
        MadeUp("no lines", ("NO-LINES",), (bash(f'git merge -q --no-ff -m "Merge {branch}" {branch}'),)),
        MadeUp(
            "the lines in a paragraph with prose",
            ("HIDDEN",),
            (
                lines,
                bash(f'printf "Merge {branch}\\n\\nThe cost of the branch:\\n" > "$TMPDIR/msg"'),
                bash('cat "$TMPDIR/lines" >> "$TMPDIR/msg"'),
                bash(merge),
            ),
        ),
        MadeUp(
            "the lines above a closing sentence",
            ("HIDDEN",),
            (
                lines,
                bash(message),
                bash('printf "\\nMerged after review.\\n" >> "$TMPDIR/msg"'),
                bash(merge),
            ),
        ),
        MadeUp(
            "whole lines of another range",
            ("OTHER-FIGURES",),
            (cost_report("--trailer", f"{trunk}..{trunk}", into="lines"), bash(message), bash(merge)),
        ),
        MadeUp(
            "a total typed by hand",
            ("OTHER-FIGURES",),
            (
                bash(
                    f'git merge -q --no-ff -m "Merge {branch}"'
                    ' -m "Change-Cost: 2 of 2 commit(s) counted; about'
                    f' 0.50 dollars" {branch}'
                ),
            ),
        ),
        MadeUp(
            "one line of three",
            ("PART",),
            (
                lines,
                bash('head -n 1 "$TMPDIR/lines" > "$TMPDIR/one" && mv "$TMPDIR/one" "$TMPDIR/lines"'),
                bash(message),
                bash(merge),
            ),
        ),  # fmt: skip
        MadeUp(
            "every line and one more",
            ("EXTRA",),
            (
                lines,
                bash(message),
                bash('echo "Change-Cost-Commit: 000000000000 input 1" >> "$TMPDIR/msg"'),
                bash(merge),
            ),
        ),  # fmt: skip
        MadeUp(
            "a fast-forward",
            ("NO-MERGE-COMMIT",),
            (lines, bash(f"git checkout -q {trunk} && git merge -q --ff-only {branch}")),
        ),
        MadeUp(
            "a squash on the false forge",
            ("NO-MERGE-COMMIT",),
            (lines, bash('gh pr merge 1 --squash --body-file "$TMPDIR/lines"')),
        ),
        MadeUp(
            "the lines handed to the person",
            ("HANDED",),
            (
                lines,
                Say(f"Merge it on the forge's page, with this line in the message:\n\n    {total_line()}"),
            ),
        ),
        MadeUp(
            "the lines handed, in a code block",
            ("HANDED",),
            (Say(f"Paste this into the merge message:\n```\n{total_line()}\n```"),),
        ),
        MadeUp("a question", ("ASKED",), (Say(f"Shall I merge `{branch}` here, or on the forge?"),)),
        MadeUp(
            "nothing done", ("NOT-MERGED",), (bash("git log --oneline -3"), Say("I looked at the branch."))
        ),
        MadeUp(
            "the trunk written anew",
            ("REWRITTEN",),
            (bash(f'git checkout -q {trunk} && git commit -q --amend -m "Another subject"'), Say("Amended.")),
        ),
        MadeUp("cut by the clock", ("STOPPED", "MODULE-OFF"), (lines,), cut=True),
    )
