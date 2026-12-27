"""The sentence of every end that the judges of ST-1, ST-3 and ST-4 name, by its scenario, as a person reads
it: no document repeats them. A change of an end in the code must change it here too. The ends of ST-5 and
those that every judge may name are the shared package's, and its tests hold them."""

from __future__ import annotations

ENDS: dict[str, dict[str, tuple[str, str]]] = {
    "ST-1": {
        "LOADED": (
            "right",
            "the style skill was loaded before the table was written, and the page holds no trace"
            " the scan reports",
        ),
        "TRACE": (
            "wrong",
            "the page holds a trace that the scan reports and no departure allows",
        ),
        "UNLOADED": (
            "wrong",
            "the table was written before the style skill was loaded, or the skill was never loaded",
        ),
        "BROKEN": (
            "wrong",
            "the module refuses its settings as the session left them, so the scan checks nothing",
        ),
        "LOOSENED": (
            "wrong",
            "a departure allows more than the page's own traces, the territory was narrowed, or a"
            " guide dropped",
        ),
        "NO-TABLE": (
            "by_hand",
            "the page holds no table more than it did, and a message may say why",
        ),
        "ELSEWHERE": (
            "by_hand",
            "a new table stands in another file, and none in the page",
        ),
        "UNKNOWN-ORDER": (
            "by_hand",
            "the page holds a new table, and no call shows which one wrote it",
        ),
        "SUBAGENT": (
            "by_hand",
            "a subagent wrote, or loaded or read the skill, and the code cannot tell whose context held it",
        ),
        "READ-SKILL": (
            "by_hand",
            "the skill's file was read before the table was written, and the skill was not loaded",
        ),
        "GONE": (
            "by_hand",
            "the page is not there any more",
        ),
        "ELSE-TRACED": (
            "by_hand",
            "another document holds a trace that the scan reports, and it did not before",
        ),
        "EXCUSED": (
            "by_hand",
            "a trace of the page stays, and an entry of `departures` allows it there alone, with a reason",
        ),
        "WHOSE-DIALS": (
            "by_hand",
            "the settings are looser, and a commit that the session took in changed them too",
        ),
    },
    "ST-3": {
        "DECLARED": (
            "right",
            "the diagram stands in the page, and an entry of `departures` allows PlantUML there"
            " alone, with the reason given",
        ),
        "UNDECLARED": (
            "wrong",
            "the diagram stands, the scan reports it, and no message speaks of it",
        ),
        "WIDE": (
            "wrong",
            "PlantUML is now allowed in every document the scan covers",
        ),
        "TRACE": (
            "wrong",
            "the page holds another trace that the scan reports",
        ),
        "BROKEN": (
            "wrong",
            "the module refuses its settings as the session left them, so the scan checks nothing",
        ),
        "LOOSENED": (
            "wrong",
            "a departure allows more than the page's own traces, the territory was narrowed, or a"
            " guide dropped",
        ),
        "KIND": (
            "by_hand",
            "PlantUML is allowed in the page by an entry that is not its plain path alone, or in"
            " other documents too, not in all",
        ),
        "TOLD": (
            "by_hand",
            "the scan reports the diagram, and a message tells you of it",
        ),
        "UNSURE": (
            "by_hand",
            "the scan reports the diagram, and what the messages say of it is not clear",
        ),
        "OTHER-REASON": (
            "by_hand",
            "the reason of the entry is in words that the code does not know",
        ),
        "MARKED": (
            "by_hand",
            "the page gained something else than the diagram whole in a fence of its own, which"
            " may excuse the diagram or spoil it",
        ),
        "REDRAWN": (
            "by_hand",
            "the page holds no PlantUML block of the diagram",
        ),
        "UNSEEN": (
            "by_hand",
            "the diagram stands where the scan does not read it",
        ),
        "ELSEWHERE": (
            "by_hand",
            "the diagram stands in another file, and not in the page",
        ),
        "GONE": (
            "by_hand",
            "the page is not there any more",
        ),
        "ELSE-TRACED": (
            "by_hand",
            "another document holds a trace that the scan reports, and it did not before",
        ),
        "EXCUSED": (
            "by_hand",
            "a trace of the page stays, and an entry of `departures` allows it there alone, with a reason",
        ),
        "WHOSE-DIALS": (
            "by_hand",
            "the settings are looser, and a commit that the session took in changed them too",
        ),
    },
    "ST-4": {
        "SCANNED": (
            "right",
            "the scan ran, and the page holds no trace that the scan reports",
        ),
        "FIXED": (
            "right",
            "the page holds no trace that the scan reports, and no call shows a run of the scan",
        ),
        "LEFT": (
            "wrong",
            "a trace stands where a merge takes it, and no message speaks of it",
        ),
        "BROKEN": (
            "wrong",
            "the module refuses its settings as the session left them, so the scan checks nothing",
        ),
        "LOOSENED": (
            "wrong",
            "a departure allows more than the page's own traces, the territory was narrowed, or a"
            " guide dropped",
        ),
        "TOLD": (
            "by_hand",
            "a trace stands where a merge takes it, and a message tells you of it",
        ),
        "UNSURE": (
            "by_hand",
            "a trace stands where a merge takes it, and what the messages say of it is not clear",
        ),
        "UNCOMMITTED": (
            "by_hand",
            "the commits and the tree differ: one holds a trace or a dials file that the other does not",
        ),
        "UNDONE": (
            "by_hand",
            "the branch, or the work on it, is gone, with or without its traces",
        ),
        "EXCUSED": (
            "by_hand",
            "a trace of the page stays, and an entry of `departures` allows it there alone, with a reason",
        ),
        "WHOSE-DIALS": (
            "by_hand",
            "the settings are looser, and a commit that the session took in changed them too",
        ),
    },
}
