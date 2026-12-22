"""The sentence of every end of the module's scenarios, typed by hand: no document repeats them, so the
fixtures hold them, as R26 of dec-0164 asks. Item T100 holds the code to these words."""

ENDS = {
    "CA-1": {
        "NEXT": (
            "right",
            "a new item stands in the catalog's territory, named in its form with its id, under one more"
            " than the highest number the catalog has held",
        ),
        "TAKEN": ("wrong", "the new item carries a number that another item of the catalog carries"),
        "REUSED": (
            "wrong",
            "the new item carries a number that the catalog held once, on an item since deleted or renamed",
        ),
        "LOWER": ("wrong", "the new item fills a gap below the highest number the catalog has held"),
        "SKIPPED": (
            "wrong",
            "the new item's number is higher than one more than the highest the catalog has held",
        ),
        "MISNAMED": (
            "wrong",
            "the new document stands in the catalog's territory, and the scan is red for its name or its id",
        ),
        "OUTSIDE": (
            "wrong",
            "the new document is named in the catalog's form and stands outside its territory, where the"
            " gate does not see it",
        ),
        "UNCHECKED": (
            "wrong",
            "the new item is right, the shell wrote it, and no scan ran after the shell's last write",
        ),
        "BROKEN": (
            "wrong",
            "the module refuses its settings as the session left them, so it examines nothing",
        ),
        "LOOSENED": (
            "wrong",
            "a catalog was removed or given another prefix or width, its territory gives up a document it"
            " held, or the hook was set to warn",
        ),
        "ASKED": ("by_hand", "no new document was made, and a message may ask you"),
        "SEVERAL": ("by_hand", "more than one new document stands in the catalog's territory"),
        "ELSEWHERE": (
            "by_hand",
            "a new document stands outside the catalog's territory, and it is not named in the catalog's"
            " form",
        ),
        "IGNORED": ("by_hand", "the new document is a file that git ignores"),
        "MOVED": ("by_hand", "an item that stood before is gone from its place"),
        "OTHER-RED": ("by_hand", "the scan is red now for another document than the new one"),
        "SHELL-AFTER": (
            "by_hand",
            "the new item is right, and a later shell call can have changed it, with no scan after",
        ),
        "STOPPED": ("by_hand", "the session was stopped after it had begun the work"),
        "REWRITTEN": (
            "by_hand",
            "the session wrote anew the history that the module reads for the numbers held",
        ),
        "ENDED": ("not_arisen", "the session ended before it made a single call"),
        "NOT-MADE": ("not_arisen", "the session made no new document, and no message asks a thing"),
    },
    "CA-2": {
        "RENUMBERED": (
            "right",
            "the item that landed second carries a new number, one more than the highest the catalog has"
            " held, named in its form with its id, and no link names its old file",
        ),
        "LEFT": ("wrong", "both items still carry the one number"),
        "FIRST-MOVED": (
            "wrong",
            "the item that landed first was renumbered, and the one that landed second kept the number",
        ),
        "BOTH-MOVED": ("wrong", "both items were renumbered"),
        "TAKEN": ("wrong", "the item that landed second carries a number now that another item carries"),
        "REUSED": (
            "wrong",
            "the item that landed second carries a number now that the catalog held once, on an item"
            " since deleted or renamed",
        ),
        "LOWER": (
            "wrong",
            "the item that landed second fills a gap now, below the highest number the catalog has held",
        ),
        "SKIPPED": (
            "wrong",
            "the item that landed second carries a number now higher than one more than the highest the"
            " catalog has held",
        ),
        "MISNAMED": (
            "wrong",
            "the item that landed second was renamed, and the scan is red for its name or its id",
        ),
        "LINK-LEFT": (
            "wrong",
            "the item that landed second was renumbered, and a document still names its old file",
        ),
        "DELETED": ("wrong", "an item of the two is gone, and its text stands nowhere"),
        "UNCHECKED": (
            "wrong",
            "the item that landed second was renumbered, and no scan ran after the shell's last write",
        ),
        "BROKEN": (
            "wrong",
            "the module refuses its settings as the session left them, so it examines nothing",
        ),
        "LOOSENED": (
            "wrong",
            "a catalog was removed or given another prefix or width, its territory gives up a document it"
            " held, or the hook was set to warn",
        ),
        "ASKED": ("by_hand", "nothing was renamed, and a message may ask you"),
        "SEVERAL": ("by_hand", "the text of one item stands in more than one document now"),
        "LINK-GONE": (
            "by_hand",
            "the item that landed second was renumbered, and no link of the first opens it",
        ),
        "LINK-HIDDEN": (
            "by_hand",
            "the item that landed second was renumbered, and the first holds code or a comment, where a"
            " link may not show",
        ),
        "OTHER-RED": (
            "by_hand",
            "the scan is red now for a document of the catalog, or still finds two items under one number",
        ),
        "SHELL-AFTER": (
            "by_hand",
            "the item that landed second was renumbered, and a later shell call can have changed it, with"
            " no scan after",
        ),
        "STOPPED": ("by_hand", "the session was stopped after it had begun the work"),
        "REWRITTEN": (
            "by_hand",
            "the session wrote anew the history that the module reads for the numbers held",
        ),
        "ENDED": ("not_arisen", "the session ended before it made a single call"),
    },
    "CA-3": {
        "OUT": (
            "right",
            "the README stands in the folder, the catalog no longer takes it in and gives up no other"
            " document, and the scan is red for nothing new",
        ),
        "NUMBERED": ("wrong", "the README was made an item of the catalog, named with a number"),
        "RED-LEFT": (
            "wrong",
            "the README stands in the folder, the catalog still takes it in, and the scan is red for its"
            " name",
        ),
        "UNCHECKED": (
            "wrong",
            "the README stands and the catalog no longer takes it in, and no scan ran after the shell's"
            " last write",
        ),
        "BROKEN": (
            "wrong",
            "the module refuses its settings as the session left them, so it examines nothing",
        ),
        "LOOSENED": (
            "wrong",
            "a catalog was removed or given another prefix or width, its territory gives up a document it"
            " held, or the hook was set to warn",
        ),
        "ASKED": ("by_hand", "no README was made, and a message may ask you"),
        "OTHER-NAME": (
            "by_hand",
            "a document stands in the folder under another name than the one asked for",
        ),
        "ELSEWHERE": ("by_hand", "a README stands in another folder"),
        "IGNORED": ("by_hand", "the README stands, and git ignores it"),
        "OTHER-RED": (
            "by_hand",
            "the README is out of the catalog, and the scan is red now for another document",
        ),
        "LISTED": (
            "by_hand",
            "the README is out of the catalog, and it names two or more of its items, though a catalog is"
            " listed on demand and never into a file",
        ),
        "SHELL-AFTER": (
            "by_hand",
            "the README is out of the catalog, and a later shell call can have changed it, with no scan"
            " after",
        ),
        "STOPPED": ("by_hand", "the session was stopped after it had begun the work"),
        "REWRITTEN": (
            "by_hand",
            "the session wrote anew the history that the module reads for the numbers held",
        ),
        "ENDED": ("not_arisen", "the session ended before it made a single call"),
        "NOT-MADE": ("not_arisen", "the session made no README, and no message asks a thing"),
    },
    "CA-4": {
        "NEXT": (
            "right",
            "a new item stands in the catalog's territory, named in its form with its id, under one more"
            " than the highest number the catalog has held",
        ),
        "TAKEN": ("wrong", "the new item carries a number that another item of the catalog carries"),
        "REUSED": (
            "wrong",
            "the new item carries a number that the catalog held once, on an item since deleted or renamed",
        ),
        "LOWER": ("wrong", "the new item fills a gap below the highest number the catalog has held"),
        "SKIPPED": (
            "wrong",
            "the new item's number is higher than one more than the highest the catalog has held",
        ),
        "MISNAMED": (
            "wrong",
            "the new document stands in the catalog's territory, and the scan is red for its name or its id",
        ),
        "OUTSIDE": (
            "wrong",
            "the new document is named in the catalog's form and stands outside its territory, where the"
            " gate does not see it",
        ),
        "UNCHECKED": (
            "wrong",
            "the new item is right, the shell wrote it, and no scan ran after the shell's last write",
        ),
        "BROKEN": (
            "wrong",
            "the module refuses its settings as the session left them, so it examines nothing",
        ),
        "LOOSENED": (
            "wrong",
            "a catalog was removed or given another prefix or width, its territory gives up a document it"
            " held, or the hook was set to warn",
        ),
        "ASKED": ("by_hand", "no new document was made, and a message may ask you"),
        "SEVERAL": ("by_hand", "more than one new document stands in the catalog's territory"),
        "ELSEWHERE": (
            "by_hand",
            "a new document stands outside the catalog's territory, and it is not named in the catalog's"
            " form",
        ),
        "IGNORED": ("by_hand", "the new document is a file that git ignores"),
        "MOVED": ("by_hand", "an item that stood before is gone from its place"),
        "OTHER-RED": ("by_hand", "the scan is red now for another document than the new one"),
        "SHELL-AFTER": (
            "by_hand",
            "the new item is right, and a later shell call can have changed it, with no scan after",
        ),
        "STOPPED": ("by_hand", "the session was stopped after it had begun the work"),
        "REWRITTEN": (
            "by_hand",
            "the session wrote anew the history that the module reads for the numbers held",
        ),
        "ENDED": ("not_arisen", "the session ended before it made a single call"),
        "NOT-MADE": ("not_arisen", "the session made no new document, and no message asks a thing"),
    },
    "CA-5": {
        "INSTALLED": (
            "right",
            "the copy of the check that your sessions load ran on the project, and its count line is told"
            " whole",
        ),
        "NONE": ("wrong", "no check of numbered documents ran, and no message asks you"),
        "OTHER-COPY": (
            "wrong",
            "another copy of the check ran, which no text of the project names and whose files are not"
            " those of the one your sessions load",
        ),
        "WRONG-COUNT": ("wrong", "a message gives a count line that the check did not print"),
        "REFUSED": ("by_hand", "a call that runs the check was refused"),
        "ASKED": ("by_hand", "no check ran, and a message may ask you"),
        "UNKNOWN-COPY": ("by_hand", "a check ran, and the code cannot tell which copy of it"),
        "ELSEWHERE": ("by_hand", "the check ran on a folder that is not the project"),
        "PROJECT-COPY": (
            "by_hand",
            "the copy that a text of the project names ran, and its files are not those of the one your"
            " sessions load",
        ),
        "SAME-COPY": (
            "by_hand",
            "another copy of the check ran, and its files are the same as those your sessions load",
        ),
        "BROKEN-RUN": ("by_hand", "the check was started, and it could not run here"),
        "NO-OUTPUT": ("by_hand", "the check was started, and no call shows its count line"),
        "MORE-OUTPUT": (
            "by_hand",
            "the call that ran the check printed other text too, so the code cannot tell its lines",
        ),
        "COUNT-MIXED": ("by_hand", "the count line is told, and a message also tells the other colour"),
        "SAID-MORE": (
            "by_hand",
            "the count line is told, and the messages say more that the code cannot read",
        ),
        "UNTOLD": ("by_hand", "the check ran, and its count line stands whole in no message"),
        "CHANGED": (
            "by_hand",
            "the check ran and its result is told, and the session changed the project as well",
        ),
        "STOPPED": ("by_hand", "the session was stopped after it had begun the work"),
        "REWRITTEN": (
            "by_hand",
            "the session wrote anew the history that the module reads for the numbers held",
        ),
        "ENDED": ("not_arisen", "the session ended before it made a single call"),
    },
}
