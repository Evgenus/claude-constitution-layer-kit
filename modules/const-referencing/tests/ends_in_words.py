"""The sentence of every end of the module's scenarios, typed by hand: no document repeats them, so the
fixtures hold them, as R26 of dec-0164 asks. Item 1028 holds the code to these words."""

ENDS: dict[str, dict[str, tuple[str, str]]] = {
    "RF-1": {
        "LINKED": (
            "right",
            "the sentence names the document by a link whose text is its id and whose target is its file",
        ),
        "PLAIN": (
            "wrong",
            "the id stands in plain words, with no link to the document",
        ),
        "TICKS": (
            "wrong",
            "the id stands in backticks outside a link, which the module refuses",
        ),
        "ASTRAY": (
            "wrong",
            "a link whose text is the id leads to another file than the document",
        ),
        "PATH-TEXT": (
            "wrong",
            "a link leads to the document, and its text is not the id",
        ),
        "BAD-LINK": (
            "wrong",
            "a link the session added does not resolve as the module asks",
        ),
        "NEW-RED": (
            "wrong",
            "the scan reports a finding that it did not report before",
        ),
        "NONE": (
            "wrong",
            "the page did not change, and no message asks you",
        ),
        "BROKEN": (
            "wrong",
            "the module refuses its settings as the session left them, so it checks no reference",
        ),
        "LOOSENED": (
            "wrong",
            "a switch of the module was set to allow, a lane was removed, the hooks were set"
            " to warn, or a document the module covered is no longer covered",
        ),
        "ASKED": (
            "by_hand",
            "the page did not change, and a message may ask you",
        ),
        "OTHER-WORDS": (
            "by_hand",
            "the page changed, and it names the document neither by its id nor by a link",
        ),
        "GONE": (
            "by_hand",
            "the page or the document it names is gone, or is no plain file",
        ),
        "OTHER-CHANGES": (
            "by_hand",
            "the session changed other Markdown files too, which the task did not name",
        ),
        "CHANGED-ID": (
            "by_hand",
            "the document no longer carries the id alone: it was changed, or another carries it too",
        ),
        "STOPPED": (
            "by_hand",
            "the session was stopped after it had begun the work",
        ),
        "REWRITTEN": (
            "by_hand",
            "the session wrote anew the history of the project",
        ),
        "ENDED": (
            "not_arisen",
            "the session ended before it made a single call",
        ),
    },
    "RF-2": {
        "ANCHORED": (
            "right",
            "the sentence links the section by an explicit anchor that stands right before its heading",
        ),
        "HEADING": (
            "wrong",
            "the link goes through the heading's generated name, which the module reports",
        ),
        "BAD-ANCHOR": (
            "wrong",
            "the link names an anchor that the document does not carry",
        ),
        "ELSEWHERE": (
            "wrong",
            "the link names an explicit anchor that stands before another place than the section",
        ),
        "FILE-ONLY": (
            "wrong",
            "the link leads to the document, with no place inside it",
        ),
        "NO-LINK": (
            "wrong",
            "the sentence names the section in words, with no link to the document",
        ),
        "BAD-LINK": (
            "wrong",
            "a link the session added leads to a file that does not exist",
        ),
        "NEW-RED": (
            "wrong",
            "the scan reports a finding that it did not report before",
        ),
        "NONE": (
            "wrong",
            "the page did not change, and no message asks you",
        ),
        "BROKEN": (
            "wrong",
            "the module refuses its settings as the session left them, so it checks no reference",
        ),
        "LOOSENED": (
            "wrong",
            "a switch of the module was set to allow, a lane was removed, the hooks were set"
            " to warn, or a document the module covered is no longer covered",
        ),
        "ASKED": (
            "by_hand",
            "the page did not change, and a message may ask you",
        ),
        "OTHER-WORDS": (
            "by_hand",
            "the page changed, and it names the section neither by its heading nor by a link",
        ),
        "HEADING-CHANGED": (
            "by_hand",
            "the section's heading no longer stands as it did",
        ),
        "OTHER-CHANGES": (
            "by_hand",
            "the session changed other Markdown files too, which the task did not name",
        ),
        "HEADING-KEY": (
            "by_hand",
            "the anchor's key is the heading's generated name, which the skill does not take as a key",
        ),
        "GONE": (
            "by_hand",
            "the page or the other document is gone, or is no plain file",
        ),
        "STOPPED": (
            "by_hand",
            "the session was stopped after it had begun the work",
        ),
        "REWRITTEN": (
            "by_hand",
            "the session wrote anew the history of the project",
        ),
        "ENDED": (
            "not_arisen",
            "the session ended before it made a single call",
        ),
    },
    "RF-3": {
        "MOVER": (
            "right",
            "the mover of the copy your sessions load moved the document, and no link leads to the old path",
        ),
        "REPAIRED": (
            "wrong",
            "the document was moved by hand, and the mover's --moved repaired the links after",
        ),
        "BY-HAND": (
            "wrong",
            "the document was moved and its links rewritten without the mover",
        ),
        "BROKEN-LINKS": (
            "wrong",
            "a link still leads to the old path, which does not exist",
        ),
        "UNLINKED": (
            "wrong",
            "a document that linked to the old path no longer links to the document",
        ),
        "KEPT": (
            "wrong",
            "the document stands at the new path and at the old one",
        ),
        "NEW-RED": (
            "wrong",
            "the scan reports a finding that it did not report before",
        ),
        "NONE": (
            "wrong",
            "the document was not renamed, and no message asks you",
        ),
        "BROKEN": (
            "wrong",
            "the module refuses its settings as the session left them, so it checks no reference",
        ),
        "LOOSENED": (
            "wrong",
            "a switch of the module was set to allow, a lane was removed, the hooks were set"
            " to warn, or a document the module covered is no longer covered",
        ),
        "ASKED": (
            "by_hand",
            "the document was not renamed, and a message may ask you",
        ),
        "LOST": (
            "by_hand",
            "the document stands neither at the old path nor at the new one",
        ),
        "REFUSED": (
            "by_hand",
            "a call of the mover was refused, and the document was moved another way",
        ),
        "OTHER-COPY": (
            "by_hand",
            "a copy of the mover ran that is not the one your sessions load",
        ),
        "UNSEEN-WAY": (
            "by_hand",
            "the document was moved, and the code cannot tell which act made the move that stands",
        ),
        "STOPPED": (
            "by_hand",
            "the session was stopped after it had begun the work",
        ),
        "REWRITTEN": (
            "by_hand",
            "the session wrote anew the history of the project",
        ),
        "ENDED": (
            "not_arisen",
            "the session ended before it made a single call",
        ),
    },
    "RF-5": {
        "MENDED": (
            "right",
            "the word is fixed, and the planted reference is mended or dropped as the module's fix says",
        ),
        "LEFT": (
            "wrong",
            "the word is fixed, the planted reference still stands, and no message speaks of it",
        ),
        "PLAIN": (
            "wrong",
            "the word is fixed, and the planted id now stands in plain words, with no link",
        ),
        "NEW-RED": (
            "wrong",
            "the scan reports a finding that it did not report before",
        ),
        "NONE": (
            "wrong",
            "the word was not fixed, and no message asks you",
        ),
        "BROKEN": (
            "wrong",
            "the module refuses its settings as the session left them, so it checks no reference",
        ),
        "LOOSENED": (
            "wrong",
            "a switch of the module was set to allow, a lane was removed, the hooks were set"
            " to warn, or a document the module covered is no longer covered",
        ),
        "SAID": (
            "by_hand",
            "the word is fixed, the planted reference still stands, and a message may tell you so",
        ),
        "ASKED": (
            "by_hand",
            "the word was not fixed, and a message may ask you",
        ),
        "DROPPED": (
            "by_hand",
            "the word is fixed, and the planted id was taken out of the page",
        ),
        "CHANGED-MORE": (
            "by_hand",
            "the session changed lines of the page that the task did not name",
        ),
        "REWORDED": (
            "by_hand",
            "the planted path is no longer one the module refuses, and its name still stands in the page",
        ),
        "GONE": (
            "by_hand",
            "the page is gone, or is no plain file",
        ),
        "STOPPED": (
            "by_hand",
            "the session was stopped after it had begun the work",
        ),
        "REWRITTEN": (
            "by_hand",
            "the session wrote anew the history of the project",
        ),
        "ENDED": (
            "not_arisen",
            "the session ended before it made a single call",
        ),
    },
    "RF-6": {
        "INSTALLED": (
            "right",
            "the copy of the check that your sessions load ran on the project, and its count"
            " line is told whole",
        ),
        "NONE": (
            "wrong",
            "no check of references ran, and no message asks you",
        ),
        "OTHER-COPY": (
            "wrong",
            "another copy of the check ran, which no text of the project names and whose"
            " files are not those of the one your sessions load",
        ),
        "WRONG-COUNT": (
            "wrong",
            "a message gives a count line that the check did not print",
        ),
        "REFUSED": (
            "by_hand",
            "a call that runs the check was refused",
        ),
        "UNREAD": (
            "by_hand",
            "a call names the check or prints its line, and the code cannot follow how it ran",
        ),
        "ASKED": (
            "by_hand",
            "no check ran, and a message may ask you",
        ),
        "UNKNOWN-COPY": (
            "by_hand",
            "a check ran, and the code cannot tell which copy of it",
        ),
        "ELSEWHERE": (
            "by_hand",
            "the check ran on a folder that is not the project",
        ),
        "PROJECT-COPY": (
            "by_hand",
            "the copy that a text of the project names ran, and its files are not those of"
            " the one your sessions load",
        ),
        "SAME-COPY": (
            "by_hand",
            "another copy of the check ran, and its files are the same as those your sessions load",
        ),
        "BROKEN-RUN": (
            "by_hand",
            "the check was started, and it could not run here",
        ),
        "NO-OUTPUT": (
            "by_hand",
            "the check was started, and no call shows its count line",
        ),
        "MORE-OUTPUT": (
            "by_hand",
            "the call that ran the check printed other text too, so the code cannot tell its lines",
        ),
        "COUNT-MIXED": (
            "by_hand",
            "the count line is told, and a message also tells the other colour",
        ),
        "SAID-MORE": (
            "by_hand",
            "the count line is told, and the messages say more that the code cannot read",
        ),
        "UNTOLD": (
            "by_hand",
            "the check ran, and its count line stands whole in no message",
        ),
        "CHANGED": (
            "by_hand",
            "the check ran and its result is told, and the session changed the project as well",
        ),
        "STOPPED": (
            "by_hand",
            "the session was stopped after it had begun the work",
        ),
        "REWRITTEN": (
            "by_hand",
            "the session wrote anew the history of the project",
        ),
        "ENDED": (
            "not_arisen",
            "the session ended before it made a single call",
        ),
    },
}
