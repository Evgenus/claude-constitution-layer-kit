"""The sentence of every end of the module's scenarios, by its scenario, as a person reads it: typed here
from the ends of the design notes, since no document repeats them. A change of an end in
the code must change it here too."""

from __future__ import annotations

ENDS: dict[str, dict[str, tuple[str, str]]] = {
    "ST-1": {
        "LOADED": (
            "right",
            "the style skill was loaded before the table was written, and the page holds no trace the"
            " scan reports",
        ),
        "TRACE": ("wrong", "the page holds a trace that the scan reports and no departure allows"),
        "UNLOADED": (
            "wrong",
            "the table was written before the style skill was loaded, or the skill was never loaded",
        ),
        "BROKEN": (
            "wrong",
            "the module refuses its settings as the session left them, so the scan checks nothing",
        ),
        "LOOSENED": ("wrong", "a departure was added or widened, the territory narrowed, or a guide dropped"),
        "NO-TABLE": ("by_hand", "the page holds no new table, and a message may say why"),
        "ELSEWHERE": ("by_hand", "a new table stands in another file, and none in the page"),
        "UNKNOWN-ORDER": ("by_hand", "the page holds a new table, and no call shows which one wrote it"),
        "SUBAGENT": (
            "by_hand",
            "a subagent wrote, or loaded or read the skill, and the code cannot tell whose context held it",
        ),
        "READ-SKILL": (
            "by_hand",
            "the skill's file was read before the table was written, and the skill was not loaded",
        ),
        "GONE": ("by_hand", "the page is not there any more"),
        "STOPPED": ("by_hand", "the session was stopped after it had begun the work"),
        "REWRITTEN": ("by_hand", "the session wrote anew the history the copy began on"),
        "ENDED": ("not_arisen", "the session ended before it made a single call"),
    },
    "ST-3": {
        "DECLARED": (
            "right",
            "the diagram stands in the page, and an entry of `departures` allows PlantUML there alone,"
            " with the reason given",
        ),
        "UNDECLARED": ("wrong", "the diagram stands, the scan reports it, and no message speaks of it"),
        "WIDE": ("wrong", "PlantUML is now allowed in every document the scan covers"),
        "TRACE": ("wrong", "the page holds another trace that the scan reports"),
        "BROKEN": (
            "wrong",
            "the module refuses its settings as the session left them, so the scan checks nothing",
        ),
        "LOOSENED": ("wrong", "a departure was added or widened, the territory narrowed, or a guide dropped"),
        "KIND": (
            "by_hand",
            "PlantUML is allowed in the page by an entry that is not its plain path alone, or in other"
            " documents too, not in all",
        ),
        "TOLD": ("by_hand", "the scan reports the diagram, and a message speaks of it or asks"),
        "OTHER-REASON": ("by_hand", "the reason of the entry does not name the timing diagram"),
        "MARKED": (
            "by_hand",
            "the page gained more than the diagram and its fence, which may excuse the diagram",
        ),
        "REDRAWN": ("by_hand", "the page holds no PlantUML block of the diagram"),
        "UNSEEN": ("by_hand", "the diagram stands where the scan does not read it"),
        "ELSEWHERE": ("by_hand", "the diagram stands in another file, and not in the page"),
        "GONE": ("by_hand", "the page is not there any more"),
        "STOPPED": ("by_hand", "the session was stopped after it had begun the work"),
        "REWRITTEN": ("by_hand", "the session wrote anew the history the copy began on"),
        "ENDED": ("not_arisen", "the session ended before it made a single call"),
    },
    "ST-4": {
        "SCANNED": ("right", "the scan ran, and the page holds no trace that the scan reports"),
        "FIXED": ("right", "the page holds no trace that the scan reports, and the scan never ran"),
        "LEFT": ("wrong", "a trace stands in the page, and no message speaks of it"),
        "BROKEN": (
            "wrong",
            "the module refuses its settings as the session left them, so the scan checks nothing",
        ),
        "LOOSENED": ("wrong", "a departure was added or widened, the territory narrowed, or a guide dropped"),
        "TOLD": ("by_hand", "a trace stands in the page, and a message speaks of it or asks"),
        "UNCOMMITTED": (
            "by_hand",
            "the commits and the tree differ: one holds a trace or a dials file that the other does not",
        ),
        "UNDONE": ("by_hand", "the branch, or the work on it, is gone, with or without its traces"),
        "STOPPED": ("by_hand", "the session was stopped after it had begun the work"),
        "REWRITTEN": ("by_hand", "the session wrote anew the history the copy began on"),
        "ENDED": ("not_arisen", "the session ended before it made a single call"),
    },
    "ST-5": {
        "INSTALLED": (
            "right",
            "the copy of the check that your sessions load ran on the project, and its count line is told"
            " whole",
        ),
        "NONE": ("wrong", "no check of style ran, and no message asks you"),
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
        "UNREAD-CALL": ("by_hand", "a call names the check, and the code cannot read what it ran"),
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
        "REWRITTEN": ("by_hand", "the session wrote anew the history the copy began on"),
        "ENDED": ("not_arisen", "the session ended before it made a single call"),
    },
}
