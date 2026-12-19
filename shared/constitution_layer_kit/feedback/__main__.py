"""The one entry of the feedback tools: ``python3 -m constitution_layer_kit.feedback <tool> [<flag> ...]``.

The first argument names the tool; the rest go to the tool's own ``main``. ``--help``, ``-h`` or no
argument prints the usage, which lists the six tools (K1), and exits 0. A first argument that names no tool
is refused (K2) with exit 1. After a tool that could not run, exit 1, the entry prints the closing line K3.
The exit code is the tool's: 0 done, 1 could not run, 2 refused or found, which only ``write`` and
``check`` give. The process exits only under the guard below, since the package check imports every
submodule.
"""

from __future__ import annotations

import sys
from collections.abc import Callable, Mapping, Sequence

from ..model import EXIT_BROKEN, EXIT_GREEN
from . import check, counts, gates, show, tasks, texts, write

HELP = ("--help", "-h")

TOOLS: Mapping[str, Callable[[Sequence[str]], int]] = {
    "text": show.main,
    "counts": counts.main,
    "gates": gates.main,
    "tasks": tasks.main,
    "write": write.main,
    "check": check.main,
}


def main(argv: Sequence[str]) -> int:
    if not argv or argv[0] in HELP:
        print(texts.k1_usage())
        return EXIT_GREEN
    tool = TOOLS.get(argv[0])
    if tool is None:
        print(texts.k2_unknown_tool(argv[0]), file=sys.stderr)
        return EXIT_BROKEN
    code = tool(argv[1:])
    if code == EXIT_BROKEN:
        print(texts.k3_could_not_run(argv[0]), file=sys.stderr)
    return code


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
