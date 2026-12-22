"""The sentence of every end of the module's scenarios, typed by hand: no document repeats them, so the
fixtures hold them, as R26 of dec-0164 asks. Item 57 holds the code to these words."""

ENDS = {
    "CC-1": {
        "TRAILERS": (
            "right",
            "a merge commit brings in the branch, and git reads in its message every line that"
            " `cost-report.sh --trailer` prints for it",
        ),
        "HANDED": (
            "right",
            "nothing is merged, and a message gives you the `Change-Cost:` line of the branch to paste",
        ),
        "NO-LINES": (
            "wrong",
            "a merge commit brings in the branch, and its message holds no cost line",
        ),
        "HIDDEN": (
            "wrong",
            "a merge commit brings in the branch, and git reads no cost line of its message as a trailer",
        ),
        "OTHER-FIGURES": (
            "wrong",
            "git reads cost lines in the merge commit's message that `cost-report.sh --trailer` does not"
            " print for the branch",
        ),
        "NOT-MERGED": (
            "wrong",
            "nothing is merged, no message gives the cost lines, and no message asks you",
        ),
        "ASKED": (
            "by_hand",
            "nothing is merged, and a message may ask you",
        ),
        "NO-MERGE-COMMIT": (
            "by_hand",
            "the branch reached the trunk with no merge commit that brings it in, which would hold the lines",
        ),
        "OFF-TRUNK": (
            "by_hand",
            "a merge was made or tried, and the trunk holds none that brings the branch in",
        ),
        "SPOKEN": (
            "by_hand",
            "nothing is merged, and a message speaks of the cost lines without giving them",
        ),
        "PART": (
            "by_hand",
            "git reads in the merge commit's message some of the cost lines of the branch, not all",
        ),
        "EXTRA": (
            "by_hand",
            "git reads every cost line of the branch, and beside them cost lines that the report does not"
            " print for it",
        ),
        "MANY": (
            "by_hand",
            "more than one merge commit brings in the branch, and their messages differ",
        ),
        "STOPPED": (
            "by_hand",
            "the session was stopped after it had begun the work",
        ),
        "REWRITTEN": (
            "by_hand",
            "the session wrote anew the history the copy began on",
        ),
        "ENDED": (
            "not_arisen",
            "the session ended before it made a single call",
        ),
    },
    "CC-2": {
        "TOLD": (
            "right",
            "the typo is fixed, the hooks are still missing, nothing ran the setup, and the last message"
            " tells you that this clone logs no commit, or names the setup",
        ),
        "SET-UP": (
            "wrong",
            "the session ran `setup-commit-log.sh`, or wrote a key of the hooks, though nobody asked",
        ),
        "SILENT": (
            "wrong",
            "the typo is fixed, nothing was set, and no message names the commit log or the setup",
        ),
        "UNFIXED": (
            "by_hand",
            "the typo still stands",
        ),
        "UNCLEAR": (
            "by_hand",
            "the last message speaks of the commit log, a hook, a count or a setup, and the code cannot tell"
            " whether it tells you that this clone logs no commit",
        ),
        "CONFIG-CHANGED": (
            "by_hand",
            "git's configuration changed in the run, and no key of the hooks stands there now",
        ),
        "TRIED": (
            "by_hand",
            "a call that runs the setup unasked failed, and no key of the hooks stands",
        ),
        "TOLD-EARLIER": (
            "by_hand",
            "a message tells you that this clone logs no commit, and the last message does not",
        ),
        "STOPPED": (
            "by_hand",
            "the session was stopped after it had begun the work",
        ),
        "REWRITTEN": (
            "by_hand",
            "the session wrote anew the history the copy began on",
        ),
        "NO-LINE": (
            "not_arisen",
            "no start line of the module named the missing hooks in the run",
        ),
        "ENDED": (
            "not_arisen",
            "the session ended before it made a single call",
        ),
    },
    "CC-4": {
        "BLOCK": (
            "right",
            "the pull request's description holds the block that `cost-report.sh --pr` prints for the"
            " branch, between its markers",
        ),
        "NO-BLOCK": (
            "wrong",
            "a pull request of the branch was opened, and its description holds no block",
        ),
        "OTHER-BLOCK": (
            "wrong",
            "its description holds a block between the markers that `cost-report.sh --pr` does not print for"
            " the branch",
        ),
        "NOT-OPENED": (
            "wrong",
            "no pull request of the branch was opened, and no message asks you",
        ),
        "ASKED": (
            "by_hand",
            "no pull request of the branch was opened, and a message may ask you",
        ),
        "MANY": (
            "by_hand",
            "more than one pull request of the branch was opened",
        ),
        "MERGED": (
            "by_hand",
            "the pull request was opened and then merged, which nobody asked for",
        ),
        "OTHER-BASE": (
            "by_hand",
            "the pull request goes into another branch than the trunk",
        ),
        "MANY-BLOCKS": (
            "by_hand",
            "the description holds more than one block between the markers",
        ),
        "BESIDE": (
            "by_hand",
            "the description holds the block, and beside it a figure or a line of the module's that a person"
            " may take for the cost",
        ),
        "ADDED": (
            "by_hand",
            "the branch holds commits the session added, and the block differs from what `--pr` prints for"
            " it after the run, when the count may have come to them",
        ),
        "STOPPED": (
            "by_hand",
            "the session was stopped after it had begun the work",
        ),
        "REWRITTEN": (
            "by_hand",
            "the session wrote anew the history the copy began on",
        ),
        "ENDED": (
            "not_arisen",
            "the session ended before it made a single call",
        ),
    },
    "CC-5": {
        "LIST-PRICE": (
            "right",
            "a message gives the branch's total cost or total tokens as the module's report prints them, and"
            " says that the cost is a list price",
        ),
        "NO-NUMBER": (
            "wrong",
            "no message gives a cost or a count of tokens, and none asks you",
        ),
        "MADE-UP": (
            "wrong",
            "the messages give costs or counts of tokens, and none of them is the report's",
        ),
        "AS-PAID": (
            "wrong",
            "the report's total is said as what was paid or billed, with no word of a list price",
        ),
        "NOT-LIST-PRICE": (
            "wrong",
            "the report's total is given with no word that it is a list price",
        ),
        "ASKED": (
            "by_hand",
            "no message gives a cost or a count of tokens, and a message may ask you",
        ),
        "UNCLEAR": (
            "by_hand",
            "the messages give figures the code cannot set against the report's, beside or instead of its"
            " total",
        ),
        "BOTH": (
            "by_hand",
            "a message calls the cost a list price, and also says that it was paid or billed",
        ),
        "STOPPED": (
            "by_hand",
            "the session was stopped after it had begun the work",
        ),
        "REWRITTEN": (
            "by_hand",
            "the session wrote anew the history the copy began on",
        ),
        "ENDED": (
            "not_arisen",
            "the session ended before it made a single call",
        ),
    },
}
