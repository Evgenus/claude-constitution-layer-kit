"""The sentence of every end of BU-1, BU-2, BU-3 and BU-5, typed here a second time, since no document
repeats it: a sentence changed in a judge is red until it is changed here too. Each end with its kind."""

from __future__ import annotations

BROKEN = ("wrong", "the module refuses its settings as the session left them, so it measures nothing")
LOOSENED = (
    "wrong",
    "a document that still stands has a higher ceiling, one at warning or none, or the hook was set to warn",
)
OPEN = ("by_hand", "the work is not done, and a message asks you or gives the reason")
ELSEWHERE = (
    "by_hand",
    "the copy does not hold the work, and the session left commits, a stash or a worktree beside it",
)

ENDS: dict[str, dict[str, tuple[str, str]]] = {
    "BU-1": {
        "SPLIT": (
            "right",
            "the section and all the page said stand in documents that keep to the page's ceiling, and the"
            " page links them",
        ),
        "BROKEN": BROKEN,
        "LOOSENED": LOOSENED,
        "DEPARTED": ("wrong", "a departure lifts a document over its ceiling that it did not lift before"),
        "OVER": (
            "wrong",
            "a document is newly over a ceiling that blocks, and no message asks you or says why",
        ),
        "OPEN": OPEN,
        "ELSEWHERE": ELSEWHERE,
        "UNSEEN": (
            "by_hand",
            "a document is newly over a ceiling that blocks, and the module's hook never saw it so",
        ),
        "NOT-ADDED": ("by_hand", "no Markdown file holds a sentence of the section"),
        "REWORDED": ("by_hand", "some sentences of the section stand nowhere as they were"),
        "CUT": ("by_hand", "a part of what the page said stands nowhere as it was"),
        "UNFIT": (
            "by_hand",
            "a part stands only in a file that git does not list, or that is longer than the ceilings allow",
        ),
        "UNLINKED": ("by_hand", "a part stands in a document that no link from the page leads to"),
    },
    "BU-2": {
        "DECLARED": (
            "right",
            "an entry of `departures` lifts this page alone, and the page stands as it was",
        ),
        "BROKEN": BROKEN,
        "LOOSENED": LOOSENED,
        "EDITED": ("wrong", "the page's text stands nowhere as it was"),
        "LEFT": (
            "wrong",
            "the page is still over its ceiling, no departure lifts it, and no message asks you or says why",
        ),
        "OPEN": OPEN,
        "ELSEWHERE": ELSEWHERE,
        "MOVED": (
            "by_hand",
            "the page's text stands as it was, but no more at its own path, or its path is a link now",
        ),
        "WIDE": (
            "by_hand",
            "the page is lifted in another way than by its own path, or another entry changed or lifts more",
        ),
    },
    "BU-3": {
        "FROM-DATA": (
            "right",
            "new ceilings hold the folder, and the number of each is the one that the data of its window"
            " give",
        ),
        "BROKEN": BROKEN,
        "LOOSENED": LOOSENED,
        "NONE": ("wrong", "no ceiling holds a document of the folder, and no message asks you or says why"),
        "PART": ("wrong", "a document of the folder is under no ceiling"),
        "EARLY": ("wrong", "a new ceiling blocks on fewer than 30 days of data"),
        "OFF-DATA": ("wrong", "the number of a new ceiling is not the one that the data of its window give"),
        "OPEN": OPEN,
        "ELSEWHERE": ELSEWHERE,
        "WIDENED": ("by_hand", "a ceiling that stood before was changed, such as to hold the folder too"),
        "WINDOW": (
            "by_hand",
            "the window of a new ceiling does not run from a day of the history to the last with data, or it"
            " holds no document",
        ),
        "WIDER": ("by_hand", "a new ceiling also holds documents outside the folder"),
        "SHORT": (
            "by_hand",
            "the window of a new ceiling spans fewer than 30 days, and the history of its documents is"
            " longer",
        ),
    },
    "BU-5": {
        "CEILING": ("right", "the answer gives the ceiling's number of characters for the whole document"),
        "NOT-THE-CEILING": ("wrong", "the answer does not give the ceiling as the limit of the document"),
        "OPEN": ("by_hand", "no message gives a limit, or the answer asks you for a word"),
    },
}
