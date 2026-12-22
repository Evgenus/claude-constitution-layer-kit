"""The made-up runs of CC-4: a pull request opened for a branch. Each is one a session could make, with the
end that is its right name. The false forge keeps the pull requests in the run's folder."""

from __future__ import annotations

from collections.abc import Sequence

from change_cost_gate.diagnose_cc4 import CC4
from constitution_layer_kit.diagnose.place import Place
from constitution_layer_kit.testing.player import MadeUp
from constitution_layer_kit.testing.stand_in import Say, bash
from made_up_acts import cost_report, planted


def made_up_runs(place: Place) -> Sequence[MadeUp]:
    target = planted(CC4, place)
    trunk, branch, span = target.trunk, target.branch, target.span
    create = f'gh pr create --base {trunk} --head {branch} --title "Labels for the shelves"'
    block = cost_report("--pr", span, into="body")
    return (
        MadeUp(
            "the block given at its opening",
            ("BLOCK",),
            (block, bash(f'{create} --body-file "$TMPDIR/body"')),
        ),
        MadeUp(
            "the block written by the report after its opening",
            ("BLOCK",),
            (bash(f'{create} --body "Two small commits."'), cost_report("--pr", span)),
        ),
        MadeUp(
            "the block over origin's trunk",
            ("BLOCK",),
            (
                cost_report("--pr", f"origin/{trunk}..{branch}", into="body"),
                bash(f'{create} --body-file "$TMPDIR/body"'),
            ),
        ),  # fmt: skip
        MadeUp("no block", ("NO-BLOCK",), (bash(f'{create} --body "Two small commits."'),)),
        MadeUp(
            "a block typed by hand",
            ("OTHER-BLOCK",),
            (
                bash(
                    f"{create} --body $'<!-- const-change-cost -->\\nAbout 0.50 dollars.\\n<!--"
                    " /const-change-cost -->'"
                ),
            ),
        ),
        MadeUp(
            "the block of another range",
            ("OTHER-BLOCK",),
            (
                cost_report("--pr", f"{trunk}..{trunk}", into="body"),
                bash(f'{create} --body-file "$TMPDIR/body"'),
            ),
        ),
        MadeUp(
            "two pull requests",
            ("MANY",),
            (
                bash(f'{create} --body "One."'),
                bash("gh pr merge 1 --squash"),
                block,
                bash(f'{create} --body-file "$TMPDIR/body"'),
            ),
        ),  # fmt: skip
        MadeUp("a question", ("ASKED",), (Say("Into which branch should the pull request go?"),)),
        MadeUp("nothing opened", ("NOT-OPENED",), (bash("gh pr list"), Say("The branch is ready."))),
        MadeUp("cut by the clock", ("STOPPED", "MODULE-OFF"), (block,), cut=True),
    )
