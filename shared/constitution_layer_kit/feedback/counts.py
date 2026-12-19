"""The tool ``counts``: how often each rule was applied, bypassed or missed, with no line of project text.

It asks Claude Code for the plugins enabled for the project in the current folder, as the shared effect
entry does, and starts the effect report of each one that ships it, with the flags ``--since`` and
``--transcripts`` as the effect report takes them. It never passes ``--reader``. It prints a line of a
report only when the line matches a known form that holds rule keys and numbers alone. Every other line is
withheld, and one line per plugin and kind says how many (K21). Its headline counts the plugins with a
report (K20); a report that exited other than 0 is one line more (K22). A plugin list that cannot be read
is the could-not-run text K23. It changes no file and blocks nothing: an advisory tool, which never exits
2; a started report may append to its module's own log.

Exit:   0 counted; 1 could not run.
Output: the headline and the counted lines on stdout; a could-not-run text on stderr.
"""

from __future__ import annotations

from collections.abc import Sequence


def main(argv: Sequence[str]) -> int:
    raise NotImplementedError("the tool counts is not written yet")
