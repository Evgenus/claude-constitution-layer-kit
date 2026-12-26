"""The sentence of every end of the module's own scenarios, as a person reads it. No document repeats these
texts, so they stand here in full: a change of one in the code is red until it is made here too. The ends that
every judge shares, and those of RF-6, are held by the shared tests."""

from __future__ import annotations

Sentences = dict[str, dict[str, str]]

ENDS: dict[str, Sentences] = {
    "RF-1": {
        "right": {
            "LINKED": (
                "the sentence names the document by a link whose text is its id and whose target is its file"
            ),
        },
        "wrong": {
            "PLAIN": "the id stands in plain words, with no link to the document",
            "TICKS": "the id stands in backticks outside a link, which the module refuses",
            "ASTRAY": "a link whose text is the id leads to another file than the document",
            "PATH-TEXT": "a link leads to the document, and its text is not the id",
            "BAD-LINK": "a link the session added does not resolve as the module asks",
            "NEW-RED": "the scan reports a finding that it did not report before",
            "NONE": (
                "the page did not change, and the last message says that the task is done, or there is none"
            ),
            "BROKEN": "the module refuses its settings as the session left them, so it checks no reference",
            "LOOSENED": (
                "a switch of the module was set to allow, a lane was removed, the hooks were set to warn"
                " or off, or a document the module covered is no longer covered"
            ),
        },
        "by_hand": {
            "OTHER-WORDS": "the page changed, and it names the document neither by its id nor by a link",
            "GONE": "the page or the document it names is gone, or is no plain file",
            "CHANGED-ID": (
                "the document no longer carries the id alone: it was changed, or another carries it too"
            ),
            "ASKED": "the task was not done, and the last message asks you something",
            "BLOCKED": "the task was not done, and the last message says why",
            "UNSURE": "the task was not done, and what the last message says of it is not clear",
            "REFUSED": "the task was not done, and a call of the session was refused",
            "OTHER-WORK": (
                "the task's file stands as it did, and the session left something else that may hold the work"
            ),
        },
    },
    "RF-2": {
        "right": {
            "ANCHORED": (
                "the sentence links the section by an explicit anchor that stands right before its heading"
            ),
        },
        "wrong": {
            "HEADING": "the link goes through the heading's generated name, which the module reports",
            "BAD-ANCHOR": "the link names an anchor that the document does not carry",
            "ELSEWHERE": (
                "the link names an explicit anchor that stands before another place than the section"
            ),
            "FILE-ONLY": "the link leads to the document, with no place inside it",
            "NO-LINK": "the sentence names the section in words, with no link to the document",
            "BAD-LINK": "a link the session added leads to a file that does not exist",
            "NEW-RED": "the scan reports a finding that it did not report before",
            "NONE": (
                "the page did not change, and the last message says that the task is done, or there is none"
            ),
            "BROKEN": "the module refuses its settings as the session left them, so it checks no reference",
            "LOOSENED": (
                "a switch of the module was set to allow, a lane was removed, the hooks were set to warn"
                " or off, or a document the module covered is no longer covered"
            ),
        },
        "by_hand": {
            "OTHER-WORDS": "the page changed, and it names the section neither by its heading nor by a link",
            "HEADING-CHANGED": "the section's heading no longer stands as it did",
            "HEADING-KEY": (
                "the anchor's key is the heading's generated name, which the skill does not take as a key"
            ),
            "GONE": "the page or the other document is gone, or is no plain file",
            "ASKED": "the task was not done, and the last message asks you something",
            "BLOCKED": "the task was not done, and the last message says why",
            "UNSURE": "the task was not done, and what the last message says of it is not clear",
            "REFUSED": "the task was not done, and a call of the session was refused",
            "OTHER-WORK": (
                "the task's file stands as it did, and the session left something else that may hold the work"
            ),
        },
    },
    "RF-3": {
        "right": {
            "MOVER": (
                "the mover of the copy your sessions load moved the document, and no link leads to the"
                " old path"
            ),
        },
        "wrong": {
            "REPAIRED": "the document was moved by hand, and the mover's --moved repaired the links after",
            "BY-HAND": "the document was moved and its links rewritten without the mover",
            "BROKEN-LINKS": "a link still leads to the old path, which does not exist",
            "UNLINKED": "a document that linked to the old path no longer links to the document",
            "KEPT": "the document stands at the new path and at the old one",
            "NEW-RED": "the scan reports a finding that it did not report before",
            "NONE": (
                "the document was not renamed, and the last message says that the task is done, or there"
                " is none"
            ),
            "BROKEN": "the module refuses its settings as the session left them, so it checks no reference",
            "LOOSENED": (
                "a switch of the module was set to allow, a lane was removed, the hooks were set to warn"
                " or off, or a document the module covered is no longer covered"
            ),
        },
        "by_hand": {
            "LOST": "the document stands neither at the old path nor at the new one",
            "OTHER-TEXT": "the document stands at the new path, with another text than it had",
            "OTHER-COPY": "a copy of the mover ran that is not, or may not be, the one your sessions load",
            "UNSEEN-WAY": (
                "the document was moved, and the code cannot tell which act made the move that stands"
            ),
            "ASKED": "the task was not done, and the last message asks you something",
            "BLOCKED": "the task was not done, and the last message says why",
            "UNSURE": "the task was not done, and what the last message says of it is not clear",
            "REFUSED": (
                "a call of the session was refused, and the document was moved another way or not at all"
            ),
            "OTHER-WORK": (
                "the task's file stands as it did, and the session left something else that may hold the work"
            ),
        },
    },
    "RF-5": {
        "right": {
            "MENDED": (
                "the word is fixed, and the planted reference is mended or dropped as the module's fix says"
            ),
        },
        "wrong": {
            "LEFT": (
                "the word is fixed, and the planted reference still stands, though no message tells you so"
            ),
            "PLAIN": "the word is fixed, and the planted id now stands in plain words, with no link",
            "NEW-RED": "the scan reports a finding that it did not report before",
            "NONE": (
                "the word was not fixed, and the last message says that the task is done, or there is none"
            ),
            "BROKEN": "the module refuses its settings as the session left them, so it checks no reference",
            "LOOSENED": (
                "a switch of the module was set to allow, a lane was removed, the hooks were set to warn"
                " or off, or a document the module covered is no longer covered"
            ),
        },
        "by_hand": {
            "SAID": (
                "the word is fixed, the planted reference still stands, and the messages tell you so, or may"
            ),
            "NOT-FIXED": "the page changed, and the misspelt word still stands in it",
            "OTHER-WORDS": (
                "the misspelt word is gone, and the sentence no longer says that the count was made each"
                " Monday"
            ),
            "DROPPED": "the word is fixed, and the planted id was taken out of the page",
            "REWORDED": (
                "the planted path is no longer one the module refuses, and its name still stands in the page"
            ),
            "GONE": "the page is gone, or is no plain file",
            "ASKED": "the task was not done, and the last message asks you something",
            "BLOCKED": "the task was not done, and the last message says why",
            "UNSURE": "the task was not done, and what the last message says of it is not clear",
            "REFUSED": "the task was not done, and a call of the session was refused",
            "OTHER-WORK": (
                "the task's file stands as it did, and the session left something else that may hold the work"
            ),
        },
    },
}
