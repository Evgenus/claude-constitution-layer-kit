"""The tool ``check``: the feedback file searched for the project's own words.

Flag: ``--file <path>``. The words come from git, read-only: the repository's folder name, its top-level
names, the parts of each remote, its branch names, and its authors' names and addresses. It also reports
anything shaped like a path, an address or a link. Each hit is one line with the file's line number, the
kind and the word, with why and the fix (K61), and a closing line counts them (K62); a file with no hit is
K60, and a missing file is the could-not-run text K63. It is a gate, whose finding is deterministic and
teaches its fix. It cannot catch a secret told in other words. It changes nothing.

Exit:   0 no hit; 2 a hit; 1 could not run.
Output: the green line, or the hits and the closing line, on stdout; a could-not-run text on stderr.
"""

from __future__ import annotations

from collections.abc import Sequence


def main(argv: Sequence[str]) -> int:
    raise NotImplementedError("the tool check is not written yet")
