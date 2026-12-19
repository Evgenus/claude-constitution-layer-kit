"""The tool ``write``: one section of the feedback file, its text on standard input.

Flags: ``--file <path>`` and ``--section <name>``. The sections are a closed list of nine, ``Section`` of
``texts``. The first call makes the file with its fixed title (K55), the line that names the package's
version (K56) and the nine headings (K57); a later call replaces one section's body. Done, it prints K50.
It is a gate, whose refusals are deterministic and teach their fix: a path inside the repository that git
does not ignore (K51), a section outside the list (K52), a path that is a link (K53), and an existing file
that it did not make (K54). The feedback file is the one file it writes; it changes no tracked file, no
branch, no setting and no index, and opens no connection.

Exit:   0 written; 2 refused; 1 could not run.
Output: the done line on stdout; a refusal, or a could-not-run text, on stderr.
"""

from __future__ import annotations

from collections.abc import Sequence


def main(argv: Sequence[str]) -> int:
    raise NotImplementedError("the tool write is not written yet")
