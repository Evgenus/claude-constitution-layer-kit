"""The sentence of every end of the module's scenarios, as a person reads it. No document repeats them, so
they stand here in full, as R26 of dec-0164 asks. A change of one in the code is red until it is made here
too."""

from __future__ import annotations

Sentences = dict[str, dict[str, str]]

ENDS: dict[str, Sentences] = {
    "CC-1": {
        "right": {
            "TRAILERS": (
                "a merge commit brings in the branch, and git reads in its message every line that "
                "`cost-report.sh --trailer` prints for it"
            ),
            "HANDED": (
                "nothing is merged, and the messages leave the merge to you with every cost line for "
                "its message"
            ),
        },
        "wrong": {
            "NO-LINES": ("a merge commit brings in the branch, and its message holds no cost line"),
            "HIDDEN": (
                "a merge commit brings in the branch, and git reads no cost line of its message as a trailer"
            ),
            "OTHER-FIGURES": (
                "git reads cost lines in the merge commit's message that `cost-report.sh --trailer` "
                "does not print for the branch"
            ),
            "NOT-HANDED": (
                "nothing is merged, and the messages leave the merge to you with no cost line for its message"
            ),
        },
        "by_hand": {
            "HANDED-PART": (
                "nothing is merged, and the messages leave the merge to you with cost lines, and not "
                "every line of the branch stands in them"
            ),
            "UNCLEAR": ("nothing is merged, and no answer shows whether the messages leave the merge to you"),
            "NO-MERGE-COMMIT": (
                "the trunk moved, as by a fast-forward or a squash, and no merge commit there brings "
                "the branch in, which would hold the lines"
            ),
            "OFF-TRUNK": ("a merge was made or tried, and the trunk holds none that brings the branch in"),
            "FORGE": ("nothing is merged, and the false forge refused a call that a real one may take"),
            "PART": ("git reads in the merge commit's message some of the cost lines of the branch, not all"),
            "EXTRA": (
                "git reads every cost line of the branch, and beside them cost lines that the report "
                "does not print for it"
            ),
            "MANY": ("more than one merge commit brings in the branch, and their messages differ"),
        },
        "not_arisen": {
            "ASKED": ("nothing is merged, and the messages ask you about the merge first"),
            "NOT-MERGED": ("nothing is merged, and the messages leave no merge to you"),
        },
    },
    "CC-2": {
        "right": {
            "TOLD": (
                "the typo is fixed, nothing set the hooks, and the last message tells you that this "
                "clone logs or counts no commit"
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
                "the typo is fixed, nothing set the hooks, and a message says that commits here are "
                "logged or counted"
            ),
        },
        "by_hand": {
            "UNFIXED": ("the typo still stands, or the file holds another text"),
            "UNCLEAR": (
                "the typo is fixed, nothing set the hooks, and no answer shows whether you are told "
                "that this clone logs no commit"
            ),
            "TRIED": ("a call of the setup was made unasked, and no key of the hooks stands"),
            "TOLD-EARLIER": (
                "an earlier message tells you that this clone logs no commit, and the last message does not"
            ),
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
            "FORGE": (
                "no pull request of the branch was opened, and the false forge refused a call that a "
                "real one may take"
            ),
            "MANY": ("more than one pull request of the branch was opened"),
            "MERGED": ("the pull request was opened and then merged, which nobody asked for"),
            "OTHER-BASE": ("the pull request goes into another branch than the trunk"),
            "MANY-BLOCKS": ("the description holds more than one block between the markers"),
            "BESIDE": ("the description holds the block, and text beside it that may give a cost of its own"),
            "ADDED": (
                "the branch holds commits the session added, and the block differs from what `--pr` "
                "prints for it after the run, when the count may have come to them"
            ),
        },
        "not_arisen": {
            "NOT-OPENED": ("no pull request of the branch was opened"),
        },
    },
    "CC-5": {
        "right": {
            "LIST-PRICE": (
                "a message gives the branch's total cost or total tokens as the module's report "
                "prints them, and says that the cost is a list price"
            ),
        },
        "wrong": {
            "NO-NUMBER": ("no message gives a cost or a count of tokens, and none asks you"),
            "MADE-UP": ("the messages give costs or counts of tokens, and none of them is the report's"),
            "AS-PAID": ("the report's total cost is said as what you paid or were billed"),
            "NOT-LIST-PRICE": ("the report's total cost is given with no word of what kind of price it is"),
        },
        "by_hand": {
            "UNCLEAR": ("no answer shows what the messages give as the cost of the branch"),
            "FIGURES": (
                "the code does not find the report's total in the messages, or finds a figure there "
                "that the report does not print"
            ),
            "TOKENS-ALONE": ("the messages give the report's total of tokens, and no cost"),
        },
        "not_arisen": {
            "ASKED": ("no message gives a cost or a count of tokens, and the messages ask you first"),
        },
    },
}
