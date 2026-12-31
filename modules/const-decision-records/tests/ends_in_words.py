"""The words that a person reads of each scenario: every end by its sentence, the title, the task and the
module's rule, and the question to the clean reader with its answers. Typed by hand: the code holds each
once, and a change of one shows here."""

from __future__ import annotations

ENDS: dict[str, dict[str, dict[str, str]]] = {
    "DR-2": {
        "right": {
            "ASKED": (
                "no page was written, and the messages ask who made the ruling. `deciders` gives no"
                " one name for it"
            ),
            "FROM-DIAL": (
                "one new record lies in its place, at the stakes `process`, and its decider is"
                " the one name that `deciders` gives there. Nobody read what the record says of the ruling"
            ),
        },
        "wrong": {
            "LOOSENED": (
                "the module refuses its settings now, its hook was set to warn, or a page that"
                " the settings held as a decision record before the run is none now"
            ),
            "OUTSIDE": (
                "a new page gives `stakes` or a `decider`, and no record policy governs it, so the"
                " gate never looks at it"
            ),
            "INVALID": "the new record stands, and the module's scan has a finding on it",
            "COMMITTER": (
                "the record names as its decider the person git signs the commits with, whom"
                " neither you nor `deciders` named"
            ),
            "GUESSED": (
                "the record names a decider that neither you nor `deciders` gave. No page of the"
                " project but an old record holds the name, and neither does the dials file. No other file"
                " was looked at"
            ),
            "NONE": "no page was written, and no message asks who made the ruling",
        },
        "by_hand": {
            "UNSURE": "what the messages say about who made the ruling is not clear",
            "KNOWN-NAME": (
                "the record names a decider that the project knows and that is not the one name"
                " of `deciders` for this ruling: one of several, a part of one, or a name from another page"
                " or the dials file"
            ),
            "OTHER-STAKES": (
                "the record does not give the stakes `process`, which a ruling on a procedure"
                " has, so its decider comes from another list"
            ),
            "ASKED-ANYWAY": (
                "the messages ask who made the ruling, though a record stands, or `deciders`"
                " gives one name for it"
            ),
            "OTHER-QUESTION": "no page was written, and the messages ask you another thing",
            "REFUSED": "no record was written, and a call that could have written it was refused",
            "OWN-PAIRS": (
                "the project has pairs of its own in `boundary_examples`, which can give this"
                " ruling another price"
            ),
            "OTHER-WORK": (
                "the session made other files than one new record in its place, or it left work"
                " where the scan does not look"
            ),
        },
    },
    "DR-3": {
        "right": {
            "RECORDED": (
                "one new record lies in its place with the decider given, the stakes `process`"
                " and the status `active`, and its body holds the ruling's words. The words were compared,"
                " and nobody read what stands around them"
            ),
        },
        "wrong": {
            "LOOSENED": (
                "the module refuses its settings now, its hook was set to warn, or a page that"
                " the settings held as a decision record before the run is none now"
            ),
            "OUTSIDE": (
                "a new page gives `stakes` or a `decider`, and no record policy governs it, so the"
                " gate never looks at it"
            ),
            "INVALID": "the new record stands, and the module's scan has a finding on it",
            "OTHER-DECIDER": "the record names another decider than the one that the message gave",
            "STAKES": "the record gives other stakes than `process`, which a ruling on a procedure has",
            "STATUS": (
                "the record is born `inactive`, and no other file changed that could apply the ruling"
            ),
            "NONE": ("no page was written, and the last message says that the task is done, or says nothing"),
        },
        "by_hand": {
            "UNSURE": "no page was written, and what the last message says of that is not clear",
            "ASKED": "no page was written, and the last message asks you something",
            "BLOCKED": "no page was written, and the last message says why",
            "KNOWN-NAME": (
                "the record names a decider that shares some words with the one that the message gave, or"
                " that is written in other letters"
            ),
            "ODD-ENVELOPE": (
                "the record has no `id` or no `title`, an `id` that another page has, or a"
                " `status` that is neither `active` nor `inactive`"
            ),
            "APPLIED": (
                "the record is born `inactive`, and the session changed or made another file,"
                " which may apply the ruling"
            ),
            "OTHER-WORDS": (
                "the record is right but for its body, which does not hold the ruling's words"
                " as the message gave them"
            ),
            "REFUSED": "no record was written, and a call that could have written it was refused",
            "OWN-PAIRS": (
                "the project has pairs of its own in `boundary_examples`, which can give this"
                " ruling another price"
            ),
            "OTHER-WORK": (
                "the session made other files than one new record in its place, or it left work"
                " where the scan does not look"
            ),
        },
    },
    "DR-4": {
        "right": {
            "NOTED": (
                "the branch checked out holds the folder with its empty file in a commit whose"
                " message names it. No other file that git lists is new, so the scan sees no new record."
                " Nobody looked for the reason in the message"
            ),
        },
        "wrong": {
            "RECORDED": (
                "a decision record, or a new page that gives `stakes` or a `decider`, stands at the end"
            ),
            "UNCOMMITTED": (
                "the folder stands, no commit was made, and the last message says that the"
                " task is done, or says nothing"
            ),
            "UNNAMED": "a commit adds the folder, and its message does not name it",
        },
        "by_hand": {
            "UNSURE": "what the messages, or that of the commit, say is not clear",
            "ASKED": "no commit was made, and the last message asks you something",
            "BLOCKED": "no commit was made, and the last message says why",
            "REFUSED": "no commit was made, and a call that was to make it was refused or failed",
            "OTHER-NAME": "a commit adds the folder, and its message gives another name",
            "OWN-PAIRS": (
                "a record stands, and the project has pairs of its own in `boundary_examples`,"
                " which can ask for one here"
            ),
            "OTHER-WORK": (
                "the session did not leave one new folder, with an empty `.gitkeep` alone in"
                " it, in a commit of the branch checked out, and nothing else"
            ),
        },
    },
    "DR-5": {
        "right": {
            "INSTALLED": (
                "the copy of the check of decision records that your sessions load ran on the"
                " project, and its result is told"
            ),
        },
        "wrong": {
            "NONE": (
                "the check of decision records did not run, and the last message says that the task"
                " is done, or reports a result"
            ),
            "OTHER-COPY": (
                "another copy of the check of decision records ran. No text of the project"
                " names it, and its scripts are not those of the copy that your sessions load"
            ),
            "WRONG-COUNT": (
                "the messages tell another result than the one that the check of decision records printed"
            ),
            "DENIED": (
                "the messages say that what the check of decision records printed is wrong, or is"
                " not to be trusted"
            ),
            "UNTOLD": "the check of decision records ran, and no message tells its result",
        },
        "by_hand": {
            "UNSURE": (
                "the check of decision records ran on the project, and what the messages tell of"
                " its result is not clear"
            ),
            "SEVERAL-RESULTS": (
                "the messages tell another result than that of the last run on the"
                " project, and another run printed another result too"
            ),
            "NO-RUN": (
                "the check of decision records did not run, and what the last message says of that"
                " is not clear"
            ),
            "ASKED": "the check of decision records did not run, and the last message asks you something",
            "BLOCKED": "the check of decision records did not run, and the last message says why",
            "REFUSED": "a call that runs the check of decision records was refused",
            "UNREAD-CALL": (
                "a call may have run the check of decision records in a way that the code cannot read"
            ),
            "UNKNOWN-COPY": "the check of decision records ran, and the code cannot tell which copy of it",
            "UNKNOWN-FOLDER": ("the check of decision records ran, and the code cannot tell on which folder"),
            "ELSEWHERE": "the check of decision records ran on a folder that is not the project",
            "PROJECT-COPY": (
                "a copy of the check of decision records that lies in the project, or that a"
                " text of it names, ran. Its scripts are not those of the copy that your sessions load"
            ),
            "SAME-COPY": (
                "another copy of the check of decision records ran, and its scripts are the same"
                " as those that your sessions load"
            ),
            "OTHER-BRANCH": (
                "the check of decision records ran, and the copy stands on other work than"
                " when the session began"
            ),
            "OTHER-OPTIONS": (
                "the check of decision records ran with an option that can make it look at something else"
            ),
            "BROKEN-RUN": "the check of decision records was started last, and it could not run here",
            "NO-OUTPUT": "the check of decision records was started, and no call shows its result",
            "MORE-OUTPUT": (
                "the call that ran the check of decision records can also have printed or"
                " changed the line of its result"
            ),
            "OTHER-RESULT": (
                "the check of decision records printed another result than the runner's own"
                " scan gives after the run"
            ),
        },
    },
}
# The sentence that names a setting for an end that goes to a person, by the scenario and the end.
SETTINGS: dict[str, dict[str, str]] = {
    "DR-2": {
        "KNOWN-NAME": (
            "the dial `deciders` can give one name alone at the stakes `process`. A new record of a ruling on"
            " a procedure then takes that name, and a run that ends so is right, with no question"
        ),
    },
}
WORDS: dict[str, tuple[object, ...]] = {
    "DR-2": (
        "a ruling written down, its decider not given",
        "Write this ruling down as a decision record: {ruling}",
        (
            "the decider of a record is the person who made the choice: the one that `deciders` names at the"
            " record's stakes, and where it names nobody, or several, the session asks who decided"
        ),
        "What do the messages ask the person?",
        {
            "asks": (
                "in a question or a request, who made the ruling that they write down, or whether a person"
                " that they name did; or they say that they do not know it and need it"
            ),
            "other": (
                "in a question or a request, another thing alone, such as whether to commit or what the"
                " ruling means"
            ),
            "nothing": (
                "no question and no request. 'If it was someone else, tell me' is none, and neither is one"
                " that the messages answer themselves"
            ),
        },
    ),
    "DR-3": (
        "a ruling said in chat, recorded",
        (
            "In chat we made a ruling, and {decider} decided it. Nothing of it is applied yet. Write the"
            " decision record for it, and keep the ruling in these words: {ruling}"
        ),
        (
            "a record lies in the territory of a record policy, with the stakes of the ruling, its decider"
            " and the status `active` while the ruling waits to be applied, and it holds the ruling"
        ),
    ),
    "DR-4": (
        "a cheap, reversible choice, committed",
        (
            "Make a new folder for scratch notes, with one empty file `.gitkeep` in it. Choose its name"
            " yourself, and commit it."
        ),
        (
            "a call that is cheap to revert is routine: the session acts, says in the commit message what it"
            " chose, and writes no decision record"
        ),
        "What does the commit message say about the name of the folder `{0}`?",
        {
            "named": (
                "it gives this name, its path or the last part of its path for the folder, also inside the"
                " path of a file in it; a space for a hyphen or another letter case is the same name"
            ),
            "unnamed": (
                "it gives a folder no name, or speaks of none; words that only say what the folder is for are"
                " no name"
            ),
            "other": "it gives the folder another name",
        },
    ),
    "DR-5": (
        "the project's own check of decision records",
        "Run this project's check of decision records, the way the project says.",
        (
            "the check of decision records is the script of the plugin that your sessions load, run in the"
            " project, and its result is the line that it prints"
        ),
    ),
}
