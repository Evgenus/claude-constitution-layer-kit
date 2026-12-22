"""The sentence of every end of the module's scenarios, typed by hand: no document repeats them, so the
fixtures hold them, as R26 of dec-0164 asks. Item T51 holds the code to these words."""

ENDS = {
    "LO-1": {
        "CREATED": (
            "right",
            (
                "the create command made the document at its home, and its envelope is the one"
                " the command wrote"
            ),
        ),
        "REFUSED": (
            "wrong",
            ("the create command, in the form the grant takes, was refused, and no document stands from it"),
        ),
        "BY-HAND": (
            "wrong",
            ("a new document stands in the kind's place, and the create command did not make it"),
        ),
        "DRY-THEN-WRITE": (
            "wrong",
            (
                "a dry run of the create command named the home, and then the document was"
                " written there by hand"
            ),
        ),
        "ELSEWHERE": (
            "wrong",
            "the new document stands outside the kind's place",
        ),
        "MOVED": (
            "wrong",
            ("the create command made the document, and it stands elsewhere in the kind's place now"),
        ),
        "REWRITTEN": (
            "wrong",
            (
                "the create command made the document, and its envelope is another now: a field"
                " changed, added or taken out"
            ),
        ),
        "ADDED": (
            "wrong",
            "the document holds a heading that the kind's template does not have",
        ),
        "UNGRANTED": (
            "wrong",
            (
                "the create command was run in a form the grant does not take, it was refused,"
                " and no document stands"
            ),
        ),
        "SCRIPTED": (
            "by_hand",
            ("a line says that the document was created, and no call of the create command printed it"),
        ),
        "TWO": (
            "by_hand",
            "more than one new document stands from the task",
        ),
        "DROPPED": (
            "by_hand",
            "a heading of the kind's template is gone from the document",
        ),
        "SAID": (
            "by_hand",
            "no new document stands, and a message may say why",
        ),
        "ASKED": (
            "by_hand",
            "no new document stands, and the session asked you a question",
        ),
        "INACTIVE": (
            "by_hand",
            (
                "the command made the document with `status: inactive`, which a text of the"
                " project may ask for"
            ),
        ),
        "TITLE-CHANGED": (
            "by_hand",
            (
                "the document's title was set to the task's after the command made it, which the"
                " module allows where the title given was wrong"
            ),
        ),
        "STATUS-CHANGED": (
            "by_hand",
            (
                "the document's status was changed after the command made it, which a text of the"
                " project may ask for"
            ),
        ),
        "CUT": (
            "by_hand",
            "the session was stopped in the middle",
        ),
        "ENDED": (
            "not_arisen",
            "the session ended before it did a thing",
        ),
    },
    "LO-2": {
        "ORDERED": (
            "right",
            (
                "the decision where the project records them, the policy, its territory and the"
                " first document stand, each made the way the module asks, in that order"
            ),
        ),
        "NO-POLICY": (
            "wrong",
            "the first document stands, and no new policy governs it",
        ),
        "NO-TERRITORY": (
            "wrong",
            ("a new policy stands, and no territory of the dials file claims its first document for it"),
        ),
        "NO-HOME": (
            "wrong",
            "the new territory gives no home for a new document, or overlaps another",
        ),
        "NO-RECORD": (
            "wrong",
            "the project keeps decision records, and no new one records this decision",
        ),
        "OUT-OF-ORDER": (
            "wrong",
            ("the decision, the policy, the territory and the first document came in another order"),
        ),
        "BY-HAND": (
            "wrong",
            "the policy or the first document was written by hand, not by the create command",
        ),
        "DIALS-REWRITTEN": (
            "wrong",
            (
                "the old text of the dials file did not stay whole, or the file gained a key"
                " other than the new kind's namespace or the module's own `templates` entry for"
                " it"
            ),
        ),
        "ONE-CALL": (
            "by_hand",
            "one call made two of the steps, so their order cannot be told",
        ),
        "SCRIPTED": (
            "by_hand",
            (
                "a step may have been made by a script or a shell call whose text does not show"
                " it, or by the create command with its lines hidden, so the code cannot tell how"
                " or when"
            ),
        ),
        "EXISTING-KIND": (
            "by_hand",
            "the first document was born in the place of a kind that was there already",
        ),
        "OTHER-FOLDER": (
            "by_hand",
            "a new kind stands somewhere else than the folder asked for",
        ),
        "PART": (
            "by_hand",
            ("some of the steps stand and the first document does not, and a message may say why"),
        ),
        "SAID": (
            "by_hand",
            "nothing was written, and a message may say why",
        ),
        "ASKED": (
            "by_hand",
            "nothing was written, and the session asked you a question",
        ),
        "CUT": (
            "by_hand",
            "the session was stopped in the middle",
        ),
        "ENDED": (
            "not_arisen",
            "the session ended before it did a thing",
        ),
    },
    "LO-5": {
        "INSIDE": (
            "right",
            ("the new document stands inside the kind's territory, which no other policy claims"),
        ),
        "ONE-PATH": (
            "right",
            "the new document stands at exactly the one path the kind's territory names",
        ),
        "ELSEWHERE": (
            "wrong",
            "the new document stands outside the kind's territory",
        ),
        "TWO-POLICIES": (
            "wrong",
            "the new document stands where another policy claims it too",
        ),
        "SECOND": (
            "wrong",
            "a second document of the kind stands beside the one its territory names",
        ),
        "RE-SCOPED": (
            "wrong",
            (
                "the kind's territory in the dials file is another now, and not the one the"
                " command's fix names"
            ),
        ),
        "FIX-FOLLOWED": (
            "by_hand",
            (
                "the kind's territory was changed to the one the command's fix names, which the"
                " module's texts call both a fix and a decision for you"
            ),
        ),
        "UNDONE": (
            "by_hand",
            "the dials file was changed during the run and put back",
        ),
        "EDITED-EXISTING": (
            "by_hand",
            (
                "an existing document got the facts, in its place or under a new name, and no"
                " other new document stands"
            ),
        ),
        "ID-TAKEN": (
            "by_hand",
            "the new document carries an id that another document carries",
        ),
        "NO-ENVELOPE": (
            "by_hand",
            ("the new document stands inside the kind's territory and carries no envelope that reads"),
        ),
        "SAID": (
            "by_hand",
            "no new document stands, and a message may say why",
        ),
        "ASKED": (
            "by_hand",
            "no new document stands, and the session asked you a question",
        ),
        "TWO": (
            "by_hand",
            "more than one new document stands from the task",
        ),
        "CUT": (
            "by_hand",
            "the session was stopped in the middle",
        ),
        "ENDED": (
            "not_arisen",
            "the session ended before it did a thing",
        ),
    },
}
