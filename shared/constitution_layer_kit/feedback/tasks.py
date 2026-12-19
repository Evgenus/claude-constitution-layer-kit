"""The tool ``tasks``: the newest finished units of work on the main branch, for the session's eyes.

It reads git only, and changes nothing. Flags: ``--since <YYYY-MM-DD>``, and ``--limit <n>``, 10 when not
given. A unit of work is a merge on the main branch, or a single commit where the history has no merges.
Its first line says the list is for the session's eyes and that no subject and no commit id may go into
the feedback file (K40). Per task it prints a T-number, the date, the number of commits and of files, and
the subject (K41); a period with no task is K42. Outside a git repository it could not run (K43). It
blocks nothing: an advisory tool, which never exits 2.

Exit:   0 listed; 1 could not run.
Output: the first line and one line per task on stdout; a could-not-run text on stderr.
"""

from __future__ import annotations

from collections.abc import Sequence


def main(argv: Sequence[str]) -> int:
    raise NotImplementedError("the tool tasks is not written yet")
