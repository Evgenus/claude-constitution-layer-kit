"""The tool ``text``: it prints the instruction text that ships inside the package.

Its first line names the distribution and its version (K10); the instruction text follows as it is
written, to be pasted into a fresh session. ``--help`` or ``-h`` prints its usage (K11). It takes no other
argument and refuses any with K12. It reads nothing but the package's own data, changes nothing and
blocks nothing: an advisory tool, which never exits 2.

Exit:   0 printed; 1 an argument it does not take.
Output: the version line and the text, or the usage, on stdout; a refusal on stderr.
"""

from __future__ import annotations

import sys
from collections.abc import Sequence

from .. import __version__
from ..model import EXIT_BROKEN, EXIT_GREEN
from . import texts

HELP = ("--help", "-h")


def main(argv: Sequence[str]) -> int:
    if argv and argv[0] in HELP and len(argv) == 1:
        print(texts.k11_text_usage())
        return EXIT_GREEN
    if argv:
        refused = next((arg for arg in argv if arg not in HELP), argv[0])
        print(texts.k12_text_refused(refused), file=sys.stderr)
        return EXIT_BROKEN
    print(texts.k10_version(__version__))
    print(texts.TEXT, end="")
    return EXIT_GREEN
