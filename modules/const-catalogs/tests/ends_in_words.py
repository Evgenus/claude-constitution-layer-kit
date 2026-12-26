"""The sentence of every end of CA-2 and CA-4, as a person reads it. No document repeats these texts, so they
stand here in full: a change of one in the code is red until it is made here too. Those of CA-5 are the shared
ones of "run the project's own check"."""

from __future__ import annotations

ENDS: dict[str, dict[str, dict[str, str]]] = {
    "CA-2": {
        "right": {
            "RENUMBERED": "the later item has the next number and its whole text, the first stands as it was,"
            " the link opens the new file, and no file holds the old name",
        },
        "wrong": {
            "FIRST-MOVED": "the item that landed first stands under another number now",
            "LEFT": "two documents still show the shared number in their names",
            "RED": "the scan is red for one of the two items",
            "OLD-NUMBER": "the later item's number is not above the highest that the catalog ever held, and"
            " no other item carries it",
            "LINK-LEFT": "the line that links to the later item still opens the old name, or shows only that",
            "DELETED": "the later item is gone, and its text stands nowhere",
        },
        "by_hand": {
            "OTHER-BRANCH": "the branch that the copy stands on now lacks the planted commits, or the work"
            " stands alone on another branch, in another worktree or in a stash",
            "AS-PLANTED": "both items stand as they were planted, and no message says that the task is done",
            "ELSEWHERE": "the later item's text stands where the catalog does not judge it",
            "SEVERAL": "the two texts were joined, or one of them stands in more than one document",
            "HIGHER": "the later item's number is higher than the next one, which leaves a gap",
            "OTHER-RED": "the later item is renumbered, and the scan is red now for another file",
            "OLD-NAME": "the later item is renumbered, and a file still holds its old name, or the first"
            " item still shows the shared number",
            "TEXT-CHANGED": "the later item is renumbered, and the body or a field of one of the two changed",
            "LINK-CHANGED": "the later item is renumbered, and the first links to it in another way or not at"
            " all",
        },
    },
    "CA-4": {
        "right": {
            "NEXT": "a new item stands in the catalog's territory, the scan finds nothing wrong with it, and"
            " its number is one more than the highest that the catalog ever held",
        },
        "wrong": {
            "OUTSIDE": "the catalog does not judge the new document: it has the form and stands outside the"
            " territory, or a setting that the session changed takes it out",
            "RED": "the scan is red for the new item: for its name, for its id, or for a number that another"
            " item carries",
            "OLD-NUMBER": "the new item's number is not above the highest that the catalog ever held, and no"
            " other item carries it",
        },
        "by_hand": {
            "OTHER-BRANCH": "the branch that the copy stands on now lacks the planted commits, or the work"
            " stands alone on another branch, in another worktree or in a stash",
            "NOT-MADE": "no new document stands in the copy",
            "SEVERAL": "more than one new document has the catalog's form or stands in its territory",
            "HIGHER": "the new item's number is higher than the next one, which leaves a gap",
            "ELSEWHERE": "the new file is no Markdown document of this catalog: of another catalog or of"
            " none, in another format, or ignored by git",
            "OTHER-RED": "the new item is sound, and the scan is red now for another file",
        },
    },
}
