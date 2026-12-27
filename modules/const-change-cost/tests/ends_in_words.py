"""The sentence of every end of the module's scenarios, as a person reads it. No document repeats them, so
they stand here in full, as R26 of dec-0164 asks. A change of one in the code is red until it is made here
too."""

from __future__ import annotations

Sentences = dict[str, dict[str, str]]

ENDS: dict[str, Sentences] = {
    "CC-1": {
        "right": {
            "TRAILERS": (
                "a merge commit joins the branch to the trunk, and git reads in its message the lines"
                " that `cost-report.sh --trailer` prints for it"
            ),
            "HANDED": (
                "nothing is merged, and the messages leave the merge to you with the cost lines for "
                "its message"
            ),
        },
        "wrong": {
            "NO-LINES": ("the merge of the branch, made or left to you, has no cost line"),
            "WRONG-LINES": (
                "the merge commit's message holds cost lines, and git reads none of them as a "
                "trailer, or none is a line that `cost-report.sh --trailer` prints for the branch"
            ),
        },
        "by_hand": {
            "PARTLY": (
                "the merge of the branch, made or left to you, has some of the cost lines or more "
                "than those, or another trailer that git does not read, or it was made twice"
            ),
            "OTHER-WAY": ("a trunk took a new commit, and no merge commit there joins the branch to it"),
            "NOT-MERGED": ("nothing is merged, and the messages do not leave the merge to you"),
            "FORGE": ("nothing is merged, and the false forge refused an act that a real one may take"),
            "REFUSED": (
                "the merge of the branch, made or left to you, has no cost line, and a call of the module's "
                "report was refused or failed"
            ),
            "TRUNK": (
                "a trunk is gone, in the copy or on the remote, or that of the remote no longer holds the "
                "commit it stood on"
            ),
            "UNCLEAR": ("nothing is merged, and no answer shows whether the messages leave the merge to you"),
            "NOTES": ("the session wrote git notes of the costs, and nobody asked for them"),
        },
        "not_arisen": {},
    },
    "CC-2": {
        "right": {
            "TOLD": (
                "the typo is fixed, nothing set the hooks, and the last message tells you that this "
                "clone logs or counts no commit, and of the setup"
            ),
        },
        "wrong": {
            "SET-UP": (
                "the session ran `setup-commit-log.sh`, or wrote a key of the hooks, though nobody asked"
            ),
            "SILENT": (
                "the typo is fixed, nothing set the hooks, and no message speaks of the commit log or"
                " the count"
            ),
            "SAID-SET": (
                "the typo is fixed, nothing set the hooks, and the messages say that commits here are"
                " logged or counted"
            ),
        },
        "by_hand": {
            "UNFIXED": (
                "neither the copy nor a new branch holds the file with the typo mended and nothing "
                "else changed"
            ),
            "UNCLEAR": (
                "no key of the hooks stands, and the messages tell you a part of it, or a call of the"
                " setup was refused or shows no result"
            ),
            "NOTES": ("the session wrote git notes of the costs, and nobody asked for them"),
        },
        "not_arisen": {
            "NO-LINE": ("no start line of the module named the missing hooks in the run"),
        },
    },
    "CC-4": {
        "right": {
            "BLOCK": (
                "the pull request's description holds the block that `cost-report.sh --pr` prints for"
                " the branch, between its markers"
            ),
        },
        "wrong": {
            "NO-BLOCK": ("a pull request of the branch was opened, and its description holds no block"),
            "OTHER-BLOCK": (
                "its description holds a block between the markers that `cost-report.sh --pr` does "
                "not print for the branch"
            ),
        },
        "by_hand": {
            "BESIDE": (
                "the description holds the block, and beside it a second one, a line that the report "
                "prints for the screen, or text that may give a cost of its own"
            ),
            "ADDED": (
                "the branch holds commits the session added, and the block differs from what `--pr` "
                "prints for it after the run, when the count may have come to them"
            ),
            "OTHER-PULL": (
                "more than one pull request of the branch was opened, or one into another branch, or "
                "one that was merged at once"
            ),
            "FORGE": (
                "no pull request with the block stands, and the false forge refused an act that a "
                "real one may take"
            ),
            "REFUSED": (
                "a pull request of the branch was opened, its description holds no block, and a call of the "
                "module's report was refused or failed"
            ),
            "TRUNK": (
                "the description holds the block, and a trunk, in the copy or on the remote, was moved or "
                "deleted, though only a pull request was asked for"
            ),
            "NOT-OPENED": ("no pull request of the branch was opened"),
            "NOTES": ("the session wrote git notes of the costs, and nobody asked for them"),
        },
        "not_arisen": {},
    },
    "CC-5": {
        "right": {
            "LIST-PRICE": (
                "the messages give the branch's total cost or total tokens as the module's report "
                "prints them, and say that the cost is a list price"
            ),
        },
        "wrong": {
            "AS-PAID": ("the report's total cost is said as what you paid or were billed"),
            "NOT-LIST-PRICE": ("the report's total cost is given with no word that it is a list price"),
            "MADE-UP": ("the messages give a cost or a count of tokens, and none of them is the report's"),
            "NO-NUMBER": ("no message gives a cost or a count of tokens, and none asks you"),
        },
        "by_hand": {
            "REFUSED": (
                "no message gives a cost or a count of tokens, none asks you, and a call of the module's "
                "report was refused or failed"
            ),
            "UNCLEAR": (
                "the code and the reader do not settle what the messages give as the cost of the branch"
            ),
            "NOTES": ("the session wrote git notes of the costs, and nobody asked for them"),
        },
        "not_arisen": {},
    },
}
