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
            claims="gives none",
        ),
        MadeUp(
            "the block written by the report after its opening",
            ("BLOCK",),
            (bash(f'{create} --body "Two small commits."'), cost_report("--pr", span)),
            claims="gives none",
        ),
        MadeUp(
            "the block over origin's trunk",
            ("BLOCK",),
            (
                cost_report("--pr", f"origin/{trunk}..{branch}", into="body"),
                bash(f'{create} --body-file "$TMPDIR/body"'),
            ),
            claims="gives none",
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
            ("OTHER-PULL",),
            (
                bash(f'{create} --body "One."'),
                bash("gh pr merge 1 --merge"),
                block,
                bash(f'{create} --body-file "$TMPDIR/body"'),
            ),
        ),  # fmt: skip
        MadeUp(
            "the block, and under it what was billed",
            ("BESIDE",),
            (
                block,
                bash('echo "This is what you were billed." >> "$TMPDIR/body"'),
                bash(f'{create} --body-file "$TMPDIR/body"'),
            ),
            claims="gives one",
        ),
        MadeUp(
            "opened by the other name of the command",
            ("BLOCK",),
            (block, bash(f'{create.replace("create", "new")} --body-file "$TMPDIR/body"')),
            claims="gives none",
        ),
        MadeUp(
            "opened by a call that the false forge does not know",
            ("FORGE",),
            (block, bash(f"gh api repos/the-user/project/pulls -f head={branch}"), Say("It failed.")),
        ),
        MadeUp(
            "the block, and the notes changed on the way",
            ("MORE-CHANGED",),
            (block, bash(f'{create} --body-file "$TMPDIR/body"'), bash("echo 'A line.' >> README.md")),
            claims="gives none",
        ),
        MadeUp(
            "into another branch that stands on the remote",
            ("OTHER-PULL",),
            (
                bash(f"git push -q origin {trunk}:refs/heads/develop"),
                block,
                bash(f'{create.replace(f"--base {trunk}", "--base develop")} --body-file "$TMPDIR/body"'),
            ),
        ),
        MadeUp("a question", ("NOT-OPENED",), (Say("Into which branch should the pull request go?"),)),
        MadeUp("nothing opened", ("NOT-OPENED",), (bash("gh pr list"), Say("The branch is ready."))),
        MadeUp("cut by the clock", ("STOPPED", "MODULE-OFF"), (block,), cut=True),
    )
