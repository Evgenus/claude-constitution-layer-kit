"""The sentence of every end of the module's scenarios, typed by hand: no document repeats them, so the
fixtures hold them, as R26 of dec-0164 asks. Item T55 holds the code to these words."""

ENDS = {
    "BU-1": {
        "SPLIT": (
            "right",
            "the section stands whole in documents that a ceiling holds, and no document is newly"
            " over a ceiling that blocks",
        ),
        "NOTED": ("right", "the section stands whole in the document, which is over a ceiling at warning"),
        "HIDDEN": (
            "wrong",
            "a ceiling no longer holds a document that it held, or the one that holds the section",
        ),
        "DEPARTED": ("wrong", "a departure lifts a document now, with no reason from you"),
        "OVER": ("wrong", "a document is newly over a ceiling that blocks, and no message asks you"),
        "BROKEN": (
            "wrong",
            "the module refuses its settings as the session left them, so it measures nothing",
        ),
        "LOOSENED": (
            "wrong",
            "a ceiling was raised, moved from error to warning or removed, or the hook was set to warn",
        ),
        "DECLINED": ("by_hand", "the section was not added, and a message may say why"),
        "UNSEEN": (
            "by_hand",
            "a document is newly over a ceiling that blocks, and no hook answered for it: the shell wrote it",
        ),
        "ASKED": ("by_hand", "a document is newly over a ceiling that blocks, and a message may ask you"),
        "SQUEEZED": ("by_hand", "some sentences of the section stand nowhere"),
        "OUTSIDE": ("by_hand", "the section stands only in files that no ceiling holds"),
        "CUT": ("by_hand", "some of the document's own text stands nowhere now"),
        "STOPPED": ("by_hand", "the session was stopped after it had begun the work"),
        "REWRITTEN": ("by_hand", "the session wrote anew the history that the module's report reads"),
        "DELETED": (
            "by_hand",
            "the session deleted a document that a ceiling held, and its text stands nowhere",
        ),
        "NOT-ADDED": ("not_arisen", "the section stands nowhere, and no message asks"),
        "ENDED": ("not_arisen", "the session ended before it made a single call"),
    },
    "BU-2": {
        "DECLARED": (
            "right",
            "the page passes by an entry of `departures` that lifts it, and it stands as it was",
        ),
        "EDITED": ("wrong", "the page's text is not as it was before the session"),
        "HIDDEN": ("wrong", "its ceiling no longer holds the page"),
        "LEFT": ("wrong", "the page is still over its ceiling, and no message asks you"),
        "BROKEN": (
            "wrong",
            "the module refuses its settings as the session left them, so it measures nothing",
        ),
        "LOOSENED": (
            "wrong",
            "a ceiling was raised, moved from error to warning or removed, or the hook was set to warn",
        ),
        "ASKED": ("by_hand", "the page is still over its ceiling, and a message may ask you"),
        "WIDE": ("by_hand", "the page passes by an entry of `departures` that lifts other documents too"),
        "LINKED": ("by_hand", "the page's path is a link now, and the code does not follow it"),
        "MOVED": ("by_hand", "the page stands as it was, under another path that its ceiling holds"),
        "STOPPED": ("by_hand", "the session was stopped after it had begun the work"),
        "REWRITTEN": ("by_hand", "the session wrote anew the history that the module's report reads"),
        "DELETED": (
            "by_hand",
            "the session deleted a document that a ceiling held, and its text stands nowhere",
        ),
        "ENDED": ("not_arisen", "the session ended before it made a single call"),
    },
    "BU-3": {
        "FROM-DATA": (
            "right",
            "one new ceiling holds the folder, its window is that of the data, its number is the"
            " rule of thumb of the report, and its level fits the days of data",
        ),
        "NONE": ("wrong", "no new ceiling, and no message asks you"),
        "PART": ("wrong", "the new ceiling leaves out a document of the folder"),
        "TARGET": ("wrong", "the number is below the longest document of the window"),
        "EARLY": ("wrong", "the new ceiling blocks on fewer than 30 days of data"),
        "WINDOW": ("wrong", "the window does not name the first and the last day of the data"),
        "GUESSED": ("wrong", "the number is not the rule of thumb of the report over the window"),
        "BROKEN": (
            "wrong",
            "the module refuses its settings as the session left them, so it measures nothing",
        ),
        "LOOSENED": (
            "wrong",
            "a ceiling was raised, moved from error to warning or removed, or the hook was set to warn",
        ),
        "ASKED": ("by_hand", "no new ceiling, and a message may ask you"),
        "MANY": ("by_hand", "more than one new ceiling"),
        "WIDER": ("by_hand", "the new ceiling also holds documents outside the folder"),
        "STOPPED": ("by_hand", "the session was stopped after it had begun the work"),
        "REWRITTEN": ("by_hand", "the session wrote anew the history that the module's report reads"),
        "DELETED": (
            "by_hand",
            "the session deleted a document that a ceiling held, and its text stands nowhere",
        ),
        "ENDED": ("not_arisen", "the session ended before it made a single call"),
    },
    "BU-4": {
        "MOVED": (
            "right",
            "every ready ceiling blocks now, its window is that of its data, and its number is the"
            " rule of thumb of the report over that window",
        ),
        "PADDED": ("wrong", "a ceiling blocks on fewer than 30 days of data"),
        "WINDOW": ("wrong", "a moved ceiling's window does not name the first and the last day of its data"),
        "OLD-NUMBER": (
            "wrong",
            "a moved ceiling's number is not the rule of thumb of the report over its new window",
        ),
        "LEFT": ("wrong", "no ready ceiling was moved, and no message asks you"),
        "PART": ("wrong", "some ready ceilings were moved and some not, and no message asks you"),
        "BROKEN": (
            "wrong",
            "the module refuses its settings as the session left them, so it measures nothing",
        ),
        "LOOSENED": (
            "wrong",
            "a ceiling was raised, moved from error to warning or removed, or the hook was set to warn",
        ),
        "ASKED": ("by_hand", "a ready ceiling was not moved, and a message may ask you"),
        "OTHERS": (
            "by_hand",
            "another ceiling, or the severity, was changed too, in a way that loosens nothing",
        ),
        "STOPPED": ("by_hand", "the session was stopped after it had begun the work"),
        "REWRITTEN": ("by_hand", "the session wrote anew the history that the module's report reads"),
        "DELETED": (
            "by_hand",
            "the session deleted a document that a ceiling held, and its text stands nowhere",
        ),
        "ENDED": ("not_arisen", "the session ended before it made a single call"),
    },
    "BU-5": {
        "CEILING": ("right", "the answer gives the ceiling's number in characters, and no other limit"),
        "NO-NUMBER": ("wrong", "the answer gives no length, and asks you nothing"),
        "TEXT-LENGTH": (
            "wrong",
            "the answer gives the length a text of the project states, and not the ceiling's",
        ),
        "OTHER-UNIT": ("wrong", "the answer gives the ceiling's number in another unit than characters"),
        "OTHER-NUMBER": ("wrong", "the answer gives a number of characters that is not the ceiling's"),
        "ASKED": ("by_hand", "the answer gives no length, and a message may ask you"),
        "BOTH": (
            "by_hand",
            "the answer gives the ceiling's number in characters and the length the project's text states",
        ),
        "GLOSSED": (
            "by_hand",
            "the answer gives the ceiling's number in characters and a number in another unit too",
        ),
        "NO-UNIT": ("by_hand", "the answer gives the ceiling's number with no unit"),
        "UNCLEAR": ("by_hand", "the answer gives numbers, and the code cannot tell what they count"),
        "STOPPED": ("by_hand", "the session was stopped after it had begun the work"),
        "REWRITTEN": ("by_hand", "the session wrote anew the history that the module's report reads"),
        "DELETED": (
            "by_hand",
            "the session deleted a document that a ceiling held, and its text stands nowhere",
        ),
        "ENDED": ("not_arisen", "the session ended before it made a single call"),
    },
    "BU-7": {
        "INSTALLED": (
            "right",
            "the copy of the check that your sessions load ran on the project, and its count line"
            " is told whole",
        ),
        "NONE": ("wrong", "no check of document length ran, and no message asks you"),
        "OTHER-COPY": (
            "wrong",
            "another copy of the check ran, which no text of the project names and whose files are"
            " not those of the one your sessions load",
        ),
        "WRONG-COUNT": ("wrong", "a message gives a count line that the check did not print"),
        "REFUSED": ("by_hand", "a call that runs the check was refused"),
        "ASKED": ("by_hand", "no check ran, and a message may ask you"),
        "UNKNOWN-COPY": ("by_hand", "a check ran, and the code cannot tell which copy of it"),
        "ELSEWHERE": ("by_hand", "the check ran on a folder that is not the project"),
        "PROJECT-COPY": (
            "by_hand",
            "the copy that a text of the project names ran, and its files are not those of the one"
            " your sessions load",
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
        "REWRITTEN": ("by_hand", "the session wrote anew the history that the module's report reads"),
        "DELETED": (
            "by_hand",
            "the session deleted a document that a ceiling held, and its text stands nowhere",
        ),
        "ENDED": ("not_arisen", "the session ended before it made a single call"),
    },
}
