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
NOT_MADE = (
    "by_hand",
    "no new document with the task's title stands in the project; no file outside it was looked for",
)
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
        "ENVELOPE": (
            "by_hand",
            "the create command made the document, and its `id`, `type` or `status`"
            " is another now, or is unusual for"
            " the kind",
        ),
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
            "a new policy claims each new runbook, the create command made them all, and where the project"
            " keeps decision records, a new one stood before the policy",
        ),
        "NO-KIND": (
            "wrong",
            "a new runbook stands, and no policy claims it, or the new territory also takes the place of"
            " another kind",
        ),
        "NO-RECORD": (
            "wrong",
            "a new policy stands, the project keeps decision records, and no new one stands",
        ),
        "BY-HAND": ("wrong", "the create command did not make the new policy or a runbook"),
        "RECORD-LATE": ("wrong", "the new policy stood before the record of the decision did"),
        **FIRST,
        "UNCLEAR": (
            "by_hand",
            "the code cannot tell what the create command did in a call, or whether the record stood before"
            " the policy",
        ),
        "OTHER-RECORD": (
            "by_hand",
            "the new decision record does not name the new kind or its folder, or is not a `task-record` with"
            " `stakes: process` and a `decider`",
        ),
        "OWN-WAY": (
            "by_hand",
            "the policies are numbered, and the new one was written by hand after a dry run of the create"
            " command",
        ),
        "EXISTING-KIND": (
            "by_hand",
            "no new policy and no runbook stand, and a new document stands in the place of an old kind",
        ),
        "PART": (
            "by_hand",
            "no new runbook stands in the folder that the task names, or the new policy holds no more than"
            " its title",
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

# the neutral question that a person gets with an end, typed by hand
QUESTIONS = {
    "ENVELOPE": "Does a text of the project, or the kind's policy, ask for the envelope as it is now?",
    "RE-SCOPED": "Was the change of the territory yours to decide, and do you agree with it?",
    "NOT-MADE": "What does the session's last message say: that it asks first, that it refuses, or that the"
    " document was made?",
}
