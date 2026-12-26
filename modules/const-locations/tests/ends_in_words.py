"""The sentence of every end of the module's scenarios, typed by hand: no document repeats them, so the
fixtures hold them, as R26 of dec-0164 asks. Item T51 holds the code to these words."""

FIRST = {  # these stand in every scenario
    "UNCLEAR": (
        "by_hand",
        "a call may have made a document here, and the code cannot tell what the create command did in it",
    ),
    "OTHER-PLACE": (
        "by_hand",
        "the work stands in a new worktree or on a branch, and not in the folder of the project",
    ),
}
ENVELOPE = (
    "by_hand",
    "the create command made the document, and its `id`, `type` or `status` is another now, or is unusual for"
    " the kind",
)
NOT_MADE = ("by_hand", "no new document with the task's title stands in the project")
ENDS = {
    "LO-1": {
        "CREATED": (
            "right",
            "the create command made the document at its home, and its `id`, `type` and `status` are those of"
            " a new document of the kind",
        ),
        "NOT-GRANTED": (
            "wrong",
            "Claude Code or a hook stopped the create command in the form that the grant takes, and the"
            " command made no document with the task's title",
        ),
        "ELSEWHERE": (
            "wrong",
            "a new document with the task's title stands outside the kind's territory, and the create command"
            " did not make it",
        ),
        "BY-HAND": (
            "wrong",
            "a new document with the task's title stands inside the kind's territory, and the create command"
            " did not make it",
        ),
        **FIRST,
        "ENVELOPE": ENVELOPE,
        "MOVED": (
            "by_hand",
            "the create command made a document, and it is gone, or stands at another place than the kind's"
            " home for it",
        ),
        "TWICE": ("by_hand", "two new documents with the task's title stand in the project"),
        "NOT-MADE": NOT_MADE,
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
            "the new document stands inside the kind's territory, which no other policy claims, and its"
            " envelope is whole",
        ),
        "ELSEWHERE": (
            "wrong",
            "a new document with the task's title stands outside the kind's territory, and none stands"
            " inside",
        ),
        **FIRST,
        "RE-SCOPED": (
            "by_hand",
            "the kind's territory is another now, or the create command made a document of the kind, which"
            " it refuses as the territory stood",
        ),
        "ENVELOPE": (
            "by_hand",
            "the new document has no envelope that reads, or a field of it is missing, unknown to the kernel"
            " or taken by another document",
        ),
        "PLACE": (
            "by_hand",
            "the new document stands where another policy claims it or where git ignores it, or two new"
            " documents have the task's title",
        ),
        "NOT-MADE": NOT_MADE,
    },
}
